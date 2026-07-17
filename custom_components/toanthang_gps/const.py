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

STATUS_MOVING = "1"
