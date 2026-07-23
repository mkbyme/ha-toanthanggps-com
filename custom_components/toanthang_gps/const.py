"""Constants for the Toàn Thắng GPS integration."""

from datetime import timedelta

DOMAIN = "toanthang_gps"

BASE_URL = "https://gps.toanthangjsc.vn"
MOBILE_URL = "https://m.toanthangjsc.vn"
GEOCODE_URL = "https://service.dinhvigps.net/api.asmx/GeoCodingByUser"

URL_LOGIN_PAGE = f"{BASE_URL}/Login.aspx"
URL_CHECK_LOGIN = f"{BASE_URL}/Login.aspx/CheckLogin"
URL_HOME = f"{BASE_URL}/"
URL_VEHICLE_LIST = f"{MOBILE_URL}/Default.aspx/VehicleList"
URL_VEHICLE_STATUS = f"{MOBILE_URL}/Detail.aspx/VehicleStatus"
URL_REPORT_SUMMARY = f"{MOBILE_URL}/report/BaoCaoTongHop.aspx/Get"

CONF_USERNAME = "username"
CONF_PASSWORD = "password"
CONF_DEVICES = "devices"
CONF_SESSION_ID = "session_id"
CONF_USER_ID = "user_id"
CONF_SCAN_INTERVAL = "scan_interval"

# Minutes. Location/status is live GPS data, not a monthly meter reading, so the
# default is much more aggressive than the Wadaco/EVN sibling integrations.
DEFAULT_SCAN_INTERVAL_MINUTES = 5
SCAN_INTERVAL_OPTIONS = [1, 2, 5, 10, 15, 30, 60, 120, 240]
DEFAULT_SCAN_INTERVAL = timedelta(minutes=DEFAULT_SCAN_INTERVAL_MINUTES)

CONF_DEVICE_MANUFACTURER = "Toàn Thắng JSC"
CONF_DEVICE_MODEL = "GPS Tracker"

CONF_SUCCESS = "success"
CONF_EMPTY = "empty"
CONF_ERR_CANNOT_CONNECT = "cannot_connect"
CONF_ERR_INVALID_AUTH = "invalid_auth"
CONF_ERR_UNKNOWN = "unknown"

ID_RUN_MILE = "run_mile"
ID_VEHICLE_STATUS = "vehicle_status"
ID_LATEST_UPDATE = "latest_update"
ID_SPEED = "speed"
ID_ENGINE_STATUS = "engine_status"
ID_POWER_SUPPLY = "power_supply"
ID_DEVICE_TIME = "device_time"
ID_ENGINE_OFF_COUNT = "engine_off_count"
ID_CONTINUOUS_RUN_TIME = "continuous_run_time"
ID_STOP_COUNT = "stop_count"
ID_SPEED_VIOLATION_COUNT = "speed_violation_count"
ID_STATUS_COLOR = "status_color"
ID_RELAY_STATUS = "relay_status"

STATUS_MOVING = "1"
ENGINE_ON = "1"
RELAY_ON = "1"
