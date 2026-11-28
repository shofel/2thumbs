// SPDX-License-Identifier: Apache-2.0
import java.util.*;
import local.boo.keyboard.keyboard.internal.BooExtraChoices;
import local.boo.keyboard.keyboard.internal.BooExtraChoices.Cell;

public final class BooExtraChoicesTest {
    static void eq(int want,int got) { if(want!=got) throw new AssertionError(want+" != "+got); }
    static void yes(boolean b) { if(!b) throw new AssertionError(); }
    static List<Cell> cells=new ArrayList<>();
    static BooExtraChoices choices(int x,int main,int...extras) {
        return BooExtraChoices.create(new Cell(x,0,10,10),main,extras,cells,120,40);
    }
    public static void main(String[] args) {
        eq(500,(int)BooExtraChoices.LABEL_DELAY_MS);
        for(int x:new int[]{0,10,20,30,40,70,80,90,100,110}) cells.add(new Cell(x,0,10,10));
        cells.add(new Cell(20,10,10,10));
        // All five positions: inward side is exhausted before outward overflow.
        // Mirroring every origin/map must preserve the native extra-code order.
        int[][] expected={{10,20,30,40},{20,30,40,0},{30,40,10,0},
                {40,20,10,0},{30,20,10,0}};
        for(int origin=0;origin<5;origin++) for(int count=1;count<=4;count++) {
            int[] extra=Arrays.copyOf(new int[]{'1','2','3','4'},count);
            for(boolean mirror:new boolean[]{false,true}) {
                int x=mirror?110-origin*10:origin*10;
                List<Cell> shuffled=new ArrayList<>(cells);
                Collections.shuffle(shuffled,new Random(origin*100+count));
                BooExtraChoices map=BooExtraChoices.create(new Cell(x,0,10,10),'a',extra,shuffled,120,40);
                eq(count+1,map.size());eq(x,map.cell(0).x);eq('a',map.code());
                for(int i=0;i<count;i++) {
                    int want=mirror?110-expected[origin][i]:expected[origin][i];
                    eq(want,map.cell(i+1).x);eq(extra[i],map.codeAt(i+1));
                    yes(map.cell(i+1).y==0 && map.inOriginHalf(map.cell(i+1)));
                }
            }
        }
        eq(20,choices(10,'u','ü').cell(1).x); // Left thumb inward → right.
        eq(90,choices(100,'g','ğ').cell(1).x); // Right thumb inward → left.
        // No choice is dropped or moved to another row/half when capacity runs out.
        yes(choices(10,'a',1,2,3,4,5)==null);
        BooExtraChoices a=choices(10,'-','_','—');
        eq('-',a.code());yes(!a.revealed());
        eq(20,a.cell(1).x);eq(30,a.cell(2).x);
        a.move(25,5);eq('_',a.code());yes(!a.revealed()); // Fast selection before labels.
        a.reveal();eq('_',a.code());yes(a.revealed()); // Timer cannot change choice.
        a.move(30,5);eq('_',a.code()); // Edge drift does not change selection.
        a.move(35,5);eq('—',a.code());
        a.move(15,5);eq('-',a.code());
        a.move(35,5);eq('—',a.code());
        a.move(55,5);eq('—',a.code()); // Split gap keeps last alternative.
        a.move(40,5);eq('—',a.code()); // Unmapped cell's edge keeps selection.
        a.move(45,5);eq(BooExtraChoices.NONE,a.code()); // Unmapped cell core cancels.
        for(int i=0;i<a.size();i++) yes(!a.selected(i));
        a.move(55,5);eq(BooExtraChoices.NONE,a.code()); // Gap cannot revive cancellation.
        a.move(15,5);eq('-',a.code()); // Re-enter mapped main to choose again.
        a.move(115,5);eq(BooExtraChoices.NONE,a.code()); // Opposite half's cells cancel.
        a.move(35,5);eq('—',a.code());
        a.move(25,15);eq(BooExtraChoices.NONE,a.code()); // Other row cancels.
        for(int[] p:new int[][]{{-1,5},{120,5},{5,-1},{5,40}}) {
            a.move(p[0],p[1]);eq(BooExtraChoices.NONE,a.code());yes(!a.selected(0));
            a.move(15,5);eq('-',a.code());
        }
        BooExtraChoices b=choices(70,'е','ё'); // No inward slot: nearest outward slot.
        b.move(85,5);eq('ё',b.code());eq('-',a.code());
        a.move(35,5);eq('—',a.code());eq('ё',b.code());
        b.reveal();eq('—',a.code());
        BooExtraChoices upper=choices(100,'Ж','Э');upper.reveal();eq('Ж',upper.code());
        upper.move(95,5);eq('Э',upper.code());
        yes(choices(10,'a')==null);
        yes(BooExtraChoices.create(cells.get(0),'a',new int[]{'b'},
                Collections.singletonList(cells.get(0)),120,40)==null);
        // Realistic 100px cells, 10px inter-key gaps, 20px central split,
        // explicit blank slot and footer control; snapshot all rectangles at DOWN.
        Cell origin=new Cell(110,0,100,100), alt=new Cell(220,0,100,100);
        List<Cell> available=new ArrayList<>(Arrays.asList(origin,alt,new Cell(0,0,100,100),new Cell(340,0,100,100)));
        List<Cell> blockers=new ArrayList<>(available);
        blockers.add(new Cell(0,110,100,100));
        blockers.add(new Cell(110,220,100,100));
        BooExtraChoices real=BooExtraChoices.create(origin,'е',new int[]{'ё'},available,blockers,660,330);
        blockers.clear();available.clear(); // Mutation cannot change captured geometry.
        real.move(270,50);eq('ё',real.code());
        for(int[] p:new int[][]{{105,50},{5,50},{225,50},{330,50},{270,105},{5,150}}) {
            real.move(p[0],p[1]);eq('ё',real.code());
        }
        for(int[] p:new int[][]{{50,50},{390,50},{50,160},{160,270}}) {
            real.move(p[0],p[1]);eq(BooExtraChoices.NONE,real.code());
            real.move(330,50);eq(BooExtraChoices.NONE,real.code());
            real.move(270,50);eq('ё',real.code());
        }
        System.out.println("PASS: mirrored center-first maps, outward overflow, 500ms label constant, immediate choices, cancellation/gap/edge tolerance, captured geometry and independent contacts.");
    }
}
