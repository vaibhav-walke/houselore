# Translating Houselore

Each language is three JSON files, named by language code (`sv`, `de`, `pt-BR`, …). English (`en.json`) is the reference and is always complete; any key a language leaves out shows in English.

| File | What it holds |
| --- | --- |
| `custom_components/houselore/phrases/<lang>.json` | The sentences the manual and diary are built from, and the words that pick a diary icon |
| `custom_components/houselore/phrases/<lang>.house.json` | Optional: the house voice (`tone: house`), the same sentences in the first person ("I turn on …"), plus `summary`, `summary_only`, `summary_time`, `summary_time_only`, `summary_routine` and `then_join` for the one-sentence summary. A sentence it lacks stays plain. Keep every `{placeholder}`: the tests check it |
| `frontend/src/lang/<lang>.json` | Texts on the cards and in the card editor |
| `custom_components/houselore/translations/<lang>.json` | Setup screens, options and the Repairs warnings (Home Assistant's own format) |

## Rules

- Keep every `{placeholder}` exactly as it is; you may move it within the sentence. The tests fail if one is missing or added.
- Lists keep their length: `["minute", "minutes"]` is singular then plural; `pt_opened` is "what it does" then "what it is" (`["opens", "open"]`).
- Write for the family, not for admins: everyday words, no "entity" or "trigger".
- **Word order matters.** A line under *When* or *Only if* is also used after "if …" and "waits until …". In languages where the verb moves to the end after "if" (German, Dutch), write those phrases that way: `"is": "{name} {state} ist"`.
- `icon_words` are regular expressions matched anywhere in a word, so compounds work ("kontorovn"). Use `\\b` to stop short words matching inside others (`"\\bbil\\b"`). Words from every language apply in every house.
- `days` starts on Monday.

## Check your work

```bash
pip install -r requirements_test.txt && pytest tests/test_languages.py
cd frontend && npm ci && npm run build
```

A new language also needs one line in `frontend/src/common.ts` (import the file and add it to `TEXT`). Then open a pull request; say if you're a native speaker.
