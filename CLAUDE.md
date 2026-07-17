# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Repository layout

- `custom_components/toanthang_gps/` — the HACS integration. Domain is `toanthang_gps` (not `toanthanggps-com`/the repo name — HA domains must be valid Python identifiers, hyphens aren't allowed, so the folder/domain diverges from the repo name on purpose).
  - `const.py` — domain, API URLs (three different hosts, see below), config keys, `ID_*` sensor keys, scan-interval options.
  - `toanthang_gps.py` — `ToanThangGpsApi`: `login()` (session cookie → `CheckLogin` → scrape `UserId`, meant to run once), `get_vehicle_list()`, `geocode()`, and `request_update()` (called every coordinator cycle — see auth section below for why it never calls `login()`).
  - `device.py` — `ToanThangGpsAccount`, owning the single `DataUpdateCoordinator` for one account (fetches *all* selected vehicles in one update cycle, keyed by device id).
  - `config_flow.py` — two-step setup: `async_step_user` (credentials + scan interval, validates login) → `async_step_devices` (multi-select which vehicles to sync, default all). `OptionsFlowHandler` lets the user change scan interval and the device selection later, re-listing vehicles via the cached session (no re-login).
  - `sensor.py` — `ToanThangGpsSensor` (`CoordinatorEntity`), one entity per `(device_id, description)` pair from `types.py`.
  - `device_tracker.py` — `ToanThangGpsTracker` (`TrackerEntity`, `SourceType.GPS`), one per selected vehicle — this is the automation-trigger entity described in README.md, driven by `Latitude`/`Longitude`.
  - `types.py` — `TOANTHANG_GPS_SENSORS`; add a sensor by adding an entry here + an `ID_*` key in `const.py`.
  - `strings.json` / `translations/{vi,en}.json` — config/options flow UI text, Vietnamese primary, keep both in sync.
- `hacs.json`, `README.md` (Vietnamese-language HACS install/setup doc — user-facing, not an API spec anymore; the API/auth-flow details below are the authoritative reference now), `LICENSE` (Apache 2.0).

This mirrors the sibling projects' structure (`/home/nxcuong/Desktop/mine/homeassistant/ha-wadaco-water`, `eagent-dienlucvn`), but diverges in two structural ways worth knowing before assuming a pattern carries over: (1) one config entry fans out to *multiple* vehicle sub-devices instead of one device per entry, so entity setup iterates `account.device_ids × TOANTHANG_GPS_SENSORS` rather than a single fixed tuple; (2) there's a `device_tracker` platform in addition to `sensor`, since location here is meant to drive automations, not just display a value.

## The gps.toanthangjsc.vn / m.toanthangjsc.vn API

Unlike the Wadaco/EVN sibling integrations, auth here is **cookie/session-based, not token-based**, and spans two different domains:

1. `GET https://gps.toanthangjsc.vn/Login.aspx` — grab the `ASP.NET_SessionId` cookie from the response headers (no login yet, just establishes a session id).
2. `POST https://gps.toanthangjsc.vn/Login.aspx/CheckLogin` with `{"Username", "Password", "Type": 0}` and that session cookie — on success returns `{"d": "0"}` and the *same* cookie is now authenticated (`{"d": "1"}` = bad username format, `{"d": "2"}` = bad username/password).
3. `GET https://gps.toanthangjsc.vn/` with the authenticated cookie — scrape `hidUserID` (hidden input) out of the HTML response to get the numeric `UserId`. There is no JSON endpoint for this; it's an HTML scrape.
4. `POST https://m.toanthangjsc.vn/Default.aspx/VehicleList` with `{"UserID": ...}` and the session cookie (note: different host — `m.` mobile domain, chosen specifically because it returns `RunMile`) — returns the device list (see field list below).
5. For each device, `GET https://service.dinhvigps.net/api.asmx/GeoCodingByUser?lat=...&lng=...&userid=...&token=%20` (a third host) to reverse-geocode `Latitude`/`Longitude` into a human-readable address (`Result` field), merged onto that device's record.
6. For each device, `POST https://m.toanthangjsc.vn/Detail.aspx/VehicleStatus` with `{"VehID": ..., "Show_Output": 0, "ServerIp": ...}` and the session cookie — returns per-device detail (engine/power state, odometer counters). `VehID` is that device's `Id` from `VehicleList`; `ServerIp` is the `ServerIp` field from that same `VehicleList` entry (rarely changes, so it's fine to just re-read it every cycle rather than caching it separately).

Key `VehicleList` response fields (Vietnamese/mixed naming, used as-is): `Id` (device id), `Cph` (biển số / plate number), `Longitude`/`Latitude`, `RunMile` (km traveled, resets daily), `Status` (0 = dừng/stopped, 1 = đang di chuyển/moving), `VehicleStatus` (human-readable status text, e.g. `"Dừng 07h21' 58\""), `TimeStop`, `Velocity` (instant speed, already numeric km/h — used directly for the `speed` sensor instead of `VehicleStatus`'s text `velocity` field), `ServerIp` (fed into step 6).

Key `VehicleStatus` (step 6) response fields (nested under `d`): `stime` (`"HH:MM:SS D/M/YYYY"`, device-local, no leading zero on day/month — the device's own last-report time, distinct from the integration's `LatestUpdate`/`latest_update` sensor which is when *Home Assistant* last fetched successfully), `tatMay` (engine-off count, e.g. `"0 lần"`), `chayLienTuc` (continuous run time, e.g. `"0 giây"`), `color`, `dungXe` (stop count), `vuotTocDo` (speed-violation count), `PowerStatus` (human-readable power text, e.g. `"Tắt máy"`), `PowerSupply` (supply voltage in V, numeric), `Power` (engine state, 0 = off / 1 = on), `Relay` (remote engine-cutoff relay state, 0 = off / 1 = on - distinct from `Power`: this is the anti-theft relay, not the engine's own running state). These counter/status fields are kept as the vendor's raw strings (not parsed into numbers) — same treatment as `VehicleStatus`'s text in step 4/5.

**Auth only happens once, at config-flow setup — not on every coordinator update.** Steps 1-3 (session cookie → `CheckLogin` → scrape `UserId`) run only during the config flow; the resulting `ASP.NET_SessionId` and `UserId` must be cached (stored in the config entry) so they aren't re-fetched every cycle. Steps 4-6 (`VehicleList`, `GeoCodingByUser`, `VehicleStatus`) don't actually enforce that session as an auth check — the session id is just passed along fixed/unchanged ("thực ra là không auth"), so the coordinator's periodic update only ever calls those endpoints with the cached session id + `UserId`, never re-running the login flow. Don't build a re-auth-on-401 retry loop for this integration like the EVN/Wadaco siblings have — it doesn't apply here.

## Entity model

Per selected vehicle: identity via `DeviceInfo` (grouped by `Id`, named after `Cph`), a `device_tracker` entity (`ToanThangGpsTracker`) from `Longitude`/`Latitude` — the automation-trigger entity — plus the sensors in `types.py`: `RunMile` (`ID_RUN_MILE`, distance, `TOTAL_INCREASING`), `VehicleStatus` (`ID_VEHICLE_STATUS`, text, dynamic `mdi:car`/`mdi:car-off` icon keyed off `Status`, with `status_code`/`time_stop` attributes), `LatestUpdate` (`ID_LATEST_UPDATE`, timestamp), plus the `VehicleStatus`-detail-derived (step 6) sensors: `Velocity` (`ID_SPEED`), `PowerStatusText` (`ID_ENGINE_STATUS`, used verbatim as the state - no case/branch logic on it - with dynamic `mdi:engine`/`mdi:engine-off` icon and an `engine_on` attribute both keyed off `Power`), `Relay` (`ID_RELAY_STATUS` - unlike `Power`, there's no ready-made text field for this one, so it's mapped 0/1 -> "Tắt"/"Bật" with dynamic `mdi:electric-switch`/`mdi:electric-switch-closed` icon and a `relay_code` attribute), `PowerSupply` (`ID_POWER_SUPPLY`, voltage, `suggested_display_precision=2` so e.g. `11.55` isn't rounded away, not diagnostic-categorized since it's meant to be used directly in automations), `DeviceTime` (`ID_DEVICE_TIME`, timestamp), and diagnostic-category text sensors `EngineOffCount`/`ContinuousRunTime`/`StopCount`/`SpeedViolationCount`/`StatusColor`.

`ToanThangGpsSensorEntityDescription` (in `types.py`) generalizes per-sensor dynamic icon and extra-attribute behavior via `icon_fn`/`attributes_fn` callables (each takes the vehicle dict, returns an icon string / attributes dict) rather than hardcoding a single field's logic in `sensor.py` — needed once a second sensor (`engine_status`) required its own dynamic icon alongside `vehicle_status`'s.

The config flow's device-selection step (`async_step_devices`) presents the fetched device list (`Id` + `Cph`) as a multi-select — never silently syncs every device returned by `VehicleList`. Default: all devices selected. The options flow re-lists vehicles the same way so the selection can change after setup.

Scan interval is user-configurable (`CONF_SCAN_INTERVAL`, in minutes) via a `SelectSelector` with `custom_value=True` over `SCAN_INTERVAL_OPTIONS` in `const.py` (1/2/5/10/15/30/60/120/240) — unlike the Wadaco sibling's fixed 12h constant, since location/status here is live GPS data, not a monthly meter reading.

## Commands

There is no build, lint, or test tooling in this repo, and no `homeassistant` pip package installed in this environment (`python3 -c "import homeassistant"` fails — Pylance's "import could not be resolved" warnings on `homeassistant.*` are expected and match the sibling repos, not a real error).
- Syntax-check with `python3 -m py_compile custom_components/toanthang_gps/*.py`.
- The `hidUserID`-scrape regex and the vehicle-id filtering in `toanthang_gps.py`/`device.py` were sanity-checked by hand against sample HTML/JSON matching the vendor response shapes described above (no `homeassistant` imports needed for that). For deeper logic changes, validate the same way: exercise the plain-Python parsing/filtering logic in isolation, or stub `homeassistant.*` modules and import the affected module standalone, the way it was done for the `ha-wadaco-water` sibling (see that repo's `data_request/` and its `CLAUDE.md`) — don't try to spin up a real Home Assistant instance for this.
