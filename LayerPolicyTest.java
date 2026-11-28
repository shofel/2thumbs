// SPDX-License-Identifier: Apache-2.0
import local.boo.keyboard.keyboard.internal.BooLayerHolds;
import local.boo.keyboard.keyboard.internal.BooDualRole;

public final class LayerPolicyTest {
    private static final int S=-116, N=-117, R=-118, P=-119;
    private static void eq(int want, int got) { if (want!=got) throw new AssertionError(want+" != "+got); }
    private static void yes(boolean value) { if(!value) throw new AssertionError(); }
    private static void layers() {
        for(int role:new int[]{S,N}) {
            int layer=role==S?5:6;
            BooLayerHolds h=new BooLayerHolds();
            eq(layer,h.press(role,0,1,100)); eq(layer,h.release(role,false,299)); // 199ms tap
            eq(0,h.press(role,layer,0,400)); eq(0,h.release(role,false,599)); // ABC opens immediately, tap latches
            eq(layer,h.press(role,0,2,700)); eq(0,h.release(role,false,900)); // exact 200ms hold
            eq(2,h.baseShift());
            h.press(role,0,3,1000); h.otherKey(); eq(0,h.release(role,false,1001)); eq(3,h.baseShift());
            h.press(role,0,0,1100); eq(0,h.release(role,true,1101)); eq(-1,h.release(role,false,1102));
        }
        for(int role:new int[]{R,P}) {
            BooLayerHolds h=new BooLayerHolds();
            eq(role==R?5:6,h.press(role,0,0,0)); eq(0,h.release(role,false,1)); // early chord is always MO
        }
        // Any physical release order preserves the still-held role and the original shifted base.
        for(boolean olderFirst:new boolean[]{true,false}) {
            BooLayerHolds h=new BooLayerHolds();
            eq(5,h.press(S,0,1,0)); eq(6,h.press(N,5,0,10));
            eq(olderFirst?6:5,h.release(olderFirst?S:N,false,20));
            eq(0,h.release(olderFirst?N:S,false,30)); eq(1,h.baseShift());
            h.press(S,0,0,0); h.press(R,5,0,10);
            eq(olderFirst?0:5,h.release(olderFirst?S:R,false,20)); eq(0,h.release(olderFirst?R:S,false,30));
        }
        // Distinct same-role contacts retain chronological ownership across an intervening NUM.
        for(boolean olderFirst:new boolean[]{true,false}) {
            BooLayerHolds contacts=new BooLayerHolds();
            int a=BooLayerHolds.contactCode(S,0), b=BooLayerHolds.contactCode(N,1),
                    c=BooLayerHolds.contactCode(S,2);
            eq(S,BooLayerHolds.role(a)); eq(N,BooLayerHolds.role(b));
            eq(5,contacts.press(a,0,3,0)); eq(6,contacts.press(b,5,0,10));
            eq(5,contacts.press(c,6,0,20)); eq(6,contacts.release(c,false,30));
            eq(olderFirst?6:5,contacts.release(olderFirst?a:b,false,40));
            eq(0,contacts.release(olderFirst?b:a,false,50)); eq(3,contacts.baseShift());
        }
        BooLayerHolds h=new BooLayerHolds();
        h.press(S,6,0,0); h.press(S,5,0,1); eq(5,h.release(S,false,2)); eq(6,h.release(S,false,3));
        h.press(S,0,0,0); h.press(P,5,0,10); h.clear(); eq(-1,h.release(P,false,100));
        // Minus popup codes do not change layers; release returns to latched NUM or SYM.
        for(int base:new int[]{0,5,6}) {
            eq(base==5?0:5,h.press(R,base,0,0)); h.otherKey(); eq(base,h.release(R,false,2000));
        }
    }
    private static void alphabetReturn() {
        for(int role:new int[]{S,N}) {
            int source=role==S?5:6;
            for(int elapsed:new int[]{199,200,2000}) {
                BooLayerHolds h=new BooLayerHolds();
                eq(0,h.press(role,source,0,100));
                eq(elapsed<200?0:source,h.release(role,false,100+elapsed));
            }
            BooLayerHolds h=new BooLayerHolds();
            eq(0,h.press(role,source,0,0)); h.otherKey();
            eq(source,h.release(role,false,1)); // Even an early letter chord is momentary.
            eq(0,h.press(role,source,0,0)); eq(source,h.release(role,true,1));
            eq(-1,h.release(role,false,2));
            eq(0,h.press(role,source,0,0)); h.clear(); eq(-1,h.release(role,false,200));
            for(boolean olderFirst:new boolean[]{true,false}) {
                int a=BooLayerHolds.contactCode(role,0), b=BooLayerHolds.contactCode(role,1);
                // ABC -> same-cell SYM/NUM, each with its own DOWN-time destination.
                eq(0,h.press(a,source,0,0)); eq(source,h.press(b,0,0,1));
                eq(olderFirst?source:0,h.release(olderFirst?a:b,false,2));
                eq(source,h.release(olderFirst?b:a,false,3));
                // SYM/NUM -> ABC while the older auxiliary owner is still held.
                eq(source,h.press(a,0,3,0)); eq(0,h.press(b,source,0,1));
                eq(olderFirst?0:source,h.release(olderFirst?a:b,false,2));
                eq(0,h.release(olderFirst?b:a,false,3)); eq(3,h.baseShift());
            }
        }
    }
    private static void mirroredAlphabet() {
        for(int role:new int[]{R,P}) {
            int auxiliary=role==R?5:6;
            for(int base:new int[]{0,5,6}) for(int elapsed:new int[]{1,199,200,2000}) {
                BooLayerHolds h=new BooLayerHolds();
                eq(base==auxiliary?0:auxiliary,h.press(role,base,3,100));
                eq(base,h.release(role,false,100+elapsed)); // Right roles never latch, even early promotion.
                eq(3,h.baseShift());
                eq(base==auxiliary?0:auxiliary,h.press(role,base,3,100));
                eq(base,h.release(role,true,101)); eq(-1,h.release(role,false,102));
                h.press(role,base,3,100); h.clear(); eq(-1,h.release(role,false,200));
            }
            int dedicated=role==R?S:N;
            for(boolean leftFirst:new boolean[]{true,false}) {
                BooLayerHolds h=new BooLayerHolds();
                // Left owns auxiliary, mirrored right borrows alphabet without losing the left owner.
                eq(auxiliary,h.press(dedicated,0,3,0)); eq(0,h.press(role,auxiliary,0,1));
                eq(leftFirst?0:auxiliary,h.release(leftFirst?dedicated:role,false,2));
                eq(0,h.release(leftFirst?role:dedicated,false,3)); eq(3,h.baseShift());
                // Right owns alphabet, left reopens auxiliary; neither contact retargets on release.
                eq(0,h.press(role,auxiliary,0,0)); eq(auxiliary,h.press(dedicated,0,0,1));
                eq(leftFirst?0:auxiliary,h.release(leftFirst?dedicated:role,false,2));
                eq(auxiliary,h.release(leftFirst?role:dedicated,false,3));
            }
        }
    }
    private static void dualRoles() {
        for(int tap:new int[]{10,32}) {
            BooDualRole d=new BooDualRole(); d.begin(tap,100,300);
            yes(d.pending()); yes(!d.promote(399,false)); yes(d.promote(400,false));
            yes(d.held()); yes(!d.promote(500,true)); eq(tap==10?R:P,d.holdCode());
            yes(d.claimCursor(true,100,10) == (tap==32));
            yes(d.held()); yes(d.cursor() == (tap==32));
            d.clear(); yes(!d.active()); yes(!d.cursor()); yes(!d.heldSpace());
            d.begin(tap,100,300); yes(d.promote(101,true)); yes(d.held()); // chord before timer
            d.clear(); d.begin(tap,0,300); d.clear(); yes(!d.promote(999,true)); // cancel/reuse
        }
        BooDualRole d=new BooDualRole(); d.begin(32,0,300);
        yes(!d.claimCursor(true,9,10)); yes(!d.claimCursor(false,50,10));
        yes(d.claimCursor(true,-10,10)); yes(d.cursor());
        yes(!d.promote(999,false)); yes(!d.promote(1000,true)); // timer/chord can't steal cursor
        d.clear(); d.begin(10,0,300); yes(!d.claimCursor(true,100,10));
        d.clear(); d.begin(32,0,300); yes(d.pending()); d.clear(); // tap is consumed by native path only once
    }
    private static void languageChoice() {
        for(int base:new int[]{0,5}) for(int role:new int[]{N,P}) for(boolean cancel:new boolean[]{false,true}) {
            BooLayerHolds h=new BooLayerHolds();
            eq(6,h.press(role,base,3,0)); h.selectLanguage(); yes(h.choosingLanguage());
            h.selectLanguage(); yes(h.choosingLanguage()); // Same-target/reselection never forgets owner.
            eq(0,h.release(role,cancel,1)); yes(!h.choosingLanguage()); eq(-1,h.release(role,false,2));
        }
        for(boolean olderFirst:new boolean[]{false,true}) {
            BooLayerHolds h=new BooLayerHolds();
            int a=BooLayerHolds.contactCode(N,0), b=BooLayerHolds.contactCode(N,1);
            h.press(a,0,0,0); h.selectLanguage();
            h.press(b,0,0,1); h.selectLanguage();
            eq(0,h.release(olderFirst?a:b,false,2)); yes(h.choosingLanguage());
            eq(0,h.release(olderFirst?b:a,true,3)); yes(!h.choosingLanguage());
        }
        BooLayerHolds h=new BooLayerHolds();
        h.press(N,0,0,0); h.press(N,6,0,1); h.selectLanguage();
        eq(0,h.release(N,false,2)); yes(h.choosingLanguage());
        eq(0,h.release(N,false,3)); yes(!h.choosingLanguage()); // Coalesced owner counts preserved.
        h.press(P,5,0,0); h.selectLanguage(); h.clear();
        yes(!h.choosingLanguage()); eq(-1,h.release(P,false,1));
    }
    public static void main(String[] args) {
        layers(); alphabetReturn(); mirroredAlphabet(); dualRoles(); languageChoice();
        System.out.println("PASS: layer taps/holds, nested owners, both release orders, source shift, cancellation, popup retention, dual-role threshold/chord and cursor arbitration.");
    }
}
