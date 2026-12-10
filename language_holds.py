# SPDX-License-Identifier: Apache-2.0
"""Only an explicit EN/RU selection on owned NUM may reload without cancelling contacts."""
from d_layout import patch


def apply_language_holds(java):
    state = java/'keyboard/internal/KeyboardState.java'
    patch(state, '    private int booLayer()', '''    public boolean canPreserveBooLanguageLayer() {
        return mBooSplit && mLayerHolds.active()
                && (booLayer() == 6 || (booLayer() == 0 && mLayerHolds.choosingLanguage()));
    }
    public boolean isBooLanguageChooserVisible() {
        return mBooSplit && mLayerHolds.choosingLanguage();
    }
    private void rebindBooLanguageAlphabet(final int caps, final int recap) {
        // Clear only native render flags, never live Caps/Shift/one-shot policy.
        // Otherwise unchanged case would skip rebinding the new alphabet variant.
        mAlphabetShiftState.setShiftLocked(false);
        mAlphabetShiftState.setShifted(false);
        setAlphabetKeyboard(caps, recap);
        showBooCase(caps);
        mPrevSymbolsKeyboardWasShifted = false;
    }
    public void reloadBooLanguageLayer(final int caps, final int recap) {
        mLayerHolds.selectLanguage();
        rebindBooLanguageAlphabet(caps, recap);
    }
    private int booLayer()''')
    patch(state, '''            showBooLayer(mLayerHolds.release(code, withSliding, mSymbolsClock.getAsLong()),
                    autoCapsFlags, recapitalizeMode);''', '''            final boolean hadChooser = isBooLanguageChooserVisible();
            showBooLayer(mLayerHolds.release(code, withSliding, mSymbolsClock.getAsLong()),
                    autoCapsFlags, recapitalizeMode);
            if (hadChooser && !isBooLanguageChooserVisible() && booLayer() == 0) {
                rebindBooLanguageAlphabet(autoCapsFlags, recapitalizeMode);
            }''')
    switcher = java/'keyboard/KeyboardSwitcher.java'
    patch(switcher, '''        mState.abandonMomentarySymbols();
        if (mKeyboardView != null) mKeyboardView.cancelAllOngoingEvents();
        final KeyboardLayoutSet.Builder''', '''        loadKeyboard(editorInfo, settingsValues, currentAutoCapsState, currentRecapitalizeState, false);
    }

    public void loadKeyboard(final EditorInfo editorInfo, final SettingsValues settingsValues,
            final int currentAutoCapsState, final int currentRecapitalizeState,
            final boolean explicitBooLanguageSelection) {
        final boolean preserveBooLanguageLayer = explicitBooLanguageSelection
                && mState.canPreserveBooLanguageLayer()
                && local.boo.keyboard.BooLayouts.isSplitLayout(
                        mRichImm.getCurrentSubtype().getKeyboardLayoutSet());
        if (!preserveBooLanguageLayer) {
            mState.abandonMomentarySymbols();
            if (mKeyboardView != null) mKeyboardView.cancelAllOngoingEvents();
        }
        final KeyboardLayoutSet.Builder''')
    patch(switcher, '        mKeyboardLayoutSet = builder.build();',
          '        final KeyboardLayoutSet candidate = builder.build();')
    patch(switcher, '''            final Keyboard alphabet = mKeyboardLayoutSet.getKeyboard(KeyboardId.ELEMENT_ALPHABET);
            mState.setBooSplit(local.boo.keyboard.BooLayouts.isSplitLayout(
                    mRichImm.getCurrentSubtype().getKeyboardLayoutSet())
                    && alphabet.getKey(-116) != null && alphabet.getKey(-117) != null);
            mState.onLoadKeyboard(currentAutoCapsState, currentRecapitalizeState);''',
          '''            final Keyboard alphabet = candidate.getKeyboard(KeyboardId.ELEMENT_ALPHABET);
            final boolean split = local.boo.keyboard.BooLayouts.isSplitLayout(
                    mRichImm.getCurrentSubtype().getKeyboardLayoutSet())
                    && alphabet.getKey(-116) != null && alphabet.getKey(-117) != null;
            if (preserveBooLanguageLayer && split) {
                // Validate normal and chooser variants before replacing the working set.
                for (int id = KeyboardId.ELEMENT_ALPHABET;
                        id <= KeyboardId.ELEMENT_ALPHABET_SHIFT_LOCKED; id++) {
                    candidate.getKeyboard(id);
                    candidate.getBooLanguageKeyboard(id);
                }
            }
            mKeyboardLayoutSet = candidate;
            mState.setBooSplit(split);
            if (preserveBooLanguageLayer && split) {
                mState.reloadBooLanguageLayer(currentAutoCapsState, currentRecapitalizeState);
            }
            else {
                if (preserveBooLanguageLayer) {
                    mState.abandonMomentarySymbols();
                    if (mKeyboardView != null) mKeyboardView.cancelAllOngoingEvents();
                }
                mState.onLoadKeyboard(currentAutoCapsState, currentRecapitalizeState);
            }''')
    patch(switcher, '''        } catch (KeyboardLayoutSetException e) {
            Log.w(TAG, "loading keyboard failed: "''', '''        } catch (KeyboardLayoutSetException e) {
            if (preserveBooLanguageLayer) {
                mState.abandonMomentarySymbols();
                if (mKeyboardView != null) mKeyboardView.cancelAllOngoingEvents();
                // The previously validated layout set is still available on failure.
                mState.onResetKeyboardStateToAlphabet(currentAutoCapsState, currentRecapitalizeState);
            }
            Log.w(TAG, "loading keyboard failed: "''')
    from language_chooser import apply_language_chooser
    apply_language_chooser(java)
    ime = java/'latin/LatinIME.java'
    patch(ime, '    private void selectBooLanguage(final String target) {',
          '''    private boolean mBooSelectingLanguage;
    private void selectBooLanguage(final String target) {''')
    patch(ime, '''        // Native subtype reload resets the real keyboard state to the target alphabet.
        if (local.boo.keyboard.BooLayouts.select(this, target) && target.equals(current)) {
            // Selecting the already active language must still exit NUM and invalidate holds.
            onCurrentSubtypeChanged();
        }''', '''        // RichInputMethodManager delivers subtype changes synchronously. Limit
        // contact preservation to this explicit selection, including same-target.
        mBooSelectingLanguage = true;
        try {
            if (local.boo.keyboard.BooLayouts.select(this, target) && target.equals(current)) {
                onCurrentSubtypeChanged();
            }
        } finally {
            mBooSelectingLanguage = false;
        }''')
    patch(ime, '    public void onEvent(final Event event) {', '''    public void onEvent(final Event event) {
        if (event.mKeyCode == local.boo.keyboard.latin.common.BooKeys.ENGLISH_LAYOUT) {
            toggleBooEnglishLayout();
            return;
        }''')
    patch(ime, '    private boolean mBooSelectingLanguage;', '''    private void toggleBooEnglishLayout() {
        final String current = mRichImm.getCurrentSubtype().getKeyboardLayoutSet();
        if (!local.boo.keyboard.BooLayouts.isSplitLayout(current)) return;
        final android.view.inputmethod.InputConnection ic = getCurrentInputConnection();
        if (ic != null) ic.finishComposingText();
        // Exactly the explicit EN selection's contact-preserving reload path.
        mBooSelectingLanguage = true;
        try {
            local.boo.keyboard.BooLayouts.selectEnglish(this,
                    local.boo.keyboard.BooLayouts.isDvorak(this) ? "qwerty" : "dvorak");
        } finally {
            mBooSelectingLanguage = false;
        }
    }

    private boolean mBooSelectingLanguage;''')
    patch(ime, '''            mKeyboardSwitcher.loadKeyboard(getCurrentInputEditorInfo(), mSettings.getCurrent(),
                    getCurrentAutoCapsState(), getCurrentRecapitalizeState());''',
          '''            mKeyboardSwitcher.loadKeyboard(getCurrentInputEditorInfo(), mSettings.getCurrent(),
                    getCurrentAutoCapsState(), getCurrentRecapitalizeState(), mBooSelectingLanguage);''')
