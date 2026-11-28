# SPDX-License-Identifier: Apache-2.0
"""Split-only, contact-owned letter casing, independent from layer restoration."""
from pathlib import Path
from d_layout import patch


def apply_shift_case(java):
    (java/'keyboard/internal/BooShiftState.java').write_text(
        Path(__file__).with_name('BooShiftState.java').read_text())
    state = java/'keyboard/internal/KeyboardState.java'
    patch(state, '    private final BooLayerHolds mLayerHolds = new BooLayerHolds();', '''    private final BooLayerHolds mLayerHolds = new BooLayerHolds();
    private final BooShiftState mBooCase = new BooShiftState();
    private boolean mBooSplit;
    public void setBooSplit(boolean split) { mBooSplit = split; }
    private void showBooCase(final int autoCapsFlags) {
        if (!mIsAlphabetMode) return;
        final int mode = mBooCase.mode(autoCapsFlags != Constants.TextUtils.CAP_MODE_OFF);
        if (mode == 3) { setShiftLocked(true); return; }
        // setShiftLocked(false) clears native case even when it was not locked.
        // Preserve that state so setShifted can update the visible keyboard correctly.
        if (mAlphabetShiftState.isShiftLocked()) setShiftLocked(false);
        if (mode == 1 && mAlphabetShiftState.isAutomaticShifted()) setShifted(UNSHIFT);
        setShifted(mode);
    }''')
    patch(state, 'public void abandonMomentarySymbols() { mLayerHolds.clear(); }',
          'public void abandonMomentarySymbols() { mLayerHolds.clear(); mBooCase.clear(); }')
    patch(state, '            if (mLayerHolds.baseShift() == 3) setShiftLocked(true);',
          '            if (mBooSplit) showBooCase(caps);\n            else if (mLayerHolds.baseShift() == 3) setShiftLocked(true);')
    # Configure once at load, never derive this from a transient keyboard during a hold.
    patch(java/'keyboard/KeyboardSwitcher.java',
          '            mState.onLoadKeyboard(currentAutoCapsState, currentRecapitalizeState);',
          '''            // Resolves PHONE/NUMBER editor modes too: subtype alone is not a split panel.
            final Keyboard alphabet = mKeyboardLayoutSet.getKeyboard(KeyboardId.ELEMENT_ALPHABET);
            mState.setBooSplit(local.boo.keyboard.BooLayouts.isSplitLayout(
                    mRichImm.getCurrentSubtype().getKeyboardLayoutSet())
                    && alphabet.getKey(-116) != null && alphabet.getKey(-117) != null);
            mState.onLoadKeyboard(currentAutoCapsState, currentRecapitalizeState);''')
    patch(state, '''    public void onLoadKeyboard(final int autoCapsFlags, final int recapitalizeMode) {
        mLayerHolds.clear();''', '''    public void onLoadKeyboard(final int autoCapsFlags, final int recapitalizeMode) {
        mLayerHolds.clear();
        mBooCase.clear();
        mSwitchActions.cancelDoubleTapShiftKeyTimer();''')
    anchor = '''    public void onPressKey(final int code, final boolean isSinglePointer, final int autoCapsFlags,
            final int recapitalizeMode) {'''
    patch(state, anchor, anchor + '''
        if (mBooSplit && BooShiftState.isShiftCode(code)) {
            mLayerHolds.otherKey();
            mBooCase.press(code, mSymbolsClock.getAsLong(),
                    mSwitchActions.isInDoubleTapShiftKeyTimeout(),
                    autoCapsFlags != Constants.TextUtils.CAP_MODE_OFF);
            mSwitchActions.cancelDoubleTapShiftKeyTimer();
            showBooCase(autoCapsFlags);
            return;
        }''')
    patch(state, '''        if (BooLayerHolds.isLayerCode(code)) {
            mSwitchActions.cancelDoubleTapShiftKeyTimer();''', '''        if (BooLayerHolds.isLayerCode(code)) {
            if (mBooSplit) mBooCase.otherKey();
            mSwitchActions.cancelDoubleTapShiftKeyTimer();''')
    patch(state, '        mLayerHolds.otherKey();\n        if (DEBUG_EVENT)', '''        mLayerHolds.otherKey();
        if (mBooSplit) {
            mBooCase.otherKey();
            mSwitchActions.cancelDoubleTapShiftKeyTimer();
            if (Character.isLetter(code)) {
                mBooCase.letterPressed((autoCapsFlags & TextUtils.CAP_MODE_CHARACTERS) != 0);
                showBooCase(autoCapsFlags);
            }
            return; // No native shared ShiftKeyState or symbol-Shift toggling on split panels.
        }
        if (DEBUG_EVENT)''')
    anchor = '''    public void onReleaseKey(final int code, final boolean withSliding, final int autoCapsFlags,
            final int recapitalizeMode) {'''
    patch(state, anchor, anchor + '''
        if (mBooSplit && BooShiftState.isShiftCode(code)) {
            if (mBooCase.release(code, mSymbolsClock.getAsLong(), withSliding))
                mSwitchActions.startDoubleTapShiftKeyTimer();
            showBooCase(autoCapsFlags);
            return;
        }''')
    # Legacy BOO and stock layouts retain native Shift, Caps and symbol layer behavior.
    patch(state, '''    private void updateAlphabetShiftState(final int autoCapsFlags, final int recapitalizeMode) {''',
          '''    private void updateAlphabetShiftState(final int autoCapsFlags, final int recapitalizeMode) {
        if (mBooSplit) { showBooCase(autoCapsFlags); return; }''')
    patch(state, '        if (BooLayerHolds.isLayerCode(code)) return;', '''        if (BooLayerHolds.isLayerCode(code) || BooShiftState.isShiftCode(code)) return;
        // A key pressed before Shift may commit while it is held (including queue flush).
        if (mBooSplit) mBooCase.otherKey();
        if (mBooSplit && Character.isLetter(code)) mBooCase.letterCommitted();''')
    patch(state, '        mLayerHolds.clear();\n        resetKeyboardStateToAlphabet(autoCapsFlags, recapitalizeMode);',
          '''        mLayerHolds.clear();
        mBooCase.clear();
        mSwitchActions.cancelDoubleTapShiftKeyTimer();
        resetKeyboardStateToAlphabet(autoCapsFlags, recapitalizeMode);
        if (mBooSplit) showBooCase(autoCapsFlags);''')
