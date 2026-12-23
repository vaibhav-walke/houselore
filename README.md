# Houselore

**Your house explains itself.**

Houselore is a Home Assistant integration for the people who live with your automations, not only the person who wrote them. It has three parts that work together:

- **Manual:** plain-language topics built from your automation descriptions and labels, with live state ("Right now: on", "Next: 20:00").
- **Diary:** a readable timeline of what the house did, with quick repeats merged and a day picker.
- **Checker:** flags gaps and drift (an automation with no description, a card pointing at a removed entity) under Settings → Repairs.

Tap a diary line and you see *why* it happened: the explanation of the automation that caused it.

> **Status:** early development. v0.0.1 is the skeleton: it installs, adds a config entry and registers placeholder cards. The manual and diary cards arrive in v0.1.

## Install

1. In HACS, open the menu → **Custom repositories**, add `https://github.com/vaibhav-walke/houselore` as an **Integration**.
2. Download **Houselore** and restart Home Assistant.
3. Go to **Settings → Devices & services → Add integration → Houselore**.

The cards are loaded by the integration itself; no dashboard resource is needed.

## Cards

```yaml
type: custom:houselore-manual-card
```

```yaml
type: custom:houselore-diary-card
```

## Roadmap

| Release | Adds |
| --- | --- |
| v0.1 | Manual card and diary card |
| v0.2 | Diary line → explanation, "last did this" in the manual |
| v0.3 | Checker: missing descriptions, unlabelled automations, missing entities |
| v0.4 | Checker: dashboard style rules |

## Contributing

Issues and pull requests are welcome. Please describe what you expected and what happened.

## Licence

MIT
