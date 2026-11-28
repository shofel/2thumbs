# SPDX-License-Identifier: Apache-2.0
"""Split-only layer state; native pointer adapter is kept separate from pure policy."""
from pathlib import Path
from d_layout import patch


def apply_momentary_symbols(main):
    java = main/'java/rkr/simplekeyboard/inputmethod'
    for name in ('BooLayerHolds.java', 'BooDualRole.java'):
        (java/'keyboard/internal'/name).write_text(Path(__file__).with_name(name).read_text())
    patch(java/'latin/common/BooKeys.java', '    private BooKeys()', '''    public static final int MOMENTARY_SYMBOLS = -116;
    public static final int MOMENTARY_NUMBERS = -117;
    public static final int RETURN_HOLD = -118;
    public static final int SPACE_HOLD = -119;
    private BooKeys()''')
    patch(java/'latin/inputlogic/InputLogic.java', '            case BooKeys.SYMBOLS:', '''            case BooKeys.MOMENTARY_SYMBOLS:
            case BooKeys.MOMENTARY_NUMBERS:
            case BooKeys.RETURN_HOLD:
            case BooKeys.SPACE_HOLD:
            case BooKeys.SYMBOLS:''')
    patch(java/'keyboard/Key.java',
          'return mCode == CODE_SHIFT || mCode == CODE_SWITCH_ALPHA_SYMBOL;',
          '''return mCode == CODE_SHIFT || mCode == CODE_SWITCH_ALPHA_SYMBOL
                || mCode == local.boo.keyboard.latin.common.BooKeys.MOMENTARY_SYMBOLS
                || mCode == local.boo.keyboard.latin.common.BooKeys.MOMENTARY_NUMBERS;''')
    patch(java/'keyboard/MainKeyboardView.java', '    public void onHideWindow() {',
          '    public void onHideWindow() {\n        cancelAllOngoingEvents();')
    patch(java/'keyboard/KeyboardSwitcher.java', '''            final int currentAutoCapsState, final int currentRecapitalizeState) {
        final KeyboardLayoutSet.Builder''', '''            final int currentAutoCapsState, final int currentRecapitalizeState) {
        mState.abandonMomentarySymbols();
        if (mKeyboardView != null) mKeyboardView.cancelAllOngoingEvents();
        final KeyboardLayoutSet.Builder''')
    state = java/'keyboard/internal/KeyboardState.java'
    patch(state, '    public KeyboardState(final SwitchActions switchActions) {', '''    private final java.util.function.LongSupplier mSymbolsClock;
    private final BooLayerHolds mLayerHolds = new BooLayerHolds();
    public void abandonMomentarySymbols() { mLayerHolds.clear(); }
    private int booLayer() { return mIsAlphabetMode ? 0 : mIsSymbolShifted ? 6 : 5; }
    private int booShift() {
        return mAlphabetShiftState.isShiftLocked() ? 3 : mAlphabetShiftState.isManualShifted() ? 1
                : mAlphabetShiftState.isAutomaticShifted() ? 2 : 0;
    }
    private void showBooLayer(int layer, int caps, int recap) {
        if (layer < 0 || layer == booLayer()) return; // Never cancel an active popup via redundant setKeyboard.
        if (layer == 5) setSymbolsKeyboard();
        else if (layer == 6) setSymbolsShiftedKeyboard();
        else {
            setAlphabetKeyboard(caps, recap);
            if (mLayerHolds.baseShift() == 3) setShiftLocked(true);
            else { setShifted(UNSHIFT); setShifted(mLayerHolds.baseShift()); }
        }
        mPrevSymbolsKeyboardWasShifted = false;
    }
    public KeyboardState(final SwitchActions switchActions) {
        this(switchActions, BooLayerHolds::eventTime);
    }
    public KeyboardState(final SwitchActions switchActions,
            final java.util.function.LongSupplier symbolsClock) {
        mSymbolsClock = symbolsClock;''')
    patch(state, '    public void onLoadKeyboard(final int autoCapsFlags, final int recapitalizeMode) {',
          '    public void onLoadKeyboard(final int autoCapsFlags, final int recapitalizeMode) {\n        mLayerHolds.clear();')
    anchor = '''    public void onPressKey(final int code, final boolean isSinglePointer, final int autoCapsFlags,
            final int recapitalizeMode) {'''
    patch(state, anchor, anchor + '''
        if (BooLayerHolds.isLayerCode(code)) {
            mSwitchActions.cancelDoubleTapShiftKeyTimer();
            showBooLayer(mLayerHolds.press(code, booLayer(), booShift(), mSymbolsClock.getAsLong()),
                    autoCapsFlags, recapitalizeMode);
            return;
        }
        mLayerHolds.otherKey();''')
    anchor = '''    public void onReleaseKey(final int code, final boolean withSliding, final int autoCapsFlags,
            final int recapitalizeMode) {'''
    patch(state, anchor, anchor + '''
        if (BooLayerHolds.isLayerCode(code)) {
            showBooLayer(mLayerHolds.release(code, withSliding, mSymbolsClock.getAsLong()),
                    autoCapsFlags, recapitalizeMode);
            return;
        }''')
    # A native Shift contact must not toggle away from an owned SYM/NUM layer.
    patch(state, '    private void onPressShift() {', '''    private void onPressShift() {
        if (mLayerHolds.active()) {
            mShiftKeyState.onPress();
            return;
        }''')
    patch(state, '''    private void onReleaseShift(final boolean withSliding, final int autoCapsFlags,
            final int recapitalizeMode) {''', '''    private void onReleaseShift(final boolean withSliding, final int autoCapsFlags,
            final int recapitalizeMode) {
        if (mLayerHolds.active()) {
            mShiftKeyState.onRelease();
            return;
        }''')
    patch(state, '        resetKeyboardStateToAlphabet(autoCapsFlags, recapitalizeMode);',
          '        mLayerHolds.clear();\n        resetKeyboardStateToAlphabet(autoCapsFlags, recapitalizeMode);')
    patch(state, '        if (code == BooKeys.NAV || code == BooKeys.SYMBOLS) {', '''        if (BooLayerHolds.isLayerCode(code)) return;
        if (code == BooKeys.NAV || code == BooKeys.SYMBOLS) {
            mLayerHolds.clear();''')
    patch(state, '            if (isSpaceOrEnter(code)) {',
          '            if (!mLayerHolds.active() && isSpaceOrEnter(code)) {')
    from layer_pointer import apply_layer_pointer
    apply_layer_pointer(java)
    from shift_case import apply_shift_case
    apply_shift_case(java)
    from language_holds import apply_language_holds
    apply_language_holds(java)
