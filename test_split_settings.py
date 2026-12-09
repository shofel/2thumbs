# SPDX-License-Identifier: Apache-2.0
"""Split-only settings navigation; no saved-preference migration."""
from pathlib import Path
import subprocess
import tempfile
import tarfile
import unittest
from split_settings import apply_split_settings
import xml.etree.ElementTree as ET

ROOT = Path(__file__).parent
JAVA = ROOT / 'build/source/app/src/main/java/rkr/simplekeyboard/inputmethod'

STUBS = {
 'android/content/Context.java': 'package android.content; public class Context { public static final String RESTRICTIONS_SERVICE="restrictions"; public Object getSystemService(String key){return new RestrictionsManager();} }',
 'android/content/RestrictionsManager.java': 'package android.content; public class RestrictionsManager {}',
 'android/content/SharedPreferences.java': 'package android.content; public interface SharedPreferences {}',
 'android/os/Bundle.java': 'package android.os; public class Bundle {}',
 'android/preference/Preference.java': '''package android.preference; public class Preference {
 public interface OnPreferenceClickListener { boolean onPreferenceClick(Preference p); }
 public Preference(android.content.Context c){} public void setSummary(String s){} public void setTitle(String s){}
 public OnPreferenceClickListener listener; public void setOnPreferenceClickListener(OnPreferenceClickListener l){listener=l;} }''',
 'android/preference/PreferenceScreen.java': 'package android.preference; public class PreferenceScreen { public int entries; public Preference last; public void setTitle(String s){} public void addPreference(Preference p){entries++;last=p;} }',
 'android/preference/PreferenceManager.java': 'package android.preference; public class PreferenceManager { public PreferenceScreen createPreferenceScreen(android.content.Context c){return new PreferenceScreen();} }',
 'android/preference/PreferenceFragment.java': '''package android.preference; public class PreferenceFragment {
 private PreferenceScreen screen; public void onCreate(android.os.Bundle state){} public android.content.Context getActivity(){return new android.content.Context();}
 public PreferenceManager getPreferenceManager(){return new PreferenceManager();} public void setPreferenceScreen(PreferenceScreen s){screen=s;}
 public PreferenceScreen getPreferenceScreen(){return screen;} }''',
 'local/boo/keyboard/BooLayouts.java': 'package local.boo.keyboard; public class BooLayouts { public static int opens; public static void showPicker(android.content.Context c){opens++;} }',
 'android/text/TextUtils.java': 'package android.text; public class TextUtils { public static boolean isEmpty(CharSequence s){return s==null||s.length()==0;} }',
 'local/boo/keyboard/R.java': 'package local.boo.keyboard; public class R {}',
 'local/boo/keyboard/compat/PreferenceManagerCompat.java': '''package local.boo.keyboard.compat; import android.content.*;
 public class PreferenceManagerCompat { public static final SharedPreferences SAVED=new SharedPreferences(){};
 public static SharedPreferences getDeviceSharedPreferences(Context c){return SAVED;} }''',
 'local/boo/keyboard/latin/Subtype.java': 'package local.boo.keyboard.latin; public class Subtype { public String getName(){return "legacy layout";} }',
 'local/boo/keyboard/latin/RichInputMethodManager.java': '''package local.boo.keyboard.latin; import java.util.*;
 public class RichInputMethodManager { public static int inits; public static void init(Object c){inits++;}
 public static RichInputMethodManager getInstance(){return new RichInputMethodManager();}
 public Set<Subtype> getEnabledSubtypes(boolean b){return Collections.singleton(new Subtype());} }''',
 'local/boo/keyboard/latin/settings/Settings.java': '''package local.boo.keyboard.latin.settings;
 import android.content.*; import java.util.*; import local.boo.keyboard.compat.PreferenceManagerCompat;
 public class Settings { public static int loads;
 public static Set<String> loadRestrictions(RestrictionsManager mgr,SharedPreferences prefs){
 if(prefs!=PreferenceManagerCompat.SAVED)throw new AssertionError();loads++;return Collections.emptySet();} }''',
 'SplitSettingsHost.java': '''package local.boo.keyboard.latin.settings;
 import android.content.Context; import android.preference.PreferenceScreen;
 import local.boo.keyboard.latin.RichInputMethodManager; import local.boo.keyboard.latin.utils.FragmentUtils;
 public class SplitSettingsHost {
 static void check(boolean b){if(!b)throw new AssertionError();}
 public static void main(String[] args){
  InputMethodSettingsImpl settings=new InputMethodSettingsImpl(); PreferenceScreen screen=new PreferenceScreen();
  check(settings.init(new Context(),screen));settings.updateEnabledSubtypeList();
  check(screen.entries==0);check(RichInputMethodManager.inits==1);check(Settings.loads==1);
  for(String name:new String[]{"SettingsFragment","PreferencesSettingsFragment","KeyPressSettingsFragment","AppearanceSettingsFragment","ThemeSettingsFragment"})
   check(FragmentUtils.isValidFragment("local.boo.keyboard.latin.settings."+name));
  for(String name:new String[]{"LanguagesSettingsFragment","SingleLanguageSettingsFragment","Unknown"})
   check(!FragmentUtils.isValidFragment("local.boo.keyboard.latin.settings."+name));
  check(!FragmentUtils.isValidFragment(null));
  for(android.preference.PreferenceFragment restored:new android.preference.PreferenceFragment[]{
      new LanguagesSettingsFragment(),new SingleLanguageSettingsFragment()}){
   restored.onCreate(new android.os.Bundle());
   check(restored.getPreferenceScreen().entries==1);
   check(restored.getPreferenceScreen().last.listener.onPreferenceClick(restored.getPreferenceScreen().last));
  }
  check(local.boo.keyboard.BooLayouts.opens==2);check(Settings.loads==1);
  System.out.println("PASS: native settings init adds no stock language menu; restriction loading and other settings remain; direct stock fragment routes rejected.");
 }
}''',
}


class SplitSettingsTest(unittest.TestCase):
    def test_native_navigation_host_adapters(self):
        stubs = dict(STUBS)
        for name in ('SettingsFragment', 'PreferencesSettingsFragment', 'KeyPressSettingsFragment',
                     'AppearanceSettingsFragment', 'ThemeSettingsFragment'):
            stubs[f'local/boo/keyboard/latin/settings/{name}.java'] = (
                f'package local.boo.keyboard.latin.settings; public class {name} {{}}')
        with tempfile.TemporaryDirectory(prefix='2thumbs-settings-') as temp:
            root = Path(temp)
            for name, text in stubs.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text)
            # Transform pinned upstream, not an earlier generated build. A
            # normal build fetches this archive; no network or extraction side effects.
            main = root/'upstream/app/src/main'
            paths = ['latin/settings/InputMethodSettingsImpl.java',
                     'latin/utils/FragmentUtils.java',
                     'latin/settings/LanguagesSettingsFragment.java',
                     'latin/settings/SingleLanguageSettingsFragment.java']
            with tarfile.open(ROOT/'build/upstream.tar.gz') as archive:
                for name in paths:
                    suffix = '/app/src/main/java/rkr/simplekeyboard/inputmethod/' + name
                    members = [m for m in archive.getmembers() if m.name.endswith(suffix)]
                    self.assertEqual(len(members), 1)
                    text = archive.extractfile(members[0]).read().decode().replace(
                        'rkr.simplekeyboard.inputmethod', 'local.boo.keyboard')
                    path = main/'java/rkr/simplekeyboard/inputmethod'/name
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_text(text)
            apply_split_settings(main)
            subprocess.run(['javac', '--release', '11', '-d', temp,
                            *map(str, root.rglob('*.java'))], check=True)
            subprocess.run(['java', '-cp', temp,
                            'local.boo.keyboard.latin.settings.SplitSettingsHost'], check=True)

    def test_three_choice_picker_is_the_only_layout_menu(self):
        root = (JAVA/'latin/settings/SettingsFragment.java').read_text()
        self.assertIn('local.boo.keyboard.BooLayouts.showPicker(getActivity())', root)
        self.assertNotIn('LanguagesSettingsFragment', root)
        prefs = ET.parse(ROOT/'build/source/app/src/main/res/xml/prefs.xml').getroot()
        ns = '{http://schemas.android.com/apk/res/android}'
        self.assertEqual([p.get(ns+'key') for p in prefs], [
            'screen_preferences', 'screen_key_press', 'screen_appearance', 'privacy_policy', 'license'])
        picker = (ROOT/'BooLayouts.java').read_text()
        self.assertIn('new String[]{"QWERTY Split", "Dvorak Split", "Russian Split"}', picker)


if __name__ == '__main__':
    unittest.main()
