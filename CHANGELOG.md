# Changelog

## 0.9.0 — Chapter Six

**The house can speak for itself.** New card option `tone: house` (manual and diary): the house talks in the first person. "Then: sends a message to Robin" becomes "I message Robin", and a short automation gets one sentence on top, such as *"If Back door goes from off to on for 10 minutes, I message Robin."* or *"Every day at 20:00, I set Office to 10°."* Only the wording changes: tests check that every name, number and time is the same as in the plain wording, and the sentence is built only from the When / Only if / Then lines. Long automations, ones with "depending on…" branches and ones with steps Houselore can't explain keep just the lists. English and Norwegian for now; other languages stay plain.

**A friendlier frame.**
- `intro: true` on the manual card: "Hej! I'm Base Camp. Here's how I look after you." (the home's name from Home Assistant), or `intro: "your own text"`.
- `right_now: true`: each topic opens with a *Right now* line, made only from facts: the state of devices you gave the same label (for example the garage door in *Garage*), the next check and the newest diary line. Nothing is picked by guessing: no label on a device, no state.
- Friendlier empty manual and diary in the house voice ("Quiet day: I haven't needed to do anything yet.").

**One setting for all cards, or per card.** Houselore → Configure now has *How the cards talk*, *Intro* and *Right now* for the whole house. Each card follows it (`auto`, the default) or chooses its own in the card editor, so the wall tablet can speak as the house while an admin view stays plain.

Everything is off by default, so nothing changes until you choose it.

## 0.8.0 — Chapter Five

**Diary lines today.** A new sensor, `sensor.houselore_diary_lines_today`, counts today's diary lines, for a dashboard line such as "Things I did for you today: 12". It starts again at 0 at midnight. Only the number: the lines themselves stay in the cards.

**Show only the newest lines.** The diary card has a new option, `latest: 5`: it shows the 5 newest lines and a "+ 7 earlier · show all" button for the rest, so the diary fits a wall tablet without scrolling. Picking another day folds it again.

All new texts are in all 8 languages.

## 0.7.0 — Chapter Four

**Topic tiles.** The manual card has a new layout, `layout: grid`: one tile per topic with its icon, colour and the label's description as a subtitle. Tap a tile to open that topic (routines first), and *Back* to return. Nothing extra to write: the tiles use what your labels already have. The old layout stays the default.

**The checker reads your dashboard text.** Many houses explain themselves in markdown cards ("How it works"). Houselore now compares the numbers and times in that text with everything the house's automations, scripts and settings contain, and warns when one matches nothing any more ("Car charging: 10" when the charger now aims for 9.3). Template parts and list numbers are skipped. Was it only an example? Ignore the warning in Repairs.

All new texts are in all 8 languages.

## 0.6.1

**Made-up names in the examples and tests.** The README example and the tests now use invented people (Robin, Kim) instead of real ones, as the project's own rules ask. No change to how Houselore works.

## 0.6.0 — Chapter Three

**Routines in the manual.** Label a script (Good night, Leaving home …) and it shows in that topic as a *routine*, first in the list, with its steps under *Then*. The card can give routines a **Start** button (`run_buttons: true`, off by default); it needs two taps. The family still never gets a script's configuration, only sentences.

**Waiting times are never dropped.** A trigger such as "open *for* `{{ states('input_number.door_alert_minutes') }}` minutes" now reads *"… for the time set in “Door alert minutes” (now 10 minutes)"*. Any other template in a waiting time reads "for a while", and a templated delay "waits a while", instead of nothing or "does something else".

**Clearer numeric triggers.** A trigger or condition on an attribute reads *"Study heater's temperature goes below 8° for 30 minutes"* instead of "something else happens". Several entities in one numeric trigger are all named ("A, B and 2 more"), not only the first.

**Event triggers by their own name.** A trigger on a phone-notification button that you named in the editor ("Robin taps Open the gate") shows that name instead of a generic sentence.

**The checker looks further.**
- Labelled **scripts** are checked like automations (*Learn more* opens the script).
- New warning: **the description names something it doesn't use** — a device or setting of two words or more, mentioned in the family description but no longer used anywhere in the steps. Area names, the automation's own name and one-word names never count.
- New warning: **a dashboard shows things that no longer exist** (cards pointing at missing entities). Strategy dashboards are skipped.
- Checks also run after scripts or dashboards change.

**Checks card.** `custom:houselore-checks-card` lists all of Houselore's warnings in one place for admins, each opening what it's about. Non-admins see a short note; the list stays admin-only.

**Fix:** an *if* step with only an *otherwise* part read "if … : ; otherwise …". It now reads "unless …: …".

All new texts are in all 8 languages.

## 0.5.0 — Chapter Two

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
