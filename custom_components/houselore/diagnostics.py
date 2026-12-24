"""Download diagnostics: versions, settings and counts, nothing private.

No automation names, descriptions, diary text, people or entity ids: the file
is meant to be attached to a public bug report.
"""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import __version__ as HA_VERSION
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.loader import async_get_integration

from .const import DOMAIN
from .manual import phrase_language
from .phrases import LANGUAGES


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: ConfigEntry) -> dict[str, Any]:
    """What a maintainer needs to understand a bug report."""
    integration = await async_get_integration(hass, DOMAIN)
    data = hass.data.get(DOMAIN, {})
    diary = data.get("diary")
    checker = data.get("checker")

    automations = [e for e in er.async_get(hass).entities.values() if e.domain == "automation"]
    labelled = [e for e in automations if e.labels]

    days: dict[str, int] = {}
    if diary is not None:
        days = {day: len(diary.entries(day)) for day in diary.days()}

    findings: dict[str, int] = {}
    if checker is not None:
        for issue_id in checker.findings:
            rule = issue_id.split(".", 1)[0]
            findings[rule] = findings.get(rule, 0) + 1

    return {
        "houselore_version": str(integration.version),
        "home_assistant_version": HA_VERSION,
        "language": hass.config.language,
        "phrase_language": phrase_language(hass.config.language),
        "languages_available": list(LANGUAGES),
        "options": dict(entry.options),
        "automations": {"total": len(automations), "with_label": len(labelled)},
        "diary": {
            "running": diary is not None,
            "days": len(days),
            "lines_per_day": list(days.values()),
        },
        "checker": {"running": checker is not None, "warnings_by_rule": findings},
    }
