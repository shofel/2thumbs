// SPDX-License-Identifier: Apache-2.0
package local.boo.keyboard.keyboard;

import local.boo.keyboard.latin.common.BooKeys;

/** Relative, bounded cursor steps. No Android state, velocity, fling or release action. */
public final class BooDrag {
    public static final int TOUCHPAD_CODE = -114;
    public interface Sink { void step(int code); }
    private boolean active;
    private float lastX, lastY, residualX, residualY, unitX, unitY;

    public boolean isActive() { return active; }

    public void begin(float x, float y, float stepX, float stepY) {
        cancel();
        if (!Float.isFinite(x) || !Float.isFinite(y) || !Float.isFinite(stepX)
                || !Float.isFinite(stepY) || stepX <= 0 || stepY <= 0) {
            throw new IllegalArgumentException("Finite positive gesture thresholds required");
        }
        lastX=x; lastY=y; unitX=stepX; unitY=stepY; active=true;
    }

    public void move(float x, float y, Sink sink) {
        if (!active) return;
        if (!Float.isFinite(x) || !Float.isFinite(y)) { cancel(); return; }
        residualX += x-lastX; residualY += y-lastY;
        lastX=x; lastY=y;
        if (!Float.isFinite(residualX) || !Float.isFinite(residualY)) { cancel(); return; }
        final int horizontal = consume(residualX, unitX);
        final int vertical = consume(residualY, unitY);
        // Discard excess catch-up rather than carrying it into stationary events.
        residualX %= unitX; residualY %= unitY;
        for (int i=0; active && i<Math.abs(horizontal); i++) {
            sink.step(horizontal < 0 ? BooKeys.LEFT : BooKeys.RIGHT);
        }
        for (int i=0; active && i<Math.abs(vertical); i++) {
            sink.step(vertical < 0 ? BooKeys.UP : BooKeys.DOWN);
        }
    }

    private static int consume(float distance, float unit) {
        return Math.max(-8, Math.min(8, (int)(distance/unit)));
    }

    public void cancel() { active=false; residualX=residualY=0; }
}
