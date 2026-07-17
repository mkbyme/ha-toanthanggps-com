from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from . import toanthang_gps
from .const import DOMAIN
from .device import ToanThangGpsAccount

PLATFORMS = ["sensor", "device_tracker"]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up one Toàn Thắng GPS account and its selected vehicles."""
    dataset = {**entry.data, **entry.options}

    api = toanthang_gps.ToanThangGpsApi(hass, True)
    account = ToanThangGpsAccount(dataset, api)
    await account.async_create_coordinator(hass, entry)

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = {"account": account}
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(async_update_listener))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id)
    return unload_ok


async def async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Options changed (scan interval / device list) - reload via HA's own
    reload machinery so entry.state transitions correctly (NOT_LOADED ->
    SETUP_IN_PROGRESS). Calling this integration's async_setup_entry /
    async_unload_entry directly instead leaves entry.state stuck at LOADED,
    which makes the coordinator's async_config_entry_first_refresh() raise
    ConfigEntryError.
    """
    await hass.config_entries.async_reload(entry.entry_id)
