# Next versions

These are planned changes, not current app behavior.

- [ ] Remove the expandable “Larger view ↔” sections from the visual guide; keep the main diagrams.

- [ ] Remove BOO naming from the app. Review compatibility before renaming persisted identifiers or package IDs.
- [ ] Simplify settings to one runtime English-layout selector: QWERTY (default) ↔ alternative. Confirm the intended alternative before implementation; the currently available alternative is split Dvorak, not the excluded archived BOO map.
- [ ] Once runtime selection works, remove the Latin-layout build option and document upgrading existing preferences.

Each user-visible change must update the shared explainer and behavior tests in
the same PR; see [Contributing](CONTRIBUTING.md). The README, offline HTML and
README diagrams are generated together and checked before every normal build.
