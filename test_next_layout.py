# SPDX-License-Identifier: Apache-2.0
import hashlib
import json
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET
import d_layout as saved
import next_layout as candidate
import prepare

ROOT=Path(__file__).parent
L='{'+saved.NS+'}'


def resolve_cell(cell, layout='boo_next'):
    if cell.tag!='switch': return cell
    for case in cell.findall('case'):
        if case.get(L+'keyboardLayoutSet')==layout: return list(case)[0]
    return list(cell.find('default'))[0]


def cells(mode='alpha', layout='boo_next'):
    root=ET.fromstring(f'<merge xmlns:latin="{saved.NS}">{candidate.footer_next(mode)}</merge>')
    row=list(root.find('Row'))
    assert len(row)==11
    assert row[5].tag=='Spacer' and row[5].get(L+'keyWidth')=='6%p'
    return [resolve_cell(c,layout) for c in row[:5]+row[6:]]


class NextLayoutTest(unittest.TestCase):
    def test_only_standard_qwerty_template_is_distributed(self):
        self.assertFalse((ROOT/'saved').exists())
        self.assertFalse(hasattr(prepare, 'ROWS'))
        self.assertIn('alphabet_rows(layout)', (ROOT/'prepare.py').read_text())
        self.assertIn('apply_runtime_english(main)', (ROOT/'prepare.py').read_text())

    def test_next_is_exact_requested_six_key_order(self):
        c=cells()
        self.assertEqual([i for i,k in enumerate(c) if k.tag=='Key'],[2,3,4,5,6,7])
        self.assertEqual(c[2].get(L+'keyStyle'),'shiftKeyStyle')
        self.assertEqual(c[3].get(L+'keySpec'),'NUM|0x-75')
        self.assertEqual(c[4].get(L+'keySpec'),'SYM|0x-74')
        self.assertEqual(c[5].get(L+'keyStyle'),'enterKeyStyle')
        self.assertEqual(c[6].get(L+'keySpec'),'␣|!code/key_space')
        self.assertEqual(c[7].get(L+'keyStyle'),'deleteKeyStyle')

    def test_every_mode_preserves_cells_gap_and_fixed_thumb_positions(self):
        alpha=cells('alpha')
        trio=f'{4*saved.UNIT/3:g}%p';rest=f'{saved.UNIT/2:g}%p'
        for mode in ('alpha','symbols','nav'):
            with self.subTest(mode=mode):
                c=cells(mode)
                self.assertEqual(len(c),10)
                expected=[2,3,4,5,6,7] if mode=='alpha' else [3,4,5,6,7]
                self.assertEqual([i for i,k in enumerate(c) if k.tag=='Key'],expected)
                self.assertEqual([k.get(L+'keyWidth') for k in c],
                                 [rest,rest,trio,trio,trio,trio,trio,trio,rest,rest])
                # Removing Shift leaves a trio-width spacer, not a compacted row.
                self.assertEqual([k.get(L+'keyWidth') for k in c],
                                 [k.get(L+'keyWidth') for k in alpha])
                for i in (0,1,5,6,7,8,9):
                    self.assertEqual(ET.tostring(c[i]),ET.tostring(alpha[i]))
                self.assertEqual(sum('key_space' in k.get(L+'keySpec','') for k in c),1)
                self.assertEqual(c[5].get(L+'keyStyle'),'enterKeyStyle')
                self.assertEqual(c[6].get(L+'keySpec'),'␣|!code/key_space')
                self.assertAlmostEqual(saved.UNIT*10+saved.GAP,100)

    def test_nav_and_symbols_third_left_cell_is_empty_not_a_shift_toggle(self):
        for mode in ('nav','symbols'):
            with self.subTest(mode=mode):
                c=cells(mode)
                self.assertEqual(c[2].tag,'Spacer')
                self.assertIsNone(c[2].get(L+'keySpec'))
                self.assertIsNone(c[2].get(L+'keyStyle'))
                footer=candidate.footer_next(mode)
                for obsolete in ('CODE_SHIFT','key_shift','shiftKeyStyle','123','#+='):
                    self.assertNotIn(obsolete,footer)

    def test_nav_and_sym_return_labels_keep_their_functional_codes(self):
        for mode,nav,sym in [('alpha','NUM','SYM'),('symbols','NUM','ABC'),('nav','ABC','SYM')]:
            c=cells(mode)
            self.assertEqual(c[3].get(L+'keySpec'),nav+'|0x-75')
            self.assertEqual(c[4].get(L+'keySpec'),sym+'|0x-74')

    def test_alphabet_return_is_localized_by_subtype_with_native_key_attributes(self):
        for mode,index,code in [('symbols',4,-116),('nav',3,-117)]:
            for layout,label in [('boo_next','ABC'),('boo_ru','АБВ')]:
                with self.subTest(mode=mode,layout=layout):
                    key=cells(mode,layout)[index]
                    self.assertEqual(key.get(L+'keySpec'),f'{label}|0x{code:x}')
                    self.assertEqual(key.get(L+'keyLabelFlags'),'preserveCase')
                    self.assertEqual(key.get(L+'keyActionFlags'),'noKeyPreview')
                    self.assertEqual(key.get(L+'backgroundType'),'functional')
                    self.assertIsNone(key.get(L+'moreKeys'))
            root=ET.fromstring(f'<merge xmlns:latin="{saved.NS}">{candidate.footer_next(mode)}</merge>')
            cases=root.findall('.//case')
            self.assertEqual(len(cases),1)
            self.assertEqual(cases[0].attrib,{L+'keyboardLayoutSet':'boo_ru'})
            builder=(self.main_source()/'java/rkr/simplekeyboard/inputmethod/keyboard/internal/KeyboardBuilder.java').read_text()
            self.assertIn('R.styleable.Keyboard_Case_keyboardLayoutSet,',builder)
            self.assertIn('id.mSubtype.getKeyboardLayoutSet()',builder)

    def main_source(self):
        main=ROOT/'build/source/app/src/main'
        if not main.exists():self.skipTest('Build once to check generated Android resources')
        return main

    def test_stock_registry_preserved_but_custom_default_is_english_split(self):
        main=self.main_source();res=main/'res/xml'
        arrays=ET.parse(main/'res/values/donottranslate.xml').getroot()
        names=[e.text for e in arrays.iter('item')]
        for value in ('qwerty','boo_next','English Split'):self.assertIn(value,names)
        self.assertNotIn('boo',names);self.assertNotIn('BOO',names)
        layouts=[e.text for e in arrays.find("string-array[@name='predefined_layouts']")]
        labels=[e.text for e in arrays.find("string-array[@name='predefined_layout_display_names']")]
        self.assertEqual(len(layouts),len(labels))
        self.assertEqual(layouts.count('qwerty'),1)
        self.assertEqual(labels[layouts.index('qwerty')],'QWERTY')
        self.assertEqual(labels[layouts.index('boo_next')],'English Split')
        settings=(main/'java/rkr/simplekeyboard/inputmethod/latin/settings/Settings.java').read_text()
        self.assertIn('prefs.getString(PREF_ENABLED_SUBTYPES, "en_US:boo_next")',settings)
        self.assertNotIn('en_US:boo"',settings)
        original=(res/'row_boo4.xml').read_text()
        self.assertIn(saved.footer(),original)
        self.assertEqual(len(list(ET.parse(res/'row_boo4.xml').iter('Key'))),5)
        self.assertEqual(len(list(ET.parse(res/'row_boo_next4.xml').iter('Key'))),6)
        layout=(res/'keyboard_layout_set_boo_next.xml').read_text()
        for suffix in ('','_symbols','_nav'):
            self.assertIn(f'@xml/kbd_boo_next{suffix}"',layout)
            self.assertTrue((res/f'kbd_boo_next{suffix}.xml').is_file())
        self.assertIn('@xml/row_boo4',(res/'rows_boo.xml').read_text())
        self.assertIn('@xml/row_boo_next4',(res/'rows_boo_next.xml').read_text())
        for mode in ('symbols','nav'):
            text=(res/f'rows_boo_next_{mode}.xml').read_text()
            self.assertIn(candidate.footer_next(mode),text)
            generated=ET.parse(res/f'rows_boo_next_{mode}.xml').getroot()
            footer=list(generated.findall('Row')[-1])
            self.assertEqual(len(footer),11)
            self.assertEqual(sum(resolve_cell(k).tag=='Key' for k in footer),5)
            self.assertEqual(footer[2].tag,'Spacer')
            self.assertEqual(footer[5].get(L+'keyWidth'),'6%p')

    def test_native_settings_provides_split_only_picker(self):
        main=self.main_source()
        fragment=(main/'java/rkr/simplekeyboard/inputmethod/latin/settings/SettingsFragment.java').read_text()
        self.assertIn('BooLayouts.showPicker(getActivity())',fragment)
        self.assertIn('Choose QWERTY Split, Dvorak Split or Russian Split',fragment)
        selector=(main/'java/local/boo/keyboard/BooLayouts.java').read_text()
        self.assertIn('PREF_ENGLISH_LAYOUT',selector)
        self.assertNotIn('getSubtype("en_US", "qwerty"',selector)
        self.assertIn('manager.addSubtype(target)',selector)
        self.assertNotIn('reloadSubtypes',selector)
        self.assertNotIn('.clear()',selector)

    def test_shell_layout_selector_is_permission_protected(self):
        manifest=ET.parse(self.main_source()/'AndroidManifest.xml').getroot()
        A='{http://schemas.android.com/apk/res/android}'
        activity=next(e for e in manifest.iter('activity') if e.get(A+'name')=='.LayoutTestActivity')
        self.assertEqual(activity.get(A+'permission'),'android.permission.DUMP')

if __name__=='__main__':unittest.main()
