"""Config flow for Houselore: one click to add, options for the diary."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import (
    CONF_CHECKER,
    CONF_DAYS_KEPT,
    CONF_DUPLICATE_WINDOW,
    CONF_LOG_RUNS,
    CONF_INTRO,
    CONF_MERGE_WINDOW,
    CONF_RIGHT_NOW,
    CONF_TONE,
    DEFAULT_CHECKER,
    DEFAULT_DAYS_KEPT,
    DEFAULT_DUPLICATE_WINDOW,
    DEFAULT_LOG_RUNS,
    DEFAULT_INTRO,
    DEFAULT_MERGE_WINDOW,
    DEFAULT_RIGHT_NOW,
    DEFAULT_TONE,
    DOMAIN,
)
from .phrases import TONE_NAMES


class HouseloreConfigFlow(ConfigFlow, domain=DOMAIN):
    """Add Houselore."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Confirm and create the single entry."""
        if user_input is not None:
            return self.async_create_entry(title="Houselore", data={})
        return self.async_show_form(step_id="user")

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Return the options flow."""
        return HouseloreOptionsFlow()


class HouseloreOptionsFlow(OptionsFlow):
    """Diary, checker and how the cards talk."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Show the diary options."""
        if user_input is not None:
            return self.async_create_entry(data=user_input)

        opts = self.config_entry.options
        number = lambda lo, hi, unit: selector.NumberSelector(  # noqa: E731
            selector.NumberSelectorConfig(
                min=lo, max=hi, step=1, unit_of_measurement=unit,
                mode=selector.NumberSelectorMode.BOX,
            )
        )
        schema = vol.Schema(
            {
                vol.Required(
                    CONF_DAYS_KEPT, default=opts.get(CONF_DAYS_KEPT, DEFAULT_DAYS_KEPT)
                ): number(1, 31, "days"),
                vol.Required(
                    CONF_MERGE_WINDOW,
                    default=opts.get(CONF_MERGE_WINDOW, DEFAULT_MERGE_WINDOW),
                ): number(0, 3600, "s"),
                vol.Required(
                    CONF_DUPLICATE_WINDOW,
                    default=opts.get(CONF_DUPLICATE_WINDOW, DEFAULT_DUPLICATE_WINDOW),
                ): number(0, 3600, "s"),
                vol.Required(
                    CONF_LOG_RUNS, default=opts.get(CONF_LOG_RUNS, DEFAULT_LOG_RUNS)
                ): selector.BooleanSelector(),
                vol.Required(
                    CONF_CHECKER, default=opts.get(CONF_CHECKER, DEFAULT_CHECKER)
                ): selector.BooleanSelector(),
                # How the cards talk, for every card that doesn't choose for itself.
                vol.Required(CONF_TONE, default=opts.get(CONF_TONE, DEFAULT_TONE)): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=list(TONE_NAMES), translation_key="tone",
                        mode=selector.SelectSelectorMode.DROPDOWN,
                    )
                ),
                vol.Required(
                    CONF_INTRO, default=opts.get(CONF_INTRO, DEFAULT_INTRO)
                ): selector.BooleanSelector(),
                vol.Required(
                    CONF_RIGHT_NOW, default=opts.get(CONF_RIGHT_NOW, DEFAULT_RIGHT_NOW)
                ): selector.BooleanSelector(),
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
