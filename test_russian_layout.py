# SPDX-License-Identifier: Apache-2.0
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET
from russian_layout import RUSSIAN,MORE_KEYS,LANGUAGE_CODE,alphabet_rows
from test_next_layout import cells
from d_layout import NS

ROOT=Path(__file__).parent
L='{'+NS+'}'

class RussianLayoutTest(unittest.TestCase):
    def main(self): return ROOT/'build/source/app/src/main'

    def test_exact_approved_alphabet_and_all_33_letters(self):
        self.assertEqual(RUSSIAN,('йцукенгшщз','фывапролдж','ячсмитьбюх'))
        self.assertEqual(MORE_KEYS,{'е':'ё','ь':'ъ','ж':'э'})
        self.assertEqual([len(r) for r in RUSSIAN],[10,10,10])
        actual=''.join(RUSSIAN)+''.join(MORE_KEYS.values())
        self.assertEqual(sorted(actual),sorted('абвгдеёжзийклмнопрстуфхцчшщъыьэюя'))
        root=ET.fromstring(f'<merge xmlns:latin="{NS}">{alphabet_rows()}</merge>')
        for i,row in enumerate(root):
            keys=[k for k in row if k.tag=='Key']
            self.assertEqual(len(keys),10)
            self.assertEqual(''.join(k.get(L+'keySpec') for k in keys),RUSSIAN[i])
            self.assertEqual(list(row)[5].get(L+'keyWidth'),'6%p')
            for k in keys:
                self.assertNotIn('preserveCase',k.get(L+'keyLabelFlags',''))
                c=k.get(L+'keySpec')
                self.assertEqual(k.get(L+'moreKeys'),MORE_KEYS.get(c))
                self.assertIsNone(k.get(L+'additionalMoreKeys'))
                self.assertIsNone(k.get(L+'keyHintLabel'))

    def test_language_key_stable_in_every_language_and_layer(self):
        for mode in ('alpha','symbols','nav'):
            en=cells(mode,'boo_next');ru=cells(mode,'boo_ru')
            self.assertEqual(en[1].tag,'Spacer')
            self.assertEqual(ru[1].tag,'Spacer')
            self.assertEqual(LANGUAGE_CODE,-115)
            for i in range(10):
                return_cell = 4 if mode=='symbols' else 3 if mode=='nav' else -1
                if i==return_cell:
                    self.assertEqual(en[i].get(L+'keySpec').split('|')[0],'ABC')
                    self.assertEqual(ru[i].get(L+'keySpec').split('|')[0],'АБВ')
                    self.assertEqual(en[i].get(L+'keySpec').split('|')[1],
                                     ru[i].get(L+'keySpec').split('|')[1])
                else:
                    self.assertEqual(ET.tostring(en[i]),ET.tostring(ru[i]))
            if mode!='alpha':self.assertEqual(ru[2].tag,'Spacer')

    def test_auxiliary_layers_alias_same_resources_not_copies(self):
        res=self.main()/'res/xml'
        ru=ET.parse(res/'keyboard_layout_set_boo_ru.xml').getroot()
        en=ET.parse(res/'keyboard_layout_set_boo_next.xml').getroot()
        en_elements={e.get(L+'elementName'):e.get(L+'elementKeyboard') for e in en.iter('Element')}
        ru_elements={e.get(L+'elementName'):e.get(L+'elementKeyboard') for e in ru.iter('Element')}
        # Also compare raw resources: all references except alphabet must be identical.
        self.assertEqual((res/'keyboard_layout_set_boo_ru.xml').read_text(),
                         (res/'keyboard_layout_set_boo_next.xml').read_text().replace(
                             '@xml/kbd_boo_next"','@xml/kbd_boo_ru"'))
        self.assertIn('@xml/kbd_boo_next_symbols', (res/'keyboard_layout_set_boo_ru.xml').read_text())
        self.assertIn('@xml/kbd_boo_next_nav', (res/'keyboard_layout_set_boo_ru.xml').read_text())
        self.assertEqual(en_elements.keys(),ru_elements.keys())
        self.assertIn(alphabet_rows(),(res/'rows_boo_ru.xml').read_text())
        self.assertIn('@xml/row_boo_next4',(res/'rows_boo_ru.xml').read_text())

    def test_locale_specific_registry_and_exact_pair_selector(self):
        java=self.main()/'java/rkr/simplekeyboard/inputmethod'
        registry=(java/'latin/utils/SubtypeLocaleUtils.java').read_text()
        block=registry.split('case LOCALE_RUSSIAN:')[1].split('case LOCALE_BELARUSIAN_BELARUS:')[0]
        self.assertIn('addLayout("boo_ru", R.string.subtype_boo_ru)',block)
        self.assertEqual(registry.count('addLayout("boo_ru"'),1)
        self.assertNotIn('<item>boo_ru</item>',(self.main()/'res/values/donottranslate.xml').read_text())
        selector=(ROOT/'BooLayouts.java').read_text()
        self.assertIn('"boo_ru".equals(layout) ? "ru" : "en_US"',selector)
        self.assertIn('"en_US", "boo_next"',selector)
        self.assertIn('"ru", "boo_ru"',selector)
        self.assertNotIn('qwerty',selector)
        self.assertNotIn('switchToNext',selector)
        self.assertNotIn('reloadSubtypes',selector)
        guard=selector.split('boolean isSplitLayout')[1].split('public static boolean select')[0]
        self.assertIn('"boo_next"',guard);self.assertIn('"boo_ru"',guard)
        self.assertNotIn('"boo"',guard)

    def test_switch_commits_and_preserves_only_explicit_owned_num(self):
        java=self.main()/'java/rkr/simplekeyboard/inputmethod'
        ime=(java/'latin/LatinIME.java').read_text()
        toggle=ime.split('private void selectBooLanguage(final String target)')[1].split('@Override')[0]
        self.assertLess(toggle.index('finishComposingText()'),toggle.index('BooLayouts.select('))
        self.assertIn('BooLayouts.select(this, target) && target.equals(current)',toggle)
        self.assertIn('onCurrentSubtypeChanged();',toggle)
        handler=ime.split('public void onEvent(final Event event)')[1].split('// A helper')[0]
        for code in ('ENGLISH','RUSSIAN'):
            self.assertLess(handler.index('BooKeys.'+code),handler.index('mInputLogic.onCodeInput'))
        self.assertIn('selectBooLanguage(event.mKeyCode ==',handler)
        self.assertIn('? "boo_ru" : "boo_next"',handler)
        callback=ime.split('public void onCurrentSubtypeChanged()')[1].split('void onStartInputInternal')[0]
        self.assertIn('mInputLogic.onSubtypeChanged();',callback)
        self.assertIn('loadKeyboard();',callback)
        self.assertIn('mBooSelectingLanguage = true;',toggle)
        self.assertIn('finally {\n            mBooSelectingLanguage = false;',toggle)
        self.assertIn('getCurrentRecapitalizeState(), mBooSelectingLanguage);',ime)
        switcher=(java/'keyboard/KeyboardSwitcher.java').read_text()
        self.assertIn('currentRecapitalizeState, false);',switcher) # ordinary reload is never preserved
        self.assertIn('explicitBooLanguageSelection\n                && mState.canPreserveBooLanguageLayer()',switcher)
        scoped=switcher.split('if (!preserveBooLanguageLayer) {')[1].split('final KeyboardLayoutSet.Builder')[0]
        self.assertIn('mState.abandonMomentarySymbols();',scoped)
        self.assertIn('cancelAllOngoingEvents();',scoped)
        self.assertIn('if (preserveBooLanguageLayer && split) {',switcher)
        self.assertIn('mState.reloadBooLanguageLayer(currentAutoCapsState, currentRecapitalizeState);',switcher)
        self.assertIn('mState.onLoadKeyboard(currentAutoCapsState, currentRecapitalizeState);',switcher)
        self.assertLess(switcher.index('candidate.getBooLanguageKeyboard(id)'),
                        switcher.index('mKeyboardLayoutSet = candidate;'))
        fallback=switcher.split('catch (KeyboardLayoutSetException e)')[1].split('public void onHideWindow()')[0]
        self.assertIn('mState.abandonMomentarySymbols();',fallback)
        self.assertIn('cancelAllOngoingEvents();',fallback)
        self.assertIn('mState.onResetKeyboardStateToAlphabet(',fallback)
        self.assertIn('mKeyboardTextsSet.setLocale',switcher)
        state=(java/'keyboard/internal/KeyboardState.java').read_text()
        gate=state.split('boolean canPreserveBooLanguageLayer()')[1].split('private int booLayer()')[0]
        self.assertIn('mBooSplit && mLayerHolds.active()',gate)
        self.assertIn('booLayer() == 6 || (booLayer() == 0 && mLayerHolds.choosingLanguage())',gate)
        self.assertIn('mLayerHolds.selectLanguage();',gate)
        self.assertIn('mAlphabetShiftState.setShiftLocked(false);',gate)
        self.assertIn('mAlphabetShiftState.setShifted(false);',gate)
        self.assertIn('rebindBooLanguageAlphabet(caps, recap);',gate)
        self.assertIn('hadChooser && !isBooLanguageChooserVisible() && booLayer() == 0',state)
        self.assertNotIn('.clear()',gate)
        self.assertNotIn('onLoadKeyboard(',gate)
        manager=(java/'latin/RichInputMethodManager.java').read_text()
        native=manager.split('private void setCurrentSubtype(final int index)')[1].split('\n        }')[0]
        self.assertIn('notifySubtypeChanged();',native)
        self.assertNotIn('.post(',native) # the scoped flag relies on synchronous native notification

if __name__=='__main__':unittest.main()
