# SPDX-License-Identifier: Apache-2.0
"""Runtime cache and saved-default regressions; host adapters, not phone acceptance."""
from pathlib import Path
import os
import subprocess
import tempfile
import tarfile
import unittest
import xml.etree.ElementTree as ET
from english_letters import alphabet_rows

ROOT = Path(__file__).parent
MAIN = ROOT / 'build/source/app/src/main'
A = '{http://schemas.android.com/apk/res/android}'

HOST = '''package local.boo.keyboard.keyboard;
import java.lang.reflect.Proxy;
import android.content.SharedPreferences;
import android.view.inputmethod.EditorInfo;
import local.boo.keyboard.latin.Subtype;
import local.boo.keyboard.latin.settings.Settings;
public class RuntimeEnglishHost {
 static void check(boolean value){if(!value)throw new AssertionError();}
 static SharedPreferences prefs(Boolean saved){return (SharedPreferences) Proxy.newProxyInstance(
  SharedPreferences.class.getClassLoader(),new Class[]{SharedPreferences.class},(p,m,a)->{
   if(m.getName().equals("getBoolean"))return saved==null?a[1]:saved;
   throw new AssertionError(m.getName());});}
 static KeyboardId id(String layout,boolean dvorak,boolean chooser){
  KeyboardLayoutSet.Params p=new KeyboardLayoutSet.Params();
  p.mSubtype=new Subtype(layout.equals("boo_ru")?"ru":"en_US",layout,0,false,null);
  p.mEditorInfo=new EditorInfo();p.mBooDvorak=dvorak;
  return new KeyboardId(KeyboardId.ELEMENT_ALPHABET,p,chooser);
 }
 public static void main(String[] args){
  for(Boolean saved:new Boolean[]{null,false,true}){
   boolean expected=saved==null||saved;
   check(Settings.readSpaceSwipeEnabled(prefs(saved))==expected);
   check(Settings.readDeleteSwipeEnabled(prefs(saved))==expected);
    check(Settings.readShowSpecialChars(prefs(saved))==(saved!=null&&saved));
  }
  for(boolean chooser:new boolean[]{false,true}){
   KeyboardId q=id("boo_next",false,chooser),d=id("boo_next",true,chooser);
   check(!q.equals(d));check(q.hashCode()!=d.hashCode());
   check(q.equals(id("boo_next",false,chooser)));
   check(!q.equals(id("boo_next",false,!chooser)));
   check(id("boo_ru",false,chooser).equals(id("boo_ru",true,chooser)));
   check(id("qwerty",false,chooser).equals(id("qwerty",true,chooser)));
  }
  System.out.println("PASS: native swipe defaults ON and special-character hints default OFF; explicit saved OFF/ON preserved; English cache separates arrangements and choosers without affecting Russian/stock.");
 }
}'''


class RuntimeEnglishTest(unittest.TestCase):
    def test_both_arrangements_embedded_with_shared_controls(self):
        res = MAIN / 'res/xml'
        for layout in ('qwerty', 'dvorak'):
            text = (res / f'rows_boo_{layout}.xml').read_text()
            self.assertIn(alphabet_rows(layout), text)
            self.assertIn('@xml/row_boo_next4', text)
            for suffix in ('', '_language'):
                self.assertIn(f'@xml/rows_boo_{layout}{suffix}"',
                              (res / f'kbd_boo_{layout}{suffix}.xml').read_text())

    def test_swipe_ui_and_managed_defaults(self):
        for name in ('prefs_screen_preferences.xml', 'app_restrictions.xml'):
            root = ET.parse(MAIN / 'res/xml' / name).getroot()
            for key in ('pref_space_swipe', 'pref_delete_swipe'):
                item = next(e for e in root if e.get(A + 'key') == key)
                self.assertEqual(item.get(A + 'defaultValue'), 'true')
            hints = next(e for e in root if e.get(A + 'key') == 'pref_show_special_chars')
            self.assertEqual(hints.get(A + 'defaultValue'), 'false')
            # All other UI/managed defaults remain exactly the pinned upstream values.
            with tarfile.open(ROOT / 'build/upstream.tar.gz') as archive:
                members = [m for m in archive.getmembers()
                           if m.name.endswith('/app/src/main/res/xml/' + name)]
                self.assertEqual(len(members), 1)
                original = ET.fromstring(archive.extractfile(members[0]).read())
            defaults = lambda xml: {e.get(A + 'key'): e.get(A + 'defaultValue')
                                    for e in xml if e.get(A + 'key')}
            expected = defaults(original)
            expected.update(pref_space_swipe='true', pref_delete_swipe='true',
                            pref_show_special_chars='false')
            self.assertEqual(defaults(root), expected)

    def test_native_cache_and_swipe_reads(self):
        sdk_root = os.environ.get('ANDROID_SDK_ROOT')
        if not sdk_root:
            self.skipTest('Run inside shell.nix with the compiled keyboard')
        sdk = Path(sdk_root) / 'platforms/android-35/android.jar'
        cp = os.pathsep.join((str(ROOT / 'build/classes'), str(sdk)))
        stubs = {
            'android/content/BroadcastReceiver.java': 'package android.content; public abstract class BroadcastReceiver { public BroadcastReceiver(){} }',
            'android/view/inputmethod/EditorInfo.java': 'package android.view.inputmethod; public class EditorInfo { public int inputType,imeOptions; public CharSequence actionLabel; public String privateImeOptions; }',
            'android/util/SparseArray.java': 'package android.util; public class SparseArray<T> { public SparseArray(){} }',
            'android/text/TextUtils.java': '''package android.text; public class TextUtils {
 public static boolean isEmpty(CharSequence s){return s==null||s.length()==0;}
 public static boolean equals(CharSequence a,CharSequence b){return a==b||(a!=null&&b!=null&&a.toString().contentEquals(b));} }''',
            'RuntimeEnglishHost.java': HOST,
        }
        with tempfile.TemporaryDirectory(prefix='2thumbs-runtime-') as temp:
            root = Path(temp)
            for name, text in stubs.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text)
            subprocess.run(['javac', '--release', '11', '-cp', cp, '-d', temp,
                            *map(str, root.rglob('*.java'))], check=True)
            subprocess.run(['java', '-cp', os.pathsep.join((temp, cp)),
                            'local.boo.keyboard.keyboard.RuntimeEnglishHost'], check=True)


if __name__ == '__main__':
    unittest.main()
