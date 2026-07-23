"""Toàn Thắng GPS API client.

Auth is cookie/session-based, not token-based, and only ever runs once, during
the config flow: `GET Login.aspx` for an `ASP.NET_SessionId` cookie, `POST
CheckLogin` to validate the username/password against that session, then
scrape the numeric `hidUserID` out of the (now-authenticated) home page's
HTML. The resulting `session_id`/`user_id` are cached in the config entry.

`VehicleList`, `GeoCodingByUser`, and `VehicleStatus` - the calls made on every
coordinator update - do not actually validate that session server-side
(observed empirically against this vendor's backend), so `request_update()`
simply replays the cached session_id/user_id. There is no refresh-on-expiry
loop here; if the vendor ever starts enforcing the session, re-running the
config flow is the only recovery path.
"""

from __future__ import annotations

import logging
import re
from datetime import datetime
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import (
    async_create_clientsession,
    async_get_clientsession,
)

from .const import (
    CONF_EMPTY,
    CONF_ERR_CANNOT_CONNECT,
    CONF_ERR_INVALID_AUTH,
    CONF_ERR_UNKNOWN,
    CONF_SUCCESS,
    GEOCODE_URL,
    URL_CHECK_LOGIN,
    URL_HOME,
    URL_LOGIN_PAGE,
    URL_REPORT_SUMMARY,
    URL_VEHICLE_LIST,
    URL_VEHICLE_STATUS,
)

_LOGGER = logging.getLogger(__name__)

_USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)
_BASE_HEADERS = {"User-Agent": _USER_AGENT}
_JSON_HEADERS = {**_BASE_HEADERS, "Content-Type": "application/json; charset=UTF-8"}

_USER_ID_RE = re.compile(r'id="hidUserID"[^>]*value="([^"]*)"')


def _parse_device_time(stime: str | None) -> datetime | None:
    """Parse VehicleStatus's `stime` ("HH:MM:SS D/M/YYYY", device-local) into a datetime."""
    if not stime:
        return None
    try:
        return datetime.strptime(stime, "%H:%M:%S %d/%m/%Y").astimezone()
    except ValueError:
        return None


def _report_datetime(day: datetime, time_str: str) -> str:
    """Format a BaoCaoTongHop start/endTime: "Y-M-D HH:MM:SS", no zero-padding on M/D."""
    return f"{day.year}-{day.month}-{day.day} {time_str}"


class ToanThangGpsApi:
    """Client for the gps.toanthangjsc.vn / m.toanthangjsc.vn / dinhvigps.net API."""

    def __init__(self, hass: HomeAssistant, is_new_session: bool = False) -> None:
        self.hass = hass
        self._session = (
            async_create_clientsession(hass)
            if is_new_session
            else async_get_clientsession(hass)
        )
        # device_id -> (last Latitude, last Longitude, last resolved Address).
        # Lets request_update() skip GeoCodingByUser when a vehicle hasn't moved.
        self._geo_cache: dict[str, tuple[Any, Any, str | None]] = {}

    async def _get_session_id(self) -> str | None:
        """`GET Login.aspx` and pull `ASP.NET_SessionId` out of the response cookies."""
        try:
            resp = await self._session.get(URL_LOGIN_PAGE, headers=_BASE_HEADERS)
        except Exception as e:
            _LOGGER.error("Session id fetch error: %s", e)
            return None

        cookie = resp.cookies.get("ASP.NET_SessionId")
        return cookie.value if cookie else None

    async def _check_login(self, session_id: str, username: str, password: str) -> str:
        """`POST CheckLogin`. Returns the raw `d` code: "0" success, "1"/"2" bad creds."""
        try:
            resp = await self._session.post(
                URL_CHECK_LOGIN,
                json={"Username": username, "Password": password, "Type": 0},
                headers=_JSON_HEADERS,
                cookies={"ASP.NET_SessionId": session_id},
            )
        except Exception as e:
            _LOGGER.error("CheckLogin connection error: %s", e)
            return CONF_ERR_CANNOT_CONNECT

        if resp.status != 200:
            return CONF_ERR_CANNOT_CONNECT

        try:
            data = await resp.json(content_type=None)
        except Exception as e:
            _LOGGER.error("CheckLogin JSON parse error: %s", e)
            return CONF_ERR_UNKNOWN

        return data.get("d")

    async def _get_user_id(self, session_id: str) -> str | None:
        """`GET` the (now-authenticated) home page and scrape `hidUserID` from its HTML."""
        try:
            resp = await self._session.get(
                URL_HOME,
                headers=_BASE_HEADERS,
                cookies={"ASP.NET_SessionId": session_id},
            )
            html = await resp.text()
        except Exception as e:
            _LOGGER.error("GetUserId connection error: %s", e)
            return None

        match = _USER_ID_RE.search(html)
        return match.group(1) if match else None

    async def login(self, username: str, password: str) -> dict[str, Any]:
        """Run the session-cookie -> CheckLogin -> scrape-UserId flow.

        Only meant to be called once, from the config flow - see the module
        docstring for why `request_update()` never calls this again.
        """
        session_id = await self._get_session_id()
        if not session_id:
            return {"status": CONF_ERR_CANNOT_CONNECT}

        result = await self._check_login(session_id, username, password)
        if result in ("1", "2"):
            return {"status": CONF_ERR_INVALID_AUTH}
        if result != "0":
            return {"status": CONF_ERR_UNKNOWN}

        user_id = await self._get_user_id(session_id)
        if not user_id:
            return {"status": CONF_ERR_UNKNOWN}

        return {"status": CONF_SUCCESS, "session_id": session_id, "user_id": user_id}

    async def get_vehicle_list(self, session_id: str, user_id: str) -> dict[str, Any]:
        """`POST VehicleList` (mobile domain, chosen because it returns `RunMile`)."""
        try:
            resp = await self._session.post(
                URL_VEHICLE_LIST,
                json={"UserID": user_id},
                headers=_JSON_HEADERS,
                cookies={"ASP.NET_SessionId": session_id},
            )
        except Exception as e:
            _LOGGER.error("VehicleList connection error: %s", e)
            return {"status": CONF_ERR_CANNOT_CONNECT}

        if resp.status != 200:
            return {"status": CONF_ERR_CANNOT_CONNECT}

        try:
            data = await resp.json(content_type=None)
        except Exception as e:
            _LOGGER.error("VehicleList JSON parse error: %s", e)
            return {"status": CONF_ERR_UNKNOWN}

        vehicles = data.get("d") or []
        if not vehicles:
            return {"status": CONF_EMPTY}

        return {"status": CONF_SUCCESS, "data": vehicles}

    async def geocode(self, user_id: str, lat: str, lng: str) -> str | None:
        """Reverse-geocode one device's `Latitude`/`Longitude` into an address string."""
        try:
            resp = await self._session.get(
                GEOCODE_URL,
                params={"lat": lat, "lng": lng, "userid": user_id, "token": " "},
                headers={**_BASE_HEADERS, "Referer": "https://m.toanthangjsc.vn"},
            )
            data = await resp.json(content_type=None)
        except Exception as e:
            _LOGGER.error("Geocode error: %s", e)
            return None

        if data.get("Status") != "OK":
            return None
        return data.get("Result")

    async def get_vehicle_status(
        self, session_id: str, veh_id: str, server_ip: str | None
    ) -> dict[str, Any] | None:
        """`POST VehicleStatus` (mobile domain) - per-device detail (engine/power/odometer
        counters). Like `VehicleList`/`GeoCodingByUser`, doesn't actually enforce the
        session server-side; `server_ip` is `ServerIp` from that device's `VehicleList`
        entry, which rarely changes.
        """
        try:
            resp = await self._session.post(
                URL_VEHICLE_STATUS,
                json={"VehID": veh_id, "Show_Output": 0, "ServerIp": server_ip},
                headers=_JSON_HEADERS,
                cookies={"ASP.NET_SessionId": session_id},
            )
            data = await resp.json(content_type=None)
        except Exception as e:
            _LOGGER.error("VehicleStatus connection error: %s", e)
            return None

        return data.get("d")

    async def get_report_summary(
        self, session_id: str, own_no: str, cph: str
    ) -> dict[str, Any] | None:
        """`POST BaoCaoTongHop.aspx/Get` (mobile domain) - today's (00:00:00 ->
        23:59:59) aggregated counters for one vehicle: speed violations, stops,
        engine on/off toggles. Used instead of `VehicleStatus`'s `vuotTocDo`/
        `dungXe`/`tatMay`, which the vendor always reports as zero.
        """
        today = datetime.now()
        try:
            resp = await self._session.post(
                URL_REPORT_SUMMARY,
                json={
                    "OwnNo": own_no,
                    "startTime": _report_datetime(today, "00:00:00"),
                    "endTime": _report_datetime(today, "23:59:59"),
                    "Cph": cph,
                },
                headers=_JSON_HEADERS,
                cookies={"ASP.NET_SessionId": session_id},
            )
            data = await resp.json(content_type=None)
        except Exception as e:
            _LOGGER.error("BaoCaoTongHop connection error: %s", e)
            return None

        rows = data.get("d") or []
        return rows[0] if rows else None

    async def _geocode_cached(
        self, device_id: str, user_id: str, lat: Any, lng: Any
    ) -> str | None:
        """`geocode()`, skipped if this vehicle's lat/lng hasn't moved since last cycle."""
        cached = self._geo_cache.get(device_id)
        if cached and cached[0] == lat and cached[1] == lng and cached[2] is not None:
            return cached[2]

        address = await self.geocode(user_id, lat, lng)
        self._geo_cache[device_id] = (lat, lng, address)
        return address

    async def request_update(
        self, session_id: str, user_id: str, device_ids: list[str]
    ) -> dict[str, Any]:
        """Fetch the vehicle list, geocode, per-device detail, and today's report
        summary for the selected devices.

        Only calls `VehicleList` + `GeoCodingByUser` + `VehicleStatus` +
        `BaoCaoTongHop` with the cached session_id/user_id - never re-runs
        `login()`, see module docstring.
        """
        vehicle_result = await self.get_vehicle_list(session_id, user_id)
        if vehicle_result["status"] != CONF_SUCCESS:
            return {"status": vehicle_result["status"]}

        vehicles = {
            str(v["Id"]): v
            for v in vehicle_result["data"]
            if str(v.get("Id")) in device_ids
        }
        if not vehicles:
            return {"status": CONF_EMPTY}

        for device_id, vehicle in vehicles.items():
            vehicle["Address"] = await self._geocode_cached(
                device_id, user_id, vehicle.get("Latitude"), vehicle.get("Longitude")
            )

            detail = await self.get_vehicle_status(
                session_id, vehicle.get("Id"), vehicle.get("ServerIp")
            )
            if detail:
                vehicle["ContinuousRunTime"] = detail.get("chayLienTuc")
                vehicle["StatusColor"] = detail.get("color")
                vehicle["PowerStatusText"] = detail.get("PowerStatus")
                vehicle["PowerSupply"] = detail.get("PowerSupply")
                vehicle["EngineOn"] = detail.get("Power")
                vehicle["Relay"] = detail.get("Relay")
                vehicle["DeviceTime"] = _parse_device_time(detail.get("stime"))

            report = await self.get_report_summary(
                session_id, vehicle.get("OwnNo"), vehicle.get("Cph")
            )
            if report:
                vehicle["SpeedViolationCount"] = report.get("Qua_toc_do")
                vehicle["StopCount"] = report.get("Dung_do")
                vehicle["EngineOffCount"] = report.get("Bat_tat_may")

            vehicle["LatestUpdate"] = datetime.now().astimezone()

        return {"status": CONF_SUCCESS, "data": vehicles}
