// SPDX-License-Identifier: Apache-2.0
package local.boo.keyboard.keyboard.internal;

/** Pure arbitration for right-side tap keys. A Space hold may also move the cursor without releasing its layer. */
public final class BooDualRole {
    private enum Phase { IDLE, PENDING, HELD, CURSOR, HELD_CURSOR, DELETE_SWIPE }
    private Phase phase = Phase.IDLE;
    private int code;
    private long due;
    public void begin(int tapCode, long down, long timeout) {
        if (tapCode != 10 && tapCode != 32 && tapCode != -5) throw new IllegalArgumentException("Not a right-footer role");
        code = tapCode; due = down + timeout; phase = Phase.PENDING;
    }
    public boolean active() { return phase != Phase.IDLE; }
    public boolean held() { return phase == Phase.HELD || phase == Phase.HELD_CURSOR; }
    public boolean heldSpace() { return code == 32 && held(); }
    public boolean cursor() { return phase == Phase.CURSOR || phase == Phase.HELD_CURSOR; }
    public boolean pending() { return phase == Phase.PENDING; }
    public int holdCode() { return code == -5 ? BooShiftState.RIGHT_HOLD
            : code == 10 ? BooLayerHolds.RETURN_HOLD : BooLayerHolds.SPACE_HOLD; }
    public boolean promote(long now, boolean chord) {
        if (!pending() || (!chord && now < due)) return false;
        phase = Phase.HELD; return true;
    }
    public boolean claimCursor(boolean enabled, int horizontalDistance, int threshold) {
        if (!enabled || code != 32 || (!pending() && phase != Phase.HELD)
                || Math.abs(horizontalDistance) < threshold) return false;
        phase = held() ? Phase.HELD_CURSOR : Phase.CURSOR; return true;
    }
    public boolean deleteSwipe() { return phase == Phase.DELETE_SWIPE; }
    public boolean claimDeleteSwipe(boolean enabled, int horizontalDistance, int threshold) {
        if (!enabled || code != -5 || !pending() || Math.abs(horizontalDistance) < threshold) return false;
        phase = Phase.DELETE_SWIPE; return true;
    }
    public void clear() { phase = Phase.IDLE; }
}
