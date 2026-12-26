"""Houselore: your house explains itself.

Sets up the diary, the websocket commands for the cards, the
``houselore.add_entry`` action and serves the card bundle.
"""

from __future__ import annotations

from pathlib import Path

import voluptuous as vol

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.storage import Store
from homeassistant.loader import async_get_integration

from . import websocket_api
from .checker import Checker, async_clear
from .const import CARD_URL, CONF_CHECKER, DEFAULT_CHECKER, DOMAIN, SERVICE_ADD_ENTRY
from .diary import STORAGE_KEY, STORAGE_VERSION, Diary, person_name

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
PLATFORMS = ["sensor"]

ADD_ENTRY_SCHEMA = vol.Schema(
    {
        vol.Required("name"): cv.string,
        vol.Required("message"): cv.string,
        vol.Optional("icon"): cv.icon,
    }
)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Houselore from a config entry."""
    data = hass.data.setdefault(DOMAIN, {})

    if not data.get("registered"):
        bundle = Path(__file__).parent / "frontend" / "houselore-cards.js"
        await hass.http.async_register_static_paths(
            [StaticPathConfig(CARD_URL, str(bundle), cache_headers=False)]
        )
        # The version in the address makes browsers load new cards after an update.
        integration = await async_get_integration(hass, DOMAIN)
        add_extra_js_url(hass, f"{CARD_URL}?v={integration.version}")
        websocket_api.async_register(hass)
        data["registered"] = True

    diary = Diary(hass, dict(entry.options))
    await diary.async_start()
    data["diary"] = diary

    if entry.options.get(CONF_CHECKER, DEFAULT_CHECKER):
        checker = Checker(hass)
        await checker.async_start()
        data["checker"] = checker
    else:
        async_clear(hass)

    async def handle_add_entry(call: ServiceCall) -> None:
        name = person_name(hass, call.context.user_id)
        cause = {"type": "user", "name": name} if name else None
        diary.async_add(call.data["name"], call.data["message"], cause, icon=call.data.get("icon"))

    hass.services.async_register(DOMAIN, SERVICE_ADD_ENTRY, handle_add_entry, ADD_ENTRY_SCHEMA)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False
    data = hass.data.get(DOMAIN, {})
    diary: Diary | None = data.pop("diary", None)
    if diary is not None:
        await diary.async_stop()
    checker: Checker | None = data.pop("checker", None)
    if checker is not None:
        await checker.async_stop()
    hass.services.async_remove(DOMAIN, SERVICE_ADD_ENTRY)
    return True


async def _async_reload(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload when the options change."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Removing Houselore also removes its Repairs warnings and the saved diary."""
    async_clear(hass)
    await Store(hass, STORAGE_VERSION, STORAGE_KEY).async_remove()
