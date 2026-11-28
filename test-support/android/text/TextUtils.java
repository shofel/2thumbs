// SPDX-License-Identifier: Apache-2.0
package android.text;

/** Host-only implementation of the one Android helper used by the parser test. */
public final class TextUtils {
    private TextUtils() {}
    public static boolean isEmpty(CharSequence text) {
        return text == null || text.length() == 0;
    }
}
