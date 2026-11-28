# SPDX-License-Identifier: Apache-2.0
"""Native alphabet variants: visible language keys and matching native hit targets."""
import xml.etree.ElementTree as ET
from d_layout import NS, patch


def apply_language_chooser(java):
    res = java.parents[3]/'res/xml'
    ET.register_namespace('latin', NS)
    selectors = list(ET.parse(res/'rows_boo_next_nav.xml').getroot())[0]
    for layout in ('boo_next', 'boo_ru'):
        rows = ET.parse(res/f'rows_{layout}.xml').getroot()
        first = rows.find('Row')
        for column in (1, 2):
            # Replace, never overlay: rendering, accessibility and proximity use the same keys.
            first[column].attrib.clear()
            first[column].attrib.update(selectors[column].attrib)
        (res/f'rows_{layout}_language.xml').write_text(ET.tostring(rows, encoding='unicode'))
        (res/f'kbd_{layout}_language.xml').write_text(
            (res/f'kbd_{layout}.xml').read_text().replace(
                f'@xml/rows_{layout}"', f'@xml/rows_{layout}_language"'))

    identity = java/'keyboard/KeyboardId.java'
    patch(identity, '    public final int mElementId;',
          '    public final int mElementId;\n    public final boolean mBooLanguageChooser;')
    patch(identity, '    public KeyboardId(final int elementId, final KeyboardLayoutSet.Params params) {', '''    public KeyboardId(final int elementId, final KeyboardLayoutSet.Params params) {
        this(elementId, params, false);
    }
    public KeyboardId(final int elementId, final KeyboardLayoutSet.Params params,
            final boolean booLanguageChooser) {
        mBooLanguageChooser = booLanguageChooser;''')
    patch(identity, '                id.mElementId,',
          '                id.mElementId, id.mBooLanguageChooser,')
    patch(identity, '        return other.mElementId == mElementId',
          '        return other.mBooLanguageChooser == mBooLanguageChooser\n                && other.mElementId == mElementId')

    layouts = java/'keyboard/KeyboardLayoutSet.java'
    patch(layouts, '    public Keyboard getKeyboard(final int baseKeyboardLayoutSetElementId) {', '''    public Keyboard getKeyboard(final int baseKeyboardLayoutSetElementId) {
        return getKeyboard(baseKeyboardLayoutSetElementId, false);
    }
    public Keyboard getBooLanguageKeyboard(final int elementId) {
        return getKeyboard(elementId, true);
    }
    private Keyboard getKeyboard(final int baseKeyboardLayoutSetElementId,
            final boolean booLanguageChooser) {''')
    patch(layouts, '        final KeyboardId id = new KeyboardId(keyboardLayoutSetElementId, mParams);', '''        final boolean chooser = booLanguageChooser
                && keyboardLayoutSetElementId >= KeyboardId.ELEMENT_ALPHABET
                && keyboardLayoutSetElementId <= KeyboardId.ELEMENT_ALPHABET_SHIFT_LOCKED
                && local.boo.keyboard.BooLayouts.isSplitLayout(mParams.mSubtype.getKeyboardLayoutSet());
        final KeyboardId id = new KeyboardId(keyboardLayoutSetElementId, mParams, chooser);''')
    patch(layouts, '        final int keyboardXmlId = elementParams.mKeyboardXmlId;', '''        final int keyboardXmlId = id.mBooLanguageChooser
                ? ("boo_ru".equals(id.mSubtype.getKeyboardLayoutSet())
                    ? R.xml.kbd_boo_ru_language : R.xml.kbd_boo_next_language)
                : elementParams.mKeyboardXmlId;''')
    patch(java/'keyboard/KeyboardSwitcher.java',
          '        final Keyboard newKeyboard = mKeyboardLayoutSet.getKeyboard(keyboardId);', '''        final Keyboard newKeyboard = mState.isBooLanguageChooserVisible()
                && keyboardId >= KeyboardId.ELEMENT_ALPHABET
                && keyboardId <= KeyboardId.ELEMENT_ALPHABET_SHIFT_LOCKED
                ? mKeyboardLayoutSet.getBooLanguageKeyboard(keyboardId)
                : mKeyboardLayoutSet.getKeyboard(keyboardId);''')
