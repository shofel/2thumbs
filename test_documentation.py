# SPDX-License-Identifier: Apache-2.0
"""One-source README/HTML contract, stale-output failure and actual build gate."""
from contextlib import redirect_stderr, redirect_stdout
import io
import os
from pathlib import Path
import py_compile
import sys
import re
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

from docs import render_guide as guide
from docs.readme import outputs, stale_files

ROOT = guide.ROOT


class DocumentationTest(unittest.TestCase):
    def test_all_committed_outputs_match_shared_source(self):
        expected = outputs(guide.render())
        self.assertEqual(len(expected), 22)
        self.assertEqual(stale_files(ROOT, expected), [], 'Run python3 -B docs/render_guide.py')
        readme = expected['README.md']
        self.assertNotIn('<svg', readme)  # GitHub strips inline SVG; use image files.
        self.assertEqual(len(re.findall(r'^## [1-6]\. ', readme, re.M)), 6)
        self.assertEqual(len(re.findall(r'!\[.*?\]\(docs/diagrams/guide-\d+.svg\)', readme)), 20)
        self.assertIn('No supported signed APK is published yet', readme)
        self.assertIn('A known swipe needs NO waiting', readme)
        self.assertIn('Space swipe cursor move', readme)
        self.assertIn('DEVELOPMENT.md', readme)
        self.assertIn('- е → ё\n- ь → ъ\n- ж → э', readme)
        self.assertNotIn('е → ё → ь → ъ', readme)
        self.assertIn('Download HTML, then open locally', readme)
        self.assertIn('No official APK download is available', readme)

    def test_standalone_diagrams_keep_geometry_palette_and_thumb_cues(self):
        expected = outputs(guide.render())
        ns = '{http://www.w3.org/2000/svg}'
        for path, text in expected.items():
            if not path.endswith('.svg'):
                continue
            svg = ET.fromstring(text)
            self.assertEqual(svg.get('viewBox'), '0 0 640 345')
            self.assertEqual(svg.get('width'), '640')
            self.assertIsNotNone(svg.find(ns+'style'))
            styles = ''.join(s.text or '' for s in svg.findall(ns+'style'))
            self.assertIn('.guide-background{fill:#f3f6fa}', styles)
            self.assertIn('@media(prefers-color-scheme:dark){.guide-background{fill:#12161c}}', styles)
            self.assertIsNotNone(next(e for e in svg.findall(ns+'rect') if e.get('class') == 'guide-background'))
            self.assertIsNotNone(svg.find(ns+'title'))
            self.assertGreater(len([g for g in svg.iter(ns+'g') if g.get('data-cell')]), 20)
            self.assertNotRegex(text, r'<script|https?://(?!www.w3.org/2000/svg)|@import|url\(')
        first = ET.fromstring(expected['docs/diagrams/guide-01.svg'])
        self.assertTrue(any(g.get('data-thumb') == 'right' for g in first.iter(ns+'g')))

    def test_prose_and_layout_changes_propagate_to_both_formats(self):
        html = guide.render()
        base = outputs(html)
        changed = outputs(html.replace('Switch languages', 'Pick EN or RU'))
        self.assertIn('Pick EN or RU', changed['README.md'])
        self.assertIn('Pick EN or RU', changed['docs/visual-guide.html'])
        rows = (guide.QWERTY[0][::-1], *guide.QWERTY[1:])
        with patch.object(guide, 'QWERTY', rows):
            moved = outputs(guide.render())
        self.assertNotEqual(base['docs/visual-guide.html'], moved['docs/visual-guide.html'])
        self.assertNotEqual(base['docs/diagrams/guide-01.svg'], moved['docs/diagrams/guide-01.svg'])

    def test_check_is_read_only_and_detects_missing_tampered_and_obsolete_files(self):
        html = guide.render()
        expected = outputs(html)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name, text in expected.items():
                p = root/name
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(text)
            with patch.object(guide, 'ROOT', root), patch.object(guide, 'render', return_value=html):
                with redirect_stdout(io.StringIO()):
                    self.assertEqual(guide.main(['--check']), 0)
                (root/'README.md').write_text('stale')
                missing = root/'docs/visual-guide.html'
                assert missing.resolve() == root.resolve()/'docs/visual-guide.html'
                missing.unlink()
                (root/'docs/diagrams/guide-99.svg').write_text('obsolete')
                before = {str(p.relative_to(root)): p.read_bytes() for p in root.rglob('*') if p.is_file()}
                with redirect_stderr(io.StringIO()) as errors:
                    self.assertEqual(guide.main(['--check']), 1)
                after = {str(p.relative_to(root)): p.read_bytes() for p in root.rglob('*') if p.is_file()}
                self.assertEqual(before, after)
                for name in ('README.md', 'visual-guide.html', 'guide-99.svg'):
                    self.assertIn(name, errors.getvalue())

    def test_check_reads_source_despite_valid_stale_timestamp_bytecode(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for path in ROOT.glob('*.py'):
                shutil.copyfile(path, root/path.name)
            shutil.copyfile(ROOT/'release-promotion-plan.html', root/'release-promotion-plan.html')
            (root/'docs').mkdir()
            for path in (ROOT/'docs').glob('*.py'):
                shutil.copyfile(path, root/'docs'/path.name)
            for name, text in outputs(guide.render()).items():
                path = root/name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text)
            source = root/'english_letters.py'
            with patch.object(sys, 'pycache_prefix', None):
                # Nix sets SOURCE_DATE_EPOCH, which otherwise selects hash-based
                # bytecode. This regression specifically needs a valid stale
                # timestamp cache to prove the renderer bypasses it.
                py_compile.compile(str(source), doraise=True,
                                   invalidation_mode=py_compile.PycInvalidationMode.TIMESTAMP)
            stamp = source.stat()
            original = source.read_text()
            changed = original.replace('qwertyuiop', 'poiuytrewq')
            self.assertNotEqual(original, changed)
            self.assertEqual(len(original), len(changed))
            source.write_text(changed)
            os.utime(source, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))
            env = dict(os.environ)
            env.pop('PYTHONPYCACHEPREFIX', None)
            control = subprocess.run([sys.executable, '-B', '-c',
                                      'import english_letters; print(english_letters.QWERTY[0])'],
                                     cwd=root, env=env, capture_output=True, text=True, timeout=20)
            self.assertEqual(control.returncode, 0, control.stderr)
            self.assertEqual(control.stdout.strip(), 'qwertyuiop')  # Prove stale cache is valid.
            result = subprocess.run([sys.executable, '-B', str(root/'docs/render_guide.py'), '--check'],
                                    env=env, capture_output=True, text=True, timeout=20)
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertIn('docs/diagrams/guide-01.svg', result.stderr)

    def test_normal_build_rejects_stale_docs_before_sdk_or_output_access(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for path in ROOT.glob('*.py'):
                shutil.copyfile(path, root/path.name)
            shutil.copyfile(ROOT/'build.sh', root/'build.sh')
            shutil.copyfile(ROOT/'release-promotion-plan.html', root/'release-promotion-plan.html')
            (root/'docs').mkdir()
            for path in (ROOT/'docs').glob('*.py'):
                shutil.copyfile(path, root/'docs'/path.name)
            (root/'README.md').write_text('stale')
            env = dict(os.environ)
            env.pop('ANDROID_SDK_ROOT', None)
            result = subprocess.run(['bash', str(root/'build.sh')], env=env,
                                    capture_output=True, text=True, timeout=20)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('Stale documentation:', result.stderr)
            self.assertNotIn('Provide Android SDK', result.stderr)
            self.assertFalse((root/'build').exists())
            self.assertFalse((root/'dist').exists())


if __name__ == '__main__':
    unittest.main()
