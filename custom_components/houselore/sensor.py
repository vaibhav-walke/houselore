"""One sensor: how many lines the diary has today, for dashboards ("Things I did today: 12")."""

from __future__ import annotations

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.event import async_track_time_change
from homeassistant.util import dt as dt_util

from .const import DOMAIN, SIGNAL_DIARY_UPDATED


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    """Add the diary sensor."""
    async_add_entities([DiaryTodaySensor(entry)])


class DiaryTodaySensor(SensorEntity):
    """Number of diary lines today. Only a count: the lines themselves stay in the cards."""

    _attr_has_entity_name = True
    _attr_translation_key = "diary_today"
    _attr_should_poll = False

    def __init__(self, entry: ConfigEntry) -> None:
        self._attr_unique_id = f"{entry.entry_id}_diary_today"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="Houselore",
            manufacturer="Houselore",
            entry_type=DeviceEntryType.SERVICE,
        )

    @property
    def native_value(self) -> int:
        diary = self.hass.data.get(DOMAIN, {}).get("diary")
        return len(diary.entries()) if diary else 0

    async def async_added_to_hass(self) -> None:
        @callback
        def changed(day: str) -> None:
            if day == dt_util.now().date().isoformat():
                self.async_write_ha_state()

        @callback
        def midnight(_now) -> None:
            self.async_write_ha_state()  # a new day starts at 0

        self.async_on_remove(async_dispatcher_connect(self.hass, SIGNAL_DIARY_UPDATED, changed))
        self.async_on_remove(async_track_time_change(self.hass, midnight, hour=0, minute=0, second=1))
