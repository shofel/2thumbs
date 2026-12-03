# SPDX-License-Identifier: Apache-2.0
"""Host checks of prepared dimming methods; not Android pixel/device validation."""
from pathlib import Path
import unittest
from test_held_space import method
from test_thumb_contacts import run_java

ROOT = Path(__file__).parent
JAVA = ROOT/'build/source/app/src/main/java/rkr/simplekeyboard/inputmethod/keyboard'


class HeldHalfTest(unittest.TestCase):
    def test_down_half_hold_promotion_and_owner_local_cleanup(self):
        source = (JAVA/'PointerTracker.java').read_text()
        methods = '\n'.join(method(source, signature) for signature in (
            'private void captureBooDownHalf(', 'private void clearBooHeldHalf()',
            'public static void clearBooHeldHalves()', 'public static int booKeyAlpha(',
            'private void promoteBooHold(', 'private void cancelBooHold()',
        ))
        fixture = r'''
import java.util.*;
import local.boo.keyboard.keyboard.internal.BooDualRole;
public class PointerTracker {
    static class Key {
        final int x,y,w,h; boolean spacer;
        Key(int x,int y,int w,int h){this.x=x;this.y=y;this.w=w;this.h=h;}
        int getX(){return x;}int getY(){return y;}int getWidth(){return w;}int getHeight(){return h;}
        boolean isSpacer(){return spacer;}
    }
    static class Keyboard { int mOccupiedWidth=1000; }
    static class Detector { int offset; int getTouchX(int x){return x+offset;} }
    static class Handler { void removeCallbacks(Object o){} }
    static class Timer { void cancelKeyTimersOf(PointerTracker p){} }
    static class Drawing {
        int redraws;
        void onBooHeldHalfChanged(){redraws++;}
    }
    static class Listener {
        int presses,releases;
        void onPressKey(int code,int repeat,boolean single){presses++;}
        void onReleaseKey(int code,boolean sliding){releases++;}
    }
    static final List<PointerTracker> sTrackers=new ArrayList<>();
    static final Drawing sDrawingProxy=new Drawing();
    static final Handler sBooHoldHandler=new Handler();
    static final Timer sTimerProxy=new Timer();
    static final Listener sListener=new Listener();
    final Object mBooHoldTimer=new Object();
    final BooDualRole mBooDual=new BooDualRole();
    final Keyboard mKeyboard=new Keyboard();
    final Detector mKeyDetector=new Detector();
    int mBooLayerCode;
    boolean mIsTrackingForActionDisabled,mKeyboardLayoutHasBeenChanged,mBooDownRight;
    int mBooDownX,mBooDownY,mBooDownWidth,mBooDownHeight;
    int booContactCode(int code){return code-1000;}
    static int getActivePointerTrackerCount(){return sTrackers.size();}
    ACTUAL
    static void alpha(Key k,int expected,String why){
        int actual=booKeyAlpha(k,1000);
        if(actual!=expected)throw new AssertionError(why+": expected "+expected+", got "+actual);
    }
    public static void main(String[] args){
        Key left=new Key(100,0,90,90),right=new Key(800,0,90,90);
        Key leftControl=new Key(200,300,90,90),rightControl=new Key(600,300,90,90);
        PointerTracker l=new PointerTracker(),r=new PointerTracker();
        sTrackers.add(l);sTrackers.add(r);
        l.captureBooDownHalf(leftControl,230);r.captureBooDownHalf(rightControl,630);
        r.mBooDual.begin(32,100,500);
        alpha(left,255,"ordinary/pending left");alpha(right,255,"pending is not held");
        r.promoteBooHold(599,false);
        alpha(right,255,"timer before deadline");
        if(sDrawingProxy.redraws!=0)throw new AssertionError("pending redrew");
        r.promoteBooHold(600,false);
        alpha(right,72,"promoted Space dims its own right half");alpha(left,255,"other half stays bright");
        alpha(new Key(600,300,90,90),255,"replacement held control stays bright");
        if(sDrawingProxy.redraws!=1||sListener.presses!=1)throw new AssertionError("promotion hook");
        r.promoteBooHold(800,true);
        if(sDrawingProxy.redraws!=1)throw new AssertionError("duplicate promotion");
        if(!r.mBooDual.claimCursor(true,60,20))throw new AssertionError("held Space cursor fixture");
        alpha(right,72,"held Space remains dim during cursor movement");
        l.mBooLayerCode=-117;
        alpha(left,72,"dedicated left hold");alpha(right,72,"both halves");
        alpha(leftControl,255,"left control bright");alpha(rightControl,255,"right control bright");
        l.mKeyboard.mOccupiedWidth=200; // A layer rebind must not recompute the DOWN half.
        alpha(left,72,"DOWN half survives keyboard rebinding");
        l.cancelBooHold();
        alpha(left,255,"left cancelled");alpha(right,72,"cancellation must not clear other owner");
        int redraws=sDrawingProxy.redraws;
        l.cancelBooHold();
        if(sDrawingProxy.redraws!=redraws)throw new AssertionError("duplicate cancellation redraw");
        r.clearBooHeldHalf(); // Physical release clears visuals before release callbacks.
        alpha(right,255,"release snapshot cleared even before layer code clears");
        r.cancelBooHold();
        alpha(right,255,"late cancelled release stays clear");
        // Corrected DOWN X, not the role code, current pointer X or later geometry.
        r.mKeyDetector.offset=-200;r.captureBooDownHalf(leftControl,600);
        r.mBooDual.begin(10,100,500);r.promoteBooHold(101,true);
        alpha(left,72,"corrected DOWN half beats role");alpha(right,255,"opposite half unchanged");
        r.mIsTrackingForActionDisabled=true;
        alpha(left,255,"disabled owner cannot dim");
        r.mIsTrackingForActionDisabled=false;
        clearBooHeldHalves();
        alpha(left,255,"lifecycle clears static trackers outside active queue");
        r.cancelBooHold();
        r.mKeyDetector.offset=0;
        for(int role:new int[]{32,-5}){
            r.captureBooDownHalf(rightControl,630);r.mBooDual.begin(role,100,500);
            boolean claimed=role==32?r.mBooDual.claimCursor(true,60,20):r.mBooDual.claimDeleteSwipe(true,60,20);
            if(!claimed)throw new AssertionError("swipe fixture");
            r.promoteBooHold(900,true);
            alpha(right,255,"unheld cursor/delete swipe must not dim");r.cancelBooHold();
        }
        for(boolean rightFirst:new boolean[]{false,true}){
            l.mKeyboard.mOccupiedWidth=1000;l.captureBooDownHalf(leftControl,230);l.mBooLayerCode=-117;
            r.captureBooDownHalf(rightControl,630);r.mBooDual.begin(32,100,500);r.promoteBooHold(101,true);
            PointerTracker first=rightFirst?r:l,second=rightFirst?l:r;
            first.cancelBooHold();first.promoteBooHold(1000,false); // stale timer cannot reactivate cancelled hold
            alpha(rightFirst?right:left,255,"released owner, both orders");
            alpha(rightFirst?left:right,72,"remaining owner, both orders");
            first.clearBooHeldHalf(); // late cleanup/UP cannot clear second owner
            alpha(rightFirst?left:right,72,"late owner-local cleanup");second.cancelBooHold();
        }
        r.captureBooDownHalf(null,600);r.mBooLayerCode=-117;
        alpha(left,255,"missing key rectangle cannot dim");
        Key spacer=new Key(0,0,10,10);spacer.spacer=true;
        if(booKeyAlpha(null,1000)!=255||booKeyAlpha(left,0)!=255||booKeyAlpha(spacer,1000)!=255)
            throw new AssertionError("null/invalid/spacer guard");
        System.out.println("PASS: prepared DOWN-half/promotion, both owners, bright controls, release/cancel/lifecycle.");
    }
}
'''.replace('ACTUAL', methods)
        policies = [ROOT/name for name in ('BooDualRole.java', 'BooLayerHolds.java', 'BooShiftState.java')]
        run_java('PointerTracker', fixture, policies)

    def test_whole_key_compositing_and_canvas_isolation(self):
        source = (JAVA/'KeyboardView.java').read_text()
        actual = method(source, 'private void onDrawKey(')
        fixture = r'''
import java.util.*;
public class HeldDrawHarness {
    static class Canvas {
        int x,y,alpha=255,layers;final List<int[]> stack=new ArrayList<>();
        int save(){int count=stack.size();stack.add(new int[]{x,y,alpha});return count;}
        int saveLayerAlpha(Object bounds,int a){if(bounds!=null)throw new AssertionError("clipped key shadow");
            int count=save();alpha=a;layers++;return count;}
        void restoreToCount(int count){while(stack.size()>count){int[] s=stack.remove(stack.size()-1);x=s[0];y=s[1];alpha=s[2];}}
        void translate(int dx,int dy){x+=dx;y+=dy;}
    }
    static class Paint { int alpha=233; }
    static class Drawable {}
    static class KeyVisualAttributes {}
    static class KeyDrawParams {
        int mAnimAlpha;
        KeyDrawParams mayCloneAndUpdateParams(int h,KeyVisualAttributes attr){return this;}
    }
    static class Constants { static class Color {static final int ALPHA_OPAQUE=255;} }
    static class Key {
        int getX(){return 100;}int getY(){return 200;}int getHeight(){return 90;}
        KeyVisualAttributes getVisualAttributes(){return new KeyVisualAttributes();}
        boolean isSpacer(){return false;}
        Drawable selectBackgroundDrawable(Drawable a,Drawable b,Drawable c){return a;}
    }
    final Drawable mKeyBackground=new Drawable(),mFunctionalKeyBackground=new Drawable(),mSpacebarBackground=new Drawable();
    final KeyDrawParams mKeyDrawParams=new KeyDrawParams();
    int alpha=72,backgroundAlpha,topAlpha;boolean failTop;
    int getPaddingLeft(){return 3;}int getPaddingTop(){return 4;}
    int getBooKeyAlpha(Key key){return alpha;}
    void onDrawKeyBackground(Key key,Canvas canvas,Drawable d){backgroundAlpha=canvas.alpha;}
    void onDrawKeyTopVisuals(Key key,Canvas canvas,Paint paint,KeyDrawParams params){
        topAlpha=canvas.alpha;
        if(params.mAnimAlpha!=255||paint.alpha!=233)throw new AssertionError("shared paint/params mutated");
        if(failTop)throw new IllegalStateException("early drawing failure");
        return; // Mirrors the custom thumb/extra-label early returns.
    }
    ACTUAL
    public static void main(String[] args){
        HeldDrawHarness h=new HeldDrawHarness();Canvas canvas=new Canvas();Paint paint=new Paint();Key key=new Key();
        h.onDrawKey(key,canvas,paint);
        if(h.backgroundAlpha!=72||h.topAlpha!=72||canvas.layers!=1)throw new AssertionError("not whole-key alpha");
        if(canvas.x!=0||canvas.y!=0||canvas.alpha!=255||!canvas.stack.isEmpty())throw new AssertionError("leaked drawing state");
        h.alpha=255;h.onDrawKey(key,canvas,paint);
        if(h.backgroundAlpha!=255||h.topAlpha!=255||canvas.layers!=1)throw new AssertionError("stock key altered");
        h.alpha=72;h.failTop=true;
        try{h.onDrawKey(key,canvas,paint);throw new AssertionError("failure not exercised");}catch(IllegalStateException expected){}
        if(canvas.x!=0||canvas.y!=0||canvas.alpha!=255||!canvas.stack.isEmpty())throw new AssertionError("exception leaked canvas");
        h.alpha=255;h.failTop=false;h.onDrawKey(key,canvas,paint);
        if(h.topAlpha!=255||paint.alpha!=233)throw new AssertionError("next key inherited dimming");
        System.out.println("PASS: actual whole-key draw wraps background/custom visuals, restores canvas, leaves stock opaque.");
    }
}
'''.replace('ACTUAL', actual)
        run_java('HeldDrawHarness', fixture)

    def test_main_view_preserves_stock_and_missing_keyboard(self):
        source = (JAVA/'MainKeyboardView.java').read_text()
        actual = method(source, 'protected int getBooKeyAlpha(')
        actual += '\n' + method(source, 'private static boolean booSplitKeyboard(').replace(
            'local.boo.keyboard.BooLayouts.isSplitLayout', 'isSplitLayout')
        fixture = r'''
public class HeldMainHarness {
    static class Key {}
    static class Subtype {
        final String layout;Subtype(String s){layout=s;}
        String getKeyboardLayoutSet(){return layout;}
    }
    static class Id { Subtype mSubtype; }
    static class Keyboard { Id mId=new Id();int mOccupiedWidth=1000; }
    static class PointerTracker {
        static int queries;
        static int booKeyAlpha(Key key,int width){queries++;if(width!=1000)throw new AssertionError();return 72;}
    }
    Keyboard keyboard;
    Keyboard getKeyboard(){return keyboard;}
    static boolean isSplitLayout(String layout){return layout.equals("boo_next")||layout.equals("boo_ru");}
    ACTUAL
    public static void main(String[] args){
        HeldMainHarness h=new HeldMainHarness();Key key=new Key();
        if(h.getBooKeyAlpha(key)!=255)throw new AssertionError("missing keyboard");
        h.keyboard=new Keyboard();
        if(h.getBooKeyAlpha(key)!=255)throw new AssertionError("missing subtype");
        h.keyboard.mId.mSubtype=new Subtype("qwerty");
        if(h.getBooKeyAlpha(key)!=255||PointerTracker.queries!=0)throw new AssertionError("stock queried held mask");
        h.keyboard.mId.mSubtype=new Subtype("boo_next");
        if(h.getBooKeyAlpha(key)!=72)throw new AssertionError("English split did not dim");
        h.keyboard.mId.mSubtype=new Subtype("boo_ru");
        if(h.getBooKeyAlpha(key)!=72||PointerTracker.queries!=2)throw new AssertionError("Russian split did not dim");
        System.out.println("PASS: actual MainKeyboardView lookup bypasses stock/missing keyboards and dims both split languages.");
    }
}
'''.replace('ACTUAL', actual)
        run_java('HeldMainHarness', fixture)

    def test_prepared_transition_order_and_full_redraw_contract(self):
        pointer = (JAVA/'PointerTracker.java').read_text()
        down = method(pointer, 'private void onDownEvent(')
        capture = down.index('captureBooDownHalf(key, x);')
        self.assertLess(down.index('other.promoteBooHold('), capture)
        self.assertLess(capture, down.index('releaseAllNonModifiersExcept('))
        self.assertEqual(pointer.count('captureBooDownHalf(key, x);'), 1)
        internal = method(pointer, 'private void onDownEventInternal(')
        self.assertLess(internal.index('mIsTrackingForActionDisabled = false;'), internal.index('onBooHeldHalfChanged();'))
        self.assertLess(internal.index('onBooHeldHalfChanged();'), internal.index('callListenerOnPressAndCheckKeyboardLayoutChange('))
        promotion = method(pointer, 'private void promoteBooHold(')
        self.assertLess(promotion.index('mBooLayerCode ='), promotion.index('onBooHeldHalfChanged();'))
        self.assertLess(promotion.index('onBooHeldHalfChanged();'), promotion.index('sListener.onPressKey('))
        for signature in ('private void onUpEventInternal(', 'public void cancelTrackingForAction()', 'private void cancelBooHold()'):
            body = method(pointer, signature)
            self.assertEqual(body[body.index('{')+1:].lstrip().splitlines()[0], 'clearBooHeldHalf();')
        phantom = method(pointer, 'public void onPhantomUpEvent(')
        self.assertIn('cancelTrackingForAction();', phantom)
        view = (JAVA/'MainKeyboardView.java').read_text()
        self.assertIn('invalidateAllKeys();', method(view, 'public void onBooHeldHalfChanged()'))
        self.assertIn('booSplitKeyboard(keyboard)', method(view, 'protected int getBooKeyAlpha('))
        cancel = method(view, 'public void cancelAllOngoingEvents()')
        self.assertLess(cancel.index('clearBooHeldHalves();'), cancel.index('cancelAndClearPointerTrackers();'))
        for signature in ('public void closing()', 'public void onHideWindow()', 'protected void onDetachedFromWindow()'):
            self.assertIn('cancelAllOngoingEvents();', method(view, signature))
        self.assertIn('return 255;', method((JAVA/'KeyboardView.java').read_text(), 'protected int getBooKeyAlpha('))


if __name__ == '__main__':
    unittest.main()
