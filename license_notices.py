# SPDX-License-Identifier: Apache-2.0
"""Retain upstream notices, mark changes and deliver full license in the APK."""
from pathlib import Path
import re

SUFFIXES = {'.java', '.xml', '.gradle'}
MARKER = 'Modified by 2Thumbs contributors: package/branding and split-keyboard functionality; see NOTICE.'


def without_generated_notices(text):
    """For byte-golden tests only: remove exactly the inserted notice lines."""
    for line in ('// ' + MARKER + '\n', '<!-- ' + MARKER + ' -->\n',
                 '<!-- SPDX-License-Identifier: Apache-2.0 -->\n'):
        text = text.replace(line, '', 1)
    return text


def snapshot(root):
    return {p.relative_to(root): p.read_bytes() for p in root.rglob('*')
            if p.is_file() and p.suffix in SUFFIXES}


def annotate_changes(root, original):
    for path in root.rglob('*'):
        if not path.is_file() or path.suffix not in SUFFIXES:
            continue
        old = original.get(path.relative_to(root))
        data = path.read_bytes()
        if old == data:
            continue
        text = data.decode('utf-8')
        if path.suffix == '.xml':
            note = '<!-- ' + MARKER + ' -->\n'
            if old is None and 'SPDX-License-Identifier:' not in text:
                note += '<!-- SPDX-License-Identifier: Apache-2.0 -->\n'
            declaration = re.match(r'(\ufeff?<\?xml[^>]*\?>)', text)
            at = declaration.end() if declaration else 0
            text = text[:at] + ('\n' if at else '') + note + text[at:]
        else:
            text = '// ' + MARKER + '\n' + text
        path.write_text(text)
    project = Path(__file__).resolve().parent
    raw = root / 'app/src/main/res/raw'
    raw.mkdir(exist_ok=True)
    (raw / 'third_party_licenses.txt').write_text(
        (project / 'NOTICE').read_text() + '\n\n' + (project / 'LICENSE').read_text())
