# SPDX-License-Identifier: Apache-2.0
import hashlib
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET
import d_layout as saved
import next_layout as candidate

ROOT=Path(__file__).parent
L='{'+saved.NS+'}'

def rows():
    return [[ET.fromstring(f'<merge xmlns:latin="{saved.NS}">{k}</merge>')[0]
             for k in r] for r in candidate.nav_next_rows()]

class NavLayoutTest(unittest.TestCase):
    def test_number_cluster_centered_with_peripheral_zero(self):
        r=rows()
        for n,digits in enumerate(('789','456','123')):
            self.assertEqual(''.join(k.get(L+'keySpec','') for k in r[n][6:9]),digits)
        self.assertEqual(r[2][5].get(L+'keySpec'),'0')
        self.assertEqual(r[2][9].get(L+'keySpec'),',')
        self.assertEqual(r[0][5].get(L+'keySpec'),'-')
        self.assertEqual(r[0][9].get(L+'keySpec'),':')
        self.assertEqual(r[1][5].get(L+'keySpec'),'/')
        self.assertEqual(r[1][9].get(L+'keySpec'),'.')

    def test_only_requested_digits_and_number_punctuation(self):
        specs=[k.get(L+'keySpec','') for r in rows() for k in r[5:] if k.tag=='Key']
        self.assertEqual(sorted(specs),sorted('0123456789-,:./'))
        self.assertEqual(len(specs),len(set(specs)))

    def test_left_half_has_only_language_and_settings_keys(self):
        r=rows()
        self.assertEqual([k.get(L+'keySpec') for k in r[0][:5]],
                         [None,'EN|0x-78','RU|0x-79',
                          '!icon/settings_key|!code/key_settings',None])
        self.assertTrue(all(k.tag=='Spacer' for row in r[1:] for k in row[:5]))
        self.assertNotIn(f'0x{saved.CODES["ESCAPE"]:x}',str(candidate.nav_next_rows()))
        for row in r:
            for key in row:
                spec=key.get(L+'keySpec','')
                self.assertNotIn('Del',spec)
                self.assertNotIn(f'0x{saved.CODES["FORWARD_DELETE"]:x}',spec)

    def test_old_right_controls_and_pad_are_discarded(self):
        r=rows()
        specs=[k.get(L+'keySpec','') for row in r for k in row]
        for code in ('0x-72','0x-6b','0x-6c','0x-6d','0x-6e'):
            self.assertFalse(any(code in spec for spec in specs))
        for row in candidate.nav_next_rows():
            xml=ET.fromstring(f'<merge xmlns:latin="{saved.NS}">{saved.row(row)}</merge>')
            cells=list(xml.find('Row'))
            self.assertEqual(cells[5].tag,'Spacer')
            self.assertEqual(cells[5].get(L+'keyWidth'),'6%p')
            self.assertEqual(len(cells),11)
        self.assertEqual(candidate.TOUCHPAD_CODE,-114)

    def test_hit_surface_is_marker_sized_and_drag_can_continue_outside(self):
        src=(ROOT/'BooTouchpad.java').read_text()
        self.assertIn('marker.getX()+marker.getWidth()+paddingLeft',src)
        self.assertIn('marker.getY()+marker.getHeight()+paddingTop',src)
        self.assertNotIn('keyboard.mOccupiedWidth+paddingLeft',src)
        self.assertIn('bounds.contains(event.getX(),event.getY())',src)
        self.assertIn('drag.move(event.getX(index),event.getY(index)',src)
        self.assertNotIn('Math.min(bounds.right',src)
        diagnostic=(ROOT/'LayoutTestActivity.java').read_text()
        self.assertIn('view.getBooCursorBounds()',diagnostic)
        self.assertNotIn('x + keyboard.mOccupiedWidth',diagnostic)
        self.assertIn('return new RectF(bounds)',src)

    def test_pad_mark_uses_peer_visible_frame_without_outline(self):
        src=(ROOT/'BooTouchpad.java').read_text()
        draw=src[src.index('    public void draw('):]
        self.assertNotIn('drawRoundRect',draw)
        self.assertNotIn('outline',draw)
        self.assertNotIn('12*density',draw)
        for anchor in ('keyboard.getKey(BooKeys.PAGE_UP)',
                       'params.mayCloneAndUpdateParams(',
                       'reference.selectTypeface(referenceParams)',
                       'reference.selectTextSize(referenceParams)',
                       'paint.getTextBounds(label,0,label.length(),referenceInk)',
                       'referenceInk.top+referenceInk.bottom',
                       'reference.selectTextColor(referenceParams)'):
            self.assertIn(anchor,draw)
        self.assertNotIn('bounds.set(',draw)
        self.assertIn('drag.isActive()?1.15f:1f',draw)

    def source(self):
        p=ROOT/'build/source/app/src/main'
        if not p.exists():self.skipTest('Build first')
        return p

    def test_shared_nav_template_is_unchanged_except_license_notices(self):
        from license_notices import without_generated_notices
        p=self.source()/'res/xml/rows_boo_nav.xml'
        self.assertEqual(hashlib.sha256(without_generated_notices(p.read_text()).encode()).hexdigest(),
                         '51869ecd311c75a47c80d941230390377bfd1071547dbb5dcf28ecf0c358dc41')

    def test_generated_nav_and_touch_hooks(self):
        p=self.source();java=p/'java/rkr/simplekeyboard/inputmethod'
        nav=(p/'res/xml/rows_boo_next_nav.xml').read_text()
        self.assertNotIn('0x-72',nav)
        self.assertIn('EN|0x-78',nav)
        self.assertIn('RU|0x-79',nav)
        self.assertNotIn('Del|',nav)
        view=(java/'keyboard/MainKeyboardView.java').read_text()
        hook=view.index('if (mBooTouchpad.onTouch(event,')
        self.assertLess(hook,view.index('if (mNonDistinctMultitouchHelper != null)',hook))
        self.assertIn('mBooTouchpad.draw(canvas, getKeyboard(), getKeyDrawParams())',view)
        self.assertIn('if (key.getCode() == BooDrag.TOUCHPAD_CODE) return;',view)
        logic=(java/'latin/inputlogic/InputLogic.java').read_text()
        self.assertIn('case -114: // Touchpad geometry marker',logic)
        self.assertIn('sendBooNavigation(KeyEvent.KEYCODE_DPAD_UP)',logic)

if __name__=='__main__':unittest.main()
