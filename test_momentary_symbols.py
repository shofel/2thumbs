# SPDX-License-Identifier: Apache-2.0
"""Generated adapter wiring checks; native behavior is in compiled Java tests."""
from pathlib import Path
import unittest
from test_next_layout import cells, L

ROOT = Path(__file__).parent
JAVA = ROOT/'build/source/app/src/main/java/rkr/simplekeyboard/inputmethod'


class MomentarySymbolsTest(unittest.TestCase):
    def test_fixed_modifier_cells_in_both_languages_all_layers(self):
        for language in ('boo_next', 'boo_ru'):
            for layer in ('alpha', 'symbols', 'nav'):
                for index, code in ((3, '0x-75'), (4, '0x-74')):
                    key = cells(layer, language)[index]
                    self.assertEqual(key.get(L+'keySpec').split('|')[-1], code)
                    self.assertEqual(key.get(L+'keyActionFlags'), 'noKeyPreview')
        saved = (ROOT/'build/source/app/src/main/res/xml/row_boo4.xml').read_text()
        self.assertNotIn('0x-74', saved)
        self.assertNotIn('0x-75', saved)
        self.assertIn('0x-66', saved)

    def test_native_modifier_move_and_cancel_wiring(self):
        key = (JAVA/'keyboard/Key.java').read_text()
        for role in ('MOMENTARY_SYMBOLS', 'MOMENTARY_NUMBERS'):
            self.assertIn('mCode == local.boo.keyboard.latin.common.BooKeys.'+role, key)
        pointer = (JAVA/'keyboard/PointerTracker.java').read_text()
        move = pointer.split('private void onMoveEvent(')[1].split('private void processDragging')[0]
        self.assertLess(move.index('if (mBooLayerCode != 0 && !mBooDual.heldSpace()) return;'), move.index('onMoveEventInternal'))
        self.assertIn('claimCursor(Settings.getInstance().getCurrent().mSpaceSwipeEnabled', move)
        cancel = pointer.split('public void cancelTrackingForAction()')[1].split('public void onLongPressed()')[0]
        self.assertLess(cancel.index('mIsTrackingForActionDisabled = true'), cancel.index('cancelBooHold()'))
        up = pointer.split('private void onUpEvent(')[1].split('public void onPhantomUpEvent')[0]
        self.assertLess(up.index('if (mIsTrackingForActionDisabled)'), up.index('releaseAllNonModifiersExcept'))
        self.assertLess(up.index('releaseAllNonModifiersExcept'), up.rindex('onUpEventInternal'))
        self.assertIn('&& hasBooLayerPointer()', up)  # Shift UP cannot phantom-release a layer owner.
        down = pointer.split('private void onDownEvent(')[1].split('private void onDownEventInternal')[0]
        self.assertLess(down.index('other.promoteBooHold'), down.index('getKeyOn(x, y)'))
        self.assertIn('key.isModifier() && hasBooLayerPointer()', down)
        self.assertIn('booContactCode(key.getCode())', down)
        self.assertIn('booContactCode(mBooDual.holdCode())', pointer)
        self.assertIn('isBooDedicated(key) && mBooLayerCode != 0 ? mBooLayerCode : key.getCode()', pointer)
        switcher = (JAVA/'keyboard/KeyboardSwitcher.java').read_text()
        self.assertIn('currentRecapitalizeState, false);',switcher)
        load = switcher.split('final boolean explicitBooLanguageSelection)')[1].split('public void onHideWindow')[0]
        self.assertIn('if (!preserveBooLanguageLayer)',load)
        self.assertLess(load.index('abandonMomentarySymbols'), load.index('cancelAllOngoingEvents'))
        self.assertLess(load.index('cancelAllOngoingEvents'), load.index('builder.build()'))
        for code in ('DELETE', 'SPACE'):
            self.assertIn('if (!mIsTrackingForActionDisabled && mCursorMoved && currentKey != null\n'
                          f'                && currentKey.getCode() == Constants.CODE_{code}) {{', pointer)
        view = (JAVA/'keyboard/MainKeyboardView.java').read_text()
        self.assertIn('public void onHideWindow() {\n        cancelAllOngoingEvents();', view)
        self.assertIn('PointerTracker.cancelAndClearPointerTrackers();', view)
        touch = view.split('public boolean onTouchEvent(final MotionEvent event) {')[1]
        self.assertLess(touch.index('mBooTouchpad.onTouch'), touch.index('processMotionEvent'))

    def test_timer_popup_and_token_emission_boundary(self):
        pointer = (JAVA/'keyboard/PointerTracker.java').read_text()
        timer = pointer.split('private void startLongPressTimer(')[1].split('\n    }')[0]
        self.assertIn('if (isBooLayerPointer()) return;', timer)
        self.assertIn('new android.os.Handler(android.os.Looper.getMainLooper())', pointer)
        cancel = pointer.split('private void onCancelEvent(')[1].split('\n    }')[0]
        self.assertLess(cancel.index('dismissAllMoreKeysPanels()'), cancel.index('cancelAllPointerTrackers()'))
        up = pointer.split('private void onUpEventInternal(')[1].split('public void cancelTrackingForAction')[0]
        self.assertLess(up.index('sBooHoldHandler.removeCallbacks'), up.index('sTimerProxy.cancelKeyTimersOf'))
        self.assertLess(up.index('sListener.onReleaseKey(booRelease, false)'), up.index('detectAndSendKey('))
        self.assertIn('return; // Held right roles and dedicated modifiers never emit', up)
        state = (JAVA/'keyboard/internal/KeyboardState.java').read_text()
        self.assertIn('this(switchActions, BooLayerHolds::eventTime)', state)
        self.assertIn('layer == booLayer()) return;', state)
        self.assertIn('!mLayerHolds.active() && isSpaceOrEnter(code)', state)
        logic = (JAVA/'latin/inputlogic/InputLogic.java').read_text()
        block = logic.split('case BooKeys.MOMENTARY_SYMBOLS:')[1].split('break;')[0]
        for role in ('MOMENTARY_NUMBERS','RETURN_HOLD','SPACE_HOLD'):
            self.assertIn('case BooKeys.'+role+':', block)


if __name__ == '__main__':
    unittest.main()
