#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Full validation entry point for CI. No signing, device access or uploads.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
python3 -B docs/render_guide.py --check
python3 -B -m unittest -v test_visual_guide test_documentation
: "${ANDROID_SDK_ROOT:?Provide Android platform 35 and build-tools 35.0.0}"
bash build.sh --clean
bash build.sh --clean --layout dvorak
bash build.sh --clean --preview
bash build.sh --clean --preview --layout dvorak
python3 -B -m unittest -v test_*.py
mkdir -p build/host-tests
cp="build/classes:$ANDROID_SDK_ROOT/platforms/android-35/android.jar"
suites='KeyboardStateTest BooDragTest MomentaryQueueTest SymbolsKeySpecTest LayerPolicyTest ShiftPolicyTest BooExtraChoicesTest'
sources=''
for suite in $suites; do sources="$sources $suite.java"; done
javac --release 11 -cp "$cp" -d build/host-tests test-support/android/text/TextUtils.java $sources
for suite in $suites; do java -cp "build/host-tests:$cp" "$suite"; done
RUN_ANDROID_BUILD_TESTS=1 python3 -B -m unittest -v test_build_integration test_preview.PreviewIsolationTest
