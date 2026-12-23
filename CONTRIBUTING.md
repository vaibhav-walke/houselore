# Contributing to Houselore

Thank you for helping. A few things make it easy to accept a change:

- **Open an issue first** for anything bigger than a small fix, so we can agree on the idea before you spend time on it.
- **Keep the family in mind.** Everything the cards show is read by people who never open the automation editor: everyday words, short sentences, never a guess.
- **Tests and the bundle.** Run `pytest`, and if you changed the cards, `cd frontend && npm ci && npm run build` and commit the rebuilt `houselore-cards.js`. CI checks both.
- **A line in `CHANGELOG.md`** for anything users will notice.
- **No private data.** Use made-up names in tests, examples and screenshots, and never paste tokens or passwords in issues.

The project's rules for code are in [AGENTS.md](AGENTS.md); they apply to people and AI coding agents alike.

Security problems: please don't open a public issue; see [SECURITY.md](SECURITY.md).
