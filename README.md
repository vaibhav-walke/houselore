<img src="docs/images/houselore-icon.svg" alt="" width="96" align="right">

# Houselore

[![Release](https://img.shields.io/github/v/release/vaibhav-walke/houselore)](https://github.com/vaibhav-walke/houselore/releases)
[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz)
[![Tests](https://github.com/vaibhav-walke/houselore/actions/workflows/tests.yml/badge.svg)](https://github.com/vaibhav-walke/houselore/actions/workflows/tests.yml)
[![Validate](https://github.com/vaibhav-walke/houselore/actions/workflows/validate.yml/badge.svg)](https://github.com/vaibhav-walke/houselore/actions/workflows/validate.yml)
[![License: MIT](https://img.shields.io/github/license/vaibhav-walke/houselore)](LICENSE)

**Your house explains itself.**

Houselore is a Home Assistant integration for the people who live with your automations, not only the person who wrote them.

- **Manual card:** one topic per **label**. Every automation is explained **from its real setup** (When / Only if / Then, in plain English or Norwegian), so the manual can't drift from what the house actually does. Your own description, if you wrote one, sits on top as a friendly summary.
- **Diary card:** a readable timeline of what the house did. Quick repeats are merged ("7° → 8°", "8° → 9°" becomes "7° → 9°"), changes that end where they started disappear, and each line says which automation or person did it.
- **Checker:** warns under **Settings → Repairs** when the manual can't be trusted: a description that disagrees with the setup, technical words in a family text, a step using something that no longer exists, or steps nobody named.

Both cards work for **every user, admin or not**.

**What everyone in the house can see:** the cards show automation names, descriptions, the devices they use (by name) and times. Home Assistant has no per-person permissions, so signed-in users can already see all of this elsewhere in Home Assistant; Houselore just puts it in plain words. It never sends an automation's raw configuration to the browser, and keep private notes below `---` in a description.

<img src="docs/images/houselore-tiles.png" alt="The Houselore manual card as topic tiles: Air, Car charging, Garage, Going away, Good night, Heating and more, each with an icon and a one-line description" width="400">
<img src="docs/images/houselore-topic.png" alt="The Safety topic opened: a camera alert with What it actually does (When, Only if, Then in plain words), then the front door, alarm, doors and windows, and lock battery automations with their family descriptions" width="400">
<img src="docs/images/houselore-diary.png" alt="The Houselore diary card: what the house did today, each line with the automation that did it; tapping a line shows why" width="400">

> **Status:** 0.7, in daily use in one family home. Feedback and issues are welcome.

## Install

You need Home Assistant 2025.1 or newer and [HACS](https://hacs.xyz).

[![Open your Home Assistant instance and open Houselore in HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=vaibhav-walke&repository=houselore&category=integration)

1. Click the button above, or in HACS open the menu → **Custom repositories** and add `https://github.com/vaibhav-walke/houselore` as an **Integration**.
2. Download **Houselore** and restart Home Assistant.
3. Add the integration:

   [![Open your Home Assistant instance and start setting up Houselore.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=houselore)

   or go to **Settings → Devices & services → Add integration → Houselore**.

<details>
<summary>Without HACS</summary>

Copy the folder `custom_components/houselore` from the [latest release](https://github.com/vaibhav-walke/houselore/releases/latest) into `custom_components/` in your Home Assistant configuration folder, restart Home Assistant and add the integration as in step 3. You then have to update by hand.
</details>

### First step: give your automations labels

The manual and the checker only show automations and scripts that have a **label**, and each label becomes one topic (Heating, Garage, Safety …). That's on purpose: automations you don't label (updates, backups, admin tools) never show up for the family. The diary needs no labels.

The quickest way, a few automations at a time:

1. Go to **Settings → Automations & scenes**.
2. Click the **select** button (the tick-box icon at the top of the list) and tick the automations that belong together, for example everything about heating.
3. Click **Add label** at the top → **Create label**, give it a name and an icon (the icon shows in the manual). Next time, pick the existing label.
4. Repeat for the next topic. Then add the manual card to a dashboard.

**Scripts too.** A routine the family starts themselves ("Good night", "Leaving home") is usually a script. Label it the same way under **Settings → Automations & scenes → Scripts**, and it shows in that topic as a *routine*, explained step by step.

Optional but worth it: write a short **description** for each labelled automation, in words the family uses. It sits on top in the manual. Anything below a line with only `---` stays hidden, so you can keep admin notes there.

The cards are loaded by the integration itself; no dashboard resource is needed. After an update and a Home Assistant restart, the new cards load by themselves.

## Manual card

Give automations one or more **labels** (see [First step](#first-step-give-your-automations-labels)). Each label becomes a topic, and each automation in it is explained from its triggers, conditions and actions, for example:

> **When** Garage door becomes open for 10 minutes · **Then** sends a message to Robin

Names, units and state words come from your own Home Assistant, in the user's language. A waiting time that comes from a setting is spelled out: *"Back door goes from closed to open for the time set in “Door alert minutes” (now 10 minutes)"*. Steps it can't put in words (templates, unusual actions) show the **name you gave that step** in the automation editor (⋮ → Rename), or else "does something else"; it never guesses. A **description** written for your family is optional and shows above it.

**Routines** (labelled scripts) come first in their topic, marked *Routine*, with their steps under *Then*. Turn on `run_buttons` to give them a **Start** button; it needs two taps, so a stray tap never runs anything. It's off by default: think about which routines the family should start from a dashboard (never put one that unlocks a door there).

```yaml
type: custom:houselore-manual-card
title: How the house works      # optional; "" hides the title
labels: [heating, garage]        # optional: only these labels, in this order
open: false                      # optional: start with all topics open
run_buttons: false               # optional: Start button on routines (scripts)
layout: list                     # optional: "grid" shows one tile per topic
tone: auto                       # optional: plain, house (the house speaks: I, me) or auto
intro: auto                      # optional: on ("Hej! I'm <home>."), off, your own text, or auto
right_now: auto                  # optional: on, off or auto: a "Right now" line in each topic
```

**One setting for all cards:** Settings → Devices & services → Houselore → **Configure** sets the voice, the intro and the Right now line for every card at once. A card left on `auto` (the default) follows that setting; a card that chooses its own keeps it, so the wall tablet can speak as the house while an admin view stays plain.

**The house speaks** (`tone: house`, English and Norwegian): actions read in the first person ("I message Robin", "I turn off Porch light"), and a short automation gets one sentence such as *"Every day at 20:00, I set Office to 10°."* It's the same facts in other words: Houselore checks that every name, number and time stays the same, and long or branching automations keep just the step-by-step lists. Tip: if you name steps in the editor, name them the same way ("I pick the cleaning mode"), so they fit in.

**Right now** (`right_now: true`): give a device the same label as the topic (Settings → Entities → the device → Labels, for example the garage door in *Garage*) and the topic opens with *"Right now: Garage door closed · Next check 23:00 · Last did 20:00: …"*. Only labelled devices are shown, never guessed ones.

**Topic tiles** (`layout: grid`): each label becomes a tile with its icon, colour and description as a subtitle ("Garage — Opening, closing and reminders"). Tap a tile to open that topic, *Back* to return. Give your labels a short description (Settings → Areas, labels & zones → Labels) and the tiles explain themselves.

**Keep admin notes in the same description.** Everything below a line with only `---` is for admins and never shown on the cards:

```text
When Robin drives away in the car and the garage is open, their phone
shows Keep open for 30 seconds. If they don't tap it, the garage closes.

---
Uses cover.garage_door and the high-importance "Garage" channel.
```

Each automation also shows the newest diary line it caused ("Last did 20:00: Office heater set 17° → 10°").

Both cards have a visual editor (title, labels, height), so no YAML is needed.

## Diary card

```yaml
type: custom:houselore-diary-card
title: What the house did        # optional; "" hides the title
max_height: 320px                # optional: scrolls inside this height
latest: 5                        # optional: only the 5 newest lines, "+ N earlier" for the rest
```

**How busy was the house?** `sensor.houselore_diary_lines_today` counts today's diary lines (0 again at midnight), for a line on your own dashboard:

```yaml
type: markdown
content: "📋 Things I did for you today: {{ states('sensor.houselore_diary_lines_today') }}"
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
| How the cards talk | Plain | *The house speaks* for every card left on `auto` |
| Intro on the manual card | off | "Hej! I'm <home>. Here's how I look after you." |
| Right now line in each topic | off | States of labelled devices, next check, last diary line |

The diary is stored in Home Assistant's own storage and survives restarts.

## Checker

For every automation and script with a label, Houselore checks:

| Warning | When |
| --- | --- |
| Description may be out of date | The family description mentions a number or time (10 minutes, 7°, 23:00) that the setup doesn't contain |
| Description names something it doesn't use | The family description names a device or setting (two words or more, such as "Back door") that the steps don't use any more. Area names and one-word names never count |
| Technical words in the family description | Entity ids or template code above the `---` line |
| Uses something that no longer exists | A step points at an entity Home Assistant no longer has |
| Steps can't be explained | Template steps without a name (⋮ → Rename in the editor) |

It also checks every **dashboard** (not strategy dashboards):

| Warning | When |
| --- | --- |
| Dashboard shows things that no longer exist | A card points at an entity Home Assistant no longer has |
| Dashboard text may be out of date | A markdown card mentions a number or time that no automation, script or setting in the house contains (template parts and list numbers are skipped). Only an example? Ignore it in Repairs |

*Learn more* opens the automation, script or dashboard, and each warning says how to fix it. A missing device in an automation that is switched off gets a calmer warning (nothing goes wrong until it's switched on again). Warnings disappear by themselves once fixed. Checks run at start-up, after automations, scripts or dashboards change or are relabelled, and every 6 hours.

### Checks card (admins)

All of Houselore's warnings in one list, each opening the automation, script or dashboard it's about. Other users see a short note instead; the list itself is only ever sent to admins.

<img src="docs/images/houselore-checks.png" alt="The Houselore checks card: two dashboards whose text mentions a number the setup no longer has, and two switched-off laundry automations that use sensors which no longer exist" width="400">

```yaml
type: custom:houselore-checks-card
title: Houselore checks          # optional; "" hides the title
```

**What the checker is not:** a clean-up tool for the whole house. It only checks the automations your family sees in the manual (the ones with a label) and asks one question: *can the family trust what the manual says?* For house-wide clean-up (unknown entities in every automation and script, unused helpers and so on), use [Spook](https://github.com/frenck/spook). The two work well together. Spook also reports missing entities in automations and dashboards, so you may see that kind of warning from both; the description and naming warnings are Houselore's own.

## Known limitations

- **The manual explains labelled automations and scripts.** Scenes, and scripts without a label, show by name where they are used.
- **The diary starts when you install Houselore** and holds what automations write with `logbook.log` or `houselore.add_entry` (and runs, if you turn that on). It is not a log of every state change; Home Assistant's own Logbook and History are for that.
- **Some steps can't be put in words**, usually templates. They show the step's name if it has one, otherwise "does something else"; the checker lists them.
- **No per-person views.** Everyone signed in to Home Assistant sees the same cards (see above).
- The six newest languages wait for a native speaker's check; see [Languages](#languages).

## Troubleshooting

| Problem | Try this |
| --- | --- |
| The card says *Custom element doesn't exist* | Check that the integration is added (step 3) and Home Assistant was restarted after downloading. Then reload the page without cache (Ctrl+Shift+R, or Cmd+Shift+R on a Mac). In the phone app: Settings → Companion app → Debugging → Reset frontend cache. |
| The card still looks like the old version after an update | Restart Home Assistant, then do the same reload without cache. |
| The manual is empty | Give some automations a label; see [First step](#first-step-give-your-automations-labels). Each label becomes a topic. |
| The diary is empty | Your automations need to write lines with `logbook.log`, or turn on *Write a line every time an automation runs* in the options. |
| Times show as 12-hour (or 24-hour) | The cards follow the time format in your Home Assistant profile. |
| Something else is wrong | Download diagnostics (Settings → Devices & services → Houselore → ⋮ → Download diagnostics; it holds versions, settings and counts; no descriptions, diary text or people. Home Assistant also adds the list of Houselore's Repairs warnings, which name the automations they're about) and turn on debug logging (Settings → Devices & services → Houselore → ⋮ → Enable debug logging), reproduce the problem, and [open an issue](https://github.com/vaibhav-walke/houselore/issues/new/choose) with both files. |

## Removing Houselore

1. Remove the Houselore cards from your dashboards.
2. Settings → Devices & services → Houselore → ⋮ → **Delete**. Its Repairs warnings go with it.
3. In HACS, remove Houselore, then restart Home Assistant.

Deleting the integration also deletes the diary's saved days.

## Roadmap

| Release | Adds |
| --- | --- |
| v0.1 | Manual card and diary card |
| v0.2 | Tap a diary line for why; icons; "last did" in the manual; `---` for admin notes; visual editors |
| v0.3 | Explanations from the real setup (When / Only if / Then), English and Norwegian |
| v0.4 | Checker in Repairs: out-of-date descriptions, technical words, missing entities, unnamed steps |
| v0.5 | 8 languages, own icon, diagnostics |
| v0.6 | Scripts (routines) in the manual with an optional Start button; waiting times from settings ("now 10 minutes"); attribute and multi-entity numeric triggers; event triggers by their own name; checker for scripts, names a description no longer uses, and dashboards; checks card for admins |
| v0.7 | Topic tiles layout for the manual; checker compares dashboard text with the setup |
| v0.8 | Diary lines today sensor; diary card shows only the newest lines if you like |
| v0.9 | The house speaks (`tone: house`), intro, Right now line, friendlier empty states |
| later | See [ROADMAP.md](ROADMAP.md) |

## Languages

| Language | Status |
| --- | --- |
| English | ✅ |
| Norwegian (bokmål) | ✅ |
| Swedish, Danish, German, Dutch, French, Spanish | ✅ new in 0.5, waiting for a native speaker's check |

Houselore follows each person's own Home Assistant language; anything else gets English. State words such as "open", "detected" or "unlocked" come from Home Assistant itself, in every language it supports.

Each language is three small JSON files and no programming: the sentences the manual is built from, the card texts and the setup screens. Anything missing falls back to English. **Native speakers are very welcome** to review a language or add one; [TRANSLATING.md](TRANSLATING.md) shows how.

## Development

```bash
pip install -r requirements_test.txt && pytest          # integration + merge tests
cd frontend && npm ci && npm run build                  # rebuilds the card bundle
```

The built bundle in `custom_components/houselore/frontend/` is committed; CI checks it matches the source. Using an AI coding agent? [AGENTS.md](AGENTS.md) has the project's rules.

## Contributing

Issues, ideas and pull requests are welcome; see [CONTRIBUTING.md](CONTRIBUTING.md).

## Security

See [SECURITY.md](SECURITY.md). Please report problems privately.

## Changelog

See [CHANGELOG.md](CHANGELOG.md).

## Licence

MIT. Houselore is a community project and is not affiliated with or endorsed by Home Assistant or Nabu Casa.

Made by [Vaibhav Walke](https://vaibhavwalke.com) in Oslo.
