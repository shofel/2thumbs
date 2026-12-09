// SPDX-License-Identifier: Apache-2.0
package local.boo.keyboard;

import android.app.AlertDialog;
import android.content.Context;
import android.content.SharedPreferences;
import android.widget.Toast;
import local.boo.keyboard.compat.PreferenceManagerCompat;
import local.boo.keyboard.latin.RichInputMethodManager;
import local.boo.keyboard.latin.Subtype;
import local.boo.keyboard.latin.settings.Settings;
import local.boo.keyboard.latin.utils.SubtypeLocaleUtils;

/** Native selector shared by Settings and the shell-protected scratch editor. */
public final class BooLayouts {
    private BooLayouts() {}
    public static final String PREF_ENGLISH_LAYOUT = "two_thumbs_english_layout";
    private static final String DEFAULT_ENGLISH_LAYOUT = "qwerty";

    public static boolean isDvorak(Context context) {
        return "dvorak".equals(PreferenceManagerCompat.getDeviceSharedPreferences(context)
                .getString(PREF_ENGLISH_LAYOUT, DEFAULT_ENGLISH_LAYOUT));
    }

    public static boolean selectEnglish(Context context, String layout) {
        if (!"qwerty".equals(layout) && !"dvorak".equals(layout)) return false;
        final SharedPreferences prefs = PreferenceManagerCompat.getDeviceSharedPreferences(context);
        if (!prefs.edit().putString(PREF_ENGLISH_LAYOUT, layout).commit()) return false;
        RichInputMethodManager.init(context.getApplicationContext());
        final RichInputMethodManager manager = RichInputMethodManager.getInstance();
        final Subtype previous = manager.getCurrentSubtype();
        if (!select(context, "boo_next")) return false;
        if (previous != null && "boo_next".equals(previous.getKeyboardLayoutSet())) {
            manager.refreshCurrentSubtype();
        }
        return true;
    }

    public static boolean isSplitLayout(String layout) {
        return "boo_next".equals(layout) || "boo_ru".equals(layout);
    }

    public static boolean select(Context context, String layout) {
        if (!isSplitLayout(layout)) return false;
        RichInputMethodManager.init(context.getApplicationContext());
        final RichInputMethodManager manager = RichInputMethodManager.getInstance();
        final Subtype target = SubtypeLocaleUtils.getSubtype(
                "boo_ru".equals(layout) ? "ru" : "en_US", layout, context.getResources());
        final Subtype english = SubtypeLocaleUtils.getSubtype("en_US", "boo_next", context.getResources());
        final Subtype russian = SubtypeLocaleUtils.getSubtype("ru", "boo_ru", context.getResources());
        if (target == null || english == null || russian == null
                || !manager.addSubtype(english) || !manager.addSubtype(russian)
                || !manager.addSubtype(target) || !manager.setCurrentSubtype(target)
                || !target.equals(manager.getCurrentSubtype())) return false;
        // Native ordering persists selection first; keep all other supported layouts.
        final SharedPreferences prefs = PreferenceManagerCompat.getDeviceSharedPreferences(context);
        return prefs.edit().putString(Settings.PREF_ENABLED_SUBTYPES,
                Settings.readPrefSubtypes(prefs)).commit();
    }

    public static void showPicker(Context context) {
        RichInputMethodManager.init(context.getApplicationContext());
        final Subtype current = RichInputMethodManager.getInstance().getCurrentSubtype();
        final String layout = current == null ? "" : current.getKeyboardLayoutSet();
        final int checked = "boo_next".equals(layout) ? (isDvorak(context) ? 1 : 0)
                : "boo_ru".equals(layout) ? 2 : -1;
        new AlertDialog.Builder(context).setTitle("2Thumbs layouts")
                .setSingleChoiceItems(new String[]{"QWERTY Split", "Dvorak Split", "Russian Split"}, checked, (dialog, which) -> {
                    final boolean saved = which == 2 ? select(context, "boo_ru")
                            : selectEnglish(context, which == 0 ? "qwerty" : "dvorak");
                    if (saved) dialog.dismiss();
                    else Toast.makeText(context, "Layout could not be saved", Toast.LENGTH_LONG).show();
                })
                .setNegativeButton(android.R.string.cancel, null).show();
    }
}
