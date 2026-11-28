# SPDX-License-Identifier: Apache-2.0
from pathlib import Path
import re
import unittest

ROOT=Path(__file__).parent


class SymbolLabelsVisualsTest(unittest.TestCase):
    def source(self):
        return (ROOT/'BooSymbolLabels.java').read_text()

    def test_transform_is_scoped_to_next_symbols_left_half(self):
        src=self.source()
        self.assertIn('BooLayouts.isSplitLayout(',src)
        self.assertIn('getKeyboardLayoutSet()',src)
        self.assertIn('KeyboardId.ELEMENT_SYMBOLS',src)
        self.assertIn('getCode()',src)
        self.assertIn('"+-*=%!?:;,@#$₽§"',src)
        # Scope must include position as well as glyph identity: other layers and
        # the right-hand punctuation must keep their native typography.
        self.assertRegex(src,r'get(?:X|CenterX)\s*\(\s*\)\s*<[^;\n]+/\s*2')
        for mutation in ('onCodeInput','sendKeyEvent','setBounds','setX(','setY('):
            self.assertNotIn(mutation,src)

    def test_native_font_metrics_and_uniform_canvas_transform(self):
        src=self.source()
        # Keep the keyboard's own font and text size. Ink bounds are a metric,
        # not a rule that every punctuation glyph must share an ink bottom.
        for anchor in ('selectTypeface(params)','selectTextSize(params)',
                       'TypefaceUtils.getReferenceCharHeight(', 'getTextBounds('):
            self.assertIn(anchor,src)
        self.assertRegex(src,r'canvas\.translate\s*\(')
        scales=re.findall(r'canvas\.scale\s*\(\s*([^,()]+)\s*,\s*([^,()]+)\s*\)',src)
        self.assertTrue(scales,'Oversized glyphs need a cap-height scale')
        for x,y in scales:
            self.assertEqual(x.strip(),y.strip(),'Never stretch a glyph on only one axis')
        for replacement in ('canvas.drawText(', 'canvas.drawPath(', 'canvas.drawLine('):
            self.assertNotIn(replacement,src,'Transform the native drawing, do not replace it')

    def test_operator_group_and_native_typographic_punctuation_are_distinct(self):
        src=self.source()
        self.assertIn('"+-*=%"',src)
        # This early exit deliberately preserves native dots and descenders.
        native=re.search(r'if\s*\(\s*":;,"\.indexOf\([^)]*\)\s*>=\s*0\s*\)\s*(?:\{\s*)?return\s*;',src)
        self.assertIsNotNone(native)
        self.assertLess(native.start(),src.index('canvas.translate'))
        # All operators use the same measured cap frame, without imposing a
        # universal ink-bottom equality on colon, semicolon, or comma.
        self.assertRegex(src,r'\.top\s*\+\s*\w+\.bottom')
        self.assertRegex(src,r'Math\.min\s*\(\s*1(?:\.0)?f?\s*,')

    def test_generated_native_draw_is_saved_and_restored(self):
        java=ROOT/'build/source/app/src/main/java/rkr/simplekeyboard/inputmethod/keyboard'
        src=(java/'MainKeyboardView.java').read_text()
        self.assertNotIn('mBooSection',src)
        start=re.search(r'if\s*\(\s*mBooSymbolLabels\.matches\s*\(',src)
        self.assertIsNotNone(start)
        # Match the guarded block by brace depth instead of indentation or names
        # of local variables. Both normal drawing and exceptional exits restore.
        opening=src.index('{',start.start())
        depth=1;end=opening+1
        while depth and end<len(src):
            depth+=(src[end]=='{')-(src[end]=='}')
            end+=1
        self.assertEqual(depth,0)
        hook=src[opening:end]
        saved=re.search(r'\b(?:final\s+)?int\s+(\w+)\s*=\s*canvas\.save\s*\(\s*\)',hook)
        self.assertIsNotNone(saved)
        self.assertRegex(hook,r'\btry\s*\{')
        self.assertRegex(hook,r'mBooSymbolLabels\.align\s*\(')
        native=re.search(r'super\.onDrawKeyTopVisuals\s*\(\s*key\s*,\s*canvas\s*,\s*paint\s*,\s*params\s*\)',hook)
        self.assertIsNotNone(native)
        restored=re.search(r'finally\s*\{\s*canvas\.restoreToCount\s*\(\s*'+re.escape(saved.group(1))+r'\s*\)',hook)
        self.assertIsNotNone(restored)
        self.assertLess(saved.start(),native.start())
        self.assertLess(native.start(),restored.start())
        self.assertRegex(hook,r'\breturn\s*;')
        from license_notices import without_generated_notices
        self.assertEqual(without_generated_notices((java/'BooSymbolLabels.java').read_text()),self.source())


if __name__=='__main__':unittest.main()
