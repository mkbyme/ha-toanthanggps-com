"""Setup and manage HomeAssistant device_tracker entities for Toàn Thắng GPS.

This is the entity meant to be used as an automation trigger source (per
README.md), one per selected vehicle - `Longitude`/`Latitude` on their own.
"""

import logging

from homeassistant.components.device_tracker import DOMAIN as ENTITY_DOMAIN, SourceType, TrackerEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONF_DEVICE_MANUFACTURER, CONF_DEVICE_MODEL, DOMAIN
from .device import ToanThangGpsAccount

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
):
    """One GPS device_tracker entity per selected vehicle."""
    account: ToanThangGpsAccount = hass.data[DOMAIN][entry.entry_id]["account"]

    async_add_entities(
        ToanThangGpsTracker(account, device_id) for device_id in account.device_ids
    )


class ToanThangGpsTracker(CoordinatorEntity, TrackerEntity):
    """GPS location entity for one vehicle."""

    def __init__(self, account: ToanThangGpsAccount, device_id: str) -> None:
        super().__init__(account.coordinator)
        self._account = account
        self._device_id = device_id
        self._attr_unique_id = f"{device_id}_location".lower()
        self.entity_id = f"{ENTITY_DOMAIN}.{device_id}_location".lower()

    @property
    def _vehicle(self) -> dict | None:
        return self.coordinator.data.get(self._device_id)

    @property
    def name(self) -> str:
        vehicle = self._vehicle
        plate = vehicle.get("Cph", self._device_id) if vehicle else self._device_id
        return f"{plate} vị trí"

    @property
    def source_type(self) -> SourceType:
        return SourceType.GPS

    @property
    def latitude(self) -> float | None:
        vehicle = self._vehicle
        value = vehicle.get("Latitude") if vehicle else None
        return float(value) if value not in (None, "") else None

    @property
    def longitude(self) -> float | None:
        vehicle = self._vehicle
        value = vehicle.get("Longitude") if vehicle else None
        return float(value) if value not in (None, "") else None

    @property
    def extra_state_attributes(self) -> dict | None:
        vehicle = self._vehicle
        if vehicle is None:
            return None
        return {"address": vehicle.get("Address")}

    @property
    def device_info(self) -> DeviceInfo:
        vehicle = self._vehicle
        plate = vehicle.get("Cph", self._device_id) if vehicle else self._device_id
        return DeviceInfo(
            identifiers={(DOMAIN, self._device_id)},
            name=plate,
            manufacturer=CONF_DEVICE_MANUFACTURER,
            model=CONF_DEVICE_MODEL,
        )

    @property
    def available(self) -> bool:
        return self.coordinator.last_update_success and self._vehicle is not None
