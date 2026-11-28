# SPDX-License-Identifier: Apache-2.0
from pathlib import Path
import string, unittest
import xml.etree.ElementTree as ET
from dvorak_letters import DVORAK, alphabet_rows, TURKISH_EXTRAS, SHIFTED_ELEMENTS
from d_layout import NS

class DvorakTest(unittest.TestCase):
    def test_standard_letter_positions_with_straight_apostrophe(self):
        self.assertEqual(DVORAK,("',.pyfgcrl",'aoeuidhtns',' qjkxbmwvz'))
        self.assertEqual(sorted(c for c in ''.join(DVORAK) if c.isalpha()),list(string.ascii_lowercase))
        self.assertTrue(all(len(r)==10 for r in DVORAK))

    def test_split_no_hints_and_letters_only_shift(self):
        text=alphabet_rows()
        root=ET.fromstring(f'<merge xmlns:latin="{NS}">{text}</merge>')
        self.assertEqual(len(root.findall('Row')),3)
        for row in root:
            self.assertEqual(list(row)[5].get('{'+NS+'}keyWidth'),'6%p')
        self.assertNotIn('keyHintLabel',text)
        # Only i has a case-specific choice. No base-key punctuation changes.
        switches=list(root.iter('switch'))
        self.assertEqual(len(switches),1)
        self.assertEqual(switches[0].find('case').get('{'+NS+'}keyboardLayoutSetElement'),SHIFTED_ELEMENTS)
        keys=list(root.find('Row'))
        for index,char in ((1,','),(2,'.')):
            self.assertEqual(keys[index].get('{'+NS+'}keySpec'),char)
            self.assertIsNone(keys[index].get('{'+NS+'}moreKeys'))
        template=Path(__file__).parent/'build/source/app/src/main/res/xml/rows_boo.xml'
        self.assertIn(alphabet_rows(),template.read_text())
        self.assertFalse(template.with_name('rowkeys_boo1.xml').exists())
        first=list(root.find('Row'))[0]
        self.assertEqual(first.get('{'+NS+'}keySpec'),r"\'")
        self.assertNotIn('additionalMoreKeys',text)
        for key in root.iter('Key'):
            spec=key.get('{'+NS+'}keySpec','')
            if spec.isalpha():
                self.assertIsNone(key.get('{'+NS+'}additionalMoreKeys'))
                self.assertFalse(any(c.isdigit() for c in key.get('{'+NS+'}moreKeys','')))
        shortcuts={k.get('{'+NS+'}keySpec'):k.get('{'+NS+'}moreKeys') for k in root.iter('Key')}
        self.assertEqual(shortcuts['y'],r'\?,/')
        for char in (r"\'", ',', '.'):
            self.assertIsNone(shortcuts[char],char)
        self.assertEqual({k:v for k,v in shortcuts.items() if k in TURKISH_EXTRAS},TURKISH_EXTRAS)
        from semantic_symbols import MORE_KEYS
        self.assertEqual(MORE_KEYS['-'],'—,_')

    def test_turkish_choices_resolve_for_every_native_case_without_changing_bases(self):
        L='{'+NS+'}'
        root=ET.fromstring(f'<merge xmlns:latin="{NS}">{alphabet_rows()}</merge>')
        shifted=('alphabetManualShifted','alphabetAutomaticShifted','alphabetShiftLocked')
        for mode in ('alphabet',)+shifted:
            keys=[]
            for r in root:
                for cell in r:
                    if cell.tag=='switch':
                        case=cell.find('case')
                        branch=case if mode in case.get(L+'keyboardLayoutSetElement').split('|') else cell.find('default')
                        cell=list(branch)[0]
                    if cell.tag=='Key': keys.append(cell)
            self.assertEqual([k.get(L+'keySpec') for k in keys],
                             [r"\'" if c=="'" else c for c in ''.join(DVORAK) if c!=' '])
            extras={k.get(L+'keySpec'):k.get(L+'moreKeys') for k in keys if k.get(L+'moreKeys')}
            expected=dict(TURKISH_EXTRAS, y=r'\?,/')
            if mode in shifted: expected['i']='İ'
            self.assertEqual(extras,expected,mode)
            self.assertTrue(all(k.get(L+'keyLabelFlags') is None for k in keys))
        # Stock layouts, Russian and the shared template are not targets of this overlay.
        from tempfile import TemporaryDirectory
        from dvorak_letters import apply_dvorak
        with TemporaryDirectory() as tmp:
            res=Path(tmp)
            untouched=('rows_boo.xml','rows_boo_ru.xml','rowkeys_qwerty1.xml')
            for name in untouched: (res/name).write_text('unchanged '+name)
            apply_dvorak(res)
            for name in untouched: self.assertEqual((res/name).read_text(),'unchanged '+name)
            self.assertIn(alphabet_rows(),(res/'rows_boo_next.xml').read_text())

    def test_generated_dvorak_and_template_have_separate_footers(self):
        res=Path(__file__).parent/'build/source/app/src/main/res/xml'
        self.assertIn(alphabet_rows(),(res/'rows_boo_next.xml').read_text())
        self.assertIn('@xml/row_boo_next4',(res/'rows_boo_next.xml').read_text())
        self.assertNotIn('@xml/rowkeys_boo',(res/'rows_boo_next.xml').read_text())
        self.assertIn('@xml/row_boo4',(res/'rows_boo.xml').read_text())

if __name__=='__main__':unittest.main()
