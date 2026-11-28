# SPDX-License-Identifier: Apache-2.0
"""Filter rejected contacts before any native, popup or touchpad side effect."""
from pathlib import Path
from d_layout import patch


def apply_thumb_contacts(java):
    (java/'keyboard/internal/BooThumbContacts.java').write_text(
        Path(__file__).with_name('BooThumbContacts.java').read_text())
    view = java/'keyboard/MainKeyboardView.java'
    patch(view, '    @Override\n    public boolean onTouchEvent(final MotionEvent event) {', '''    private final local.boo.keyboard.keyboard.internal.BooThumbContacts mBooContacts =
            new local.boo.keyboard.keyboard.internal.BooThumbContacts();
    private boolean mBooFilterThumbs;
    private boolean mBooTouchCancelled;
    private static boolean booSplitKeyboard(final Keyboard keyboard) {
        return keyboard != null && keyboard.mId.mSubtype != null
                && local.boo.keyboard.BooLayouts.isSplitLayout(
                        keyboard.mId.mSubtype.getKeyboardLayoutSet());
    }

    @Override
    public boolean onTouchEvent(final MotionEvent event) {
        final int action = event.getActionMasked();
        if (action == MotionEvent.ACTION_DOWN) {
            if (mBooContacts.mask() != 0 || mBooTouchpad.ownedPointerId() >= 0
                    || PointerTracker.getActivePointerTrackerCount() != 0) cancelAllOngoingEvents();
            mBooContacts.reset();
            mBooTouchCancelled = false;
            mBooFilterThumbs = booSplitKeyboard(getKeyboard());
        }
        if (mBooTouchCancelled) return true;
        if (!mBooFilterThumbs) return processBooTouchEvent(event);
        final int index = event.getActionIndex();
        final int id = event.getPointerId(index);
        final boolean down = action == MotionEvent.ACTION_DOWN
                || action == MotionEvent.ACTION_POINTER_DOWN;
        final boolean up = action == MotionEvent.ACTION_UP
                || action == MotionEvent.ACTION_POINTER_UP;
        if (down && !mBooContacts.down(id,
                mKeyDetector.getTouchX((int) event.getX(index)), getKeyboard().mOccupiedWidth)) {
            return true;
        }
        if (up && !mBooContacts.accepts(id)) {
            mBooContacts.up(id);
            if (action == MotionEvent.ACTION_UP) {
                mBooContacts.reset();
                mBooFilterThumbs = false;
            }
            return true;
        }
        final int mask = mBooContacts.mask();
        try {
            if (mask == 0) return true;
            final MotionEvent filtered = splitBooEvent(event, mask);
            try { return processBooTouchEvent(filtered); }
            finally { filtered.recycle(); }
        } finally {
            if (up) mBooContacts.up(id);
            if (action == MotionEvent.ACTION_CANCEL || action == MotionEvent.ACTION_UP) {
                mBooContacts.reset();
                mBooFilterThumbs = false;
            }
            if (action == MotionEvent.ACTION_CANCEL) cancelAllOngoingEvents();
        }
    }

    // MotionEvent.split is hidden Android API. Copy the current sample using
    // public APIs, preserving pointer IDs/tools/axes and event metadata. Neither
    // native trackers nor the NAV pad consume historical samples.
    private static MotionEvent splitBooEvent(final MotionEvent event, final int mask) {
        int count = 0;
        for (int i=0; i<event.getPointerCount(); i++)
            if ((mask & (1 << event.getPointerId(i))) != 0) count++;
        if (count == 0) throw new IllegalArgumentException("empty pointer subset");
        final MotionEvent.PointerProperties[] properties = new MotionEvent.PointerProperties[count];
        final MotionEvent.PointerCoords[] coords = new MotionEvent.PointerCoords[count];
        int selectedActionIndex = -1;
        for (int i=0, j=0; i<event.getPointerCount(); i++) {
            if ((mask & (1 << event.getPointerId(i))) == 0) continue;
            properties[j] = new MotionEvent.PointerProperties();
            coords[j] = new MotionEvent.PointerCoords();
            event.getPointerProperties(i, properties[j]);
            event.getPointerCoords(i, coords[j]);
            if (i == event.getActionIndex()) selectedActionIndex = j;
            j++;
        }
        int action = event.getActionMasked();
        if (action == MotionEvent.ACTION_POINTER_DOWN || action == MotionEvent.ACTION_POINTER_UP) {
            if (selectedActionIndex < 0) action = MotionEvent.ACTION_MOVE;
            else if (count == 1) action = action == MotionEvent.ACTION_POINTER_DOWN
                    ? MotionEvent.ACTION_DOWN : MotionEvent.ACTION_UP;
            else action |= selectedActionIndex << MotionEvent.ACTION_POINTER_INDEX_SHIFT;
        }
        return MotionEvent.obtain(event.getDownTime(), event.getEventTime(), action, count,
                properties, coords, event.getMetaState(), event.getButtonState(),
                event.getXPrecision(), event.getYPrecision(), event.getDeviceId(),
                event.getEdgeFlags(), event.getSource(), event.getFlags());
    }

    private boolean processBooTouchEvent(final MotionEvent event) {
        if (mBooFilterThumbs) return dispatchBooThumbEvent(event);''')
    patch(view, '    public void cancelAllOngoingEvents() {', '''    public void cancelAllOngoingEvents() {
        mBooContacts.reset();
        mBooTouchCancelled = true;
        mBooTouchpad.cancelTouch();''')
    patch(view, '    protected void onDetachedFromWindow() {', '''    protected void onDetachedFromWindow() {
        cancelAllOngoingEvents();''')
    patch(view, '    public void setKeyboard(final Keyboard keyboard) {', '''    public void setKeyboard(final Keyboard keyboard) {
        if (getKeyboard() != null && booSplitKeyboard(getKeyboard()) != booSplitKeyboard(keyboard))
            cancelAllOngoingEvents();''')
    patch(view, '''        if (getKeyboard() == null) {
            return false;
        }
        if (mNonDistinctMultitouchHelper != null) {''', '''        return processBooNativeTouchEvent(event);
    }

    private boolean dispatchBooThumbEvent(final MotionEvent event) {
        int padId = mBooTouchpad.ownedPointerId();
        boolean startedPad = false;
        final int action = event.getActionMasked();
        if (padId < 0 && (action == MotionEvent.ACTION_DOWN
                || action == MotionEvent.ACTION_POINTER_DOWN)) {
            final int candidateId = event.getPointerId(event.getActionIndex());
            final MotionEvent candidate = splitBooEvent(event, 1 << candidateId);
            try {
                startedPad = mBooTouchpad.onTouch(candidate, mKeyboardActionListener,
                        isShowingMoreKeysPanel());
                if (startedPad) padId = candidateId;
            } finally { candidate.recycle(); }
        }
        if (padId >= 0 && !startedPad) {
            final MotionEvent pad = splitBooEvent(event, 1 << padId);
            try { mBooTouchpad.onTouch(pad, mKeyboardActionListener, isShowingMoreKeysPanel()); }
            finally { pad.recycle(); }
        }
        int nativeMask = 0;
        for (int i=0; i<event.getPointerCount(); i++) {
            final int id = event.getPointerId(i);
            if (id != padId) nativeMask |= 1 << id;
        }
        if (padId >= 0) invalidate();
        if (nativeMask == 0) return true;
        final MotionEvent nativeEvent = splitBooEvent(event, nativeMask);
        try { return processBooNativeTouchEvent(nativeEvent); }
        finally { nativeEvent.recycle(); }
    }

    private boolean processBooNativeTouchEvent(final MotionEvent event) {
        if (getKeyboard() == null) {
            return false;
        }
        if (mNonDistinctMultitouchHelper != null) {''')
