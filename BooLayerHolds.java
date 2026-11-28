// SPDX-License-Identifier: Apache-2.0
package local.boo.keyboard.keyboard.internal;

import java.util.LinkedHashMap;

/** Pure layer ownership: last held layer wins; releasing one owner preserves the others. */
public final class BooLayerHolds {
    public static final int SYMBOLS = -116, NUMBERS = -117;
    public static final int RETURN_HOLD = -118, SPACE_HOLD = -119;
    public static final long TAP_MS = 200;
    // Native event uptime, not handler processing time: slow layout loads must not turn taps into holds.
    private static long inputTime;
    public static void setEventTime(long time) { inputTime = time; }
    public static long eventTime() { return inputTime; }
    private static final class Hold {
        int layer;
        boolean languageChooser;
        final long down;
        final boolean momentary;
        int owners = 1;
        boolean chord;
        Hold(int code, int currentLayer, long now) {
            code = role(code);
            momentary = code == RETURN_HOLD || code == SPACE_HOLD;
            int auxiliary = code == SYMBOLS || code == RETURN_HOLD ? 5 : 6;
            // Mirror the left switch destination on the right as well: on SYM,
            // Return holds alphabet; on NUM, Space holds alphabet. Capture once
            // when this owner starts; right roles remain momentary, never latching.
            layer = currentLayer == auxiliary ? 0 : auxiliary;
            down = now;
        }
    }
    private final LinkedHashMap<Integer, Hold> holds = new LinkedHashMap<>();
    private int base, shift;
    public static int contactCode(int role, int pointerId) {
        if (pointerId < 0 || pointerId > 31 || role > SYMBOLS || role < SPACE_HOLD)
            throw new IllegalArgumentException("Invalid layer contact");
        return -2000 - pointerId * 4 - (SYMBOLS - role);
    }
    public static int role(int code) {
        return code <= -2000 && code >= -2127 ? SYMBOLS - ((-code - 2000) % 4) : code;
    }
    public static boolean isLayerCode(int code) {
        int role = role(code);
        return role <= SYMBOLS && role >= SPACE_HOLD;
    }
    public boolean active() { return !holds.isEmpty(); }
    public boolean choosingLanguage() {
        for (Hold hold : holds.values()) if (hold.languageChooser) return true;
        return false;
    }
    /** Commit alphabet, retaining NUM contacts as visible chooser owners until their UP. */
    public void selectLanguage() {
        base = 0;
        otherKey(); // No surviving dedicated switch may latch its old destination.
        for (Hold hold : holds.values()) {
            if (hold.layer == 6) hold.languageChooser = true;
            hold.layer = 0; // Existing owners cannot resurrect the pre-selection auxiliary layer.
        }
    }
    public int baseShift() { return shift; }
    public void clear() { holds.clear(); }
    public void otherKey() { for (Hold hold : holds.values()) hold.chord = true; }
    public int press(int code, int currentLayer, int currentShift, long now) {
        if (!isLayerCode(code)) throw new IllegalArgumentException("Not a layer role");
        boolean nested = active();
        if (!nested) { base = currentLayer; shift = currentShift; }
        otherKey();
        Hold hold = holds.get(code);
        if (hold != null) { hold.owners++; hold.chord = true; }
        else { hold = new Hold(code, currentLayer, now); hold.chord = nested; holds.put(code, hold); }
        return visibleLayer();
    }
    public int release(int code, boolean cancel, long now) {
        Hold hold = holds.get(code);
        if (hold == null) return -1; // stale UP after lifecycle reset
        if (--hold.owners > 0) return visibleLayer();
        holds.remove(code);
        if (!cancel && !hold.momentary && !hold.chord && now - hold.down < TAP_MS) {
            base = hold.layer; // Latch the destination captured on DOWN, including alphabet.
            if (base == 0) shift = 0;
        }
        return visibleLayer();
    }
    private int visibleLayer() {
        int layer = base;
        for (Hold hold : holds.values()) layer = hold.layer;
        return layer;
    }
}
