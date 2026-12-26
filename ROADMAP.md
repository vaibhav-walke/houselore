# Roadmap

What's planned next, and why. Found by using Houselore on a real house; the examples below use made-up names.

## 0.6 — done (Chapter Three)

Scripts in the manual, waiting times from settings, attribute and multi-entity numeric triggers, event triggers by name, checker for scripts, the reverse description check, missing entities on dashboards, and the checks card. See [CHANGELOG.md](CHANGELOG.md).

## 0.7 — done (Chapter Four)

Topic tiles for the manual (`layout: grid`) and a checker rule for dashboard text that no longer matches the setup. See [CHANGELOG.md](CHANGELOG.md).

## 0.8 — done (Chapter Five)

A sensor that counts today's diary lines, and a diary card option to show only the newest lines. See [CHANGELOG.md](CHANGELOG.md).

## 0.9 — done (Chapter Six)

The house speaks for itself (`tone: house`, English and Norwegian), an intro, a Right now line per topic and friendlier empty states. See [CHANGELOG.md](CHANGELOG.md).

## Later

- Checker: **dashboard style rules**, set per house (for example "every on/off setting uses the same card"). Style differs from house to house, so this needs a way to write the rules down first; 0.6 only checks dashboards for missing entities.
- Explain scenes in the manual.
- The house voice in more languages (a `<lang>.house.json` file each; see TRANSLATING.md).
- Dashboard text: also compare units (a number with "kWh" only against settings and steps in kWh), so a matching number elsewhere can't hide an out-of-date one.
