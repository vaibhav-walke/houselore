# Changelog

## 0.5.0 (not released yet)

**Six new languages:** Swedish, Danish, German, Dutch, French and Spanish, on the cards, in the explained manual, in the diary icons, on the setup screens and in the Repairs warnings. Houselore follows each person's Home Assistant language (sv-SE, de-CH, … use the base language) and falls back to English. The new languages wait for a native speaker's check.

**Its own icon.** Houselore now shows its icon (a house that talks) in Settings → Devices & services and in HACS, instead of a placeholder (Home Assistant 2026.3 or newer).

**Download diagnostics.** Settings → Devices & services → Houselore → ⋮ → *Download diagnostics* gives one file for bug reports: versions, settings and counts, never descriptions, diary text or people. (Home Assistant adds the list of Houselore's Repairs warnings itself; those name the automations they're about.)

**"By" names people only.** A diary line shows who did it only when that Home Assistant user belongs to a person (Settings → People). Lines from tool and add-on accounts, such as Supervisor, no longer show "by Supervisor".

**Checker fix.** `script.turn_on` (and turn off, toggle, reload) was reported as a missing script; only the scripts they start are checked now.

**Removing Houselore cleans up.** Deleting the integration now also deletes the saved diary.

**One file per language.** Every text has moved out of the code into JSON files, so a new language or a fix needs no programming: see [TRANSLATING.md](TRANSLATING.md). Any key a file lacks shows in English. The tests check that every file has the same keys and placeholders as English.

## 0.4.0 — Chapter One

**The checker.** Houselore now looks after the manual's quality and warns under **Settings → Repairs** (English and Norwegian), for every automation that has a label:

- **Description may be out of date:** the family description mentions a number or time the setup doesn't contain ("says 7° but the setup sets 10°"). Durations match in any unit, and dates in descriptions are ignored.
- **Technical words in the family description:** entity ids or template code above the `---` line.
- **Uses something that no longer exists:** a step points at an entity Home Assistant no longer has. The warning lists the usual fixes, and is calmer when the automation is switched off.
- **Steps that can't be explained:** template steps without a name, with a hint to name them.

Warnings open the automation with *Learn more*, disappear by themselves once fixed, and are checked at start-up, after automations are reloaded or relabelled, and every 6 hours.

Turn the checker off under Houselore → Configure. It only checks what the family sees; for house-wide clean-up, Houselore points to [Spook](https://github.com/frenck/spook).

**Coming next (0.5):** Swedish, Danish, German, Dutch, French and Spanish, with every text in one file per language so native speakers can easily review or add languages.

## 0.3.3

- **Step names fill the gaps.** A step Houselore can't put in words (a template, an unusual action) now shows the name its author gave it in the automation editor (⋮ → Rename), e.g. "Only if: nobody tapped Keep open". Steps Houselore can explain keep its own wording, and descriptions are never used to fill gaps.
- Understands Home Assistant's newer purpose-specific triggers ("door.opened", "light.turned_on" with a target): "Front door has been open for 5 minutes".
- Waits with a time limit read as "waits up to 1 hour until the dryer or the washer starts".

## 0.3.2 — first release

The first public release. Houselore explains your house to everyone who lives in it.

**Manual card**
- One topic per label. Every automation in it is explained from its real setup: **When / Only if / Then**, in English or Norwegian, with your own names, units and Home Assistant's state words.
- About 90 % of steps in real houses are put into words. The rest show as "does something else"; Houselore never guesses.
- Common app events read as plain words ("someone taps a button in a phone message").
- Your own description is optional and shows on top. Text below a line with only `---` is for admins and never shown.
- On/off, when it last ran, the next time-based check, and the newest diary line it caused.

**Diary card**
- What the house did, day by day, with an icon per line.
- Quick repeats are merged ("7° → 8°", "8° → 9°" becomes "7° → 9°"); changes that end where they started disappear; identical lines close together are skipped.
- Tap a line to see why it happened: the automation behind it, explained, or the person who did it.
- Collects `logbook.log` lines, the new `houselore.add_entry` action and, optionally, every automation run.

**Both cards**
- Work for every signed-in user, admin or not, on any dashboard.
- Visual editors; follow the user's language and 12/24-hour setting; use the dashboard's theme.
- New cards load by themselves after an update and a restart.

**Known limits**
- Steps written as templates show as "a custom rule" or "does something else".
- The setup checker (descriptions that disagree with the setup, missing entities) is planned for 0.4.
- The diary starts when Houselore is installed; it does not import older logbook history.
