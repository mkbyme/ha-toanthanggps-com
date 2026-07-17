from dataclasses import dataclass
from typing import Any, Callable

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import UnitOfElectricPotential, UnitOfLength, UnitOfSpeed
from homeassistant.helpers.entity import EntityCategory

from .const import (
    ENGINE_ON,
    ID_CONTINUOUS_RUN_TIME,
    ID_DEVICE_TIME,
    ID_ENGINE_OFF_COUNT,
    ID_ENGINE_STATUS,
    ID_LATEST_UPDATE,
    ID_POWER_SUPPLY,
    ID_RELAY_STATUS,
    ID_RUN_MILE,
    ID_SPEED,
    ID_SPEED_VIOLATION_COUNT,
    ID_STATUS_COLOR,
    ID_STOP_COUNT,
    ID_VEHICLE_STATUS,
    RELAY_ON,
    STATUS_MOVING,
)


def _relay_status(vehicle: dict) -> str | None:
    value = vehicle.get("Relay")
    if value is None:
        return None
    return "Bật" if str(value) == RELAY_ON else "Tắt"


@dataclass
class ToanThangGpsRequiredKeysMixin:
    value_fn: Callable[[dict], Any]


@dataclass
class ToanThangGpsSensorEntityDescription(
    SensorEntityDescription, ToanThangGpsRequiredKeysMixin
):
    icon_fn: Callable[[dict], str] | None = None
    attributes_fn: Callable[[dict], dict] | None = None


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
        icon_fn=lambda vehicle: (
            "mdi:car" if str(vehicle.get("Status")) == STATUS_MOVING else "mdi:car-off"
        ),
        attributes_fn=lambda vehicle: {
            "status_code": vehicle.get("Status"),
            "time_stop": vehicle.get("TimeStop"),
        },
    ),
    ToanThangGpsSensorEntityDescription(
        key=ID_LATEST_UPDATE,
        name="Lần cập nhật cuối",
        icon="mdi:calendar-check",
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=lambda vehicle: vehicle.get("LatestUpdate"),
    ),
    ToanThangGpsSensorEntityDescription(
        key=ID_SPEED,
        name="Tốc độ",
        icon="mdi:speedometer",
        device_class=SensorDeviceClass.SPEED,
        native_unit_of_measurement=UnitOfSpeed.KILOMETERS_PER_HOUR,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda vehicle: vehicle.get("Velocity"),
    ),
    ToanThangGpsSensorEntityDescription(
        key=ID_ENGINE_STATUS,
        name="Trạng thái động cơ",
        icon="mdi:engine",
        value_fn=lambda vehicle: vehicle.get("PowerStatusText"),
        icon_fn=lambda vehicle: (
            "mdi:engine" if str(vehicle.get("EngineOn")) == ENGINE_ON else "mdi:engine-off"
        ),
        attributes_fn=lambda vehicle: {"engine_on": vehicle.get("EngineOn")},
    ),
    ToanThangGpsSensorEntityDescription(
        key=ID_RELAY_STATUS,
        name="Relay ngắt động cơ từ xa",
        value_fn=_relay_status,
        icon_fn=lambda vehicle: (
            "mdi:electric-switch" if str(vehicle.get("Relay")) == RELAY_ON else "mdi:electric-switch-closed"
        ),
        attributes_fn=lambda vehicle: {"relay_code": vehicle.get("Relay")},
    ),
    ToanThangGpsSensorEntityDescription(
        key=ID_POWER_SUPPLY,
        name="Điện áp nguồn",
        icon="mdi:car-battery",
        device_class=SensorDeviceClass.VOLTAGE,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        value_fn=lambda vehicle: vehicle.get("PowerSupply"),
    ),
    ToanThangGpsSensorEntityDescription(
        key=ID_DEVICE_TIME,
        name="Thời gian dữ liệu thiết bị",
        icon="mdi:clock-check-outline",
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=lambda vehicle: vehicle.get("DeviceTime"),
    ),
    ToanThangGpsSensorEntityDescription(
        key=ID_ENGINE_OFF_COUNT,
        name="Số lần tắt máy",
        icon="mdi:counter",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda vehicle: vehicle.get("EngineOffCount"),
    ),
    ToanThangGpsSensorEntityDescription(
        key=ID_CONTINUOUS_RUN_TIME,
        name="Thời gian chạy liên tục",
        icon="mdi:timer-outline",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda vehicle: vehicle.get("ContinuousRunTime"),
    ),
    ToanThangGpsSensorEntityDescription(
        key=ID_STOP_COUNT,
        name="Số lần dừng xe",
        icon="mdi:counter",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda vehicle: vehicle.get("StopCount"),
    ),
    ToanThangGpsSensorEntityDescription(
        key=ID_SPEED_VIOLATION_COUNT,
        name="Số lần vượt tốc độ",
        icon="mdi:speedometer-slow",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda vehicle: vehicle.get("SpeedViolationCount"),
    ),
    ToanThangGpsSensorEntityDescription(
        key=ID_STATUS_COLOR,
        name="Màu trạng thái",
        icon="mdi:palette",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda vehicle: vehicle.get("StatusColor"),
    ),
)
