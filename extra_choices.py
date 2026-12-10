# SPDX-License-Identifier: Apache-2.0
"""Immediate split-character alternatives with delayed, contact-local cell labels."""
from pathlib import Path
from d_layout import patch


def apply_extra_choices(java):
    (java/'keyboard/internal/BooExtraChoices.java').write_text(
        Path(__file__).with_name('BooExtraChoices.java').read_text())
    tracker = java/'keyboard/PointerTracker.java'
    patch(tracker, '    private PointerTracker(final int id) {', '''    private local.boo.keyboard.keyboard.internal.BooExtraChoices mBooExtras;
    private Runnable mBooExtraTimer;
    private Key mBooExtraPreviewKey;
    private int mBooExtraPreviewCode;
    private boolean mBooThumbOwner;
    private static local.boo.keyboard.keyboard.internal.BooExtraChoices.Cell booCell(Key key) {
        return new local.boo.keyboard.keyboard.internal.BooExtraChoices.Cell(
                key.getX(), key.getY(), key.getWidth(), key.getHeight());
    }
    // Queue releases are physical-owner-local for every split contact, including
    // navigation/Space controls without alternatives. Stock typing stays native.
    @Override public boolean isInExtraChoices() { return mBooExtras != null || mBooThumbOwner; }
    private void clearBooExtras() {
        if (mBooExtraTimer != null) sBooHoldHandler.removeCallbacks(mBooExtraTimer);
        mBooExtraTimer = null;
        if (mBooExtraPreviewKey != null) setReleasedKeyGraphics(mBooExtraPreviewKey, false);
        mBooExtraPreviewKey = null;
        if (mBooExtras == null) return;
        mBooExtras = null;
        sDrawingProxy.onBooExtraChoicesChanged();
    }
    private void beginBooExtras(final Key key) {
        clearBooExtras();
        mBooThumbOwner = isBooPanel();
        final boolean english = key != null && key.getCode() == -120;
        if (!mBooThumbOwner || key == null || (!english && key.getCode() <= Constants.CODE_SPACE)
                || key.getMoreKeys() == null || isBooLayerPointer()) return;
        final local.boo.keyboard.keyboard.internal.MoreKeySpec[] more = key.getMoreKeys();
        final int[] codes = new int[more.length];
        for (int i=0; i<more.length; i++) {
            if (more[i].mOutputText != null || (english ? more[i].mCode != -123
                    : more[i].mCode <= Constants.CODE_SPACE)) return;
            codes[i] = more[i].mCode;
        }
        final java.util.ArrayList<local.boo.keyboard.keyboard.internal.BooExtraChoices.Cell> cells =
                new java.util.ArrayList<>();
        final java.util.ArrayList<local.boo.keyboard.keyboard.internal.BooExtraChoices.Cell> cancelCells =
                new java.util.ArrayList<>();
        for (Key cell : mKeyboard.getSortedKeys()) {
            // EN borrows only RU's adjacent cell, never a blank/settings/footer.
            if (!cell.isSpacer() && (english ? cell.getCode() == -121
                    : cell.getCode() > Constants.CODE_SPACE)) cells.add(booCell(cell));
            // Capture visual rectangles, never expanded native hitboxes. Only the
            // center split spacer is a gap; ordinary blank slots still cancel.
            final boolean splitGap = cell.isSpacer()
                    && cell.getX() < mKeyboard.mOccupiedWidth / 2
                    && cell.getX() + cell.getWidth() > mKeyboard.mOccupiedWidth / 2;
            if (!splitGap) cancelCells.add(booCell(cell));
        }
        mBooExtras = local.boo.keyboard.keyboard.internal.BooExtraChoices.create(
                booCell(key), key.getCode(), codes, cells, cancelCells,
                mKeyboard.mOccupiedWidth, mKeyboard.mOccupiedHeight);
        if (mBooExtras == null) return;
        mBooExtraPreviewKey = key;
        mBooExtraPreviewCode = key.getCode();
        final local.boo.keyboard.keyboard.internal.BooExtraChoices owner = mBooExtras;
        mBooExtraTimer = () -> {
            if (mBooExtras != owner || mIsTrackingForActionDisabled) return;
            owner.reveal();
            sDrawingProxy.onBooExtraChoicesChanged();
        };
        sBooHoldHandler.postDelayed(mBooExtraTimer,
                local.boo.keyboard.keyboard.internal.BooExtraChoices.LABEL_DELAY_MS);
    }
    private void moveBooExtras(final int x, final int y) {
        mLastX = x; mLastY = y;
        mBooExtras.move(mKeyDetector.getTouchX(x), mKeyDetector.getTouchY(y));
        final int code = mBooExtras.code();
        if (code != mBooExtraPreviewCode || mBooExtraPreviewKey == null) {
            if (mBooExtraPreviewKey != null) setReleasedKeyGraphics(mBooExtraPreviewKey, false);
            mBooExtraPreviewKey = null;
            mBooExtraPreviewCode = code;
            if (code != local.boo.keyboard.keyboard.internal.BooExtraChoices.NONE) {
                for (Key key : mKeyboard.getSortedKeys()) {
                    for (int i=0; i<mBooExtras.size(); i++) {
                        if (mBooExtras.selected(i) && mBooExtras.cell(i).same(booCell(key))) {
                            mBooExtraPreviewKey = key;
                            sDrawingProxy.onBooExtraKeyPressed(key, code);
                            break;
                        }
                    }
                    if (mBooExtraPreviewKey != null) break;
                }
            }
        }
        if (mBooExtras.revealed()) sDrawingProxy.onBooExtraChoicesChanged();
    }
    // Only the originating half's character area is replaced. Geometry and captured
    // codes remain owner-local across layer/case redraws. Footer controls stay visible.
    public static int[] booExtraLabel(final Key key) {
        for (PointerTracker tracker : sTrackers) {
            if (tracker.mBooExtras == null || !tracker.mBooExtras.revealed()) continue;
            for (int i=0; i<tracker.mBooExtras.size(); i++) {
                if (tracker.mBooExtras.cell(i).same(booCell(key)))
                    return new int[] {tracker.mBooExtras.codeAt(i),
                            tracker.mBooExtras.selected(i) ? 1 : 0};
            }
            final Key space = tracker.mKeyboard.getKey(Constants.CODE_SPACE);
            if (key.getCode() > Constants.CODE_SPACE && !key.isSpacer()
                    && (space == null || key.getY() < space.getY())
                    && tracker.mBooExtras.inOriginHalf(booCell(key))) {
                return new int[] {local.boo.keyboard.keyboard.internal.BooExtraChoices.NONE, 0};
            }
        }
        return null;
    }

    private PointerTracker(final int id) {''')
    patch(tracker, '            startRepeatKey(key);',
          '            beginBooExtras(key);\n            startRepeatKey(key);')
    patch(tracker, '        promoteBooHold(eventTime, false); // Event time wins even if the handler is delayed.',
          '''        if (mBooExtras != null) { moveBooExtras(x, y); return; }
        promoteBooHold(eventTime, false); // Event time wins even if the handler is delayed.''')
    patch(tracker, '        promoteBooHold(eventTime, false);\n        if (isBooLayerPointer()', '''        if (mBooExtras != null) {
            // Physical release of this owner cannot phantom-release the other thumb.
            onUpEventInternal(x, y);
            sPointerTrackerQueue.remove(this);
            return;
        }
        promoteBooHold(eventTime, false);
        if (isBooLayerPointer()''')
    patch(tracker, '    private void onUpEventInternal(final int x, final int y) {', '''    private void onUpEventInternal(final int x, final int y) {
        final boolean booHadExtras = mBooExtras != null;
        if (booHadExtras) moveBooExtras(x, y);
        final int booExtraCode = booHadExtras ? mBooExtras.code()
                : local.boo.keyboard.keyboard.internal.BooExtraChoices.NONE;
        mBooThumbOwner = false;
        clearBooExtras();''')
    patch(tracker, '        detectAndSendKey(currentKey, mKeyX, mKeyY);', '''        if (booHadExtras) {
            if (booExtraCode != local.boo.keyboard.keyboard.internal.BooExtraChoices.NONE)
                callListenerOnCodeInput(currentKey, booExtraCode, mKeyX, mKeyY, false);
            // Release the DOWN-time base, not an alternative that was never pressed.
            callListenerOnRelease(currentKey, currentKey.getCode(),
                    booExtraCode == local.boo.keyboard.keyboard.internal.BooExtraChoices.NONE);
            return;
        }
        detectAndSendKey(currentKey, mKeyX, mKeyY);''')
    patch(tracker, '    public void cancelTrackingForAction() {',
          '    public void cancelTrackingForAction() {\n        mBooThumbOwner = false;\n        clearBooExtras();')
    patch(tracker, '        if (isBooLayerPointer()) cancelTrackingForAction();',
          '        if (isBooLayerPointer() || mBooExtras != null) cancelTrackingForAction();')
    patch(tracker, '    private void startLongPressTimer(final Key key) {',
          '    private void startLongPressTimer(final Key key) {\n        if (mBooExtras != null) return;')
    patch(tracker, '    public void onLongPressed() {',
          '    public void onLongPressed() {\n        if (mBooExtras != null) return;')

    # A letter's local choice may commit punctuation (Y -> ? /).
    # DOWN still consumes one-shot, but a completed base-letter release must allow
    # fresh editor capitalization again. Cancelled releases keep the existing claim.
    state = java/'keyboard/internal/KeyboardState.java'
    anchor = '''    public void onReleaseKey(final int code, final boolean withSliding, final int autoCapsFlags,
            final int recapitalizeMode) {'''
    patch(state, anchor, anchor + '''
        if (mBooSplit && Character.isLetter(code) && !withSliding) {
            mBooCase.letterCommitted();
            showBooCase(autoCapsFlags);
        }''')

    queue = java/'keyboard/internal/PointerTrackerQueue.java'
    patch(queue, '        boolean isModifier();', '''        boolean isModifier();
        default boolean isInExtraChoices() { return false; }''')
    patch(queue, '                if (!element.isModifier()) {',
          '                if (!element.isModifier() && !element.isInExtraChoices()) {')
    patch(queue, '                if (element != pointer && !element.isModifier()) {',
          '                if (element != pointer && !element.isModifier() && !element.isInExtraChoices()) {')
    patch(queue, '''                } else {
                    element.onPhantomUpEvent(eventTime);''', '''                } else if (!element.isInExtraChoices()) {
                    element.onPhantomUpEvent(eventTime);''')

    patch(java/'keyboard/internal/DrawingProxy.java', 'public interface DrawingProxy {',
          'public interface DrawingProxy {\n    void onBooExtraChoicesChanged();\n    void onBooExtraKeyPressed(Key key, int code);')
    # Borrow the exact native single-label drawing block (font, sizing, alpha,
    # shadow and baseline), excluding hints/popups. No second typography path.
    base_view = java/'keyboard/KeyboardView.java'
    base_source = base_view.read_text()
    label_start = base_source.index('        final int keyWidth = key.getWidth();',
            base_source.index('protected void onDrawKeyTopVisuals('))
    label_end = base_source.index('        // Draw hint label.', label_start)
    label_body = base_source[label_start:label_end].replace(
            'final String label = key.getLabel();',
            'final String label = booExtraText(code);').replace(
                'if (key.needsAutoXScale()) {',
                'if (key.needsAutoXScale() || code == -123) {')
    anchor = '    protected void onDrawKeyTopVisuals(final Key key,final Canvas canvas,'
    patch(base_view, anchor, '''    protected String booExtraText(final int code) {
        if (code == -120) return "EN";
        if (code == -123) return local.boo.keyboard.BooLayouts.isDvorak(getContext())
                ? "QWERTY" : "Dvorak";
        return new String(Character.toChars(code));
    }

    protected void drawBooExtraLabel(final Key key, final int code,
            final Canvas canvas, final Paint paint, final KeyDrawParams params) {
''' + label_body + '''    }

''' + anchor)

    view = java/'keyboard/MainKeyboardView.java'
    patch(view, '    private void showKeyPreview(final Key key) {', '''    @Override public void onBooExtraChoicesChanged() { invalidateAllKeys(); }

    @Override public void onBooExtraKeyPressed(final Key key, final int code) {
        key.onPressed();
        invalidateKey(key);
        if (!key.noKeyPreview()) showKeyPreview(key, booExtraText(code));
    }
    private void showKeyPreview(final Key key) { showKeyPreview(key, null); }
    private void showKeyPreview(final Key key, final String booLabel) {''')
    patch(view, 'mOriginCoords, mDrawingPreviewPlacerView, isHardwareAccelerated(), backgroundColor);',
          'mOriginCoords, mDrawingPreviewPlacerView, isHardwareAccelerated(), backgroundColor, booLabel);')
    choreographer = java/'keyboard/internal/KeyPreviewChoreographer.java'
    patch(choreographer, '''            final ViewGroup placerView, final boolean withAnimation,
            final int backgroundColor) {''', '''            final ViewGroup placerView, final boolean withAnimation,
            final int backgroundColor, final String booLabel) {''')
    patch(choreographer, 'placeKeyPreview(key, keyPreviewView, iconsSet, drawParams, keyboardOrigin, backgroundColor);',
          'placeKeyPreview(key, keyPreviewView, iconsSet, drawParams, keyboardOrigin, backgroundColor, booLabel);')
    patch(choreographer, 'final int[] originCoords, final int backgroundColor) {',
          'final int[] originCoords, final int backgroundColor, final String booLabel) {')
    # Cancel a previous dismissal before reusing its Key-bound view (A -> B -> A).
    patch(choreographer, '''        KeyPreviewView keyPreviewView = mShowingKeyPreviewViews.remove(key);
        if (keyPreviewView != null) {
            keyPreviewView.setScaleX(1);''', '''        KeyPreviewView keyPreviewView = mShowingKeyPreviewViews.remove(key);
        if (keyPreviewView != null) {
            final Object oldTag = keyPreviewView.getTag();
            if (oldTag instanceof KeyPreviewAnimators) ((KeyPreviewAnimators)oldTag).cancel();
            keyPreviewView.setScaleX(1);''')
    patch(choreographer, '''        if (tag instanceof Animator) {
            ((Animator)tag).cancel();
        }''', '''        if (tag instanceof KeyPreviewAnimators) {
            ((KeyPreviewAnimators)tag).cancel();
        }''')
    patch(choreographer, '        public void startDismiss() {',
          '        public void cancel() { mDismissAnimator.cancel(); }\n\n        public void startDismiss() {')
    patch(choreographer, 'keyPreviewView.setPreviewVisual(key, iconsSet, drawParams, backgroundColor);',
          'keyPreviewView.setPreviewVisual(key, iconsSet, drawParams, backgroundColor, booLabel);')
    preview = java/'keyboard/internal/KeyPreviewView.java'
    patch(preview, 'final KeyDrawParams drawParams, final int backgroundColor) {',
          'final KeyDrawParams drawParams, final int backgroundColor, final String booLabel) {')
    patch(preview, 'if (iconId != KeyboardIconsSet.ICON_UNDEFINED) {',
          'if (booLabel == null && iconId != KeyboardIconsSet.ICON_UNDEFINED) {')
    patch(preview, 'setTextAndScaleX(key.getPreviewLabel());',
          'setTextAndScaleX(booLabel != null ? booLabel : key.getPreviewLabel());')
    patch(view, '''        if (key.getCode() == BooDrag.TOUCHPAD_CODE) return;
        if (mBooThumbs.draw''', '''        final int[] extra = PointerTracker.booExtraLabel(key);
        if (extra != null) {
            if (extra[0] == local.boo.keyboard.keyboard.internal.BooExtraChoices.NONE) return;
            final Paint saved = new Paint(paint);
            try {
                paint.setTypeface(key.selectTypeface(params));
                paint.setTextSize(key.selectTextSize(params));
                paint.setColor(key.selectTextColor(params));
                paint.setTextAlign(Paint.Align.CENTER);
                paint.setTextScaleX(1.0f);
                final float baseline = key.getHeight() / 2.0f
                        + local.boo.keyboard.latin.utils.TypefaceUtils.getReferenceCharHeight(paint) / 2.0f;
                final int savedCanvas = canvas.save();
                try {
                    mBooSymbolLabels.align(getKeyboard(), key, extra[0],
                            booExtraText(extra[0]), canvas, params);
                    drawBooExtraLabel(key, extra[0], canvas, paint, params);
                } finally { canvas.restoreToCount(savedCanvas); }
                if (extra[1] != 0) {
                    paint.setStrokeWidth(Math.max(1.0f, paint.getTextSize() * 0.06f));
                    final float y = Math.min(key.getHeight()*0.9f, baseline+paint.getTextSize()*0.18f);
                    canvas.drawLine(key.getWidth()*0.35f,y,key.getWidth()*0.65f,y,paint);
                }
            } finally { paint.set(saved); }
            return;
        }
        if (key.getCode() == BooDrag.TOUCHPAD_CODE) return;
        if (mBooThumbs.draw''')
