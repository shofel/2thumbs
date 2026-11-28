# SPDX-License-Identifier: Apache-2.0
from pathlib import Path
from d_layout import patch


def apply_thumb_visuals(main):
    java=main/'java/rkr/simplekeyboard/inputmethod/keyboard'
    for name in ('BooThumbs.java', 'BooSymbolLabels.java'):
        (java/name).write_text(Path(__file__).with_name(name).read_text())
    view=java/'MainKeyboardView.java'
    patch(view,'    private final BooTouchpad mBooTouchpad = new BooTouchpad();',
          '    private final BooTouchpad mBooTouchpad = new BooTouchpad();\n'
          '    private final BooThumbs mBooThumbs = new BooThumbs();\n'
          '    private final BooSymbolLabels mBooSymbolLabels = new BooSymbolLabels();')
    patch(view,'        if (key.getCode() == BooDrag.TOUCHPAD_CODE) return;',
          '        if (key.getCode() == BooDrag.TOUCHPAD_CODE) return;\n'
          '        if (mBooThumbs.draw(getKeyboard(), key, canvas, getKeyDrawParams())) return;')
    patch(view, '        super.onDrawKeyTopVisuals(key, canvas, paint, params);', '''        if (mBooSymbolLabels.matches(getKeyboard(), key)) {
            final int saved = canvas.save();
            try {
                mBooSymbolLabels.align(key, canvas, params);
                super.onDrawKeyTopVisuals(key, canvas, paint, params);
            } finally {
                canvas.restoreToCount(saved);
            }
            return;
        }
        super.onDrawKeyTopVisuals(key, canvas, paint, params);''')
