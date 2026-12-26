"""The manual: plain-language topics built from automation labels and descriptions.

Only family-safe fields leave this module: names, descriptions, on/off and
times. Entity ids of the automations are included so the cards can link a
diary line to its explanation, but no configuration is ever sent.
"""

from __future__ import annotations

from datetime import datetime, time, timedelta
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import label_registry as lr
from homeassistant.helpers.translation import (
    async_get_cached_translations,
    async_get_translations,
)
from homeassistant.util import dt as dt_util

from .explainer import Lookup, explain
from .phrases import LANGUAGES

_WEEKDAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


def _raw_config(hass: HomeAssistant, entity_id: str) -> dict[str, Any] | None:
    """The stored configuration of an automation or a script (never sent to the browser)."""
    component = hass.data.get(entity_id.split(".", 1)[0])
    if component is None or not hasattr(component, "get_entity"):
        return None
    entity = component.get_entity(entity_id)
    config = getattr(entity, "raw_config", None)
    return config if isinstance(config, dict) else None


ADMIN_SEPARATOR = "---"
MANUAL_DOMAINS = ("automation", "script")


def family_text(description: str) -> str:
    """The part of a description meant for the family: everything above a line "---"."""
    lines = []
    for line in (description or "").splitlines():
        if line.strip() == ADMIN_SEPARATOR:
            break
        lines.append(line)
    return "\n".join(lines).strip()


def phrase_language(language: str | None) -> str:
    """The phrase file for a Home Assistant language ("sv-SE" → "sv"); English if none."""
    lang = (language or "en").lower().replace("_", "-")
    if lang.startswith(("no", "nn")):
        lang = "nb"
    if lang in LANGUAGES:
        return lang
    base = lang.split("-")[0]
    return base if base in LANGUAGES else "en"


async def async_prepare(hass: HomeAssistant, language: str | None) -> str:
    """Load Home Assistant's state words for the language; returns the language used."""
    lang = language or hass.config.language or "en"
    domains = sorted({s.domain for s in hass.states.async_all()})
    await async_get_translations(hass, lang, "entity_component", domains)
    return lang


def make_lookup(hass: HomeAssistant, language: str, tone: str = "plain") -> Lookup:
    """Names and words from this house, in the user's language."""
    area_reg = ar.async_get(hass)
    label_reg = lr.async_get(hass)

    def name(entity_id: str) -> str:
        state = hass.states.get(entity_id)
        if state is not None:
            return state.attributes.get("friendly_name") or entity_id
        return entity_id.split(".", 1)[-1].replace("_", " ")

    def state_word(entity_id: str, value: str) -> str:
        if not entity_id or "." not in entity_id:
            return value
        domain = entity_id.split(".", 1)[0]
        state = hass.states.get(entity_id)
        device_class = (state.attributes.get("device_class") if state else None) or "_"
        words = async_get_cached_translations(hass, language, "entity_component", domain)
        for cls in (device_class, "_"):
            word = words.get(f"component.{domain}.entity_component.{cls}.state.{value}")
            if word:
                return word.lower()
        return value.replace("_", " ")

    def unit(entity_id: str) -> str:
        state = hass.states.get(entity_id)
        return (state.attributes.get("unit_of_measurement") or "") if state else ""

    def area(area_id: str) -> str:
        entry = area_reg.async_get_area(area_id)
        return entry.name if entry else area_id.replace("_", " ")

    def label(label_id: str) -> str:
        entry = label_reg.async_get_label(label_id)
        return entry.name if entry else label_id.replace("_", " ")

    def current(entity_id: str) -> str | None:
        state = hass.states.get(entity_id)
        return state.state if state else None

    return Lookup(
        name=name, state_word=state_word, unit=unit, area=area, label=label,
        state=current, lang=phrase_language(language), tone=tone,
    )


def script_as_automation(config: dict[str, Any]) -> dict[str, Any]:
    """A script explained like an automation: only its steps (no When, no Only if)."""
    return {"actions": config.get("sequence") or []}


def describe(
    hass: HomeAssistant, entity_id: str, language: str | None = None, tone: str = "plain"
) -> dict[str, Any] | None:
    """One automation or script as the family sees it."""
    state = hass.states.get(entity_id)
    if state is None:
        return None
    config = _raw_config(hass, entity_id) or {}
    lang = language or hass.config.language or "en"
    is_script = entity_id.startswith("script.")
    explained = None
    if config:
        lookup = make_lookup(hass, lang, tone)
        explained = explain(lookup, script_as_automation(config) if is_script else config)
    return {
        "explained": explained,
        "entity_id": entity_id,
        "kind": "script" if is_script else "automation",
        "name": state.attributes.get("friendly_name", entity_id),
        "description": family_text(config.get("description") or ""),
        "last_line": _last_lines(hass).get(entity_id),
        # A script is "on" while it runs; for the family it is a routine they can start.
        "on": state.state == "on",
        "last_run": state.attributes.get("last_triggered"),
        "next_run": None if is_script else _next_run(hass, config),
    }


def build_manual(
    hass: HomeAssistant, labels: list[str] | None = None, language: str | None = None, tone: str = "plain"
) -> list[dict[str, Any]]:
    """Topics, one per label, each with its described automations and a "right now" summary."""
    ent_reg = er.async_get(hass)
    label_reg = lr.async_get(hass)
    topics: dict[str, dict[str, Any]] = {}

    for entry in ent_reg.entities.values():
        if entry.domain not in MANUAL_DOMAINS or entry.disabled_by or not entry.labels:
            continue
        item = describe(hass, entry.entity_id, language, tone)
        if item is None:
            continue
        for label_id in entry.labels:
            if labels and label_id not in labels:
                continue
            label = label_reg.async_get_label(label_id)
            if label is None:
                continue
            topic = topics.setdefault(
                label_id,
                {
                    "id": label_id,
                    "name": label.name,
                    "icon": label.icon,
                    "color": label.color,
                    "description": label.description,
                    "automations": [],
                },
            )
            topic["automations"].append(item)

    ordered = sorted(
        topics.values(),
        key=lambda t: labels.index(t["id"]) if labels else t["name"].lower(),
    )
    lookup = make_lookup(hass, language or hass.config.language or "en", tone)
    for topic in ordered:
        # Routines (scripts) first: they are what the family can start themselves.
        topic["automations"].sort(key=lambda a: (a["kind"] != "script", a["name"].lower()))
        topic["now"] = _right_now(hass, ent_reg, lookup, topic)
    return ordered


RIGHT_NOW_MAX = 3


def _right_now(hass: HomeAssistant, ent_reg: er.EntityRegistry, lookup: Lookup, topic: dict[str, Any]) -> dict[str, Any]:
    """What the topic looks like right now, from facts only.

    States come only from devices the admin gave the same label (nothing is
    picked by guessing), plus the soonest next check and the newest diary line
    among the topic's automations.
    """
    states = []
    for entry in ent_reg.entities.values():
        if topic["id"] not in entry.labels or entry.domain in MANUAL_DOMAINS or entry.disabled_by:
            continue
        state = hass.states.get(entry.entity_id)
        if state is None or state.state in ("unknown", "unavailable"):
            continue
        unit = state.attributes.get("unit_of_measurement")
        value = f"{state.state} {unit}" if unit else lookup.state_word(entry.entity_id, state.state)
        states.append({"name": lookup.name(entry.entity_id), "state": value})
    states.sort(key=lambda x: x["name"].lower())
    nexts = [a["next_run"] for a in topic["automations"] if a.get("next_run")]
    lasts = [a["last_line"] for a in topic["automations"] if a.get("last_line")]
    return {
        "states": states[:RIGHT_NOW_MAX],
        "next": min(nexts) if nexts else None,
        "last": max(lasts, key=lambda line: line.get("ts", 0)) if lasts else None,
    }


def _last_lines(hass: HomeAssistant) -> dict[str, dict[str, Any]]:
    diary = hass.data.get("houselore", {}).get("diary")
    return diary.last_by_automation() if diary else {}


# ---- next run for simple time triggers ---------------------------------


def _next_run(hass: HomeAssistant, config: dict[str, Any]) -> str | None:
    """Next time a plain time trigger fires, or None if it has none."""
    triggers = config.get("triggers") or config.get("trigger") or []
    if isinstance(triggers, dict):
        triggers = [triggers]
    now = dt_util.now()
    best: datetime | None = None
    for trig in triggers:
        if not isinstance(trig, dict):
            continue
        if (trig.get("trigger") or trig.get("platform")) != "time":
            continue
        ats = trig.get("at")
        for at in ats if isinstance(ats, list) else [ats]:
            when = _next_at(hass, at, now, trig.get("weekday"))
            if when and (best is None or when < best):
                best = when
    return best.isoformat() if best else None


def _next_at(hass: HomeAssistant, at: Any, now: datetime, weekday: Any) -> datetime | None:
    if not isinstance(at, str):
        return None
    if "." in at:  # an input_datetime or sensor
        state = hass.states.get(at)
        if state is None:
            return None
        parsed = dt_util.parse_datetime(state.state)
        if parsed is not None:
            parsed = dt_util.as_local(parsed)
            return parsed if parsed > now else None
        at = state.state
    clock = dt_util.parse_time(at)
    if clock is None:
        return None
    days = weekday if isinstance(weekday, list) else ([weekday] if weekday else None)
    for offset in range(8):
        day = (now + timedelta(days=offset)).date()
        if days and _WEEKDAYS[day.weekday()] not in days:
            continue
        when = datetime.combine(day, time(clock.hour, clock.minute, clock.second), now.tzinfo)
        if when > now:
            return when
    return None
