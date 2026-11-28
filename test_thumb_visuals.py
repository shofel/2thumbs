# SPDX-License-Identifier: Apache-2.0
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET
from d_layout import NS
from next_layout import footer_next

ROOT=Path(__file__).parent
L='{'+NS+'}'

class ThumbVisualsTest(unittest.TestCase):
    def test_enter_has_functional_background_in_every_custom_mode(self):
        for mode in ('alpha','symbols','nav'):
            root=ET.fromstring(f'<merge xmlns:latin="{NS}">{footer_next(mode)}</merge>')
            from test_next_layout import resolve_cell
            cells=[resolve_cell(c) for c in root.find('Row')]
            self.assertEqual(len(cells),11)
            self.assertEqual(sum(k.tag=='Key' for k in cells),6 if mode=='alpha' else 5)
            self.assertEqual(cells[2].tag,'Key' if mode=='alpha' else 'Spacer')
            self.assertEqual(cells[5].tag,'Spacer')
            # Index the fixed physical cells: a blank Shift slot must not move these.
            self.assertEqual(cells[6].get(L+'keyStyle'),'enterKeyStyle')
            self.assertEqual(cells[6].get(L+'backgroundType'),'functional')
            self.assertEqual(cells[7].get(L+'backgroundType'),'functional')
            self.assertEqual(cells[8].get(L+'keyStyle'),'deleteKeyStyle')

    def test_visual_scope_and_common_native_label_metrics(self):
        src=(ROOT/'BooThumbs.java').read_text()
        self.assertIn('BooLayouts.isSplitLayout(keyboard.mId.mSubtype.getKeyboardLayoutSet())',src)
        self.assertIn('nav.getY() != space.getY()',src)
        self.assertIn('nav.selectTypeface(params)',src)
        self.assertIn('nav.selectTextSize(params)',src)
        self.assertIn('TypefaceUtils.getReferenceCharHeight(paint)',src)
        self.assertIn('(key.getHeight() + height) * .5f',src)
        self.assertIn('baseline - stroke * .5f',src)
        self.assertNotIn('onCodeInput',src)
        self.assertNotIn('sendKeyEvent',src)
        self.assertIn('key.getIcon(keyboard.mIconsSet,255)',src)
        self.assertIn('final String label=key.getLabel()',src)

    def test_editor_actions_share_enter_code_but_not_icon_identity(self):
        res=ROOT/'build/source/app/src/main/res/xml/key_styles_actions.xml'
        actions=ET.parse(res).getroot().findall('key-style')
        self.assertTrue(actions)
        for action in actions:
            self.assertIn('!code/key_enter',action.get(L+'keySpec'))
        src=(ROOT/'BooThumbs.java').read_text()
        self.assertIn('KeyboardIconsSet.NAME_ENTER_KEY.equals(KeyboardIconsSet.getIconName(key.getIconId()))',src)
        self.assertNotIn('code == Constants.CODE_ENTER',src)

    def test_generated_hook_precedes_native_glyph_and_space_language_label(self):
        java=ROOT/'build/source/app/src/main/java/rkr/simplekeyboard/inputmethod/keyboard'
        view=(java/'MainKeyboardView.java').read_text()
        hook=view.index('if (mBooThumbs.draw(getKeyboard(), key, canvas, getKeyDrawParams())) return;')
        self.assertLess(hook,view.index('super.onDrawKeyTopVisuals(key, canvas, paint, params);',hook))
        from license_notices import without_generated_notices
        self.assertEqual(without_generated_notices((java/'BooThumbs.java').read_text()),(ROOT/'BooThumbs.java').read_text())

if __name__=='__main__':unittest.main()
