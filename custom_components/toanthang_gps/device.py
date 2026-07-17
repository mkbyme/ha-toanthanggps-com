"""Account-level coordinator: fetches every selected vehicle in one update cycle."""

from __future__ import annotations

import logging
from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from . import toanthang_gps
from .const import (
    CONF_DEVICES,
    CONF_SCAN_INTERVAL,
    CONF_SESSION_ID,
    CONF_SUCCESS,
    CONF_USER_ID,
    DEFAULT_SCAN_INTERVAL_MINUTES,
    DOMAIN,
)

_LOGGER = logging.getLogger(__name__)


class ToanThangGpsAccount:
    """Owns the coordinator that fetches all selected vehicles for one account."""

    def __init__(self, dataset: dict, api: toanthang_gps.ToanThangGpsApi) -> None:
        self.hass = api.hass
        self._api = api
        self._session_id = dataset[CONF_SESSION_ID]
        self._user_id = dataset[CONF_USER_ID]
        self.device_ids: list[str] = dataset[CONF_DEVICES]
        self.coordinator: DataUpdateCoordinator | None = None
        scan_minutes = dataset.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL_MINUTES)
        self._scan_interval = timedelta(minutes=scan_minutes)

    async def _async_update(self) -> dict:
        """Refresh vehicle positions/status.

        Only calls `VehicleList` + `GeoCodingByUser` with the session_id/user_id
        cached at setup - never re-runs `login()` (see `toanthang_gps.py`).
        """
        result = await self._api.request_update(
            self._session_id, self._user_id, self.device_ids
        )
        if result["status"] != CONF_SUCCESS:
            raise UpdateFailed(result["status"])
        return result["data"]

    async def async_create_coordinator(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        if self.coordinator:
            return

        coordinator = DataUpdateCoordinator(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_method=self._async_update,
            update_interval=self._scan_interval,
        )
        await coordinator.async_config_entry_first_refresh()
        self.coordinator = coordinator
