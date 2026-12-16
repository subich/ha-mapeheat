"""Entity and device identity survive setup and reload with user edits intact."""

import time
from unittest.mock import AsyncMock, MagicMock, patch

from homeassistant.components.climate import DOMAIN as CLIMATE_DOMAIN
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.mapeheat.const import DOMAIN

from .helpers import FakeOAuthImplementation, create_customized_registry_records
from .test_integration import ACCOUNT_SUBJECT, oauth_data, thermostat


async def test_setup_and_reload_reuse_customized_registry_records(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    device_registry: dr.DeviceRegistry,
) -> None:
    """The thermostat serial keys the entity and device across reloads."""
    data = oauth_data()
    data["token"] = {**data["token"], "expires_at": time.time() + 3600}
    entry = MockConfigEntry(
        domain=DOMAIN, data=data, unique_id=ACCOUNT_SUBJECT, version=1
    )
    entry.add_to_hass(hass)
    original_entity, original_device = create_customized_registry_records(
        hass, entry, "ABC123"
    )
    # The vendor API is the only remote boundary; the registries, entity
    # platform and coordinator all run for real.
    with (
        patch(
            "custom_components.mapeheat.async_get_config_entry_implementation",
            AsyncMock(return_value=FakeOAuthImplementation()),
        ),
        patch("custom_components.mapeheat.async_get_clientsession", MagicMock()),
        patch(
            "custom_components.mapeheat.NuHeatClient.list_thermostats",
            AsyncMock(return_value=[thermostat("ABC123")]),
        ),
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        assert await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.LOADED
    entities = [
        item
        for item in entity_registry.entities.values()
        if item.domain == CLIMATE_DOMAIN and item.platform == DOMAIN
    ]
    assert len(entities) == 1
    entity = entities[0]
    assert entity.id == original_entity.id
    assert entity.unique_id == "ABC123"
    assert entity.entity_id == "climate.custom_abc123"
    assert entity.name == "Custom entity ABC123"
    assert entity.icon == "mdi:radiator"
    assert entity.area_id == original_entity.area_id
    assert entity.labels == original_entity.labels
    assert entity.config_entry_id == entry.entry_id
    assert hass.states.get("climate.custom_abc123") is not None

    devices = dr.async_entries_for_config_entry(device_registry, entry.entry_id)
    assert len(devices) == 1
    device = devices[0]
    assert device.id == original_device.id
    assert device.identifiers == {(DOMAIN, "ABC123")}
    assert device.name_by_user == "Custom device ABC123"
    assert device.area_id == original_device.area_id
