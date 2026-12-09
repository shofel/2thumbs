# SPDX-License-Identifier: Apache-2.0
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET

ROOT=Path(__file__).parent
A='{http://schemas.android.com/apk/res/android}'

class BrandingTest(unittest.TestCase):
    def test_visible_name_every_locale_and_stable_android_identity(self):
        main=ROOT/'build/source/app/src/main'
        manifest=ET.parse(main/'AndroidManifest.xml').getroot()
        self.assertEqual(manifest.get('package'),'local.boo.keyboard')
        self.assertEqual(manifest.get(A+'versionCode'),'44')
        self.assertEqual(manifest.get(A+'versionName'),'6.7-2thumbs.44')
        names=[]
        for path in (main/'res').glob('values*/*.xml'):
            for e in ET.parse(path).getroot().findall('string'):
                if e.get('name')=='english_ime_name':names.append(e.text)
        self.assertTrue(names)
        self.assertEqual(set(names),{'2Thumbs Keyboard'})
        activity=next(e for e in manifest.iter('activity') if e.get(A+'name')=='.LayoutTestActivity')
        self.assertEqual(activity.get(A+'label'),'2Thumbs typing test')
        self.assertEqual(activity.get(A+'permission'),'android.permission.DUMP')

    def test_split_only_picker_and_unsigned_build_do_not_access_signing_keys(self):
        picker=(ROOT/'BooLayouts.java').read_text()
        self.assertIn('setTitle("2Thumbs layouts")',picker)
        self.assertIn('new String[]{"QWERTY Split", "Dvorak Split", "Russian Split"}',picker)
        settings=(ROOT/'build/source/app/src/main/java/rkr/simplekeyboard/inputmethod/latin/settings/SettingsFragment.java').read_text()
        self.assertIn('setTitle("2Thumbs layouts")',settings)
        script=(ROOT/'build.sh').read_text()
        self.assertIn('ARTIFACT=2thumbs-unsigned.apk',script)
        self.assertIn('"$ROOT/dist/$ARTIFACT"',script)
        for forbidden in ('keytool', 'apksigner', '--ks-pass', 'signing/'):
            self.assertNotIn(forbidden,script)
        self.assertIn('zipalign" -c -p 4',script)
        self.assertNotIn('adb ',script)

if __name__=='__main__':unittest.main()
