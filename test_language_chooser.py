# SPDX-License-Identifier: Apache-2.0
"""Code/resource contracts, not optical or Android gesture acceptance."""
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET
from d_layout import NS

ROOT = Path(__file__).parent/'build/source/app/src/main'
L = '{'+NS+'}'


def normalized(element):
    return (element.tag, dict(element.attrib), tuple(normalized(c) for c in element))


class LanguageChooserTest(unittest.TestCase):
    def test_only_two_native_keys_replace_alphabet_cells(self):
        res = ROOT/'res/xml'
        num = ET.parse(res/'rows_boo_next_nav.xml').getroot().find('Row')
        for layout in ('boo_next', 'boo_qwerty', 'boo_dvorak', 'boo_ru'):
            original = ET.parse(res/f'rows_{layout}.xml').getroot()
            chooser = ET.parse(res/f'rows_{layout}_language.xml').getroot()
            for column, label in ((1, 'EN|0x-78'), (2, 'RU|0x-79')):
                key = chooser.find('Row')[column]
                self.assertEqual(key.tag, 'Key')
                self.assertEqual(key.get(L+'keySpec'), label)
                self.assertEqual(normalized(key), normalized(num[column]))
                self.assertEqual(key.get(L+'backgroundType'), 'functional')
                self.assertEqual(key.get(L+'keyLabelFlags'), 'preserveCase')
                self.assertEqual(key.get(L+'keyActionFlags'), 'noKeyPreview')
                # Compare the full remaining tree: no lost letters/footer/more-keys elsewhere.
                chooser.find('Row')[column].attrib.clear()
                chooser.find('Row')[column].attrib.update(original.find('Row')[column].attrib)
            self.assertEqual(normalized(chooser), normalized(original))
            expected = (res/f'kbd_{layout}.xml').read_text().replace(
                f'@xml/rows_{layout}"', f'@xml/rows_{layout}_language"')
            self.assertEqual((res/f'kbd_{layout}_language.xml').read_text(), expected)

    def test_original_num_geometry_including_optional_number_row(self):
        res = ROOT/'res/xml'
        num = ET.parse(res/'rows_boo_next_nav.xml').getroot().find('Row')
        for layout in ('boo_next', 'boo_qwerty', 'boo_dvorak', 'boo_ru'):
            alpha = ET.parse(res/f'rows_{layout}_language.xml').getroot().find('Row')
            self.assertEqual(alpha.attrib, num.attrib)
            def spans(row):
                x = 0
                result = []
                for key in row:
                    width = float(key.get(L+'keyWidth', row.get(L+'keyWidth')).removesuffix('%p'))
                    result.append((x, width))
                    x += width
                self.assertAlmostEqual(x, 100)
                return result
            self.assertEqual(spans(alpha)[1:3], spans(num)[1:3])
            for variant in ('', '_language'):
                kbd = ET.parse(res/f'kbd_{layout}{variant}.xml').getroot()
                number_case = kbd.find('case')
                self.assertEqual(number_case.get(L+'showNumberRow'), 'true')
                self.assertIn('@xml/row_boo0', [e.get(L+'keyboardLayout') for e in number_case.iter('include')])
                for keyboard in kbd.iter('Keyboard'):
                    self.assertIn(L+'keyboardLeftPadding', keyboard.attrib)
                    self.assertIn(L+'keyboardRightPadding', keyboard.attrib)

    def test_separate_native_cache_identity_and_real_detector_path(self):
        java = ROOT/'java/rkr/simplekeyboard/inputmethod/keyboard'
        identity = (java/'KeyboardId.java').read_text()
        self.assertIn('id.mElementId, id.mBooLanguageChooser,', identity)
        self.assertIn('other.mBooLanguageChooser == mBooLanguageChooser', identity)
        self.assertIn('this(elementId, params, false);', identity)
        layouts = (java/'KeyboardLayoutSet.java').read_text()
        self.assertIn('getKeyboard(baseKeyboardLayoutSetElementId, false)', layouts)
        self.assertIn('new KeyboardId(keyboardLayoutSetElementId, mParams, chooser)', layouts)
        self.assertIn('&& keyboardLayoutSetElementId <= KeyboardId.ELEMENT_ALPHABET_SHIFT_LOCKED', layouts)
        self.assertIn('BooLayouts.isSplitLayout(mParams.mSubtype.getKeyboardLayoutSet())', layouts)
        self.assertIn('R.xml.kbd_boo_dvorak_language : R.xml.kbd_boo_qwerty_language', layouts)
        self.assertIn('id.mBooLanguageChooser ? R.xml.kbd_boo_ru_language', layouts)
        self.assertIn('builder.load(keyboardXmlId, id);', layouts)
        switcher = (java/'KeyboardSwitcher.java').read_text()
        self.assertIn('mState.isBooLanguageChooserVisible()', switcher)
        self.assertIn('? mKeyboardLayoutSet.getBooLanguageKeyboard(keyboardId)', switcher)
        self.assertIn('keyboardView.setKeyboard(newKeyboard);', switcher)
        keyboard = (java/'Keyboard.java').read_text()
        self.assertIn('new ProximityInfo(params.mGridWidth, params.mGridHeight,', keyboard)
        self.assertIn('mOccupiedWidth, mOccupiedHeight, mSortedKeys)', keyboard)
        # No draw-only or coordinate override is used; native keys feed native proximity.
        pointer = (java/'PointerTracker.java').read_text()
        self.assertNotIn('mBooLanguageChooser', pointer)


if __name__ == '__main__':
    unittest.main()
