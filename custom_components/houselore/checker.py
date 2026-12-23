"""The checker: runs the rules on the manual's automations and shows findings in Repairs."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from homeassistant.const import EVENT_HOMEASSISTANT_STARTED
from homeassistant.core import CoreState, Event, HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.debounce import Debouncer
from homeassistant.helpers.event import async_track_time_interval

from .checks import ALL_RULES, run_checks
from .const import DOMAIN, LOGGER
from .manual import _raw_config, async_prepare, family_text, make_lookup

INTERVAL = timedelta(hours=6)


class Checker:
    """Keeps Houselore's Repairs issues in step with the house."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self.findings: dict[str, dict[str, Any]] = {}
        self._unsubs: list = []
        self._debouncer = Debouncer(
            hass, LOGGER, cooldown=30, immediate=False, function=self.async_run
        )

    async def async_start(self) -> None:
        @callback
        def later(_event: Event | None = None) -> None:
            self._debouncer.async_schedule_call()

        if self.hass.state is CoreState.running:
            later()
        else:
            self._unsubs.append(self.hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STARTED, later))
        self._unsubs.append(self.hass.bus.async_listen("automation_reloaded", later))
        self._unsubs.append(self.hass.bus.async_listen(er.EVENT_ENTITY_REGISTRY_UPDATED, later))
        self._unsubs.append(async_track_time_interval(self.hass, self._interval, INTERVAL))

    async def _interval(self, _now: Any) -> None:
        await self.async_run()

    async def async_stop(self) -> None:
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()
        self._debouncer.async_cancel()

    async def async_run(self) -> None:
        """Check every labelled automation and update Repairs."""
        hass = self.hass
        lang = await async_prepare(hass, None)
        lookup = make_lookup(hass, lang)
        ent_reg = er.async_get(hass)

        def exists(entity_id: str) -> bool:
            return hass.states.get(entity_id) is not None or ent_reg.async_get(entity_id) is not None

        findings: dict[str, dict[str, Any]] = {}
        for entry in list(ent_reg.entities.values()):
            if entry.domain != "automation" or entry.disabled_by or not entry.labels:
                continue
            config = _raw_config(hass, entry.entity_id)
            if not config:
                continue
            state = hass.states.get(entry.entity_id)
            name = state.attributes.get("friendly_name", entry.entity_id) if state else entry.entity_id
            found = run_checks(config, family_text(config.get("description") or ""), exists, lookup, ALL_RULES)
            is_on = state is not None and state.state == "on"
            for rule, placeholders in found.items():
                issue_id = f"{rule}.{entry.entity_id.split('.', 1)[1]}"
                # A switched-off automation can't misbehave: same warning, calmer text.
                key = f"{rule}_off" if rule == "missing_entities" and not is_on else rule
                findings[issue_id] = {
                    "rule": rule,
                    "translation_key": key,
                    "entity_id": entry.entity_id,
                    "config_id": config.get("id"),
                    "placeholders": {"name": name, **placeholders},
                }

        current = {issue_id for (domain, issue_id) in ir.async_get(hass).issues if domain == DOMAIN}
        for issue_id in current - set(findings):
            ir.async_delete_issue(hass, DOMAIN, issue_id)
        for issue_id, item in findings.items():
            config_id = item["config_id"]
            ir.async_create_issue(
                hass,
                DOMAIN,
                issue_id,
                is_fixable=False,
                is_persistent=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key=item["translation_key"],
                translation_placeholders=item["placeholders"],
                learn_more_url=f"/config/automation/edit/{config_id}" if config_id else None,
            )
        self.findings = findings
        LOGGER.debug("Houselore checker: %d finding(s)", len(findings))


@callback
def async_clear(hass: HomeAssistant) -> None:
    """Remove all of Houselore's Repairs issues."""
    for domain, issue_id in list(ir.async_get(hass).issues):
        if domain == DOMAIN:
            ir.async_delete_issue(hass, DOMAIN, issue_id)
