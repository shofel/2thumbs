# SPDX-License-Identifier: Apache-2.0
"""Run the shipped native selector with host adapters, not Android UI automation."""
from pathlib import Path
import subprocess
import tempfile
import unittest
from test_boot_language import STUBS as BOOT_STUBS

ROOT = Path(__file__).parent
STUBS = {name: BOOT_STUBS[name] for name in (
    'android/content/SharedPreferences.java',
    'local/boo/keyboard/latin/Subtype.java',
)}
STUBS['android/content/SharedPreferences.java'] = STUBS['android/content/SharedPreferences.java'].replace(
    'int getInt(String key,int fallback);',
    'int getInt(String key,int fallback); String getString(String key,String fallback);')
STUBS.update({
    'android/content/Context.java': '''package android.content;
public class Context { public Context getApplicationContext(){return this;}
 public Object getResources(){return this;} }''',
    'android/content/DialogInterface.java': '''package android.content;
public interface DialogInterface { void dismiss();
 interface OnClickListener { void onClick(DialogInterface dialog,int which); } }''',
    'android/app/AlertDialog.java': '''package android.app;
import android.content.*;
public class AlertDialog implements DialogInterface {
 public static String[] labels; public static int checked;
 public static DialogInterface.OnClickListener listener;
 public void dismiss(){} public static class Builder {
  public Builder(Context c){} public Builder setTitle(String s){return this;}
  public Builder setSingleChoiceItems(String[] s,int i,DialogInterface.OnClickListener l){
   labels=s;checked=i;listener=l;return this;}
  public Builder setNegativeButton(int id,Object l){return this;}
  public AlertDialog show(){return new AlertDialog();}
 } }''',
    'android/R.java': '''package android; public class R {
 public static class string { public static final int cancel=1; } }''',
    'android/widget/Toast.java': '''package android.widget; import android.content.Context;
public class Toast { public static final int LENGTH_LONG=1;
 public static Toast makeText(Context c,String s,int n){return new Toast();}
 public void show(){} }''',
    'local/boo/keyboard/compat/PreferenceManagerCompat.java': '''package local.boo.keyboard.compat;
import android.content.*;
public class PreferenceManagerCompat {
 public static boolean fail; public static int commits; public static String english;
 public static SharedPreferences getDeviceSharedPreferences(Context c){return new SharedPreferences(){
  public String getString(String key,String fallback){return english==null?fallback:english;}
   public int getInt(String key,int fallback){return fallback;}
  public Editor edit(){return new Editor(){String next;
   public Editor putString(String k,String v){if(k.equals("two_thumbs_english_layout"))next=v;return this;}
   public Editor putInt(String k,int v){return this;}
   public boolean commit(){commits++;if(!fail&&next!=null)english=next;return !fail;}
  };}
 };}
}''',
    'local/boo/keyboard/latin/RichInputMethodManager.java': '''package local.boo.keyboard.latin;
import android.content.Context; import java.util.*;
public class RichInputMethodManager {
 public static final RichInputMethodManager INSTANCE=new RichInputMethodManager();
 public static int inits; public static int refreshes;
  public void refreshCurrentSubtype(){refreshes++;}
  public boolean rejectSet; public String rejectAdd;
 public final List<Subtype> enabled=new ArrayList<>(); public Subtype current;
 public static void init(Context c){inits++;}
 public static RichInputMethodManager getInstance(){return INSTANCE;}
 public boolean addSubtype(Subtype s){if(s.layout.equals(rejectAdd))return false;
  if(!enabled.contains(s))enabled.add(s);return true;}
 public boolean setCurrentSubtype(Subtype s){if(rejectSet)return false;current=s;return true;}
 public Subtype getCurrentSubtype(){return current;}
}''',
    'local/boo/keyboard/latin/settings/Settings.java': '''package local.boo.keyboard.latin.settings;
import android.content.SharedPreferences;
public class Settings { public static final String PREF_ENABLED_SUBTYPES="enabled_subtypes";
 public static String readPrefSubtypes(SharedPreferences p){return "host-state";} }''',
    'local/boo/keyboard/latin/utils/SubtypeLocaleUtils.java': '''package local.boo.keyboard.latin.utils;
import local.boo.keyboard.latin.Subtype;
public class SubtypeLocaleUtils {
 public static String missing;
 public static Subtype getSubtype(String locale,String layout,Object resources){
  if(!locale.equals(layout.equals("boo_ru")?"ru":"en_US"))throw new AssertionError("Locale pair");
  if(!layout.equals("boo_next")&&!layout.equals("boo_ru"))
   throw new AssertionError("Unexpected lookup: "+layout);
  return layout.equals(missing)?null:new Subtype(layout);
 } }''',
})
HOST = '''import android.content.Context;
import android.app.AlertDialog;
import local.boo.keyboard.BooLayouts;
import local.boo.keyboard.latin.*;
import local.boo.keyboard.compat.PreferenceManagerCompat;
import local.boo.keyboard.latin.utils.SubtypeLocaleUtils;
public class LayoutOptionsHostTest {
 static Context context=new Context();
 static RichInputMethodManager m=RichInputMethodManager.INSTANCE;
 static void check(boolean value){if(!value)throw new AssertionError();}
 static void reset(){m.enabled.clear();m.current=null;m.rejectSet=false;m.rejectAdd=null;
  PreferenceManagerCompat.commits=0;PreferenceManagerCompat.fail=false;PreferenceManagerCompat.english=null;
   RichInputMethodManager.refreshes=0;SubtypeLocaleUtils.missing=null;}
 public static void main(String[] args){
   for(String unsupported:new String[]{null,"boo","qwerty","dvorak","", "QWERTY"}){
    int before=RichInputMethodManager.inits;
    check(!BooLayouts.select(context,unsupported));check(RichInputMethodManager.inits==before);
   }
   for(String target:new String[]{"boo_next","boo_ru"}){
    reset();m.addSubtype(new Subtype("colemak"));check(BooLayouts.select(context,target));
    check(m.current.layout.equals(target));check(PreferenceManagerCompat.commits==1);
    check(m.enabled.contains(new Subtype("colemak")));
    check(!m.enabled.contains(new Subtype("qwerty"))&&!m.enabled.contains(new Subtype("boo")));
    check(m.enabled.contains(new Subtype("boo_next"))&&m.enabled.contains(new Subtype("boo_ru")));
    check(BooLayouts.select(context,target));check(m.enabled.size()==3);
    // Existing stock preferences are not reset or migrated by this picker correction.
    m.addSubtype(new Subtype("qwerty"));check(BooLayouts.select(context,target));
    check(m.enabled.contains(new Subtype("qwerty"))&&m.enabled.size()==4);
   }
   reset();final boolean DEFAULT_DVORAK=false;
    check(BooLayouts.isDvorak(context)==DEFAULT_DVORAK);
    BooLayouts.showPicker(context);check(AlertDialog.checked==-1);
   check(java.util.Arrays.equals(AlertDialog.labels,new String[]{"QWERTY Split","Dvorak Split","Russian Split"}));
   String[] options={"boo_next","boo_ru"};
   String[] pickerTargets={"boo_next","boo_next","boo_ru"};
    for(int index=0;index<pickerTargets.length;index++){
    AlertDialog.listener.onClick(new AlertDialog(),index);check(m.current.layout.equals(pickerTargets[index]));
    BooLayouts.showPicker(context);check(AlertDialog.checked==index);
   }
   check(BooLayouts.isDvorak(context)); // Russian never resets the English choice.
    check(BooLayouts.select(context,"boo_next"));check(BooLayouts.isDvorak(context));
    int refreshed=RichInputMethodManager.refreshes;
    check(BooLayouts.selectEnglish(context,"qwerty"));check(!BooLayouts.isDvorak(context));
    check(RichInputMethodManager.refreshes==refreshed+1);
    check(!BooLayouts.selectEnglish(context,"boo"));
    m.current=new Subtype("qwerty");BooLayouts.showPicker(context);check(AlertDialog.checked==-1);
   for(String missing:options){
    reset();SubtypeLocaleUtils.missing=missing;check(!BooLayouts.select(context,"boo_ru"));
    check(PreferenceManagerCompat.commits==0);
   }
   for(String reject:options){
    reset();m.rejectAdd=reject;check(!BooLayouts.select(context,"boo_next"));
    check(PreferenceManagerCompat.commits==0);
   }
   reset();m.rejectSet=true;check(!BooLayouts.select(context,"boo_next"));
   check(PreferenceManagerCompat.commits==0);
   reset();PreferenceManagerCompat.fail=true;check(!BooLayouts.select(context,"boo_next"));
   check(PreferenceManagerCompat.commits==1);
   System.out.println("PASS: split-only picker, QWERTY/BOO rejection, no QWERTY auto-enable, stock preservation and failure boundaries (host adapters).");
 }
}'''


class LayoutOptionsTest(unittest.TestCase):
    def test_shipped_selector_host_matrix(self):
        source = ROOT/'build/source/app/src/main/java/local/boo/keyboard/BooLayouts.java'
        from license_notices import without_generated_notices
        self.assertEqual(without_generated_notices(source.read_text()), (ROOT/'BooLayouts.java').read_text())
        with tempfile.TemporaryDirectory(prefix='2thumbs-options-') as temp:
            root = Path(temp)
            for name, text in STUBS.items():
                path = root/name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text)
            (root/'LayoutOptionsHostTest.java').write_text(HOST)
            subprocess.run(['javac', '--release', '11', '-d', str(root),
                            *map(str, root.rglob('*.java')), str(source)], check=True)
            subprocess.run(['java', '-cp', str(root), 'LayoutOptionsHostTest'], check=True)

    def test_stock_qwerty_resources_remain_untouched(self):
        res = ROOT/'build/source/app/src/main/res/xml'
        text = (res/'keyboard_layout_set_qwerty.xml').read_text()
        self.assertIn('@xml/kbd_qwerty', text)
        self.assertNotIn('boo', text)
        diagnostic = (ROOT/'LayoutTestActivity.java').read_text()
        self.assertIn('US QWERTY enabled = ', diagnostic)
        self.assertNotIn('Saved BOO enabled', diagnostic)
        self.assertNotIn('2Thumbs · BOO', diagnostic)


if __name__ == '__main__':
    unittest.main()
