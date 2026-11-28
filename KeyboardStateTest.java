// SPDX-License-Identifier: Apache-2.0
// Run against the built classes plus android.jar; exercised paths need no Android runtime.
import local.boo.keyboard.keyboard.internal.KeyboardState;
import local.boo.keyboard.keyboard.internal.KeySpecParser;
import local.boo.keyboard.event.Event;
import local.boo.keyboard.latin.common.BooKeys;

public class KeyboardStateTest implements KeyboardState.SwitchActions {
    private String mode;
    private KeyboardState state;
    public void setAlphabetKeyboard() { mode="alpha"; }
    public void setAlphabetManualShiftedKeyboard() { mode="shift"; }
    public void setAlphabetAutomaticShiftedKeyboard() { mode="auto"; }
    public void setAlphabetShiftLockedKeyboard() { mode="caps"; }
    public void setSymbolsKeyboard() { mode="symbols"; }
    public void setSymbolsShiftedKeyboard() { mode="nav"; }
    public void requestUpdatingShiftState(int caps,int recap) { state.onUpdateShiftState(caps,recap); }
    public void startDoubleTapShiftKeyTimer() {}
    public boolean isInDoubleTapShiftKeyTimeout() { return false; }
    public void cancelDoubleTapShiftKeyTimer() {}
    private void expect(String wanted) {
        if (!wanted.equals(mode)) throw new AssertionError(wanted+" != "+mode);
    }
    private void tap(int code) {
        state.onPressKey(code,true,0,-1);
        state.onEvent(Event.createSoftwareKeypressEvent(code>0?code:-1,code>0?0:code,false),0,-1);
        state.onReleaseKey(code,false,0,-1);
    }
    private long now;
    private void holdDown() {
        String target="symbols".equals(mode)?"alpha":"symbols";
        state.onPressKey(BooKeys.MOMENTARY_SYMBOLS,true,0,-1); expect(target);
    }
    private void holdUp(boolean cancel) {
        if (!cancel) state.onEvent(Event.createSoftwareKeypressEvent(-1,BooKeys.MOMENTARY_SYMBOLS,false),0,-1);
        state.onReleaseKey(BooKeys.MOMENTARY_SYMBOLS,cancel,0,-1);
    }
    private void momentaryTests() {
        state = new KeyboardState(this, () -> now);
        state.onLoadKeyboard(0,-1);
        holdDown(); now+=199; holdUp(false); expect("symbols"); // quick tap latches
        holdDown(); now+=199; holdUp(false); expect("alpha"); // quick ABC tap
        holdDown(); now+=200; holdUp(false); expect("alpha"); // exact hold boundary
        holdDown(); tap('('); expect("symbols"); holdUp(false); expect("alpha"); // even fast chord
        holdDown(); tap('('); tap(' '); expect("symbols"); tap('\n'); expect("symbols");
        holdUp(false); expect("alpha");
        holdDown(); holdUp(true); expect("alpha"); holdUp(false); expect("alpha"); // idempotent cancel
        tap(BooKeys.NAV); holdDown(); now+=1000; holdUp(false); expect("nav");
        holdDown(); holdUp(true); expect("nav");
        holdDown(); holdUp(false); expect("symbols"); // tap from NAV latches SYM
        holdDown(); now+=1000; holdUp(false); expect("symbols"); // hold from latched SYM
        holdDown(); holdUp(false); expect("alpha");
        tap(-1); expect("shift"); holdDown(); tap(')'); holdUp(false); expect("shift");
        holdDown(); now+=200;
        state.onReleaseKey(BooKeys.MOMENTARY_SYMBOLS,false,0x4000,-1);
        expect("shift");
        if (!state.toString().contains("keyboard=MANUAL_SHIFTED")) throw new AssertionError(state);
        state.onLoadKeyboard(0x4000,-1); expect("auto");
        holdDown(); now+=200; holdUp(false); expect("auto");
        state.onLoadKeyboard(0,-1);
        tap(-2); expect("caps"); holdDown(); now+=1000; holdUp(false); expect("caps");
        state.onLoadKeyboard(0,-1);
        holdDown(); tap(BooKeys.NAV); expect("nav"); holdUp(false); expect("nav");
        state.onLoadKeyboard(0,-1);
        holdDown(); state.onLoadKeyboard(0,-1); holdUp(false); expect("alpha");
        holdDown(); state.onResetKeyboardStateToAlphabet(0,-1); holdUp(false); expect("alpha");
        // Legacy saved BOO's -102 remains a release toggle, not a modifier.
        tap(BooKeys.SYMBOLS); expect("symbols"); tap(BooKeys.SYMBOLS); expect("alpha");
        if (KeySpecParser.getCode("SYM|0x-74") != BooKeys.MOMENTARY_SYMBOLS) throw new AssertionError();
        System.out.println("PASS: deterministic momentary SYM tap/hold/chord/cancel/source/lifecycle regressions.");
    }
    private void numAndNestedTests() {
        state = new KeyboardState(this, () -> now);
        for (int base:new int[]{0,5,6}) {
            for (int role:new int[]{-116,-117,-118,-119}) {
                state.onLoadKeyboard(0,-1);
                if(base==5) tap(BooKeys.SYMBOLS);
                if(base==6) tap(BooKeys.NAV);
                state.onPressKey(role,true,0,-1);
                String target=((role==-116 || role==-118) && base==5) || ((role==-117 || role==-119) && base==6)
                        ? "alpha" : role==-116 || role==-118?"symbols":"nav";
                expect(target);
                tap('_'); tap('—'); // actual popup codes while owner stays active
                expect(target);
                now+=200; state.onReleaseKey(role,false,0,-1);
                expect(base==0?"alpha":base==5?"symbols":"nav");
            }
        }
        state.onLoadKeyboard(0,-1);
        tap(-117); expect("nav"); tap(-117); expect("alpha");
        for(boolean olderFirst:new boolean[]{true,false}) {
            state.onLoadKeyboard(0,-1); tap(-2); expect("caps");
            int a=local.boo.keyboard.keyboard.internal.BooLayerHolds.contactCode(-116,0);
            int b=local.boo.keyboard.keyboard.internal.BooLayerHolds.contactCode(-117,1);
            int c=local.boo.keyboard.keyboard.internal.BooLayerHolds.contactCode(-116,2);
            state.onPressKey(a,true,0,-1); expect("symbols");
            state.onPressKey(b,false,0,-1); expect("nav");
            state.onPressKey(c,false,0,-1); expect("symbols");
            state.onReleaseKey(c,false,0,-1); expect("nav");
            state.onReleaseKey(olderFirst?a:b,false,0,-1); expect(olderFirst?"nav":"symbols");
            state.onReleaseKey(olderFirst?b:a,false,0,-1); expect("caps");
        }
        System.out.println("PASS: real native NUM/dual holds from all source layers, underscore/em-dash chords, three contact ordering and Caps restoration.");
    }
    private void alphabetReturnTests() {
        for(int role:new int[]{-116,-117,-118,-119}) {
            int dedicated=role==-116||role==-118?-116:-117;
            String source=dedicated==-116?"symbols":"nav";
            for(int elapsed:new int[]{199,200,1000}) {
                state.onLoadKeyboard(0,-1); tap(dedicated); expect(source);
                state.onPressKey(role,true,0,-1); expect("alpha");
                now+=elapsed; state.onReleaseKey(role,false,0,-1);
                expect(role==dedicated && elapsed<200?"alpha":source);
            }
            state.onLoadKeyboard(0,-1); tap(dedicated); expect(source);
            state.onPressKey(role,true,0,-1); expect("alpha");
            tap('a'); tap('б'); tap(' '); tap('\n'); expect("alpha");
            state.onReleaseKey(role,false,0,-1); expect(source); // fast chord, no timer needed
            state.onPressKey(role,true,0,-1); expect("alpha");
            state.onReleaseKey(role,true,0,-1); expect(source);
            state.onReleaseKey(role,false,0,-1); expect(source);
            state.onPressKey(role,true,0,-1); expect("alpha");
            state.onLoadKeyboard(0,-1);
            state.onReleaseKey(role,false,0,-1); expect("alpha");
            if(role==dedicated) for(String label:new String[]{"ABC","АБВ"}) {
                if(KeySpecParser.getCode(label+"|0x"+Integer.toString(role,16))!=role
                        || KeySpecParser.getOutputText(label+"|0x"+Integer.toString(role,16))!=null)
                    throw new AssertionError("Alphabet return label became text: "+label);
            }
        }
        System.out.println("PASS: immediate ABC/АБВ, tap/hold threshold, Latin/Cyrillic+space/Return chords, cancellation, stale UP and native label parser.");
    }
    public static void main(String[] args) {
        KeyboardStateTest t=new KeyboardStateTest();
        t.state=new KeyboardState(t);t.state.onLoadKeyboard(0,-1);t.expect("alpha");
        t.tap(-1);t.expect("shift");
        t.state.onLoadKeyboard(0,-1);t.expect("alpha");
        t.tap(BooKeys.NAV);t.expect("nav");
        for (int key:new int[]{BooKeys.LEFT,BooKeys.DOWN,BooKeys.UP,BooKeys.RIGHT,BooKeys.HOME,BooKeys.END,BooKeys.TAB}) {
            t.tap(key);t.expect("nav");
        }
        t.tap(BooKeys.NAV);t.expect("alpha");
        t.tap(BooKeys.SYMBOLS);t.expect("symbols");
        t.tap(BooKeys.NAV);t.expect("nav");
        t.tap(BooKeys.SYMBOLS);t.expect("symbols");
        t.tap(BooKeys.SYMBOLS);t.expect("alpha");
        t.tap(BooKeys.NAV);t.state.onResetKeyboardStateToAlphabet(0,-1);t.expect("alpha");
        t.tap(BooKeys.SYMBOLS);t.expect("symbols");
        t.state.onLoadKeyboard(0,-1);t.expect("alpha");
        for (int code=-101;code>=-113;code--) {
            String spec="Key|0x"+Integer.toString(code,16);
            if (KeySpecParser.getCode(spec)!=code || KeySpecParser.getOutputText(spec)!=null)
                throw new AssertionError("Custom functional key interpreted as text: "+spec);
        }
        System.out.println("PASS: real KeyboardState press/event/release transitions, lifecycle reset, NAV arrow latching and all 13 signed functional KeySpecs.");
        t.momentaryTests();
        t.numAndNestedTests();
        t.alphabetReturnTests();
    }
}
