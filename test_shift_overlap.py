# SPDX-License-Identifier: Apache-2.0
"""Compile real native contact methods with shipped state/queue and fake Android edges."""
from pathlib import Path
import os
import subprocess
import tempfile
import unittest
from test_held_space import method

ROOT = Path(__file__).parent
POINTER = ROOT / 'build/source/app/src/main/java/rkr/simplekeyboard/inputmethod/keyboard/PointerTracker.java'


class ShiftOverlapTest(unittest.TestCase):
    def test_prepared_letter_down_capture_and_queued_release(self):
        source = POINTER.read_text()
        signatures = (
            'private boolean isSameBooLetter(',
            'private boolean callListenerOnPressAndCheckKeyboardLayoutChange(',
            'private Key onDownKey(', 'private Key onMoveToNewKey(', 'private Key onMoveKey(',
            'private void processDraggingFingerInToNewKey(',
            'private void onDownEventInternal(', 'private void onUpEvent(',
            'public void onPhantomUpEvent(', 'private void onUpEventInternal(',
            'public void cancelTrackingForAction()', 'private void cancelBooHold(',
            'private boolean isMajorEnoughMoveToBeOnNewKey(', 'private void detectAndSendKey(',
        )
        native = '\n'.join(method(source, signature) for signature in signatures)
        fixture = (ROOT / 'test-support/ShiftPointerHarness.java.in').read_text()
        fixture = fixture.replace('/* NATIVE_METHODS */', 'private boolean mBooThumbOwner;\n'+native)
        sdk = Path(os.environ['ANDROID_SDK_ROOT']) / 'platforms/android-35/android.jar'
        with tempfile.TemporaryDirectory(prefix='shift-overlap-') as temporary:
            tmp = Path(temporary)
            harness = tmp / 'ShiftPointerHarness.java'
            harness.write_text(fixture)
            cp = os.pathsep.join((str(ROOT / 'build/classes'), str(sdk)))
            subprocess.run(['javac', '--release', '11', '-cp', cp, '-d', str(tmp), str(harness)], check=True)
            result = subprocess.run(['java', '-cp', os.pathsep.join((str(tmp), cp)), 'ShiftPointerHarness'],
                                    capture_output=True, text=True)
            self.assertEqual(0, result.returncode, result.stderr)
            self.assertIn('PASS: prepared native overlapping Shift', result.stdout)
            print(result.stdout.strip())
            # Independent negative controls must compile and fail behavior, not just wiring.
            policy = (ROOT / 'BooShiftState.java').read_text()
            old_down = method(policy, 'public void letterPressed(')
            no_claim = policy.replace(old_down, 'public void letterPressed(boolean allCharacters) {}')
            manual_only = policy.replace(old_down, '''public void letterPressed(boolean allCharacters) {
                if (oneShot) { oneShot = false; suppressAuto = true; }
            }''')
            old_capture = fixture.replace(
                'if (!isSameBooLetter(key, getKeyOn(x, y))) key = onDownKey(x, y);',
                'key = onDownKey(x, y);')
            self.assertNotEqual(fixture, old_capture)
            for name, filename, text, failure in (
                ('commit-only', 'BooShiftState.java', no_claim, 'Ad != AD'),
                ('owner-rehit', 'ShiftPointerHarness.java', old_capture, 'Ad != ad'),
                ('v36-manual-only', 'BooShiftState.java', manual_only, 'Ab != AB'),
            ):
                mutant = tmp / name
                mutant.mkdir()
                mutation = mutant / filename
                mutation.write_text(text)
                subprocess.run(['javac', '--release', '11', '-cp', cp, '-d', str(mutant), str(mutation)], check=True)
                result = subprocess.run(['java', '-cp', os.pathsep.join((str(mutant), str(tmp), cp)),
                                         'ShiftPointerHarness'], capture_output=True, text=True)
                self.assertNotEqual(0, result.returncode, name + ' unexpectedly passed')
                self.assertIn(failure, result.stderr, name)
            print('PASS: old commit-only consumption, owner re-hit and v36 automatic-capitalization defect independently rejected.')


if __name__ == '__main__':
    unittest.main()
