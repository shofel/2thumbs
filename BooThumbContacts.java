// SPDX-License-Identifier: Apache-2.0
package local.boo.keyboard.keyboard.internal;

/** One admitted contact per DOWN-time half. Rejected contacts never inherit ownership. */
public final class BooThumbContacts {
    private final int[] owners = {-1, -1};
    private int accepted;
    public void reset() { owners[0] = owners[1] = -1; accepted = 0; }
    public boolean down(int id, int x, int width) {
        int area = x < width / 2 ? 0 : 1;
        if (owners[area] != -1) return false;
        owners[area] = id;
        accepted |= 1 << id;
        return true;
    }
    public boolean accepts(int id) { return (accepted & (1 << id)) != 0; }
    public int mask() { return accepted; }
    public void up(int id) {
        accepted &= ~(1 << id);
        for (int area = 0; area < owners.length; area++)
            if (owners[area] == id) owners[area] = -1;
    }
}
