// SPDX-License-Identifier: Apache-2.0
import local.boo.keyboard.keyboard.internal.KeySpecParser;

public final class SymbolsKeySpecTest {
    public static void main(String[] args) {
        String[][] escaped={{"\\|","|"},{"\\\\","\\"},{"\\'","'"},{"\\\"","\""},{"\\@","@"},{"\\?","?"}};
        for (String[] pair:escaped) {
            if (KeySpecParser.getCode(pair[0])!=pair[1].charAt(0)
                    || KeySpecParser.getOutputText(pair[0])!=null)
                throw new AssertionError("Punctuation must be a single native character: "+pair[0]);
        }
        for (String label : new String[]{"₽", "й", "ё", "ъ", "э"}) {
            if (KeySpecParser.getCode(label)!=label.codePointAt(0))
                throw new AssertionError("Native Unicode key code: "+label);
        }
        if (KeySpecParser.getCode("EN|0x-73")!=-115 || KeySpecParser.getCode("RU|0x-73")!=-115)
            throw new AssertionError("Language key must not collide with pad or navigation");
        final java.util.Locale ru=new java.util.Locale("ru");
        for (String lower : new String[]{"ё","ъ","э"}) {
            final local.boo.keyboard.keyboard.internal.MoreKeySpec key =
                    new local.boo.keyboard.keyboard.internal.MoreKeySpec(lower,true,ru);
            if (key.mCode!=lower.toUpperCase(ru).codePointAt(0))
                throw new AssertionError("Native uppercase popup: "+lower);
        }
        final java.util.Locale en=java.util.Locale.US;
        String lower="ğşçöüı", upper="ĞŞÇÖÜİ";
        for (int i=0;i<lower.length();i++) {
            final String unshifted=""+lower.charAt(i);
            // XML explicitly supplies İ for every shifted i, not English upper(ı).
            final String shifted=i==5?"İ":unshifted;
            final local.boo.keyboard.keyboard.internal.MoreKeySpec lo =
                    new local.boo.keyboard.keyboard.internal.MoreKeySpec(unshifted,false,en);
            final local.boo.keyboard.keyboard.internal.MoreKeySpec hi =
                    new local.boo.keyboard.keyboard.internal.MoreKeySpec(shifted,true,en);
            if (lo.mCode!=lower.charAt(i) || hi.mCode!=upper.charAt(i)
                    || lo.mOutputText!=null || hi.mOutputText!=null
                    || !lo.mLabel.equals(unshifted) || !hi.mLabel.equals(""+upper.charAt(i)))
                throw new AssertionError("Native Turkish label/code case: "+unshifted);
        }
        if (new local.boo.keyboard.keyboard.internal.MoreKeySpec("ı",true,en).mCode!='I')
            throw new AssertionError("Explicit XML dotted-I branch must not be replaced with upper(ı)");
        final String[] currency = local.boo.keyboard.keyboard.internal.MoreKeySpec.splitKeySpecs("&,^");
        if (currency.length!=2 || !"&".equals(currency[0]) || !"^".equals(currency[1]))
            throw new AssertionError("Currency popup must preserve ampersand and caret");
        final String[] minus = local.boo.keyboard.keyboard.internal.MoreKeySpec.splitKeySpecs("—,_");
        if (minus.length!=2 || !"—".equals(minus[0]) || !"_".equals(minus[1]))
            throw new AssertionError("Em dash must precede underscore");
        for (String spec:minus) {
            final local.boo.keyboard.keyboard.internal.MoreKeySpec key =
                    new local.boo.keyboard.keyboard.internal.MoreKeySpec(spec,false,ru);
            if (key.mCode!=spec.codePointAt(0) || key.mOutputText!=null)
                throw new AssertionError("Minus popup must emit one Unicode code point");
        }
        if (KeySpecParser.getCode("EN|0x-78")!=-120 || KeySpecParser.getCode("RU|0x-79")!=-121)
            throw new AssertionError("Explicit EN/RU keys must have distinct functional codes");
        System.out.println("PASS: real punctuation/Cyrillic/Turkish/ruble/language/em-dash parser and native popup case specs.");
    }
}
