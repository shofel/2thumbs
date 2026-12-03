# 2Thumbs Keyboard

An experimental Android keyboard with English QWERTY and Russian split layouts,
a two-thumb footer, direct symbols and a number panel.
Based on [Simple Keyboard](https://github.com/rkkr/simple-keyboard).

**Source-only initial release.** No supported signed APK is published yet.
Android 7.0 (API 24) or newer; build target API 35. Current source version is
`6.7-2thumbs.44`. This is not a claim that a particular privately built APK
matches this public snapshot.

## Release and promotion

See the [release and promotion plan](release-promotion-plan.html) (download and
open the self-contained HTML). This public repository is the single active
keyboard codebase; private archives are not a parallel maintained fork. There
is no supported public APK to switch to yet. The plan covers version/update
identity, validation, a small preview and staged outreach—not a launch promise.

## What it does

- English QWERTY Split and Russian Split, with a central gap.
- Shift, numbers, symbols, Enter, Space and Backspace thumb controls.
- Momentary layers, language selection and sliding extra-character choices.
- Held controls dim the half where the thumb first touched, while the held control
  stays bright. Release or cancellation restores it; input admission is unchanged.
- Optional horizontal Space cursor swipe (enable “Space swipe cursor move” in
  Preferences); no arrow-key panel or touchpad in the active split layouts.
- System fonts and locally drawn controls; no font pack or bundled native code.

[Open the visual feature guide](docs/visual-guide.html) (download and open locally;
self-contained, no scripts or external assets). Its diagrams cover EN/RU,
borrowed layers, mirrored holds, tap-to-stay panels, basics and extra characters.
Regenerate it with `python3 -B docs/render_guide.py`; check it with
`python3 -B -m unittest -v test_visual_guide`.

This is a work in progress, not a medical device. QWERTY on a phone is **not
proven safer, faster, or an RSI treatment**. Reach, grip, thumb workload and
learning/correction effort can make a layout uncomfortable. Try short,
low-stakes sessions, keep a familiar input method available, adjust geometry
where supported and stop a provoking trial if symptoms appear or increase.
Seek professional advice for persistent or worsening symptoms. See
[NHS guidance](https://www.nhs.uk/conditions/repetitive-strain-injury-rsi/).

## Build without private tools or keys

On Linux, install JDK 17 (`javac` and `jar` on PATH), Python 3.10+, Bash, curl,
tar, coreutils and util-linux (`flock`). Install Android SDK platform 35 and
build-tools 35.0.0 using Android's SDK manager, accepting the SDK's terms yourself:

```sh
sdkmanager 'platforms;android-35' 'build-tools;35.0.0'
export ANDROID_SDK_ROOT=/your/android-sdk
bash build.sh --clean
```

Alternatively, if Nix and a suitable `nixpkgs` channel are already installed:

```sh
nix-shell --run 'bash build.sh --clean'
```

The Nix expression opts into the Android SDK license and uses the host's
`nixpkgs`; it is convenient, **not a pinned/reproducible toolchain**. Both routes
require network access for tools and the pinned upstream source archive.

The build downloads upstream commit `0ecd841a258939bae28fe482c04f2c7de7c99bcd`,
verifies SHA-256 `e20f2ae4e68a8248bb9d5513851a0c9de74923179c7a8e0c8498779cc63abdf0`,
applies the local overlay and writes **`dist/2thumbs-unsigned.apk`**.
It neither reads nor creates signing keys and never installs anything.
`build/` and `dist/` are disposable, ignored outputs. Incremental builds check
content hashes; `--clean` invalidates stage caches. Byte-for-byte reproducibility
across different toolchains/hosts has not been established.

## Test

Build first: resource and Java integration checks need `build/source` and
`build/classes`. For a local focused check:

```sh
python3 -B -m unittest test_public_export test_english_layout test_branding
```

**Validation status:** a clean unsigned build, focused checks and independent
source/export review passed. Automated CI is **not enabled** in this initial
snapshot; the full suite is **not checked**. Some older host tests reference
`test-support` fixtures absent from this snapshot; those tests cannot run until
the fixtures are restored. No passing full-CI badge is claimed.

`ci/check.sh` is the full validation entry point for a CI worker: clean build,
all root-level Python tests, seven Java host suites and the opt-in Android
cache/clean-equivalence test. `ci/github-actions.yml` is an **inactive template**;
a maintainer with workflow-install permission can copy it to
`.github/workflows/ci.yml` to enable GitHub Actions. It has not been exercised
end-to-end yet. The pipeline does not talk to a device, sign an APK or upload
artifacts. The available host tests do not replace device usability,
accessibility or security testing.

## Signing, installation and updates

The output is unsigned and cannot be installed as-is. If you build for personal
use, sign your own copy with Android's `apksigner` and keep that private key out
of Git. This repository does not supply a production signer or supported update
channel. Never use a shared/public development key for trusted distribution.

The package ID remains `local.boo.keyboard`. A differently signed build cannot
update an existing install of that package. Do not uninstall your only working
keyboard to bypass this: keep another enabled input method and preserve any
settings you need. There is no promised migration from previous private builds.
A future signed release will document its signer fingerprint, source tag,
checksum, installation/revert instructions and supported update channels.
F-Droid inclusion has not been applied for or promised.

## Privacy and security

The current generated manifest requests VIBRATE, not INTERNET. The application
is not designed to send keystrokes to an analytics/marketing service. That is
not a complete security audit: keyboard input passes to the selected destination
app and Android input-method services, and behavior may depend on OS settings.
Preferences are stored locally; Android backup is enabled in the current
manifest, so platform backup settings matter. There is no custom account or
project-operated server.

A built-in **unsaved typing-test activity** remains in the source. It is
exported behind `android.permission.DUMP`, not an unrestricted public input
endpoint. Privileged diagnostic dumps include an unsalted SHA-256 fingerprint
of the scratchpad text; hashes can reveal short/guessable input. Use synthetic
text only, never passwords or private text. Production component,
backup, clipboard, logging and data-flow review remains ongoing; device QA and
accessibility coverage are not established for this public snapshot.

Report ordinary problems via Issues with Android/device model, layout and
synthetic steps. Never attach passwords, raw personal typing logs, backups,
private signing files or device identifiers. See [SECURITY.md](SECURITY.md) for
private vulnerability reporting and [CONTRIBUTING.md](CONTRIBUTING.md) to help.

## License and provenance

Apache License 2.0: see [LICENSE](LICENSE), [NOTICE](NOTICE) and retained upstream
headers. The build embeds the full license and attribution in
`res/raw/third_party_licenses.txt` inside the APK. Modified upstream Java, XML
and Gradle files receive prominent change notices; original notices remain.
See [PROVENANCE.md](PROVENANCE.md) for component and asset scope.

Archived BOO layout data, creator code/artwork/docs and private development
records are not part of this snapshot. Some internal class/resource IDs still
contain `Boo`/`boo` for compatibility; the active English layout is QWERTY.
