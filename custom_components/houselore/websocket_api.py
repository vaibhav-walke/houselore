"""Websocket commands for the cards. Open to every signed-in user, admin or not."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect

from .const import (
    CONF_INTRO,
    CONF_RIGHT_NOW,
    CONF_TONE,
    DEFAULT_INTRO,
    DEFAULT_RIGHT_NOW,
    DEFAULT_TONE,
    DOMAIN,
    SIGNAL_DIARY_UPDATED,
)
from .manual import async_prepare, build_manual, describe
from .phrases import TONE_NAMES


@callback
def async_register(hass: HomeAssistant) -> None:
    """Register the commands once."""
    websocket_api.async_register_command(hass, ws_manual)
    websocket_api.async_register_command(hass, ws_explain)
    websocket_api.async_register_command(hass, ws_diary)
    websocket_api.async_register_command(hass, ws_diary_subscribe)
    websocket_api.async_register_command(hass, ws_checks)


def defaults(hass: HomeAssistant) -> dict[str, Any]:
    """House-wide card settings (Houselore → Configure); a card's own setting wins."""
    entries = hass.config_entries.async_entries(DOMAIN)
    opts = entries[0].options if entries else {}
    tone = opts.get(CONF_TONE, DEFAULT_TONE)
    return {
        "tone": tone if tone in TONE_NAMES else DEFAULT_TONE,
        "intro": bool(opts.get(CONF_INTRO, DEFAULT_INTRO)),
        "right_now": bool(opts.get(CONF_RIGHT_NOW, DEFAULT_RIGHT_NOW)),
    }


def _diary(hass: HomeAssistant):
    return hass.data.get(DOMAIN, {}).get("diary")


@websocket_api.websocket_command(
    {
        vol.Required("type"): "houselore/manual",
        vol.Optional("labels"): [str],
        vol.Optional("language"): str,
        vol.Optional("tone"): vol.In(TONE_NAMES),
    }
)
@websocket_api.async_response
async def ws_manual(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Manual topics."""
    lang = await async_prepare(hass, msg.get("language"))
    settings = defaults(hass)
    tone = msg.get("tone", settings["tone"])
    connection.send_result(
        msg["id"], {"topics": build_manual(hass, msg.get("labels"), lang, tone), "defaults": settings}
    )


@websocket_api.websocket_command(
    {
        vol.Required("type"): "houselore/explain",
        vol.Required("entity_id"): str,
        vol.Optional("language"): str,
        vol.Optional("tone"): vol.In(TONE_NAMES),
    }
)
@websocket_api.async_response
async def ws_explain(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """One automation's or script's explanation."""
    if not msg["entity_id"].startswith(("automation.", "script.")):
        connection.send_error(msg["id"], "not_found", "Not an automation or script")
        return
    lang = await async_prepare(hass, msg.get("language"))
    item = describe(hass, msg["entity_id"], lang, msg.get("tone", defaults(hass)["tone"]))
    if item is None:
        connection.send_error(msg["id"], "not_found", "Automation not found")
        return
    connection.send_result(msg["id"], item)


@websocket_api.websocket_command(
    {vol.Required("type"): "houselore/diary", vol.Optional("day"): str}
)
@callback
def ws_diary(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """One day of the diary, newest first, plus the days that exist."""
    diary = _diary(hass)
    if diary is None:
        connection.send_error(msg["id"], "not_loaded", "Houselore is not set up")
        return
    connection.send_result(
        msg["id"], {"days": diary.days(), "entries": diary.entries(msg.get("day")), "defaults": defaults(hass)}
    )


@websocket_api.websocket_command({vol.Required("type"): "houselore/diary/subscribe"})
@callback
def ws_diary_subscribe(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Tell the card when a day changed, so it can fetch it again."""

    @callback
    def forward(day: str) -> None:
        connection.send_message(websocket_api.event_message(msg["id"], {"day": day}))

    connection.subscriptions[msg["id"]] = async_dispatcher_connect(
        hass, SIGNAL_DIARY_UPDATED, forward
    )
    connection.send_result(msg["id"])


@websocket_api.websocket_command({vol.Required("type"): "houselore/checks"})
@websocket_api.require_admin
@callback
def ws_checks(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """The checker's current findings (admins only)."""
    checker = hass.data.get(DOMAIN, {}).get("checker")
    connection.send_result(msg["id"], {"enabled": checker is not None, "findings": checker.findings if checker else {}})
