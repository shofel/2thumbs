// SPDX-License-Identifier: Apache-2.0
package local.boo.keyboard.keyboard;

import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.drawable.Drawable;
import local.boo.keyboard.keyboard.internal.KeyDrawParams;
import local.boo.keyboard.keyboard.internal.KeyboardIconsSet;
import local.boo.keyboard.latin.common.BooKeys;
import local.boo.keyboard.latin.common.Constants;
import local.boo.keyboard.latin.utils.TypefaceUtils;

/** Visuals only: one cap-height frame/baseline, independent of glyph/asset padding. */
public final class BooThumbs {
    private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Path path = new Path();

    public boolean draw(Keyboard keyboard, Key key, Canvas canvas, KeyDrawParams params) {
        if (keyboard == null || keyboard.mId.mSubtype == null
                || !local.boo.keyboard.BooLayouts.isSplitLayout(keyboard.mId.mSubtype.getKeyboardLayoutSet())) return false;
        final Key nav = keyboard.getKey(BooKeys.MOMENTARY_NUMBERS);
        final Key space = keyboard.getKey(Constants.CODE_SPACE);
        if (nav == null || space == null || nav.getY() != space.getY()
                || key.getY() != space.getY()) return false;
        final int code = key.getCode();
        final boolean enter = key.getX() > keyboard.mOccupiedWidth / 2
                && key.getX() < space.getX();
        if (!enter && code != Constants.CODE_SPACE && code != Constants.CODE_DELETE
                && code != Constants.CODE_SHIFT) return false;

        paint.setStyle(Paint.Style.FILL);
        paint.setStrokeWidth(0f);
        paint.setTypeface(nav.selectTypeface(params));
        paint.setTextSize(nav.selectTextSize(params));
        paint.setTextScaleX(1f);
        paint.setColor(params.mFunctionalTextColor);
        paint.clearShadowLayer();
        // Identical to KeyboardView's label baseline for NAV/ABC/123.
        final float height = TypefaceUtils.getReferenceCharHeight(paint);
        final float baseline = (key.getHeight() + height) * .5f;
        final float stroke = Math.max(1f, height * .10f);
        final float width = Math.min(key.getWidth() * .60f, height * 1.5f);
        final float cx = key.getWidth() * .5f;
        final float l = cx - width * .5f + stroke * .5f;
        final float r = cx + width * .5f - stroke * .5f;
        final float t = baseline - height + stroke * .5f;
        final float b = baseline - stroke * .5f;
        final float cy = (t+b) * .5f;
        paint.setStyle(Paint.Style.STROKE);
        paint.setStrokeWidth(stroke);
        paint.setStrokeCap(Paint.Cap.ROUND);
        paint.setStrokeJoin(Paint.Join.ROUND);
        path.reset();

        if (code == Constants.CODE_SPACE) {
            path.moveTo(l,t); path.lineTo(l,b); path.lineTo(r,b); path.lineTo(r,t);
        } else if (code == Constants.CODE_DELETE) {
            path.moveTo(l,cy); path.lineTo(l+height*.38f,t); path.lineTo(r,t);
            path.lineTo(r,b); path.lineTo(l+height*.38f,b); path.close();
            float x=(l+r+height*.27f)*.5f, d=height*.19f;
            path.moveTo(x-d,cy-d); path.lineTo(x+d,cy+d);
            path.moveTo(x-d,cy+d); path.lineTo(x+d,cy-d);
        } else if (code == Constants.CODE_SHIFT) {
            float shoulder=t+(b-t)*.48f, stem=width*.18f;
            path.moveTo(cx,t); path.lineTo(r,shoulder); path.lineTo(cx+stem,shoulder);
            path.lineTo(cx+stem,b); path.lineTo(cx-stem,b);
            path.lineTo(cx-stem,shoulder); path.lineTo(l,shoulder); path.close();
            if (keyboard.mId.mElementId != KeyboardId.ELEMENT_ALPHABET)
                paint.setStyle(Paint.Style.FILL_AND_STROKE);
        } else if (KeyboardIconsSet.NAME_ENTER_KEY.equals(KeyboardIconsSet.getIconName(key.getIconId()))) {
            path.moveTo(r,t); path.lineTo(r,cy); path.lineTo(l,cy);
            path.moveTo(l+height*.42f,t); path.lineTo(l,cy); path.lineTo(l+height*.42f,b);
        } else {
            // Preserve editor-specific Search/Send/Next/custom labels, not a fake Return action.
            final String label=key.getLabel();
            if (label != null) {
                paint.setStyle(Paint.Style.FILL);
                paint.setTextAlign(Paint.Align.CENTER);
                paint.setTextScaleX(Math.min(1f,key.getWidth()*.84f/Math.max(1f,paint.measureText(label))));
                canvas.drawText(label,cx,baseline,paint);
            } else {
                Drawable icon=key.getIcon(keyboard.mIconsSet,255);
                if (icon != null) {
                    float iw=Math.min(width,height*icon.getIntrinsicWidth()/Math.max(1f,icon.getIntrinsicHeight()));
                    icon.setBounds(Math.round(cx-iw/2),Math.round(baseline-height),Math.round(cx+iw/2),Math.round(baseline));
                    icon.draw(canvas);
                }
            }
            return true;
        }
        canvas.drawPath(path,paint);
        return true;
    }
}
