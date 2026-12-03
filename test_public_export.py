# SPDX-License-Identifier: Apache-2.0
"""Public-boundary and license-delivery regression tests; no signing/device IO."""
from pathlib import Path
import tarfile
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile

from license_notices import MARKER, snapshot, annotate_changes, without_generated_notices

ROOT = Path(__file__).resolve().parent


class LicenseNoticeTest(unittest.TestCase):
    def test_golden_normalization_ignores_only_inserted_notice_lines(self):
        java = '// SPDX-License-Identifier: Apache-2.0\n/* Copyright original */\nclass Original {}\n'
        xml = '<merge><Row/></merge>\n'
        self.assertEqual(without_generated_notices('// ' + MARKER + '\n' + java), java)
        marked = '<!-- ' + MARKER + ' -->\n<!-- SPDX-License-Identifier: Apache-2.0 -->\n' + xml
        self.assertEqual(without_generated_notices(marked), xml)
        self.assertNotEqual(without_generated_notices(marked.replace('Row', 'Key')), xml)

    def test_modified_and_added_files_keep_notices_and_xml_declaration(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            java = root / 'Example.java'
            java.write_text('/* Copyright original author; Apache License 2.0 */\nclass Old {}\n')
            xml = root / 'old.xml'
            xml.write_text('<?xml version="1.0" encoding="utf-8"?>\n<!-- Copyright original -->\n<resources/>')
            unchanged = root / 'same.java'
            unchanged.write_text('// original unchanged\n')
            before = snapshot(root)
            java.write_text(java.read_text().replace('Old', 'New'))
            xml.write_text(xml.read_text().replace('<resources/>', '<resources><string name="x">x</string></resources>'))
            added = root / 'new.xml'
            added.write_text('<resources/>')
            (root / 'app/src/main/res').mkdir(parents=True)
            annotate_changes(root, before)
            self.assertIn(MARKER, java.read_text())
            self.assertIn('/* Copyright original author; Apache License 2.0 */', java.read_text())
            self.assertEqual(unchanged.read_bytes(), before[Path('same.java')])
            self.assertTrue(xml.read_text().startswith('<?xml'))
            self.assertIn('Copyright original', xml.read_text())
            for path in (xml, added):
                ET.parse(path)
                self.assertIn(MARKER, path.read_text())
            self.assertIn('SPDX-License-Identifier: Apache-2.0', added.read_text())
            self.assertIn((ROOT/'LICENSE').read_text(),
                          (root/'app/src/main/res/raw/third_party_licenses.txt').read_text())

    def test_archive_only_boo_data_and_signing_inputs_are_absent(self):
        for name in ('saved', 'evidence', 'signing'):
            self.assertFalse((ROOT/name).exists(), name)
        prepare = (ROOT/'prepare.py').read_text()
        self.assertNotIn(',.ucvqfdly', prepare)
        self.assertNotIn('rowkeys_boo', prepare)
        self.assertIn('alphabet_rows(layout)', prepare)
        script = (ROOT/'build.sh').read_text()
        for forbidden in ('keytool', 'apksigner', '--ks-pass', 'adb '):
            self.assertNotIn(forbidden, script)


@unittest.skipUnless((ROOT/'build/aligned.apk').is_file(), 'build first for source/APK inspection')
class BuiltPublicExportTest(unittest.TestCase):
    def test_full_license_and_notice_are_in_unsigned_apk(self):
        expected = (ROOT/'NOTICE').read_text() + '\n\n' + (ROOT/'LICENSE').read_text()
        with zipfile.ZipFile(ROOT/'build/aligned.apk') as apk:
            self.assertEqual(apk.read('res/raw/third_party_licenses.txt').decode(), expected)
            self.assertFalse(any(p.startswith('META-INF/') and p.endswith(('.RSA','.DSA','.EC'))
                                 for p in apk.namelist()))
        for phrase in ('Apache License', 'Version 2.0', 'END OF TERMS AND CONDITIONS'):
            self.assertIn(phrase, expected)

    def test_original_headers_are_retained_and_all_changed_files_are_marked(self):
        source = ROOT/'build/source'
        with tarfile.open(ROOT/'build/upstream.tar.gz') as archive:
            prefix = archive.getnames()[0].split('/')[0] + '/'
            original = {p.name[len(prefix):]: archive.extractfile(p).read()
                        for p in archive.getmembers() if p.isfile()
                        and Path(p.name).suffix in ('.java','.xml','.gradle')}
        changed = 0
        for relative, old in original.items():
            path = source/relative
            self.assertTrue(path.is_file(), relative)
            data = path.read_bytes()
            if data == old:
                continue
            changed += 1
            text = data.decode()
            self.assertIn(MARKER, text, relative)
            # The initial upstream copyright/license block must survive verbatim.
            old_text = old.decode()
            start = old_text.find('/*')
            end = old_text.find('*/', start) if start >= 0 else -1
            if start >= 0 and end >= start:
                self.assertIn(old_text[start:end+2], text, relative)
            if relative.endswith('.xml'):
                ET.parse(path)
        self.assertGreater(changed, 100)

    def test_no_internet_permission_and_diagnostic_requires_dump(self):
        manifest = ET.parse(ROOT/'build/source/app/src/main/AndroidManifest.xml').getroot()
        a = '{http://schemas.android.com/apk/res/android}'
        permissions = {p.get(a+'name') for p in manifest.findall('uses-permission')}
        self.assertEqual(permissions, {'android.permission.VIBRATE'})
        diagnostic = next(p for p in manifest.iter('activity') if p.get(a+'name') == '.LayoutTestActivity')
        self.assertEqual(diagnostic.get(a+'permission'), 'android.permission.DUMP')


if __name__ == '__main__':
    unittest.main()
