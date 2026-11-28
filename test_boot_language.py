# SPDX-License-Identifier: Apache-2.0
"""Execute the shipped boot helper with host adapters; check its native startup wiring.

Adapters model Android preferences/boot count and native subtype lookup, not Android
provider execution, real process restarts or a physical reboot.
"""
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).parent
STUBS = {
    'android/content/Context.java': '''package android.content;
public class Context {
 public Object getContentResolver(){return this;}
 public Object getResources(){return this;}
}''',
    'android/content/SharedPreferences.java': '''package android.content;
public interface SharedPreferences {
 int getInt(String key,int fallback); Editor edit();
 interface Editor { Editor putString(String key,String value); Editor putInt(String key,int value); boolean commit(); }
}''',
    'android/provider/Settings.java': '''package android.provider;
public class Settings { public static class Global {
 public static final String BOOT_COUNT="boot_count";
 public static int boot; public static boolean denied;
 public static int getInt(Object resolver,String key,int fallback) {
  if(denied) throw new SecurityException(); return boot;
 }
}}''',
    'android/util/Log.java': '''package android.util;
public class Log {
 public static int w(String tag,String message){return 0;}
 public static int w(String tag,String message,Throwable error){return 0;}
}''',
    'local/boo/keyboard/BooLayouts.java': '''package local.boo.keyboard;
public class BooLayouts {
 public static boolean isSplitLayout(String layout){return "boo_next".equals(layout)||"boo_ru".equals(layout);}
}''',
    'local/boo/keyboard/latin/Subtype.java': '''package local.boo.keyboard.latin;
public class Subtype {
 public final String layout;
 public Subtype(String value){layout=value;}
 public String getKeyboardLayoutSet(){return layout;}
 public boolean equals(Object other){return other instanceof Subtype && layout.equals(((Subtype)other).layout);}
 public int hashCode(){return layout.hashCode();}
}''',
    'local/boo/keyboard/latin/settings/Settings.java': '''package local.boo.keyboard.latin.settings;
public class Settings { public static final String PREF_ENABLED_SUBTYPES="enabled_subtypes"; }''',
    'local/boo/keyboard/latin/utils/SubtypeLocaleUtils.java': '''package local.boo.keyboard.latin.utils;
import local.boo.keyboard.latin.Subtype;
public class SubtypeLocaleUtils {
 public static boolean missing;
 public static Subtype getSubtype(String locale,String layout,Object resources) {
  if(!locale.equals("en_US")||!layout.equals("boo_next")) throw new AssertionError();
  return missing?null:new Subtype(layout);
 }
}''',
    'local/boo/keyboard/latin/utils/SubtypePreferenceUtils.java': '''package local.boo.keyboard.latin.utils;
import java.util.List;
import local.boo.keyboard.latin.Subtype;
public class SubtypePreferenceUtils {
 public static String createPrefSubtypes(List<Subtype> subtypes) {
  StringBuilder s=new StringBuilder();
  for(Subtype subtype:subtypes){if(s.length()>0)s.append(';');s.append(subtype.layout);}
  return s.toString();
 }
}''',
}
HOST = '''import android.content.*;
import android.provider.Settings.Global;
import local.boo.keyboard.BooBootLanguage;
import local.boo.keyboard.latin.Subtype;
import local.boo.keyboard.latin.utils.SubtypeLocaleUtils;
import java.util.*;
public class BootLanguageHostTest {
 static final String BOOT="boo_language_boot_count", ENABLED="enabled_subtypes";
 static class Prefs implements SharedPreferences {
  Map<String,Object> values=new HashMap<>(), disk=new HashMap<>(); int commits; boolean fail;
  public int getInt(String key,int fallback){return (Integer)values.getOrDefault(key,fallback);}
  public Editor edit(){return new Editor(){
   Map<String,Object> pending=new HashMap<>();
   public Editor putString(String k,String v){pending.put(k,v);return this;}
   public Editor putInt(String k,int v){pending.put(k,v);return this;}
   public boolean commit(){commits++;values.putAll(pending);if(fail)return false;disk.putAll(pending);return true;}
  };}
 }
 static List<Subtype> list(String... values){List<Subtype> r=new ArrayList<>();for(String v:values)r.add(new Subtype(v));return r;}
 static void same(List<Subtype> actual,String... expected){if(!actual.equals(list(expected)))throw new AssertionError("Unexpected subtype order");}
 static void check(boolean b){if(!b)throw new AssertionError();}
 static void apply(Prefs prefs,List<Subtype> values){BooBootLanguage.apply(new Context(),prefs,values);}
 static List<Subtype> restore(Prefs prefs){return list(((String)prefs.values.get(ENABLED)).split(";"));}
 public static void main(String[] args){
  for(String start:new String[]{"boo_next","boo_ru"}){
   Prefs p=new Prefs();Global.boot=42;
   List<Subtype> s=list(start,start.equals("boo_ru")?"boo_next":"boo_ru","colemak","qwerty");
   apply(p,s);same(s,"boo_next","boo_ru","colemak","qwerty");
   check(p.getInt(BOOT,-1)==42 && p.commits==1);
   check(p.values.get(ENABLED).equals("boo_next;boo_ru;colemak;qwerty"));
   // Normal RU selection and repeated editor/settings reloads in the same boot.
   p.edit().putString(ENABLED,"boo_ru;boo_next;colemak;qwerty").commit();
   s=restore(p);
   apply(p,s);apply(p,s);same(s,"boo_ru","boo_next","colemak","qwerty");check(p.commits==2);
   // A new manager/process reconstructs the ordered list and marker from saved state.
   Prefs restarted=new Prefs();restarted.values.putAll(p.disk);restarted.disk.putAll(p.disk);
   s=restore(restarted);
   apply(restarted,s);same(s,"boo_ru","boo_next","colemak","qwerty");check(restarted.commits==0);
   Global.boot=43;apply(restarted,s);same(s,"boo_next","boo_ru","colemak","qwerty");
   check(restarted.getInt(BOOT,-1)==43 && restarted.commits==1);
  }
  Prefs p=new Prefs();Global.boot=0;List<Subtype> s=list("boo_ru","qwerty");
  apply(p,s);same(s,"boo_next","boo_ru","qwerty");check(p.getInt(BOOT,-1)==0);
  // Stock QWERTY and Colemak are not replaced. Later explicit RU is not reset in this boot.
  for(String stock:new String[]{"colemak","qwerty"}){
   p=new Prefs();s=list(stock,"boo_ru");apply(p,s);same(s,stock,"boo_ru");
   check(p.getInt(BOOT,-1)==0 && !p.values.containsKey(ENABLED));
   s=list("boo_ru",stock);apply(p,s);same(s,"boo_ru",stock);
  }
  // Unknown/unreadable boot state must not turn every reload into an English reset.
  p=new Prefs();s=list("boo_ru");Global.boot=-1;apply(p,s);same(s,"boo_ru");check(p.commits==0);
  Global.boot=44;Global.denied=true;apply(p,s);same(s,"boo_ru");check(p.commits==0);
  Global.denied=false;apply(p,s);same(s,"boo_next","boo_ru");
  // Android commit failure still updates memory: select EN, do not reset later RU in-process.
  // A recreated process with the old disk state can retry the unpersisted boot.
  p=new Prefs();p.fail=true;s=list("boo_ru","boo_next");apply(p,s);
  same(s,"boo_next","boo_ru");check(p.disk.isEmpty() && p.getInt(BOOT,-1)==44);
  s=list("boo_ru","boo_next");apply(p,s);same(s,"boo_ru","boo_next");check(p.commits==1);
  Prefs retry=new Prefs();retry.values.putAll(p.disk);apply(retry,s);
  same(s,"boo_next","boo_ru");check(retry.getInt(BOOT,-1)==44 && retry.commits==1);
  p=new Prefs();s=list("boo_ru");SubtypeLocaleUtils.missing=true;apply(p,s);
  same(s,"boo_ru");check(p.commits==0);
  SubtypeLocaleUtils.missing=false;apply(p,s);same(s,"boo_next","boo_ru");
  p=new Prefs();s=list();apply(p,s);check(p.commits==0);
  System.out.println("PASS: shipped boot helper, fresh/repeated boots, process reload, split/stock, missing EN and retry boundaries (host adapters).");
 }
}'''


HINT_HOST = '''import java.util.Locale;
import local.boo.keyboard.latin.Subtype;
public class EditorHintHostTest {
 static class EditorInfo { Locale hint; EditorInfo(Locale value){hint=value;} }
 static class EditorInfoCompatUtils {
  static Locale getPrimaryHintLocale(EditorInfo info){return info.hint;}
 }
 static class Base {
  int starts;
  void onStartInput(EditorInfo info,boolean restarting){starts++;}
 }
 static class Manager {
  Subtype current; int autoSelections;
  Manager(String layout){current=new Subtype(layout);}
  Subtype getCurrentSubtype(){return current;}
  void setCurrentSubtype(Locale hint){autoSelections++;}
 }
 static class Ime extends Base {
  Manager mRichImm;
  Ime(String layout){mRichImm=new Manager(layout);}
  // SHIPPED_METHOD
 }
 public static void main(String[] args) {
  for(String layout:new String[]{"boo_next","boo_ru","colemak","qwerty"}){
   for(Locale hint:new Locale[]{Locale.US,new Locale("ru"),null}){
    for(boolean restarting:new boolean[]{false,true}){
     Ime ime=new Ime(layout);ime.onStartInputInternal(new EditorInfo(hint),restarting);
     boolean split=layout.equals("boo_next")||layout.equals("boo_ru");
     int expected=hint==null||split?0:1;
     if(ime.starts!=1||ime.mRichImm.autoSelections!=expected)throw new AssertionError(layout);
    }
   }
  }
  System.out.println("PASS: extracted native onStartInputInternal, split EN/RU resist hints; stock hints and superclass lifecycle retained (host adapters).");
 }
}'''


class BootLanguageTest(unittest.TestCase):
    def test_shipped_helper_host_matrix(self):
        with tempfile.TemporaryDirectory(prefix='boo-boot-') as temp:
            root = Path(temp)
            for name, source in STUBS.items():
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(source)
            host = root / 'BootLanguageHostTest.java'
            host.write_text(HOST)
            native = (ROOT / 'build/source/app/src/main/java/rkr/simplekeyboard/inputmethod/latin/LatinIME.java').read_text()
            method = native[native.index('    void onStartInputInternal('):native.index('    void onStartInputViewInternal(')]
            hints = root / 'EditorHintHostTest.java'
            hints.write_text(HINT_HOST.replace('// SHIPPED_METHOD', method))
            classes = root / 'classes'
            subprocess.run(['javac', '--release', '11', '-d', str(classes),
                            *[str(root / name) for name in STUBS],
                            str(ROOT / 'BooBootLanguage.java'), str(host), str(hints)], check=True)
            for suite in ('BootLanguageHostTest', 'EditorHintHostTest'):
                subprocess.run(['java', '-cp', str(classes), suite], check=True)

    def test_native_reload_hook_and_persistence_scope(self):
        main = ROOT / 'build/source/app/src/main'
        source = (main / 'java/rkr/simplekeyboard/inputmethod/latin/RichInputMethodManager.java').read_text()
        reload = source[source.index('        public void reload(final Context context) {'):]
        reload = reload[:reload.index('\n        /**')]
        self.assertIn('mCurrentSubtypeIndex = 0;\n            local.boo.keyboard.BooBootLanguage.apply(context, mPrefs, mSubtypes);', reload)
        self.assertEqual(source.count('BooBootLanguage.apply('), 1)
        from license_notices import without_generated_notices
        self.assertEqual(without_generated_notices((main / 'java/local/boo/keyboard/BooBootLanguage.java').read_text()),
                         (ROOT / 'BooBootLanguage.java').read_text())
        helper = (ROOT / 'BooBootLanguage.java').read_text()
        self.assertIn('Global.BOOT_COUNT', helper)
        self.assertIn('edit.putInt(BOOT_PREF, boot).commit()', helper)
        self.assertNotIn('elapsedRealtime', helper)
        self.assertNotIn('currentTimeMillis', helper)
        self.assertNotIn('BooBootLanguage', (ROOT / 'BooLayouts.java').read_text())
        manifest = (main / 'AndroidManifest.xml').read_text()
        self.assertNotIn('android.permission.RECEIVE_BOOT_COMPLETED', manifest)
        self.assertNotIn('android.permission.WRITE_SECURE_SETTINGS', manifest)


if __name__ == '__main__':
    unittest.main()
