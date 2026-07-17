from dataclasses import dataclass
from typing import Any, Callable

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import UnitOfLength

from .const import ID_LATEST_UPDATE, ID_RUN_MILE, ID_VEHICLE_STATUS


@dataclass
class ToanThangGpsRequiredKeysMixin:
    value_fn: Callable[[dict], Any]


@dataclass
class ToanThangGpsSensorEntityDescription(
    SensorEntityDescription, ToanThangGpsRequiredKeysMixin
):
    dynamic_icon: bool = False


TOANTHANG_GPS_SENSORS: tuple[ToanThangGpsSensorEntityDescription, ...] = (
    ToanThangGpsSensorEntityDescription(
        key=ID_RUN_MILE,
        name="Quãng đường hôm nay",
        icon="mdi:map-marker-distance",
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=lambda vehicle: vehicle.get("RunMile"),
    ),
    ToanThangGpsSensorEntityDescription(
        key=ID_VEHICLE_STATUS,
        name="Trạng thái",
        icon="mdi:car-connected",
        value_fn=lambda vehicle: vehicle.get("VehicleStatus"),
        dynamic_icon=True,
    ),
    ToanThangGpsSensorEntityDescription(
        key=ID_LATEST_UPDATE,
        name="Lần cập nhật cuối",
        icon="mdi:calendar-check",
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=lambda vehicle: vehicle.get("LatestUpdate"),
    ),
)
