# Roadmap

What's planned next, and why. Found by using Houselore on a real house; the examples below use made-up names.

## 0.6 (planned)

### Scripts in the manual

Today the manual only explains labelled **automations**. Many houses keep their biggest routine in a **script** (a "Good night" button that turns off the lights, locks the door and sends a summary). The family can't find it in the manual.

- Explain labelled scripts the same way as automations (Then only; no When or Only if).
- Show them under their label's topic, marked as a button or routine the family can start.
- Keep the family-safe rules: plain sentences only, never the raw script configuration.

### "For 10 minutes" when the duration is a template

A trigger such as "door open **for** `{{ states('input_number.door_alert_minutes') }}` minutes" is shown today as "Back door goes from closed to open", without the waiting time. That is misleading: it sounds like the alert comes straight away.

- When `for:` holds a template that reads one `input_number`, say "for as long as *Door alert minutes* is set (now 10 minutes)".
- Any other template in `for:`: "after a while", never nothing (the "never guess, but never hide" rule).
- Test: a template duration must never disappear from the sentence.

### Numeric triggers on an attribute

A `numeric_state` trigger on an attribute (for example `current_temperature` below 8 on a heater) is shown as "something else happens". It should read "Office heater's temperature drops below 8 °C for 30 minutes".

### Full trigger and entity lists

A list of entities is shortened to "Kitchen leak sensor, Bathroom leak sensor and 3 more". That's fine for long lists, but:

- A `numeric_state` trigger with several entities shows only the first one today. Use the same "X, Y and N more" form as state triggers.
- Two triggers on the same entities (one with `for:`, one without) should read as two different things, not as the same sentence twice.

### Smaller

- Use a trigger's own name (alias) on event triggers too, such as a phone notification button ("Someone taps Charge now"). Today it falls back to a generic sentence.
- Checker: warn when an automation's family description names an entity that the automation doesn't use any more (the reverse of today's check).

## Later

- Checker: dashboard style rules.
- A card listing the Repairs warnings, for admins.
