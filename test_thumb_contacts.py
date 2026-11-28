# SPDX-License-Identifier: Apache-2.0
"""Compile actual prepared admission/routing methods against simulated Android events."""
from pathlib import Path
import subprocess
import tempfile
import unittest
from test_held_space import method

ROOT = Path(__file__).parent
JAVA = ROOT/'build/source/app/src/main/java/rkr/simplekeyboard/inputmethod/keyboard'


def run_java(name, source, extra=()):
    with tempfile.TemporaryDirectory(prefix='thumb-native-') as tmp:
        path = Path(tmp)/(name+'.java')
        path.write_text(source)
        subprocess.run(['javac', '--release', '11', '-d', tmp, str(path), *map(str, extra)], check=True)
        result = subprocess.run(['java', '-cp', tmp, name], text=True, capture_output=True)
        if result.returncode:
            raise AssertionError(result.stderr)
        print(result.stdout.strip())


class ThumbContactsTest(unittest.TestCase):
    def test_prepared_event_admission_and_touchpad_partition(self):
        view = (JAVA/'MainKeyboardView.java').read_text()
        start = view.index('    private final local.boo.keyboard.keyboard.internal.BooThumbContacts mBooContacts')
        end = view.index('    private boolean processBooTouchEvent(', start)
        actual = view[start:end].replace('@Override', '').replace(
            'local.boo.keyboard.BooLayouts.isSplitLayout', 'isSplitLayout')
        actual += method(view, 'private boolean processBooTouchEvent(')
        actual += method(view, 'private boolean dispatchBooThumbEvent(')
        pad = (ROOT/'BooTouchpad.java').read_text()
        pad_methods = '\n'.join(method(pad, signature) for signature in (
            'public int ownedPointerId()', 'public void cancelTouch()', 'public boolean onTouch('))
        source = r'''
import java.util.*;
public class ThumbHarness {
    static class MotionEvent {
        static final int ACTION_DOWN=0,ACTION_UP=1,ACTION_MOVE=2,ACTION_CANCEL=3,
                ACTION_POINTER_DOWN=5,ACTION_POINTER_UP=6;
        int action,index; int[] ids,xs,ys; boolean recycled;
        MotionEvent(int a,int i,int[] ids,int[] xs,int[] ys){action=a;index=i;this.ids=ids;this.xs=xs;this.ys=ys;}
        int getActionMasked(){return action;} int getActionIndex(){return index;}
        int getPointerId(int i){return ids[i];} int getPointerCount(){return ids.length;}
        int findPointerIndex(int id){for(int i=0;i<ids.length;i++)if(ids[i]==id)return i;return -1;}
        float getX(){return getX(0);} float getY(){return getY(0);}
        float getX(int i){return xs[i];} float getY(int i){return ys[i];}
        void recycle(){if(recycled)throw new AssertionError();recycled=true;}
        static final int ACTION_POINTER_INDEX_SHIFT=8;
        static class PointerProperties { int id; }
        static class PointerCoords { float x,y; }
        void getPointerProperties(int i,PointerProperties p){p.id=ids[i];}
        void getPointerCoords(int i,PointerCoords c){c.x=xs[i];c.y=ys[i];}
        long getDownTime(){return 17;}long getEventTime(){return 23;}
        int getMetaState(){return 4;}int getButtonState(){return 8;}
        float getXPrecision(){return 1;}float getYPrecision(){return 2;}
        int getDeviceId(){return 3;}int getEdgeFlags(){return 5;}int getSource(){return 7;}int getFlags(){return 9;}
        static MotionEvent obtain(long down,long time,int action,int n,PointerProperties[] p,PointerCoords[] c,
                int meta,int buttons,float xp,float yp,int device,int edges,int source,int flags){
            if(down!=17||time!=23||meta!=4||buttons!=8||xp!=1||yp!=2||device!=3||edges!=5||source!=7||flags!=9)
                throw new AssertionError("metadata lost");
            int[] ids=new int[n],xs=new int[n],ys=new int[n];
            for(int i=0;i<n;i++){ids[i]=p[i].id;xs[i]=(int)c[i].x;ys[i]=(int)c[i].y;}
            return new MotionEvent(action&255,action>>8,ids,xs,ys);
        }
    }
    static class Constants { static final int NOT_A_COORDINATE=-1; }
    interface Output { void code(int code); }
    static class Drag {
        boolean active;int moves;
        void cancel(){active=false;}boolean isActive(){return active;}
        void begin(float x,float y,float sx,float sy){active=true;}
        void move(float x,float y,Output o){moves++;o.code(123);}
    }
    static class Bounds { boolean contains(float x,float y){return x>=5&&x<15&&y>=20&&y<40;} }
    static class KeyboardActionListener { int codes;void onCodeInput(int c,int x,int y,boolean repeat){codes++;} }
    static class Pad {
        boolean owned;int pointer=-1;Drag drag=new Drag();Bounds bounds=new Bounds();float stepX=12,stepY=28;
        PAD_METHODS
    }
    static class Subtype { String name="split";String getKeyboardLayoutSet(){return name;} }
    static class Id { Subtype mSubtype=new Subtype(); }
    static class Keyboard { Id mId=new Id();int mOccupiedWidth=120; }
    static class Detector { int getTouchX(int x){return x-5;} }
    static class PointerTracker { static int getActivePointerTrackerCount(){return 0;} }
    Pad mBooTouchpad=new Pad();Detector mKeyDetector=new Detector();
    KeyboardActionListener mKeyboardActionListener=new KeyboardActionListener();
    Keyboard keyboard=new Keyboard();boolean split=true;int cancels;ArrayList<MotionEvent> nativeEvents=new ArrayList<>();
    Keyboard getKeyboard(){return keyboard;} static boolean isSplitLayout(String s){return s.equals("split");}
    boolean isShowingMoreKeysPanel(){return false;}void invalidate(){}
    void cancelAllOngoingEvents(){mBooContacts.reset();mBooTouchCancelled=true;mBooTouchpad.cancelTouch();cancels++;}
    boolean processBooNativeTouchEvent(MotionEvent e){nativeEvents.add(e);return true;}
    ACTUAL
    static void yes(boolean b){if(!b)throw new AssertionError();}
    void event(int a,int index,int... values){
        int n=values.length/3;int[] ids=new int[n],xs=new int[n],ys=new int[n];
        for(int i=0;i<n;i++){ids[i]=values[i*3];xs[i]=values[i*3+1]+5;ys[i]=values[i*3+2];}
        onTouchEvent(new MotionEvent(a,index,ids,xs,ys));
    }
    MotionEvent last(){return nativeEvents.get(nativeEvents.size()-1);}
    static void eq(int a,int b){if(a!=b)throw new AssertionError(a+" != "+b);}
    public static void main(String[] args){
        ThumbHarness h=new ThumbHarness();h.event(0,0,0,15,5);eq(1,h.mBooContacts.mask());
        h.event(5,1,0,15,5,1,25,5);eq(1,h.nativeEvents.size()); // ignored before any native side effect
        h.event(2,0,0,15,5,1,75,5);eq(1,h.last().ids.length);eq(0,h.last().ids[0]); // no crossing promotion
        h.event(6,0,0,15,5,1,75,5);eq(1,h.last().action);eq(0,h.mBooContacts.mask());
        int n=h.nativeEvents.size();h.event(2,0,1,75,5);eq(n,h.nativeEvents.size());
        h.event(5,1,1,75,5,31,75,5);eq(0,h.last().action);eq(31,h.last().ids[0]); // bit31 + only ignored old contact
        h.event(6,1,1,75,5,31,75,5);eq(0,h.mBooContacts.mask());
        h.event(1,0,1,75,5);eq(0,h.mBooContacts.mask());
        h.event(0,0,0,15,5);eq(0,h.cancels); // normal fresh DOWN must preserve double-tap timers
        h.event(5,1,0,15,5,1,25,25);eq(1,h.mBooContacts.mask()); // footer cannot bypass admission
        h.event(3,0,0,15,5,1,25,25);eq(3,h.last().action);eq(0,h.mBooContacts.mask());
        n=h.nativeEvents.size();h.event(5,1,1,25,25,2,75,5);eq(n,h.nativeEvents.size()); // cancelled stream quarantined
        h.event(0,0,2,75,5);eq(4,h.mBooContacts.mask());
        h.cancelAllOngoingEvents();h.event(2,0,2,75,5);eq(0,h.mBooContacts.mask());
        h.event(0,0,0,59,5);h.event(5,1,0,59,5,1,60,5);eq(3,h.mBooContacts.mask()); // padded midpoint
        for(boolean reverse:new boolean[]{false,true}){
            h=new ThumbHarness();h.event(0,0,0,15,5);h.event(5,1,0,15,5,1,75,5);eq(3,h.mBooContacts.mask());
            h.event(6,reverse?1:0,0,15,5,1,75,5);eq(reverse?1:2,h.mBooContacts.mask());
            h.event(1,0,reverse?0:1,reverse?15:75,5);eq(0,h.mBooContacts.mask());
        }
        h=new ThumbHarness();h.event(0,0,0,15,5);h.event(5,1,0,15,5,1,25,5);h.event(6,0,0,15,5,1,25,5);
        h.event(3,0,1,25,5);eq(0,h.mBooContacts.mask());yes(h.mBooTouchCancelled); // zero-admitted CANCEL
        for(boolean padFirst:new boolean[]{false,true}){
            h=new ThumbHarness();
            if(padFirst){h.event(0,0,0,5,25);h.event(5,1,0,5,25,1,75,5);}
            else {h.event(0,0,1,75,5);h.event(5,1,1,75,5,0,5,25);}
            eq(0,h.mBooTouchpad.ownedPointerId());eq(1,h.last().ids.length);eq(1,h.last().ids[0]);
            h.event(2,0,0,25,25,1,85,5);yes(h.mBooTouchpad.drag.isActive());yes(h.mBooTouchpad.drag.moves>0);
            h.event(6,0,0,25,25,1,85,5);eq(-1,h.mBooTouchpad.ownedPointerId());eq(2,h.last().action);
            h.event(1,0,1,85,5);eq(1,h.last().action);
        }
        h=new ThumbHarness();h.keyboard.mId.mSubtype.name="stock";h.event(0,0,0,15,5);h.event(5,1,0,15,5,1,25,5);eq(2,h.last().ids.length);
        System.out.println("PASS: actual native admission/routing; ignored contacts, both owners/orders, cancellation, padding, bit31, NAV/native partition, stock bypass.");
    }
}
'''.replace('PAD_METHODS', pad_methods).replace('ACTUAL', actual)
        run_java('ThumbHarness', source, (ROOT/'BooThumbContacts.java',))
        # Missing admission must expose the ignored same-half contact to native processing.
        mutant = source.replace('if (down && !mBooContacts.down(id,', 'if (false && down && !mBooContacts.down(id,')
        self.assertNotEqual(source, mutant)
        with self.assertRaises(AssertionError):
            run_java('ThumbHarness', mutant, (ROOT/'BooThumbContacts.java',))

    def test_actual_native_preview_label_before_scaling(self):
        preview = (JAVA/'internal/KeyPreviewView.java').read_text()
        actual = method(preview, 'public void setPreviewVisual(')
        source = r'''
public class PreviewHarness {
    static class KeyboardIconsSet { static final int ICON_UNDEFINED=-1; }
    static class TypedValue { static final int COMPLEX_UNIT_PX=0; }
    static class KeyDrawParams { int mPreviewTextColor=7; }
    static class Key {
        int icon=-1;int getIconId(){return icon;}Object getPreviewIcon(KeyboardIconsSet s){return this;}
        int selectPreviewTextSize(KeyDrawParams p){return 21;}Object selectPreviewTypeface(KeyDrawParams p){return this;}
        String getPreviewLabel(){return "covered";}
    }
    String text,scaled;Object icon;int color,size,background;Object typeface;
    void setCompoundDrawables(Object a,Object b,Object c,Object d){icon=d;}
    void setText(String t){text=t;}void setTextColor(int c){color=c;}void setTextSize(int unit,int s){size=s;}
    void setTypeface(Object t){typeface=t;}void setTextAndScaleX(String t){text=t;scaled=t;}void setColor(int c){background=c;}
    ACTUAL
    public static void main(String[] args){
        PreviewHarness h=new PreviewHarness();Key k=new Key();KeyDrawParams p=new KeyDrawParams();
        h.setPreviewVisual(k,new KeyboardIconsSet(),p,9,"ё");
        if(!"ё".equals(h.text)||!"ё".equals(h.scaled)||h.color!=7||h.size!=21||h.background!=9||h.typeface!=k)
            throw new AssertionError("captured choice/native typography lost");
        k.icon=4;h.setPreviewVisual(k,new KeyboardIconsSet(),p,9,"—");
        if(h.icon!=null||!"—".equals(h.scaled))throw new AssertionError("covered icon replaced choice");
        h.setPreviewVisual(k,new KeyboardIconsSet(),p,9,null);
        if(h.icon!=k||h.text!=null)throw new AssertionError("native icon path changed");
        k.icon=-1;h.setPreviewVisual(k,new KeyboardIconsSet(),p,9,null);
        if(!"covered".equals(h.scaled))throw new AssertionError("native label path changed");
        System.out.println("PASS: actual native popup uses captured label before scaling, with native typography and stock icon/label behavior.");
    }
}
'''.replace('ACTUAL', actual)
        run_java('PreviewHarness', source)
        mutant=source.replace('booLabel != null ? booLabel : key.getPreviewLabel()', 'key.getPreviewLabel()')
        self.assertNotEqual(source,mutant)
        with self.assertRaises(AssertionError):
            run_java('PreviewHarness', mutant)

    def test_lifecycle_and_preview_wiring(self):
        view = (JAVA/'MainKeyboardView.java').read_text()
        cancel = method(view, 'public void cancelAllOngoingEvents()')
        self.assertIn('mBooContacts.reset();', cancel)
        self.assertIn('mBooTouchCancelled = true;', cancel)
        self.assertIn('mBooTouchpad.cancelTouch();', cancel)
        for signature in ('public void closing()', 'public void onHideWindow()', 'protected void onDetachedFromWindow()'):
            self.assertIn('cancelAllOngoingEvents();', method(view, signature))
        keyboard = method(view, 'public void setKeyboard(')
        self.assertIn('booSplitKeyboard(getKeyboard()) != booSplitKeyboard(keyboard)', keyboard)
        preview = method(view, 'private void showKeyPreview(final Key key,')
        self.assertLess(preview.index('isPopupEnabled()'), preview.index('placeAndShowKeyPreview('))
        self.assertIn('backgroundColor, booLabel);', preview)
        choreography = (JAVA/'internal/KeyPreviewChoreographer.java').read_text()
        self.assertIn('backgroundColor, booLabel);', method(choreography, 'private void placeKeyPreview('))
        reuse = method(choreography, 'public KeyPreviewView getKeyPreviewView(')
        self.assertLess(reuse.index('mShowingKeyPreviewViews.remove(key)'), reuse.index('oldTag).cancel()'))
        self.assertIn('((KeyPreviewAnimators)tag).cancel();', method(choreography, 'public void dismissKeyPreview('))


if __name__ == '__main__':
    unittest.main()
