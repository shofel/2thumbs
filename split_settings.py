# SPDX-License-Identifier: Apache-2.0
"""Expose only the existing three-way split picker, without migrating user data."""
import re
from d_layout import patch


def apply_split_settings(main):
    java = main / 'java/rkr/simplekeyboard/inputmethod'
    helper = java / 'latin/settings/InputMethodSettingsImpl.java'
    patch(helper, '''        mSubtypeEnablerPreference = new Preference(context);
        mSubtypeEnablerPreference.setTitle(R.string.select_language);
        mSubtypeEnablerPreference.setFragment(LanguagesSettingsFragment.class.getName());
        mSubtypeEnablerPreference.setEnabled(!restrictionKeys.contains(Settings.PREF_ENABLED_SUBTYPES));
        prefScreen.addPreference(mSubtypeEnablerPreference);
        updateEnabledSubtypeList();''', '''        // 2Thumbs layouts is the only language/layout menu. Keep the existing
        // initialization/restriction loading above, but do not expose stock choices.''')
    fragments = java / 'latin/utils/FragmentUtils.java'
    for name in ('LanguagesSettingsFragment', 'SingleLanguageSettingsFragment'):
        patch(fragments, f'        sLatinImeFragments.add({name}.class.getName());\n', '')
        # FragmentManager can restore old class names without consulting the
        # PreferenceActivity allowlist. Retain compatibility shells that show
        # only the split picker; do not restore the old language/layout controls.
        path = java / f'latin/settings/{name}.java'
        text = path.read_text()
        marker = f'public final class {name} extends PreferenceFragment {{'
        assert text.count(marker) == 1, path
        header = re.sub(r'^import .*;\n', '', text.split(marker)[0], flags=re.M)
        header += 'import android.os.Bundle;\nimport android.preference.PreferenceFragment;\n'
        path.write_text(header + marker + '''
    public static final String LOCALE_BUNDLE_KEY = "LOCALE";

    @Override
    public void onCreate(final Bundle icicle) {
        super.onCreate(icicle);
        final android.preference.PreferenceScreen screen =
                getPreferenceManager().createPreferenceScreen(getActivity());
        screen.setTitle("2Thumbs layouts");
        setPreferenceScreen(screen);
        final android.preference.Preference layouts = new android.preference.Preference(getActivity());
        layouts.setTitle("2Thumbs layouts");
        layouts.setSummary("Choose QWERTY Split, Dvorak Split or Russian Split");
        layouts.setOnPreferenceClickListener(preference -> {
            local.boo.keyboard.BooLayouts.showPicker(getActivity());
            return true;
        });
        screen.addPreference(layouts);
    }
}
''')
