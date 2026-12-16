"""Support for Mapeheat thermostats."""

from dataclasses import dataclass
from asyncio import timeout
from typing import Any

from chemelex_nuheat import NuHeatApiError, NuHeatAuthError, NuHeatClient

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_TOKEN, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import (
    ConfigEntryAuthFailed,
    ConfigEntryNotReady,
    OAuth2TokenRequestError,
    OAuth2TokenRequestReauthError,
    OAuth2TokenRequestTransientError,
)
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.config_entry_oauth2_flow import (
    ImplementationUnavailableError,
    OAuth2Session,
    async_get_config_entry_implementation,
)

from .const import API_BASE_URL, CONF_PUSH_UPDATES
from .coordinator import MapeheatCoordinator
from .oauth_setup import async_ensure_community_credentials

PLATFORMS = [Platform.CLIMATE]


@dataclass(slots=True)
class MapeheatRuntimeData:
    """Runtime objects for a Mapeheat account."""

    api: NuHeatClient
    coordinator: MapeheatCoordinator
    oauth_session: OAuth2Session


type MapeheatConfigEntry = ConfigEntry[MapeheatRuntimeData]


async def async_setup_entry(hass: HomeAssistant, entry: MapeheatConfigEntry) -> bool:
    """Set up Mapeheat from an OAuth config entry."""
    try:
        implementation = await async_get_config_entry_implementation(hass, entry)
    except ImplementationUnavailableError as err:
        raise ConfigEntryNotReady(
            "Mapeheat OAuth implementation temporarily unavailable"
        ) from err

    oauth_session = OAuth2Session(hass, entry, implementation)

    async def async_access_token(force_refresh: bool) -> str:
        if force_refresh:
            token = {**oauth_session.token, "expires_at": 0}
            hass.config_entries.async_update_entry(
                entry, data={**entry.data, CONF_TOKEN: token}
            )
        try:
            await oauth_session.async_ensure_token_valid()
        except OAuth2TokenRequestReauthError as err:
            raise NuHeatAuthError("Mapeheat authorization expired") from err
        except (OAuth2TokenRequestTransientError, OAuth2TokenRequestError) as err:
            raise NuHeatApiError("Unable to refresh Mapeheat authorization") from err
        return oauth_session.token["access_token"]

    try:
        async with timeout(30):
            await oauth_session.async_ensure_token_valid()
    except TimeoutError as err:
        raise ConfigEntryNotReady("Mapeheat token validation timed out") from err
    except OAuth2TokenRequestReauthError as err:
        raise ConfigEntryAuthFailed("Mapeheat authorization expired") from err
    except (OAuth2TokenRequestTransientError, OAuth2TokenRequestError) as err:
        raise ConfigEntryNotReady("Unable to refresh Mapeheat authorization") from err

    api = NuHeatClient(
        async_get_clientsession(hass),
        async_access_token,
        include_schedule_details=True,
        base_url=API_BASE_URL,
    )
    coordinator = MapeheatCoordinator(hass, entry, api)
    try:
        await coordinator.async_config_entry_first_refresh()
    except ConfigEntryNotReady:
        await coordinator.async_shutdown()
        raise

    entry.runtime_data = MapeheatRuntimeData(api, coordinator, oauth_session)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    enabled = entry.options.get(CONF_PUSH_UPDATES, False) is True
    if enabled:
        coordinator.async_start_push()

    async def options_updated(
        hass: HomeAssistant, updated: MapeheatConfigEntry
    ) -> None:
        if (updated.options.get(CONF_PUSH_UPDATES, False) is True) != enabled:
            await hass.config_entries.async_reload(updated.entry_id)

    entry.async_on_unload(entry.add_update_listener(options_updated))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: MapeheatConfigEntry) -> bool:
    """Unload Mapeheat."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_setup(hass: HomeAssistant, config: dict[str, Any]) -> bool:
    """Register the shared community OAuth client when it is not stored yet."""
    await async_ensure_community_credentials(hass)
    return True
