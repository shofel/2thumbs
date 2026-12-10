#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Apply the selected 2Thumbs English/Russian overlay to Simple Keyboard 6.7."""
import argparse
from pathlib import Path
import re
from d_layout import apply_d, NS
from next_layout import apply_next
from english_letters import alphabet_rows, LAYOUTS, LAYOUT_NAMES, validate_layout
from license_notices import snapshot, annotate_changes


def prepare(root, layout='qwerty', preview=False, release=False):
    validate_layout(layout)  # Reject bad options before touching the extracted source.
    assert not (preview and release), 'Choose one variant: --preview or --release'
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
    # Old resource IDs stay internal; templates use the selected English layout,
    # never the archived BOO arrangement. Upstream Colemak supplies only the
    # Apache-licensed keyboard wrapper/registry structure, with headers retained.
    for name in ('kbd', 'keyboard_layout_set'):
        (res / f'xml/{name}_boo.xml').write_text((res / f'xml/{name}_colemak.xml').read_text().replace('colemak', 'boo'))
    (res / 'xml/rows_boo.xml').write_text(
        f'<merge xmlns:latin="{NS}">\n' + alphabet_rows(layout) +
        '\n<include latin:keyboardLayout="@xml/row_boo4" />\n</merge>\n')
    apply_d(main)
    apply_next(main, layout)
    from runtime_english import apply_runtime_english
    apply_runtime_english(main)
    # Defaults only: explicit saved values (including OFF) always win.
    for name in ('prefs_screen_preferences.xml', 'app_restrictions.xml'):
        preferences = res / 'xml' / name
        text = preferences.read_text()
        for key, before, after in (
                ('pref_space_swipe', 'false', 'true'),
                ('pref_delete_swipe', 'false', 'true'),
                ('pref_show_special_chars', 'true', 'false')):
            pattern = rf'(android:key="{key}"[\s\S]*?android:defaultValue="){before}(\")'
            text, count = re.subn(pattern, rf'\g<1>{after}\2', text)
            assert count == 1, (name, key, count)
        preferences.write_text(text)
    (res / 'values/2thumbs_build.xml').write_text(
        f'<resources><string name="two_thumbs_english_layout" translatable="false">{layout}</string></resources>\n')
    # Fresh installs start in the selected English Split; stock resources stay unchanged.
    settings = main / 'java/rkr/simplekeyboard/inputmethod/latin/settings/Settings.java'
    text = settings.read_text()
    old = 'prefs.getString(PREF_ENABLED_SUBTYPES, "")'
    assert text.count(old) == 1
    text = text.replace(old, 'prefs.getString(PREF_ENABLED_SUBTYPES, "en_US:boo_next")')
    for key, before, after in (
            ('SPACE_SWIPE', 'false', 'true'),
            ('DELETE_SWIPE', 'false', 'true'),
            ('SHOW_SPECIAL_CHARS', 'true', 'false')):
        old = f'prefs.getBoolean(PREF_{key}, {before})'
        assert text.count(old) == 1
        text = text.replace(old, f'prefs.getBoolean(PREF_{key}, {after})')
    settings.write_text(text)
    manifest = main / 'AndroidManifest.xml'
    text = manifest.read_text().replace('<manifest xmlns:android="http://schemas.android.com/apk/res/android">', '<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="local.boo.keyboard" android:versionCode="44" android:versionName="6.7-2thumbs.44">\n    <uses-sdk android:minSdkVersion="24" android:targetSdkVersion="35" />')
    text = text.replace('<application', '<application', 1).replace('</application>', '<activity android:name=".LayoutTestActivity" android:exported="true" android:permission="android.permission.DUMP" android:label="2Thumbs typing test" android:theme="@android:style/Theme.Material.Light.NoActionBar" />\n    </application>')
    manifest.write_text(text)
    test = main / 'java/local/boo/keyboard/LayoutTestActivity.java'
    test.parent.mkdir(parents=True, exist_ok=True)
    test.write_text(Path(__file__).with_name('LayoutTestActivity.java').read_text())
    picker = Path(__file__).with_name('BooLayouts.java').read_text()
    assert picker.count('DEFAULT_ENGLISH_LAYOUT = "qwerty"') == 1
    test.with_name('BooLayouts.java').write_text(picker.replace(
        'DEFAULT_ENGLISH_LAYOUT = "qwerty"', f'DEFAULT_ENGLISH_LAYOUT = "{layout}"'))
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
        booLayouts.setSummary("Choose QWERTY Split, Dvorak Split or Russian Split");
        booLayouts.setOrder(-1);
        booLayouts.setOnPreferenceClickListener(preference -> {
            local.boo.keyboard.BooLayouts.showPicker(getActivity());
            return true;
        });
        preferenceScreen.addPreference(booLayouts);''')
    fragment.write_text(text)
    from split_settings import apply_split_settings
    apply_split_settings(main)
    if preview:
        from preview_identity import apply_preview_identity
        apply_preview_identity(root)
    annotate_changes(root, original)
    if release:
        # After annotate_changes so the inserted contributor markers are
        # brand-normalized to the release identity too.
        from release_identity import apply_release_identity
        apply_release_identity(root)

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--layout', choices=LAYOUTS, default='qwerty')
    parser.add_argument('--preview', action='store_true')
    parser.add_argument('--release', action='store_true')
    args = parser.parse_args()
    prepare(args.source, args.layout, args.preview, args.release)
