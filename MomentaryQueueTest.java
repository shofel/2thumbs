// SPDX-License-Identifier: Apache-2.0
// Real native queue/state with a host tracker adapter, not Android MotionEvents.
import local.boo.keyboard.keyboard.internal.PointerTrackerQueue;
import local.boo.keyboard.keyboard.internal.KeyboardState;
import local.boo.keyboard.keyboard.internal.BooLayerHolds;
import local.boo.keyboard.keyboard.internal.BooDualRole;
import local.boo.keyboard.keyboard.internal.BooShiftState;
import local.boo.keyboard.event.Event;

public class MomentaryQueueTest extends KeyboardStateTest {
    private final PointerTrackerQueue queue = new PointerTrackerQueue();
    private long now;
    private final KeyboardState keyboard = new KeyboardState(this, () -> now);
    private String layer;
    private final StringBuilder output = new StringBuilder();
    private int language = -120;
    private boolean doubleTap;
    private int autoCaps;
    public void startDoubleTapShiftKeyTimer() { doubleTap=true; }
    public void cancelDoubleTapShiftKeyTimer() { doubleTap=false; }
    public boolean isInDoubleTapShiftKeyTimeout() { return doubleTap; }
    public void setAlphabetShiftLockedKeyboard() { layer="caps"; }
    public void setAlphabetAutomaticShiftedKeyboard() { layer="auto"; }
    public void setAlphabetKeyboard() { layer="alpha"; }
    public void setAlphabetManualShiftedKeyboard() { layer="shift"; }
    public void setSymbolsKeyboard() { layer="symbols"; }
    public void setSymbolsShiftedKeyboard() { layer="num"; }
    public void requestUpdatingShiftState(int caps,int recap) { keyboard.onUpdateShiftState(caps,recap); }
    private void expect(String value) {
        if (!value.equals(layer)) throw new AssertionError(layer+" != "+value);
    }
    private class Pointer implements PointerTrackerQueue.Element {
        final int code;
        final BooDualRole dual = new BooDualRole();
        int owner;
        boolean disabled;
        Pointer(int code) { this(code,0); }
        Pointer(int code,int id) {
            this.code=code;
            if(BooLayerHolds.isLayerCode(code)) owner=BooLayerHolds.contactCode(code,id);
            if(code==32 || code==10) dual.begin(code,now,300);
            if(isModifier()) queue.releaseAllNonModifiersExcept(this,now);
            queue.add(this);
            keyboard.onPressKey(owner!=0?owner:code,queue.size()==1,autoCaps,-1);
        }
        void promote(int id) { promote(id,true); }
        void promote(int id, boolean chord) {
            if(!dual.promote(now,chord)) throw new AssertionError();
            owner=BooLayerHolds.contactCode(dual.holdCode(),id);
            keyboard.onPressKey(owner,false,autoCaps,-1);
        }
        public boolean isModifier() { return owner!=0 || dual.active() || code==-1 || BooShiftState.isShiftCode(code); }
        public boolean isInDraggingFinger() { return false; }
        public boolean isInCursorMove() { return dual.cursor(); }
        void emit() {
            if(disabled) return;
            if(owner!=0) keyboard.onReleaseKey(owner,false,autoCaps,-1);
            else if(BooShiftState.isShiftCode(code)) keyboard.onReleaseKey(code,false,autoCaps,-1);
            else if(code==-120 || code==-121) {
                // Host adapter for the synchronous explicit EN/RU reload route.
                // Wiring/subtype persistence are checked separately in Python;
                // this runs the real native state and queue, not Android IME.
                language=code;
                if(keyboard.canPreserveBooLanguageLayer()) keyboard.reloadBooLanguageLayer(autoCaps,-1);
                else { queue.cancelAndClearPointerTrackers(); keyboard.onLoadKeyboard(0,-1); }
                keyboard.onReleaseKey(code,false,autoCaps,-1);
            }
            else if(!dual.cursor()) {
                if(code>0) output.appendCodePoint(code);
                keyboard.onEvent(Event.createSoftwareKeypressEvent(code>0?code:-1,code>0?0:code,false),autoCaps,-1);
                keyboard.onReleaseKey(code,false,autoCaps,-1);
            }
        }
        void up() {
            if(disabled) { queue.remove(this); return; }
            if(isModifier()) queue.releaseAllNonModifiersExcept(this,now);
            else queue.releaseAllPointersOlderThan(this,now);
            emit(); queue.remove(this); disabled=true; owner=0; dual.clear();
        }
        public void onPhantomUpEvent(long time) {
            if(isModifier()) cancelTrackingForAction();
            emit(); disabled=true;
        }
        public void cancelTrackingForAction() {
            if(!disabled && owner!=0) keyboard.onReleaseKey(owner,true,autoCaps,-1);
            else if(!disabled && BooShiftState.isShiftCode(code)) keyboard.onReleaseKey(code,true,autoCaps,-1);
            disabled=true; owner=0; dual.clear();
        }
    }
    private void reset() {
        autoCaps=0;
        queue.cancelAndClearPointerTrackers(); keyboard.onLoadKeyboard(0,-1); output.setLength(0);
        if(queue.size()!=0) throw new AssertionError("Lifecycle queue not drained");
    }
    private void run() {
        reset();
        Pointer sym=new Pointer(-116), symbol=new Pointer('(');
        symbol.up(); expect("symbols"); new Pointer(')').up(); new Pointer('—').up();
        now+=200; sym.up(); expect("alpha");
        if(!"()—".equals(output.toString())) throw new AssertionError(output);
        reset(); sym=new Pointer(-116); symbol=new Pointer('_');
        sym.up(); expect("alpha");
        Pointer nextSym=new Pointer(-116), nextSymbol=new Pointer('}');
        symbol.up(); expect("symbols");
        if(!"_".equals(output.toString())) throw new AssertionError("Stale UP flushed new contact");
        nextSymbol.up(); nextSym.up(); expect("alpha");
        for(boolean olderFirst:new boolean[]{true,false}) {
            reset(); Pointer a=new Pointer(-116,0), b=new Pointer(-117,1), c=new Pointer(-116,2);
            c.up(); expect("num");
            (olderFirst?a:b).up(); expect(olderFirst?"num":"symbols");
            (olderFirst?b:a).up(); expect("alpha");
        }
        // ABC release commits a still-held letter first, then restores SYM/NUM once.
        for(int role:new int[]{-116,-117}) {
            String source=role==-116?"symbols":"num";
            for(boolean abcFirst:new boolean[]{true,false}) {
                reset(); new Pointer(role).up(); expect(source);
                Pointer abc=new Pointer(role), letter=new Pointer('б'); expect("alpha");
                (abcFirst?abc:letter).up(); expect(abcFirst?source:"alpha");
                (abcFirst?letter:abc).up(); expect(source);
                if(!"б".equals(output.toString())) throw new AssertionError("ABC emitted/duplicated text: "+output);
            }
            for(boolean olderFirst:new boolean[]{true,false}) {
                reset(); new Pointer(role).up(); expect(source);
                Pointer abc=new Pointer(role,0), auxiliary=new Pointer(role,1); expect(source);
                (olderFirst?abc:auxiliary).up(); expect(olderFirst?source:"alpha");
                (olderFirst?auxiliary:abc).up(); expect(source);
            }
            reset(); new Pointer(role).up(); Pointer abc=new Pointer(role), letter=new Pointer('a');
            queue.cancelAndClearPointerTrackers(); expect(source);
            abc.up(); letter.up();
            if(output.length()!=0 || queue.size()!=0) throw new AssertionError("Cancelled ABC contact emitted");
        }
        // Right holds mirror ABC only after commitment; taps retain their original text.
        for(int tap:new int[]{10,32}) {
            int role=tap==10?-116:-117;
            String source=tap==10?"symbols":"num";
            for(boolean chord:new boolean[]{true,false}) for(boolean rightFirst:new boolean[]{true,false}) {
                reset(); new Pointer(role).up(); Pointer right=new Pointer(tap);
                expect(source);
                if(!chord) { now+=299; if(right.dual.promote(now,false)) throw new AssertionError(); now++; }
                right.promote(1,chord); expect("alpha");
                Pointer letter=new Pointer('б');
                (rightFirst?right:letter).up(); expect(rightFirst?source:"alpha");
                (rightFirst?letter:right).up(); expect(source);
                if(!"б".equals(output.toString())) throw new AssertionError("Mirrored hold emitted tap/duplicate: "+output);
            }
            reset(); new Pointer(role).up(); new Pointer(tap).up();
            if(!Character.toString((char)tap).equals(output.toString())) throw new AssertionError("Lost ordinary tap");
            reset(); new Pointer(role).up(); Pointer right=new Pointer(tap); right.promote(1);
            Pointer letter=new Pointer('a'); queue.cancelAndClearPointerTrackers(); expect(source);
            right.up(); letter.up();
            if(output.length()!=0 || queue.size()!=0) throw new AssertionError("Cancelled mirrored hold emitted");
            // A pending tap is not yet a layer owner: resolve against the panel visible at promotion.
            reset(); Pointer left=new Pointer(role), pending=new Pointer(tap);
            now+=200; left.up(); expect("alpha"); now+=100;
            pending.promote(1,false); expect(source); pending.up(); expect("alpha");
            if(output.length()!=0) throw new AssertionError("Pending source change emitted a tap");
        }
        // Shift release must preserve PENDING taps, HELD owners and CURSOR contacts.
        for(int tap:new int[]{10,32}) for(int phase=0;phase<3;phase++) {
            if(tap==10 && phase==2) continue;
            reset(); Pointer shift=new Pointer(-1), right=new Pointer(tap);
            if(phase==1) right.promote(1);
            if(phase==2 && !right.dual.claimCursor(true,10,10)) throw new AssertionError();
            shift.up();
            if(right.disabled || queue.size()!=1) throw new AssertionError("Shift stole dual contact");
            if(phase==1) expect(tap==10?"symbols":"num");
            right.up();
            if(!output.toString().equals(phase==0?Character.toString((char)tap):""))
                throw new AssertionError("Dual-role tap emission: "+output);
        }
        // Shift pressed after a layer owner also leaves that owner's layer intact.
        for(int role:new int[]{-116,-117}) {
            reset(); Pointer held=new Pointer(role);
            Pointer shift=new Pointer(-1); expect(role==-116?"symbols":"num");
            shift.up(); expect(role==-116?"symbols":"num");
            now+=200; held.up(); expect("alpha");
        }
        reset(); sym=new Pointer(-116); symbol=new Pointer('!');
        queue.cancelAndClearPointerTrackers(); expect("alpha");
        if(queue.size()!=0) throw new AssertionError("Cancelled entries retained");
        sym.up(); symbol.up();
        if(output.length()!=0) throw new AssertionError("Cancelled pointer emitted");
        // Same native tracker object can be reused without duplicate queue entries.
        queue.add(sym); if(queue.size()!=1) throw new AssertionError();
        queue.cancelAndClearPointerTrackers(); queue.add(sym);
        if(queue.size()!=1) throw new AssertionError("Reused tracker duplicated");
        queue.remove(sym);
    }
    private void languageTests() {
        keyboard.setBooSplit(true);
        for(int initial:new int[]{-120,-121}) for(int base:new int[]{0,5})
                for(boolean right:new boolean[]{false,true}) for(boolean ownerFirst:new boolean[]{false,true}) {
            for(int[] targets:new int[][]{{-120,-121},{-121,-120},{-120,-120},{-121,-121}}) {
                reset(); language=initial;
                if(base==5) new Pointer(-116).up();
                Pointer num=new Pointer(right?32:-117);
                if(right) num.promote(0);
                expect("num");
                new Pointer(targets[0],1).up(); expect("alpha");
                if(num.disabled || queue.size()!=1 || language!=targets[0]
                        || !keyboard.isBooLanguageChooserVisible()) throw new AssertionError("First selection lost chooser owner");
                Pointer second=new Pointer(targets[1],1);
                (ownerFirst?num:second).up(); expect("alpha");
                if(keyboard.isBooLanguageChooserVisible()==ownerFirst) throw new AssertionError("Wrong chooser lifetime");
                (ownerFirst?second:num).up(); expect("alpha");
                if(keyboard.isBooLanguageChooserVisible()) throw new AssertionError("Stale chooser after owner UP");
                if(language!=targets[1] || output.length()!=0 || queue.size()!=0)
                    throw new AssertionError("Repeated language selection emitted text or lost target");
            }
        }
        // Selection commits alphabet for existing owners; live Caps survives both release orders.
        for(boolean olderFirst:new boolean[]{false,true}) {
            reset(); new Pointer(-2200).up(); new Pointer(-2200).up(); expect("caps");
            Pointer sym=new Pointer(-116,0), num=new Pointer(-117,1);
            new Pointer(-120,2).up(); expect("caps");
            new Pointer(-121,2).up(); expect("caps");
            (olderFirst?sym:num).up(); expect("caps");
            if(keyboard.isBooLanguageChooserVisible()!=olderFirst) throw new AssertionError("Unrelated SYM prolonged chooser");
            (olderFirst?num:sym).up(); expect("caps");
        }
        for(boolean left:new boolean[]{false,true}) for(boolean shiftFirst:new boolean[]{false,true}) {
            reset(); Pointer shift=new Pointer(BooShiftState.contactCode(left,2)); expect("shift");
            Pointer held=new Pointer(-117,0); new Pointer(-120,1).up(); new Pointer(-121,1).up();
            expect("shift");
            (shiftFirst?shift:held).up(); expect(shiftFirst?"alpha":"shift");
            (shiftFirst?held:shift).up(); expect("alpha");
        }
        // Forced rebind preserves automatic case and unconsumed one-shot.
        for(boolean automatic:new boolean[]{false,true}) {
            reset();
            if(automatic) { autoCaps=0x1000; keyboard.onUpdateShiftState(autoCaps,-1); }
            else new Pointer(-2200).up();
            expect(automatic?"auto":"shift");
            Pointer held=new Pointer(32); held.promote(0);
            new Pointer(-120,1).up(); expect(automatic?"auto":"shift");
            new Pointer(-121,1).up(); expect(automatic?"auto":"shift");
            held.up(); expect(automatic?"auto":"shift");
        }
        reset(); new Pointer(-2200).up(); expect("shift"); new Pointer('A').up(); expect("alpha");
        Pointer consumed=new Pointer(-117); new Pointer(-121,1).up(); consumed.up(); expect("alpha");
        if(!output.toString().equals("A")) throw new AssertionError("Consumed one-shot or phantom output");
        reset(); Pointer thirdOwner=new Pointer(-117), digit=new Pointer('7',1);
        new Pointer(-121,2).up(); digit.up(); thirdOwner.up(); expect("alpha");
        if(!output.toString().equals("7") || queue.size()!=0) throw new AssertionError("Pending ordinary key duplicated");
        reset(); Pointer num=new Pointer(-117); new Pointer(-121,1).up();
        queue.cancelAndClearPointerTrackers(); expect("alpha"); num.up();
        if(queue.size()!=0 || output.length()!=0 || keyboard.canPreserveBooLanguageLayer()) throw new AssertionError("Language cancellation leaked");
        // A latched NUM immediately selects plain alphabet, including same-target.
        for(int initial:new int[]{-120,-121}) for(int target:new int[]{-120,-121}) {
            reset(); language=initial; new Pointer(-117).up(); expect("num");
            if(keyboard.canPreserveBooLanguageLayer()) throw new AssertionError("Latched NUM treated as held");
            new Pointer(target).up(); expect("alpha");
            if(language!=target || output.length()!=0 || queue.size()!=0
                    || keyboard.isBooLanguageChooserVisible()) throw new AssertionError();
        }
        // Timer promotion and early chords both retain Space without emitting it.
        for(boolean timeout:new boolean[]{false,true}) {
            reset(); Pointer space=new Pointer(32);
            if(timeout) now+=300;
            space.promote(0,!timeout); new Pointer(-120,1).up(); expect("alpha");
            new Pointer(-121,1).up(); expect("alpha"); space.up(); expect("alpha");
            if(output.length()!=0 || keyboard.isBooLanguageChooserVisible()) throw new AssertionError();
        }
        // New unrelated hold does not extend chooser; later releases keep committed alphabet.
        reset(); Pointer owner=new Pointer(-117,0); new Pointer(-121,1).up();
        Pointer later=new Pointer(-116,2); expect("symbols"); owner.up(); expect("symbols");
        if(keyboard.isBooLanguageChooserVisible()) throw new AssertionError("Later hold extended chooser");
        later.up(); expect("alpha");
        // Lifecycle reset invalidates chooser before stale UP or reuse can affect a fresh contact.
        reset(); Pointer old=new Pointer(32); old.promote(0); new Pointer(-120,1).up();
        keyboard.abandonMomentarySymbols(); queue.cancelAndClearPointerTrackers(); keyboard.onLoadKeyboard(0,-1);
        Pointer fresh=new Pointer(-117,0); old.up(); expect("num");
        if(keyboard.isBooLanguageChooserVisible()) throw new AssertionError("Lifecycle retained chooser");
        now+=200; fresh.up(); expect("alpha");
        keyboard.setBooSplit(false);
        System.out.println("PASS: held NUM EN/RU reselection, same target, both sources/right hold, queue release orders, nested owners, Caps and cancellation; latched NUM still exits.");
    }
    public static void main(String[] args) {
        MomentaryQueueTest t=new MomentaryQueueTest(); t.run(); t.languageTests();
        System.out.println("PASS: native queue/state nested holds, popup codes, stale UP, Shift/dual tap+hold+cursor ownership and lifecycle drain.");
    }
}
