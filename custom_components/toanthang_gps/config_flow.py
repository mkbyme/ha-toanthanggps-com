"""Config flow for Toàn Thắng GPS integration."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers import selector

from . import toanthang_gps
from .const import (
    CONF_DEVICES,
    CONF_ERR_UNKNOWN,
    CONF_SCAN_INTERVAL,
    CONF_SESSION_ID,
    CONF_SUCCESS,
    CONF_USER_ID,
    DEFAULT_SCAN_INTERVAL_MINUTES,
    DOMAIN,
    SCAN_INTERVAL_OPTIONS,
)

_LOGGER = logging.getLogger(__name__)

_SCAN_INTERVAL_SELECTOR = selector.SelectSelector(
    selector.SelectSelectorConfig(
        options=[str(minutes) for minutes in SCAN_INTERVAL_OPTIONS],
        mode=selector.SelectSelectorMode.DROPDOWN,
        custom_value=True,
    )
)

_LOGIN_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_USERNAME): str,
        vol.Required(CONF_PASSWORD): str,
        vol.Optional(
            CONF_SCAN_INTERVAL, default=str(DEFAULT_SCAN_INTERVAL_MINUTES)
        ): _SCAN_INTERVAL_SELECTOR,
    }
)


def _device_selector(vehicles: list[dict]) -> selector.SelectSelector:
    return selector.SelectSelector(
        selector.SelectSelectorConfig(
            options=[
                selector.SelectOptionDict(
                    value=str(v["Id"]), label=f"{v.get('Cph', v['Id'])} ({v['Id']})"
                )
                for v in vehicles
            ],
            multiple=True,
            mode=selector.SelectSelectorMode.LIST,
        )
    )


class ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle config flow for Toàn Thắng GPS."""

    VERSION = 1

    def __init__(self) -> None:
        self._errors: dict[str, str] = {}
        self._data: dict[str, Any] = {}
        self._vehicles: list[dict[str, Any]] = []

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: config_entries.ConfigEntry):
        return OptionsFlowHandler(config_entry)

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Step 1: validate credentials and cache the session_id/user_id.

        Auth (session cookie -> CheckLogin -> scrape UserId) only happens
        here, once - it is never repeated on coordinator updates.
        """
        self._errors = {}

        if user_input is not None:
            username = user_input[CONF_USERNAME].strip()
            password = user_input[CONF_PASSWORD]
            scan_interval = int(user_input[CONF_SCAN_INTERVAL])

            api = toanthang_gps.ToanThangGpsApi(self.hass, True)

            try:
                login_result = await api.login(username, password)
            except Exception as e:
                _LOGGER.exception("Unexpected login error: %s", e)
                login_result = {"status": CONF_ERR_UNKNOWN}

            if login_result["status"] != CONF_SUCCESS:
                self._errors["base"] = login_result["status"]
            else:
                await self.async_set_unique_id(username)
                self._abort_if_unique_id_configured()

                vehicle_result = await api.get_vehicle_list(
                    login_result["session_id"], login_result["user_id"]
                )
                if vehicle_result["status"] != CONF_SUCCESS:
                    self._errors["base"] = vehicle_result["status"]
                else:
                    self._data = {
                        CONF_USERNAME: username,
                        CONF_PASSWORD: password,
                        CONF_SCAN_INTERVAL: scan_interval,
                        CONF_SESSION_ID: login_result["session_id"],
                        CONF_USER_ID: login_result["user_id"],
                    }
                    self._vehicles = vehicle_result["data"]
                    return await self.async_step_devices()

        return self.async_show_form(
            step_id="user",
            data_schema=_LOGIN_SCHEMA,
            errors=self._errors,
        )

    async def async_step_devices(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Step 2: pick which vehicles to sync. Default: all of them."""
        self._errors = {}
        all_ids = [str(v["Id"]) for v in self._vehicles]

        if user_input is not None:
            devices = user_input[CONF_DEVICES]
            if not devices:
                self._errors["base"] = "no_devices_selected"
            else:
                return self.async_create_entry(
                    title=self._data[CONF_USERNAME],
                    data={**self._data, CONF_DEVICES: devices},
                )

        return self.async_show_form(
            step_id="devices",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_DEVICES, default=all_ids
                    ): _device_selector(self._vehicles)
                }
            ),
            errors=self._errors,
        )


class OptionsFlowHandler(config_entries.OptionsFlow):
    """Handle options flow to change scan interval and selected devices."""

    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        self._config_entry = config_entry

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        entry = self._config_entry

        if user_input is not None:
            return self.async_create_entry(
                title="",
                data={
                    CONF_SCAN_INTERVAL: int(user_input[CONF_SCAN_INTERVAL]),
                    CONF_DEVICES: user_input[CONF_DEVICES],
                },
            )

        current_interval = entry.options.get(
            CONF_SCAN_INTERVAL,
            entry.data.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL_MINUTES),
        )
        current_devices = entry.options.get(
            CONF_DEVICES, entry.data.get(CONF_DEVICES, [])
        )

        # Reuses the session_id/user_id cached at setup - listing devices here
        # never re-runs login(), same as every coordinator update.
        api = toanthang_gps.ToanThangGpsApi(self.hass, True)
        vehicle_result = await api.get_vehicle_list(
            entry.data[CONF_SESSION_ID], entry.data[CONF_USER_ID]
        )
        if vehicle_result["status"] == CONF_SUCCESS:
            vehicles = vehicle_result["data"]
        else:
            # Fetch failed - fall back to bare id options so the currently
            # selected devices still render instead of vanishing from the form.
            vehicles = [{"Id": device_id} for device_id in current_devices]

        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Optional(
                        CONF_SCAN_INTERVAL, default=str(current_interval)
                    ): _SCAN_INTERVAL_SELECTOR,
                    vol.Optional(
                        CONF_DEVICES, default=current_devices
                    ): _device_selector(vehicles),
                }
            ),
        )
