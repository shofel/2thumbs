# SPDX-License-Identifier: Apache-2.0
"""Compile-time Preview identity; no relinking, signing, key or device access."""
from pathlib import Path
import re
import xml.etree.ElementTree as ET

BASE_PACKAGE = 'local.boo.keyboard'
PREVIEW_PACKAGE = BASE_PACKAGE + '.preview'
PREVIEW_LABEL = '2Thumbs Preview'
A = '{http://schemas.android.com/apk/res/android}'


def apply_preview_identity(root):
    """Rename all prepared code/resources together, retaining resource-backed labels."""
    root = Path(root)
    manifest = root/'app/src/main/AndroidManifest.xml'
    manifest_text = manifest.read_text()
    tree = ET.fromstring(manifest_text)
    assert tree.get('package') == BASE_PACKAGE, 'Preview requires ordinary prepared source'
    version = tree.get(A+'versionName')
    code = tree.get(A+'versionCode')
    minimum = tree.find('uses-sdk').get(A+'minSdkVersion')
    target = tree.find('uses-sdk').get(A+'targetSdkVersion')
    assert version and not version.endswith('.preview') and code and minimum and target
    app = tree.find('application')
    settings = next(e for e in app.findall('activity')
                    if e.get(A+'name') == '.latin.settings.SettingsActivity')
    ime = next(e for e in app.findall('service') if e.get(A+'name') == '.latin.LatinIME')
    for component in (app, settings, ime):
        assert component.get(A+'label') == '@string/english_ime_name', 'Keep labels resource-backed'
    needle = f'android:versionName="{version}"'
    assert manifest_text.count(needle) == 1
    gradle = root/'app/build.gradle'
    gradle_text = gradle.read_text()
    for field, value in (('compileSdk', target), ('minSdkVersion', minimum),
                         ('targetSdkVersion', target), ('versionCode', code),
                         ('versionName', '"'+version+'.preview"')):
        gradle_text, count = re.subn(r'(?m)^(\s*'+field+r'\s+)(?:"[^"]*"|\d+)',
                                    lambda m: m[1]+value, gradle_text)
        assert count == 1, 'Expected one Gradle '+field
    # Compute everything first: malformed identity input must not half-rename a tree.
    edits = {}
    labels = 0
    for path in root.rglob('*'):
        if not path.is_file() or path.suffix not in ('.java', '.xml', '.gradle'):
            continue
        text = gradle_text if path == gradle else path.read_text()
        if path == manifest:
            text = text.replace(needle, f'android:versionName="{version}.preview"')
            text = text.replace('android:label="2Thumbs typing test"',
                                'android:label="2Thumbs Preview typing test"')
        text = text.replace(BASE_PACKAGE, PREVIEW_PACKAGE)
        text, count = re.subn(r'(<string name="english_ime_name"[^>]*>).*?(</string>)',
                             lambda m: m[1]+PREVIEW_LABEL+m[2], text)
        labels += count
        edits[path] = text
    assert labels, 'Expected localized app-name resources'
    for path, text in edits.items():
        path.write_text(text)
