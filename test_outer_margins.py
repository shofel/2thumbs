# SPDX-License-Identifier: Apache-2.0
"""Split inset resource checks and native-formula arithmetic, not rendered acceptance."""
from pathlib import Path
import math
import tempfile
import unittest
import xml.etree.ElementTree as ET

from d_layout import NS, UNIT, GAP
from next_layout import apply_split_outer_margins

ROOT = Path(__file__).parent
L = '{' + NS + '}'
PANELS = ('boo_next', 'boo_ru', 'boo_next_symbols', 'boo_next_nav')


class OuterMarginsTest(unittest.TestCase):
    def check_panels(self, res):
        for name in PANELS:
            keyboards = list(ET.parse(res / f'kbd_{name}.xml').iter('Keyboard'))
            self.assertEqual(len(keyboards), 2, name)
            for keyboard in keyboards:
                horizontal = keyboard.get(L + 'horizontalGap', '@fraction/config_key_horizontal_gap')
                vertical = keyboard.get(L + 'verticalGap', '@fraction/config_key_vertical_gap')
                for side in ('Left', 'Right'):
                    self.assertEqual(keyboard.get(L + f'keyboard{side}Padding'), horizontal, name)
                for side in ('Top', 'Bottom'):
                    self.assertEqual(keyboard.get(L + f'keyboard{side}Padding'), vertical, name)
            self.assertEqual(keyboards[0].get(L + 'rowHeight'), '20%p')
            self.assertEqual(keyboards[0].get(L + 'verticalGap'), '@fraction/config_key_vertical_gap_5row')
            self.assertEqual(keyboards[0].get(L + 'bonusHeight'), '@fraction/config_key_bonus_height_5row')

    def test_generator_insets_all_four_panels_and_number_row_without_touching_saved(self):
        fixture = f'''<switch xmlns:latin="{NS}"><case latin:showNumberRow="true">
<Keyboard latin:rowHeight="20%p" latin:verticalGap="@fraction/config_key_vertical_gap_5row" latin:bonusHeight="@fraction/config_key_bonus_height_5row"><include latin:keyboardLayout="@xml/rows_fixture"/></Keyboard>
</case><default><Keyboard><include latin:keyboardLayout="@xml/rows_fixture"/></Keyboard></default></switch>'''
        with tempfile.TemporaryDirectory() as directory:
            res = Path(directory)
            for name in PANELS + ('boo', 'boo_symbols', 'boo_nav', 'qwerty'):
                (res / f'kbd_{name}.xml').write_text(fixture)
            apply_split_outer_margins(res)
            self.check_panels(res)
            for name in ('boo', 'boo_symbols', 'boo_nav', 'qwerty'):
                self.assertEqual((res / f'kbd_{name}.xml').read_text(), fixture)
            for name in PANELS:
                self.assertEqual(sum(e.tag == 'include' for e in ET.parse(res / f'kbd_{name}.xml').iter()), 2)

    def source(self):
        main = ROOT / 'build/source/app/src/main'
        if not main.exists():
            self.skipTest('Build once to check generated resources')
        return main

    def test_generated_margin_references_cover_both_languages_layers_and_number_row(self):
        self.check_panels(self.source() / 'res/xml')

    def test_generated_saved_and_stock_panels_keep_their_inherited_insets(self):
        res = self.source() / 'res/xml'
        for name in ('boo', 'boo_symbols', 'boo_nav', 'qwerty'):
            for keyboard in ET.parse(res / f'kbd_{name}.xml').iter('Keyboard'):
                for side in ('Left', 'Right', 'Top', 'Bottom'):
                    self.assertIsNone(keyboard.get(L + f'keyboard{side}Padding'), name)

    def test_rounding_guard_is_scoped_and_applied_before_native_base_dimensions(self):
        source = (self.source() / 'java/rkr/simplekeyboard/inputmethod/keyboard/internal/KeyboardBuilder.java').read_text()
        guard = source.split('final boolean booOuterMargins =')[1].split('final float baseWidth')[0]
        self.assertIn('BooLayouts.isSplitLayout(', guard)
        self.assertIn('keyboardAttr.getResourceId(R.styleable.Keyboard_keyboardLeftPadding, 0)', guard)
        self.assertIn('== R.fraction.config_key_horizontal_gap', guard)
        self.assertIn('(float)Math.ceil(params.mHorizontalGap) + 1', guard)
        self.assertIn('params.mLeftPadding = Math.max(params.mLeftPadding, inset)', guard)
        self.assertIn('params.mRightPadding = Math.max(params.mRightPadding, inset)', guard)
        vertical = source.split('params.mVerticalGap =')[1].split('final float baseHeight')[0]
        self.assertIn('if (booOuterMargins)', vertical)
        self.assertIn('(float)Math.ceil(params.mVerticalGap) + 1', vertical)
        self.assertIn('params.mTopPadding = Math.max(params.mTopPadding, inset)', vertical)
        self.assertIn('params.mBottomPadding = Math.max(params.mBottomPadding, inset)', vertical)

    def test_all_resource_configurations_fit_the_native_base_width_formula(self):
        # KeyboardBuilder uses width - left - right + gap for percentage cell widths.
        # This arithmetic checks fitting/ratio only; it does not execute Android layout/drawing.
        res = self.source() / 'res'
        def fractions(path):
            return {e.get('name'): float(e.text.removesuffix('%p').removesuffix('%')) / 100
                    for e in ET.parse(path).getroot().findall('fraction')}
        defaults = fractions(res / 'values/config.xml')
        configs = list(res.glob('values*/config.xml'))
        self.assertGreaterEqual(len(configs), 6)
        for path in configs:
            values = defaults | fractions(path)
            for width in (320, 411, 1080, 2400):
                gap = width * values['config_key_horizontal_gap']
                left = right = math.ceil(gap) + 1
                base = width - left - right + gap
                self.assertGreater(UNIT / 100 * base - gap, 0, path)
                # Ten cell pitches and one split exhaust the base; the last key has no trailing gap.
                last_right = left + (UNIT * 10 + GAP) / 100 * base - gap
                self.assertAlmostEqual(width - last_right, right, places=7)
                # Reproduce Key.java's independent integer edge rounding, not just float ratios.
                rounded = lambda value: math.floor(value + 0.5)
                pitch = UNIT / 100 * base
                edges = [(rounded(left + i * pitch + (GAP / 100 * base if i >= 5 else 0)),
                          rounded(left + (i + 1) * pitch - gap + (GAP / 100 * base if i >= 5 else 0)))
                         for i in range(10)]
                internal = max(edges[i + 1][0] - edges[i][1] for i in range(9) if i != 4)
                self.assertGreaterEqual(edges[0][0], internal)
                self.assertGreaterEqual(width - edges[-1][1], internal)
                self.assertTrue(all(end > start for start, end in edges))
            for rows in (4, 5):
                name = 'config_key_vertical_gap' if rows == 4 else 'config_key_vertical_gap_5row'
                self.assertGreater(values[name], 0, path)
                for height in (240, 320, 411, 600, 1000):
                    gap = height * values[name]
                    inset = math.ceil(gap) + 1
                    bonus = int(height * values['config_key_bonus_height_5row']) if rows == 5 else 0
                    for bottom_offset in (0, 37):
                        occupied = height + bonus + bottom_offset
                        base = occupied - 2 * inset + gap - bottom_offset
                        pitch = base / rows
                        edges = [(rounded(inset + i * pitch), rounded(inset + (i + 1) * pitch - gap))
                                 for i in range(rows)]
                        internal = max(edges[i + 1][0] - edges[i][1] for i in range(rows - 1))
                        self.assertGreaterEqual(edges[0][0], internal, (path, height, rows))
                        self.assertGreaterEqual(occupied - edges[-1][1], internal, (path, height, rows))
                        self.assertTrue(all(end > start for start, end in edges))


if __name__ == '__main__':
    unittest.main()
