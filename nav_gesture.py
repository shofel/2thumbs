# SPDX-License-Identifier: Apache-2.0
from pathlib import Path
from d_layout import patch


def apply_touchpad(main):
    java=main/'java/rkr/simplekeyboard/inputmethod'
    for name in ('BooDrag.java','BooTouchpad.java'):
        (java/'keyboard'/name).write_text(Path(__file__).with_name(name).read_text())
    view=java/'keyboard/MainKeyboardView.java'
    anchor='public final class MainKeyboardView extends KeyboardView implements MoreKeysPanel.Controller, DrawingProxy {'
    patch(view,anchor,anchor+'''
    private final BooTouchpad mBooTouchpad = new BooTouchpad();

    public android.graphics.RectF getBooCursorBounds() { return mBooTouchpad.getBounds(); }

    @Override protected void onDraw(final Canvas canvas) {
        super.onDraw(canvas);
        mBooTouchpad.draw(canvas, getKeyboard(), getKeyDrawParams());
    }

    @Override protected void onDrawKeyBackground(final Key key, final Canvas canvas,
            final android.graphics.drawable.Drawable background) {
        if (key.getCode() != BooDrag.TOUCHPAD_CODE) super.onDrawKeyBackground(key, canvas, background);
    }
''')
    patch(view,'        mSpaceKey = keyboard.getKey(Constants.CODE_SPACE);','''        mBooTouchpad.configure(keyboard, getPaddingLeft(), getPaddingTop(),
                getResources().getDisplayMetrics().density);
        mSpaceKey = keyboard.getKey(Constants.CODE_SPACE);''')
    patch(view,'    public boolean onTouchEvent(final MotionEvent event) {','''    public boolean onTouchEvent(final MotionEvent event) {
        if (mBooTouchpad.onTouch(event, mKeyboardActionListener, isShowingMoreKeysPanel())) {
            invalidate();
            return true;
        }''')
    patch(view,'    public void cancelAllOngoingEvents() {','''    public void cancelAllOngoingEvents() {
        mBooTouchpad.cancelMotion();''')
    patch(view,'    public void onHideWindow() {','''    public void onHideWindow() {
        mBooTouchpad.cancelMotion();''')
    patch(view,'        if (key.altCodeWhileTyping()) {','''        if (key.getCode() == BooDrag.TOUCHPAD_CODE) return;
        if (key.altCodeWhileTyping()) {''')
    patch(java/'latin/inputlogic/InputLogic.java','            case BooKeys.NAV:','''            case -114: // Touchpad geometry marker: never text or a key action.
            case BooKeys.NAV:''')
