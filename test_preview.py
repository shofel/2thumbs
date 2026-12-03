# SPDX-License-Identifier: Apache-2.0
"""Compiled Preview checks: build both ordinary and both --preview choices first."""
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
from preview_identity import A, BASE_PACKAGE, PREVIEW_PACKAGE, PREVIEW_LABEL, apply_preview_identity

ROOT = Path(__file__).resolve().parent


def files(root):
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob('*') if p.is_file()}


class PreviewIdentityTest(unittest.TestCase):
    def fixture(self, root):
        main = root/'app/src/main'
        (main/'res/values-ru').mkdir(parents=True)
        (main/'res/values').mkdir()
        (main/'java').mkdir()
        (main/'AndroidManifest.xml').write_text('''<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="local.boo.keyboard" android:versionCode="44" android:versionName="6.7-2thumbs.44">
<uses-sdk android:minSdkVersion="24" android:targetSdkVersion="35"/>
<application android:label="@string/english_ime_name"><service android:name=".latin.LatinIME" android:label="@string/english_ime_name"/>
<activity android:name=".latin.settings.SettingsActivity" android:label="@string/english_ime_name"/></application></manifest>''')
        for locale in ('values', 'values-ru'):
            (main/f'res/{locale}/strings.xml').write_text('<resources><string name="english_ime_name">2Thumbs Keyboard</string></resources>')
        (main/'java/Example.java').write_text('package local.boo.keyboard; import local.boo.keyboard.R;')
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

    def test_namespace_gradle_and_localized_resource_labels_change_together(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            main = self.fixture(root)
            apply_preview_identity(root)
            manifest = ET.parse(main/'AndroidManifest.xml').getroot()
            self.assertEqual(manifest.get('package'), PREVIEW_PACKAGE)
            self.assertEqual(manifest.get(A+'versionName'), '6.7-2thumbs.44.preview')
            self.assertEqual(manifest.find('application').get(A+'label'), '@string/english_ime_name')
            self.assertIn('import local.boo.keyboard.preview.R;', (main/'java/Example.java').read_text())
            for path in (main/'res').glob('values*/strings.xml'):
                self.assertEqual(ET.parse(path).find("string[@name='english_ime_name']").text, PREVIEW_LABEL)
            gradle = (root/'app/build.gradle').read_text()
            for expected in ('compileSdk 35', 'targetSdkVersion 35', 'versionCode 44',
                             'versionName "6.7-2thumbs.44.preview"',
                             'applicationId "local.boo.keyboard.preview"',
                             "namespace 'local.boo.keyboard.preview'"):
                self.assertIn(expected, gradle)
            before = files(root)
            with self.assertRaises(AssertionError):
                apply_preview_identity(root)
            self.assertEqual(files(root), before)

    def test_bad_labels_or_gradle_fail_before_partial_rewrite(self):
        for invalid in ('label', 'gradle', 'resource'):
            with self.subTest(invalid=invalid), tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                main = self.fixture(root)
                if invalid == 'label':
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
                    apply_preview_identity(root)
                self.assertEqual(files(root), before)

    def test_shell_rejects_duplicate_preview_without_sdk_or_output_access(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            shutil.copyfile(ROOT/'build.sh', root/'build.sh')
            env = dict(os.environ)
            env.pop('ANDROID_SDK_ROOT', None)
            result = subprocess.run(['bash', root/'build.sh', '--preview', '--preview'],
                                    env=env, text=True, capture_output=True)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(set(p.name for p in root.iterdir()), {'build.sh'})


class BuiltPreviewTest(unittest.TestCase):
    def test_namespaces_classes_localized_labels_and_ordinary_geometry(self):
        for layout in ('qwerty', 'dvorak'):
            b = ROOT/'build/preview'/layout
            main = b/'source/app/src/main'
            manifest = ET.parse(main/'AndroidManifest.xml').getroot()
            self.assertEqual(manifest.get('package'), PREVIEW_PACKAGE)
            self.assertEqual(manifest.get(A+'versionCode'), '44')
            self.assertEqual(manifest.get(A+'versionName'), '6.7-2thumbs.44.preview')
            self.assertEqual(manifest.find('uses-sdk').attrib, {A+'minSdkVersion': '24', A+'targetSdkVersion': '35'})
            self.assertEqual({e.get(A+'name') for e in manifest.findall('uses-permission')}, {'android.permission.VIBRATE'})
            for path in main.rglob('*'):
                if path.is_file() and path.suffix in ('.java', '.xml'):
                    self.assertIsNone(re.search(r'local\.boo\.keyboard(?!\.preview)', path.read_text()), str(path))
            self.assertIn('package '+PREVIEW_PACKAGE+';', (b/'gen/local/boo/keyboard/preview/R.java').read_text())
            for name in ('R', 'BooLayouts', 'BooBootLanguage', 'LayoutTestActivity', 'latin/LatinIME',
                         'latin/settings/SettingsActivity', 'latin/utils/SubtypeLocaleUtils'):
                self.assertTrue((b/'classes/local/boo/keyboard/preview'/f'{name}.class').is_file(), name)
            self.assertFalse((b/'classes/local/boo/keyboard/R.class').exists())
            localized = [s for p in (main/'res').glob('values*/*.xml')
                         for s in ET.parse(p).getroot().findall("string[@name='english_ime_name']")]
            self.assertGreater(len(localized), 0)  # App brand can fall back to the base resource.
            self.assertEqual({s.text for s in localized}, {PREVIEW_LABEL})
            ordinary = ROOT/'build' if layout == 'qwerty' else ROOT/'build/dvorak'
            original = ordinary/'source/app/src/main'
            normal = ET.parse(original/'AndroidManifest.xml').getroot()
            self.assertEqual(normal.get('package'), BASE_PACKAGE)
            self.assertEqual(normal.get(A+'versionName'), '6.7-2thumbs.44')
            for path in (original/'res/xml').glob('*boo*.xml'):
                self.assertEqual((main/'res/xml'/path.name).read_bytes(), path.read_bytes(), path.name)

    def test_compiled_apks_resource_labels_and_preview_metadata(self):
        tool = Path(os.environ['ANDROID_SDK_ROOT'])/'build-tools/35.0.0/aapt2'
        for layout in ('qwerty', 'dvorak'):
            apk = ROOT/'dist'/f'2thumbs-preview-{layout}-unsigned.apk'
            badging = subprocess.run([tool, 'dump', 'badging', apk], capture_output=True, text=True, check=True).stdout
            self.assertIn("package: name='local.boo.keyboard.preview' versionCode='44' versionName='6.7-2thumbs.44.preview'", badging)
            for expected in ("application-label:'2Thumbs Preview'", "application-label-ru:'2Thumbs Preview'",
                             "minSdkVersion:'24'", "targetSdkVersion:'35'"):
                self.assertIn(expected, badging)
            self.assertNotIn('android.permission.INTERNET', badging)
            xml = subprocess.run([tool, 'dump', 'xmltree', apk, '--file', 'AndroidManifest.xml'],
                                 capture_output=True, text=True, check=True).stdout
            resources = subprocess.run([tool, 'dump', 'resources', apk], capture_output=True, text=True, check=True).stdout
            self.assertIn('Package name='+PREVIEW_PACKAGE, resources)
            label_id = re.search(r'resource (0x[0-9a-f]+) string/english_ime_name', resources).group(1)
            components = re.split(r'\n\s*E: ', xml)
            for element, name in (('application', None), ('service', '.latin.LatinIME'),
                                  ('activity', '.latin.settings.SettingsActivity')):
                matches = [c for c in components if c.startswith(element+' ')
                           and (name is None or '"'+name+'"' in c or '"'+PREVIEW_PACKAGE+name+'"' in c)]
                self.assertEqual(len(matches), 1, (element, name))
                self.assertRegex(matches[0], r'android:label\([^\n]*=@'+label_id+r'\b')
            method = subprocess.run([tool, 'dump', 'xmltree', apk, '--file', 'res/xml/method.xml'],
                                    capture_output=True, text=True, check=True).stdout
            self.assertIn('"'+PREVIEW_PACKAGE+'.latin.settings.SettingsActivity"', method)
            localized = [line.split(':', 1)[1] for line in badging.splitlines()
                         if line.startswith('application-label')]
            self.assertGreater(len(localized), 1)
            self.assertEqual(set(localized), {"'2Thumbs Preview'"})
            with zipfile.ZipFile(apk) as archive:
                dex = b''.join(archive.read(n) for n in archive.namelist() if n.endswith('.dex'))
            for name in ('R', 'BooLayouts', 'latin/LatinIME', 'latin/settings/SettingsActivity',
                         'latin/utils/LocaleResourceUtils'):
                self.assertIn(('Llocal/boo/keyboard/preview/'+name+';').encode(), dex)
                self.assertNotIn(('Llocal/boo/keyboard/'+name+';').encode(), dex)
            block = next(b for b in resources.split('resource ') if 'string/two_thumbs_english_layout' in b)
            self.assertIn('"'+layout+'"', block)


@unittest.skipUnless(os.environ.get('RUN_ANDROID_BUILD_TESTS') == '1', 'opt-in real Android toolchain')
class PreviewIsolationTest(unittest.TestCase):
    def test_shell_switches_and_clean_preserve_other_variants_byte_for_byte(self):
        def identity(paths):
            return {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
        ordinary = [ROOT/'dist/2thumbs-unsigned.apk', ROOT/'dist/2thumbs-dvorak-unsigned.apk']
        ordinary += list((ROOT/'build/stage-cache').glob('*.json'))
        ordinary += list((ROOT/'build/dvorak/stage-cache').glob('*.json'))
        self.assertEqual(len(ordinary), 14)
        original = identity(ordinary)
        previews = {layout: ROOT/'build/preview'/layout for layout in ('qwerty', 'dvorak')}
        for layout in ('qwerty', 'dvorak', 'qwerty'):
            result = subprocess.run(['bash', ROOT/'build.sh', '--preview', '--layout', layout],
                                    capture_output=True, text=True, check=True)
            self.assertEqual(result.stdout.count(': cached'), 6, result.stdout)
            self.assertEqual(identity(ordinary), original)
        for selected, other in (('qwerty', 'dvorak'), ('dvorak', 'qwerty')):
            protected = list((previews[other]/'stage-cache').glob('*.json'))
            protected += [previews[other]/'aligned.apk', ROOT/'dist'/f'2thumbs-preview-{other}-unsigned.apk']
            self.assertEqual(len(protected), 8)
            before = identity(protected)
            for name in ('stage-cache', 'source', 'gen', 'classes', 'dex'):
                path = previews[selected]/name
                self.assertEqual(path.resolve(), path.absolute())
            result = subprocess.run(['bash', ROOT/'build.sh', '--preview', '--clean', '--layout', selected],
                                    capture_output=True, text=True, check=True)
            self.assertNotIn(': cached', result.stdout)
            self.assertEqual(identity(ordinary), original)
            self.assertEqual(identity(protected), before)
