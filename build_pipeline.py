#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Content-addressed build stages. build.sh owns locking, download and signing."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from english_letters import LAYOUTS, validate_layout


def fingerprint(paths):
    """Include names, contents and absence; never trust timestamps."""
    digest = hashlib.sha256()
    for path in sorted(map(Path, paths)):
        digest.update(str(path).encode() + b'\0')
        if path.is_dir():
            digest.update(b'dir\0')
            digest.update(fingerprint(path.iterdir()).encode())
        elif path.is_file():
            digest.update(b'file\0' + hashlib.sha256(path.read_bytes()).digest())
        else:
            digest.update(b'missing\0')
    return digest.hexdigest()


class Cache:
    def __init__(self, directory):
        self.directory = directory
        directory.mkdir(parents=True, exist_ok=True)

    def run(self, name, inputs, outputs, action):
        stamp = self.directory / (name + '.json')
        key = fingerprint(inputs)
        try:
            old = json.loads(stamp.read_text())
        except (OSError, ValueError):
            old = {}
        if (isinstance(old, dict) and old.get('input') == key and all(p.exists() for p in outputs)
                and old.get('output') == fingerprint(outputs)):
            print(f'  {name}: cached', flush=True)
            return False
        # An interrupted or failed stage must never leave a valid success stamp.
        stamp.unlink(missing_ok=True)
        start = time.monotonic()
        action()
        if not all(p.exists() for p in outputs):
            raise RuntimeError(f'{name}: missing output')
        temporary = stamp.with_suffix('.tmp')
        temporary.write_text(json.dumps({'input': key, 'output': fingerprint(outputs)}))
        temporary.replace(stamp)
        print(f'  {name}: built in {time.monotonic() - start:.2f}s', flush=True)
        return True


def reset(path):
    if path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True)


def run(*args):
    subprocess.run([str(arg) for arg in args], check=True)


def build(root, sdk, clean=False, layout='qwerty', preview=False, release=False):
    validate_layout(layout)
    assert not (preview and release), 'Choose one variant: --preview or --release'
    upstream = root / 'build/upstream.tar.gz'
    b = ((root / 'build/preview' / layout) if preview else
         (root / 'build/release' / layout) if release else
         (root / 'build' if layout == 'qwerty' else root / 'build/dvorak'))
    b.mkdir(parents=True, exist_ok=True)
    cache_dir = b / 'stage-cache'
    if clean and cache_dir.exists():
        shutil.rmtree(cache_dir)
    cache = Cache(cache_dir)
    tools = sdk / 'build-tools/35.0.0'
    platform = sdk / 'platforms/android-35/android.jar'
    source, gen, classes, dex = [b / n for n in ('source', 'gen', 'classes', 'dex')]
    main = source / 'app/src/main'
    # Changing the driver invalidates all stages, including command-line flags.
    driver = [Path(__file__).resolve(), root / 'build.sh']
    overlays = [p for p in root.iterdir() if p.suffix in ('.py', '.java')
                and not p.name.startswith('test_') and not p.stem.endswith('Test')]

    def prepare():
        reset(source)
        run('tar', '-xzf', upstream, '--strip-components=1', '-C', source)
        # -B alone still READS timestamp-based .pyc files. A fresh prefix forces
        # source imports even for same-size edits with preserved timestamps.
        with tempfile.TemporaryDirectory(prefix='python-cache-', dir=b) as prefix:
            run(sys.executable, '-B', '-X', 'pycache_prefix=' + prefix,
                root / 'prepare.py', source, '--layout', layout,
                *(['--preview'] if preview else []),
                *(['--release'] if release else []))

    cache.run('prepare', driver + overlays + [upstream, root / 'LICENSE', root / 'NOTICE',
              Path(sys.executable).resolve()], [source], prepare)
    resources = b / 'resources.zip'

    def compile_resources():
        resources.unlink(missing_ok=True)
        run(tools / 'aapt2', 'compile', '--dir', main / 'res', '-o', resources)

    cache.run('resources', driver + [main / 'res', tools / 'aapt2'], [resources], compile_resources)
    linked = b / 'linked.apk'

    def link():
        reset(gen)
        linked.unlink(missing_ok=True)
        run(tools / 'aapt2', 'link', '-I', platform, '--manifest', main / 'AndroidManifest.xml',
            '--java', gen, '-o', linked, resources)

    cache.run('link', driver + [resources, main / 'AndroidManifest.xml', platform, tools / 'aapt2'],
              [linked, gen], link)
    javac = Path(shutil.which('javac')).resolve()
    # Hash compiler implementation as well as launcher (not just javac's version).
    jdk = javac.parent.parent
    jar = Path(shutil.which('jar')).resolve()
    classes_jar = b / 'classes.jar'

    def compile_java():
        reset(classes)
        files = sorted((main / 'java').rglob('*.java')) + sorted(gen.rglob('*.java'))
        sources = b / 'sources.txt'
        sources.write_text('\n'.join(json.dumps(str(p)) for p in files))
        run(javac, '--release', '11', '-encoding', 'UTF-8', '-classpath', platform,
            '-d', classes, '@' + str(sources))
        run(jar, 'cf', classes_jar, '-C', classes, '.')

    java_tools = [javac, jar, jdk / 'lib/modules', jdk / 'release']
    cache.run('java', driver + [main / 'java', gen, platform] + java_tools,
              [classes_jar, classes], compile_java)

    def compile_dex():
        reset(dex)
        run(tools / 'd8', '--release', '--min-api', '24', '--lib', platform,
            '--output', dex, classes_jar)

    cache.run('dex', driver + [classes_jar, platform, tools / 'd8', tools / 'lib'] + java_tools,
              [dex], compile_dex)
    aligned = b / 'aligned.apk'

    def package():
        unsigned = b / 'unsigned.apk'
        shutil.copyfile(linked, unsigned)
        with zipfile.ZipFile(unsigned, 'a', zipfile.ZIP_DEFLATED) as apk:
            for path in sorted(dex.glob('*.dex')):
                apk.write(path, path.name)
        run(tools / 'zipalign', '-f', '-p', '4', unsigned, aligned)

    cache.run('package', driver + [linked, dex, tools / 'zipalign'], [aligned], package)


if __name__ == '__main__':
    started = time.monotonic()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--clean', action='store_true')
    parser.add_argument('--layout', choices=LAYOUTS, default='qwerty')
    parser.add_argument('--preview', action='store_true')
    parser.add_argument('--release', action='store_true')
    args = parser.parse_args()
    build(Path(__file__).resolve().parent, Path(os.environ['ANDROID_SDK_ROOT']),
          args.clean, args.layout, args.preview, args.release)
    print(f'  pipeline total: {time.monotonic() - started:.2f}s', flush=True)
