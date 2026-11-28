// SPDX-License-Identifier: Apache-2.0
import local.boo.keyboard.keyboard.internal.BooShiftState;
import local.boo.keyboard.keyboard.internal.BooDualRole;
import local.boo.keyboard.keyboard.internal.BooLayerHolds;
import local.boo.keyboard.keyboard.internal.KeyboardState;
import local.boo.keyboard.event.Event;

/** Host tests against the same policy and real KeyboardState classes shipped in the APK. */
public final class ShiftPolicyTest implements KeyboardState.SwitchActions {
    private String mode;
    private long now;
    private boolean doubleTap;
    private KeyboardState state;
    public void setAlphabetKeyboard() { mode="alpha"; }
    public void setAlphabetManualShiftedKeyboard() { mode="shift"; }
    public void setAlphabetAutomaticShiftedKeyboard() { mode="auto"; }
    public void setAlphabetShiftLockedKeyboard() { mode="caps"; }
    public void setSymbolsKeyboard() { mode="symbols"; }
    public void setSymbolsShiftedKeyboard() { mode="num"; }
    public void requestUpdatingShiftState(int caps,int recap) { state.onUpdateShiftState(caps,recap); }
    public void startDoubleTapShiftKeyTimer() { doubleTap=true; }
    public boolean isInDoubleTapShiftKeyTimeout() { return doubleTap; }
    public void cancelDoubleTapShiftKeyTimer() { doubleTap=false; }
    private static void yes(boolean v) { if(!v) throw new AssertionError(); }
    private static void eq(int want,int got) { if(want!=got) throw new AssertionError(want+" != "+got); }
    private void expect(String want) { if(!want.equals(mode)) throw new AssertionError(want+" != "+mode); }
    private static int left(int id) { return BooShiftState.contactCode(true,id); }
    private static int right(int id) { return BooShiftState.contactCode(false,id); }
    private void reset(int auto) {
        state=new KeyboardState(this,()->now); state.setBooSplit(true); state.onLoadKeyboard(auto,-1);
    }
    private void down(int code) { now++; state.onPressKey(code,false,0,-1); }
    private void up(int code) { now++; state.onReleaseKey(code,false,0,-1); }
    private void tap(int code) {
        down(code); state.onEvent(Event.createSoftwareKeypressEvent(code>0?code:-1,code>0?0:code,false),0,-1); up(code);
    }
    private void leftTap() { down(left(0)); up(left(0)); }
    private static void policy() {
        for(int id=0;id<=31;id++) {
            yes(BooShiftState.isShiftCode(left(id))); yes(BooShiftState.isShiftCode(right(id)));
            yes(left(id)!=right(id)); yes(!BooLayerHolds.isLayerCode(left(id)));
            yes(!BooLayerHolds.isLayerCode(right(id)));
        }
        yes(!BooShiftState.isShiftCode(-2199)); yes(!BooShiftState.isShiftCode(-2264));
        BooShiftState c=new BooShiftState();
        c.press(left(0),0,false,false); yes(c.release(left(0),199,false)); eq(1,c.mode(false));
        c.letterPressed(false); eq(0,c.mode(false)); eq(0,c.mode(true));
        c.letterPressed(false); eq(0,c.mode(true)); // stale editor auto-caps cannot leak into overlap
        c.letterCommitted(); eq(0,c.mode(false)); eq(2,c.mode(true));
        c.clear(); eq(2,c.mode(true)); c.letterPressed(false); eq(0,c.mode(true));
        c.letterPressed(false); eq(0,c.mode(true)); // automatic-only, no tapped one-shot
        c.letterCommitted(); eq(2,c.mode(true));
        c.clear(); c.letterPressed(true); eq(2,c.mode(true)); // every-character editor, not one-shot
        c.clear(); eq(2,c.mode(true));
        c.press(left(0),300,false,false); yes(!c.release(left(0),500,false)); eq(0,c.mode(false));
        c.press(left(0),600,false,false); yes(!c.release(left(0),601,true)); eq(0,c.mode(false));
        yes(!c.release(left(0),602,false));
        for(boolean first:new boolean[]{true,false}) {
            c.clear(); c.press(left(0),0,false,false); c.press(right(1),1,true,false);
            c.letterCommitted(); eq(1,c.mode(false));
            yes(!c.release(first?left(0):right(1),2,false)); eq(1,c.mode(false));
            yes(!c.release(first?right(1):left(0),3,false)); eq(0,c.mode(false));
        }
        c.press(right(0),0,true,false); yes(!c.release(right(0),1,false)); eq(0,c.mode(false));
        c.press(left(0),0,false,true); yes(c.release(left(0),1,false)); eq(0,c.mode(true));
        c.letterCommitted(); eq(2,c.mode(true));
        c.clear(); c.press(left(0),0,false,false); c.otherKey(); c.release(left(0),1,false); eq(0,c.mode(false));
        c.press(left(0),0,false,false); c.clear(); yes(!c.release(left(0),1,false)); eq(0,c.mode(false));
    }
    private static void arbitration() {
        BooDualRole d=new BooDualRole();
        d.begin(-5,100,300); yes(d.pending()); eq(BooShiftState.RIGHT_HOLD,d.holdCode());
        yes(!d.promote(399,false)); yes(d.promote(400,false)); yes(d.held());
        yes(!d.claimDeleteSwipe(true,100,10)); yes(!d.claimCursor(true,100,10));
        d.clear(); d.begin(-5,0,300); yes(d.promote(1,true)); yes(d.held());
        yes(!d.claimDeleteSwipe(true,-100,10));
        d.clear(); d.begin(-5,0,300);
        yes(!d.claimDeleteSwipe(false,-10,10)); yes(!d.claimDeleteSwipe(true,-9,10));
        yes(d.claimDeleteSwipe(true,-10,10)); yes(d.deleteSwipe());
        yes(!d.promote(999,false)); yes(!d.promote(999,true)); // swipe is never stolen by Shift
        yes(!d.claimDeleteSwipe(true,100,10)); // reversal does not re-claim or emit a tap
        d.clear(); yes(!d.active()); yes(!d.promote(999,true));
        for(int code:new int[]{10,32}) { d.begin(code,0,300); yes(!d.claimDeleteSwipe(true,-100,10)); d.clear(); }
    }
    private void integration() {
        reset(0); expect("alpha"); leftTap(); expect("shift");
        // The first letter DOWN consumes one-shot. Punctuation/digits retain exact resources.
        for(int code:new int[]{',','.','?','1',' ',-5}) { tap(code); expect("shift"); }
        tap('A'); expect("alpha");
        leftTap(); expect("shift"); leftTap(); expect("caps");
        tap('Б'); expect("caps"); tap('1'); expect("caps"); leftTap(); expect("alpha");
        reset(0); down(left(0)); tap('A'); expect("shift"); up(left(0)); expect("alpha");
        reset(0); down(right(0)); tap('Б'); expect("shift"); up(right(0)); expect("alpha");
        // Older pending keys can commit during a newer Shift contact: no accidental one-shot.
        for(int code:new int[]{'A',','}) {
            reset(0); down(code); down(left(0));
            state.onEvent(Event.createSoftwareKeypressEvent(code,0,false),0,-1);
            up(left(0)); expect("alpha"); up(code);
        }
        // Repeated promoted Backspace holds never latch one-shot or Caps.
        down(right(0)); up(right(0)); down(right(0)); up(right(0)); expect("alpha"); yes(!doubleTap);
        for(boolean first:new boolean[]{true,false}) {
            reset(0); down(left(0)); down(right(1)); tap('A');
            up(first?left(0):right(1)); expect("shift"); up(first?right(1):left(0)); expect("alpha");
        }
        for(int role:new int[]{-116,-117,-118,-119}) {
            String layer=role==-116||role==-118?"symbols":"num";
            int token=BooLayerHolds.contactCode(role,2);
            reset(0); down(right(0)); down(token); expect(layer); up(right(0)); expect(layer);
            now+=200; up(token); expect("alpha"); // no stale base-Shift resurrection
            reset(0); down(right(0)); down(token); now+=200; up(token); expect("shift"); up(right(0)); expect("alpha");
            reset(0); leftTap(); leftTap(); expect("caps"); down(token); tap('_'); now+=200; up(token); expect("caps");
            leftTap(); expect("alpha");
        }
        // Latched auxiliary panels never change when right Shift starts/releases there.
        for(int role:new int[]{-116,-117}) {
            reset(0); down(role); up(role); expect(role==-116?"symbols":"num");
            down(right(0)); up(right(0)); expect(role==-116?"symbols":"num");
        }
        // Alphabet-return holds use live case, never resurrect a consumed one-shot.
        for(int role:new int[]{-116,-117,-118,-119}) {
            int dedicated=role==-116||role==-118?-116:-117;
            String source=dedicated==-116?"symbols":"num";
            reset(0); leftTap(); tap(dedicated); expect(source);
            down(role); expect("shift"); tap('A'); expect("alpha");
            up(role); expect(source); down(role); expect("alpha"); now+=200; up(role); expect(source);
            reset(0); leftTap(); leftTap(); tap(dedicated); expect(source);
            down(role); expect("caps"); tap('Б'); expect("caps"); now+=200; up(role); expect(source);
            tap(dedicated); expect("caps"); // Caps remains when a later left ABC tap latches letters.
            for(boolean shiftFirst:new boolean[]{true,false}) {
                reset(0); tap(dedicated); expect(source); down(right(0)); expect(source);
                down(role); expect("shift"); tap('A'); expect("shift");
                up(shiftFirst?right(0):role); expect(shiftFirst?"alpha":source);
                up(shiftFirst?role:right(0)); expect(source);
                tap(dedicated); expect("alpha"); // No stale held-Shift snapshot on the next alphabet visit.
            }
        }
        reset(0x4000); expect("auto");
        now++; state.onPressKey(left(0),true,0x4000,-1); now++; state.onReleaseKey(left(0),false,0x4000,-1); expect("alpha");
        state.onUpdateShiftState(0x4000,-1); expect("alpha"); tap('a'); expect("alpha");
        state.onUpdateShiftState(0x4000,-1); expect("auto");
        reset(0); down(right(0)); state.abandonMomentarySymbols(); up(right(0)); expect("alpha");
        down(left(0)); state.onLoadKeyboard(0,-1); up(left(0)); expect("alpha"); yes(!doubleTap);
        down(right(0)); state.onResetKeyboardStateToAlphabet(0,-1); up(right(0)); expect("alpha");
        // Legacy code path remains native and does not interpret per-contact split codes.
        state.setBooSplit(false); state.onLoadKeyboard(0,-1); tap(-1); expect("shift");
        state.onLoadKeyboard(0,-1);
        tap(local.boo.keyboard.latin.common.Constants.CODE_SWITCH_ALPHA_SYMBOL); expect("symbols");
        tap(local.boo.keyboard.latin.common.Constants.CODE_SWITCH_ALPHA_SYMBOL); expect("alpha");
    }
    public static void main(String[] args) {
        policy(); arbitration(); new ShiftPolicyTest().integration();
        System.out.println("PASS: mirrored Shift contacts, exact tap/hold threshold, Caps, automatic lowercase, letters-only one-shot, nested layer/live-case restoration, lifecycle and delete-swipe arbitration.");
    }
}
