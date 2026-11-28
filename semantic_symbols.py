# SPDX-License-Identifier: Apache-2.0
"""Independent Symbols arrangement: operators/text left, paired forms right."""
from d_layout import UNIT, char_key, element

LEFT = ('+-*=%', ';:?,.', '@#$₽§')
RIGHT = ('()[]"', "{}<>'", '!|/\\`')
MORE_KEYS = {'-':'—,_', '₽':'&,^', '|':'~'}


def symbols_semantic_rows():
    result=[]
    for left,right in zip(LEFT,RIGHT):
        keys=[]
        for c in left+right:
            if c==' ':
                keys.append(element('Spacer',keyWidth=f'{UNIT:g}%p'))
            else:
                keys.append(char_key(c,**({'moreKeys':MORE_KEYS[c]} if c in MORE_KEYS else {})))
        result.append(keys)
    return result
