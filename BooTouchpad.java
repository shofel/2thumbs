// SPDX-License-Identifier: Apache-2.0
package local.boo.keyboard.keyboard;

import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.RectF;
import android.graphics.Rect;
import local.boo.keyboard.keyboard.internal.KeyDrawParams;
import local.boo.keyboard.latin.common.BooKeys;
import local.boo.keyboard.latin.utils.TypefaceUtils;
import android.view.MotionEvent;
import local.boo.keyboard.latin.common.Constants;

/** Owns only streams whose first single-finger DOWN is inside NAV's cursor surface. */
public final class BooTouchpad {
    private final RectF bounds = new RectF();
    private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final BooDrag drag = new BooDrag();
    private boolean owned;
    private int pointer = -1;
    private final Rect referenceInk = new Rect();
    private float stepX=12, stepY=28;

    public void configure(Keyboard keyboard, int paddingLeft, int paddingTop, float scale) {
        final RectF next = new RectF();
        final Key marker = keyboard.getKey(BooDrag.TOUCHPAD_CODE);
        if (marker != null) {
            next.set(marker.getX()+paddingLeft, marker.getY()+paddingTop,
                    marker.getX()+marker.getWidth()+paddingLeft,
                    marker.getY()+marker.getHeight()+paddingTop);
            if (next.width() <= 0 || next.height() <= 0) next.setEmpty();
        }
        if (!next.equals(bounds)) cancelMotion();
        bounds.set(next);
        if (marker != null) {
            stepX=Math.max(8*scale, marker.getWidth()*0.28f);
            stepY=Math.max(18*scale, marker.getHeight()*0.50f);
        }
    }

    /** Split layouts route this pointer separately so the opposite thumb stays native. */
    public int ownedPointerId() { return owned ? pointer : -1; }
    public void cancelTouch() { drag.cancel(); owned = false; pointer = -1; }

    /** Read-only snapshot for the shell-protected scratch diagnostic. */
    public RectF getBounds() { return new RectF(bounds); }

    /** Keep ownership until UP/CANCEL so a cancelled drag cannot turn into a footer tap. */
    public void cancelMotion() { drag.cancel(); }

    public boolean onTouch(MotionEvent event, KeyboardActionListener listener, boolean popup) {
        final int action=event.getActionMasked();
        if (action == MotionEvent.ACTION_DOWN) {
            owned=false; pointer=-1; drag.cancel();
            if (!popup && event.getPointerCount()==1 && bounds.contains(event.getX(),event.getY())) {
                owned=true; pointer=event.getPointerId(0);
                drag.begin(event.getX(), event.getY(), stepX, stepY);
            }
        }
        if (!owned) return false;
        if (action == MotionEvent.ACTION_POINTER_DOWN || event.getPointerCount()>1) {
            drag.cancel();
        } else if (action == MotionEvent.ACTION_MOVE && drag.isActive()) {
            final int index=event.findPointerIndex(pointer);
            if (index < 0 || popup) drag.cancel();
            else {
                // The 1u box owns DOWN only; an anchored swipe may continue past its edge.
                drag.move(event.getX(index),event.getY(index),code -> listener.onCodeInput(code,
                        Constants.NOT_A_COORDINATE, Constants.NOT_A_COORDINATE, false));
            }
        }
        if (action==MotionEvent.ACTION_UP || action==MotionEvent.ACTION_CANCEL) {
            drag.cancel(); owned=false; pointer=-1;
        }
        return true;
    }

    public void draw(Canvas canvas, Keyboard keyboard, KeyDrawParams params) {
        if (bounds.isEmpty() || keyboard == null) return;
        final Key marker=keyboard.getKey(BooDrag.TOUCHPAD_CODE);
        final Key reference=keyboard.getKey(BooKeys.PAGE_UP);
        if (marker == null || reference == null || reference.getLabel() == null) return;
        final String label=reference.getLabel();
        final KeyDrawParams referenceParams=params.mayCloneAndUpdateParams(
                reference.getHeight(),reference.getVisualAttributes());
        paint.setStyle(Paint.Style.FILL); paint.setStrokeWidth(0f);
        paint.setTypeface(reference.selectTypeface(referenceParams));
        paint.setTextSize(reference.selectTextSize(referenceParams));
        paint.setTextScaleX(1f); paint.clearShadowLayer();
        final float capHeight=TypefaceUtils.getReferenceCharHeight(paint);
        paint.getTextBounds(label,0,label.length(),referenceInk);
        if (referenceInk.isEmpty()) return;
        // Same visible vertical frame as the adjacent native navigation arrow, not the key box.
        final float baseline=bounds.top+reference.getY()-marker.getY()
                +(reference.getHeight()+capHeight)*.5f;
        final float cy=baseline+(referenceInk.top+referenceInk.bottom)*.5f;
        final float height=Math.min(referenceInk.height(),bounds.width()*.65f);
        final float stroke=Math.max(1f,height*.065f);
        paint.setColor(reference.selectTextColor(referenceParams));
        paint.setAlpha(paint.getAlpha()*params.mAnimAlpha/255);
        paint.setStyle(Paint.Style.STROKE);
        // A modest weight change gives drag feedback without a separate surface or faded idle icon.
        final float activeStroke=stroke*(drag.isActive()?1.15f:1f);
        paint.setStrokeWidth(activeStroke);
        paint.setStrokeCap(Paint.Cap.ROUND); paint.setStrokeJoin(Paint.Join.ROUND);
        final float cx=bounds.centerX(), r=(height-activeStroke)*.5f, tip=height*.14f;
        canvas.drawLine(cx-r,cy,cx+r,cy,paint); canvas.drawLine(cx,cy-r,cx,cy+r,paint);
        canvas.drawLine(cx-r,cy,cx-r+tip,cy-tip,paint);
        canvas.drawLine(cx-r,cy,cx-r+tip,cy+tip,paint);
        canvas.drawLine(cx+r,cy,cx+r-tip,cy-tip,paint);
        canvas.drawLine(cx+r,cy,cx+r-tip,cy+tip,paint);
        canvas.drawLine(cx,cy-r,cx-tip,cy-r+tip,paint);
        canvas.drawLine(cx,cy-r,cx+tip,cy-r+tip,paint);
        canvas.drawLine(cx,cy+r,cx-tip,cy+r-tip,paint);
        canvas.drawLine(cx,cy+r,cx+tip,cy+r-tip,paint);
    }
}
