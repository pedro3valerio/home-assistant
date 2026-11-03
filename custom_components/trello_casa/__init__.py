from __future__ import annotations

async def async_setup(hass, config: dict) -> bool:
    return True


async def async_setup_entry(hass, entry) -> bool:
    from homeassistant.exceptions import ConfigEntryNotReady
    from homeassistant.helpers.aiohttp_client import async_get_clientsession

    from .api import TrelloCasaClient
    from .const import CONF_API_KEY, CONF_TOKEN, DOMAIN
    from .coordinator import TrelloCasaCoordinator
    from .services import async_register_services

    client = TrelloCasaClient(
        async_get_clientsession(hass),
        entry.data[CONF_API_KEY],
        entry.data[CONF_TOKEN],
    )
    coordinator = TrelloCasaCoordinator(hass, entry, client)
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    try:
        await coordinator.async_config_entry_first_refresh()
    except Exception as err:
        hass.data[DOMAIN].pop(entry.entry_id, None)
        raise ConfigEntryNotReady("Unable to connect to Trello Casa") from err

    await hass.config_entries.async_forward_entry_setups(entry, ["todo"])
    await async_register_services(hass)
    return True


async def async_unload_entry(hass, entry) -> bool:
    from .const import DOMAIN
    from .services import async_remove_services

    unloaded = await hass.config_entries.async_unload_platforms(entry, ["todo"])
    if unloaded:
        hass.data.get(DOMAIN, {}).pop(entry.entry_id, None)
        if not hass.data.get(DOMAIN):
            await async_remove_services(hass)
    return unloaded

