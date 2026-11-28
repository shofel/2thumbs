// SPDX-License-Identifier: Apache-2.0
package local.boo.keyboard.keyboard.internal;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;

/** Contact-local geometry and selection. No Android clock, popup or shared selection. */
public final class BooExtraChoices {
    public static final long LABEL_DELAY_MS = 500;
    public static final int NONE = -1;
    public static final class Cell {
        public final int x, y, width, height;
        public Cell(int x, int y, int width, int height) {
            this.x=x; this.y=y; this.width=width; this.height=height;
        }
        public boolean same(Cell other) {
            return other != null && x==other.x && y==other.y
                    && width==other.width && height==other.height;
        }
        private boolean entered(int px, int py) {
            // Enter the central 80%; physical gaps and edge drift keep selection.
            int dx=width/10, dy=height/10;
            return px>=x+dx && px<x+width-dx && py>=y+dy && py<y+height-dy;
        }
    }
    private final Cell[] cells, cancelCells;
    private final int[] codes;
    private final int width, height;
    private int selected;
    private boolean outside, revealed;

    public static BooExtraChoices create(Cell origin, int main, int[] extras,
            List<Cell> available, int width, int height) {
        return create(origin, main, extras, available, available, width, height);
    }
    /** Candidates are printable cells; cancellation also covers explicit blanks/controls. */
    public static BooExtraChoices create(Cell origin, int main, int[] extras,
            List<Cell> available, List<Cell> cancelCells, int width, int height) {
        if (extras.length==0) return null;
        boolean left=origin.x+origin.width/2 < width/2;
        List<Cell> near=new ArrayList<>();
        for (Cell cell:available) {
            if (!cell.same(origin) && cell.y==origin.y
                    && (cell.x+cell.width/2 < width/2)==left) near.add(cell);
        }
        // Exhaust the inward side first (left half → right; right half → left),
        // nearest-first on each side. Only overflow uses outward cells; never
        // reorder the native extra codes, cross the split or borrow another row.
        near.sort(Comparator.comparingInt((Cell cell)->(cell.x>origin.x)==left ? 0 : 1)
                .thenComparingInt(cell->Math.abs(cell.x-origin.x))
                .thenComparingInt(cell->cell.x));
        if (near.size()<extras.length) return null; // Do not silently lose any choice.
        Cell[] cells=new Cell[extras.length+1];
        int[] codes=new int[cells.length];
        cells[0]=origin; codes[0]=main;
        for(int i=0;i<extras.length;i++) { cells[i+1]=near.get(i); codes[i+1]=extras[i]; }
        return new BooExtraChoices(cells,codes,cancelCells.toArray(new Cell[0]),width,height);
    }
    private BooExtraChoices(Cell[] cells,int[] codes,Cell[] cancelCells,int width,int height) {
        this.cells=cells; this.codes=codes; this.cancelCells=cancelCells;
        this.width=width; this.height=height;
    }
    public void move(int x,int y) {
        outside=x<0 || y<0 || x>=width || y>=height;
        if (outside) return;
        for(int i=0;i<cells.length;i++) if(cells[i].entered(x,y)) { selected=i; return; }
        for(Cell cell:cancelCells) if(cell.entered(x,y)) { selected=NONE; return; }
        // Split/inter-key gaps and edge margins keep selection, including NONE.
    }
    public boolean inOriginHalf(Cell cell) {
        return (cell.x + cell.width / 2 < width / 2)
                == (cells[0].x + cells[0].width / 2 < width / 2);
    }
    public int code() { return outside || selected==NONE ? NONE : codes[selected]; }
    public void reveal() { revealed=true; }
    public boolean revealed() { return revealed; }
    public int size() { return cells.length; }
    public Cell cell(int index) { return cells[index]; }
    public int codeAt(int index) { return codes[index]; }
    public boolean selected(int index) { return !outside && selected!=NONE && selected==index; }
}
