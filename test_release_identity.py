# SPDX-License-Identifier: Apache-2.0
"""Release identity checks: computed identity, failure atomicity, shell rejection."""
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile
from preview_identity import A, apply_preview_identity
from release_identity import RELEASE_PACKAGE, RELEASE_LABEL, apply_release_identity

ROOT = Path(__file__).resolve().parent


def files(root):
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob('*') if p.is_file()}


class ReleaseIdentityTest(unittest.TestCase):
    def fixture(self, root):
        main = root/'app/src/main'
        for directory in ('res/values', 'res/values-ru', 'java'):
            (main/directory).mkdir(parents=True)
        (main/'AndroidManifest.xml').write_text('''<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="local.boo.keyboard" android:versionCode="44" android:versionName="6.7-2thumbs.44">
<uses-sdk android:minSdkVersion="24" android:targetSdkVersion="35"/>
<application android:label="@string/english_ime_name"><service android:name=".latin.LatinIME" android:label="@string/english_ime_name"/>
<activity android:name=".latin.settings.SettingsActivity" android:label="@string/english_ime_name"/>
<activity android:name=".LayoutTestActivity" android:label="2Thumbs typing test"/></application></manifest>''')
        for locale in ('values', 'values-ru'):
            (main/f'res/{locale}/strings.xml').write_text(
                '<resources><string name="english_ime_name">2Thumbs Keyboard</string></resources>')
        (main/'java/Example.java').write_text('package local.boo.keyboard; import local.boo.keyboard.R;')
        (main/'java/Snippets.java').write_text('package local.boo.keyboard;\n'
            '// Modified by 2Thumbs contributors: see NOTICE.\nclass Snippets { String t = "2Thumbs layouts"; }')
        (root/'app/build.gradle').write_text('''android {
 applicationId "local.boo.keyboard"
 namespace 'local.boo.keyboard'
 compileSdk 37
 minSdkVersion 24
 targetSdkVersion 37
 versionCode 148
 versionName "6.7"
}''')
        return main

    def test_release_identity_renames_code_and_normalizes_brand(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            main = self.fixture(root)
            apply_release_identity(root)
            manifest = ET.parse(main/'AndroidManifest.xml').getroot()
            self.assertEqual(manifest.get('package'), RELEASE_PACKAGE)
            self.assertEqual(manifest.get(A+'versionCode'), '45')
            self.assertEqual(manifest.get(A+'versionName'), '6.7-2thumbs.45')
            self.assertEqual(manifest.find('uses-sdk').attrib,
                             {A+'minSdkVersion': '24', A+'targetSdkVersion': '35'})
            self.assertEqual(manifest.find('application').get(A+'label'), '@string/english_ime_name')
            self.assertEqual(manifest.find("application/activity[@" + A + "name='.LayoutTestActivity']").get(A+'label'),
                             '2thumbs typing test')
            self.assertEqual('package com.twothumbs; import com.twothumbs.R;',
                             (main/'java/Example.java').read_text())
            snippets = (main/'java/Snippets.java').read_text()
            self.assertNotIn('2Thumbs', snippets)
            self.assertIn('// Modified by 2thumbs contributors: see NOTICE.', snippets)
            self.assertIn('"2thumbs layouts"', snippets)
            for locale in ('values', 'values-ru'):
                strings = ET.parse(main/f'res/{locale}/strings.xml').getroot()
                self.assertEqual(strings.find("string[@name='english_ime_name']").text, RELEASE_LABEL)
            gradle = (root/'app/build.gradle').read_text()
            for expected in ('applicationId "com.twothumbs"', "namespace 'com.twothumbs'",
                             'compileSdk 35', 'targetSdkVersion 35', 'versionCode 45',
                             'versionName "6.7-2thumbs.45"'):
                self.assertIn(expected, gradle, expected)
            before = files(root)
            with self.assertRaises(AssertionError):
                apply_release_identity(root)
            self.assertEqual(files(root), before)

    def test_bad_input_fails_before_partial_rewrite(self):
        for invalid in ('version', 'preview', 'label', 'gradle', 'resource'):
            with self.subTest(invalid=invalid), tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                main = self.fixture(root)
                if invalid == 'version':
                    path = main/'AndroidManifest.xml'
                    path.write_text(path.read_text().replace('6.7-2thumbs.44', '6.7-2thumbs.43'))
                elif invalid == 'preview':
                    apply_preview_identity(root)
                elif invalid == 'label':
                    path = main/'AndroidManifest.xml'
                    path.write_text(path.read_text().replace('@string/english_ime_name', 'literal'))
                elif invalid == 'gradle':
                    path = root/'app/build.gradle'
                    path.write_text(path.read_text().replace('versionCode 148', ''))
                else:
                    for path in (main/'res').glob('values*/strings.xml'):
                        path.write_text('<resources/>')
                before = files(root)
                with self.assertRaises(AssertionError):
                    apply_release_identity(root)
                self.assertEqual(files(root), before)

    def test_shell_rejects_conflicting_release_flags_without_sdk_or_output_access(self):
        for flags in (('--release', '--preview'), ('--preview', '--release'),
                      ('--release', '--release'), ('--release', '--preview', '--clean')):
            with self.subTest(flags=flags), tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                shutil.copyfile(ROOT/'build.sh', root/'build.sh')
                env = dict(os.environ)
                env.pop('ANDROID_SDK_ROOT', None)
                result = subprocess.run(['bash', root/'build.sh', *flags],
                                        env=env, text=True, capture_output=True)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(set(p.name for p in root.iterdir()), {'build.sh'})


class BuiltReleaseTest(unittest.TestCase):
    def setUp(self):
        if not all((ROOT/'build/release'/layout/'aligned.apk').is_file()
                   for layout in ('qwerty', 'dvorak')):
            self.skipTest('build/release trees not built yet')

    def test_namespaces_classes_localized_labels_and_ordinary_geometry(self):
        for layout in ('qwerty', 'dvorak'):
            b = ROOT/'build/release'/layout
            main = b/'source/app/src/main'
            manifest = ET.parse(main/'AndroidManifest.xml').getroot()
            self.assertEqual(manifest.get('package'), RELEASE_PACKAGE)
            self.assertEqual(manifest.get(A+'versionCode'), '45')
            self.assertEqual(manifest.get(A+'versionName'), '6.7-2thumbs.45')
            self.assertEqual(manifest.find('uses-sdk').attrib, {A+'minSdkVersion': '24', A+'targetSdkVersion': '35'})
            self.assertEqual({e.get(A+'name') for e in manifest.findall('uses-permission')}, {'android.permission.VIBRATE'})
            for path in main.rglob('*'):
                if path.is_file() and path.suffix in ('.java', '.xml'):
                    text = path.read_text()
                    self.assertIsNone(re.search(r'local\.boo\.keyboard', text), str(path))
                    self.assertNotIn('2Thumbs', text, str(path))
            self.assertIn('package '+RELEASE_PACKAGE+';', (b/'gen/com/twothumbs/R.java').read_text())
            for name in ('R', 'BooLayouts', 'BooBootLanguage', 'LayoutTestActivity', 'latin/LatinIME',
                         'latin/settings/SettingsActivity', 'latin/utils/SubtypeLocaleUtils'):
                self.assertTrue((b/'classes/com/twothumbs'/f'{name}.class').is_file(), name)
            self.assertFalse((b/'classes/local/boo/keyboard/R.class').exists())
            localized = [s for p in (main/'res').glob('values*/*.xml')
                         for s in ET.parse(p).getroot().findall("string[@name='english_ime_name']")]
            self.assertGreater(len(localized), 0)  # App brand can fall back to the base resource.
            self.assertEqual({s.text for s in localized}, {RELEASE_LABEL})
            ordinary = ROOT/'build' if layout == 'qwerty' else ROOT/'build/dvorak'
            original = ordinary/'source/app/src/main'
            normal = ET.parse(original/'AndroidManifest.xml').getroot()
            self.assertEqual(normal.get('package'), 'local.boo.keyboard')
            self.assertEqual(normal.get(A+'versionName'), '6.7-2thumbs.44')
            for path in (original/'res/xml').glob('*boo*.xml'):
                released = (main/'res/xml'/path.name).read_text()
                original_text = path.read_text()
                if '2Thumbs' in original_text:
                    # Branding comments are normalized; geometry must not move.
                    self.assertEqual(released, original_text.replace('2Thumbs', '2thumbs'), path.name)
                else:
                    self.assertEqual((main/'res/xml'/path.name).read_bytes(), path.read_bytes(), path.name)

    def test_compiled_apks_resource_labels_and_release_metadata(self):
        apks = [ROOT/'dist'/f'2thumbs-release-{layout}-unsigned.apk' for layout in ('qwerty', 'dvorak')]
        if not all(apk.is_file() for apk in apks):
            self.skipTest('dist release APKs not built yet')
        tool = Path(os.environ['ANDROID_SDK_ROOT'])/'build-tools/35.0.0/aapt2'
        for layout, apk in zip(('qwerty', 'dvorak'), apks):
            badging = subprocess.run([tool, 'dump', 'badging', apk], capture_output=True, text=True, check=True).stdout
            self.assertIn("package: name='com.twothumbs' versionCode='45' versionName='6.7-2thumbs.45'", badging)
            for expected in ("application-label:'2thumbs'", "application-label-ru:'2thumbs'",
                             "minSdkVersion:'24'", "targetSdkVersion:'35'"):
                self.assertIn(expected, badging)
            self.assertNotIn('android.permission.INTERNET', badging)
            xml = subprocess.run([tool, 'dump', 'xmltree', apk, '--file', 'AndroidManifest.xml'],
                                 capture_output=True, text=True, check=True).stdout
            resources = subprocess.run([tool, 'dump', 'resources', apk], capture_output=True, text=True, check=True).stdout
            self.assertIn('Package name='+RELEASE_PACKAGE, resources)
            label_id = re.search(r'resource (0x[0-9a-f]+) string/english_ime_name', resources).group(1)
            components = re.split(r'\n\s*E: ', xml)
            for element, name in (('application', None), ('service', '.latin.LatinIME'),
                                  ('activity', '.latin.settings.SettingsActivity')):
                matches = [c for c in components if c.startswith(element+' ')
                           and (name is None or '"'+name+'"' in c or '"'+RELEASE_PACKAGE+name+'"' in c)]
                self.assertEqual(len(matches), 1, (element, name))
                self.assertRegex(matches[0], r'android:label\([^\n]*=@'+label_id+r'\b')
            method = subprocess.run([tool, 'dump', 'xmltree', apk, '--file', 'res/xml/method.xml'],
                                    capture_output=True, text=True, check=True).stdout
            self.assertIn('"'+RELEASE_PACKAGE+'.latin.settings.SettingsActivity"', method)
            localized = [line.split(':', 1)[1] for line in badging.splitlines()
                         if line.startswith('application-label')]
            self.assertGreater(len(localized), 1)
            self.assertEqual(set(localized), {"'"+RELEASE_LABEL+"'"})
            with zipfile.ZipFile(apk) as archive:
                dex = b''.join(archive.read(n) for n in archive.namelist() if n.endswith('.dex'))
            for name in ('R', 'BooLayouts', 'latin/LatinIME', 'latin/settings/SettingsActivity',
                         'latin/utils/LocaleResourceUtils'):
                self.assertIn(('Lcom/twothumbs/'+name+';').encode(), dex)
                self.assertNotIn(('Llocal/boo/keyboard/'+name+';').encode(), dex)
            block = next(b for b in resources.split('resource ') if 'string/two_thumbs_english_layout' in b)
            self.assertIn('"'+layout+'"', block)


@unittest.skipUnless(os.environ.get('RUN_ANDROID_BUILD_TESTS') == '1', 'opt-in real Android toolchain')
class ReleaseIsolationTest(unittest.TestCase):
    def test_shell_switches_and_clean_preserve_other_variants_byte_for_byte(self):
        def identity(paths):
            return {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
        ordinary = [ROOT/'dist/2thumbs-unsigned.apk', ROOT/'dist/2thumbs-dvorak-unsigned.apk']
        previews = [ROOT/'dist'/f'2thumbs-preview-{layout}-unsigned.apk' for layout in ('qwerty', 'dvorak')]
        release = [ROOT/'dist'/f'2thumbs-release-{layout}-unsigned.apk' for layout in ('qwerty', 'dvorak')]
        existing = [p for p in ordinary+previews+release if p.is_file()]
        before = identity(existing)
        for layout in ('qwerty', 'dvorak'):
            subprocess.run(['bash', ROOT/'build.sh', '--release', '--layout', layout],
                           capture_output=True, text=True, check=True)
        self.assertEqual(identity(existing), before)


if __name__ == '__main__':
    unittest.main()
