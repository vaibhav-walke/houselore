# Houselore

**Your house explains itself.**

Houselore is a Home Assistant integration for the people who live with your automations, not only the person who wrote them.

- **Manual card:** plain-language topics built from your automation **descriptions** and **labels**, with on/off, when it last ran and when it runs next.
- **Diary card:** a readable timeline of what the house did. Quick repeats are merged ("7° → 8°", "8° → 9°" becomes "7° → 9°"), changes that end where they started disappear, and each line says which automation or person did it.
- **Checker** *(coming in v0.3)*: flags gaps and drift under Settings → Repairs.

Both cards work for **every user, admin or not**. Houselore only sends names, descriptions, on/off and times to the browser, never an automation's triggers or actions.

> **Status:** v0.1, early. Feedback welcome.

## Install

1. In HACS, open the menu → **Custom repositories**, add `https://github.com/vaibhav-walke/houselore` as an **Integration**.
2. Download **Houselore** and restart Home Assistant.
3. Go to **Settings → Devices & services → Add integration → Houselore**.

The cards are loaded by the integration itself; no dashboard resource is needed. After an update, refresh the browser (or clear the app's cache) to load the new cards.

## Manual card

Give an automation a **description** written for your family and one or more **labels** (Settings → Automations → ⋮ → Labels). Each label becomes a topic.

```yaml
type: custom:houselore-manual-card
title: How the house works      # optional; "" hides the title
labels: [heating, garage]        # optional: only these labels, in this order
open: false                      # optional: start with all topics open
```

Automations without a description are left out.

## Diary card

```yaml
type: custom:houselore-diary-card
title: What the house did        # optional; "" hides the title
max_height: 320px                # optional: scrolls inside this height
```

The diary collects:

- lines your automations write with `logbook.log` (the best way: write them as short sentences, e.g. *"set 17° → 10°. Evening reset at 20:00."*),
- lines from the `houselore.add_entry` action,
- optionally one line per automation run (off by default, see options).

```yaml
action: houselore.add_entry
data:
  name: Garage
  message: closed after 10 minutes
```

### Options

Settings → Devices & services → Houselore → **Configure**:

| Option | Default | What it does |
| --- | --- | --- |
| Days to keep | 7 | Older days are deleted |
| Merge repeats within | 120 s | The same item changed again becomes one line |
| Skip identical lines within | 600 s | Drops exact repeats |
| Write a line every time an automation runs | off | Noisy for automations that run often |

The diary is stored in Home Assistant's own storage and survives restarts.

## Roadmap

| Release | Adds |
| --- | --- |
| v0.1 | Manual card and diary card |
| v0.2 | Tap a diary line to see the explanation of the automation behind it; "last did this" in the manual |
| v0.3 | Checker: missing descriptions, unlabelled automations, missing entities |
| v0.4 | Checker: dashboard style rules |

## Development

```bash
pip install -r requirements_test.txt && pytest          # integration + merge tests
cd frontend && npm ci && npm run build                  # rebuilds the card bundle
```

The built bundle in `custom_components/houselore/frontend/` is committed; CI checks it matches the source.

## Security

See [SECURITY.md](SECURITY.md). Please report problems privately.

## Licence

MIT
