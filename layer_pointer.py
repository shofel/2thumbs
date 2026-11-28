# SPDX-License-Identifier: Apache-2.0
"""Native touch adapter for dedicated and dual-role layer keys; policy is pure Java."""
from d_layout import patch


def apply_layer_pointer(java):
    tracker = java/'keyboard/PointerTracker.java'
    patch(tracker, '    private PointerTracker(final int id) {', '''    private final local.boo.keyboard.keyboard.internal.BooDualRole mBooDual =
            new local.boo.keyboard.keyboard.internal.BooDualRole();
    private int mBooLayerCode;
    private static final android.os.Handler sBooHoldHandler =
            new android.os.Handler(android.os.Looper.getMainLooper());
    private final Runnable mBooHoldTimer = () -> promoteBooHold(android.os.SystemClock.uptimeMillis(), false);

    private boolean isBooPanel() {
        return mKeyboard != null && mKeyboard.mId.mSubtype != null
                && local.boo.keyboard.BooLayouts.isSplitLayout(mKeyboard.mId.mSubtype.getKeyboardLayoutSet())
                && mKeyboard.getKey(-116) != null && mKeyboard.getKey(-117) != null;
    }
    // A case-only redraw must not replace a letter already owned by this contact.
    private boolean isSameBooLetter(final Key before, final Key after) {
        return isBooPanel() && before != null && after != null
                && Character.isLetter(before.getCode())
                && Character.toLowerCase(before.getCode()) == Character.toLowerCase(after.getCode())
                && before.getX() == after.getX() && before.getY() == after.getY()
                && before.getWidth() == after.getWidth() && before.getHeight() == after.getHeight();
    }
    private boolean isBooDedicated(final Key key) {
        return key != null && (key.getCode() == -116 || key.getCode() == -117
                || (key.getCode() == Constants.CODE_SHIFT && isBooPanel()));
    }
    private int booContactCode(final int role) {
        if (role == Constants.CODE_SHIFT || role == local.boo.keyboard.keyboard.internal.BooShiftState.RIGHT_HOLD)
            return local.boo.keyboard.keyboard.internal.BooShiftState.contactCode(role == Constants.CODE_SHIFT, mPointerId);
        return local.boo.keyboard.keyboard.internal.BooLayerHolds.contactCode(role, mPointerId);
    }
    private int booTapRole(final Key key) {
        if (key == null || !isBooPanel()) return 0;
        final Key space = mKeyboard.getKey(Constants.CODE_SPACE);
        if (space == null || key.getY() != space.getY()) return 0;
        if (key == space) return Constants.CODE_SPACE;
        if (key.getCode() == Constants.CODE_DELETE && key.getX() > space.getX()) return Constants.CODE_DELETE;
        // Exact right footer Return position, including native Shift-Enter and editor actions.
        return key.getX() > mKeyboard.mOccupiedWidth / 2 && key.getX() < space.getX()
                ? Constants.CODE_ENTER : 0;
    }
    private boolean isBooLayerPointer() { return mBooLayerCode != 0 || mBooDual.active(); }
    private static boolean hasBooLayerPointer() {
        for (final PointerTracker tracker : sTrackers) {
            if (!tracker.mIsTrackingForActionDisabled && tracker.isBooLayerPointer()) return true;
        }
        return false;
    }
    private void promoteBooHold(final long time, final boolean chord) {
        if (mIsTrackingForActionDisabled || !mBooDual.promote(time, chord)) return;
        sBooHoldHandler.removeCallbacks(mBooHoldTimer);
        local.boo.keyboard.keyboard.internal.BooLayerHolds.setEventTime(time);
        sTimerProxy.cancelKeyTimersOf(this);
        mBooLayerCode = booContactCode(mBooDual.holdCode());
        sListener.onPressKey(mBooLayerCode, 0, getActivePointerTrackerCount() == 1);
        mKeyboardLayoutHasBeenChanged = false;
    }
    private void cancelBooHold() {
        sBooHoldHandler.removeCallbacks(mBooHoldTimer);
        final int code = mBooLayerCode;
        mBooLayerCode = 0;
        mBooDual.clear();
        if (code != 0) sListener.onReleaseKey(code, true);
    }

    private PointerTracker(final int id) {''')
    patch(tracker, '''                key = onDownKey(x, y);
            }

            startRepeatKey(key);''', '''                if (!isSameBooLetter(key, getKeyOn(x, y))) key = onDownKey(x, y);
            }

            startRepeatKey(key);''')
    patch(tracker, '            key = onMoveKey(x, y);',
          '            if (!isSameBooLetter(key, getKeyOn(x, y))) key = onMoveKey(x, y);')
    patch(tracker, '        if (newKey == curKey) {',
          '        if (newKey == curKey || isSameBooLetter(curKey, newKey)) {')
    patch(tracker, '        sListener.onPressKey(key.getCode(), repeatCount, getActivePointerTrackerCount() == 1);',
          '        sListener.onPressKey(isBooDedicated(key) && mBooLayerCode != 0 ? mBooLayerCode : key.getCode(),\n'
          '                repeatCount, getActivePointerTrackerCount() == 1);')
    patch(tracker, '        return mCurrentKey != null && mCurrentKey.isModifier();',
          '        return isBooLayerPointer() || (mCurrentKey != null && mCurrentKey.isModifier());')
    patch(tracker, '        final long eventTime = me.getEventTime();', '''        final long eventTime = me.getEventTime();
        local.boo.keyboard.keyboard.internal.BooLayerHolds.setEventTime(eventTime);''')
    anchor = '''        final Key key = getKeyOn(x, y);
        mBogusMoveEventDetector.onActualDownEvent(x, y);'''
    patch(tracker, anchor, '''        // Promote pending right-thumb roles BEFORE detecting this finger on its new layer.
        for (final PointerTracker other : sTrackers) {
            if (other != this) other.promoteBooHold(eventTime, true);
        }
        final Key key = getKeyOn(x, y);
        mBogusMoveEventDetector.onActualDownEvent(x, y);''')
    patch(tracker, '''        if (key != null && key.isModifier()) {
            // Before processing a down event of modifier key, all pointers already being
            // tracked should be released.
            sPointerTrackerQueue.releaseAllPointers(eventTime);
        }
        sPointerTrackerQueue.add(this);
        onDownEventInternal(x, y);''', '''        final int tapRole = booTapRole(key);
        if (isBooDedicated(key) || tapRole != 0
                || (key != null && key.isModifier() && hasBooLayerPointer())) {
            sPointerTrackerQueue.releaseAllNonModifiersExcept(this, eventTime);
        } else if (key != null && key.isModifier()) {
            sPointerTrackerQueue.releaseAllPointers(eventTime);
        }
        mBooDual.clear();
        mBooLayerCode = isBooDedicated(key)
                ? booContactCode(key.getCode()) : 0;
        mCursorMoved = false;
        if (tapRole != 0) mBooDual.begin(tapRole, eventTime,
                Settings.getInstance().getCurrent().mKeyLongpressTimeout);
        sPointerTrackerQueue.add(this);
        onDownEventInternal(x, y);
        if (mBooDual.pending()) sBooHoldHandler.postDelayed(mBooHoldTimer,
                Math.max(0, eventTime + Settings.getInstance().getCurrent().mKeyLongpressTimeout
                        - android.os.SystemClock.uptimeMillis()));''')
    patch(tracker, '        onMoveEventInternal(x, y, eventTime);', '''        promoteBooHold(eventTime, false); // Event time wins even if the handler is delayed.
        if (mBooLayerCode != 0 && !mBooDual.heldSpace()) return; // Only held Space may also slide.
        if (mBooDual.active()) {
            if (mBooDual.claimCursor(Settings.getInstance().getCurrent().mSpaceSwipeEnabled,
                    x - mStartX, sPointerStep)) {
                sBooHoldHandler.removeCallbacks(mBooHoldTimer);
                mCursorMoved = true; // Cursor ownership suppresses tap even after a direction reversal.
            }
            if (mBooDual.claimDeleteSwipe(Settings.getInstance().getCurrent().mDeleteSwipeEnabled,
                    x - mStartX, sPointerStep)) {
                sBooHoldHandler.removeCallbacks(mBooHoldTimer);
                sTimerProxy.cancelKeyTimersOf(this);
                mCursorMoved = true; // Swipe owns this contact, including reversal and zero steps on UP.
            }
            if (!mBooDual.cursor() && !mBooDual.deleteSwipe()) return;
        }
        onMoveEventInternal(x, y, eventTime);''')
    patch(tracker, 'if (steps != 0 && mStartTime + swipeIgnoreTime < System.currentTimeMillis()) {',
          'if (steps != 0 && (mBooDual.cursor() || mStartTime + swipeIgnoreTime < System.currentTimeMillis())) {')
    patch(tracker, '        if (mCurrentKey != null && mCurrentKey.isModifier()) {', '''        // Late UP from a cancelled/phantom-released pointer cannot commit newer keys.
        if (mIsTrackingForActionDisabled) {
            onUpEventInternal(x, y);
            sPointerTrackerQueue.remove(this);
            return;
        }
        promoteBooHold(eventTime, false);
        if (isBooLayerPointer() || (mCurrentKey != null && mCurrentKey.isModifier()
                && hasBooLayerPointer())) {
            sPointerTrackerQueue.releaseAllNonModifiersExcept(this, eventTime);
        } else if (mCurrentKey != null && mCurrentKey.isModifier()) {''')
    patch(tracker, '        onUpEventInternal(mLastX, mLastY);', '''        // Phantom UP is never a physical tap of a layer/dual-role owner.
        if (isBooLayerPointer()) cancelTrackingForAction();
        onUpEventInternal(mLastX, mLastY);''')
    patch(tracker, '''    private void onUpEventInternal(final int x, final int y) {
        sTimerProxy.cancelKeyTimersOf(this);''', '''    private void onUpEventInternal(final int x, final int y) {
        sBooHoldHandler.removeCallbacks(mBooHoldTimer);
        final int booRelease = mBooLayerCode;
        mBooLayerCode = 0;
        mBooDual.clear();
        sTimerProxy.cancelKeyTimersOf(this);''')
    for key in ('DELETE', 'SPACE'):
        patch(tracker, f'if (mCursorMoved && currentKey.getCode() == Constants.CODE_{key}) {{',
              f'if (!mIsTrackingForActionDisabled && mCursorMoved && currentKey != null\n'
              f'                && currentKey.getCode() == Constants.CODE_{key}) {{')
    patch(tracker, '''        if (mCursorMoved) {
            mCursorMoved = false;
            return;
        }''', '''        if (!mIsTrackingForActionDisabled && booRelease != 0) {
            mCursorMoved = false;
            sListener.onReleaseKey(booRelease, false);
            return; // Held right roles and dedicated modifiers never emit a tap action.
        }
        if (mCursorMoved) {
            mCursorMoved = false;
            return;
        }''')
    patch(tracker, '''        mIsTrackingForActionDisabled = true;
    }

    public void onLongPressed()''', '''        mIsTrackingForActionDisabled = true;
        cancelBooHold();
    }

    public void onLongPressed()''')
    patch(tracker, '    public void onLongPressed() {', '''    public void onLongPressed() {
        if (isBooLayerPointer()) return; // No Space IME picker while NUM owns this gesture.''')
    patch(tracker, '    private void startRepeatKey(final Key key) {', '''    private void startRepeatKey(final Key key) {
        if (isBooLayerPointer()) return; // Backspace is tap/Shift/swipe, never repeat-delete.''')
    patch(tracker, '    public void onKeyRepeat(final int code, final int repeatCount) {', '''    public void onKeyRepeat(final int code, final int repeatCount) {
        if (mIsTrackingForActionDisabled || isBooLayerPointer()) return; // Also reject already queued repeats.''')
    patch(tracker, '    private void startLongPressTimer(final Key key) {', '''    private void startLongPressTimer(final Key key) {
        if (isBooLayerPointer()) return; // Independent timer; never cancels another finger's popup.''')
    patch(tracker, '''        cancelAllPointerTrackers();
        sPointerTrackerQueue.releaseAllPointers(eventTime);''', '''        dismissAllMoreKeysPanels(); // CANCEL must not select a popup when pointers are flushed.
        cancelAllPointerTrackers();
        sPointerTrackerQueue.releaseAllPointers(eventTime);''')
    # Lifecycle cancellation has no guaranteed physical UP; drain without emitting phantom taps.
    patch(java/'keyboard/MainKeyboardView.java', '        PointerTracker.cancelAllPointerTrackers();',
          '        PointerTracker.cancelAndClearPointerTrackers();')
    patch(tracker, '    public static void cancelAllPointerTrackers() {', '''    public static void cancelAndClearPointerTrackers() {
        sPointerTrackerQueue.cancelAndClearPointerTrackers();
    }

    public static void cancelAllPointerTrackers() {''')
    queue = java/'keyboard/internal/PointerTrackerQueue.java'
    patch(queue, '    public void cancelAllPointerTrackers() {', '''    public void cancelAndClearPointerTrackers() {
        synchronized (mExpandableArrayOfActivePointers) {
            final ArrayList<Element> snapshot = new ArrayList<>(
                    mExpandableArrayOfActivePointers.subList(0, mArraySize));
            for (final Element element : snapshot) element.cancelTrackingForAction();
            mArraySize = 0;
        }
    }

    public void cancelAllPointerTrackers() {''')
    patch(queue, '    public void releaseAllPointers(final long eventTime) {', '''    public void releaseAllNonModifiersExcept(final Element pointer, final long eventTime) {
        synchronized (mExpandableArrayOfActivePointers) {
            final ArrayList<Element> snapshot = new ArrayList<>(
                    mExpandableArrayOfActivePointers.subList(0, mArraySize));
            for (final Element element : snapshot) {
                if (element != pointer && !element.isModifier()) {
                    element.onPhantomUpEvent(eventTime);
                    remove(element);
                }
            }
        }
    }

    public void releaseAllPointers(final long eventTime) {''')
