// SPDX-License-Identifier: Apache-2.0
import java.nio.file.*;
import java.util.*;
import javax.xml.parsers.DocumentBuilderFactory;
import org.w3c.dom.*;
import local.boo.keyboard.keyboard.internal.BooExtraChoices;
import local.boo.keyboard.keyboard.internal.BooExtraChoices.Cell;
import local.boo.keyboard.keyboard.internal.KeySpecParser;
import local.boo.keyboard.keyboard.internal.MoreKeySpec;

/** Generated XML/native code parsing on a normalized grid, not Android rendering. */
public final class BooExtraLayoutTest {
    static final String NS="http://schemas.android.com/apk/res-auto";
    static final class Key {
        final int base; final Cell cell; final String extras;
        Key(Element xml,int x,int y) {
            base=KeySpecParser.getCode(xml.getAttributeNS(NS,"keySpec"));
            cell=new Cell(x,y,94,100);extras=xml.getAttributeNS(NS,"moreKeys");
        }
    }
    static List<Key> read(Path xml,String mode) throws Exception {
        DocumentBuilderFactory f=DocumentBuilderFactory.newInstance();f.setNamespaceAware(true);
        f.setFeature("http://apache.org/xml/features/disallow-doctype-decl",true);
        NodeList rows=f.newDocumentBuilder().parse(xml.toFile()).getElementsByTagName("Row");
        List<Key> keys=new ArrayList<>();
        for(int r=0;r<Math.min(3,rows.getLength());r++) {
            int x=0;NodeList children=rows.item(r).getChildNodes();
            for(int i=0;i<children.getLength();i++) {
                if(!(children.item(i) instanceof Element))continue;
                Element e=(Element)children.item(i);
                if(e.getTagName().equals("switch")) {
                    Element branch=(Element)e.getElementsByTagName("default").item(0);
                    NodeList cases=e.getElementsByTagName("case");
                    for(int j=0;j<cases.getLength();j++) {
                        Element c=(Element)cases.item(j);
                        if(Arrays.asList(c.getAttributeNS(NS,"keyboardLayoutSetElement").split("\\|")).contains(mode))branch=c;
                    }
                    e=(Element)branch.getElementsByTagName("Key").item(0);
                }
                String width=e.getAttributeNS(NS,"keyWidth");
                if(e.getTagName().equals("Key"))keys.add(new Key(e,x,r*100));
                x+=width.isEmpty()?94:(int)Math.round(Double.parseDouble(width.replace("%p",""))*10);
            }
            if(x!=1000)throw new AssertionError("Not the expected generated split grid: "+x);
        }
        return keys;
    }
    static Key key(List<Key> keys,int code) {
        for(Key k:keys)if(k.base==code)return k;
        throw new AssertionError("Missing base: "+(char)code);
    }
    static void check(List<Key> keys,char origin,String targets,String outputs,boolean upper,Locale locale) {
        Key base=key(keys,origin);List<Cell> cells=new ArrayList<>();for(Key k:keys)cells.add(k.cell);
        String[] specs=MoreKeySpec.splitKeySpecs(base.extras);
        int[] codes=new int[specs.length];for(int i=0;i<codes.length;i++)codes[i]=new MoreKeySpec(specs[i],upper,locale).mCode;
        BooExtraChoices map=BooExtraChoices.create(base.cell,upper?Character.toUpperCase(origin):origin,codes,cells,1000,400);
        if(map==null || map.size()!=targets.length()+1 || codes.length!=outputs.length())throw new AssertionError("Bad choice count: "+origin);
        for(int i=0;i<targets.length();i++) {
            if(!map.cell(i+1).same(key(keys,targets.charAt(i)).cell) || map.codeAt(i+1)!=outputs.charAt(i))
                throw new AssertionError("Wrong generated choice target/code: "+origin+" index "+i);
            Cell c=map.cell(i+1);map.move(c.x+c.width/2,c.y+c.height/2);
            if(map.code()!=outputs.charAt(i) || map.revealed())throw new AssertionError("Choice must be immediate: "+origin);
        }
    }
    public static void main(String[] args) throws Exception {
        Path res=Paths.get(args[0]);
        String layout=args.length>1?args[1]:"qwerty";
        if(!layout.equals("qwerty")&&!layout.equals("dvorak"))throw new AssertionError("Unknown layout");
        boolean dvorak=layout.equals("dvorak");
        for(String mode:new String[]{"alphabet","alphabetManualShifted","alphabetAutomaticShifted","alphabetShiftLocked"}) {
            boolean upper=!mode.equals("alphabet");List<Key> en=read(res.resolve("rows_boo_next.xml"),mode);
            // Frozen positions and inward targets for both public English arrangements.
            if(key(en,'g').cell.x!=(dvorak?624:376) || key(en,'g').cell.y!=(dvorak?0:100)
                    || key(en,'y').cell.x!=(dvorak?376:530) || key(en,'y').cell.y!=0)
                throw new AssertionError(layout+" geometry changed");
            String origins="gscoui",targets=dvorak?"fngeiu":"fdviyu",outputs=upper?"ĞŞÇÖÜİ":"ğşçöüı";
            for(int i=0;i<origins.length();i++)check(en,origins.charAt(i),""+targets.charAt(i),""+outputs.charAt(i),upper,Locale.US);
            check(en,'y',dvorak?"p.":"ui","?/",upper,Locale.US);
            List<Key> ru=read(res.resolve("rows_boo_ru.xml"),mode);
            check(ru,'е',"к",upper?"Ё":"ё",upper,new Locale("ru"));
            check(ru,'ж',"д",upper?"Э":"э",upper,new Locale("ru"));
            check(ru,'ь',"т",upper?"Ъ":"ъ",upper,new Locale("ru"));
        }
        List<Key> symbols=read(res.resolve("rows_boo_next_symbols.xml"),"symbols");
        check(symbols,'-',"*=","—_",false,Locale.US);
        check(symbols,'₽',"§$","&^",false,Locale.US);
        check(symbols,'|',"!","~",false,Locale.US);
        System.out.println("PASS: generated English/Turkish, Russian, Y and SYM native specs map inward-first on normalized XML grids, including all shifted branches and outward overflow.");
    }
}
