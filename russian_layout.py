# SPDX-License-Identifier: Apache-2.0
"""Russian alphabet, real subtype/locale, and EN/RU toggle with shared auxiliary layers."""
from d_layout import NS, char_key, row, patch

RUSSIAN = ('йцукенгшщз', 'фывапролдж', 'ячсмитьбюх')
MORE_KEYS = {'е': 'ё', 'ь': 'ъ', 'ж': 'э'}
LANGUAGE_CODE = -115  # -114 is reserved for the existing move pad.


def alphabet_rows():
    rows=[]
    for r, chars in enumerate(RUSSIAN):
        keys=[]
        for col,c in enumerate(chars):
            attrs={}
            if c in MORE_KEYS: attrs['moreKeys']=MORE_KEYS[c]
            keys.append(char_key(c,**attrs))
        rows.append(row(keys))
    return '\n'.join(rows)


def apply_russian(main):
    res=main/'res/xml'
    # A Russian-specific subtype, not another generic Latin layout for every locale.
    (main/'res/values/boo_russian.xml').write_text(
        '<resources><string name="subtype_boo_ru">Russian Split</string></resources>')
    (res/'rows_boo_ru.xml').write_text(f'<merge xmlns:latin="{NS}">\n'+alphabet_rows()
        +'\n<include latin:keyboardLayout="@xml/row_boo_next4"/>\n</merge>')
    (res/'kbd_boo_ru.xml').write_text((res/'kbd_boo_next.xml').read_text().replace(
        '@xml/rows_boo_next','@xml/rows_boo_ru'))
    # Alias the exact same SYM/NAV resources. Only the alphabet differs.
    (res/'keyboard_layout_set_boo_ru.xml').write_text(
        (res/'keyboard_layout_set_boo_next.xml').read_text().replace(
            '@xml/kbd_boo_next"','@xml/kbd_boo_ru"'))
    java=main/'java/rkr/simplekeyboard/inputmethod'
    registry=java/'latin/utils/SubtypeLocaleUtils.java'
    patch(registry,'                case LOCALE_RUSSIAN:\n', '')
    patch(registry,'                case LOCALE_BELARUSIAN_BELARUS:',
          '                case LOCALE_RUSSIAN:\n'
          '                    addLayout("boo_ru", R.string.subtype_boo_ru);\n'
          '                    addLayout(LAYOUT_EAST_SLAVIC);\n'
          '                    break;\n'
          '                case LOCALE_BELARUSIAN_BELARUS:')
    keys=java/'latin/common/BooKeys.java'
    patch(keys,'    private BooKeys() {}',
          f'    public static final int LANGUAGE = {LANGUAGE_CODE};\n'
          '    public static final int ENGLISH = -120;\n'
          '    public static final int RUSSIAN = -121;\n'
          '    public static final int ENGLISH_LAYOUT = -123;\n    private BooKeys() {}')
    ime=java/'latin/LatinIME.java'
    patch(ime,'    public void onEvent(final Event event) {',
          '''    public void onEvent(final Event event) {
        if (event.mKeyCode == local.boo.keyboard.latin.common.BooKeys.ENGLISH
                || event.mKeyCode == local.boo.keyboard.latin.common.BooKeys.RUSSIAN) {
            selectBooLanguage(event.mKeyCode == local.boo.keyboard.latin.common.BooKeys.RUSSIAN
                    ? "boo_ru" : "boo_next");
            return;
        }''')
    patch(ime,'    @Override\n    public void onCurrentSubtypeChanged() {',
          '''    private void selectBooLanguage(final String target) {
        final String current = mRichImm.getCurrentSubtype().getKeyboardLayoutSet();
        if (!local.boo.keyboard.BooLayouts.isSplitLayout(current)) return;
        final android.view.inputmethod.InputConnection ic = getCurrentInputConnection();
        if (ic != null) ic.finishComposingText();
        // Native subtype reload resets the real keyboard state to the target alphabet.
        if (local.boo.keyboard.BooLayouts.select(this, target) && target.equals(current)) {
            // Selecting the already active language must still exit NUM and invalidate holds.
            onCurrentSubtypeChanged();
        }
    }

    @Override
    public void onCurrentSubtypeChanged() {''')
