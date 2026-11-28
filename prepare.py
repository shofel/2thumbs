#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Apply the 2Thumbs split-Dvorak/Russian overlay to Simple Keyboard 6.7."""
from pathlib import Path
import re
import sys
from d_layout import apply_d, NS
from next_layout import apply_next
from dvorak_letters import alphabet_rows
from license_notices import snapshot, annotate_changes


def prepare(root):
    original = snapshot(root)
    main = root / 'app/src/main'
    assert 'versionName "6.7"' in (root / 'app/build.gradle').read_text()
    # Rename all code/resource references consistently for side-by-side installation.
    for path in root.rglob('*'):
        if path.is_file() and path.suffix in ('.java', '.xml', '.gradle'):
            text = path.read_text()
            text = text.replace('rkr.simplekeyboard.inputmethod', 'local.boo.keyboard')
            # API 36's integer constant is inlined by javac; preserve its value with SDK 35.
            text = text.replace('Build.VERSION_CODES.BAKLAVA', '36')
            text = re.sub(r'(<string name="english_ime_name"[^>]*>).*?(</string>)', r'\g<1>2Thumbs Keyboard\g<2>', text)
            path.write_text(text)
    res = main / 'res'
    # The old resource IDs remain internal; templates now contain standard Dvorak,
    # never the archived BOO arrangement. Upstream Colemak supplies only the
    # Apache-licensed keyboard wrapper/registry structure, with headers retained.
    for name in ('kbd', 'keyboard_layout_set'):
        (res / f'xml/{name}_boo.xml').write_text((res / f'xml/{name}_colemak.xml').read_text().replace('colemak', 'boo'))
    (res / 'xml/rows_boo.xml').write_text(
        f'<merge xmlns:latin="{NS}">\n' + alphabet_rows() +
        '\n<include latin:keyboardLayout="@xml/row_boo4" />\n</merge>\n')
    apply_d(main)
    apply_next(main)
    # Fresh installs start in English Split; no custom QWERTY option or BOO restoration.
    settings = main / 'java/rkr/simplekeyboard/inputmethod/latin/settings/Settings.java'
    text = settings.read_text()
    old = 'prefs.getString(PREF_ENABLED_SUBTYPES, "")'
    assert text.count(old) == 1
    settings.write_text(text.replace(old, 'prefs.getString(PREF_ENABLED_SUBTYPES, "en_US:boo_next")'))
    manifest = main / 'AndroidManifest.xml'
    text = manifest.read_text().replace('<manifest xmlns:android="http://schemas.android.com/apk/res/android">', '<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="local.boo.keyboard" android:versionCode="43" android:versionName="6.7-2thumbs.43">\n    <uses-sdk android:minSdkVersion="24" android:targetSdkVersion="35" />')
    text = text.replace('<application', '<application', 1).replace('</application>', '<activity android:name=".LayoutTestActivity" android:exported="true" android:permission="android.permission.DUMP" android:label="2Thumbs typing test" android:theme="@android:style/Theme.Material.Light.NoActionBar" />\n    </application>')
    manifest.write_text(text)
    test = main / 'java/local/boo/keyboard/LayoutTestActivity.java'
    test.parent.mkdir(parents=True, exist_ok=True)
    test.write_text(Path(__file__).with_name('LayoutTestActivity.java').read_text())
    test.with_name('BooLayouts.java').write_text(Path(__file__).with_name('BooLayouts.java').read_text())
    test.with_name('BooBootLanguage.java').write_text(Path(__file__).with_name('BooBootLanguage.java').read_text())
    manager = main / 'java/rkr/simplekeyboard/inputmethod/latin/RichInputMethodManager.java'
    text = manager.read_text()
    anchor = '                mSubtypes = subtypes;\n            }\n            mCurrentSubtypeIndex = 0;'
    assert text.count(anchor) == 1
    manager.write_text(text.replace(anchor, anchor + '\n            local.boo.keyboard.BooBootLanguage.apply(context, mPrefs, mSubtypes);'))
    ime = main / 'java/rkr/simplekeyboard/inputmethod/latin/LatinIME.java'
    text = ime.read_text()
    anchor = '        if (primaryHintLocale == null) {'
    assert text.count(anchor) == 1
    ime.write_text(text.replace(anchor, '''        // Explicit split language and its boot default outrank an editor's suggestion.
        if (primaryHintLocale == null
                || local.boo.keyboard.BooLayouts.isSplitLayout(
                        mRichImm.getCurrentSubtype().getKeyboardLayoutSet())) {'''))
    fragment = main / 'java/rkr/simplekeyboard/inputmethod/latin/settings/SettingsFragment.java'
    text = fragment.read_text()
    anchor = '        final PreferenceScreen preferenceScreen = getPreferenceScreen();'
    assert text.count(anchor) == 1
    text = text.replace(anchor, anchor + '''
        final Preference booLayouts = new Preference(getActivity());
        booLayouts.setTitle("2Thumbs layouts");
        booLayouts.setSummary("Choose Dvorak Split or Russian Split");
        booLayouts.setOrder(-1);
        booLayouts.setOnPreferenceClickListener(preference -> {
            local.boo.keyboard.BooLayouts.showPicker(getActivity());
            return true;
        });
        preferenceScreen.addPreference(booLayouts);''')
    fragment.write_text(text)
    annotate_changes(root, original)

if __name__ == '__main__':
    prepare(Path(sys.argv[1]))
