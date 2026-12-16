"""The Configure screen: change what Planned Run follows without a new setup.

Everything it shows comes from what the entry already holds, so these tests
also check that no qualification call is made along the way.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any
from unittest.mock import AsyncMock, patch

from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from tests.helpers import selectra_state
from custom_components.selectra.const import (
    CONF_CATEGORY,
    CONF_MODE,
    CONF_QUALIFICATION_INPUTS,
    CONF_SELECTED_PERIODS,
    CONF_RUN_WHEN_NEGATIVE,
    CONF_STRATEGY,
    CONF_STRATEGY_VALUE,
    CONF_TOKEN,
    DOMAIN,
    MODE_CLASSIC,
    MODE_DYNAMIC,
    MODE_FLAT,
    STRATEGY_CHEAPEST_CONSECUTIVE,
    STRATEGY_CHEAPEST_PERCENT,
)

PLANNED_RUN = "planned_run"
INPUTS = {"country_code": "fr", "power_id": 3}

TOU_DETAILS = {
    "category": "time_of_use",
    "offer": {"name": {"en": "Heures Creuses"}, "provider_name": "Fixture Energy"},
    "option": {"name": "HP/HC"},
    "features": [
        {"type": "consumption", "key": "hp", "name": "Heures pleines"},
        {"type": "consumption", "key": "hc", "name": "Heures creuses"},
    ],
}

DYNAMIC_DETAILS = {
    "category": "dynamic",
    "offer": {"name": {"en": "Spot"}, "provider_name": "Fixture Energy"},
    "option": {"name": "Hourly"},
    "features": [],
}


def _off_peak_now() -> dict[str, Any]:
    """Prices where the off-peak period (key hc) is running right now."""
    start = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    end = start + timedelta(days=1)
    return {
        "currency": "EUR",
        "next_update": (end + timedelta(hours=2)).isoformat(),
        "prices": [
            {
                "name": "Heures creuses",
                "key": "hc",
                "price": 0.18,
                "start": start.isoformat(),
                "end": end.isoformat(),
            }
        ],
    }


def _client(details: dict[str, Any], prices: dict[str, Any]) -> AsyncMock:
    client = AsyncMock()
    client.get_details = AsyncMock(return_value=details)
    client.get_prices = AsyncMock(return_value=prices)
    client.qualify = AsyncMock()
    return client


async def _setup(
    hass: HomeAssistant, data: dict[str, Any], client: AsyncMock
) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Fixture Energy",
        data={CONF_TOKEN: "fixture-token", CONF_QUALIFICATION_INPUTS: INPUTS, **data},
    )
    entry.add_to_hass(hass)
    with patch(
        "custom_components.selectra.coordinator.SelectraApiClient",
        return_value=client,
    ):
        await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    return entry


async def _options(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    client: AsyncMock,
    *answers: dict[str, Any],
) -> dict[str, Any]:
    """Open Configure and submit each answer in turn; the last result."""
    with patch(
        "custom_components.selectra.coordinator.SelectraApiClient",
        return_value=client,
    ):
        result = await hass.config_entries.options.async_init(entry.entry_id)
        for answer in answers:
            result = await hass.config_entries.options.async_configure(
                result["flow_id"], answer
            )
        await hass.async_block_till_done()
    return result


async def test_periods_can_be_changed_and_planned_run_follows(
    hass: HomeAssistant,
) -> None:
    """Peak only at setup, off-peak on Configure: Planned Run turns on."""
    client = _client(TOU_DETAILS, _off_peak_now())
    entry = await _setup(
        hass,
        {CONF_MODE: MODE_CLASSIC, CONF_CATEGORY: "time_of_use", CONF_SELECTED_PERIODS: ["hp"]},
        client,
    )
    assert selectra_state(hass, PLANNED_RUN).state == "off"

    first = await _options(hass, entry, client)
    assert first["type"] is FlowResultType.FORM
    assert first["step_id"] == "select_periods"

    result = await _options(hass, entry, client, {"selected_periods": ["hc"]})

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options[CONF_SELECTED_PERIODS] == ["hc"]
    assert entry.data[CONF_SELECTED_PERIODS] == ["hp"]
    assert selectra_state(hass, PLANNED_RUN).state == "on"
    client.qualify.assert_not_called()


async def test_period_screen_starts_from_the_current_choice(
    hass: HomeAssistant,
) -> None:
    """The saved periods are ticked when the screen opens."""
    client = _client(TOU_DETAILS, _off_peak_now())
    entry = await _setup(
        hass,
        {CONF_MODE: MODE_CLASSIC, CONF_CATEGORY: "time_of_use", CONF_SELECTED_PERIODS: ["hp"]},
        client,
    )

    result = await _options(hass, entry, client)

    schema = result["data_schema"].schema
    marker = next(k for k in schema if k == "selected_periods")
    assert marker.default() == ["hp"]


async def test_flat_offer_has_nothing_to_configure(hass: HomeAssistant) -> None:
    """A single price has no periods to pick."""
    client = _client(
        {**TOU_DETAILS, "category": "flat_rate", "features": []}, _off_peak_now()
    )
    entry = await _setup(hass, {CONF_MODE: MODE_FLAT, CONF_CATEGORY: "flat_rate"}, client)

    result = await _options(hass, entry, client)

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "nothing_to_configure"


async def test_dynamic_strategy_can_be_changed(hass: HomeAssistant) -> None:
    """From the cheapest 30% to the cheapest 3 hours in a row."""
    client = _client(DYNAMIC_DETAILS, _off_peak_now())
    entry = await _setup(
        hass,
        {
            CONF_MODE: MODE_DYNAMIC,
            CONF_CATEGORY: "dynamic",
            CONF_STRATEGY: STRATEGY_CHEAPEST_PERCENT,
            CONF_STRATEGY_VALUE: 30,
        },
        client,
    )

    with patch(
        "custom_components.selectra.coordinator.SelectraApiClient",
        return_value=client,
    ):
        result = await hass.config_entries.options.async_init(entry.entry_id)
        assert result["step_id"] == "strategy"

        result = await hass.config_entries.options.async_configure(
            result["flow_id"], {"strategy": STRATEGY_CHEAPEST_CONSECUTIVE}
        )
        assert result["step_id"] == "strategy_value"
        # 30 was a percentage: the hours field starts from its own default.
        marker = next(k for k in result["data_schema"].schema if k == "strategy_value")
        assert marker.default() == 6

        result = await hass.config_entries.options.async_configure(
            result["flow_id"], {"strategy_value": 3}
        )
        await hass.async_block_till_done()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options[CONF_STRATEGY] == STRATEGY_CHEAPEST_CONSECUTIVE
    assert entry.options[CONF_STRATEGY_VALUE] == 3
    # Not asked about: running in negative hours stays on.
    assert entry.options[CONF_RUN_WHEN_NEGATIVE] is True
    client.qualify.assert_not_called()


async def test_running_in_negative_hours_can_be_turned_off(hass: HomeAssistant) -> None:
    client = _client(DYNAMIC_DETAILS, _off_peak_now())
    entry = await _setup(
        hass,
        {
            CONF_MODE: MODE_DYNAMIC,
            CONF_CATEGORY: "dynamic",
            CONF_STRATEGY: STRATEGY_CHEAPEST_PERCENT,
            CONF_STRATEGY_VALUE: 30,
        },
        client,
    )

    result = await _options(
        hass,
        entry,
        client,
        {"strategy": STRATEGY_CHEAPEST_PERCENT, CONF_RUN_WHEN_NEGATIVE: False},
        {"strategy_value": 30},
    )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options[CONF_RUN_WHEN_NEGATIVE] is False


async def test_reconfigure_drops_what_configure_saved(hass: HomeAssistant) -> None:
    """A new contract brings its own choice; the old one must not override it."""
    client = _client(TOU_DETAILS, _off_peak_now())
    entry = await _setup(
        hass,
        {CONF_MODE: MODE_CLASSIC, CONF_CATEGORY: "time_of_use", CONF_SELECTED_PERIODS: ["hp"]},
        client,
    )
    await _options(hass, entry, client, {"selected_periods": ["hc"]})
    assert entry.options[CONF_SELECTED_PERIODS] == ["hc"]

    flow_client = _client(TOU_DETAILS, _off_peak_now())
    flow_client.qualify = AsyncMock(return_value={"done": True, "inputs": INPUTS})
    with (
        patch(
            "custom_components.selectra.config_flow.SelectraApiClient",
            return_value=flow_client,
        ),
        patch(
            "custom_components.selectra.coordinator.SelectraApiClient",
            return_value=client,
        ),
    ):
        result = await entry.start_reconfigure_flow(hass)
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"next_step_id": "start_over"}
        )
        assert result["step_id"] == "select_periods"
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"selected_periods": ["hp"]}
        )
        await hass.async_block_till_done()

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    assert entry.options == {}
    assert entry.data[CONF_SELECTED_PERIODS] == ["hp"]
    assert selectra_state(hass, PLANNED_RUN).state == "off"
