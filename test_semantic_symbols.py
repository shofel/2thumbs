# SPDX-License-Identifier: Apache-2.0
from pathlib import Path
import string, unittest
import xml.etree.ElementTree as ET
from d_layout import NS,row,symbols_rows
from semantic_symbols import LEFT,RIGHT,MORE_KEYS,symbols_semantic_rows

L='{'+NS+'}'
def cell(text):return ET.fromstring(f'<merge xmlns:latin="{NS}">{text}</merge>')[0]
def character(spec):return spec[1:] if len(spec)==2 and spec[0]=='\\' else spec

class SemanticSymbolsTest(unittest.TestCase):
    def test_semantic_halves_not_number_shift_order(self):
        self.assertEqual(LEFT,('+-*=%',';:?,.','@#$₽§'))
        self.assertEqual(RIGHT,('()[]"', "{}<>'", '!|/\\`'))
        self.assertEqual(MORE_KEYS,{'-':'—,_','₽':'&,^','|':'~'})
        rows=symbols_semantic_rows()
        for r in rows:self.assertEqual(len(r),10)
        for r,expected in zip(rows,LEFT):
            self.assertEqual(''.join(character(cell(k).get(L+'keySpec','')) for k in r[:5]),expected)

    def test_minus_prefers_em_dash_then_underscore(self):
        minus=cell(symbols_semantic_rows()[0][1])
        self.assertEqual(character(minus.get(L+'keySpec')),'-')
        # Inward-first native placement consumes this order: - then — then _.
        self.assertEqual(minus.get(L+'moreKeys'),'—,_')

    def test_pipe_popup_follows_pipe_and_section_stays_left_bottom(self):
        rows=symbols_semantic_rows()
        pipe=cell(rows[2][6]);section=cell(rows[2][4])
        self.assertEqual(character(pipe.get(L+'keySpec')),'|')
        self.assertEqual(pipe.get(L+'moreKeys'),'~')
        self.assertEqual(character(section.get(L+'keySpec')),'§')
        self.assertIsNone(section.get(L+'moreKeys'))

    def test_all_ascii_punctuation_once_in_main_or_popups(self):
        actual=[]
        for row in symbols_semantic_rows():
            for text in row:
                k=cell(text)
                if k.tag=='Spacer':continue
                actual.append(character(k.get(L+'keySpec')))
                if k.get(L+'moreKeys'):actual.extend(k.get(L+'moreKeys').split(','))
        self.assertEqual(sorted(actual),sorted(string.punctuation+'§₽—'))
        self.assertEqual(len(actual),len(set(actual)))

    def test_right_rows_and_quote_column_have_the_requested_order(self):
        rows=symbols_semantic_rows()
        for i,expected in enumerate(RIGHT):
            actual=''.join(' ' if cell(k).tag=='Spacer' else
                           character(cell(k).get(L+'keySpec')) for k in rows[i][5:])
            self.assertEqual(actual,expected)
        self.assertEqual([character(cell(r[9]).get(L+'keySpec')) for r in rows],['"',"'",'`'])
        self.assertEqual([(i,j) for i,r in enumerate(rows) for j,k in enumerate(r)
                          if cell(k).tag=='Spacer'],[])
        self.assertEqual(character(cell(rows[2][5]).get(L+'keySpec')),'!')
        self.assertEqual([character(cell(k).get(L+'keySpec')) for k in rows[1][:5]],list(';:?,.'))
        self.assertIsNone(cell(rows[1][3]).get(L+'moreKeys'))

    def test_grid_has_all_keys_and_only_the_shared_center_gap(self):
        for i,r in enumerate(symbols_semantic_rows()):
            parsed=cell(row(r));cells=list(parsed)
            self.assertEqual(len(cells),11)
            self.assertEqual(cells[5].get(L+'keyWidth'),'6%p')
            self.assertEqual(cells[5].tag,'Spacer')
            self.assertEqual(sum(cell(k).tag=='Spacer' for k in r),0)
            for k in r:
                self.assertNotIn('additionalMoreKeys',k)
                self.assertNotIn('keyHintLabel',k)
                self.assertFalse(any(c.isdigit() for c in cell(k).get(L+'keySpec','')))

    def test_generated_variant_only_and_unchanged_nav(self):
        root=Path(__file__).parent
        res=root/'build/source/app/src/main/res/xml'
        custom=(res/'rows_boo_next_symbols.xml').read_text()
        saved=(res/'rows_boo_symbols.xml').read_text()
        for r in symbols_semantic_rows():self.assertIn(row(r),custom)
        for r in symbols_rows():self.assertIn(row(r),saved)
        # NAV's character/gesture rows are independent of the new Symbols grouping.
        from next_layout import nav_next_rows,footer_next
        nav=(res/'rows_boo_next_nav.xml').read_text()
        for r in nav_next_rows():self.assertIn(row(r),nav)
        self.assertIn(footer_next('symbols'),custom)

if __name__=='__main__':unittest.main()
