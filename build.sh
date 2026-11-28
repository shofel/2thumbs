#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Builds an UNSIGNED developer artifact. Never reads or creates a signing key.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
case "${1:-}" in
  ''|--clean) ;;
  --help) echo 'Usage: build.sh [--clean] — build dist/2thumbs-unsigned.apk; no signing or installation.'; exit 0 ;;
  *) echo 'Usage: build.sh [--clean]' >&2; exit 2 ;;
esac
[[ $# -le 1 ]] || { echo 'Too many arguments' >&2; exit 2; }
SDK="${ANDROID_SDK_ROOT:?Provide Android SDK platform 35 and build-tools 35.0.0}"
BUILD="$ROOT/build"
REV=0ecd841a258939bae28fe482c04f2c7de7c99bcd
mkdir -p "$BUILD" "$ROOT/dist"
exec 9>"$BUILD/.lock"
flock -n 9 || { echo 'Another keyboard build is running.' >&2; exit 1; }
if [[ ! -f "$BUILD/upstream.tar.gz" ]]; then
  curl -fL "https://codeload.github.com/rkkr/simple-keyboard/tar.gz/$REV" -o "$BUILD/upstream.tar.gz.part"
  mv "$BUILD/upstream.tar.gz.part" "$BUILD/upstream.tar.gz"
fi
printf '%s  %s\n' e20f2ae4e68a8248bb9d5513851a0c9de74923179c7a8e0c8498779cc63abdf0 "$BUILD/upstream.tar.gz" | sha256sum --check --status
python3 -B "$ROOT/build_pipeline.py" "$@"
"$SDK/build-tools/35.0.0/zipalign" -c -p 4 "$BUILD/aligned.apk"
cp "$BUILD/aligned.apk" "$ROOT/dist/2thumbs-unsigned.apk"
sha256sum "$ROOT/dist/2thumbs-unsigned.apk" "$BUILD/upstream.tar.gz"
echo 'Unsigned developer artifact only. Not an installable or supported release; no signing keys accessed.'
