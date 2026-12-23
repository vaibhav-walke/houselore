"""The manual: plain-language topics built from automation labels and descriptions.

Only family-safe fields leave this module: names, descriptions, on/off and
times. Entity ids of the automations are included so the cards can link a
diary line to its explanation, but no configuration is ever sent.
"""

from __future__ import annotations

from datetime import datetime, time, timedelta
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import label_registry as lr
from homeassistant.util import dt as dt_util

_WEEKDAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


def _raw_config(hass: HomeAssistant, entity_id: str) -> dict[str, Any] | None:
    component = hass.data.get("automation")
    if component is None or not hasattr(component, "get_entity"):
        return None
    entity = component.get_entity(entity_id)
    config = getattr(entity, "raw_config", None)
    return config if isinstance(config, dict) else None


ADMIN_SEPARATOR = "---"


def family_text(description: str) -> str:
    """The part of a description meant for the family: everything above a line "---"."""
    lines = []
    for line in (description or "").splitlines():
        if line.strip() == ADMIN_SEPARATOR:
            break
        lines.append(line)
    return "\n".join(lines).strip()


def describe(hass: HomeAssistant, entity_id: str) -> dict[str, Any] | None:
    """One automation as the family sees it."""
    state = hass.states.get(entity_id)
    if state is None:
        return None
    config = _raw_config(hass, entity_id) or {}
    return {
        "entity_id": entity_id,
        "name": state.attributes.get("friendly_name", entity_id),
        "description": family_text(config.get("description") or ""),
        "last_line": _last_lines(hass).get(entity_id),
        "on": state.state == "on",
        "last_run": state.attributes.get("last_triggered"),
        "next_run": _next_run(hass, config),
    }


def build_manual(hass: HomeAssistant, labels: list[str] | None = None) -> list[dict[str, Any]]:
    """Topics, one per label, each with its described automations."""
    ent_reg = er.async_get(hass)
    label_reg = lr.async_get(hass)
    topics: dict[str, dict[str, Any]] = {}

    for entry in ent_reg.entities.values():
        if entry.domain != "automation" or entry.disabled_by or not entry.labels:
            continue
        item = describe(hass, entry.entity_id)
        if item is None or not item["description"]:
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
    for topic in ordered:
        topic["automations"].sort(key=lambda a: a["name"].lower())
    return ordered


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
