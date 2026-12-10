# Development, verification and distribution

User-facing instructions and diagrams live in the [README](README.md) and
[offline guide](docs/visual-guide.html), generated together. See
[Contributing](CONTRIBUTING.md) for the documentation maintenance rule and
[Roadmap](ROADMAP.md) for planned, not-yet-implemented settings/layout changes.

## Release and promotion

See the [release and promotion plan](release-promotion-plan.html) (download and
open the self-contained HTML). This public repository is the single active
keyboard codebase; private archives are not a parallel maintained fork. There
is no supported public APK to switch to yet. The plan covers version/update
identity, validation, a small preview and staged outreach—not a launch promise.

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

### Choose the English arrangement at runtime (or its initial build default)

Use the same branch and build command with one option:

```sh
bash build.sh --clean --layout qwerty  # default; dist/2thumbs-unsigned.apk
bash build.sh --clean --layout dvorak  # dist/2thumbs-dvorak-unsigned.apk
# With Nix: nix-shell --run 'bash build.sh --clean --layout dvorak'
```

Every build contains **QWERTY Split and Dvorak Split**. Choose either in the app's
**2Thumbs layouts** picker, alongside Russian Split. The saved English arrangement
is independent of the English/Russian language choice: EN and the once-per-boot
English default return to that arrangement. This three-way picker is the only
language/layout menu: the stock Languages and per-language layout menus are
hidden and excluded from the settings-fragment allowlist. Compatibility shells
for Android-restored old stock screens expose only the split picker. Existing saved subtype
lists and stock resources are retained, not migrated or deleted; previously enabled
stock layouts may still be reached by the existing cycling mechanism. The picker
itself offers only the three split choices. Controls, symbols, numbers and
extra-character behavior stay shared. NUM has a gear key beside EN/RU that uses
native `CODE_SETTINGS` to hide the keyboard and open this app's own settings
(including Preview's own settings). It replaces one spacer, not a language or digit
key. Quick-tap and lift NUM, then tap the gear; holding Space also exposes it.
`--layout` now selects only the initial
English default when no runtime choice is saved.
The Dvorak rows are the existing public layout from
[before the QWERTY change](https://github.com/shofel/2thumbs/blob/33c4f2ebc0c5fb7fdece4aa1cd69c4faac183009/dvorak_letters.py#L5),
not the excluded BOO mapping. The offline guide currently illustrates QWERTY;
controls/gestures are shared, but Dvorak letter positions and swipe targets differ.

Each choice has separate stage outputs/caches: QWERTY in `build/`, Dvorak in
`build/dvorak/`. Only the pinned upstream download and a common build lock are
shared. `--clean` invalidates the selected choice's stage cache, not the other
choice. Distinct APK filenames prevent one choice overwriting the other.
A generated `two_thumbs_english_layout` string resource records the choice.
Both still use package `local.boo.keyboard` and version `6.7-2thumbs.44`: they are
alternatives, not side-by-side apps. The existing native English subtype
`boo_next` stays stable. Runtime choice is saved separately as
`two_thumbs_english_layout` (`qwerty` / `dvorak`) and survives replacing a build.
An installation without that new preference follows the build default, preserving
the previous build-time arrangement when updating with the same build option.
Space-swipe and delete-swipe defaults are ON; Show special characters defaults
OFF in UI, managed schema and runtime reads. Explicit saved ON/OFF values are
preserved. All other UI/managed defaults retain the pinned upstream values. No existing preferences are reset;
only the stock language/layout menus are hidden. Side-by-side Preview packaging and a signed APK are not delivered
by this build option.

## Test

Build first: resource and Java integration checks need `build/source` and
`build/classes`. For a local focused check:

```sh
python3 -B -m unittest test_public_export test_english_layout test_branding
```

For both build choices, build each once as above, then run:

```sh
python3 -B -m unittest -v test_layout_build test_english_layout test_layout_options test_build_pipeline
```

These host checks include both generated layouts, all shifted branches, native
extra-character targets and the language pickers. They do not check Android
pixels, full touch-event sequences or device usability.

**Validation status (2026-12-03):** clean unsigned builds of both QWERTY and
existing split Dvorak passed. The focused run passed 36 checks, including
both compiled APK layout markers, generated arrangements/native extra targets
and the language pickers. Two real-toolchain integration tests also passed:
edit/clean equivalence, warm QWERTY–Dvorak switches and cleaning either choice
without changing the other's cache or APK payload. Shell switches kept both APK hashes
unchanged. Independent source/document review completed; its integration-probe regression
was corrected. Android/device behavior remains **not checked**. Automated CI is
**not enabled** in this initial snapshot; the full suite is **not checked**. Some older host tests reference
`test-support` fixtures absent from this snapshot; those tests cannot run until
the fixtures are restored. No passing full-CI badge is claimed.

`ci/check.sh` is the full validation entry point for a CI worker: clean builds of both English choices
in ordinary and Preview identities, all root-level Python tests, seven Java
host suites and the opt-in Android cache/clean-equivalence tests. `ci/github-actions.yml` is an **inactive template**;
a maintainer with workflow-install permission can copy it to
`.github/workflows/ci.yml` to enable GitHub Actions. It has not been exercised
end-to-end yet. The pipeline does not talk to a device, sign an APK or upload
artifacts. The available host tests do not replace device usability,
accessibility or security testing.

## Separate Preview build

To build a separate **2Thumbs Preview** app without replacing the ordinary
package, append `--preview`:

```sh
nix-shell --run 'bash build.sh --clean --preview'                # QWERTY
nix-shell --run 'bash build.sh --clean --preview --layout dvorak'
```

With the SDK/JDK already configured (the ordinary Linux route), use
`bash build.sh --clean --preview` or
`bash build.sh --clean --preview --layout dvorak` directly.

Preview uses package `local.boo.keyboard.preview`, resource-backed app/IME/settings
labels **2Thumbs Preview**, and version name `6.7-2thumbs.44.preview` (code 44).
It freshly compiles matching Java and resource namespaces; it does not rename an
already compiled APK. Its two choices have separate caches under
`build/preview/qwerty` and `build/preview/dvorak`, and outputs
`dist/2thumbs-preview-qwerty-unsigned.apk` and
`dist/2thumbs-preview-dvorak-unsigned.apk`. The ordinary command, package and
output filenames remain unchanged. Once signed consistently, Preview builds
replace one another, not the ordinary app. Both English maps are selectable
at runtime in either build; the build option only changes the unsaved default.
No settings migration from the ordinary app is supplied.

These APKs are still **unsigned**, not installable deliveries. This option
never reads/creates signing keys, installs anything or changes phone settings.
Use a unique privately held signer consistently for future Preview updates;
no signer is supplied by this repository. Actual Android appearance, settings
title/locale execution and side-by-side installation remain **not checked**.

For focused Preview validation, build all four choices first, in the configured
SDK/JDK shell (or inside `nix-shell`), then run:

```sh
bash build.sh --clean
bash build.sh --clean --layout dvorak
bash build.sh --clean --preview
bash build.sh --clean --preview --layout dvorak
python3 -B -m unittest -v test_preview
RUN_ANDROID_BUILD_TESTS=1 python3 -B -m unittest -v test_preview.PreviewIsolationTest
```

The first test command skips the opt-in rebuilding test; the last runs it.
It checks warm Preview switches and both selected-clean directions while
hashing the untouched ordinary/other-Preview caches and APK files. Compiled
metadata/DEX checks do not execute Android settings titles or locale lookups.

**Preview verification (2026-12-03):** all four clean unsigned builds passed,
then 41 focused checks and 3 real-toolchain integration tests passed. The latter
include byte-for-byte ordinary/other-Preview cache and APK preservation across
warm switches and cleaning either Preview choice. Independent source/document
review found no remaining blocker; component-scoped resource-label, compiled
settings-target and actual DEX namespace assertions cover the repaired failure
boundaries. These are build/host checks, **not Android execution**.

## Signing, installation and updates

The output is unsigned and cannot be installed as-is. If you build for personal
use, sign your own copy with Android's `apksigner` and keep that private key out
of Git. This repository does not supply a production signer or supported update
channel. Never use a shared/public development key for trusted distribution.

The ordinary package ID remains `local.boo.keyboard`; the optional Preview
uses `local.boo.keyboard.preview`. A differently signed build cannot
update an existing install of that package. Do not uninstall your only working
keyboard to bypass this: keep another enabled input method and preserve any
settings you need. There is no promised migration from previous private builds.
The signed 2thumbs release documents its signer fingerprint, source commit and
checksums, installation/revert instructions and update behavior in
[docs/friend-setup.html](docs/friend-setup.html) and the subsection below.
F-Droid inclusion has not been applied for or promised.

### Signed 2thumbs release identity

`bash build.sh --release` builds the friend-release identity: package
`com.twothumbs`, application label `2thumbs`, versionName `6.7-2thumbs.45`
(versionCode 45), still VIBRATE-only with no INTERNET, in both layout defaults —
`dist/2thumbs-release-qwerty-unsigned.apk` and
`dist/2thumbs-release-dvorak-unsigned.apk`, built in the disposable
`build/release/` tree. The repository itself never signs: signing happens
outside Git with a private keystore, and signed copies stay out of this
repository. Recipient-facing installation, revert and known-limitation notes,
including the signer certificate SHA-256 fingerprint, live in
[docs/friend-setup.html](docs/friend-setup.html); each distributed copy travels
with its checksum and the source commit it was built from. There is no supported
update channel, and a copy signed with a different key cannot update an
installed one. The release installs side-by-side with `local.boo.keyboard` and
the Preview package without replacing them. Host-side checks (build identity,
signature, APK contents) are automated; behavior on real devices has not been
verified.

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
contain `Boo`/`boo` for compatibility; the active English layout is the build's selected QWERTY or Dvorak.
