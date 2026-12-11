# Next versions

These are planned changes, not current app behavior.

- [ ] Remove the expandable “Larger view ↔” sections from the visual guide; keep the main diagrams.

- [ ] Remove BOO naming from the app. Review compatibility before renaming persisted identifiers or package IDs.
- [x] Add runtime English-layout selection: QWERTY Split (default) ↔ Dvorak Split. Keep Russian and existing saved preferences. After inventory review, hide only the stock language/layout menus; retain the three split choices and existing saved preferences.
- [ ] Once runtime selection works, remove the Latin-layout build option and document upgrading existing preferences.

- [ ] Add a `%` key and text smileys `:)` `:D` `;)` to the free slots of the number-panel bottom row, so “67%” and chat smiles need no extra panel switches. Plan: [future-plan-chat-keys.html](future-plan-chat-keys.html).
- [ ] Later: smileys as long-press moreKeys on the number-panel `:` key, and a hold shortcut into the number panel.

Each user-visible change must update the shared explainer and behavior tests in
the same PR; see [Contributing](CONTRIBUTING.md). The README, offline HTML and
README diagrams are generated together and checked before every normal build.
