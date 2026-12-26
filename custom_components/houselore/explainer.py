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

from .phrases import phrases_for  # phrases/<lang>.json, and <lang>.<tone>.json for a tone

MAX_DEPTH = 3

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
# A template that reads one setting: states('input_number.x') or states.input_number.x.state
_SETTING = re.compile(
    r"""states\(\s*['"](input_number\.[a-z0-9_]+)['"]\s*\)|states\.(input_number\.[a-z0-9_]+)\.state"""
)
_ANY_ENTITY = re.compile(r"\b[a-z_]+\.[a-z0-9_]+\b")
_UNIT_KEYS = {"s": "seconds", "sec": "seconds", "second": "seconds", "seconds": "seconds",
              "min": "minutes", "minute": "minutes", "minutes": "minutes",
              "h": "hours", "hour": "hours", "hours": "hours", "d": "days", "day": "days", "days": "days"}
# Attributes whose values are temperatures, shown with a degree sign.
_TEMP_ATTRS = {"current_temperature", "temperature", "target_temp_low", "target_temp_high"}


@dataclass
class Lookup:
    """What the explainer needs to know about the house."""

    name: Callable[[str], str] = lambda entity_id: entity_id
    state_word: Callable[[str, str], str] = lambda entity_id, state: state
    unit: Callable[[str], str] = lambda entity_id: ""
    area: Callable[[str], str] = lambda area_id: area_id
    label: Callable[[str], str] = lambda label_id: label_id
    # Current state of an entity, used only to say what a setting is now set to.
    state: Callable[[str], str | None] = lambda entity_id: None
    lang: str = "en"
    tone: str = "plain"
    trigger_ids: dict[str, str] = field(default_factory=dict)
    _t: dict[str, Any] = field(init=False, repr=False)

    def __post_init__(self) -> None:
        self._t = phrases_for(self.lang, self.tone)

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


def _setting_of(template: str) -> str | None:
    """The one input_number a template reads, if it reads exactly one entity."""
    found = {a or b for a, b in _SETTING.findall(template)}
    if len(found) != 1:
        return None
    setting = next(iter(found))
    others = {e for e in _ANY_ENTITY.findall(template) if e != setting and e.split(".")[0] in ("input_number", "sensor", "number", "input_text", "input_select", "binary_sensor", "input_boolean")}
    return None if others else setting


def _template_duration(lk: Lookup, value: Any) -> tuple[str | None, str | None] | None:
    """(setting name, its current duration) for a duration that reads one setting.

    Returns None when the value has no template; (None, None) when it has one
    Houselore can't follow, so the caller says "a while" instead of nothing.
    """
    if isinstance(value, dict):
        templated = {k: v for k, v in value.items() if _is_template(v)}
        if not templated:
            return None
        if len(templated) != 1 or len(value) != 1:
            return (None, None)
        key, template = next(iter(templated.items()))
        unit = _UNIT_KEYS.get(key)
    elif _is_template(value):
        key, template, unit = None, value, None
    else:
        return None
    setting = _setting_of(template)
    if not setting:
        return (None, None)
    name = lk.name(setting)
    if unit is None:
        unit = _UNIT_KEYS.get((lk.unit(setting) or "").strip().lower())
    current = lk.state(setting)
    dur = None
    if unit and current not in (None, "", "unknown", "unavailable"):
        try:
            dur = _duration(lk, {unit: float(current)})
        except (TypeError, ValueError):
            dur = None
    return (name, dur)


def _for_phrase(lk: Lookup, base: str, text: str, value: Any) -> str:
    """text + its waiting time; base is "for" or "wait". A time is never dropped."""
    if value is None:
        return text
    templ = _template_duration(lk, value)
    if templ is not None:
        name, dur = templ
        if name and dur:
            return lk.t(f"{base}_set", what=text, name=name, dur=dur)
        if name:
            return lk.t(f"{base}_set_plain", what=text, name=name)
        return lk.t(f"{base}_while", what=text)
    dur = _duration(lk, value)
    if dur:
        return lk.t(base, what=text, dur=dur) if base == "for" else lk.t("wait", dur=dur)
    return lk.t(f"{base}_while", what=text)


def _with_for(lk: Lookup, text: str, conf: dict) -> str:
    return _for_phrase(lk, "for", text, conf.get("for"))


def _attr_name(lk: Lookup, entity_id: str, attribute: str) -> str:
    """ "Office heater's temperature" for an attribute of an entity."""
    words = lk.raw("attrs")
    attr = words.get(attribute) if isinstance(words, dict) else None
    return lk.t("attr_of", name=lk.name(entity_id), attr=attr or attribute.replace("_", " "))


def _attr_value(lk: Lookup, attribute: str, value: Any) -> str:
    if isinstance(value, (int, float)):
        return f"{value:g}°" if attribute in _TEMP_ATTRS else f"{value:g}"
    if isinstance(value, str) and "." in value and not _is_template(value):
        return lk.name(value)
    return str(value)


def _numeric_text(lk: Lookup, conf: dict, keys: tuple[str, str, str]) -> str | None:
    """Shared by numeric_state triggers and conditions. keys: (between, above, below)."""
    eids = [e for e in _list(conf.get("entity_id")) if isinstance(e, str)]
    if not eids or conf.get("value_template"):
        return None
    attribute = conf.get("attribute")
    if attribute is not None and (not isinstance(attribute, str) or _is_template(attribute)):
        return None
    first = eids[0]
    if attribute:
        names = [_attr_name(lk, e, attribute) for e in eids]
        names = list(dict.fromkeys(names))
        if len(names) > 3:
            name = lk.t("n_more", first=", ".join(names[:2]), n=len(names) - 2)
        else:
            name = _join(lk, names, "or")
        fmt = lambda v: _attr_value(lk, attribute, v)  # noqa: E731
    else:
        name = _names(lk, eids, word="or")
        fmt = lambda v: _value(lk, first, v)  # noqa: E731
    above, below = conf.get("above"), conf.get("below")
    if _is_template(above) or _is_template(below):
        return None
    if above is not None and below is not None:
        return lk.t(keys[0], name=name, low=fmt(above), high=fmt(below))
    if above is not None:
        return lk.t(keys[1], name=name, value=fmt(above))
    if below is not None:
        return lk.t(keys[2], name=name, value=fmt(below))
    return None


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
    if isinstance(trig, dict) and (trig.get("trigger") or trig.get("platform")) == "event":
        alias = trig.get("alias")
        if isinstance(alias, str) and alias.strip():
            return alias.strip()  # the author's own name for this event says more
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
        text = _numeric_text(lk, trig, ("between_v", "above", "below"))
        if text is None:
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
    wait = options.get("for")
    if words and wait is not None:
        dur = _duration(lk, wait) if _template_duration(lk, wait) is None else None
        if dur:
            return lk.t("pt_for", names=names, state=words[1], dur=dur)
        # A waiting time that comes from a setting (or a template): say so, never drop it.
        return _for_phrase(lk, "for", lk.t("pt_state", names=names, state=words[1]), wait)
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
        return _numeric_text(lk, cond, ("between_v", "is_above", "is_below")) or lk.raw("custom_cond")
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
        return _for_phrase(lk, "wait", "", step["delay"])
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
        otherwise = _join(lk, actions_text(lk, step.get("else"), depth + 1)) if step.get("else") else ""
        if otherwise and not then:
            return lk.t("unless_then", cond=cond, then=otherwise)  # "if closed: (nothing); otherwise close"
        if otherwise:
            return lk.t("if_then_else", cond=cond, then=then, otherwise=otherwise)
        return lk.t("if_then", cond=cond, then=then) if then else None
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
    out = {
        "when": list(dict.fromkeys(when)),
        "only_if": _safe(lambda: conditions_text(lk, conditions), [lk.raw("custom_cond")]),
        "then": _safe(lambda: actions_text(lk, actions), [lk.raw("do_other")]),
    }
    if "summary" in lk._t:
        kinds = {(t.get("trigger") or t.get("platform")) for t in _list(triggers) if isinstance(t, dict)}
        timed = bool(kinds) and kinds <= {"time", "time_pattern", "sun"}
        branches = any(isinstance(a, dict) and "choose" in a for a in _list(actions))
        fallbacks = [lk.raw(k) for k in _FALLBACKS]
        vague = any(f in line for f in fallbacks for lines in out.values() for line in lines)
        # One sentence only when it reads well: no "depending on…" branches, nothing vague.
        out["summary"] = None if branches or vague else _safe(lambda: summary(lk, out, timed), None)
    return out


SUMMARY_MAX_LINES = 3
SUMMARY_MAX_CHARS = 240


def summary(lk: Lookup, parts: dict[str, list[str]], timed: bool = False) -> str | None:
    """One sentence in the house's own voice: "If X, I message Robin." (tones only).

    Made only from the same When / Only if / Then lines, so it can never say
    more than they do.
    """
    if not parts["then"] or len(parts["then"]) > SUMMARY_MAX_LINES or len(parts["when"]) > SUMMARY_MAX_LINES:
        return None  # a long automation reads better as the step-by-step lists
    then = lk.raw("then_join").join(parts["then"])
    when = f" {lk.raw('or')} ".join(parts["when"])
    cond = f" {lk.raw('and')} ".join(parts["only_if"])
    if not when:
        text = lk.t("summary_routine", then=then)
    elif timed:  # "Every day at 20:00, I …" reads better than "If every day at 20:00, I …"
        text = lk.t("summary_time_only" if cond else "summary_time", when=when, cond=cond, then=then)
    elif cond:
        text = lk.t("summary_only", when=when, cond=cond, then=then)
    else:
        text = lk.t("summary", when=when, then=then)
    return _cap(text) if len(text) <= SUMMARY_MAX_CHARS else None


def _safe(make: Callable[[], Any], fallback: Any) -> Any:
    """An odd configuration must never break the card."""
    try:
        return make()
    except Exception:  # noqa: BLE001
        return fallback
