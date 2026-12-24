"""The diary: collects what the house did, merges it and keeps it per day."""

from __future__ import annotations

from collections import OrderedDict
from datetime import timedelta
from typing import Any

from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import (
    CONF_DAYS_KEPT,
    CONF_DUPLICATE_WINDOW,
    CONF_LOG_RUNS,
    CONF_MERGE_WINDOW,
    DEFAULT_DAYS_KEPT,
    DEFAULT_DUPLICATE_WINDOW,
    DEFAULT_LOG_RUNS,
    DEFAULT_MERGE_WINDOW,
    DOMAIN,
    SIGNAL_DIARY_UPDATED,
)
from .icons import pick_icon
from .merge import add_entry

STORAGE_VERSION = 1
STORAGE_KEY = f"{DOMAIN}.diary"
EVENT_LOGBOOK_ENTRY = "logbook_entry"
EVENT_AUTOMATION_TRIGGERED = "automation_triggered"
_CONTEXT_CACHE_SIZE = 500


class Diary:
    """Holds the diary days and keeps them up to date."""

    def __init__(self, hass: HomeAssistant, options: dict[str, Any]) -> None:
        self.hass = hass
        self.days_kept = int(options.get(CONF_DAYS_KEPT, DEFAULT_DAYS_KEPT))
        self.merge_window = float(options.get(CONF_MERGE_WINDOW, DEFAULT_MERGE_WINDOW))
        self.duplicate_window = float(
            options.get(CONF_DUPLICATE_WINDOW, DEFAULT_DUPLICATE_WINDOW)
        )
        self.log_runs = bool(options.get(CONF_LOG_RUNS, DEFAULT_LOG_RUNS))
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self._days: dict[str, list[dict[str, Any]]] = {}
        # context id -> the automation run that created it
        self._runs: OrderedDict[str, dict[str, Any]] = OrderedDict()
        self._unsubs: list = []

    async def async_start(self) -> None:
        """Load stored days and start listening."""
        stored = await self._store.async_load()
        if stored:
            self._days = stored.get("days", {})
        self._prune()
        self._unsubs.append(
            self.hass.bus.async_listen(EVENT_AUTOMATION_TRIGGERED, self._on_run)
        )
        self._unsubs.append(
            self.hass.bus.async_listen(EVENT_LOGBOOK_ENTRY, self._on_logbook)
        )

    async def async_stop(self) -> None:
        """Stop listening and save."""
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()
        await self._store.async_save({"days": self._days})

    # ---- reading -------------------------------------------------------

    def days(self) -> list[str]:
        """Days that have entries, newest first."""
        return sorted((d for d, e in self._days.items() if e), reverse=True)

    def entries(self, day: str | None = None) -> list[dict[str, Any]]:
        """Entries of one day (default today), newest first."""
        day = day or dt_util.now().date().isoformat()
        return list(reversed(self._days.get(day, [])))

    def last_by_automation(self) -> dict[str, dict[str, Any]]:
        """The newest diary line caused by each automation."""
        found: dict[str, dict[str, Any]] = {}
        for day in self.days():
            for entry in reversed(self._days.get(day, [])):
                cause = entry.get("cause") or {}
                entity_id = cause.get("entity_id")
                if cause.get("type") == "automation" and entity_id and entity_id not in found:
                    found[entity_id] = {
                        "ts": entry["ts"],
                        "name": entry.get("name", ""),
                        "message": entry.get("message", ""),
                    }
        return found

    # ---- writing -------------------------------------------------------

    @callback
    def async_add(
        self,
        name: str,
        message: str,
        cause: dict[str, Any] | None = None,
        ts: float | None = None,
        icon: str | None = None,
        entity_id: str | None = None,
    ) -> str:
        """Add one line, applying the merge rules."""
        ts = ts if ts is not None else dt_util.utcnow().timestamp()
        day = dt_util.as_local(dt_util.utc_from_timestamp(ts)).date().isoformat()
        entries = self._days.setdefault(day, [])
        if icon is None:
            state = self.hass.states.get(entity_id) if entity_id else None
            icon = pick_icon(
                name,
                message,
                state.attributes.get("icon") if state else None,
                entity_id.split(".")[0] if entity_id else None,
                (cause or {}).get("type"),
            )
        result = add_entry(
            entries,
            {"ts": ts, "name": name, "message": message, "cause": cause, "icon": icon},
            self.merge_window,
            self.duplicate_window,
        )
        if result != "skipped":
            self._prune()
            self._store.async_delay_save(lambda: {"days": self._days}, 10)
            async_dispatcher_send(self.hass, SIGNAL_DIARY_UPDATED, day)
        return result

    @callback
    def _prune(self) -> None:
        oldest = (dt_util.now().date() - timedelta(days=self.days_kept - 1)).isoformat()
        for day in [d for d in self._days if d < oldest]:
            del self._days[day]

    # ---- listeners -----------------------------------------------------

    @callback
    def _on_run(self, event: Event) -> None:
        entity_id = event.data.get("entity_id")
        name = event.data.get("name") or entity_id
        cause = {"type": "automation", "entity_id": entity_id, "name": name}
        self._runs[event.context.id] = cause
        while len(self._runs) > _CONTEXT_CACHE_SIZE:
            self._runs.popitem(last=False)
        if self.log_runs:
            self.async_add(name, "ran", cause)

    @callback
    def _on_logbook(self, event: Event) -> None:
        name = event.data.get("name") or event.data.get("entity_id") or ""
        message = event.data.get("message") or ""
        if not message:
            return
        cause = self._runs.get(event.context.id)
        if cause is None and event.context.parent_id:
            cause = self._runs.get(event.context.parent_id)
        if cause is None and event.context.user_id:
            cause = {"type": "user", "name": person_name(self.hass, event.context.user_id)}
        self.async_add(name, message, cause, entity_id=event.data.get("entity_id"))


@callback
def person_name(hass: HomeAssistant, user_id: str | None) -> str | None:
    """The name of the person a Home Assistant user belongs to.

    Only users linked to a person (Settings → People) are named. Built-in and
    tool accounts (Supervisor, add-ons, long-lived tokens for scripts) are not
    people, so a line they cause shows no "by".
    """
    if not user_id:
        return None
    for state in hass.states.async_all("person"):
        if state.attributes.get("user_id") == user_id:
            return state.name
    return None
