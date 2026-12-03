# SPDX-License-Identifier: Apache-2.0
"""Standard QWERTY order in the existing split geometry; no digit popups."""
from d_layout import NS, UNIT, char_key, element, row

QWERTY = ('qwertyuiop', "asdfghjkl'", ' zxcvbnm,.')
# English base letters stay English, including i/I. Turkish is alternatives only.
TURKISH_EXTRAS = dict(zip('gscoui', 'ğşçöüı'))
SHIFTED_ELEMENTS = 'alphabetManualShifted|alphabetAutomaticShifted|alphabetShiftLocked'


def alphabet_rows():
    result = []
    for chars in QWERTY:
        keys = []
        for c in chars:
            if c == ' ':
                keys.append(element('Spacer', keyWidth=f'{UNIT:g}%p'))
                continue
            attrs = {}
            # Keep the existing alternatives, independent of their new positions.
            if c == 'y':
                attrs['moreKeys'] = r'\?,/'
            elif c in TURKISH_EXTRAS:
                attrs['moreKeys'] = TURKISH_EXTRAS[c]
            if c == 'i':
                # Explicit dotted capital alternative; the English base remains i/I.
                keys.append(f'<switch><case latin:keyboardLayoutSetElement="{SHIFTED_ELEMENTS}">'
                            + char_key(c, moreKeys='İ') + '</case><default>'
                            + char_key(c, **attrs) + '</default></switch>')
            else:
                keys.append(char_key(c, **attrs))
        result.append(row(keys))
    return '\n'.join(result)


def apply_english(res):
    # Active and shared-template letter rows match, but keep their separate footers.
    (res/'rows_boo_next.xml').write_text(f'<merge xmlns:latin="{NS}">\n' + alphabet_rows()
        + '\n<include latin:keyboardLayout="@xml/row_boo_next4"/>\n</merge>')
