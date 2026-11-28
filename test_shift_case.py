# SPDX-License-Identifier: Apache-2.0
"""Generated native-adapter boundaries; behavior runs in compiled ShiftPolicyTest."""
from pathlib import Path
import unittest

JAVA=Path(__file__).parent/'build/source/app/src/main/java/rkr/simplekeyboard/inputmethod'


class ShiftWiringTest(unittest.TestCase):
    def test_delete_role_and_split_panel_scope(self):
        p=(JAVA/'keyboard/PointerTracker.java').read_text()
        panel=p.split('private boolean isBooPanel()')[1].split('private boolean isBooDedicated')[0]
        for term in ('BooLayouts.isSplitLayout','getKey(-116) != null','getKey(-117) != null'):
            self.assertIn(term,panel)
        tap=p.split('private int booTapRole(')[1].split('private boolean isBooLayerPointer')[0]
        self.assertIn('key.getY() != space.getY()',tap)
        self.assertIn('key.getCode() == Constants.CODE_DELETE && key.getX() > space.getX()',tap)
        promote=p.split('private void promoteBooHold(')[1].split('private void cancelBooHold')[0]
        self.assertLess(promote.index('cancelKeyTimersOf(this)'),promote.index('onPressKey'))
        self.assertIn('BooShiftState.contactCode(role == Constants.CODE_SHIFT, mPointerId)',p)
        down=p.split('private void onDownEvent(')[1].split('private void onDownEventInternal')[0]
        self.assertLess(down.index('other.promoteBooHold'),down.index('getKeyOn(x, y)'))

    def test_first_gesture_owner_and_no_repeat_delete(self):
        p=(JAVA/'keyboard/PointerTracker.java').read_text()
        move=p.split('private void onMoveEvent(')[1].split('private void onMoveEventInternal')[0]
        self.assertLess(move.index('promoteBooHold(eventTime, false)'),move.index('claimDeleteSwipe'))
        self.assertLess(move.index('if (mBooLayerCode != 0 && !mBooDual.heldSpace()) return;'),move.index('claimDeleteSwipe'))
        self.assertLess(move.index('claimDeleteSwipe'),move.index('onMoveEventInternal'))
        self.assertIn('mDeleteSwipeEnabled',move)
        self.assertIn('!mBooDual.cursor() && !mBooDual.deleteSwipe()',move)
        self.assertIn('mCursorMoved = true;',move)
        for method in ('private void startRepeatKey(', 'public void onKeyRepeat('):
            block=p.split(method)[1].split('\n    }')[0]
            self.assertLess(block.index('isBooLayerPointer()'),block.index('startKeyRepeatTimer('))
        up=p.split('private void onUpEvent(')[1].split('public void onPhantomUpEvent')[0]
        self.assertIn('promoteBooHold(eventTime, false)',up) # delayed handler cannot turn a hold into delete
        finish=p.split('private void onUpEventInternal(')[1].split('public void cancelTrackingForAction')[0]
        release = finish.index('if (!mIsTrackingForActionDisabled && booRelease != 0)')
        self.assertLess(release, finish.index('if (mCursorMoved)'))
        self.assertLess(release, finish.index('detectAndSendKey('))
        self.assertIn('!mIsTrackingForActionDisabled && mCursorMoved',finish)

    def test_split_case_uses_live_policy_not_saved_layer_shift(self):
        s=(JAVA/'keyboard/internal/KeyboardState.java').read_text()
        self.assertIn('if (mBooSplit) showBooCase(caps);',s)
        self.assertIn('if (mBooSplit && Character.isLetter(code)) mBooCase.letterCommitted();',s)
        self.assertIn('BooLayerHolds.isLayerCode(code) || BooShiftState.isShiftCode(code)',s)
        press=s.split('public void onPressKey(')[1].split('public void onReleaseKey(')[0]
        self.assertIn('BooShiftState.isShiftCode(code)',press)
        self.assertIn('mSwitchActions.isInDoubleTapShiftKeyTimeout()',press)
        self.assertIn('mBooCase.otherKey()',press)
        release=s.split('public void onReleaseKey(')[1].split('public void onFinishSlidingInput')[0]
        self.assertIn('mBooCase.release(code, mSymbolsClock.getAsLong(), withSliding)',release)
        self.assertIn('startDoubleTapShiftKeyTimer()',release)
        switcher=(JAVA/'keyboard/KeyboardSwitcher.java').read_text()
        self.assertIn('final boolean split = local.boo.keyboard.BooLayouts.isSplitLayout(',switcher)
        self.assertIn('mState.setBooSplit(split);',switcher)
        self.assertIn('final Keyboard alphabet = candidate.getKeyboard(KeyboardId.ELEMENT_ALPHABET)',switcher)
        self.assertIn('&& alphabet.getKey(-116) != null && alphabet.getKey(-117) != null',switcher)
        layout=(JAVA/'keyboard/KeyboardLayoutSet.java').read_text()
        phone=layout.split('case KeyboardId.MODE_PHONE:')[1].split('case KeyboardId.MODE_NUMBER:')[0]
        self.assertIn('keyboardLayoutSetElementId = KeyboardId.ELEMENT_PHONE;',phone)
        # Loading with a split subtype still resolves its ordinary alpha request to PHONE.
        # The footer-key guard above therefore leaves native phone-mode switching enabled.

if __name__=='__main__':unittest.main()
