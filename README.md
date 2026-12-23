# Houselore

**Your house explains itself.**

Houselore is a Home Assistant integration for the people who live with your automations, not only the person who wrote them.

- **Manual card:** one topic per **label**. Every automation is explained **from its real setup** (When / Only if / Then, in plain English or Norwegian), so the manual can't drift from what the house actually does. Your own description, if you wrote one, sits on top as a friendly summary.
- **Diary card:** a readable timeline of what the house did. Quick repeats are merged ("7° → 8°", "8° → 9°" becomes "7° → 9°"), changes that end where they started disappear, and each line says which automation or person did it.
- **Checker:** warns under **Settings → Repairs** when the manual can't be trusted: a description that disagrees with the setup, technical words in a family text, a step using something that no longer exists, or steps nobody named.

Both cards work for **every user, admin or not**.

**What everyone in the house can see:** the cards show automation names, descriptions, the devices they use (by name) and times. Home Assistant has no per-person permissions, so signed-in users can already see all of this elsewhere in Home Assistant; Houselore just puts it in plain words. It never sends an automation's raw configuration to the browser, and keep private notes below `---` in a description.

<img src="docs/images/houselore-manual.png" alt="The Houselore manual card: topics Garage, Laundry and Safety, each automation with a plain-words description and What it actually does" width="420">

> **Status:** early (0.4). Feedback and issues are welcome.

## Install

You need Home Assistant 2025.1 or newer and [HACS](https://hacs.xyz).

[![Open your Home Assistant instance and open Houselore in HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=vaibhav-walke&repository=houselore&category=integration)

1. Click the button above, or in HACS open the menu → **Custom repositories** and add `https://github.com/vaibhav-walke/houselore` as an **Integration**.
2. Download **Houselore** and restart Home Assistant.
3. Add the integration:

   [![Open your Home Assistant instance and start setting up Houselore.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=houselore)

   or go to **Settings → Devices & services → Add integration → Houselore**.

The cards are loaded by the integration itself; no dashboard resource is needed. After an update and a Home Assistant restart, the new cards load by themselves.

## Manual card

Give automations one or more **labels** (Settings → Automations → ⋮ → Labels). Each label becomes a topic, and each automation in it is explained from its triggers, conditions and actions, for example:

> **When** Garage door becomes open for 10 minutes · **Then** sends a message to Vaibhav

Names, units and state words come from your own Home Assistant, in the user's language. Steps it can't put in words (templates, unusual actions) show the **name you gave that step** in the automation editor (⋮ → Rename), or else "does something else"; it never guesses. A **description** written for your family is optional and shows above it.

```yaml
type: custom:houselore-manual-card
title: How the house works      # optional; "" hides the title
labels: [heating, garage]        # optional: only these labels, in this order
open: false                      # optional: start with all topics open
```

**Keep admin notes in the same description.** Everything below a line with only `---` is for admins and never shown on the cards:

```text
When Vaibhav drives away in the Tesla and the garage is open, his phone
shows Keep open for 30 seconds. If he doesn't tap it, the garage closes.

---
Uses cover.garage_garage_door and the high-importance "Garage" channel.
```

Each automation also shows the newest diary line it caused ("Last did 20:00: Office heater set 17° → 10°").

Both cards have a visual editor (title, labels, height), so no YAML is needed.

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

Each line gets an icon from its words (heater, garage, lock, lamp, vacation …, in English and Norwegian), or from the entity it is about. **Tap a line to see why it happened:** the explanation of the automation that caused it, or the person who did it.

```yaml
action: houselore.add_entry
data:
  name: Garage
  message: closed after 10 minutes
  icon: mdi:garage          # optional
```

### Options

Settings → Devices & services → Houselore → **Configure**:

| Option | Default | What it does |
| --- | --- | --- |
| Days to keep | 7 | Older days are deleted |
| Merge repeats within | 120 s | The same item changed again becomes one line |
| Skip identical lines within | 600 s | Drops exact repeats |
| Write a line every time an automation runs | off | Noisy for automations that run often |
| Show warnings in Settings → Repairs | on | The checker, see below |

The diary is stored in Home Assistant's own storage and survives restarts.

## Checker

For every automation with a label, Houselore checks:

| Warning | When |
| --- | --- |
| Description may be out of date | The family description mentions a number or time (10 minutes, 7°, 23:00) that the setup doesn't contain |
| Technical words in the family description | Entity ids or template code above the `---` line |
| Uses something that no longer exists | A step points at an entity Home Assistant no longer has |
| Steps can't be explained | Template steps without a name (⋮ → Rename in the editor) |

*Learn more* opens the automation, and each warning says how to fix it. A missing device in an automation that is switched off gets a calmer warning (nothing goes wrong until it's switched on again). Warnings disappear by themselves once fixed. Checks run at start-up, after automations are reloaded or relabelled, and every 6 hours.

**What the checker is not:** a clean-up tool for the whole house. It only checks the automations your family sees in the manual (the ones with a label) and asks one question: *can the family trust what the manual says?* For house-wide clean-up (unknown entities in every automation, script and dashboard, unused helpers and so on), use [Spook](https://github.com/frenck/spook). The two work well together. Spook also reports missing entities in every automation, so for a labelled one you may see that warning from both; the description and naming warnings are Houselore's own.

## Roadmap

| Release | Adds |
| --- | --- |
| v0.1 | Manual card and diary card |
| v0.2 | Tap a diary line for why; icons; "last did" in the manual; `---` for admin notes; visual editors |
| v0.3 | Explanations from the real setup (When / Only if / Then), English and Norwegian |
| v0.4 | Checker in Repairs: out-of-date descriptions, technical words, missing entities, unnamed steps |
| v0.5 | One file per language; Swedish, Danish, German, Dutch, French and Spanish |
| later | Checker: dashboard style rules; a card listing the warnings |

## Languages

| Language | Status |
| --- | --- |
| English | ✅ |
| Norwegian (bokmål) | ✅ |
| Swedish, Danish, German, Dutch, French, Spanish | Coming in 0.5 |

State words such as "open", "detected" or "unlocked" already come from Home Assistant itself, in every language it supports. In 0.5 all of Houselore's own texts move into one file per language, so a new language is a single file and no programming. **Native speakers are very welcome** to review or add a language: open an issue or a pull request.

## Development

```bash
pip install -r requirements_test.txt && pytest          # integration + merge tests
cd frontend && npm ci && npm run build                  # rebuilds the card bundle
```

The built bundle in `custom_components/houselore/frontend/` is committed; CI checks it matches the source. Using an AI coding agent? [AGENTS.md](AGENTS.md) has the project's rules.

## Security

See [SECURITY.md](SECURITY.md). Please report problems privately.

## Changelog

See [CHANGELOG.md](CHANGELOG.md).

## Licence

MIT
