# SPDX-License-Identifier: Apache-2.0
"""Both English arrangements share one native English subtype and its language policy."""
import xml.etree.ElementTree as ET
from d_layout import NS, patch
from english_letters import LAYOUTS, alphabet_rows


def apply_runtime_english(main):
    res = main / 'res/xml'
    ET.register_namespace('latin', NS)
    selectors = ET.parse(res / 'rows_boo_next_nav.xml').getroot().find('Row')
    for layout in LAYOUTS:
        name = f'boo_{layout}'
        rows = (f'<merge xmlns:latin="{NS}">\n' + alphabet_rows(layout)
                + '\n<include latin:keyboardLayout="@xml/row_boo_next4"/>\n</merge>')
        (res / f'rows_{name}.xml').write_text(rows)
        keyboard = (res / 'kbd_boo_next.xml').read_text().replace(
            '@xml/rows_boo_next"', f'@xml/rows_{name}"')
        (res / f'kbd_{name}.xml').write_text(keyboard)
        chooser = ET.fromstring(rows)
        first = chooser.find('Row')
        for column in (1, 2):
            first[column].attrib.clear()
            first[column].attrib.update(selectors[column].attrib)
        (res / f'rows_{name}_language.xml').write_text(ET.tostring(chooser, encoding='unicode'))
        (res / f'kbd_{name}_language.xml').write_text(keyboard.replace(
            f'@xml/rows_{name}"', f'@xml/rows_{name}_language"'))

    java = main / 'java/rkr/simplekeyboard/inputmethod'
    # Snapshot the preference in the layout parameters and include it in cache identity.
    # Otherwise English -> English changes (and held language choosers) reuse stale keys.
    layouts = java / 'keyboard/KeyboardLayoutSet.java'
    patch(layouts, '        boolean mShowNumberRow;',
          '        boolean mShowNumberRow;\n        boolean mBooDvorak;')
    patch(layouts, '            final Params params = mParams;',
          '            final Params params = mParams;\n'
          '            params.mBooDvorak = local.boo.keyboard.BooLayouts.isDvorak(context);')
    patch(layouts, '''        final int keyboardXmlId = id.mBooLanguageChooser
                ? ("boo_ru".equals(id.mSubtype.getKeyboardLayoutSet())
                    ? R.xml.kbd_boo_ru_language : R.xml.kbd_boo_next_language)
                : elementParams.mKeyboardXmlId;''', '''        final boolean englishAlphabet = "boo_next".equals(id.mSubtype.getKeyboardLayoutSet())
                && id.isAlphabetKeyboard();
        final int keyboardXmlId = englishAlphabet
                ? (id.mBooLanguageChooser
                    ? (id.mBooDvorak ? R.xml.kbd_boo_dvorak_language : R.xml.kbd_boo_qwerty_language)
                    : (id.mBooDvorak ? R.xml.kbd_boo_dvorak : R.xml.kbd_boo_qwerty))
                : (id.mBooLanguageChooser ? R.xml.kbd_boo_ru_language : elementParams.mKeyboardXmlId);''')
    identity = java / 'keyboard/KeyboardId.java'
    patch(identity, '    public final boolean mBooLanguageChooser;',
          '    public final boolean mBooLanguageChooser;\n    public final boolean mBooDvorak;')
    patch(identity, '        mBooLanguageChooser = booLanguageChooser;',
          '        mBooLanguageChooser = booLanguageChooser;\n'
          '        mBooDvorak = params.mBooDvorak && "boo_next".equals(params.mSubtype.getKeyboardLayoutSet());')
    patch(identity, '                id.mElementId, id.mBooLanguageChooser,',
          '                id.mElementId, id.mBooLanguageChooser, id.mBooDvorak,')
    patch(identity, '        return other.mBooLanguageChooser == mBooLanguageChooser',
          '        return other.mBooDvorak == mBooDvorak\n'
          '                && other.mBooLanguageChooser == mBooLanguageChooser')
    manager = java / 'latin/RichInputMethodManager.java'
    patch(manager, '    public void reloadSubtypes(final Context context) {', '''    /** Refresh English geometry when the alphabet changes without changing language. */
    public void refreshCurrentSubtype() {
        mSubtypeList.notifySubtypeChanged();
    }

    public void reloadSubtypes(final Context context) {''')
