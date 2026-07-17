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

Key `VehicleList` response fields (Vietnamese/mixed naming, used as-is): `Id` (device id), `Cph` (biển số / plate number), `Longitude`/`Latitude`, `RunMile` (km traveled, resets daily), `Status` (0 = dừng/stopped, 1 = đang di chuyển/moving), `VehicleStatus` (human-readable status text, e.g. `"Dừng 07h21' 58\""), `TimeStop`.

**Auth only happens once, at config-flow setup — not on every coordinator update.** Steps 1-3 (session cookie → `CheckLogin` → scrape `UserId`) run only during the config flow; the resulting `ASP.NET_SessionId` and `UserId` must be cached (stored in the config entry) so they aren't re-fetched every cycle. Steps 4-5 (`VehicleList`, `GeoCodingByUser`) don't actually enforce that session as an auth check — the session id is just passed along fixed/unchanged ("thực ra là không auth"), so the coordinator's periodic update only ever calls those two endpoints with the cached session id + `UserId`, never re-running the login flow. Don't build a re-auth-on-401 retry loop for this integration like the EVN/Wadaco siblings have — it doesn't apply here.

## Entity model

Per selected vehicle: identity via `DeviceInfo` (grouped by `Id`, named after `Cph`), a `device_tracker` entity (`ToanThangGpsTracker`) from `Longitude`/`Latitude` — the automation-trigger entity — plus two sensors from `types.py`: `RunMile` (`ID_RUN_MILE`, distance, `TOTAL_INCREASING`) and `VehicleStatus` (`ID_VEHICLE_STATUS`, text, dynamic `mdi:car`/`mdi:car-off` icon keyed off `Status`, with `status_code`/`time_stop` attributes).

The config flow's device-selection step (`async_step_devices`) presents the fetched device list (`Id` + `Cph`) as a multi-select — never silently syncs every device returned by `VehicleList`. Default: all devices selected. The options flow re-lists vehicles the same way so the selection can change after setup.

Scan interval is user-configurable (`CONF_SCAN_INTERVAL`, in minutes) via a `SelectSelector` with `custom_value=True` over `SCAN_INTERVAL_OPTIONS` in `const.py` (1/2/5/10/15/30/60/120/240) — unlike the Wadaco sibling's fixed 12h constant, since location/status here is live GPS data, not a monthly meter reading.

## Commands

There is no build, lint, or test tooling in this repo, and no `homeassistant` pip package installed in this environment (`python3 -c "import homeassistant"` fails — Pylance's "import could not be resolved" warnings on `homeassistant.*` are expected and match the sibling repos, not a real error).
- Syntax-check with `python3 -m py_compile custom_components/toanthang_gps/*.py`.
- The `hidUserID`-scrape regex and the vehicle-id filtering in `toanthang_gps.py`/`device.py` were sanity-checked by hand against sample HTML/JSON matching the vendor response shapes described above (no `homeassistant` imports needed for that). For deeper logic changes, validate the same way: exercise the plain-Python parsing/filtering logic in isolation, or stub `homeassistant.*` modules and import the affected module standalone, the way it was done for the `ha-wadaco-water` sibling (see that repo's `data_request/` and its `CLAUDE.md`) — don't try to spin up a real Home Assistant instance for this.
