# SPDX-License-Identifier: Apache-2.0
"""Dim the DOWN-time half of held controls, without changing input admission."""
from d_layout import patch


def apply_held_half(java):
    tracker = java/'keyboard/PointerTracker.java'
    patch(tracker, '    private int mBooLayerCode;', '''    private int mBooLayerCode;
    private boolean mBooDownRight;
    private int mBooDownX, mBooDownY, mBooDownWidth, mBooDownHeight;

    private void captureBooDownHalf(final Key key, final int x) {
        // Snapshot geometry before queue callbacks or our own press can rebind keys.
        mBooDownRight = mKeyDetector.getTouchX(x) >= mKeyboard.mOccupiedWidth / 2;
        mBooDownX = key == null ? 0 : key.getX();
        mBooDownY = key == null ? 0 : key.getY();
        mBooDownWidth = key == null ? 0 : key.getWidth();
        mBooDownHeight = key == null ? 0 : key.getHeight();
    }

    private void clearBooHeldHalf() {
        final boolean changed = mBooDownWidth > 0 && mBooLayerCode != 0;
        mBooDownWidth = 0;
        if (changed) sDrawingProxy.onBooHeldHalfChanged();
    }

    public static void clearBooHeldHalves() {
        // Static trackers outlive the active queue and may be reused by pointer ID.
        for (final PointerTracker tracker : sTrackers) tracker.mBooDownWidth = 0;
        sDrawingProxy.onBooHeldHalfChanged();
    }

    public static int booKeyAlpha(final Key key, final int keyboardWidth) {
        if (key == null || key.isSpacer() || keyboardWidth <= 0) return 255;
        final boolean right = key.getX() * 2 + key.getWidth() >= keyboardWidth;
        boolean occupied = false;
        for (final PointerTracker tracker : sTrackers) {
            if (tracker.mIsTrackingForActionDisabled || tracker.mBooLayerCode == 0
                    || tracker.mBooDownWidth <= 0) continue;
            // Keep each held control bright, including its replacement on a borrowed layer.
            if (tracker.mBooDownWidth > 0 && key.getX() == tracker.mBooDownX
                    && key.getY() == tracker.mBooDownY
                    && key.getWidth() == tracker.mBooDownWidth
                    && key.getHeight() == tracker.mBooDownHeight) return 255;
            if (tracker.mBooDownRight == right) occupied = true;
        }
        return occupied ? 72 : 255;
    }''')
    patch(tracker, '''        final Key key = getKeyOn(x, y);
        mBogusMoveEventDetector.onActualDownEvent(x, y);''', '''        final Key key = getKeyOn(x, y);
        captureBooDownHalf(key, x);
        mBogusMoveEventDetector.onActualDownEvent(x, y);''')
    patch(tracker, '''        mIsTrackingForActionDisabled = false;
        resetKeySelectionByDraggingFinger();''', '''        mIsTrackingForActionDisabled = false;
        if (mBooLayerCode != 0) sDrawingProxy.onBooHeldHalfChanged();
        resetKeySelectionByDraggingFinger();''')
    patch(tracker, '        mBooLayerCode = booContactCode(mBooDual.holdCode());', '''        mBooLayerCode = booContactCode(mBooDual.holdCode());
        sDrawingProxy.onBooHeldHalfChanged();''')
    # Cleanup is visual-only: even popup early returns and stale queue entries clear.
    for signature in ('private void onUpEventInternal(final int x, final int y)',
                      'public void cancelTrackingForAction()', 'private void cancelBooHold()'):
        patch(tracker, '    ' + signature + ' {',
              '    ' + signature + ' {\n        clearBooHeldHalf();')

    patch(java/'keyboard/internal/DrawingProxy.java', 'public interface DrawingProxy {',
          'public interface DrawingProxy {\n    void onBooHeldHalfChanged();')
    view = java/'keyboard/MainKeyboardView.java'
    patch(view, '    public void cancelAllOngoingEvents() {', '''    public void cancelAllOngoingEvents() {
        PointerTracker.clearBooHeldHalves();''')
    patch(view, '    @Override public void onBooExtraChoicesChanged()', '''    @Override public void onBooHeldHalfChanged() { invalidateAllKeys(); }

    @Override protected int getBooKeyAlpha(final Key key) {
        final Keyboard keyboard = getKeyboard();
        return booSplitKeyboard(keyboard)
                ? PointerTracker.booKeyAlpha(key, keyboard.mOccupiedWidth) : 255;
    }

    @Override public void onBooExtraChoicesChanged()''')

    base = java/'keyboard/KeyboardView.java'
    source = base.read_text()
    signature = '''    private void onDrawKey(final Key key, final Canvas canvas,
            final Paint paint) {'''
    start = source.index(signature)
    end = source.index('\n    }\n\n    // Draw key background.', start) + len('\n    }')
    body = source[start + len(signature):end - len('\n    }')]
    replacement = '''    protected int getBooKeyAlpha(final Key key) { return 255; }

''' + signature + '''
        // Composite the WHOLE key: background, custom controls, icons and extras.
        // Paint alpha alone misses custom drawing and mutates reused paint state.
        final int booAlpha = getBooKeyAlpha(key);
        final int booCanvas = booAlpha < 255
                ? canvas.saveLayerAlpha(null, booAlpha) : canvas.save();
        try {''' + '\n'.join('    ' + line if line else '' for line in body.split('\n')) + '''
        } finally { canvas.restoreToCount(booCanvas); }
    }'''
    patch(base, source[start:end], replacement)
