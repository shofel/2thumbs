# Next versions

These are planned changes, not current app behavior.

- [ ] Remove the expandable “Larger view ↔” sections from the visual guide; keep the main diagrams.

- [ ] Remove BOO naming from the app. Review compatibility before renaming persisted identifiers or package IDs.
- [x] Add runtime English-layout selection: QWERTY Split (default) ↔ Dvorak Split. Keep Russian and existing saved preferences. No settings hidden yet; review the full inventory before simplifying.
- [ ] Once runtime selection works, remove the Latin-layout build option and document upgrading existing preferences.

Each user-visible change must update the shared explainer and behavior tests in
the same PR; see [Contributing](CONTRIBUTING.md). The README, offline HTML and
README diagrams are generated together and checked before every normal build.
