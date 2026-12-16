"""Each entry is one device, holding all of its entities."""

from __future__ import annotations

from typing import Any
from unittest.mock import AsyncMock, patch

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.selectra.const import (
    CONF_CATEGORY,
    CONF_MODE,
    CONF_QUALIFICATION_INPUTS,
    CONF_TOKEN,
    DOMAIN,
    MODE_FLAT,
)


def _entry(hass: HomeAssistant, title: str) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        title=title,
        data={
            CONF_TOKEN: "fixture-token",
            CONF_QUALIFICATION_INPUTS: {"country_code": "fr", "offer_id": title},
            CONF_MODE: MODE_FLAT,
            CONF_CATEGORY: "flat_rate",
        },
    )
    entry.add_to_hass(hass)
    return entry


async def _set_up(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    details: dict[str, Any],
    prices: dict[str, Any],
) -> None:
    client = AsyncMock()
    client.get_details = AsyncMock(return_value=details)
    client.get_prices = AsyncMock(return_value=prices)
    with patch(
        "custom_components.selectra.coordinator.SelectraApiClient",
        return_value=client,
    ):
        await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()


async def test_entry_is_one_device_with_all_its_entities(
    hass: HomeAssistant,
    flat_details: dict[str, Any],
    prices_without_feed_in: dict[str, Any],
) -> None:
    entry = _entry(hass, "Fixture Energy - Solar Plus")
    await _set_up(hass, entry, flat_details, prices_without_feed_in)

    devices = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    assert len(devices) == 1
    device = devices[0]
    assert device.name == "Fixture Energy - Solar Plus"
    assert device.manufacturer == "Fixture Energy"
    assert device.model == "Solar Plus"
    assert device.entry_type is dr.DeviceEntryType.SERVICE

    entities = er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
    assert entities
    assert {e.device_id for e in entities} == {device.id}
    # New entity IDs start with the device name.
    assert hass.states.get("sensor.fixture_energy_solar_plus_current_price")


async def test_two_contracts_are_two_devices(
    hass: HomeAssistant,
    flat_details: dict[str, Any],
    prices_without_feed_in: dict[str, Any],
) -> None:
    """Their sensors no longer share a name told apart by `_2`."""
    first = _entry(hass, "Fixture Energy - Solar Plus")
    second = _entry(hass, "Other Energy - Base")
    # Setting up the integration loads both entries.
    await _set_up(hass, first, flat_details, prices_without_feed_in)
    assert second.state is ConfigEntryState.LOADED

    assert hass.states.get("sensor.fixture_energy_solar_plus_current_price")
    assert hass.states.get("sensor.other_energy_base_current_price")
    assert hass.states.get("sensor.current_price_2") is None


async def test_existing_entity_ids_are_kept(
    hass: HomeAssistant,
    flat_details: dict[str, Any],
    prices_without_feed_in: dict[str, Any],
) -> None:
    """An installation from before the device keeps the IDs its automations use."""
    entry = _entry(hass, "Fixture Energy - Solar Plus")
    er.async_get(hass).async_get_or_create(
        "sensor",
        DOMAIN,
        f"{entry.entry_id}_current_price",
        config_entry=entry,
        suggested_object_id="current_price",
    )

    await _set_up(hass, entry, flat_details, prices_without_feed_in)

    assert hass.states.get("sensor.current_price") is not None
    assert hass.states.get("sensor.fixture_energy_solar_plus_current_price") is None
