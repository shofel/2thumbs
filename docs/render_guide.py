#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Render the offline friend guide from the actual split-layout key positions."""
import argparse
from contextlib import contextmanager
from html import escape
from pathlib import Path
import re
import sys
import tempfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


@contextmanager
def fresh_imports():
    # -B prevents writes, not stale timestamp-pyc reads. Isolate transitive imports.
    previous = sys.pycache_prefix
    with tempfile.TemporaryDirectory(prefix='2thumbs-doc-cache-') as prefix:
        sys.pycache_prefix = prefix
        try:
            yield
        finally:
            sys.pycache_prefix = previous


with fresh_imports():
    from english_letters import QWERTY
    from russian_layout import RUSSIAN, MORE_KEYS as RUSSIAN_EXTRAS
    from semantic_symbols import LEFT, RIGHT
    from next_layout import nav_next_rows
    from d_layout import NS

LANGUAGE_CHOICES = ('EN', 'RU')


def keys_for(mode):
    if mode in ('en', 'ru'):
        return [list(row) for row in (QWERTY if mode == 'en' else RUSSIAN)]
    if mode == 'sym':
        return [list(left + right) for left, right in zip(LEFT, RIGHT)]
    if mode == 'num':
        # Do not transcribe the digit panel: read the same generator as the APK.
        rows = []
        for row in nav_next_rows():
            labels = []
            for spec in row:
                key = ET.fromstring(f'<merge xmlns:latin="{NS}">{spec}</merge>')[0]
                label = key.get('{'+NS+'}keySpec', ' ').split('|')[0]
                labels.append('⚙' if label == '!icon/settings_key' else label)
            rows.append(labels)
        return rows
    raise ValueError(mode)


def point(col, row):
    return 40 + col*58 + (32 if col >= 5 else 0), 42 + row*64


def key_cell(col, row, label, active=False, dim=False):
    if label == ' ':
        return ''
    x, y = point(col, row)
    cls = 'see' if active else 'muted' if dim else ''
    width = 3 if active else 1
    opacity = '.16' if active else '.04'
    return (f'<g class="{cls}" data-cell="{row}:{col}" data-key="{escape(label, quote=True)}" '
            f'data-dimmed="{str(dim).lower()}" opacity="{0.24 if dim else 1}">'
            f'<rect x="{x-26}" y="{y-27}" width="52" height="54" rx="8" '
            f'fill="currentColor" fill-opacity="{opacity}" stroke="currentColor" stroke-opacity=".6" stroke-width="{width}"/>'
            f'<text x="{x}" y="{y+10}" text-anchor="middle" font-size="{26 if len(label)>1 else 32}" fill="currentColor">{escape(label)}</text></g>')


def thumb(row, col, gesture):
    """Mirrored, translucent thumb silhouette; the key label remains visible."""
    x, y = point(col, row)
    side = 'left' if col < 5 else 'right'
    mirror = 1 if side == 'left' else -1
    return (f'<g class="see" data-thumb="{side}" data-gesture="{gesture}">'
            f'<g transform="translate({x} {y}) scale({mirror} 1)">'
            '<path d="M -31 60 C -31 41 -24 27 -21 12 L -19 -3 C -17 -17 -9 -24 2 -23 '
            'C 14 -22 21 -12 20 1 L 17 20 C 17 35 15 47 17 60 Z" '
            'fill="currentColor" fill-opacity=".13" stroke="currentColor" stroke-opacity=".6" stroke-width="2"/>'
            '<path d="M -10 1 L -9 -7 Q 0 -16 10 -6 L 10 2 Q 0 7 -10 1 Z" '
            'fill="none" stroke="currentColor" stroke-opacity=".5" stroke-width="1.5"/></g>'
            f'<circle cx="{x}" cy="{y}" r="23" fill="none" stroke="currentColor" '
            f'stroke-width="2" stroke-dasharray="{"4 4" if gesture == "tap" else "none"}"/></g>')


def keyboard(mode='en', *, active=(), held=(), fingers=(), output='', overlays=None, language='en', slide=None, chooser=False, motion='tap'):
    """All markers use physical cells; overlays change labels, never geometry."""
    rows = keys_for(mode)
    if chooser:
        rows[0][1:3] = list(LANGUAGE_CHOICES)
    back = 'АБВ' if language == 'ru' else 'ABC'
    rows.append([' ', ' ', '⇧' if mode in ('en', 'ru') else ' ',
                 back if mode == 'num' else 'NUM', back if mode == 'sym' else 'SYM', '↵', '␣', '⌫', ' ', ' '])
    for (row, col), label in (overlays or {}).items():
        rows[row][col] = label
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" role="img" viewBox="0 0 640 345" style="width:100%;height:auto;display:block">',
             f'<title>{escape(output or mode + " keyboard")}</title>']
    busy = {c >= 5 for r, c in held if r == 3}
    for r, row in enumerate(rows):
        for c, label in enumerate(row):
            parts.append(key_cell(c, r, label, (r, c) in active or (r, c) in held,
                                  (c >= 5) in busy and (r, c) not in held))
    for r, c in held:
        x, y = point(c, r)
        parts.append(f'<g class="see"><rect x="{x-25}" y="{y+17}" width="50" height="8" rx="4" fill="currentColor"/></g>')
    if slide:
        start, end = slide
        x, y = point(start[1], start[0]); xx, yy = point(end[1], end[0])
        dx = 1 if xx > x else -1
        parts.append(f'<g class="see" fill="none" stroke="currentColor" stroke-width="4"><path d="M{x},{y-34} L{xx},{yy-34}"/>'
                     f'<path d="M{xx-dx*10},{yy-38} L{xx},{yy-34} L{xx-dx*10},{yy-25}"/></g>')
    for r, c in sorted(set(fingers) | set(held)):
        gesture = 'hold' if (r, c) in held else 'swipe' if slide else motion
        parts.append(thumb(r, c, gesture))
        cue = {'hold': 'HOLD ↓ · keep down', 'tap': 'TAP ↓↑ · touch + lift',
               'swipe': 'SWIPE · keep contact'}[gesture]
        side = 'LEFT' if c < 5 else 'RIGHT'
        parts.append(f'<text class="see" x="{150 if c < 5 else 490}" y="296" '
                     f'text-anchor="middle" fill="currentColor" font-size="14">{side} · {cue}</text>')
    parts.append(f'<text x="320" y="326" text-anchor="middle" fill="currentColor" font-size="26">{escape(output)}</text></svg>')
    return ''.join(parts)


def frame(caption, mode='en', **options):
    diagram = keyboard(mode, **options)
    return ('<figure style="margin:0;min-width:0"><figcaption><strong>' + escape(caption)
            + '</strong></figcaption>' + diagram
            + '<details style="max-width:100%;overflow:auto"><summary>Larger view ↔</summary>'
            + '<div style="width:640px">' + diagram + '</div></details></figure>')


def frames(*items):
    return '<div class="grid" style="grid-template-columns:repeat(auto-fit,minmax(min(100%,380px),1fr))">' + ''.join(items) + '</div>'


def flow(*items):
    return '<div class="flow"><div class="row">' + '<span class="arr">→</span>'.join(
        f'<span class="node">{escape(item)}</span>' for item in items) + '</div></div>'


def section(title, content, expected):
    return '<li><h2>' + title + '</h2>' + content + '<p class="see"><strong>You should see:</strong> ' + expected + '</p></li>'


def render():
    # The existing public plan carries the unchanged house CSS; no private kit text.
    style = re.search(r'^<style>.*?</style>', (ROOT/'release-promotion-plan.html').read_text(), re.M | re.S).group()
    parts = ['<!doctype html>\n<!-- SPDX-License-Identifier: Apache-2.0; generated by docs/render_guide.py -->\n',
             '<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
             '<title>2Thumbs — a visual field guide</title>', style, '</head><body><main>',
             '<header><p class="muted">2Thumbs · experimental Android keyboard · English QWERTY + Russian</p>',
             '<h1>Meet 2Thumbs. Start with the moves that make it different.</h1></header>',
             '<section class="card pass"><strong>I matched these diagrams to the layout source.</strong><p>Two split halves. Six thumb controls. Borrow a layer, type, let go.</p></section>',
             '<section class="card pending"><strong>No supported signed APK is published yet; phone behavior is not checked.</strong><p>Keep a familiar keyboard enabled. Try only harmless sample text; stop if typing hurts. Android 7.0 or newer.</p></section>',
             '<section class="card info"><h2>Read the pictures</h2>',
             flow('Transparent thumb + LEFT / RIGHT = which hand', 'TAP ↓↑ = touch then lift', 'HOLD ↓ = keep down'),
             flow('Solid ring + underline = held key', 'Dimmed half = occupied by the held thumb', 'Arrow = same-thumb swipe', 'Bottom line = result'),
             '<p class="muted">Illustrations, not screenshots. Key positions match the split layouts; letter case and the Enter action can vary with the app.</p></section>',
             '<details><summary>Before starting: install → enable → select</summary>',
             '<p>No official APK download is available. These instructions are for someone who already received a signed build from a maintainer they trust. Ask that maintainer for the signing-certificate fingerprint and matching source. See the <a href="https://github.com/shofel/2thumbs/blob/main/DEVELOPMENT.md#signing-installation-and-updates">signing and update notes</a>. An unsigned developer APK cannot be installed.</p>',
             flow('Ask the sender for a trusted signed APK', 'Install only if you choose', 'Android Settings: search “On-screen keyboard”'),
             flow('Enable 2Thumbs', 'Keep familiar keyboard enabled', 'Tap a text field'),
             flow('System keyboard-picker icon or switch-keyboard notification', 'Select 2Thumbs'),
             flow('For this keyboard’s settings', 'Open the 2Thumbs app', 'Preferences'),
             '<p class="muted">Android labels and picker placement vary by phone/version. This page does not install or activate anything.</p></details>',
             '<ol class="steps">']
    parts.append(section('Switch languages',
        frames(frame('① RIGHT thumb: hold Space until NUM appears', 'en', active=((3, 6),), fingers=((3, 6),), motion='hold', output='Keep the right thumb down'),
               frame('② LEFT thumb: tap RU; right keeps holding', 'num', held=((3, 6),), fingers=((0, 2),), active=((0, 2),), output='Left side remains available'),
               frame('③ Lift the language thumb, then release Space', 'ru', language='ru', output='Russian letters'))
        + flow('Space held → tap RU → release', 'Space held → tap EN → release')
        + flow('Language selected + Space still held', 'Letters + EN/RU', 'Release Space → full alphabet')
        + flow('Alternative: quick NUM tap AND LIFT', 'Then tap EN / RU')
        + '<p>Open keyboard settings: quickly tap and lift NUM, then tap the gear (⚙) beside EN/RU. '
          'It opens this keyboard app’s settings, not Android’s keyboard list. '
          'Alternatively, hold Space with the right thumb and tap the gear with the left. '
          'The gear is on NUM; the temporary alphabet showing EN/RU after a held language switch is unchanged.</p>'
        + flow('Quick NUM tap AND LIFT, or hold right Space', 'Touch EN → slide right onto the RU cell → lift', 'QWERTY ↔ Dvorak; saved')
        + '<p>A normal tap on EN still selects your saved English arrangement. To toggle it, slide from EN onto the adjacent RU cell and lift; '
          'this chooses the extra action, not Russian. The gesture works immediately. After 500 ms, the RU cell shows the target name '
          '(Dvorak or QWERTY). Slide back to EN for ordinary English selection, or lift outside the keyboard to cancel. '
          'The same gesture works on the temporary EN/RU alphabet while Space remains held; release Space afterwards.</p>'
        + flow('Alternatively: open the 2Thumbs app', '2Thumbs layouts', 'QWERTY Split or Dvorak Split')
        + '<p>Both choices are in the same app. The choice is saved; EN returns to it after Russian or a reboot. '
          'QWERTY is the default in the normal build. These diagrams show QWERTY; Dvorak has different letter positions, '
          'but the same controls and gestures. The layouts menu offers only QWERTY Split, Dvorak Split and Russian Split; '
          'the stock language/layout menus are hidden. Existing saved settings are kept, so previously enabled stock layouts can still appear when cycling.</p>'
        + '<p class="muted">A held control occupies its own half. Do not hold left NUM and try to start another left-side touch on EN/RU.</p>',
        'the selected alphabet: your saved QWERTY or Dvorak arrangement for EN, Russian for RU.'))
    parts.append(section('Borrow numbers or symbols — no trip back',
        frames(frame('① Hold NUM; tap 7 with the other thumb', 'num', held=((3, 3),), fingers=((0, 6),), active=((0, 6),), output='7'),
               frame('② Lift the 7 finger; release NUM', 'en', output='7 · back to letters'),
               frame('Same move: hold SYM, tap !, release', 'sym', held=((3, 4),), fingers=((2, 5),), active=((2, 5),), output='! → back to letters'))
        + flow('Keep layer thumb down', 'Tap with the OTHER thumb', 'Lift typing thumb', 'Release layer thumb')
        + flow('✓ Layer finger stays on its key', '✗ Do not slide that finger to a character'),
        'the digit or symbol, then your previous layer when the hold ends.'))
    parts.append(section('The same layers, from either side',
        frames(frame('Hold Space → numbers', 'num', held=((3, 6),), fingers=((3, 6),), output='Same layer as holding NUM'),
               frame('Hold Enter → symbols', 'sym', held=((3, 5),), fingers=((3, 5),), output='Same layer as holding SYM'),
               frame('Hold Backspace → Shift', 'en', held=((3, 7),), fingers=((3, 7),), overlays={(r,c): v.upper() for r,row in enumerate(QWERTY) for c,v in enumerate(row) if v.isalpha()}, output='Same case modifier as holding ⇧'))
        + flow('Press right control and keep down', 'Tap a key with the OTHER finger', 'Lift key finger', 'Release control')
        + flow('Second finger → hold active now', 'Or wait for the layer/case first')
        + flow('Hold + letter/digit/symbol', 'No ␣ / ↵ / ⌫ action', 'Right holds never latch')
        + '<div class="grid" style="grid-template-columns:repeat(auto-fit,minmax(min(100%,380px),1fr))">' + flow('On NUM: hold Space', 'Letters temporarily', 'Release → NUM')
        + flow('On SYM: hold Enter', 'Letters temporarily', 'Release → SYM') + '</div>',
        'NUM/Space and SYM/Enter borrowing the same layers; Shift/Backspace borrowing capitals.'))
    parts.append(section('Want to stay? Tap a layer instead',
        frames(frame('① Quickly tap and lift NUM', 'en', active=((3, 3),), fingers=((3, 3),), output='Tap, do not hold'),
               frame('② Type several digits without holding a layer key', 'num', output='789'),
               frame('③ Quickly tap ABC to return', 'num', active=((3, 3),), fingers=((3, 3),), output='ABC → letters'))
        + flow('Isolated tap: under 200 ms (0.2 s)', 'Panel stays; no fingers held')
        + flow('NUM → digits → ABC', 'SYM → symbols → ABC', 'Russian return label: АБВ'),
        'the panel stays open after a quick isolated tap, until you tap its return key.'))
    parts.append(section('The everyday controls',
        frames(frame('Tap Space / Enter / Backspace', 'en', active=((3, 5), (3, 6), (3, 7)), output='␣ insert · ↵ action · ⌫ erase'),
               frame('Tap ⇧, then a letter', 'en', active=((3, 2),), fingers=((3, 2),), output='One next-letter case change'),
               frame('Quickly double-tap ⇧ for Caps', 'en', active=((3, 2),), output='CAPS · tap ⇧ again to unlock'))
        + flow('⇧ tap: under 200 ms (0.2 s)', 'Tap ⇧: a ↔ A')
        + flow('↵ = Return / Send / Search / Next', 'Hold ⌫: Shift, not repeat-delete'),
        'a normal space/action/deletion on a tap, and case changes without changing punctuation.'))
    parts.append(section('Extra characters: swipe straight to ё',
        frames(frame('① Touch е and start swiping LEFT immediately', 'ru', language='ru', active=((0, 4),), fingers=((0, 4),), motion='swipe', output='No hold or wait required'),
               frame('② SAME thumb slides onto ё', 'ru', language='ru', active=((0, 3),), overlays={(0, 3): RUSSIAN_EXTRAS['е']}, fingers=((0, 3),), slide=((0, 4), (0, 3)), output='Left neighbour: к → ё'),
               frame('③ Lift on ё to choose it', 'ru', language='ru', output='ё'))
        + flow('Touch е → swipe left → lift', 'е → ё', 'ь → ъ', 'ж → э', 'Shift first → Ё / Ъ / Э')
        + flow('Optional: wait 500 ms (half a second) → labels', 'A known swipe needs NO waiting')
        + '<p>Show special characters is OFF by default in Preferences; a saved ON stays ON. '
          'This setting controls ordinary secondary-character hints, not these split extra-character swipes or their fixed label-reveal timing.</p>'
        + flow('Stay in place + lift → е', 'Lift outside keyboard → cancel', 'SYM: - → — / _'),
        'ё inserted, then the ordinary Russian layout restored.'))
    parts.append('</ol><details><summary>Optional: move the cursor with a Space swipe</summary>'
                 + flow('Space swipe cursor move → ON by default', 'Open 2Thumbs app → Preferences to change it', 'Saved OFF stays OFF')
                 + flow('One simple way', 'Touch Space and slide promptly'))
    parts.append(frames(frame('Touch Space; start moving promptly', 'en', fingers=((3, 6),), motion='swipe', output='Try a short horizontal slide'),
                        frame('Slide left or right, then lift', 'en', fingers=((3, 5),), slide=((3, 6), (3, 5)), output='ab|cd → a|bcd')))
    parts.append(flow('Gesture enabled + early horizontal slide', 'Cursor moves; no space is typed')
                 + flow('Delete swipe → ON by default', 'Touch Backspace and slide left promptly', 'Select text to delete; lift to delete it')
                  + '<p class="muted">Both swipe defaults apply only when no value is saved. An explicitly saved OFF remains OFF. '
                  'The active layouts do not contain arrow keys, Home/End, clipboard tools or a touchpad. Swipe behavior depends on settings and the destination app.</p></details>')
    parts.append('<section class="card info"><h2>Keep a way back</h2>'
                 + flow('Tap a text field', 'System keyboard-picker icon or switch-keyboard notification', 'Select your familiar keyboard')
                 + flow('Optional afterwards', 'Android Settings → On-screen keyboard', 'Disable/remove the trial')
                 + '<p class="muted">This page does not install or activate anything. The usual Android keyboard warning still applies; no security or comfort guarantee is claimed.</p></section>')
    parts.append('<p class="decision">Send feedback: which diagram, what you tried, and what appeared?</p>')
    parts.append('<details><summary>Evidence and limits</summary><p>Guide source: <a href="https://github.com/shofel/2thumbs">2Thumbs public repository</a>. '
                 'Diagrams are generated from the QWERTY, Russian, NUM and symbol generators; they are not device captures. '
                 'Control behavior: <a href="https://github.com/shofel/2thumbs/blob/main/BooLayerHolds.java">layer ownership</a>, '
                 '<a href="https://github.com/shofel/2thumbs/blob/main/BooShiftState.java">case policy</a>, '
                 '<a href="https://github.com/shofel/2thumbs/blob/main/BooExtraChoices.java">extra-character selection</a> and '
                 '<a href="https://github.com/shofel/2thumbs/blob/main/layer_pointer.py">contact and swipe routing</a>.</p>'
                 '<p>Dedicated layer taps latch only when isolated and shorter than 200 ms. Alternative labels appear after 500 ms; a known fast slide works before labels. '
                 'Right-control holds use the configured hold timeout or a second contact. These are different mechanisms.</p>'
                 '<p>Browser-rendered appearance, device behavior, accessibility, installed signer/update compatibility, whole-device security and full CI are <strong>not checked</strong>. '
                 'The app declares VIBRATE, not INTERNET; Android backup is enabled. This is not a complete privacy audit. '
                 'No typing-speed, safety or medical advantage is established.</p></details>'
                 '<footer>I will not change your enabled keyboard or send anything from this page. You choose whether to try the experimental build.</footer>'
                 '</main></body></html>\n')
    return '\n'.join(parts)


def main(argv=None):
    with fresh_imports():
        from docs.readme import outputs, stale_files
    parser = argparse.ArgumentParser(description='Generate README, offline guide and README SVGs together.')
    parser.add_argument('--check', action='store_true', help='Fail on stale/missing files without writing.')
    args = parser.parse_args(argv)
    expected = outputs(render())
    if args.check:
        stale = stale_files(ROOT, expected)
        if stale:
            print('Stale documentation: ' + ', '.join(stale), file=sys.stderr)
            print('Run python3 -B docs/render_guide.py; remove any obsolete guide-*.svg assets.', file=sys.stderr)
            return 1
        print(f'Documentation in sync: README, offline HTML and {len(expected)-2} SVG diagrams.')
        return 0
    for name, text in expected.items():
        path = ROOT/name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    print(f'Generated {len(expected)} documentation files. Run with --check to verify.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
