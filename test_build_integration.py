#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Opt-in real Android toolchain test; never signs or touches a phone."""
import contextlib
import io
import os
import py_compile
from pathlib import Path
import shutil
import tempfile
import time
import unittest
import zipfile

from build_pipeline import build


@unittest.skipUnless(os.environ.get('RUN_ANDROID_BUILD_TESTS') == '1',
                     'set RUN_ANDROID_BUILD_TESTS=1 for real SDK build checks')
class AndroidBuildTest(unittest.TestCase):
    def test_edits_and_clean_equivalence(self):
        original = Path(__file__).resolve().parent
        with tempfile.TemporaryDirectory(prefix='cache-test-', dir=original / 'build') as directory:
            root = Path(directory)
            for path in original.iterdir():
                if path.suffix in ('.py', '.java', '.sh'):
                    shutil.copyfile(path, root / path.name)
            for name in ('LICENSE', 'NOTICE'):
                shutil.copyfile(original / name, root / name)
            (root / 'build').mkdir()
            shutil.copyfile(original / 'build/upstream.tar.gz', root / 'build/upstream.tar.gz')
            sdk = Path(os.environ['ANDROID_SDK_ROOT'])

            def compile(label, clean=False):
                log = io.StringIO()
                start = time.monotonic()
                with contextlib.redirect_stdout(log):
                    build(root, sdk, clean)
                print(f'{label}: {time.monotonic() - start:.2f}s\n{log.getvalue()}', flush=True)
                return log.getvalue()

            def payload():
                with zipfile.ZipFile(root / 'build/aligned.apk') as apk:
                    self.assertEqual(len(apk.namelist()), len(set(apk.namelist())))
                    return {name: apk.read(name) for name in apk.namelist()}

            compile('cold')
            baseline = payload()
            warm = compile('repeat')
            self.assertEqual(warm.count(': cached'), 6)
            self.assertEqual(baseline, payload())

            layout = root / 'semantic_symbols.py'
            text = layout.read_text()
            self.assertIn('+-*=%', text)
            # Deliberately leave a timestamp-valid but stale Python bytecode cache.
            py_compile.compile(str(layout), doraise=True)
            stat = layout.stat()
            layout.write_text(text.replace('+-*=%', '-+*=%'))
            os.utime(layout, ns=(stat.st_atime_ns, stat.st_mtime_ns))
            log = compile('layout edit')
            self.assertIn('resources: built', log)
            self.assertIn('java: cached', log)
            self.assertIn('dex: cached', log)
            changed = payload()
            self.assertNotEqual(baseline, changed)
            self.assertEqual(baseline['classes.dex'], changed['classes.dex'])
            compile('clean layout reference', clean=True)
            self.assertEqual(changed, payload())

            java = root / 'LayoutTestActivity.java'
            text = java.read_text()
            self.assertIn('unsaved typing test', text)
            java.write_text(text.replace('unsaved typing test', 'cache verification'))
            log = compile('Java edit')
            self.assertIn('resources: cached', log)
            self.assertIn('link: cached', log)
            self.assertIn('java: built', log)
            self.assertIn('dex: built', log)
            self.assertNotEqual(changed['classes.dex'], payload()['classes.dex'])

            prepare = root / 'prepare.py'
            text = prepare.read_text()
            prepare.write_text(text + '\n    (Path(sys.argv[1]) / "app/src/main/res/values/cache_probe.xml").write_text(\'<resources><string name="cache_probe">probe</string></resources>\')\n')
            log = compile('resource ID addition')
            self.assertIn('java: built', log)
            self.assertIn('dex: built', log)
            prepare.write_text(text)
            log = compile('resource ID removal')
            self.assertIn('java: built', log)
            self.assertFalse((root / 'build/source/app/src/main/res/values/cache_probe.xml').exists())
            changed = payload()
            compile('final clean reference', clean=True)
            self.assertEqual(changed, payload())
            shutil.rmtree(root / 'build/classes')
            log = compile('missing host-test classes')
            self.assertIn('java: built', log)
            self.assertTrue(list((root / 'build/classes').rglob('*.class')))
            target = next((root / 'build/classes').rglob('*.class'))
            target.write_bytes(b'corrupt')
            log = compile('corrupt host-test classes')
            self.assertIn('java: built', log)
            self.assertNotEqual(target.read_bytes(), b'corrupt')
            self.assertEqual(changed, payload())


if __name__ == '__main__':
    unittest.main()
