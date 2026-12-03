# SPDX-License-Identifier: Apache-2.0
from pathlib import Path
import string
from tempfile import TemporaryDirectory
import unittest
import xml.etree.ElementTree as ET

from english_letters import QWERTY, alphabet_rows, apply_english, SHIFTED_ELEMENTS
from d_layout import NS

ROOT = Path(__file__).parent
L = '{' + NS + '}'


def resolved_rows(text, mode='alphabet'):
    root = ET.fromstring(f'<merge xmlns:latin="{NS}">{text}</merge>')
    result = []
    for row in root.findall('Row'):
        cells = []
        for cell in row:
            if cell.tag == 'switch':
                case = cell.find('case')
                branch = case if mode in case.get(L+'keyboardLayoutSetElement').split('|') else cell.find('default')
                cell = list(branch)[0]
            cells.append(cell)
        result.append(cells)
    return result


class EnglishLayoutTest(unittest.TestCase):
    def test_exact_qwerty_order_every_case_and_split_geometry(self):
        self.assertEqual(QWERTY, ('qwertyuiop', "asdfghjkl'", ' zxcvbnm,.'))
        self.assertEqual(sorted(c for c in ''.join(QWERTY) if c.isalpha()), list(string.ascii_lowercase))
        for mode in ('alphabet', *SHIFTED_ELEMENTS.split('|')):
            rows = resolved_rows(alphabet_rows(), mode)
            self.assertEqual(len(rows), 3)
            for chars, cells in zip(QWERTY, rows):
                self.assertEqual(len(cells), 11)
                self.assertEqual(cells[5].tag, 'Spacer')
                self.assertEqual(cells[5].get(L+'keyWidth'), '6%p')
                cells = cells[:5] + cells[6:]
                for char, key in zip(chars, cells):
                    if char == ' ':
                        self.assertEqual(key.tag, 'Spacer')
                    else:
                        self.assertEqual(key.get(L+'keySpec'), r"\'" if char == "'" else char, (mode, char))
                        self.assertIsNone(key.get(L+'keyLabelFlags'))

    def test_existing_alternatives_and_plain_punctuation_are_preserved(self):
        text = alphabet_rows()
        self.assertNotIn('additionalMoreKeys', text)
        self.assertNotIn('keyHintLabel', text)
        for mode in ('alphabet', *SHIFTED_ELEMENTS.split('|')):
            keys = [k for row in resolved_rows(text, mode) for k in row if k.tag == 'Key']
            extras = {k.get(L+'keySpec'): k.get(L+'moreKeys') for k in keys if k.get(L+'moreKeys')}
            expected = {'g': 'ğ', 's': 'ş', 'c': 'ç', 'o': 'ö', 'u': 'ü', 'i': 'ı', 'y': r'\?,/'}
            if mode != 'alphabet':
                expected['i'] = 'İ'
            self.assertEqual(extras, expected)
            for key in keys:
                self.assertFalse(any(c.isdigit() for c in key.get(L+'moreKeys', '')))
            for char in (r"\'", ',', '.'):
                self.assertIsNone(next(k for k in keys if k.get(L+'keySpec') == char).get(L+'moreKeys'))
        from semantic_symbols import MORE_KEYS
        self.assertEqual(MORE_KEYS['-'], '—,_')

    def test_overlay_does_not_change_stock_russian_or_shared_footer(self):
        with TemporaryDirectory() as tmp:
            res = Path(tmp)
            untouched = ('rows_boo.xml', 'rows_boo_ru.xml', 'rowkeys_qwerty1.xml', 'row_boo_next4.xml')
            for name in untouched:
                (res/name).write_text('unchanged ' + name)
            apply_english(res)
            for name in untouched:
                self.assertEqual((res/name).read_text(), 'unchanged ' + name)
            self.assertIn(alphabet_rows(), (res/'rows_boo_next.xml').read_text())

    def test_built_active_and_template_rows_match_qwerty_with_separate_footers(self):
        res = ROOT/'build/source/app/src/main/res/xml'
        for name, footer in (('rows_boo_next.xml', 'row_boo_next4'), ('rows_boo.xml', 'row_boo4')):
            text = (res/name).read_text()
            self.assertIn(alphabet_rows(), text)
            self.assertIn('@xml/' + footer, text)
            self.assertNotIn('@xml/rowkeys_boo', text)
        self.assertFalse((res/'rowkeys_boo1.xml').exists())
        from russian_layout import alphabet_rows as russian_rows
        self.assertIn(russian_rows(), (res/'rows_boo_ru.xml').read_text())


if __name__ == '__main__':
    unittest.main()
