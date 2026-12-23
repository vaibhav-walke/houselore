# Working on Houselore

Notes for AI coding agents (and people). Houselore is a Home Assistant custom integration, installed through HACS, that explains a house to the people who live in it: a manual card, a diary card and a checker that writes to Repairs.

## Layout

- `custom_components/houselore/`: the integration. `explainer.py`, `merge.py`, `icons.py` and `checks.py` are pure Python with no Home Assistant imports, so they're easy to test. `manual.py`, `diary.py`, `checker.py` and `websocket_api.py` connect them to Home Assistant.
- `frontend/src/`: the Lit cards in TypeScript. `npm run build` writes `custom_components/houselore/frontend/houselore-cards.js`, which **is committed**.
- `tests/`: pytest with `pytest-homeassistant-custom-component`.

## Commands

```bash
pip install -r requirements_test.txt && pytest
cd frontend && npm ci && npx tsc --noEmit && npm run build
python3 -I tools/check_secrets.py --all
```

CI runs hassfest, the HACS check, the tests and a check that the committed bundle matches the source. Run all of these before you push.

## Rules

- **Never guess.** If the explainer can't put a step in words, it uses the step's own name (alias) or "does something else". It never makes up a meaning and never fills gaps from the description.
- **Family-safe.** The websocket commands for the cards must work for non-admin users. They return plain sentences and must never send an automation's raw configuration to the browser. Admin-only things (like `houselore/checks`) stay admin-only.
- **Admin notes stay hidden.** In a description, everything below a line with only `---` is for admins and is never shown.
- **Write for the family.** Card and manual texts use everyday words (no "entity", "trigger", "service"), in short sentences.
- Keep `manifest.json` keys sorted (domain, name, then alphabetical) or hassfest fails. Bump the version in `manifest.json`, `frontend/package.json` and `frontend/src/index.ts` together; the card URL uses it to bust caches.
- No blocking I/O in the event loop. No new runtime dependencies without a good reason. No cloud services and no subscriptions.
- Never commit secrets, tokens or anyone's Home Assistant data. Use made-up names in tests and examples.
- Every change to behaviour gets a test and a `CHANGELOG.md` line.
