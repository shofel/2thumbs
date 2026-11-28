// SPDX-License-Identifier: Apache-2.0
package local.boo.keyboard;

import android.content.Context;
import android.content.SharedPreferences;
import android.provider.Settings.Global;
import android.util.Log;
import java.util.ArrayList;
import java.util.List;
import local.boo.keyboard.latin.Subtype;
import local.boo.keyboard.latin.settings.Settings;
import local.boo.keyboard.latin.utils.SubtypeLocaleUtils;
import local.boo.keyboard.latin.utils.SubtypePreferenceUtils;

/** Choose English once per device boot, not on each IME process or editor restart. */
public final class BooBootLanguage {
    private static final String BOOT_PREF = "boo_language_boot_count";
    private BooBootLanguage() {}

    /** Run after native subtype loading, before publishing the current subtype to listeners. */
    public static void apply(Context context, SharedPreferences prefs, List<Subtype> subtypes) {
        final int boot;
        try {
            boot = Global.getInt(context.getContentResolver(), Global.BOOT_COUNT, -1);
        } catch (SecurityException e) {
            Log.w("BooBootLanguage", "Boot count unavailable; retaining selected language", e);
            return;
        }
        if (boot < 0 || prefs.getInt(BOOT_PREF, -1) == boot || subtypes.isEmpty()) return;

        final ArrayList<Subtype> next = new ArrayList<>(subtypes);
        final SharedPreferences.Editor edit = prefs.edit();
        if (BooLayouts.isSplitLayout(subtypes.get(0).getKeyboardLayoutSet())) {
            final Subtype english = SubtypeLocaleUtils.getSubtype(
                    "en_US", "boo_next", context.getResources());
            if (english == null) return; // Do not acknowledge a boot without a valid target.
            next.remove(english);
            next.add(0, english);
            edit.putString(Settings.PREF_ENABLED_SUBTYPES,
                    SubtypePreferenceUtils.createPrefSubtypes(next));
        }
        subtypes.clear();
        subtypes.addAll(next);
        // Both preferences share one write. commit() updates memory even if disk persistence fails.
        if (!edit.putInt(BOOT_PREF, boot).commit()) {
            Log.w("BooBootLanguage", "Boot language selected but could not be saved to disk");
        }
    }
}
