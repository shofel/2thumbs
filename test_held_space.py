# SPDX-License-Identifier: Apache-2.0
"""Compile real prepared PointerTracker methods against a bounded host-only fixture.

Android view/editor boundaries are fakes. No ADB or phone experience testing.
"""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).parent
POINTER = ROOT / 'build/source/app/src/main/java/rkr/simplekeyboard/inputmethod/keyboard/PointerTracker.java'


def method(source, signature):
    start = source.index(signature)
    opening = source.index('{', start)
    depth = 1
    end = opening + 1
    while depth:
        depth += (source[end] == '{') - (source[end] == '}')
        end += 1
    return source[start:end]


def input_methods(source, signatures):
    """Keep real visual cleanup; fake only the new Android redraw boundary.

    Input-only fixtures predate the held-half DrawingProxy callback. Dimming
    tests compile that callback against their own recording drawing proxy.
    """
    native = '\n'.join(method(source, signature) for signature in
                       (*signatures, 'private void clearBooHeldHalf()'))
    return ('private int mBooDownWidth;\n'
            'private void onBooHeldHalfChanged() {}\n' + native.replace(
                'sDrawingProxy.onBooHeldHalfChanged();', 'onBooHeldHalfChanged();'))


class HeldSpaceTest(unittest.TestCase):
    def test_prepared_native_move_release_and_cancel(self):
        self.assertIsNotNone(shutil.which('javac'), 'Java toolchain required')
        source = POINTER.read_text()
        signatures = (
            'private void promoteBooHold(', 'private void cancelBooHold(',
            'private void onMoveEvent(', 'private void onMoveEventInternal(',
            'private void onUpEventInternal(', 'public void cancelTrackingForAction()',
        )
        native = input_methods(source, signatures)
        fixture = (ROOT / 'test-support/SpacePointerHarness.java.in').read_text()
        fixture = fixture.replace('/* NATIVE_METHODS */', 'private boolean mBooThumbOwner;\n'+native)
        with tempfile.TemporaryDirectory(prefix='held-space-') as temporary:
            tmp = Path(temporary)
            harness = tmp / 'SpacePointerHarness.java'
            harness.write_text(fixture)
            policies = [str(ROOT / name) for name in ('BooDualRole.java', 'BooLayerHolds.java', 'BooShiftState.java', 'BooExtraChoices.java')]
            subprocess.run(['javac', '--release', '11', '-d', str(tmp), *policies, str(harness)], check=True)
            result = subprocess.run(['java', '-cp', str(tmp), 'SpacePointerHarness'], check=True,
                                    capture_output=True, text=True)
            self.assertIn('PASS: prepared native Space', result.stdout)
            print(result.stdout.strip())


if __name__ == '__main__':
    unittest.main()
