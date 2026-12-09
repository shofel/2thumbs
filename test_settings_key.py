# SPDX-License-Identifier: Apache-2.0
"""NUM settings-key resource contracts and native launch behavior with host adapters.

Not Android touch/activity acceptance. Build all four variants before running.
"""
from pathlib import Path
import os
import re
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET
from d_layout import NS
from docs.render_guide import keys_for

ROOT = Path(__file__).parent
L = '{' + NS + '}'
BUILDS = ('build', 'build/dvorak', 'build/preview/qwerty', 'build/preview/dvorak')
SPEC = '!icon/settings_key|!code/key_settings'


def method(text, signature):
    assert text.count(signature) == 1, signature
    start = text.index(signature)
    opening = text.index('{', start)
    depth = 1
    end = opening + 1
    while depth:
        depth += (text[end] == '{') - (text[end] == '}')
        end += 1
    return text[start:end]


class SettingsKeyTest(unittest.TestCase):
    def test_num_key_and_unchanged_other_cells_in_every_variant(self):
        expected = [
            [' ', 'EN|0x-78', 'RU|0x-79', SPEC, ' ', ' ', *'-789:'],
            [' '] * 6 + list('/456.'),
            [' '] * 6 + list('0123,'),
        ]
        for build in BUILDS:
            with self.subTest(build=build):
                res = ROOT / build / 'source/app/src/main/res/xml'
                rows = ET.parse(res / 'rows_boo_next_nav.xml').getroot().findall('Row')
                actual = [[key.get(L + 'keySpec', ' ') for key in row] for row in rows[:3]]
                self.assertEqual(actual, expected)
                key = rows[0][3]
                self.assertEqual(key.tag, 'Key')
                self.assertEqual(key.attrib, {
                    L + 'keySpec': SPEC,
                    L + 'keyActionFlags': 'noKeyPreview',
                    L + 'backgroundType': 'functional',
                })  # No inherited altCodeWhileTyping / Space replacement.
                for row in rows[:3]:
                    self.assertEqual(len(row), 11)  # Ten cells plus the existing central gap.
                    widths = [float(k.get(L + 'keyWidth', row.get(L + 'keyWidth')).removesuffix('%p')) for k in row]
                    self.assertAlmostEqual(sum(widths), 100)
                    self.assertEqual(widths[3], widths[2])
                for layout in ('boo_next', 'boo_ru', 'boo_qwerty', 'boo_dvorak'):
                    for suffix in ('', '_language'):
                        text = (res / f'rows_{layout}{suffix}.xml').read_text()
                        self.assertNotIn('key_settings', text)
                for layout in ('boo_next', 'boo_ru'):
                    tree = ET.parse(res / f'keyboard_layout_set_{layout}.xml')
                    self.assertIn('@xml/kbd_boo_next_nav', [e.get(L + 'elementKeyboard') for e in tree.iter('Element')])
        self.assertEqual(keys_for('num')[0], [' ', 'EN', 'RU', '⚙', ' ', *'-789:'])

    def test_native_dispatch_and_activity_launch_with_host_adapters(self):
        sdk_root = os.environ.get('ANDROID_SDK_ROOT')
        if not sdk_root:
            self.skipTest('Run inside shell.nix with the compiled keyboard')
        java = ROOT / 'build/source/app/src/main/java/rkr/simplekeyboard/inputmethod'
        logic = (java / 'latin/inputlogic/InputLogic.java').read_text()
        self.assertRegex(logic, r'case Constants\.CODE_SETTINGS:\s+onSettingsKeyPressed\(\);\s+break;')
        launch = method((java / 'latin/LatinIME.java').read_text(), 'public void launchSettings()')
        dispatch = method(logic, 'private void onSettingsKeyPressed()')
        for build in BUILDS:
            variant = ROOT / build / 'source/app/src/main/java/rkr/simplekeyboard/inputmethod'
            self.assertEqual(method((variant / 'latin/LatinIME.java').read_text(), 'public void launchSettings()'), launch)
            self.assertEqual(method((variant / 'latin/inputlogic/InputLogic.java').read_text(), 'private void onSettingsKeyPressed()'), dispatch)
        host = '''import local.boo.keyboard.keyboard.internal.KeyboardCodesSet;
public class SettingsKeyHost {
 static void check(boolean value){if(!value)throw new AssertionError();}
 static class SettingsActivity {}
 static class Intent {
  static final int FLAG_ACTIVITY_NEW_TASK=1, FLAG_ACTIVITY_RESET_TASK_IF_NEEDED=2, FLAG_ACTIVITY_CLEAR_TOP=4;
  Object context; Class<?> target; int flags;
  void setClass(Object c,Class<?> t){context=c;target=t;}
  void setFlags(int f){flags=f;}
 }
 static class MainKeyboardView {int closes;void closing(){closes++;}}
 static class Switcher {MainKeyboardView view; MainKeyboardView getMainKeyboardView(){return view;}}
 static class LatinIME {
  Switcher mKeyboardSwitcher=new Switcher(); int hides, starts; Intent launched;
  void requestHideSelf(int flags){check(flags==0);hides++;}
  void startActivity(Intent intent){launched=intent;starts++;}
  LAUNCH
 }
 static class InputLogic {LatinIME mLatinIME; DISPATCH}
 public static void main(String[] args){
  check(KeyboardCodesSet.getCode("key_settings")==-6);
  for(boolean viewPresent:new boolean[]{false,true}){
   LatinIME ime=new LatinIME();
   if(viewPresent)ime.mKeyboardSwitcher.view=new MainKeyboardView();
   InputLogic logic=new InputLogic();logic.mLatinIME=ime;logic.onSettingsKeyPressed();
   check(ime.hides==1&&ime.starts==1);
   check(ime.launched.context==ime&&ime.launched.target==SettingsActivity.class);
   check(ime.launched.flags==7);
   if(viewPresent)check(ime.mKeyboardSwitcher.view.closes==1);
  }
  System.out.println("PASS: native settings code resolves; native callback hides IME, closes present view and opens own SettingsActivity with native flags (host adapters).");
 }
}'''.replace('LAUNCH', launch).replace('DISPATCH', dispatch)
        cp = os.pathsep.join((str(ROOT / 'build/classes'), str(Path(sdk_root) / 'platforms/android-35/android.jar')))
        with tempfile.TemporaryDirectory(prefix='2thumbs-settings-key-') as temp:
            source = Path(temp) / 'SettingsKeyHost.java'
            source.write_text(host)
            subprocess.run(['javac', '--release', '11', '-cp', cp, '-d', temp, str(source)], check=True)
            subprocess.run(['java', '-cp', os.pathsep.join((temp, cp)), 'SettingsKeyHost'], check=True)


if __name__ == '__main__':
    unittest.main()
