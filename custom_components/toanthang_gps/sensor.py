"""Setup and manage HomeAssistant sensor entities for Toàn Thắng GPS."""

import logging

from homeassistant.components.sensor import DOMAIN as ENTITY_DOMAIN, SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONF_DEVICE_MANUFACTURER, CONF_DEVICE_MODEL, DOMAIN, ID_VEHICLE_STATUS, STATUS_MOVING
from .device import ToanThangGpsAccount
from .types import TOANTHANG_GPS_SENSORS, ToanThangGpsSensorEntityDescription

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
):
    """Setup the sensor platform: one entity per (vehicle, description)."""
    account: ToanThangGpsAccount = hass.data[DOMAIN][entry.entry_id]["account"]

    async_add_entities(
        ToanThangGpsSensor(account, device_id, description)
        for device_id in account.device_ids
        for description in TOANTHANG_GPS_SENSORS
    )


class ToanThangGpsSensor(CoordinatorEntity, SensorEntity):
    """One sensor entity for one vehicle."""

    def __init__(
        self,
        account: ToanThangGpsAccount,
        device_id: str,
        description: ToanThangGpsSensorEntityDescription,
    ) -> None:
        super().__init__(account.coordinator)
        self._account = account
        self._device_id = device_id
        self.entity_description = description
        self._attr_unique_id = f"{device_id}_{description.key}".lower()
        self.entity_id = f"{ENTITY_DOMAIN}.{device_id}_{description.key}".lower()

    @property
    def _vehicle(self) -> dict | None:
        return self.coordinator.data.get(self._device_id)

    @property
    def name(self) -> str:
        vehicle = self._vehicle
        plate = vehicle.get("Cph", self._device_id) if vehicle else self._device_id
        return f"{plate} {self.entity_description.name}"

    @property
    def native_value(self):
        vehicle = self._vehicle
        if vehicle is None:
            return None

        if self.entity_description.dynamic_icon:
            self._attr_icon = (
                "mdi:car" if str(vehicle.get("Status")) == STATUS_MOVING else "mdi:car-off"
            )

        return self.entity_description.value_fn(vehicle)

    @property
    def extra_state_attributes(self) -> dict | None:
        vehicle = self._vehicle
        if vehicle is None or self.entity_description.key != ID_VEHICLE_STATUS:
            return None
        return {"status_code": vehicle.get("Status"), "time_stop": vehicle.get("TimeStop")}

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
