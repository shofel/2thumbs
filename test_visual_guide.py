# SPDX-License-Identifier: Apache-2.0
"""Offline guide contract: generated keys, six main steps, no remote assets."""
from html.parser import HTMLParser
from pathlib import Path
import re
import unittest
import xml.etree.ElementTree as ET

from docs.render_guide import render, keys_for, keyboard, ROOT
from english_letters import QWERTY
from russian_layout import RUSSIAN
from semantic_symbols import LEFT, RIGHT


class Assets(HTMLParser):
    def __init__(self):
        super().__init__()
        self.external_assets = []
        self.scripts = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'script':
            self.scripts.append(attrs)
        if tag in ('img', 'script', 'iframe', 'link', 'audio', 'video', 'source'):
            self.external_assets.append((tag, attrs))
        for name, value in attrs.items():
            if name.startswith('on'):
                self.scripts.append((name, value))


class VisualGuideTest(unittest.TestCase):
    def test_committed_guide_matches_generator_and_public_house_style(self):
        text = (ROOT/'docs/visual-guide.html').read_text()
        self.assertEqual(text, render(), 'Run python3 -B docs/render_guide.py')
        style = lambda s: re.search(r'^<style>.*?</style>', s, re.M | re.S).group()
        self.assertEqual(style(text), style((ROOT/'release-promotion-plan.html').read_text()))
        assets = Assets()
        assets.feed(text)
        self.assertEqual(assets.external_assets, [])
        self.assertEqual(assets.scripts, [])
        self.assertNotRegex(text, r'url\s*\(|@import')

    def test_agreed_feature_order_six_main_steps_and_svg_integrity(self):
        text = render()
        titles = ['Switch languages', 'Borrow numbers or symbols', 'The same layers',
                  'Want to stay?', 'The everyday controls', 'Extra characters:',
                  'Optional: move the cursor']
        positions = [text.index(title) for title in titles]
        self.assertEqual(positions, sorted(positions))
        self.assertEqual(text.count('<li><h2>'), 6)
        self.assertEqual(text.count('<strong>You should see:</strong>'), 6)
        diagrams = re.findall(r'<svg\b.*?</svg>', text, re.S)
        self.assertEqual(len(diagrams), 40)  # 20 frames, each with a larger view.
        self.assertEqual(text.count('<summary>Larger view ↔</summary>'), 20)
        self.assertIn('under 200 ms (0.2 s)', text)
        self.assertIn('500 ms (half a second)', text)
        self.assertIn('Open the 2Thumbs app', text)
        for svg in diagrams:
            root = ET.fromstring(svg)
            self.assertEqual(root.get('viewBox'), '0 0 640 345')
            self.assertIsNotNone(root.find('{http://www.w3.org/2000/svg}title'))

    def test_diagrams_use_actual_rows_with_no_invented_navigation_keys(self):
        self.assertEqual(keys_for('en'), [list(row) for row in QWERTY])
        self.assertEqual(keys_for('ru'), [list(row) for row in RUSSIAN])
        self.assertEqual(keys_for('sym'), [list(l+r) for l, r in zip(LEFT, RIGHT)])
        num = keys_for('num')
        self.assertEqual(num[0][1:3], ['EN', 'RU'])
        self.assertEqual([row[5:] for row in num], [list('-789:'), list('/456.'), list('0123,')])
        self.assertEqual(num[0][3], '⚙')
        self.assertTrue(all(c in ' ENRU⚙0123456789-:./,' for row in num for label in row for c in label))
        self.assertIn('do not contain arrow keys', render())
        self.assertIn('Space swipe cursor move → ON by default', render())
        self.assertIn('Delete swipe → ON by default', render())
        self.assertIn('Saved OFF stays OFF', render())
        self.assertIn('Space swipe cursor move', render())

    def test_transparent_oriented_thumbs_and_distinct_tap_hold_swipe_cues(self):
        ns = '{http://www.w3.org/2000/svg}'
        root = ET.fromstring(keyboard('num', held=((3, 6),), fingers=((0, 2),)))
        thumbs = {g.get('data-thumb'): g for g in root.iter(ns+'g') if g.get('data-thumb')}
        self.assertEqual(set(thumbs), {'left', 'right'})
        self.assertEqual(thumbs['left'].get('data-gesture'), 'tap')
        self.assertEqual(thumbs['right'].get('data-gesture'), 'hold')
        for side, mirror in [('left', 1), ('right', -1)]:
            transform = thumbs[side].find(ns+'g').get('transform')
            self.assertIn(f'scale({mirror} 1)', transform)
            pad = next(thumbs[side].iter(ns+'path'))
            self.assertGreater(float(pad.get('fill-opacity')), 0)
            self.assertLess(float(pad.get('fill-opacity')), .3)
        xml = ET.tostring(root, encoding='unicode')
        self.assertIn('LEFT · TAP ↓↑', xml)
        self.assertIn('RIGHT · HOLD ↓', xml)
        self.assertEqual(len(thumbs), 2)
        swipe = ET.fromstring(keyboard('ru', fingers=((0, 3),), slide=((0, 4), (0, 3))))
        self.assertEqual(next(g for g in swipe.iter(ns+'g') if g.get('data-thumb')).get('data-gesture'), 'swipe')

    def test_only_held_control_half_dims_including_its_language_selectors(self):
        ns = '{http://www.w3.org/2000/svg}'
        for mode, col in [('en', 2), ('num', 3), ('sym', 4), ('sym', 5), ('num', 6), ('en', 7)]:
            with self.subTest(mode=mode, col=col):
                root = ET.fromstring(keyboard(mode, held=((3, col),)))
                for g in root.iter(ns+'g'):
                    if not g.get('data-cell'):
                        continue
                    row, c = map(int, g.get('data-cell').split(':'))
                    dim = (c >= 5) == (col >= 5) and (row, c) != (3, col)
                    self.assertEqual(g.get('data-dimmed'), str(dim).lower())
                    self.assertEqual(float(g.get('opacity')), .24 if dim else 1)
        for options in [{}, {'fingers': ((3, 6),), 'motion': 'hold'},
                        {'fingers': ((0, 4),), 'motion': 'swipe'}]:
            self.assertNotIn('data-dimmed="true"', keyboard(**options))

    def test_language_gesture_uses_opposite_half_and_extra_swipe_has_no_wait(self):
        text = render()
        self.assertIn('RIGHT thumb: hold Space until NUM appears', text)
        self.assertIn('LEFT thumb: tap RU; right keeps holding', text)
        self.assertNotIn('Keep NUM down; tap RU', text)
        self.assertIn('quick NUM tap AND LIFT', text)
        section = text.split('Extra characters:')[1].split('</li>')[0]
        self.assertIn('start swiping LEFT immediately', section)
        self.assertIn('No hold or wait required', section)
        self.assertIn('Optional: wait 500 ms', section)
        self.assertNotIn('hold → slide', section)
        optional = text.split('Optional: move the cursor')[1].split('Keep a way back')[0]
        self.assertIn('data-gesture="swipe"', optional)
        self.assertNotIn('data-gesture="tap"', optional)
        self.assertNotIn('hands-free', text)

    def test_yo_replaces_actual_left_neighbour_and_auxiliary_labels_match_language(self):
        text = keyboard('ru', overlays={(0, 3): 'ё'}, language='ru')
        root = ET.fromstring(text)
        namespace = '{http://www.w3.org/2000/svg}'
        cell = lambda tree, pos: next(g for g in tree.iter(namespace+'g') if g.get('data-cell') == pos)
        self.assertEqual(cell(root, '0:3').get('data-key'), 'ё')
        self.assertEqual(cell(root, '0:4').get('data-key'), 'е')
        for mode, col in [('num', 3), ('sym', 4)]:
            for language, label in [('en', 'ABC'), ('ru', 'АБВ')]:
                root = ET.fromstring(keyboard(mode, language=language))
                self.assertEqual(cell(root, f'3:{col}').get('data-key'), label)


if __name__ == '__main__':
    unittest.main()
