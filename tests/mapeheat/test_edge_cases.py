"""Test defensive Mapeheat integration paths."""

from unittest.mock import AsyncMock, MagicMock, patch

from chemelex_nuheat import HoldUntilStatus, NuHeatApiError, NuHeatAuthError, Thermostat
import pytest

from homeassistant.components.climate import HVACMode
from custom_components.mapeheat.account_identity import (
    InvalidAccountSubjectError,
    account_subject_from_entry_data,
)
from custom_components.mapeheat.application_credentials import (
    async_get_description_placeholders,
)
from custom_components.mapeheat.behavior import api_mode_for_hvac_mode
from custom_components.mapeheat.climate import MapeheatClimateEntity
from custom_components.mapeheat.const import DOMAIN
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_ACCESS_TOKEN, CONF_TOKEN
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import (
    OAuth2TokenRequestReauthError,
    OAuth2TokenRequestTransientError,
)
from homeassistant.helpers.config_entry_oauth2_flow import (
    ImplementationUnavailableError,
)

from pytest_homeassistant_custom_component.common import MockConfigEntry


def test_account_entry_data_validation() -> None:
    """Test missing and non-string entry access tokens are rejected."""
    for data in (
        {},
        {CONF_TOKEN: None},
        {CONF_TOKEN: {}},
        {CONF_TOKEN: {CONF_ACCESS_TOKEN: 1}},
    ):
        with pytest.raises(InvalidAccountSubjectError):
            account_subject_from_entry_data(data)


async def test_application_credentials_description(hass: HomeAssistant) -> None:
    """Test the development credential documentation link."""
    assert await async_get_description_placeholders(hass) == {
        "docs_url": "https://api.mymapeheat.com/"
    }


def test_unsupported_hvac_command() -> None:
    """Test unsupported HVAC commands are rejected."""
    with pytest.raises(ValueError, match="Unsupported HVAC mode"):
        api_mode_for_hvac_mode(HVACMode.COOL)


async def test_setup_implementation_unavailable(hass: HomeAssistant) -> None:
    """Test a temporarily unavailable OAuth implementation retries setup."""
    entry = MockConfigEntry(domain=DOMAIN, data={CONF_TOKEN: {}}, version=1)
    entry.add_to_hass(hass)
    with (
        patch(
            "custom_components.mapeheat.async_get_config_entry_implementation",
            AsyncMock(side_effect=ImplementationUnavailableError),
        ),
    ):
        assert not await hass.config_entries.async_setup(entry.entry_id)
    assert entry.state is ConfigEntryState.SETUP_RETRY


@pytest.mark.parametrize(
    ("error", "expected"),
    [
        (None, None),
        (
            OAuth2TokenRequestReauthError(domain=DOMAIN, request_info=MagicMock()),
            NuHeatAuthError,
        ),
        (
            OAuth2TokenRequestTransientError(domain=DOMAIN, request_info=MagicMock()),
            NuHeatApiError,
        ),
    ],
)
async def test_api_access_token_callback_translation(
    hass: HomeAssistant, error: Exception | None, expected: type[Exception] | None
) -> None:
    """Test forced refresh and OAuth error translation used by the API client."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={CONF_TOKEN: {CONF_ACCESS_TOKEN: "synthetic-access"}},
        unique_id="synthetic-subject",
        version=1,
    )
    entry.add_to_hass(hass)
    oauth_session = MagicMock()
    oauth_session.token = {CONF_ACCESS_TOKEN: "synthetic-access"}
    oauth_session.async_ensure_token_valid = AsyncMock(side_effect=[None, error])
    access_token_callback = None

    def make_api(_session, callback, *, include_schedule_details, base_url):
        assert include_schedule_details is True
        assert base_url == "https://api.mymapeheat.com"
        nonlocal access_token_callback
        access_token_callback = callback
        return MagicMock()

    async def first_refresh():
        assert access_token_callback is not None
        if expected is None:
            assert await access_token_callback(True) == "synthetic-access"
        else:
            with pytest.raises(expected):
                await access_token_callback(True)

    coordinator = MagicMock()
    coordinator.async_config_entry_first_refresh = first_refresh
    with (
        patch(
            "custom_components.mapeheat.async_get_config_entry_implementation",
            AsyncMock(return_value=MagicMock()),
        ),
        patch("custom_components.mapeheat.OAuth2Session", return_value=oauth_session),
        patch("custom_components.mapeheat.NuHeatClient", side_effect=make_api),
        patch(
            "custom_components.mapeheat.MapeheatCoordinator",
            return_value=coordinator,
        ),
        patch.object(hass.config_entries, "async_forward_entry_setups", AsyncMock()),
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)


async def test_migrate_rejects_future_entry(hass: HomeAssistant) -> None:
    """Test an entry from a newer version is not loaded."""
    future = MockConfigEntry(domain=DOMAIN, data={}, version=99)
    future.add_to_hass(hass)
    assert not await future.async_migrate(hass)


def _thermostat(*, current: float | None, target: float | None) -> Thermostat:
    return Thermostat(
        serial_number="SERIAL",
        name="Room",
        current_temperature=current,
        target_temperature=target,
        heating=False,
        online=True,
        mode=3,
        raw_target_temperature=0,
        hold_until=None,
        raw_hold_until=None,
        hold_until_status=HoldUntilStatus.NULL,
    )


def test_entity_missing_temperatures_and_empty_write(hass: HomeAssistant) -> None:
    """Test nullable API temperatures and an empty service call."""
    coordinator = MagicMock()
    coordinator.hass = hass
    coordinator.data = {"SERIAL": _thermostat(current=None, target=None)}
    coordinator.pending_setpoint.return_value = None
    entity = MapeheatClimateEntity(coordinator, "SERIAL")
    assert entity.current_temperature is None
    assert entity.target_temperature is None


async def test_empty_temperature_write(hass: HomeAssistant) -> None:
    """Test a service call without a temperature is ignored."""
    coordinator = MagicMock()
    coordinator.hass = hass
    coordinator.data = {"SERIAL": _thermostat(current=20, target=21)}
    entity = MapeheatClimateEntity(coordinator, "SERIAL")
    await entity.async_set_temperature()
    coordinator.api.set_target_temperature.assert_not_called()
