// SPDX-License-Identifier: Apache-2.0
package local.boo.keyboard.keyboard.internal;

import java.util.LinkedHashMap;

/** Split-only letter casing; independent from temporary SYM/NUM ownership. */
public final class BooShiftState {
    public static final int RIGHT_HOLD = -122;
    private static final class Contact {
        final long down;
        final boolean left, doubleTap, autoBefore;
        boolean chord;
        Contact(int code, long now, boolean doubleTap, boolean autoBefore) {
            down = now; left = ((-code - 2200) % 2) == 0;
            this.doubleTap = left && doubleTap; this.autoBefore = autoBefore;
        }
    }
    private final LinkedHashMap<Integer, Contact> contacts = new LinkedHashMap<>();
    private boolean caps, oneShot, suppressAuto;
    public static int contactCode(boolean left, int pointerId) {
        if (pointerId < 0 || pointerId > 31) throw new IllegalArgumentException("Invalid Shift contact");
        return -2200 - pointerId * 2 - (left ? 0 : 1);
    }
    public static boolean isShiftCode(int code) { return code <= -2200 && code >= -2263; }
    public void clear() { contacts.clear(); caps = oneShot = suppressAuto = false; }
    public void otherKey() { for (Contact c : contacts.values()) c.chord = true; }
    public void press(int code, long now, boolean doubleTap, boolean automatic) {
        if (!isShiftCode(code)) throw new IllegalArgumentException("Invalid Shift code");
        if (contacts.containsKey(code)) return;
        boolean nested = !contacts.isEmpty();
        otherKey();
        Contact c = new Contact(code, now, doubleTap, automatic && !suppressAuto);
        c.chord = nested;
        contacts.put(code, c);
    }
    /** Return true only for a completed dedicated-left tap (eligible for the native double-tap timer). */
    public boolean release(int code, long now, boolean cancel) {
        Contact c = contacts.remove(code);
        if (c == null || cancel || !c.left || c.chord || now - c.down >= BooLayerHolds.TAP_MS) return false;
        if (caps) { caps = false; oneShot = false; suppressAuto = true; }
        else if (c.doubleTap) { caps = true; oneShot = suppressAuto = false; }
        else if (oneShot || c.autoBefore) { oneShot = false; suppressAuto = true; }
        else { oneShot = true; suppressAuto = false; }
        return true;
    }
    /** Claim tapped or automatic first-letter capitalization at DOWN, before queued commit. */
    public void letterPressed(boolean allCharacters) {
        // An editor requesting every character uppercase is not first-letter capitalization.
        if (oneShot || !allCharacters) {
            oneShot = false;
            // The editor still describes the position before this pending letter, even without a Shift tap.
            // Held Shift and Caps retain priority in mode(); fresh auto-caps can return after commit.
            suppressAuto = true;
        }
    }
    public void letterCommitted() { oneShot = suppressAuto = false; }
    public int mode(boolean automatic) {
        if (caps) return 3;
        if (oneShot || !contacts.isEmpty()) return 1;
        return automatic && !suppressAuto ? 2 : 0;
    }
}
