# SPDX-License-Identifier: Apache-2.0
"""Standard Dvorak letters with direct apostrophe and no digit popups on letters."""
from d_layout import NS, UNIT, char_key, element, row

DVORAK = ("',.pyfgcrl", 'aoeuidhtns', ' qjkxbmwvz')
# English base letters stay English, including i/I. Turkish is alternatives only.
TURKISH_EXTRAS = dict(zip('gscoui', 'ğşçöüı'))
SHIFTED_ELEMENTS = 'alphabetManualShifted|alphabetAutomaticShifted|alphabetShiftLocked'


def alphabet_rows():
    result=[]
    for r, chars in enumerate(DVORAK):
        keys=[]
        for col,c in enumerate(chars):
            if c==' ':
                keys.append(element('Spacer',keyWidth=f'{UNIT:g}%p'))
                continue
            attrs={}
            # v41 deliberately restores only a Turkish choice on i, never -/_.
            # Punctuation stays plain; preserve Y and all unrelated SYM choices.
            if c=='y':attrs['moreKeys']=r'\?,/'
            elif c in TURKISH_EXTRAS:attrs['moreKeys']=TURKISH_EXTRAS[c]
            if c=='i':
                # English uppercasing of dotless ı yields I, not the agreed İ.
                # Pick the explicit dotted choice for every native shifted state;
                # the base i still follows the ordinary English i -> I policy.
                keys.append(f'<switch><case latin:keyboardLayoutSetElement="{SHIFTED_ELEMENTS}">'
                            +char_key(c,moreKeys='İ')+'</case><default>'
                            +char_key(c,**attrs)+'</default></switch>')
            else:
                keys.append(char_key(c,**attrs))
        result.append(row(keys))
    return '\n'.join(result)


def apply_dvorak(res):
    # The active Dvorak layout has its own footer; shared templates stay separate.
    (res/'rows_boo_next.xml').write_text(f'<merge xmlns:latin="{NS}">\n'+alphabet_rows()
        +'\n<include latin:keyboardLayout="@xml/row_boo_next4"/>\n</merge>')
