# Contributing

Small, tested changes are welcome. Open an issue describing the problem before a
large redesign; submit a focused pull request with the relevant tests and an
explanation of visible behavior. Contributions are under this project's
Apache-2.0 license. Keep existing copyright and license notices intact.

Develop and submit keyboard changes here; private archived trees are not a
parallel maintained fork. See the [release and promotion plan](release-promotion-plan.html)
(download and open the HTML) for preview and outreach gates.

Build and run focused host tests using [Development](DEVELOPMENT.md). Full checks are intended for
CI, but CI is not enabled and the full suite is not checked yet.
Use synthetic text in examples and screenshots; never submit personal input
logs, device backups, signing keys or credentials. Please be respectful and
constructive; harassment, disclosure of personal data and pressure to type
through pain are not welcome.

## Keep the explanation with the change

The README is the visual explainer, not a separately edited summary. The shared
content is `docs/render_guide.py`; diagrams read the actual layout generators.
`docs/readme.py` converts that same guide into GitHub Markdown and standalone
SVGs. Build/security details live in [DEVELOPMENT.md](DEVELOPMENT.md).

For every user-visible change, review the instructions against the new behavior
and update the shared guide source and focused behavior tests in the same PR.
Then run:

```sh
python3 -B docs/render_guide.py
python3 -B docs/render_guide.py --check
python3 -B -m unittest -v test_visual_guide test_documentation
```

Commit the source, README, offline HTML and generated SVGs together. Never hand-edit
the generated outputs. `build.sh` refuses stale documentation before touching the
SDK; the full CI entry point checks it too. The PR checklist covers semantic
review: byte-for-byte generation checks cannot prove prose describes new behavior.
GitHub Actions remains inactive; no remote required-status protection is claimed.

## Good first contributions

- Improve standalone build instructions for a tested Linux environment.
- Add small synthetic regression cases for a symbol or language edge case.
- Review accessible labels, contrast or the install/fallback instructions.

For bug reports, include Android version, device model, active layout, expected
versus actual behavior, and minimal synthetic reproduction steps. Don't include
device serials or raw personal text. Feedback about comfort is welcome, but
individual feedback is not clinical evidence or a reason to claim injury prevention.

This is a small experimental project; response times and feature availability
are not guaranteed. Security reports belong in the private route in SECURITY.md,
not a public issue containing an exploit or sensitive data.
