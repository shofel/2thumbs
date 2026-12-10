#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Builds an UNSIGNED developer artifact. Never reads or creates a signing key.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
usage() { echo 'Usage: build.sh [--clean] [--layout qwerty|dvorak] [--preview] [--release] — unsigned only; no signing or installation.'; }
LAYOUT=qwerty
LAYOUT_SET=false
CLEAN=false
PREVIEW=false
RELEASE=false
while [[ $# -gt 0 ]]; do
  case "$1" in
    --clean) [[ "$CLEAN" == false ]] || { usage >&2; exit 2; }; CLEAN=true; shift ;;
    --preview) [[ "$PREVIEW" == false ]] || { usage >&2; exit 2; }; PREVIEW=true; shift ;;
    --release) [[ "$RELEASE" == false ]] || { usage >&2; exit 2; }; RELEASE=true; shift ;;
    --layout)
      [[ $# -ge 2 && "$LAYOUT_SET" == false ]] || { usage >&2; exit 2; }
      case "$2" in qwerty|dvorak) LAYOUT="$2" ;; *) usage >&2; exit 2 ;; esac
      LAYOUT_SET=true; shift 2 ;;
    --help) usage; exit 0 ;;
    *) usage >&2; exit 2 ;;
  esac
done
if [[ "$PREVIEW" == true && "$RELEASE" == true ]]; then usage >&2; exit 2; fi
ARGS=(--layout "$LAYOUT")
[[ "$CLEAN" == false ]] || ARGS+=(--clean)
ARTIFACT=2thumbs-unsigned.apk
VARIANT_BUILD="$ROOT/build"
if [[ "$LAYOUT" == dvorak ]]; then
  ARTIFACT=2thumbs-dvorak-unsigned.apk
  VARIANT_BUILD="$ROOT/build/dvorak"
fi
if [[ "$PREVIEW" == true ]]; then
  ARGS+=(--preview)
  ARTIFACT="2thumbs-preview-$LAYOUT-unsigned.apk"
  VARIANT_BUILD="$ROOT/build/preview/$LAYOUT"
fi
if [[ "$RELEASE" == true ]]; then
  ARGS+=(--release)
  ARTIFACT="2thumbs-release-$LAYOUT-unsigned.apk"
  VARIANT_BUILD="$ROOT/build/release/$LAYOUT"
fi
# Fail before SDK access/downloads if the user-facing explanation is stale.
python3 -B "$ROOT/docs/render_guide.py" --check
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
python3 -B "$ROOT/build_pipeline.py" "${ARGS[@]}"
"$SDK/build-tools/35.0.0/zipalign" -c -p 4 "$VARIANT_BUILD/aligned.apk"
cp "$VARIANT_BUILD/aligned.apk" "$ROOT/dist/$ARTIFACT"
sha256sum "$ROOT/dist/$ARTIFACT" "$BUILD/upstream.tar.gz"
echo 'Unsigned developer artifact only. Not an installable or supported release; no signing keys accessed.'
