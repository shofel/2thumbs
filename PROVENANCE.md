# Source and component provenance

This is a clean-history, keyboard-only source snapshot. It deliberately does not
contain development history, device evidence, captures, backups, signing keys,
prebuilt APKs or unrelated tools. This list describes the public source and the
build input, not a legal chain-of-title guarantee or a complete security audit.

| Component | Origin and terms | Distribution treatment |
| --- | --- | --- |
| Local Python overlays, Java helpers, tests and build scripts | 2Thumbs development; source files declare Apache-2.0 | Full LICENSE, fork NOTICE, source headers |
| Simple Keyboard 6.7 | `rkkr/simple-keyboard` commit `0ecd841a258939bae28fe482c04f2c7de7c99bcd`; Apache-2.0 per its LICENSE/README | Build fetches a pinned, hash-checked archive; retains original source/headers, adds modified-file notices |
| AOSP LatinIME and other upstream credited source | Inherited through Simple Keyboard; relevant original notices retained in files | Do not replace upstream copyright headers with the fork's name |
| Upstream images | 14 image assets in the pinned upstream source; no separate conflicting asset terms identified in the inspected tree | Retained under upstream licensing; individual historical authorship not independently reconstructed |
| Typography and fork control drawings | Android system typefaces; local Java Canvas paths | No bundled font files or third-party icon pack |
| English QWERTY or existing split Dvorak / Russian keyboard mapping | Standard functional arrangements encoded locally | No archived BOO letter map or BOO saved descriptor; legacy internal IDs remain |
| Android platform/JDK/build tools | External prerequisites; their own licenses and SDK terms apply | Not checked into this repository or included as binary dependencies in the app |

Pinned archive SHA-256:
`e20f2ae4e68a8248bb9d5513851a0c9de74923179c7a8e0c8498779cc63abdf0`.
The upstream tree has LICENSE and no upstream NOTICE file. Our NOTICE supplies
fork attribution; it is not a missing upstream document reconstructed from memory.
The inspected archive has no bundled fonts, JAR/AAR/native libraries; upstream
app Gradle dependencies are empty. The custom build uses platform APIs directly.

`license_notices.py` compares pristine and overlaid source. It prefixes changed
Java/Gradle files and changed XML files (after an XML declaration when present)
with a prominent fork-change notice, leaving original attribution intact. The
APK contains our NOTICE followed by the complete Apache license as
`res/raw/third_party_licenses.txt`. Changing license text invalidates preparation.

## BOO exclusion boundary

No license was identified in the public BOO creator repository during the audit.
Attribution alone would not permit copying creator code, art or prose. To avoid
relying on unresolved permission, this snapshot omits the saved descriptor,
BOO-specific letter-map generator and its archive-only test. All template
alphabet rows are generated directly from the local QWERTY/existing-split-Dvorak
generator. Dvorak is restored from this repository's public pre-QWERTY source
([original Dvorak generator](https://github.com/shofel/2thumbs/blob/33c4f2ebc0c5fb7fdece4aa1cd69c4faac183009/dvorak_letters.py#L5)),
not from private history or BOO assets.
The licensed upstream Colemak XML supplies wrapper structure only, not its
letter map. Existing split geometry and Russian functionality are retained.
No creator screenshots, branding artwork, explanatory prose or source files
are imported. Internal `Boo*` names are compatibility identifiers, not an added
layout or a claim that the creator endorses this project.

## Verify the build input and license payload

Build from a fresh clone using the README. Check the archive hash printed by the
build and inspect `build/source/LICENSE`, `build/source/README.md` and individual
headers. `test_public_export.py` checks removal of the archived mapping, change
markers, attribution retention and the delivered full license. A successful
build is not proof of byte-reproducibility across machines, absence of every
vulnerability or correspondence to an earlier private binary.
