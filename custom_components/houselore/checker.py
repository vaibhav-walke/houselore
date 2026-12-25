"""The checker: runs the rules on the manual's automations and shows findings in Repairs."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from homeassistant.const import EVENT_HOMEASSISTANT_STARTED
from homeassistant.core import CoreState, Event, HomeAssistant, callback
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.debounce import Debouncer
from homeassistant.helpers.event import async_track_time_interval

from .checks import (
    ALL_RULES,
    NAMEABLE_DOMAINS,
    RULE_DASHBOARD,
    RULE_DASHBOARD_TEXT,
    check_dashboard,
    check_dashboard_text,
    dashboard_texts,
    run_checks,
    setup_numbers,
)
from .const import DOMAIN, LOGGER
from .manual import (
    MANUAL_DOMAINS,
    _raw_config,
    async_prepare,
    family_text,
    make_lookup,
    script_as_automation,
)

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
        self._unsubs.append(self.hass.bus.async_listen("script_reloaded", later))
        self._unsubs.append(self.hass.bus.async_listen("lovelace_updated", later))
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
        """Check every labelled automation and script, and the dashboards; update Repairs."""
        hass = self.hass
        lang = await async_prepare(hass, None)
        lookup = make_lookup(hass, lang)
        ent_reg = er.async_get(hass)

        def exists(entity_id: str) -> bool:
            return hass.states.get(entity_id) is not None or ent_reg.async_get(entity_id) is not None

        names, skip = self._names()
        findings: dict[str, dict[str, Any]] = {}
        for entry in list(ent_reg.entities.values()):
            if entry.domain not in MANUAL_DOMAINS or entry.disabled_by or not entry.labels:
                continue
            config = _raw_config(hass, entry.entity_id)
            if not config:
                continue
            is_script = entry.domain == "script"
            steps = script_as_automation(config) if is_script else config
            state = hass.states.get(entry.entity_id)
            name = state.attributes.get("friendly_name", entry.entity_id) if state else entry.entity_id
            found = run_checks(
                steps, family_text(config.get("description") or ""), exists, lookup, ALL_RULES,
                names=names, skip_names=skip | {name.lower()},
            )
            # A script isn't "switched off"; only automations get the calmer text.
            is_on = is_script or (state is not None and state.state == "on")
            object_id = entry.entity_id.split(".", 1)[1]
            for rule, placeholders in found.items():
                issue_id = f"{rule}.{'script_' if is_script else ''}{object_id}"
                key = f"{rule}_off" if rule == "missing_entities" and not is_on else rule
                if is_script:
                    url = f"/config/script/edit/{object_id}"
                else:
                    url = f"/config/automation/edit/{config['id']}" if config.get("id") else None
                findings[issue_id] = {
                    "rule": rule,
                    "translation_key": key,
                    "entity_id": entry.entity_id,
                    "url": url,
                    "placeholders": {"name": name, **placeholders},
                }

        numbers, clocks = self._house_numbers()
        for url_path, title, dash_config in await self._dashboards():
            text_result = check_dashboard_text(dashboard_texts(dash_config), numbers, clocks)
            if text_result:
                issue_id = f"{RULE_DASHBOARD_TEXT}.{url_path or 'overview'}"
                findings[issue_id] = {
                    "rule": RULE_DASHBOARD_TEXT,
                    "translation_key": RULE_DASHBOARD_TEXT,
                    "entity_id": None,
                    "url": f"/{url_path or 'lovelace'}",
                    "placeholders": {"name": title, **text_result},
                }
            result = check_dashboard(dash_config, exists)
            if result:
                issue_id = f"{RULE_DASHBOARD}.{url_path or 'overview'}"
                findings[issue_id] = {
                    "rule": RULE_DASHBOARD,
                    "translation_key": RULE_DASHBOARD,
                    "entity_id": None,
                    "url": f"/{url_path or 'lovelace'}",
                    "placeholders": {"name": title, **result},
                }

        current = {issue_id for (domain, issue_id) in ir.async_get(hass).issues if domain == DOMAIN}
        for issue_id in current - set(findings):
            ir.async_delete_issue(hass, DOMAIN, issue_id)
        for issue_id, item in findings.items():
            ir.async_create_issue(
                hass,
                DOMAIN,
                issue_id,
                is_fixable=False,
                is_persistent=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key=item["translation_key"],
                translation_placeholders=item["placeholders"],
                learn_more_url=item["url"],
            )
        self.findings = findings
        LOGGER.debug("Houselore checker: %d finding(s)", len(findings))

    def _house_numbers(self) -> tuple[set[float], set[str]]:
        """Every number and time in all automations and scripts, and every setting's value.

        Dashboard text can be about anything in the house, so it is compared
        with all of it, not only the labelled automations (fewer false alarms).
        """
        hass = self.hass
        numbers: set[float] = set()
        clocks: set[str] = set()
        for domain in MANUAL_DOMAINS:
            for state in hass.states.async_all(domain):
                config = _raw_config(hass, state.entity_id)
                if config:
                    found_numbers, found_clocks = setup_numbers(config)
                    numbers |= found_numbers
                    clocks |= found_clocks
        for state in hass.states.async_all(("input_number", "number", "input_datetime", "input_text")):
            values = {"value": state.state}
            values.update({k: v for k, v in state.attributes.items() if k in ("min", "max", "initial")})
            found_numbers, found_clocks = setup_numbers(values)
            numbers |= found_numbers
            clocks |= found_clocks
        return numbers, clocks

    def _names(self) -> tuple[dict[str, set[str]], set[str]]:
        """Names of devices and settings a description may mention.

        Only names of two words or more, so single words like "Office" never
        count, and never a name that is also an area's.
        """
        hass = self.hass
        names: dict[str, set[str]] = {}
        for state in hass.states.async_all():
            if state.domain not in NAMEABLE_DOMAINS:
                continue
            name = (state.attributes.get("friendly_name") or "").strip().lower()
            if len(name.split()) >= 2 and len(name) >= 6:
                names.setdefault(name, set()).add(state.entity_id)
        areas = {area.name.strip().lower() for area in ar.async_get(hass).async_list_areas()}
        return names, areas

    async def _dashboards(self) -> list[tuple[str | None, str, Any]]:
        """(url path, title, config) of every dashboard Houselore can read."""
        out: list[tuple[str | None, str, Any]] = []
        data = self.hass.data.get("lovelace")
        dashboards = getattr(data, "dashboards", None)
        if dashboards is None and isinstance(data, dict):
            dashboards = data.get("dashboards")
        if not dashboards:
            return out
        for url_path, dashboard in list(dashboards.items()):
            try:
                config = await dashboard.async_load(False)
            except Exception as err:  # noqa: BLE001 - an empty or YAML dashboard must not break the checker
                LOGGER.debug("Houselore checker: can't read dashboard %s: %s", url_path, err)
                continue
            if not isinstance(config, dict) or "strategy" in config:
                continue
            info = getattr(dashboard, "config", None) or {}
            title = info.get("title") if isinstance(info, dict) else None
            out.append((url_path, title or config.get("title") or (url_path or "Overview"), config))
        return out


@callback
def async_clear(hass: HomeAssistant) -> None:
    """Remove all of Houselore's Repairs issues."""
    for domain, issue_id in list(ir.async_get(hass).issues):
        if domain == DOMAIN:
            ir.async_delete_issue(hass, DOMAIN, issue_id)
