# SPDX-License-Identifier: Apache-2.0
"""Build-time English selection; host/native XML checks, not Android rendering.

Requires both `bash build.sh --clean` and `bash build.sh --clean --layout dvorak`.
"""
import os
from pathlib import Path
import string
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET

from english_letters import (DVORAK, QWERTY, LAYOUTS, LAYOUT_NAMES, alphabet_rows,
                             apply_english, SHIFTED_ELEMENTS)
from test_english_layout import resolved_rows, L

ROOT = Path(__file__).parent
BUILDS = {'qwerty': ROOT/'build', 'dvorak': ROOT/'build/dvorak'}


class LayoutBuildTest(unittest.TestCase):
    def test_exact_existing_dvorak_and_shared_geometry_every_case(self):
        self.assertEqual(DVORAK, ("',.pyfgcrl", 'aoeuidhtns', ' qjkxbmwvz'))
        self.assertEqual(sorted(''.join(DVORAK)), sorted(''.join(QWERTY)))
        self.assertEqual(sorted(c for c in ''.join(DVORAK) if c.isalpha()), list(string.ascii_lowercase))
        for layout, chars_rows in LAYOUTS.items():
            for mode in ('alphabet', *SHIFTED_ELEMENTS.split('|')):
                rows = resolved_rows(alphabet_rows(layout), mode)
                self.assertEqual(len(rows), 3)
                for chars, cells in zip(chars_rows, rows):
                    self.assertEqual(len(cells), 11)
                    self.assertEqual(cells[5].tag, 'Spacer')
                    self.assertEqual(cells[5].get(L+'keyWidth'), '6%p')
                    for char, key in zip(chars, cells[:5]+cells[6:]):
                        if char == ' ':
                            self.assertEqual(key.tag, 'Spacer')
                        else:
                            self.assertEqual(key.get(L+'keySpec'), r"\'" if char == "'" else char)
                            self.assertIsNone(key.get(L+'keyLabelFlags'))
                extras = {k.get(L+'keySpec'): k.get(L+'moreKeys')
                          for cells in rows for k in cells if k.get(L+'moreKeys')}
                self.assertEqual(extras, {'g': 'ğ', 's': 'ş', 'c': 'ç', 'o': 'ö', 'u': 'ü',
                                         'i': 'ı' if mode == 'alphabet' else 'İ', 'y': r'\?,/'})

    def test_overlay_only_changes_active_english_rows(self):
        for layout in LAYOUTS:
            with tempfile.TemporaryDirectory() as temp:
                res = Path(temp)
                (res/'rows_boo_ru.xml').write_text('Russian unchanged')
                apply_english(res, layout)
                self.assertEqual((res/'rows_boo_ru.xml').read_text(), 'Russian unchanged')
                self.assertIn(alphabet_rows(layout), (res/'rows_boo_next.xml').read_text())
                self.assertIn('@xml/row_boo_next4', (res/'rows_boo_next.xml').read_text())

    def test_bad_layout_fails_before_preparation_or_build_mutation(self):
        from prepare import prepare
        from build_pipeline import build
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            with self.assertRaises(ValueError):
                prepare(root, 'boo')
            with self.assertRaises(ValueError):
                build(root, root/'absent-sdk', layout='../dvorak')
            self.assertEqual(list(root.iterdir()), [])

    def test_shell_rejects_bad_options_before_sdk_or_output_access(self):
        env = dict(os.environ)
        env.pop('ANDROID_SDK_ROOT', None)
        for args in (['--layout', 'boo'], ['--layout'], ['--unknown'],
                     ['--layout', 'dvorak', '--layout', 'qwerty'], ['--clean', '--clean']):
            result = subprocess.run(['bash', str(ROOT/'build.sh'), *args], env=env,
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertIn('Usage:', result.stderr)
            self.assertNotIn('ANDROID_SDK_ROOT', result.stderr)
        help_result = subprocess.run(['bash', str(ROOT/'build.sh'), '--help'], env=env,
                                     capture_output=True, text=True)
        self.assertEqual(help_result.returncode, 0)
        self.assertIn('--layout qwerty|dvorak', help_result.stdout)

    def test_both_prepared_trees_labels_and_unchanged_shared_layers(self):
        from license_notices import without_generated_notices
        for layout, build in BUILDS.items():
            main = build/'source/app/src/main'
            res = main/'res'
            marker = ET.parse(res/'values/2thumbs_build.xml').find('string')
            self.assertEqual(marker.get('name'), 'two_thumbs_english_layout')
            self.assertEqual(marker.text, layout)
            for name, footer in (('rows_boo.xml', 'row_boo4'), ('rows_boo_next.xml', 'row_boo_next4')):
                text = (res/'xml'/name).read_text()
                self.assertIn(alphabet_rows(layout), text)
                self.assertIn('@xml/'+footer, text)
            self.assertIn('<item>English Split</item>', (res/'values/donottranslate.xml').read_text())
            settings = (main/'java/rkr/simplekeyboard/inputmethod/latin/settings/SettingsFragment.java').read_text()
            self.assertIn('Choose QWERTY Split, Dvorak Split or Russian Split', settings)
            picker = (main/'java/local/boo/keyboard/BooLayouts.java').read_text()
            expected = (ROOT/'BooLayouts.java').read_text().replace(
                'DEFAULT_ENGLISH_LAYOUT = "qwerty"', f'DEFAULT_ENGLISH_LAYOUT = "{layout}"')
            self.assertEqual(without_generated_notices(picker), expected)
        q = BUILDS['qwerty']/'source/app/src/main/res/xml'
        d = BUILDS['dvorak']/'source/app/src/main/res/xml'
        for name in ('rows_boo_ru.xml', 'rows_boo_next_nav.xml', 'rows_boo_next_symbols.xml',
                     'row_boo_next4.xml', 'keyboard_layout_set_qwerty.xml'):
            self.assertEqual((q/name).read_bytes(), (d/name).read_bytes(), name)

    def test_both_apks_embed_the_correct_layout_choice(self):
        tool = Path(os.environ['ANDROID_SDK_ROOT'])/'build-tools/35.0.0/aapt2'
        for layout, build in BUILDS.items():
            result = subprocess.run([str(tool), 'dump', 'resources', str(build/'aligned.apk')],
                                    capture_output=True, text=True, check=True)
            blocks = [block for block in result.stdout.split('resource ')
                      if 'string/two_thumbs_english_layout' in block]
            self.assertEqual(len(blocks), 1)
            self.assertIn('"'+layout+'"', blocks[0])

    def test_native_extra_choice_targets_in_both_built_variants(self):
        sdk = Path(os.environ['ANDROID_SDK_ROOT'])/'platforms/android-35/android.jar'
        for layout, build in BUILDS.items():
            cp = os.pathsep.join((str(build/'classes'), str(sdk)))
            with tempfile.TemporaryDirectory(prefix='2thumbs-layout-') as temp:
                root = Path(temp)
                stub = root/'android/text/TextUtils.java'
                stub.parent.mkdir(parents=True)
                stub.write_text('''package android.text; public class TextUtils {
 public static boolean isEmpty(CharSequence s){return s==null||s.length()==0;}
 public static boolean equals(CharSequence a,CharSequence b){
  return a==b||(a!=null&&b!=null&&a.toString().contentEquals(b));}
}''')
                subprocess.run(['javac', '--release', '11', '-cp', cp, '-d', temp,
                                str(stub), str(ROOT/'BooExtraLayoutTest.java')], check=True)
                result = subprocess.run(['java', '-cp', os.pathsep.join((temp, cp)), 'BooExtraLayoutTest',
                                         str(build/'source/app/src/main/res/xml'), layout],
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                print(layout+': '+result.stdout.strip())

    def test_dvorak_native_picker_host_matrix(self):
        from test_layout_options import STUBS, HOST
        source = BUILDS['dvorak']/'source/app/src/main/java/local/boo/keyboard/BooLayouts.java'
        with tempfile.TemporaryDirectory(prefix='2thumbs-dvorak-picker-') as temp:
            root = Path(temp)
            for name, text in STUBS.items():
                path = root/name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text)
            (root/'LayoutOptionsHostTest.java').write_text(HOST.replace('DEFAULT_DVORAK=false', 'DEFAULT_DVORAK=true'))
            subprocess.run(['javac', '--release', '11', '-d', temp,
                            *map(str, root.rglob('*.java')), str(source)], check=True)
            subprocess.run(['java', '-cp', temp, 'LayoutOptionsHostTest'], check=True)


if __name__ == '__main__':
    unittest.main()
