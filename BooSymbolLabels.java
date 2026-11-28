// SPDX-License-Identifier: Apache-2.0
package local.boo.keyboard.keyboard;

import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Rect;
import local.boo.keyboard.keyboard.internal.KeyDrawParams;
import local.boo.keyboard.latin.utils.TypefaceUtils;

/** Shared visual frames for the left SYM half; native font, color and input stay native. */
public final class BooSymbolLabels {
    private final Paint measure = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Rect ink = new Rect();

    public boolean matches(Keyboard keyboard, Key key) {
        return matches(keyboard, key, key.getCode());
    }
    private boolean matches(Keyboard keyboard, Key key, int code) {
        return keyboard != null && keyboard.mId.mSubtype != null
                && local.boo.keyboard.BooLayouts.isSplitLayout(keyboard.mId.mSubtype.getKeyboardLayoutSet())
                && keyboard.mId.mElementId == KeyboardId.ELEMENT_SYMBOLS
                && key.getX() < keyboard.mOccupiedWidth / 2
                && "+-*=%!?:;,@#$₽§".indexOf(code) >= 0;
    }

    /** Only artwork transforms. Caller saves/restores Canvas around native label drawing. */
    public void align(Key key, Canvas canvas, KeyDrawParams params) {
        align(key, key.getCode(), key.getLabel(), canvas, params);
    }
    /** Local choices share native symbol frames, using displayed code rather than covered key. */
    public void align(Keyboard keyboard, Key key, int code, String label,
            Canvas canvas, KeyDrawParams params) {
        if (matches(keyboard, key, code)) align(key, code, label, canvas, params);
    }
    private void align(Key key, int code, String label, Canvas canvas, KeyDrawParams params) {
        // Comma/semicolon descenders and colon dots keep their normal typographic positions.
        if (":;,".indexOf(code) >= 0) return;
        if (label == null) return;
        measure.setTypeface(key.selectTypeface(params));
        measure.setTextSize(key.selectTextSize(params));
        measure.setTextScaleX(1f);
        final float height=TypefaceUtils.getReferenceCharHeight(measure);
        measure.getTextBounds(label,0,label.length(),ink);
        if (ink.isEmpty()) return;
        final float scale=Math.min(1f,height/ink.height());
        final float cx=key.getWidth()*.5f;
        final float baseline=(key.getHeight()+height)*.5f;
        if ("+-*=%".indexOf(code) >= 0) {
            // Math operators share an optical midline, including the otherwise raised asterisk.
            canvas.translate(cx,key.getHeight()*.5f);
            canvas.scale(scale,scale);
            canvas.translate(-cx,-baseline-(ink.top+ink.bottom)*.5f);
        } else {
            // Cap-like punctuation and markers share one visible capital frame and baseline.
            canvas.translate(cx,baseline);
            canvas.scale(scale,scale);
            canvas.translate(-cx,-baseline-ink.bottom);
        }
    }
}
