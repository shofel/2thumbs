# SPDX-License-Identifier: Apache-2.0
"""Focused shared panel geometry and five-key thumb-footer checks."""
import string
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET
import d_layout as d

L='{'+d.NS+'}'

def parse(xml):
    return ET.fromstring(f'<merge xmlns:latin="{d.NS}">{xml}</merge>')

class ThumbLayoutTest(unittest.TestCase):
    def check_row(self, xml):
        r=parse(xml).find('Row')
        self.assertEqual(r.get(L+'keyWidth'),'9.4%p')
        children=list(r)
        self.assertEqual(len(children),11)
        self.assertEqual(children[5].tag,'Spacer')
        self.assertEqual(children[5].get(L+'keyWidth'),'6%p')
        for k in children[:5]+children[6:]:
            self.assertNotIn(k.get(L+'keyWidth'),('fillRight','15%p','40%p'))
        self.assertAlmostEqual(10*d.UNIT+d.GAP,100)
        return children

    def test_all_panel_rows_and_footers_share_unit_grid(self):
        for rows in [d.symbols_rows(),d.nav_rows()]:
            for keys in rows:self.check_row(d.row(keys))
        for mode in ['alpha','symbols','nav']:self.check_row(d.footer(mode))

    def test_footer_is_exactly_sym_shift_backspace_space_enter(self):
        r=self.check_row(d.footer());cells=r[:5]+r[6:]
        self.assertEqual([i for i,k in enumerate(cells) if k.tag=='Key'],[2,3,4,5,6])
        self.assertEqual(cells[2].get(L+'keySpec'),'SYM|0x-66')
        self.assertEqual(cells[3].get(L+'keyStyle'),'shiftKeyStyle')
        self.assertEqual(cells[4].get(L+'keyStyle'),'deleteKeyStyle')
        self.assertEqual(cells[5].get(L+'keySpec'),'␣|!code/key_space')
        self.assertEqual(cells[6].get(L+'keyStyle'),'enterKeyStyle')
        self.assertEqual(sum('key_space' in k.get(L+'keySpec','') for k in cells),1)
        for i in [0,1,7,8,9]:
            self.assertEqual(cells[i].tag,'Spacer')
            self.assertEqual(cells[i].get(L+'keyWidth'),'9.4%p')

    def test_symbols_and_numbers_have_visible_return_and_page_keys(self):
        for mode,sym,code,page,pagecode in [('symbols','ABC','SYMBOLS','123','NAV'),('nav','ABC','NAV','#+=','SYMBOLS')]:
            cells=self.check_row(d.footer(mode))
            self.assertEqual(cells[2].get(L+'keySpec'),f'{sym}|0x{d.CODES[code]:x}')
            self.assertEqual(cells[3].get(L+'keySpec'),f'{page}|0x{d.CODES[pagecode]:x}')
            self.assertEqual(cells[4].get(L+'keyStyle'),'deleteKeyStyle')
        for rows in [d.symbols_rows(),d.nav_rows()]:
            self.assertNotIn('deleteKeyStyle',''.join(d.row(r) for r in rows))

    def test_negative_navigation_codes_are_unique_and_not_text(self):
        self.assertEqual(len(d.CODES),len(set(d.CODES.values())))
        self.assertTrue(all(c<-13 for c in d.CODES.values()))
        for name in d.ANDROID_KEYS:
            key=parse(d.action('label',name)).find('Key')
            self.assertEqual(int(key.get(L+'keySpec').split('|0x')[1],16),d.CODES[name])
        self.assertEqual(d.ANDROID_KEYS['HOME'],'KEYCODE_MOVE_HOME')
        self.assertEqual(d.ANDROID_KEYS['TAB'],'KEYCODE_TAB')

    def test_symbols_cover_all_ASCII_punctuation_with_three_popups(self):
        root=parse(''.join(d.row(r) for r in d.symbols_rows()));emitted=[]
        for k in root.iter('Key'):
            for value in (k.get(L+'keySpec',''),k.get(L+'moreKeys','')):
                emitted.append(value[-1] if len(value)==2 and value.startswith('\\') else value)
        self.assertTrue(set(string.punctuation)<=set(''.join(emitted)))

    def test_generated_resources_have_empty_corners_and_no_digit_hints(self):
        res=Path(__file__).parent/'build/source/app/src/main/res/xml'
        if not res.exists():self.skipTest('Build once to check generated Android resources')
        rows=ET.parse(res/'rows_boo.xml').getroot().findall('Row')
        # The bottom letter row keeps an empty left corner; its right corner
        # carries the last key ('.' on QWERTY, 'z' on Dvorak). The letter rows
        # live inline in rows_boo.xml; the rowkeys_boo split was dropped (#3).
        self.assertEqual([list(rows[2])[i].tag for i in (0,-1)],['Spacer','Key'])
        self.assertFalse(any(k.get(L+'keyStyle') in ('shiftKeyStyle','deleteKeyStyle') for k in rows[2].iter('Key')))
        self.assertFalse(any(L+'keyHintLabel' in k.attrib for k in ET.parse(res/'rows_boo.xml').iter('Key')))
        footer=ET.parse(res/'row_boo4.xml').getroot()
        self.assertEqual(len(list(footer.iter('Key'))),5)

    def test_numbers_available_in_number_NAV_page(self):
        root=parse(''.join(d.row(r) for r in d.nav_rows()))
        self.assertEqual(sorted(k.get(L+'keySpec') for k in root.iter('Key') if k.get(L+'keySpec','').isdigit()),list('0123456789'))

if __name__=='__main__':unittest.main()
