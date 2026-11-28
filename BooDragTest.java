// SPDX-License-Identifier: Apache-2.0
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import local.boo.keyboard.keyboard.BooDrag;
import local.boo.keyboard.keyboard.internal.KeySpecParser;
import local.boo.keyboard.latin.common.BooKeys;

public final class BooDragTest {
    private static void eq(Object expected,Object actual) {
        if (!expected.equals(actual)) throw new AssertionError("Expected "+expected+"; got "+actual);
    }
    public static void main(String[] args) {
        BooDrag d=new BooDrag(); List<Integer> out=new ArrayList<>();
        d.begin(100,100,10,20); eq(0,out.size());
        d.move(104,109,out::add); eq(0,out.size());
        d.move(110,120,out::add); eq(Arrays.asList(BooKeys.RIGHT,BooKeys.DOWN),out);
        out.clear(); d.move(90,100,out::add);
        eq(Arrays.asList(BooKeys.LEFT,BooKeys.LEFT,BooKeys.UP),out);
        d.cancel(); out.clear(); d.move(300,300,out::add); eq(0,out.size());

        d.begin(0,0,10,10); d.move(-4,0,out::add); eq(0,out.size());
        d.move(-10,0,out::add); eq(Arrays.asList(BooKeys.LEFT),out);
        out.clear(); d.cancel(); d.begin(0,0,10,10);
        d.move(5,5,out::add); d.move(0,0,out::add); eq(0,out.size());

        d.move(100000,100000,out::add); eq(16,out.size());
        out.clear(); d.move(100000,100000,out::add); eq(0,out.size());
        d.cancel(); d.begin(0,0,10,10);
        d.move(100,100,code -> {out.add(code); d.cancel();});
        eq(Arrays.asList(BooKeys.RIGHT),out);

        out.clear(); d.begin(0,0,10,10); d.move(Float.NaN,0,out::add);
        eq(false,d.isActive()); eq(0,out.size());
        boolean rejected=false;
        try {d.begin(0,0,0,10);} catch(IllegalArgumentException good) {rejected=true;}
        eq(true,rejected);
        d.begin(0,0,10,10); d.move(9,9,out::add); d.cancel();
        d.begin(0,0,10,10); d.move(1,1,out::add); eq(0,out.size());
        eq(-114,KeySpecParser.getCode("!icon/space_key|0x-72"));
        eq(true,KeySpecParser.getOutputText("!icon/space_key|0x-72")==null);
        System.out.println("PASS: drag anchors, subthreshold residuals, all four directions, reversal, bounded jumps/no fling, cancellation/re-entry, callback cancellation, invalid coordinates/thresholds, functional marker.");
    }
}
