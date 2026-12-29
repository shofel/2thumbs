# SPDX-License-Identifier: Apache-2.0
"""Build active split layouts with six thumb controls from the shared template."""
import re
from d_layout import NS, UNIT, action, char_key, element, style, row, patch
from semantic_symbols import symbols_semantic_rows
from nav_gesture import apply_touchpad
from english_letters import apply_english, LAYOUT_NAMES, validate_layout
from thumb_visuals import apply_thumb_visuals


TOUCHPAD_CODE = -114


def nav_next_rows():
    """NUM: fixed digits; language and keyboard-settings keys on the left."""
    empty = element('Spacer', keyWidth=f'{UNIT:g}%p')
    def language(label, code):
        return element('Key', keySpec=f'{label}|0x{code:x}', keyActionFlags='noKeyPreview',
                       backgroundType='functional', keyLabelFlags='preserveCase',
                       **({'moreKeys': 'Q/D|0x-7b'} if label == 'EN' else {}))
    # Do not inherit settingsKeyStyle: its altCodeWhileTyping would insert Space.
    settings = element('Key', keySpec='!icon/settings_key|!code/key_settings',
                       keyActionFlags='noKeyPreview', backgroundType='functional')
    return [
        [empty, language('EN', -120), language('RU', -121), settings, empty,
         *[char_key(c) for c in '-789:']],
        [empty]*5 + [char_key(c) for c in '/456.'],
        [empty]*5 + [char_key(c) for c in '0123,'],
    ]


def footer_next(mode='alpha'):
    # Mirrored thumb trio: each half keeps one unit of rest at its outer edge
    # (two half-unit spacers) and shares the remaining span as three 4/3-unit
    # keys, so the trio's outer edge lands on the letter grid. 4/3 prints as
    # 12.5333%p, so a row sums to 99.9998 (under 0.002 px short at 720 px).
    trio = f'{4*UNIT/3:g}%p'
    rest = element('Spacer', keyWidth=f'{UNIT/2:g}%p')
    empty = element('Spacer', keyWidth=trio)
    def switch(label, code):
        def key(text):
            return element('Key', keySpec=f'{text}|0x{code:x}', keyWidth=trio,
                           keyActionFlags='noKeyPreview', backgroundType='functional',
                           keyLabelFlags='preserveCase')
        if label != 'ABC':
            return key(label)
        # Native subtype selection, not the app/system display language. The shared
        # auxiliary resources still create just one key in this fixed footer cell.
        return ('<switch><case latin:keyboardLayoutSet="boo_ru">'+key('АБВ')
                +'</case><default>'+key('ABC')+'</default></switch>')
    nav = switch('ABC' if mode == 'nav' else 'NUM', -117)
    sym = switch('ABC' if mode == 'symbols' else 'SYM', -116)
    shift = element('Key', keyStyle='shiftKeyStyle', keyWidth=trio) if mode == 'alpha' else empty
    space = element('Key', keySpec='␣|!code/key_space', keyWidth=trio, keyLabelFlags='preserveCase',
                    keyActionFlags='noKeyPreview', backgroundType='functional')
    return row([rest, rest, shift, nav, sym,
                element('Key', keyStyle='enterKeyStyle', keyWidth=trio, backgroundType='functional'),
                space, element('Key', keyStyle='deleteKeyStyle', keyWidth=trio), rest, rest])


def apply_split_outer_margins(res):
    """Inset each split panel by its own key gaps, including the optional fifth row."""
    def inset(match):
        attrs = match.group(1)
        assert not re.search(r'latin:keyboard(?:Left|Right|Top|Bottom)Padding=', attrs)
        def gap(axis):
            explicit = re.search(rf'latin:{axis}Gap="([^"]+)"', attrs)
            return explicit.group(1) if explicit else f'@fraction/config_key_{axis}_gap'
        horizontal, vertical = gap('horizontal'), gap('vertical')
        return (f'<Keyboard{attrs} latin:keyboardLeftPadding="{horizontal}"'
                f' latin:keyboardRightPadding="{horizontal}"'
                f' latin:keyboardTopPadding="{vertical}"'
                f' latin:keyboardBottomPadding="{vertical}">')
    for name in ('boo_next', 'boo_ru', 'boo_next_symbols', 'boo_next_nav'):
        path = res / f'kbd_{name}.xml'
        text, count = re.subn(r'<Keyboard\b([^>]*)>', inset, path.read_text())
        assert count == 2, (name, count)  # Four rows and optional number-row branch.
        path.write_text(text)


def apply_next(main, layout='qwerty'):
    validate_layout(layout)
    res = main/'res/xml'
    arrays = main/'res/values/donottranslate.xml'
    patch(arrays, '<item>colemak</item>', '<item>colemak</item>\n        <item>boo_next</item>')
    patch(arrays, '<item>Colemak</item>', '<item>Colemak</item>\n        <item>English Split</item>')
    (res/'row_boo_next4.xml').write_text(f'<merge xmlns:latin="{NS}">\n{footer_next()}\n</merge>')
    (res/'rows_boo_next.xml').write_text((res/'rows_boo.xml').read_text().replace(
        '@xml/row_boo4', '@xml/row_boo_next4'))
    (res/'kbd_boo_next.xml').write_text((res/'kbd_boo.xml').read_text().replace(
        '@xml/rows_boo', '@xml/rows_boo_next'))
    layout_xml = (res/'keyboard_layout_set_boo.xml').read_text()
    for suffix in ('', '_symbols', '_nav'):
        layout_xml = layout_xml.replace(f'@xml/kbd_boo{suffix}"', f'@xml/kbd_boo_next{suffix}"')
    (res/'keyboard_layout_set_boo_next.xml').write_text(layout_xml)
    for name, mode, rows in [('symbols','symbols',symbols_semantic_rows()),('nav','nav',nav_next_rows())]:
        body = '\n'.join(row(r) for r in rows)+'\n'+footer_next(mode)
        (res/f'rows_boo_next_{name}.xml').write_text(f'<merge xmlns:latin="{NS}">\n{body}\n</merge>')
        (res/f'kbd_boo_next_{name}.xml').write_text((res/f'kbd_boo_{name}.xml').read_text().replace(
            f'@xml/rows_boo_{name}', f'@xml/rows_boo_next_{name}'))
    apply_english(res, layout)
    apply_touchpad(main)
    apply_thumb_visuals(main)
    from russian_layout import apply_russian
    apply_russian(main)
    apply_split_outer_margins(res)
    builder = main/'java/rkr/simplekeyboard/inputmethod/keyboard/internal/KeyboardBuilder.java'
    patch(builder, '            final float baseWidth = params.mOccupiedWidth - params.mLeftPadding', '''            // Only our split XML opts in with the gap resource; popup/phone templates do not.
            final boolean booOuterMargins = params.mId.mSubtype != null
                    && local.boo.keyboard.BooLayouts.isSplitLayout(
                            params.mId.mSubtype.getKeyboardLayoutSet())
                    && keyboardAttr.getResourceId(R.styleable.Keyboard_keyboardLeftPadding, 0)
                            == R.fraction.config_key_horizontal_gap;
            if (booOuterMargins) {
                // Key edges round independently: retain one pixel beyond the rounded-up gap.
                final float inset = (float)Math.ceil(params.mHorizontalGap) + 1;
                params.mLeftPadding = Math.max(params.mLeftPadding, inset);
                params.mRightPadding = Math.max(params.mRightPadding, inset);
            }
            final float baseWidth = params.mOccupiedWidth - params.mLeftPadding''')
    patch(builder, '            final float baseHeight = params.mOccupiedHeight - params.mTopPadding', '''            if (booOuterMargins) {
                final float inset = (float)Math.ceil(params.mVerticalGap) + 1;
                params.mTopPadding = Math.max(params.mTopPadding, inset);
                params.mBottomPadding = Math.max(params.mBottomPadding, inset);
            }
            final float baseHeight = params.mOccupiedHeight - params.mTopPadding''')
    from momentary_symbols import apply_momentary_symbols
    apply_momentary_symbols(main)
    from extra_choices import apply_extra_choices
    apply_extra_choices(main/'java/rkr/simplekeyboard/inputmethod')
    from thumb_contacts import apply_thumb_contacts
    apply_thumb_contacts(main/'java/rkr/simplekeyboard/inputmethod')
    from held_half import apply_held_half
    apply_held_half(main/'java/rkr/simplekeyboard/inputmethod')
