"""Explain an automation from its real configuration, in plain words.

Pure Python: the caller passes a ``Lookup`` that knows names and state words,
so this module can be tested without Home Assistant. Anything it cannot put
in words becomes "does something else" rather than a guess.

Output: {"when": [...], "only_if": [...], "then": [...]}, each a list of
short sentences.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Callable

MAX_DEPTH = 3

T = {
    "en": {
        "at": "at {time}",
        "every_day_at": "every day at {time}",
        "on_days": "on {days}",
        "every_n_min": "every {n} minutes",
        "every_n_h": "every {n} hours",
        "every_min": "every minute",
        "every_h": "every hour",
        "at_time_in": "at the time set in {name}",
        "changes_to": "{name} becomes {state}",
        "changes_from_to": "{name} goes from {old} to {state}",
        "changes": "{name} changes",
        "for": "{what} for {dur}",
        "above": "{name} goes above {value}",
        "below": "{name} goes below {value}",
        "between_v": "{name} is between {low} and {high}",
        "sun": "at {event}",
        "sun_offset": "{dur} {rel} {event}",
        "before": "before",
        "after": "after",
        "sunrise": "sunrise",
        "sunset": "sunset",
        "zone_enter": "{who} arrives at {zone}",
        "zone_leave": "{who} leaves {zone}",
        "ha_start": "Home Assistant starts",
        "ha_stop": "Home Assistant shuts down",
        "event": "the event “{event}” happens",
        "ev_button": "someone taps a button in a phone message",
        "ev_cleared": "a phone message is swiped away",
        "ev_received": "a phone message arrives",
        "ev_tag": "an NFC tag is scanned",
        "ev_ha_start": "Home Assistant starts",
        "ev_ios_action": "someone runs an action on their iPhone",
        "ev_zha": "a Zigbee button is pressed",
        "ev_reload": "automations are reloaded",
        "say": "someone says “{text}”",
        "custom_rule": "a custom rule becomes true",
        "other_trigger": "something else happens",
        "is": "{name} is {state}",
        "is_not": "{name} is not {state}",
        "case": "{cond}: {then}",
        "is_above": "{name} is above {value}",
        "is_below": "{name} is below {value}",
        "time_between": "between {after} and {before}",
        "time_after": "after {after}",
        "time_before": "before {before}",
        "custom_cond": "a custom rule is true",
        "any_of": "one of these: {items}",
        "not": "not: {items}",
        "dark": "it is dark",
        "light": "it is light",
        "in_zone": "{who} is at {zone}",
        "turn_on": "turns on {names}",
        "turn_off": "turns off {names}",
        "toggle": "switches {names}",
        "open": "opens {names}",
        "close": "closes {names}",
        "stop_cover": "stops {names}",
        "lock": "locks {names}",
        "unlock": "unlocks {names}",
        "set_temp": "sets {names} to {temp}°",
        "set_value": "sets {names} to {value}",
        "select": "sets {names} to “{value}”",
        "press": "presses {names}",
        "scene": "sets the scene {names}",
        "run": "runs “{names}”",
        "message": "sends a message to {who}",
        "message_phone": "a phone",
        "diary": "writes in the diary",
        "notice": "shows a notice in Home Assistant",
        "speak": "plays or says something on {names}",
        "vacuum_start": "starts {names}",
        "vacuum_home": "sends {names} back to its dock",
        "reload": "reloads {names}",
        "fire_event": "sends the signal “{event}”",
        "wait": "waits {dur}",
        "wait_until": "waits until {what}",
        "wait_until_max": "waits up to {dur} until {what}",
        "pt_event": "{names} {verb}",
        "pt_for": "{names} has been {state} for {dur}",
        "pt_opened": ("opens", "open"),
        "pt_closed": ("closes", "closed"),
        "pt_turned_on": ("turns on", "on"),
        "pt_turned_off": ("turns off", "off"),
        "pt_locked": ("locks", "locked"),
        "pt_unlocked": ("unlocks", "unlocked"),
        "pt_detected": ("detects something", "detecting"),
        "pt_cleared": ("clears", "clear"),
        "if_then": "if {cond}: {then}",
        "if_then_else": "if {cond}: {then}; otherwise {otherwise}",
        "choose": "depending on the situation: {items}",
        "otherwise": "otherwise {then}",
        "repeat": "repeats: {items}",
        "stop": "stops",
        "only_continues": "only goes on if {cond}",
        "do_other": "does something else",
        "the_chosen": "the chosen device",
        "and": "and",
        "or": "or",
        "n_more": "{first} and {n} more",
        "after_trigger": "after “{what}”",
        "sec": ("second", "seconds"),
        "min": ("minute", "minutes"),
        "hour": ("hour", "hours"),
        "day": ("day", "days"),
        "days": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
        "weekdays": "on weekdays",
        "weekend": "at the weekend",
    },
    "nb": {
        "at": "kl. {time}",
        "every_day_at": "hver dag kl. {time}",
        "on_days": "på {days}",
        "every_n_min": "hvert {n}. minutt",
        "every_n_h": "hver {n}. time",
        "every_min": "hvert minutt",
        "every_h": "hver time",
        "at_time_in": "på tiden satt i {name}",
        "changes_to": "{name} blir {state}",
        "changes_from_to": "{name} går fra {old} til {state}",
        "changes": "{name} endrer seg",
        "for": "{what} i {dur}",
        "above": "{name} går over {value}",
        "below": "{name} går under {value}",
        "between_v": "{name} er mellom {low} og {high}",
        "sun": "ved {event}",
        "sun_offset": "{dur} {rel} {event}",
        "before": "før",
        "after": "etter",
        "sunrise": "soloppgang",
        "sunset": "solnedgang",
        "zone_enter": "{who} kommer til {zone}",
        "zone_leave": "{who} forlater {zone}",
        "ha_start": "Home Assistant starter",
        "ha_stop": "Home Assistant slås av",
        "event": "hendelsen «{event}» skjer",
        "ev_button": "noen trykker på en knapp i en telefonmelding",
        "ev_cleared": "en telefonmelding blir sveipet bort",
        "ev_received": "en telefonmelding kommer fram",
        "ev_tag": "en NFC-brikke blir skannet",
        "ev_ha_start": "Home Assistant starter",
        "ev_ios_action": "noen kjører en handling på iPhonen sin",
        "ev_zha": "en Zigbee-knapp blir trykket",
        "ev_reload": "automasjonene lastes inn på nytt",
        "say": "noen sier «{text}»",
        "custom_rule": "en egen regel blir sann",
        "other_trigger": "noe annet skjer",
        "is": "{name} er {state}",
        "is_not": "{name} er ikke {state}",
        "case": "{cond}: {then}",
        "is_above": "{name} er over {value}",
        "is_below": "{name} er under {value}",
        "time_between": "mellom {after} og {before}",
        "time_after": "etter {after}",
        "time_before": "før {before}",
        "custom_cond": "en egen regel er sann",
        "any_of": "ett av disse: {items}",
        "not": "ikke: {items}",
        "dark": "det er mørkt",
        "light": "det er lyst",
        "in_zone": "{who} er i {zone}",
        "turn_on": "slår på {names}",
        "turn_off": "slår av {names}",
        "toggle": "veksler {names}",
        "open": "åpner {names}",
        "close": "lukker {names}",
        "stop_cover": "stopper {names}",
        "lock": "låser {names}",
        "unlock": "låser opp {names}",
        "set_temp": "setter {names} til {temp}°",
        "set_value": "setter {names} til {value}",
        "select": "setter {names} til «{value}»",
        "press": "trykker på {names}",
        "scene": "bruker scenen {names}",
        "run": "kjører «{names}»",
        "message": "sender en melding til {who}",
        "message_phone": "en telefon",
        "diary": "skriver i dagboken",
        "notice": "viser en melding i Home Assistant",
        "speak": "spiller av eller sier noe på {names}",
        "vacuum_start": "starter {names}",
        "vacuum_home": "sender {names} tilbake til laderen",
        "reload": "laster inn {names} på nytt",
        "fire_event": "sender signalet «{event}»",
        "wait": "venter {dur}",
        "wait_until": "venter til {what}",
        "wait_until_max": "venter opptil {dur} til {what}",
        "pt_event": "{names} {verb}",
        "pt_for": "{names} har vært {state} i {dur}",
        "pt_opened": ("åpnes", "åpen"),
        "pt_closed": ("lukkes", "lukket"),
        "pt_turned_on": ("slås på", "på"),
        "pt_turned_off": ("slås av", "av"),
        "pt_locked": ("låses", "låst"),
        "pt_unlocked": ("låses opp", "ulåst"),
        "pt_detected": ("oppdager noe", "aktiv"),
        "pt_cleared": ("blir klar", "klar"),
        "if_then": "hvis {cond}: {then}",
        "if_then_else": "hvis {cond}: {then}; ellers {otherwise}",
        "choose": "avhengig av situasjonen: {items}",
        "otherwise": "ellers {then}",
        "repeat": "gjentar: {items}",
        "stop": "stopper",
        "only_continues": "fortsetter bare hvis {cond}",
        "do_other": "gjør noe annet",
        "the_chosen": "den valgte enheten",
        "and": "og",
        "or": "eller",
        "n_more": "{first} og {n} til",
        "after_trigger": "etter «{what}»",
        "sec": ("sekund", "sekunder"),
        "min": ("minutt", "minutter"),
        "hour": ("time", "timer"),
        "day": ("dag", "dager"),
        "days": ["man", "tir", "ons", "tor", "fre", "lør", "søn"],
        "weekdays": "på hverdager",
        "weekend": "i helgen",
    },
}

_DAY_KEYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]

# Events Home Assistant and its apps send, in plain words.
_KNOWN_EVENTS = {
    "mobile_app_notification_action": "ev_button",
    "mobile_app_notification_cleared": "ev_cleared",
    "mobile_app_notification_received": "ev_received",
    "tag_scanned": "ev_tag",
    "homeassistant_start": "ev_ha_start",
    "ios.action_fired": "ev_ios_action",
    "zha_event": "ev_zha",
    "automation_reloaded": "ev_reload",
}
_TEMPLATE = re.compile(r"\{\{|\{%")


@dataclass
class Lookup:
    """What the explainer needs to know about the house."""

    name: Callable[[str], str] = lambda entity_id: entity_id
    state_word: Callable[[str, str], str] = lambda entity_id, state: state
    unit: Callable[[str], str] = lambda entity_id: ""
    area: Callable[[str], str] = lambda area_id: area_id
    label: Callable[[str], str] = lambda label_id: label_id
    lang: str = "en"
    trigger_ids: dict[str, str] = field(default_factory=dict)
    _t: dict[str, Any] = field(init=False, repr=False)

    def __post_init__(self) -> None:
        self._t = T.get(self.lang, T["en"])

    def t(self, key: str, **kw: Any) -> str:
        return self._t[key].format(**kw)

    def raw(self, key: str) -> Any:
        return self._t[key]


# ---- helpers -------------------------------------------------------------


def _list(value: Any) -> list:
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def _is_template(value: Any) -> bool:
    return isinstance(value, str) and bool(_TEMPLATE.search(value))


def _join(lk: Lookup, items: list[str], word: str = "and") -> str:
    items = [i for i in items if i]
    if len(items) <= 1:
        return "".join(items)
    return f"{', '.join(items[:-1])} {lk.raw(word)} {items[-1]}"


def _names(lk: Lookup, entity_ids: Any, area_ids: Any = None, word: str = "and", label_ids: Any = None) -> str:
    out = []
    for lid in _list(label_ids):
        out.append(lk.label(lid) if isinstance(lid, str) and not _is_template(lid) else lk.raw("the_chosen"))
    for eid in _list(entity_ids):
        if _is_template(eid) or not isinstance(eid, str):
            out.append(lk.raw("the_chosen"))
        elif eid != "all":
            out.append(lk.name(eid))
    for aid in _list(area_ids):
        out.append(lk.area(aid) if isinstance(aid, str) and not _is_template(aid) else lk.raw("the_chosen"))
    out = list(dict.fromkeys(out))
    if len(out) > 3:
        return lk.t("n_more", first=_join(lk, out[:2], word).replace(f" {lk.raw(word)} ", ", "), n=len(out) - 2)
    return _join(lk, out, word) or lk.raw("the_chosen")


def _clock(value: str) -> str:
    parts = value.split(":")
    if len(parts) >= 2 and parts[0].isdigit() and parts[1].isdigit():
        return f"{int(parts[0]):02d}:{int(parts[1]):02d}"
    return value


def _duration(lk: Lookup, value: Any) -> str | None:
    seconds = 0.0
    if isinstance(value, (int, float)):
        seconds = float(value)
    elif isinstance(value, str):
        if _is_template(value):
            return None
        parts = [float(p) for p in value.split(":") if p.replace(".", "", 1).isdigit()]
        if len(parts) == 3:
            seconds = parts[0] * 3600 + parts[1] * 60 + parts[2]
        elif len(parts) == 2:
            seconds = parts[0] * 3600 + parts[1] * 60
        elif len(parts) == 1:
            seconds = parts[0]
        else:
            return None
    elif isinstance(value, dict):
        if any(_is_template(v) or not isinstance(v, (int, float, str)) for v in value.values()):
            return None
        seconds = (
            float(value.get("days", 0)) * 86400
            + float(value.get("hours", 0)) * 3600
            + float(value.get("minutes", 0)) * 60
            + float(value.get("seconds", 0))
        )
    else:
        return None
    for unit, size in (("day", 86400), ("hour", 3600), ("min", 60)):
        if seconds >= size and seconds % size == 0:
            n = int(seconds // size)
            words = lk.raw(unit)
            return f"{n} {words[0] if n == 1 else words[1]}"
    if seconds >= 60:
        n = round(seconds / 60, 1)
        return f"{n:g} {lk.raw('min')[1]}"
    n = int(seconds)
    words = lk.raw("sec")
    return f"{n} {words[0] if n == 1 else words[1]}"


def _days(lk: Lookup, weekday: Any) -> str | None:
    days = [d for d in _list(weekday) if d in _DAY_KEYS]
    if not days:
        return None
    if days == _DAY_KEYS[:5]:
        return lk.raw("weekdays")
    if sorted(days, key=_DAY_KEYS.index) == ["sat", "sun"]:
        return lk.raw("weekend")
    return lk.t("on_days", days=_join(lk, [lk.raw("days")[_DAY_KEYS.index(d)] for d in days]))


def _value(lk: Lookup, entity_id: str, value: Any) -> str:
    if isinstance(value, str) and "." in value and not _is_template(value):
        return lk.name(value)  # compared against another entity
    unit = lk.unit(entity_id) if isinstance(entity_id, str) else ""
    return f"{value:g}{(' ' + unit) if unit and unit != '°C' else ('°' if unit == '°C' else '')}" if isinstance(value, (int, float)) else str(value)


def _with_for(lk: Lookup, text: str, conf: dict) -> str:
    dur = _duration(lk, conf.get("for")) if conf.get("for") is not None else None
    return lk.t("for", what=text, dur=dur) if dur else text


# ---- step names ----------------------------------------------------------
# A step Houselore cannot put in words may have a name the author gave it in
# the editor ("alias"). That name belongs to the step itself, so it is used
# for those steps only; descriptions are never used to fill gaps.

_FALLBACKS = ("other_trigger", "custom_cond", "custom_rule", "do_other")


def _named(lk: Lookup, step: Any, text: str | None) -> str | None:
    if not isinstance(step, dict):
        return text
    alias = step.get("alias")
    if not isinstance(alias, str) or not alias.strip():
        return text
    fallbacks = {lk.raw(k) for k in _FALLBACKS}
    if text is None or text in fallbacks:
        return alias.strip()
    waiting = lk.t("wait_until", what=lk.raw("custom_rule"))
    if text == waiting:
        return alias.strip()
    return text


def trigger_text(lk: Lookup, trig: Any) -> str:
    return _named(lk, trig, _trigger_text(lk, trig)) or lk.raw("other_trigger")


def condition_text(lk: Lookup, cond: Any, depth: int = 0) -> str | None:
    text = _condition_text(lk, cond, depth)
    if text is None and isinstance(cond, dict) and cond.get("condition") == "trigger":
        return None  # "which trigger fired" checks stay out even when named
    return _named(lk, cond, text)


def action_text(lk: Lookup, step: Any, depth: int = 0) -> str | None:
    text = _action_text(lk, step, depth)
    if text is None:
        return None  # variables and the like stay out even when named
    return _named(lk, step, text)


# ---- triggers ------------------------------------------------------------


def _trigger_text(lk: Lookup, trig: Any) -> str:
    if not isinstance(trig, dict):
        return lk.raw("other_trigger")
    kind = trig.get("trigger") or trig.get("platform")
    if kind == "time":
        out = []
        for at in _list(trig.get("at")):
            if isinstance(at, str) and "." in at:
                out.append(lk.t("at_time_in", name=lk.name(at)))
            elif isinstance(at, str):
                out.append(_clock(at))
        days = _days(lk, trig.get("weekday"))
        times = _join(lk, out)
        if not out:
            return lk.raw("other_trigger")
        if all("." not in str(a) for a in _list(trig.get("at"))):
            text = lk.t("every_day_at", time=times) if not days else f"{days} {lk.t('at', time=times)}"
        else:
            text = times + (f" {days}" if days else "")
        return text
    if kind == "time_pattern":
        minutes, hours = str(trig.get("minutes", "")), str(trig.get("hours", ""))
        if minutes.startswith("/"):
            n = minutes[1:]
            return lk.raw("every_min") if n == "1" else lk.t("every_n_min", n=n)
        if hours.startswith("/"):
            n = hours[1:]
            return lk.raw("every_h") if n == "1" else lk.t("every_n_h", n=n)
        return lk.raw("other_trigger")
    if kind == "state":
        eids = _list(trig.get("entity_id"))
        if not eids or trig.get("attribute"):
            return lk.raw("other_trigger")
        name = _names(lk, eids, word="or")
        first = eids[0] if isinstance(eids[0], str) else ""
        to = trig.get("to")
        frm = trig.get("from")
        if to is not None and not isinstance(to, list) and not _is_template(to):
            state = lk.state_word(first, str(to))
            if frm is not None and not isinstance(frm, list):
                text = lk.t("changes_from_to", name=name, old=lk.state_word(first, str(frm)), state=state)
            else:
                text = lk.t("changes_to", name=name, state=state)
        else:
            text = lk.t("changes", name=name)
        return _with_for(lk, text, trig)
    if kind == "numeric_state":
        eid = _list(trig.get("entity_id"))[0] if trig.get("entity_id") else ""
        if not eid or trig.get("attribute") or trig.get("value_template"):
            return lk.raw("other_trigger")
        name = lk.name(eid)
        above, below = trig.get("above"), trig.get("below")
        if above is not None and below is not None:
            text = lk.t("between_v", name=name, low=_value(lk, eid, above), high=_value(lk, eid, below))
        elif above is not None:
            text = lk.t("above", name=name, value=_value(lk, eid, above))
        elif below is not None:
            text = lk.t("below", name=name, value=_value(lk, eid, below))
        else:
            return lk.raw("other_trigger")
        return _with_for(lk, text, trig)
    if kind == "sun":
        event = lk.raw("sunset" if trig.get("event") == "sunset" else "sunrise")
        offset = trig.get("offset")
        if offset:
            text = str(offset) if not isinstance(offset, dict) else ""
            negative = text.startswith("-") or (isinstance(offset, dict) and any(float(v) < 0 for v in offset.values()))
            dur = _duration(lk, text.lstrip("-+") if text else {k: abs(float(v)) for k, v in offset.items()})
            if dur:
                return lk.t("sun_offset", dur=dur, rel=lk.raw("before" if negative else "after"), event=event)
        return lk.t("sun", event=event)
    if kind == "zone":
        who = _names(lk, trig.get("entity_id"), word="or")
        zone = lk.name(trig.get("zone", "zone.home"))
        return lk.t("zone_leave" if trig.get("event") == "leave" else "zone_enter", who=who, zone=zone)
    if kind == "homeassistant":
        return lk.raw("ha_stop" if trig.get("event") == "shutdown" else "ha_start")
    if kind == "event":
        event = trig.get("event_type")
        if isinstance(event, str) and event in _KNOWN_EVENTS:
            return lk.raw(_KNOWN_EVENTS[event])
        if isinstance(event, str) and not _is_template(event):
            return lk.t("event", event=event.replace("_", " "))
        return lk.raw("other_trigger")
    if kind == "conversation":
        commands = [c for c in _list(trig.get("command")) if isinstance(c, str)]
        return lk.t("say", text=commands[0]) if commands else lk.raw("other_trigger")
    if kind == "template":
        return lk.raw("custom_rule")
    if isinstance(kind, str) and "." in kind and not _is_template(kind):
        return _purpose_trigger(lk, kind, trig)
    return lk.raw("other_trigger")


def _purpose_trigger(lk: Lookup, kind: str, trig: dict) -> str:
    """Newer purpose-specific triggers, e.g. trigger: door.opened with a target."""
    name = kind.split(".", 1)[1]
    target = trig.get("target") or {}
    entity_ids = target.get("entity_id")
    area_ids, label_ids = target.get("area_id"), target.get("label_id")
    if not (entity_ids or area_ids or label_ids):
        return lk.raw("other_trigger")
    names = _names(lk, entity_ids, area_ids, word="or", label_ids=label_ids)
    key = f"pt_{name}"
    words = lk._t.get(key)
    options = trig.get("options") or {}
    dur = _duration(lk, options.get("for")) if options.get("for") is not None else None
    if words and dur:
        return lk.t("pt_for", names=names, state=words[1], dur=dur)
    if words:
        return lk.t("pt_event", names=names, verb=words[0])
    return lk.t("pt_event", names=names, verb=name.replace("_", " "))


# ---- conditions ----------------------------------------------------------


def _condition_text(lk: Lookup, cond: Any, depth: int = 0) -> str | None:
    """None means: leave it out (e.g. "which trigger fired" checks)."""
    if isinstance(cond, str):
        return lk.raw("custom_cond")
    if not isinstance(cond, dict) or depth > MAX_DEPTH:
        return lk.raw("custom_cond")
    kind = cond.get("condition")
    if kind == "trigger":
        texts = [lk.trigger_ids[i] for i in _list(cond.get("id")) if i in lk.trigger_ids]
        return lk.t("after_trigger", what=_join(lk, texts, "or")) if texts else None
    if kind == "state":
        eids = _list(cond.get("entity_id"))
        if not eids or cond.get("attribute"):
            return lk.raw("custom_cond")
        first = eids[0] if isinstance(eids[0], str) else ""
        if eids == ["sun.sun"] and _list(cond.get("state")) in (["below_horizon"], ["above_horizon"]):
            return lk.raw("dark" if _list(cond.get("state")) == ["below_horizon"] else "light")
        states = [lk.state_word(first, str(s)) for s in _list(cond.get("state"))]
        text = lk.t("is", name=_names(lk, eids), state=_join(lk, states).replace(f" {lk.raw('and')} ", " / "))
        return _with_for(lk, text, cond)
    if kind == "numeric_state":
        eid = _list(cond.get("entity_id"))[0] if cond.get("entity_id") else ""
        if not eid or cond.get("attribute") or cond.get("value_template"):
            return lk.raw("custom_cond")
        name = lk.name(eid)
        above, below = cond.get("above"), cond.get("below")
        if above is not None and below is not None:
            return lk.t("between_v", name=name, low=_value(lk, eid, above), high=_value(lk, eid, below))
        if above is not None:
            return lk.t("is_above", name=name, value=_value(lk, eid, above))
        if below is not None:
            return lk.t("is_below", name=name, value=_value(lk, eid, below))
        return lk.raw("custom_cond")
    if kind == "time":
        parts = []
        after, before = cond.get("after"), cond.get("before")
        fmt = lambda v: lk.name(v) if isinstance(v, str) and "." in v else _clock(str(v))  # noqa: E731
        if after and before:
            parts.append(lk.t("time_between", after=fmt(after), before=fmt(before)))
        elif after:
            parts.append(lk.t("time_after", after=fmt(after)))
        elif before:
            parts.append(lk.t("time_before", before=fmt(before)))
        days = _days(lk, cond.get("weekday"))
        if days:
            parts.append(days)
        return " ".join(parts) or lk.raw("custom_cond")
    if kind == "sun":
        if cond.get("after") == "sunset" or cond.get("before") == "sunrise":
            return lk.raw("dark")
        if cond.get("after") == "sunrise" or cond.get("before") == "sunset":
            return lk.raw("light")
        return lk.raw("custom_cond")
    if kind == "zone":
        return lk.t("in_zone", who=_names(lk, cond.get("entity_id")), zone=lk.name(cond.get("zone", "zone.home")))
    if kind in ("and", "or", "not"):
        inner = [condition_text(lk, c, depth + 1) for c in _list(cond.get("conditions"))]
        inner = [i for i in inner if i]
        if not inner:
            return None
        if kind == "and":
            return _join(lk, inner)
        if kind == "or":
            return inner[0] if len(inner) == 1 else lk.t("any_of", items="; ".join(inner))
        subs = _list(cond.get("conditions"))
        if len(subs) == 1 and isinstance(subs[0], dict) and subs[0].get("condition") == "state":
            sub = subs[0]
            eids = _list(sub.get("entity_id"))
            first = eids[0] if eids and isinstance(eids[0], str) else ""
            states = [lk.state_word(first, str(x)) for x in _list(sub.get("state")) if x not in ("unavailable", "unknown")]
            if eids and states:
                return lk.t("is_not", name=_names(lk, eids), state=_join(lk, states, "or"))
        return lk.t("not", items="; ".join(inner))
    return lk.raw("custom_cond")


def conditions_text(lk: Lookup, conds: Any, depth: int = 0) -> list[str]:
    out = [condition_text(lk, c, depth) for c in _list(conds)]
    return [o for o in out if o]


# ---- actions -------------------------------------------------------------

_SIMPLE = {
    "turn_on": "turn_on",
    "turn_off": "turn_off",
    "toggle": "toggle",
    "open_cover": "open",
    "close_cover": "close",
    "stop_cover": "stop_cover",
    "lock": "lock",
    "unlock": "unlock",
    "press": "press",
    "start": "vacuum_start",
    "return_to_base": "vacuum_home",
    "reload": "reload",
    "reload_config_entry": "reload",
}


def _target(step: dict) -> tuple[Any, Any, Any]:
    target = step.get("target") or {}
    data = step.get("data") or {}
    entity_ids = target.get("entity_id") or step.get("entity_id") or data.get("entity_id")
    area_ids = target.get("area_id") or data.get("area_id")
    label_ids = target.get("label_id") or data.get("label_id")
    return entity_ids, area_ids, label_ids


def _action_text(lk: Lookup, step: Any, depth: int = 0) -> str | None:
    """None means: leave it out (variables and the like)."""
    if not isinstance(step, dict) or depth > MAX_DEPTH:
        return lk.raw("do_other")
    if "variables" in step and len(step) <= 2:
        return None
    if "delay" in step:
        dur = _duration(lk, step["delay"])
        return lk.t("wait", dur=dur) if dur else lk.raw("do_other")
    if "wait_for_trigger" in step:
        triggers = [trigger_text(lk, tr) for tr in _list(step["wait_for_trigger"])]
        what = _join(lk, triggers, "or")
        dur = _duration(lk, step["timeout"]) if step.get("timeout") is not None else None
        return lk.t("wait_until_max", dur=dur, what=what) if dur else lk.t("wait_until", what=what)
    if "wait_template" in step:
        return lk.t("wait_until", what=lk.raw("custom_rule"))
    if "condition" in step and "action" not in step and "service" not in step:
        cond = condition_text(lk, step, depth)
        return lk.t("only_continues", cond=cond) if cond else None
    if "if" in step:
        cond = _join(lk, conditions_text(lk, step["if"], depth + 1)) or lk.raw("custom_cond")
        then = _join(lk, actions_text(lk, step.get("then"), depth + 1))
        if step.get("else"):
            otherwise = _join(lk, actions_text(lk, step.get("else"), depth + 1))
            return lk.t("if_then_else", cond=cond, then=then, otherwise=otherwise)
        return lk.t("if_then", cond=cond, then=then)
    if "choose" in step:
        cases = choose_cases(lk, step, depth)
        if not cases:
            return lk.raw("do_other")
        return lk.t("choose", items="; ".join(lk.t("case", cond=c, then=t) if c else t for c, t in cases))
    if "repeat" in step:
        inner = actions_text(lk, (step["repeat"] or {}).get("sequence"), depth + 1)
        return lk.t("repeat", items=_join(lk, inner))
    if "parallel" in step or "sequence" in step:
        inner = actions_text(lk, step.get("parallel") or step.get("sequence"), depth + 1)
        return _join(lk, inner) or None
    if "stop" in step:
        return lk.raw("stop")
    if "event" in step and isinstance(step["event"], str):
        return lk.t("fire_event", event=step["event"].replace("_", " "))
    if "scene" in step:
        return lk.t("scene", names=lk.name(step["scene"]))

    service = step.get("action") or step.get("service")
    if not isinstance(service, str) or "." not in service or _is_template(service):
        return lk.raw("do_other")
    domain, name = service.split(".", 1)
    data = step.get("data") or {}
    entity_ids, area_ids, label_ids = _target(step)
    if label_ids:
        area_ids = None

    if domain == "notify":
        who = lk.name(f"notify.{name}") if not name.startswith("mobile_app_") else lk.raw("message_phone")
        return lk.t("message", who=who)
    if domain == "script":
        if name in ("turn_on", "turn_off"):
            return lk.t("run", names=_names(lk, entity_ids))
        label = lk.name(service)
        if "notify" in name:
            who = re.sub(r"^(notify|varsle)\s*(to\s*)?", "", label, flags=re.IGNORECASE).strip() or label
            return lk.t("message", who=who)
        return lk.t("run", names=label)
    if domain == "logbook":
        return lk.raw("diary")
    if domain == "persistent_notification":
        return lk.raw("notice")
    if domain == "tts" or (domain == "media_player" and name in ("play_media", "volume_set")):
        return lk.t("speak", names=_names(lk, data.get("media_player_entity_id") or entity_ids, area_ids))
    if domain == "climate" and name == "set_temperature" and "temperature" in data:
        temp = data["temperature"]
        temp = f"{temp:g}" if isinstance(temp, (int, float)) else lk.raw("the_chosen") if _is_template(temp) else str(temp)
        return lk.t("set_temp", names=_names(lk, entity_ids, area_ids), temp=temp)
    if name in ("set_value", "set_datetime") and ("value" in data or name == "set_datetime"):
        value = data.get("value", "")
        value = f"{value:g}" if isinstance(value, (int, float)) else ("…" if _is_template(value) else str(value))
        return lk.t("set_value", names=_names(lk, entity_ids, area_ids), value=value)
    if name == "select_option" and "option" in data and not _is_template(data["option"]):
        return lk.t("select", names=_names(lk, entity_ids, area_ids), value=data["option"])
    if domain == "scene" and name == "turn_on":
        return lk.t("scene", names=_names(lk, entity_ids))
    if name in _SIMPLE and (entity_ids or area_ids or label_ids):
        return lk.t(_SIMPLE[name], names=_names(lk, entity_ids, area_ids, label_ids=label_ids))
    return lk.raw("do_other")


def choose_cases(lk: Lookup, step: dict, depth: int) -> list[tuple[str, str]]:
    """(condition, actions) per option; options doing the same thing are merged."""
    cases: list[tuple[str, str]] = []
    for option in _list(step.get("choose")):
        if not isinstance(option, dict):
            continue
        cond = _join(lk, conditions_text(lk, option.get("conditions"), depth + 1)) or lk.raw("custom_cond")
        then = _join(lk, actions_text(lk, option.get("sequence"), depth + 1))
        cases.append((cond, then))
    if step.get("default"):
        cases.append(("", lk.t("otherwise", then=_join(lk, actions_text(lk, step["default"], depth + 1)))))
    thens = {t for _, t in cases}
    if len(cases) > 1 and len(thens) == 1:
        return [("", cases[0][1])]
    return cases


def _cap(text: str) -> str:
    return text[:1].upper() + text[1:] if text else text


def actions_text(lk: Lookup, actions: Any, depth: int = 0) -> list[str]:
    if depth == 0:
        # At the top, each "choose" option becomes its own line: easier to read.
        out: list[str | None] = []
        for a in _list(actions):
            if isinstance(a, dict) and "choose" in a:
                cases = _safe(lambda a=a: choose_cases(lk, a, depth), [])
                out.extend(_cap(lk.t("case", cond=c, then=t)) if c else t for c, t in cases)
            else:
                out.append(action_text(lk, a, depth))
        merged: list[str] = []
        for line in out:
            if line and (not merged or merged[-1] != line):
                merged.append(line)
        return merged
    out = [action_text(lk, a, depth) for a in _list(actions)]
    merged: list[str] = []
    for line in out:
        if line and (not merged or merged[-1] != line):
            merged.append(line)
    return merged


def explain(lk: Lookup, config: dict[str, Any]) -> dict[str, list[str]]:
    """When / only if / then for one automation configuration."""
    triggers = config.get("triggers", config.get("trigger"))
    conditions = config.get("conditions", config.get("condition"))
    actions = config.get("actions", config.get("action"))
    when: list[str] = []
    for trig in _list(triggers):
        text = _safe(lambda: trigger_text(lk, trig), lk.raw("other_trigger"))
        if isinstance(trig, dict) and isinstance(trig.get("id"), str):
            lk.trigger_ids[trig["id"]] = text
        when.append(text)
    return {
        "when": list(dict.fromkeys(when)),
        "only_if": _safe(lambda: conditions_text(lk, conditions), [lk.raw("custom_cond")]),
        "then": _safe(lambda: actions_text(lk, actions), [lk.raw("do_other")]),
    }


def _safe(make: Callable[[], Any], fallback: Any) -> Any:
    """An odd configuration must never break the card."""
    try:
        return make()
    except Exception:  # noqa: BLE001
        return fallback
