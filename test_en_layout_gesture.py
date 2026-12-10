# SPDX-License-Identifier: Apache-2.0
"""EN extra action: prepared native adapters, not on-phone gesture acceptance."""
from pathlib import Path
import os
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET
from test_held_space import method
from test_layout_options import STUBS

ROOT = Path(__file__).parent
JAVA = ROOT / 'build/source/app/src/main/java/rkr/simplekeyboard/inputmethod'
L = '{http://schemas.android.com/apk/res-auto}'
TEXT_UTILS = '''package android.text; public class TextUtils {
 public static boolean isEmpty(CharSequence s){return s==null||s.length()==0;}
 public static boolean equals(CharSequence a,CharSequence b){return a==b||(a!=null&&b!=null&&a.toString().contentEquals(b));}
}'''


def run_host(files, host, compiled=False):
    with tempfile.TemporaryDirectory(prefix='en-slide-') as tmp:
        root = Path(tmp)
        for name, text in files.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
        cp = os.pathsep.join((str(ROOT/'build/classes'), str(Path(os.environ['ANDROID_SDK_ROOT'])/'platforms/android-35/android.jar')))
        command = ['javac', '--release', '11', '-d', tmp]
        if compiled:
            command += ['-cp', cp]
        subprocess.run(command + list(map(str, root.rglob('*.java'))), check=True)
        result = subprocess.run(['java', '-cp', os.pathsep.join((tmp, cp)) if compiled else tmp, host], capture_output=True, text=True)
        if result.returncode:
            raise AssertionError(result.stderr)
        print(result.stdout.strip())


class EnglishGestureTest(unittest.TestCase):
    def test_all_variants_num_and_chooser_metadata(self):
        for variant in ('build', 'build/dvorak', 'build/preview/qwerty', 'build/preview/dvorak'):
            res = ROOT/variant/'source/app/src/main/res/xml'
            for name in ('rows_boo_next_nav', 'rows_boo_next_language', 'rows_boo_ru_language',
                         'rows_boo_qwerty_language', 'rows_boo_dvorak_language'):
                keys = ET.parse(res/f'{name}.xml').getroot().findall('.//Key')
                en = [k for k in keys if k.get(L+'keySpec') == 'EN|0x-78']
                ru = [k for k in keys if k.get(L+'keySpec') == 'RU|0x-79']
                self.assertEqual(len(en), 1, (variant, name))
                self.assertEqual(en[0].get(L+'moreKeys'), 'Q/D|0x-7b')
                self.assertEqual(len(ru), 1)
                self.assertIsNone(ru[0].get(L+'moreKeys'))
            for name in ('rows_boo_qwerty', 'rows_boo_dvorak', 'rows_boo_ru'):
                self.assertNotIn('0x-7b', (res/f'{name}.xml').read_text())

    def test_native_ownership_slide_release_labels_and_timer(self):
        source = (JAVA/'keyboard/PointerTracker.java').read_text()
        start = source.index('    private local.boo.keyboard.keyboard.internal.BooExtraChoices mBooExtras;')
        end = source.index('    private PointerTracker(final int id)', start)
        native = source[start:end]
        native += method(source, 'private void onUpEventInternal(')
        # Compile and execute the real view label helper, without Android rendering.
        view = (JAVA/'keyboard/KeyboardView.java').read_text()
        native += method(view, 'protected String booExtraText(')
        native += method(view, 'protected void drawBooExtraLabel(')
        harness = r'''
import java.util.*;
import local.boo.keyboard.keyboard.internal.MoreKeySpec;
public class PointerTracker implements Owner {
 static final class Constants { static final int CODE_SPACE=32,CODE_DELETE=-5,NOT_A_CODE=-1; }
 static final class Key {
  int code,x,y,width=10; Key(int c,int x,int y){code=c;this.x=x;this.y=y;}
  int getCode(){return code;} int getX(){return x;} int getY(){return y;}
  int getWidth(){return width;} int getHeight(){return 10;}
  Drawable getIcon(Object icons,int alpha){return null;} Object selectTypeface(KeyDrawParams p){return null;}
  float selectTextSize(KeyDrawParams p){return 24;} int selectTextColor(KeyDrawParams p){return 0;}
  boolean isAlignLabelOffCenter(){return false;} boolean needsAutoXScale(){return false;} boolean needsAutoScale(){return false;}
  boolean isSpacer(){return code==0;} boolean isRepeatable(){return false;}
  MoreKeySpec[] getMoreKeys(){return code==-120?new MoreKeySpec[]{new MoreKeySpec("Q/D|0x-7b",false,Locale.US)}:null;}
 }
 static class Keyboard {
  int mOccupiedWidth=120,mOccupiedHeight=40; boolean chooser; Object mIconsSet;
  ArrayList<Key> getSortedKeys(){return new ArrayList<>(Arrays.asList(new Key(0,0,0),new Key(-120,10,0),
    new Key(-121,20,0),new Key(chooser?'a':-6,30,0),new Key(0,40,0),new Key('7',70,0),new Key(32,70,30)));}
  Key getKey(int code){for(Key k:getSortedKeys())if(k.code==code)return k;return null;}
 }
 enum Align {LEFT,CENTER}
 static class Drawable {}
 static class KeyDrawParams {int mAnimAlpha,mTextShadowColor; float mLabelOffCenterRatio;}
 static class Paint {
  float size=24,scale=1; void setTypeface(Object t){} void setTextSize(float s){size=s;}
  float getTextSize(){return size;} void setTextAlign(Align a){} void setTextScaleX(float s){scale=s;}
  void setColor(int c){} void setShadowLayer(float a,float b,float c,int d){} void clearShadowLayer(){}
 }
 static class TypefaceUtils {
  static float getReferenceCharHeight(Paint p){return p.size;} static float getReferenceCharWidth(Paint p){return p.size*.6f;}
  static float getStringWidth(String s,Paint p){return s.length()*p.size*.6f;}
 }
 static class Canvas {float drawnWidth; void drawText(String s,int a,int b,float x,float y,Paint p){drawnWidth=TypefaceUtils.getStringWidth(s,p)*p.scale;}}
 static final float MAX_LABEL_RATIO=.9f; float mKeyTextShadowRadius;
 Keyboard getKeyboard(){return mKeyboard;} void blendAlpha(Paint p,int alpha){}
 static class Proxy {
  ArrayList<Runnable> timers=new ArrayList<>(); int preview;
  void removeCallbacks(Runnable r){timers.remove(r);}
  void postDelayed(Runnable r,long delay){check(delay==500);timers.add(r);}
  void onBooExtraChoicesChanged(){} void onBooExtraKeyPressed(Key k,int c){preview=c;}
  void cancelKeyTimersOf(Object p){}
 }
 static class Detector {int getTouchX(int x){return x;} int getTouchY(int y){return y;}}
 static class Dual {void clear(){}}
 static class Listener {void onUpWithDeletePointerActive(){} void onUpWithSpacePointerActive(){} void onReleaseKey(int c,boolean b){}}
 static class Panel {int translateX(int x){return x;} int translateY(int y){return y;} void onUpEvent(int x,int y,int p){}}
 static final ArrayList<PointerTracker> sTrackers=new ArrayList<>();
 final Proxy sBooHoldHandler=new Proxy(),sDrawingProxy=new Proxy(),sTimerProxy=new Proxy();
 final Keyboard mKeyboard=new Keyboard(); final Detector mKeyDetector=new Detector(); final Dual mBooDual=new Dual();
 final Listener sListener=new Listener(); final Panel mMoreKeysPanel=new Panel();
 int mLastX,mLastY,mBooLayerCode,mKeyX,mKeyY,mCurrentRepeatingKeyCode,mPointerId;
 boolean mIsTrackingForActionDisabled,mIsInDraggingFinger,mIsInSlidingKeyInput,mCursorMoved,split=true;
 Key mCurrentKey; Runnable mBooHoldTimer; ArrayList<Integer> commits=new ArrayList<>(),releases=new ArrayList<>();
 PointerTracker(){sTrackers.add(this);}
 Object getContext(){return this;}
 boolean isBooPanel(){return split;} boolean isBooLayerPointer(){return false;}
 void setReleasedKeyGraphics(Key k,boolean b){} void clearBooHeldHalf(){} void resetKeySelectionByDraggingFinger(){}
 boolean isShowingMoreKeysPanel(){return false;} void dismissMoreKeysPanel(){} void callListenerOnFinishSlidingInput(){}
 void callListenerOnCodeInput(Key k,int code,int x,int y,boolean repeat){commits.add(code);check(mBooExtras==null);}
 void callListenerOnRelease(Key k,int c,boolean b){releases.add(c);}
 void detectAndSendKey(Key k,int x,int y){if(k!=null)commits.add(k.code);}
 void down(){mIsTrackingForActionDisabled=false;mCurrentKey=mKeyboard.getKey(-120);beginBooExtras(mCurrentKey);}
 void cancel(){mIsTrackingForActionDisabled=true;clearBooExtras();}
 static void check(boolean b){if(!b)throw new AssertionError();}
 public static void main(String[] args){
  MoreKeySpec spec=new MoreKeySpec("Q/D|0x-7b",false,Locale.US);check(spec.mCode==-123&&spec.mOutputText==null);
  for(boolean chooser:new boolean[]{false,true})for(int end:new int[]{15,25,-1,35,75}) {
   PointerTracker p=new PointerTracker();p.mKeyboard.chooser=chooser;p.down();check(p.mBooExtras!=null);
   check(!p.mBooExtras.revealed());p.moveBooExtras(25,5);check(p.mBooExtras.code()==-123);
   check(p.sDrawingProxy.preview==-123);p.onUpEventInternal(end,5);
   check(p.commits.equals(end==25?Arrays.asList(-123):end==15?Arrays.asList(-120):Collections.emptyList()));
   check(p.releases.equals(Arrays.asList(-120)));check(p.sBooHoldHandler.timers.isEmpty());
  }
  PointerTracker p=new PointerTracker();p.down();Runnable stale=p.mBooExtraTimer;
  check(!p.mBooExtras.revealed());stale.run();check(p.mBooExtras.revealed());
  check(booExtraLabel(p.mKeyboard.getKey(-120))[0]==-120);
  check(booExtraLabel(p.mKeyboard.getKey(-121))[0]==-123);
  p.cancel();stale.run();p.onUpEventInternal(25,5);check(p.commits.isEmpty());
  p.down();stale.run();check(!p.mBooExtras.revealed());p.onUpEventInternal(25,5);check(p.commits.equals(Arrays.asList(-123)));
  p=new PointerTracker();p.split=false;p.down();check(p.mBooExtras==null);
  p=new PointerTracker();p.down();PointerTracker other=new PointerTracker();other.down();
  p.moveBooExtras(25,5);p.onUpEventInternal(25,5);check(other.mBooExtras!=null&&other.commits.isEmpty());
  other.onUpEventInternal(15,5);check(other.commits.equals(Arrays.asList(-120)));
  check(p.booExtraText(-120).equals("EN"));check(p.booExtraText(-123).equals("Dvorak"));
  local.boo.keyboard.BooLayouts.dvorak=true;check(p.booExtraText(-123).equals("QWERTY"));
  check(p.booExtraText('ё').equals("ё"));check(p.booExtraText(0x1f642).codePointAt(0)==0x1f642);
  for(boolean dvorak:new boolean[]{false,true})for(int width:new int[]{24,36,48}) {
   local.boo.keyboard.BooLayouts.dvorak=dvorak;Key covered=p.mKeyboard.getKey(-121);covered.width=width;
   Canvas canvas=new Canvas();Paint paint=new Paint();p.drawBooExtraLabel(covered,-123,canvas,paint,new KeyDrawParams());
   check(canvas.drawnWidth<=width*MAX_LABEL_RATIO+.001f);check(paint.scale==1);
  }
  System.out.println("PASS: native EN specs, immediate slide/tap/back/cancel UP, base release, owner isolation, 500ms timer/stale cancellation and negative-action/Unicode labels.");
 }
'''
        run_host({'PointerTracker.java': harness+native+'}\ninterface Owner {boolean isInExtraChoices();}',
                  'android/text/TextUtils.java': TEXT_UTILS,
                  'local/boo/keyboard/BooLayouts.java': 'package local.boo.keyboard; public class BooLayouts {public static boolean dvorak; public static boolean isDvorak(Object c){return dvorak;}}'}, 'PointerTracker', True)

    def test_native_toggle_persistence_refresh_and_failure(self):
        source = (JAVA/'latin/LatinIME.java').read_text()
        event = method(source, 'public void onEvent(')
        self.assertLess(event.index('BooKeys.ENGLISH_LAYOUT'), event.index('BooKeys.ENGLISH\n'))
        switcher = (JAVA/'keyboard/KeyboardSwitcher.java').read_text()
        gate = switcher[switcher.index('        final boolean preserveBooLanguageLayer ='):switcher.index('        final KeyboardLayoutSet.Builder builder =')]
        rebound = switcher[switcher.index('            mState.setBooSplit(split);'):switcher.index('            mKeyboardTextsSet.setLocale(')]
        files = dict(STUBS)
        files['android/view/inputmethod/InputConnection.java'] = 'package android.view.inputmethod; public interface InputConnection {void finishComposingText();}'
        manager = files['local/boo/keyboard/latin/RichInputMethodManager.java']
        files['local/boo/keyboard/latin/RichInputMethodManager.java'] = manager.replace(
            'public static int inits;', 'public static Runnable hook; public static int inits;').replace(
            'refreshes++;', 'refreshes++;if(hook!=null)hook.run();').replace(
            'current=s;return true;', 'current=s;if(hook!=null)hook.run();return true;')
        files['local/boo/keyboard/BooLayouts.java'] = (ROOT/'BooLayouts.java').read_text()
        files['ToggleHost.java'] = '''import android.content.Context;
import local.boo.keyboard.BooLayouts;
import local.boo.keyboard.latin.*;
import local.boo.keyboard.compat.PreferenceManagerCompat;
public class ToggleHost extends Context {
 boolean mBooSelectingLanguage; int finishes;
 String rendered="";
 local.boo.keyboard.keyboard.internal.KeyboardState mState=new local.boo.keyboard.keyboard.internal.KeyboardState(
  (local.boo.keyboard.keyboard.internal.KeyboardState.SwitchActions)java.lang.reflect.Proxy.newProxyInstance(
   ToggleHost.class.getClassLoader(),new Class[]{local.boo.keyboard.keyboard.internal.KeyboardState.SwitchActions.class},
   (proxy,method,params)->{if(method.getName().startsWith("set"))rendered=(BooLayouts.isDvorak(this)?"D:":"Q:")+method.getName();
    return method.getReturnType()==boolean.class?false:null;}),()->0L);
 static class View {int cancels;void cancelAllOngoingEvents(){cancels++;}}
 View mKeyboardView=new View();
 local.boo.keyboard.keyboard.internal.BooShiftState caseState() throws Exception {
  java.lang.reflect.Field field=mState.getClass().getDeclaredField("mBooCase");field.setAccessible(true);
  return (local.boo.keyboard.keyboard.internal.BooShiftState)field.get(mState);
 }
 RichInputMethodManager mRichImm=RichInputMethodManager.INSTANCE;
 android.view.inputmethod.InputConnection getCurrentInputConnection(){return ()->finishes++;}
 static void check(boolean b){if(!b)throw new AssertionError();}
''' + method(source, 'private void toggleBooEnglishLayout(') + '''
 void reload(){check(mBooSelectingLanguage);boolean explicitBooLanguageSelection=mBooSelectingLanguage;
 boolean split=true;int currentAutoCapsState=0,currentRecapitalizeState=0;
''' + gate + rebound + '''
 }
 public static void main(String[] args) throws Exception { 
  ToggleHost h=new ToggleHost();RichInputMethodManager m=h.mRichImm;
  RichInputMethodManager.hook=()->check(h.mBooSelectingLanguage);
  for(String language:new String[]{"boo_next","boo_ru"}) {
   m.current=new Subtype(language);PreferenceManagerCompat.english="qwerty";
   h.toggleBooEnglishLayout();check(BooLayouts.isDvorak(h));check(m.current.layout.equals("boo_next"));check(!h.mBooSelectingLanguage);
   int refresh=RichInputMethodManager.refreshes;h.toggleBooEnglishLayout();
   check(!BooLayouts.isDvorak(h));check(RichInputMethodManager.refreshes==refresh+1);
   check(!h.mBooSelectingLanguage);
  }
  int refresh=RichInputMethodManager.refreshes;
  PreferenceManagerCompat.fail=true;h.toggleBooEnglishLayout();
  check(!BooLayouts.isDvorak(h));check(RichInputMethodManager.refreshes==refresh);check(!h.mBooSelectingLanguage);
  PreferenceManagerCompat.fail=false;m.current=new Subtype("qwerty");int finishes=h.finishes;
  h.toggleBooEnglishLayout();check(h.finishes==finishes);check(!BooLayouts.isDvorak(h));
  for(String language:new String[]{"boo_next","boo_ru"})for(int owners=0;owners<3;owners++)for(boolean caps:new boolean[]{false,true})for(boolean spaceFirst:new boolean[]{false,true}) {
   ToggleHost held=new ToggleHost();m.current=new Subtype(language);PreferenceManagerCompat.english="qwerty";
   held.mState.setBooSplit(true);held.mState.onLoadKeyboard(0,0);
   local.boo.keyboard.keyboard.internal.BooShiftState casing=held.caseState();
   int shift=local.boo.keyboard.keyboard.internal.BooShiftState.contactCode(true,3);
   casing.press(shift,0,caps,false);casing.release(shift,1,false);int caseBefore=casing.mode(false);
   int num=local.boo.keyboard.keyboard.internal.BooLayerHolds.contactCode(-117,0);
   int space=local.boo.keyboard.keyboard.internal.BooLayerHolds.contactCode(-119,1);
   // From alphabet, either NUM or held Space opens NUM. Space pressed ON NUM
   // instead opens ordinary alphabet (no EN action), so it is not this gesture.
   held.mState.onPressKey(owners==0?num:space,true,0,0);
   if(owners==2){
    held.mState.reloadBooLanguageLayer(0,0); // prior explicit EN left Space owning chooser
    held.mState.onPressKey(num,false,0,0); // other thumb opens NUM without releasing Space
   }
   check(held.mState.canPreserveBooLanguageLayer());check(held.mState.isBooLanguageChooserVisible()==(owners==2));
   held.mState.onPressKey(-120,false,0,0); // actual EN DOWN chords NUM/Space, never text
   RichInputMethodManager.hook=held::reload;
   for(boolean expectedDvorak:new boolean[]{true,false}) {
    held.toggleBooEnglishLayout();check(BooLayouts.isDvorak(held)==expectedDvorak);
    check(held.mState.isBooLanguageChooserVisible());check(held.mState.canPreserveBooLanguageLayer());
    check(held.mKeyboardView.cancels==0);check(casing.mode(false)==caseBefore);
    check(held.rendered.startsWith(expectedDvorak?"D:":"Q:"));
    check(held.rendered.endsWith(caps?"setAlphabetShiftLockedKeyboard":"setAlphabetManualShiftedKeyboard"));
    held.mState.onReleaseKey(-120,false,0,0);
   }
   if(owners==2){
    held.mState.onReleaseKey(spaceFirst?space:num,false,0,0);
    check(held.mState.isBooLanguageChooserVisible());check(held.mState.canPreserveBooLanguageLayer());
   }
   held.mState.onReleaseKey(owners==0?num:owners==1?space:spaceFirst?num:space,false,0,0);
   check(!held.mState.isBooLanguageChooserVisible());check(!held.mState.canPreserveBooLanguageLayer());
   check(held.rendered.startsWith("Q:setAlphabet"));check(casing.mode(false)==caseBefore);check(held.mKeyboardView.cancels==0);
  }
  System.out.println("PASS: native toggle English/Russian Q→D→Q, failed save/stock guard; actual preservation gate and KeyboardState/BooLayerHolds retain NUM/Space chooser and case, rebind new arrangement, release both orders without resurrecting NUM or cancelling other owner.");
 }
}'''
        files['android/os/SystemClock.java'] = 'package android.os; public class SystemClock {public static long uptimeMillis(){return 0;}}'
        run_host(files, 'ToggleHost', True)


if __name__ == '__main__':
    unittest.main()
