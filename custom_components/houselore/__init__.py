"""Houselore: your house explains itself.

v0.0.1 is the skeleton: it sets up, serves the card bundle and registers
no entities yet. The manual, diary and checker arrive in later releases.
"""

from __future__ import annotations

from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import CARD_URL, DOMAIN


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Houselore from a config entry."""
    data = hass.data.setdefault(DOMAIN, {})
    if not data.get("frontend_registered"):
        bundle = Path(__file__).parent / "frontend" / "houselore-cards.js"
        await hass.http.async_register_static_paths(
            [StaticPathConfig(CARD_URL, str(bundle), cache_headers=False)]
        )
        add_extra_js_url(hass, CARD_URL)
        data["frontend_registered"] = True
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    return True


async def _async_reload(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload when the options change."""
    await hass.config_entries.async_reload(entry.entry_id)
