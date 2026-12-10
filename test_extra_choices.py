# SPDX-License-Identifier: Apache-2.0
"""Host-only policy + real prepared native extras/down/up/queue/timer regressions."""
from pathlib import Path
import os
import subprocess
import tempfile
import unittest
from test_held_space import input_methods, method

ROOT = Path(__file__).parent
JAVA = ROOT/'build/source/app/src/main/java/rkr/simplekeyboard/inputmethod/keyboard'


class ExtraChoicesTest(unittest.TestCase):
    def test_policy(self):
        with tempfile.TemporaryDirectory(prefix='extra-policy-') as tmp:
            subprocess.run(['javac', '--release', '11', '-d', tmp,
                            str(ROOT/'BooExtraChoices.java'), str(ROOT/'BooExtraChoicesTest.java')], check=True)
            result = subprocess.run(['java', '-cp', tmp, 'BooExtraChoicesTest'], capture_output=True, text=True)
            self.assertEqual(0, result.returncode, result.stderr)
            print(result.stdout.strip())
            source=(ROOT/'BooExtraChoices.java').read_text()
            old_order='''Comparator.comparingInt((Cell cell)->(cell.x>origin.x)==left ? 0 : 1)
                .thenComparingInt(cell->Math.abs(cell.x-origin.x))'''
            for mutant in (source.replace(old_order, 'Comparator.comparingInt((Cell cell)->Math.abs(cell.x-origin.x))'),
                           source.replace('LABEL_DELAY_MS = 500', 'LABEL_DELAY_MS = 300')):
                self.assertNotEqual(source,mutant)
                path=Path(tmp)/'BooExtraChoices.java';path.write_text(mutant)
                subprocess.run(['javac','--release','11','-d',tmp,str(path),str(ROOT/'BooExtraChoicesTest.java')],check=True)
                result=subprocess.run(['java','-cp',tmp,'BooExtraChoicesTest'],capture_output=True,text=True)
                self.assertNotEqual(0,result.returncode,'old placement/delay mutation unexpectedly passed')

    def test_generated_layout_targets_and_native_codes(self):
        sdk=Path(os.environ['ANDROID_SDK_ROOT'])/'platforms/android-35/android.jar'
        cp=os.pathsep.join((str(ROOT/'build/classes'),str(sdk)))
        with tempfile.TemporaryDirectory(prefix='extra-layout-') as tmp:
            subprocess.run(['javac','--release','11','-cp',cp,'-d',tmp,
                            str(ROOT/'test-support/android/text/TextUtils.java'),
                            str(ROOT/'BooExtraLayoutTest.java')],check=True)
            result=subprocess.run(['java','-cp',os.pathsep.join((tmp,cp)),'BooExtraLayoutTest',
                                   str(ROOT/'build/source/app/src/main/res/xml')],capture_output=True,text=True)
            self.assertEqual(0,result.returncode,result.stderr)
            print(result.stdout.strip())

    def test_prepared_native_owners_timers_case_and_queue(self):
        source = (JAVA/'PointerTracker.java').read_text()
        signatures = ('private boolean isSameBooLetter(',
            'private boolean callListenerOnPressAndCheckKeyboardLayoutChange(',
            'private Key onDownKey(', 'private Key onMoveToNewKey(', 'private Key onMoveKey(',
            'private void processDraggingFingerInToNewKey(',
            'private void onDownEventInternal(', 'private void onUpEvent(',
            'public void onPhantomUpEvent(', 'private void onUpEventInternal(',
            'public void cancelTrackingForAction()', 'private void cancelBooHold(',
            'private boolean isMajorEnoughMoveToBeOnNewKey(', 'private void detectAndSendKey(')
        native = input_methods(source, signatures)
        start = source.index('    private local.boo.keyboard.keyboard.internal.BooExtraChoices mBooExtras;')
        end = source.index('    private PointerTracker(final int id)', start)
        native += '\n' + source[start:end]
        fixture = (ROOT/'test-support/ShiftPointerHarness.java.in').read_text()
        fixture = fixture[:fixture.index('    // Ordinary-letter fixture:')]
        fixture = fixture.replace('ShiftPointerHarness', 'PointerTracker')
        fixture = fixture.replace('    private final Context sListener;', '''    private static final ArrayList<PointerTracker> sTrackers=new ArrayList<>();
    private final Proxy sDrawingProxy=new Proxy();
    private final Context sListener;''')
        fixture = fixture.replace('context.pointers.add(this);', 'context.pointers.add(this); sTrackers.add(this);')
        fixture = fixture.replace('int auto;', "int auto; int leftCode='е',rightCode='ж';")
        fixture = fixture.replace('int getCode() { return code; }', '''int getCode() { return code; }
        boolean isSpacer() { return code==0; }
        MoreKeySpec[] getMoreKeys() {
            String extra=code=='е'?"ё":code=='Е'?"Ё":code=='ж'?"э":code=='Ж'?"Э":
                    code=='i'?"ı":code=='I'?"İ":code=='g'?"ğ":code=='G'?"Ğ":
                    code=='s'?"ş":code=='S'?"Ş":code=='c'?"ç":code=='C'?"Ç":
                    code=='o'?"ö":code=='O'?"Ö":code=='u'?"ü":code=='U'?"Ü":
                    code=='y'||code=='Y'?"?":null;
            return extra==null?null:new MoreKeySpec[]{new MoreKeySpec(extra,false,java.util.Locale.ROOT)};
        }''')
        fixture = fixture.replace('void removeCallbacks(Runnable r) {} void cancelKeyTimersOf(Object p) {}', '''final ArrayList<Runnable> pending=new ArrayList<>(); int draws;
        final java.util.HashMap<Runnable,Long> due=new java.util.HashMap<>(); long now;
        void postDelayed(Runnable r,long delay) { if(delay!=500)throw new AssertionError();pending.add(r);due.put(r,now+delay); }
        void removeCallbacks(Runnable r) { pending.remove(r);due.remove(r); } void cancelKeyTimersOf(Object p) {}
        int previewCode; Key preview;
        void onBooExtraKeyPressed(Key key,int code) { preview=key;previewCode=code; }
        void onBooExtraChoicesChanged() { draws++; }
        void advanceTo(long time) { now=time;for(Runnable r:new ArrayList<>(pending))if(due.get(r)<=now){removeCallbacks(r);r.run();} }
        void fire() { for(Runnable r:new ArrayList<>(pending)){removeCallbacks(r);r.run();} }''')
        fixture = fixture.replace('boolean alwaysAllowsKeySelectionByDraggingFinger()',
            'int getTouchX(int x) { return x; } int getTouchY(int y) { return y; }\n        boolean alwaysAllowsKeySelectionByDraggingFinger()')
        fixture = fixture.replace('private static final class Keyboard {', '''private static final class Keyboard {
        int mOccupiedWidth=120,mOccupiedHeight=40;
        Key getKey(int code) { return null; } // no footer in this minimal character fixture
        ArrayList<Key> getSortedKeys() {
            ArrayList<Key> keys=new ArrayList<>();
            for(int x:new int[]{0,10,20,70,80,90,100,110}) keys.add(new Key('a',x));
            keys.add(new Key(0,30)); // ordinary blank slot: cancel, not a candidate
            keys.add(new Key(-5,40)); // actual control: cancel, not a candidate
            keys.add(new Key(0,50)); // 20px center split spacer: retain selection
            return keys;
        }''')
        fixture = fixture.replace('int getWidth() { return 10; }', 'int getWidth() { return x==50?20:10; }')
        fixture = fixture.replace('int code=x;', "int code=x<60?sListener.leftCode:sListener.rightCode; x=x/10*10;")
        fixture = fixture.replace('private void down(int code) { sPointerTrackerQueue.add(this); onDownEventInternal(code,0); }',
            'private void downAt(int x) { sPointerTrackerQueue.add(this); onDownEventInternal(x,5); }')
        tests = r'''
    static void done(PointerTracker p,int x) { p.onUpEvent(x,5,200); }
    static void eq(String a,String b) { if(!a.equals(b))throw new AssertionError(a+" != "+b); }
    static void yes(boolean b) { if(!b)throw new AssertionError(); }
    public static void main(String[] args) {
        for(boolean reverse:new boolean[]{false,true}) {
            Context c=new Context(); PointerTracker a=new PointerTracker(c),b=new PointerTracker(c);
            a.downAt(15); b.downAt(75);
            a.moveBooExtras(25,5); b.moveBooExtras(85,5);
            yes(a.isInExtraChoices() && b.isInExtraChoices());
            // Fast selection before either timer; each physical UP commits only its owner.
            if(reverse) { done(b,85);eq("э",c.text.toString());done(a,25);eq("эё",c.text.toString()); }
            else { done(a,25);eq("ё",c.text.toString());done(b,85);eq("ёэ",c.text.toString()); }
            yes(a.sBooHoldHandler.pending.isEmpty() && b.sBooHoldHandler.pending.isEmpty());
        }
        for(boolean reverse:new boolean[]{false,true}) {
            Context digits=new Context();digits.leftCode='7';digits.rightCode='8';
            PointerTracker left=new PointerTracker(digits),right=new PointerTracker(digits);
            left.downAt(15);right.downAt(75);yes(left.mBooExtras==null&&right.mBooExtras==null);
            if(reverse){done(right,75);eq("8",digits.text.toString());done(left,15);eq("87",digits.text.toString());}
            else {done(left,15);eq("7",digits.text.toString());done(right,75);eq("78",digits.text.toString());}
            yes(!left.mBooThumbOwner&&!right.mBooThumbOwner);
        }
        Context c=new Context();c.shift(false,false);PointerTracker a=new PointerTracker(c),b=new PointerTracker(c);
        a.downAt(15);b.downAt(75); // One-shot case is captured independently at DOWN.
        yes(a.mCurrentKey.getCode()=='Е' && b.mCurrentKey.getCode()=='ж');
        a.sBooHoldHandler.fire();b.sBooHoldHandler.fire();
        yes(a.mBooExtras.revealed() && b.mBooExtras.revealed());
        // Rendering finds the current lowercase Key by geometry, not object/case identity.
        int[] label=booExtraLabel(new Key('e',10));yes(label[0]=='Е' && label[1]==1);
        a.moveBooExtras(25,5);done(b,75);yes(a.isInExtraChoices());done(a,25);eq("жЁ",c.text.toString());
        c=new Context();a=new PointerTracker(c);b=new PointerTracker(c);
        a.downAt(15);Runnable stale=a.mBooExtraTimer;
        // Queue ordering/modifier flushes must not phantom-commit another extra owner.
        b.mCurrentKey=new Key('a',70);c.queue.add(b);
        c.queue.releaseAllPointersOlderThan(b,100);yes(a.isInExtraChoices());eq("",c.text.toString());
        c.queue.releaseAllNonModifiersExcept(b,100);yes(a.isInExtraChoices());
        c.queue.releaseAllPointersExcept(b,100);yes(a.isInExtraChoices());
        c.queue.remove(b);
        a.cancelTrackingForAction();int draws=a.sDrawingProxy.draws;
        stale.run();yes(a.mBooExtras==null && a.sDrawingProxy.draws==draws);
        done(a,25);eq("",c.text.toString());yes(a.sBooHoldHandler.pending.isEmpty());
        a.downAt(15);stale.run();yes(!a.mBooExtras.revealed());
        a.sBooHoldHandler.fire();yes(a.mBooExtras.revealed());
        done(a,15);eq("е",c.text.toString()); // stationary long hold stays main
        a.downAt(15);a.moveBooExtras(25,5);done(a,-1);eq("е",c.text.toString());
        yes(booExtraLabel(new Key('e',10))==null);
        a.downAt(15);a.onPhantomUpEvent(300);done(a,25);eq("е",c.text.toString());
        // Reveal replaces the owner's character half, never the opposite half/controls.
        a.downAt(15);yes(a.mBooExtraPreviewKey==a.mCurrentKey);
        yes(booExtraLabel(new Key('a',30))==null);
        a.sBooHoldHandler.fire();
        yes(booExtraLabel(new Key('a',30))[0]==-1);
        yes(booExtraLabel(new Key('a',70))==null);
        yes(booExtraLabel(new Key(-116,30))==null);
        a.moveBooExtras(25,5);yes(a.sDrawingProxy.previewCode=='ё');
        yes(a.sDrawingProxy.preview.getX()==20);
        a.moveBooExtras(15,5);yes(a.sDrawingProxy.previewCode=='е');
        a.moveBooExtras(25,5);yes(a.sDrawingProxy.previewCode=='ё');
        a.moveBooExtras(-1,5);yes(a.mBooExtraPreviewKey==null);
        a.moveBooExtras(25,5);yes(a.sDrawingProxy.previewCode=='ё');
        done(a,25);yes(a.mBooExtraPreviewKey==null);eq("её",c.text.toString());
        c=new Context(0x4000);a=new PointerTracker(c);a.downAt(15);a.moveBooExtras(25,5);done(a,25);
        eq("Ё",c.text.toString());
        for(int origin:new int[]{'y'}) {
            c=new Context(0x4000);c.leftCode=origin;a=new PointerTracker(c);b=new PointerTracker(c);
            a.downAt(15);b.downAt(75);if(b.mCurrentKey.getCode()!='ж')throw new AssertionError("pending caps after "+(char)origin+": "+(char)b.mCurrentKey.getCode());
            a.moveBooExtras(25,5);done(a,25);
            c.auto=0x4000;c.state.onUpdateShiftState(c.auto,-1); // fresh sentence/editor report
            PointerTracker next=new PointerTracker(c);next.downAt(75);
            if(next.mCurrentKey.getCode()!='Ж') throw new AssertionError("fresh caps after "+(char)origin+": "+(char)next.mCurrentKey.getCode()); // fresh auto-cap re-arms after punctuation choice
            done(b,75);done(next,75);eq("?жЖ",c.text.toString());
        }
        c=new Context(0x4000);a=new PointerTracker(c);a.downAt(15);done(a,-1);
        b=new PointerTracker(c);b.downAt(75);yes(b.mCurrentKey.getCode()=='ж');done(b,75);
        eq("ж",c.text.toString()); // cancellation must not refund claimed first-letter case
        // Actual UP endpoint, not just prior MOVE, decides unmapped cancellation.
        for(int end:new int[]{35,45,95}) {
            c=new Context();a=new PointerTracker(c);b=new PointerTracker(c);
            a.downAt(15);b.downAt(75);a.moveBooExtras(25,5);
            done(a,end);eq("",c.text.toString());yes(a.mBooExtraPreviewKey==null);
            done(b,85);eq("э",c.text.toString()); // other contact is not cancelled
        }
        c=new Context();a=new PointerTracker(c);a.downAt(15);a.moveBooExtras(25,5);
        a.moveBooExtras(35,5);yes(a.mBooExtras.code()==-1);yes(a.mBooExtraPreviewKey==null);
        a.sBooHoldHandler.fire();yes(booExtraLabel(new Key('a',0))[1]==0);
        done(a,55);eq("",c.text.toString()); // split cannot revive a cancelled selection
        a.downAt(15);a.moveBooExtras(25,5);done(a,55);eq("ё",c.text.toString()); // split tolerance
        a.downAt(15);a.moveBooExtras(25,5);done(a,30);eq("ёё",c.text.toString()); // blank edge tolerance
        for(int plain:new int[]{39,',','.'}) {
            c=new Context();c.leftCode=plain;a=new PointerTracker(c);a.downAt(15);
            yes(a.mBooExtras==null);done(a,15);eq(""+(char)plain,c.text.toString());
        }
        // v41 Turkish choices use existing native ownership/case/UP paths.
        String lower="gscoui", choices="ğşçöüı", upperChoices="ĞŞÇÖÜİ";
        for(int index=0;index<lower.length();index++) for(boolean upper:new boolean[]{false,true}) {
            c=new Context(upper?0x4000:0);c.leftCode=lower.charAt(index);a=new PointerTracker(c);
            a.downAt(15);yes(a.mBooExtras!=null);a.sBooHoldHandler.fire();
            int choice=upper?upperChoices.charAt(index):choices.charAt(index);
            a.moveBooExtras(25,5);yes(a.sDrawingProxy.previewCode==choice);
            // A later global case refresh must not replace this DOWN owner's choice.
            c.auto=upper?0:0x4000;c.state.onUpdateShiftState(c.auto,-1);
            done(a,25);eq(""+(char)choice,c.text.toString());
        }
        for(boolean reverse:new boolean[]{false,true}) {
            c=new Context();c.leftCode='i';c.rightCode='g';a=new PointerTracker(c);b=new PointerTracker(c);
            a.downAt(15);b.downAt(75);a.moveBooExtras(25,5);b.moveBooExtras(85,5);
            if(reverse){done(b,85);eq("ğ",c.text.toString());yes(a.isInExtraChoices());done(a,25);eq("ğı",c.text.toString());}
            else {done(a,25);eq("ı",c.text.toString());yes(b.isInExtraChoices());done(b,85);eq("ığ",c.text.toString());}
        }
        // v42: mirrored inward choices commit on own UP before any labels appear.
        for(boolean reverse:new boolean[]{false,true}) {
            c=new Context();c.leftCode='u';c.rightCode='g';a=new PointerTracker(c);b=new PointerTracker(c);
            a.downAt(15);b.downAt(95);a.moveBooExtras(25,5);b.moveBooExtras(85,5);
            yes(a.mBooExtras.code()=='ü' && b.mBooExtras.code()=='ğ');
            yes(!a.mBooExtras.revealed() && !b.mBooExtras.revealed());eq("",c.text.toString());
            if(reverse){done(b,85);eq("ğ",c.text.toString());yes(a.isInExtraChoices());done(a,25);eq("ğü",c.text.toString());}
            else {done(a,25);eq("ü",c.text.toString());yes(b.isInExtraChoices());done(b,85);eq("üğ",c.text.toString());}
            yes(a.sBooHoldHandler.pending.isEmpty() && b.sBooHoldHandler.pending.isEmpty());
        }
        // Controlled host clocks check scheduling, not Android frame-time precision.
        c=new Context();c.leftCode='u';c.rightCode='g';a=new PointerTracker(c);b=new PointerTracker(c);
        a.downAt(15);b.downAt(95);a.moveBooExtras(25,5);b.moveBooExtras(85,5);
        for(long time:new long[]{300,499}) {
            a.sBooHoldHandler.advanceTo(time);b.sBooHoldHandler.advanceTo(time);
            yes(!a.mBooExtras.revealed() && !b.mBooExtras.revealed());eq("",c.text.toString());
            yes(a.mBooExtras.code()=='ü' && b.mBooExtras.code()=='ğ');
        }
        a.sBooHoldHandler.advanceTo(500);yes(a.mBooExtras.revealed() && !b.mBooExtras.revealed());
        done(a,25);eq("ü",c.text.toString());yes(b.isInExtraChoices());
        b.sBooHoldHandler.advanceTo(500);yes(b.mBooExtras.revealed());done(b,85);eq("üğ",c.text.toString());
        // Both normal English base cases survive the newly added i choice.
        for(boolean upper:new boolean[]{false,true}) {
            c=new Context(upper?0x4000:0);c.leftCode='i';a=new PointerTracker(c);a.downAt(15);
            done(a,15);eq(upper?"I":"i",c.text.toString());
        }
        c=new Context();c.split=false;a=new PointerTracker(c);a.downAt(15);
        yes(a.mBooExtras==null);done(a,15);eq("е",c.text.toString());
        System.out.println("PASS: prepared native fast/held/cancelled/reused extras, independent timers/queue, case capture and current-cell labels; stock path unchanged.");
    }
}
'''
        fixture += native + tests
        sdk = Path(os.environ['ANDROID_SDK_ROOT'])/'platforms/android-35/android.jar'
        cp = os.pathsep.join((str(ROOT/'build/classes'), str(sdk)))
        with tempfile.TemporaryDirectory(prefix='extra-native-') as tmp:
            path=Path(tmp)/'PointerTracker.java';path.write_text(fixture)
            subprocess.run(['javac','--release','11','-cp',cp,'-d',tmp,
                            str(ROOT/'test-support/android/text/TextUtils.java'),str(path)],check=True)
            result=subprocess.run(['java','-cp',os.pathsep.join((tmp,cp)),'PointerTracker'],capture_output=True,text=True)
            self.assertEqual(0,result.returncode,result.stderr)
            print(result.stdout.strip())
            # Without split-owner queue exemption, NAV digits commit on the OTHER owner's UP.
            mutant=fixture.replace('mBooExtras != null || mBooThumbOwner', 'mBooExtras != null')
            self.assertNotEqual(mutant,fixture)
            path.write_text(mutant)
            subprocess.run(['javac','--release','11','-cp',cp,'-d',tmp,
                            str(ROOT/'test-support/android/text/TextUtils.java'),str(path)],check=True)
            result=subprocess.run(['java','-cp',os.pathsep.join((tmp,cp)),'PointerTracker'],capture_output=True,text=True)
            self.assertNotEqual(0,result.returncode,'cross-owner queue mutation unexpectedly passed')
            # Behavioural negative control: removed owner guard revives a cancelled timer.
            mutant=fixture.replace('if (mBooExtras != owner || mIsTrackingForActionDisabled) return;', '')
            self.assertNotEqual(mutant,fixture)
            path.write_text(mutant)
            subprocess.run(['javac','--release','11','-cp',cp,'-d',tmp,
                            str(ROOT/'test-support/android/text/TextUtils.java'),str(path)],check=True)
            result=subprocess.run(['java','-cp',os.pathsep.join((tmp,cp)),'PointerTracker'],capture_output=True,text=True)
            self.assertNotEqual(0,result.returncode,'stale timer guard mutation unexpectedly passed')
            # The original native commit-only reset must reproduce the Y -> ? failure.
            state=(JAVA/'internal/KeyboardState.java').read_text()
            release_reset='''        if (mBooSplit && Character.isLetter(code) && !withSliding) {
            mBooCase.letterCommitted();
            showBooCase(autoCapsFlags);
        }'''
            self.assertIn(release_reset,state)
            state_path=Path(tmp)/'KeyboardState.java'
            state_path.write_text(state.replace(release_reset,''))
            path.write_text(fixture)
            subprocess.run(['javac','--release','11','-cp',cp,'-d',tmp,
                            str(state_path),str(path)],check=True)
            result=subprocess.run(['java','-cp',os.pathsep.join((tmp,cp)),'PointerTracker'],capture_output=True,text=True)
            self.assertNotEqual(0,result.returncode,'punctuation claim-reset mutation unexpectedly passed')
            self.assertIn('fresh caps after y',result.stderr)

    def test_native_wiring(self):
        source=(JAVA/'PointerTracker.java').read_text()
        move=method(source,'private void onMoveEvent(')
        self.assertLess(move.index('moveBooExtras(x, y)'),move.index('onMoveEventInternal(x, y'))
        self.assertIn('if (mBooExtras != null) return;',method(source,'private void startLongPressTimer('))
        self.assertIn('clearBooExtras();',method(source,'public void cancelTrackingForAction()'))
        view=(JAVA/'MainKeyboardView.java').read_text()
        self.assertIn('onBooExtraChoicesChanged() { invalidateAllKeys(); }',view)
        self.assertIn('PointerTracker.booExtraLabel(key)',view)
        self.assertIn('finally { paint.set(saved); }',view)
        self.assertIn('mBooSymbolLabels.align(getKeyboard(), key, extra[0],',view)
        self.assertIn('drawBooExtraLabel(key, extra[0], canvas, paint, params);',view)
        base=(JAVA/'KeyboardView.java').read_text()
        original=method(base,'protected void onDrawKeyTopVisuals(')
        block=original[original.index('        final int keyWidth ='):original.index('        // Draw hint label.')]
        block=block.replace('final String label = key.getLabel();',
                            'final String label = booExtraText(code);')
        block=block.replace('if (key.needsAutoXScale()) {',
                            'if (key.needsAutoXScale() || code == -123) {')
        self.assertIn(block,method(base,'protected void drawBooExtraLabel('))
        labels=(ROOT/'BooSymbolLabels.java').read_text()
        self.assertIn('align(key, key.getCode(), key.getLabel(), canvas, params);',labels)
        self.assertIn('if (matches(keyboard, key, code)) align(key, code, label, canvas, params);',labels)


if __name__=='__main__':
    unittest.main()
