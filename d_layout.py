# SPDX-License-Identifier: Apache-2.0
"""Shared split geometry, initial thumb footer and Symbols / number-NAV panels."""
from xml.sax.saxutils import quoteattr

NS = 'http://schemas.android.com/apk/res-auto'
UNIT = 9.4
GAP = 6
CODES = {name: -101-i for i, name in enumerate((
    'NAV', 'SYMBOLS', 'LEFT', 'DOWN', 'UP', 'RIGHT', 'HOME', 'END',
    'PAGE_UP', 'PAGE_DOWN', 'ESCAPE', 'FORWARD_DELETE', 'TAB'))}
ANDROID_KEYS = {name: 'KEYCODE_'+name for name in (
    'PAGE_UP', 'PAGE_DOWN', 'ESCAPE', 'TAB')}
ANDROID_KEYS.update(LEFT='KEYCODE_DPAD_LEFT', DOWN='KEYCODE_DPAD_DOWN',
                    UP='KEYCODE_DPAD_UP', RIGHT='KEYCODE_DPAD_RIGHT',
                    HOME='KEYCODE_MOVE_HOME', END='KEYCODE_MOVE_END',
                    FORWARD_DELETE='KEYCODE_FORWARD_DEL')


def element(tag, **attrs):
    return '<'+tag+' '+' '.join('latin:'+k+'='+quoteattr(str(v)) for k,v in attrs.items())+' />'


def char_key(char, **attrs):
    # KeySpec escaping and Android resource-string escaping are separate.
    spec = {'\\': r'\\', "'": r"\'", '"': r'\"', '|': r'\|', '@': r'\@', '?': r'\?'}.get(char, char)
    return element('Key', keySpec=spec, **attrs)


def action(label, name, repeat=False):
    # KeySpecParser explicitly supports signed hexadecimal codes, not decimal codes.
    return element('Key', keySpec=f'{label}|0x{CODES[name]:x}',
                   keyActionFlags='noKeyPreview'+('|isRepeatable' if repeat else ''),
                   backgroundType='functional', keyLabelFlags='preserveCase')


def style(name):
    return element('Key', keyStyle=name)


def row(keys):
    assert len(keys) == 10
    return (f'<Row latin:keyWidth="{UNIT:g}%p">\n'+'\n'.join(
        keys[:5]+[element('Spacer', keyWidth=f'{GAP}%p')]+keys[5:])+'\n</Row>')


def footer(mode='alpha'):
    # Inner thumb pods: [empty empty SYM Shift Backspace] | [Space Enter empty empty empty].
    empty = element('Spacer', keyWidth=f'{UNIT:g}%p')
    if mode == 'alpha':
        sym, shift = action('SYM', 'SYMBOLS'), style('shiftKeyStyle')
    elif mode == 'symbols':
        sym, shift = action('ABC', 'SYMBOLS'), action('123', 'NAV')
    else:
        sym, shift = action('ABC', 'NAV'), action('#+=', 'SYMBOLS')
    return row([empty, empty, sym, shift, style('deleteKeyStyle'),
                element('Key', keySpec='␣|!code/key_space', keyLabelFlags='preserveCase',
                        keyActionFlags='noKeyPreview', backgroundType='functional'),
                style('enterKeyStyle'), empty, empty, empty])


def symbols_rows():
    a = [char_key(c) for c in '!@#$%^&*()']
    b = [char_key(c) for c in '~`_-+={}[]']
    c = [char_key('<', moreKeys=r'\,'), char_key('>', moreKeys='.'),
         char_key('/'), char_key('\\', moreKeys=r'\|'), char_key(':'),
         char_key(';'), char_key('"'), char_key("'"), char_key('?'), element('Spacer', keyWidth=f'{UNIT:g}%p')]
    return [a,b,c]


def nav_rows():
    empty = element('Spacer', keyWidth=f'{UNIT:g}%p')
    return [
        [*[char_key(c) for c in '789()'], action('Home','HOME'), action('Pg↑','PAGE_UP'),
         action('↑','UP',True), action('Pg↓','PAGE_DOWN'), action('End','END')],
        [*[char_key(c) for c in '456-+'], action('Esc','ESCAPE'), action('←','LEFT',True),
         action('↓','DOWN',True), action('→','RIGHT',True), action('Del','FORWARD_DELETE',True)],
        [*[char_key(c) for c in '1230.'], empty, empty, empty, empty, empty],
    ]


def patch(path, old, new):
    text=path.read_text()
    assert text.count(old)==1, (str(path),old[:80],text.count(old))
    path.write_text(text.replace(old,new))


def apply_d(main):
    res=main/'res/xml'
    (res/'row_boo4.xml').write_text(f'<merge xmlns:latin="{NS}">\n{footer()}\n</merge>')
    (res/'row_boo0.xml').write_text(f'<merge xmlns:latin="{NS}">\n'+row([char_key(c) for c in '1234567890'])+'\n</merge>')
    patch(res/'kbd_boo.xml', '@xml/row_qwerty0', '@xml/row_boo0')
    layout=res/'keyboard_layout_set_boo.xml'
    patch(layout,'@xml/kbd_symbols"','@xml/kbd_boo_symbols"')
    patch(layout,'@xml/kbd_symbols_shift"','@xml/kbd_boo_nav"')
    for name,mode,rows in [('symbols','symbols',symbols_rows()),('nav','nav',nav_rows())]:
        # Same split number row option and footer geometry in both panels.
        body='\n'.join(row(r) for r in rows)+'\n'+footer(mode)
        (res/f'rows_boo_{name}.xml').write_text(f'<merge xmlns:latin="{NS}">\n{body}\n</merge>')
        (res/f'kbd_boo_{name}.xml').write_text(f'''<switch xmlns:latin="{NS}">
<case latin:showNumberRow="true"><Keyboard latin:rowHeight="20%p" latin:verticalGap="@fraction/config_key_vertical_gap_5row" latin:bonusHeight="@fraction/config_key_bonus_height_5row">
<include latin:keyboardLayout="@xml/key_styles_common"/><include latin:keyboardLayout="@xml/row_boo0"/><include latin:keyboardLayout="@xml/rows_boo_{name}"/></Keyboard></case>
<default><Keyboard><include latin:keyboardLayout="@xml/key_styles_common"/><include latin:keyboardLayout="@xml/rows_boo_{name}"/></Keyboard></default></switch>''')

    java=main/'java/rkr/simplekeyboard/inputmethod'
    common=java/'latin/common/BooKeys.java'
    common.write_text('''// SPDX-License-Identifier: Apache-2.0
package local.boo.keyboard.latin.common;
public final class BooKeys {
'''+''.join(f'    public static final int {name} = {code};\n' for name,code in CODES.items())+'    private BooKeys() {}\n}\n')
    logic=java/'latin/inputlogic/InputLogic.java'
    patch(logic,'import android.view.KeyEvent;', 'import android.view.KeyEvent;\nimport local.boo.keyboard.latin.common.BooKeys;')
    cases='''            case BooKeys.NAV:
            case BooKeys.SYMBOLS:
                // Mode transitions belong to KeyboardState, not to the editor.
                break;
'''+''.join(f'            case BooKeys.{name}:\n                sendBooNavigation(KeyEvent.{android});\n                break;\n' for name,android in ANDROID_KEYS.items())
    patch(logic,'        switch (event.mKeyCode) {','        switch (event.mKeyCode) {\n'+cases)
    patch(logic,'    public void sendDownUpKeyEvent(final int keyCode) {','''    private void sendBooNavigation(final int keyCode) {
        // Raw connection: RichInputConnection's text-key cache would append NUL
        // for arrows. Selection callbacks, not guessed offsets, refresh its cache.
        final android.view.inputmethod.InputConnection ic = mLatinIME.getCurrentInputConnection();
        if (ic == null) return;
        ic.finishComposingText();
        final long downTime = SystemClock.uptimeMillis();
        final int flags = KeyEvent.FLAG_SOFT_KEYBOARD | KeyEvent.FLAG_KEEP_TOUCH_MODE;
        ic.sendKeyEvent(new KeyEvent(downTime, downTime, KeyEvent.ACTION_DOWN,
                keyCode, 0, 0, KeyCharacterMap.VIRTUAL_KEYBOARD, 0, flags));
        ic.sendKeyEvent(new KeyEvent(downTime, SystemClock.uptimeMillis(), KeyEvent.ACTION_UP,
                keyCode, 0, 0, KeyCharacterMap.VIRTUAL_KEYBOARD, 0, flags));
    }

    public void sendDownUpKeyEvent(final int keyCode) {''')
    state=java/'keyboard/internal/KeyboardState.java'
    patch(state,'import android.util.Log;','import android.util.Log;\nimport local.boo.keyboard.latin.common.BooKeys;')
    patch(state,'        switch (mSwitchState) {\n        case SWITCH_STATE_MOMENTARY_ALPHA_AND_SYMBOL:\n            if (code == Constants.CODE_SWITCH_ALPHA_SYMBOL)', '''        if (code == BooKeys.NAV || code == BooKeys.SYMBOLS) {
            if (code == BooKeys.NAV) {
                if (!mIsAlphabetMode && mIsSymbolShifted) {
                    setAlphabetKeyboard(autoCapsFlags, recapitalizeMode);
                } else {
                    setSymbolsShiftedKeyboard();
                }
            } else {
                if (!mIsAlphabetMode && !mIsSymbolShifted) {
                    setAlphabetKeyboard(autoCapsFlags, recapitalizeMode);
                } else {
                    setSymbolsKeyboard();
                }
            }
            // Do not resurrect NAV when ordinary Symbols is opened later.
            mPrevSymbolsKeyboardWasShifted = false;
            return;
        }
        switch (mSwitchState) {
        case SWITCH_STATE_MOMENTARY_ALPHA_AND_SYMBOL:
            if (code == Constants.CODE_SWITCH_ALPHA_SYMBOL)''')
