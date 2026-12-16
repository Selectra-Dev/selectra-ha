"""Reconfigure asks only what changed.

Each screen of questions costs the user one of their monthly API calls, so
the flow first asks what changed and sends the answers that still hold.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any
from unittest.mock import AsyncMock, patch

from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.selectra.const import (
    CONF_CATEGORY,
    CONF_MODE,
    CONF_QUALIFICATION_INPUTS,
    CONF_SELECTED_PERIODS,
    CONF_TOKEN,
    DOMAIN,
    MODE_CLASSIC,
)

HOME = {"country_code": "fr", "postcode": "67000", "distributor_id": 2655}
CONTRACT = {
    "provider_id": 8316,
    "offer_id": 166660,
    "offer_name": {"fr": "Tarif Bleu"},
    "option_id": 2,
    "power_id": 1,
    "off_peak_hours_id": "distributor_hours:134",
    "off_peak_hours": [{"start": "23:00", "end": "07:00"}],
}
SOLAR = {
    "feed_in": "yes",
    "feed_in_year": 2024,
    "feed_in_kwp": 6,
    "fr_feed_in_tariff_id": 12,
}
STORED = {**HOME, **CONTRACT, **SOLAR, "lang": "fr"}

TOU_DETAILS = {
    "category": "time_of_use",
    "offer": {"name": {"en": "Tarif Bleu"}, "provider_name": "EDF"},
    "option": {"name": "HP/HC"},
    "features": [
        {"type": "consumption", "key": "hp", "name": "Heures pleines"},
        {"type": "consumption", "key": "hc", "name": "Heures creuses"},
    ],
}

FEED_IN_QUESTION = {
    "type": "select",
    "field": "feed_in",
    "label": "Do you have solar panels?",
    "options": {"yes": "Yes", "no": "No"},
}
PROVIDER_QUESTION = {
    "type": "select",
    "field": "provider_id",
    "label": "Your provider",
    "options": {"8316": "EDF", "9000": "Other"},
}


def _prices() -> dict[str, Any]:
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


async def _setup(hass: HomeAssistant) -> tuple[MockConfigEntry, AsyncMock]:
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="EDF - Tarif Bleu",
        data={
            CONF_TOKEN: "fixture-token",
            CONF_QUALIFICATION_INPUTS: STORED,
            CONF_MODE: MODE_CLASSIC,
            CONF_CATEGORY: "time_of_use",
            CONF_SELECTED_PERIODS: ["hc"],
        },
    )
    entry.add_to_hass(hass)
    client = AsyncMock()
    client.get_details = AsyncMock(return_value=TOU_DETAILS)
    client.get_prices = AsyncMock(return_value=_prices())
    with patch(
        "custom_components.selectra.coordinator.SelectraApiClient",
        return_value=client,
    ):
        await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    return entry, client


async def _choose(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    coordinator_client: AsyncMock,
    flow_client: AsyncMock,
    choice: str,
) -> dict[str, Any]:
    """Open Reconfigure and pick one of the three choices."""
    with (
        patch(
            "custom_components.selectra.config_flow.SelectraApiClient",
            return_value=flow_client,
        ),
        patch(
            "custom_components.selectra.coordinator.SelectraApiClient",
            return_value=coordinator_client,
        ),
    ):
        result = await entry.start_reconfigure_flow(hass)
        assert result["type"] is FlowResultType.MENU
        assert result["menu_options"] == ["change_offer", "change_feed_in", "start_over"]
        return await hass.config_entries.flow.async_configure(
            result["flow_id"], {"next_step_id": choice}
        )


async def test_new_offer_keeps_the_home_and_the_solar_facts(
    hass: HomeAssistant,
) -> None:
    """Address and installation are sent; the contract and the rate are not."""
    entry, client = await _setup(hass)
    flow_client = AsyncMock()
    flow_client.qualify = AsyncMock(
        return_value={"done": False, "questions": [PROVIDER_QUESTION], "inputs": HOME}
    )

    result = await _choose(hass, entry, client, flow_client, "change_offer")

    sent = flow_client.qualify.await_args.args[0]
    assert sent == {
        **HOME,
        "feed_in": "yes",
        "feed_in_year": 2024,
        "feed_in_kwp": 6,
    }
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "qualification"
    assert "provider_id" in result["data_schema"].schema


async def test_new_solar_answers_keep_the_contract(hass: HomeAssistant) -> None:
    """Only the solar answers are dropped, so the solar question comes first."""
    entry, client = await _setup(hass)
    flow_client = AsyncMock()
    flow_client.qualify = AsyncMock(
        return_value={
            "done": False,
            "questions": [FEED_IN_QUESTION],
            "inputs": {**HOME, **CONTRACT},
        }
    )

    result = await _choose(hass, entry, client, flow_client, "change_feed_in")

    assert flow_client.qualify.await_args.args[0] == {**HOME, **CONTRACT}
    assert result["type"] is FlowResultType.FORM
    assert "feed_in" in result["data_schema"].schema


async def test_solar_change_where_feed_in_is_not_offered(hass: HomeAssistant) -> None:
    """No solar question from the API: say so, and change nothing."""
    entry, client = await _setup(hass)
    flow_client = AsyncMock()
    flow_client.qualify = AsyncMock(
        return_value={"done": True, "questions": [], "inputs": {**HOME, **CONTRACT}}
    )
    flow_client.get_details = AsyncMock(return_value=TOU_DETAILS)

    result = await _choose(hass, entry, client, flow_client, "change_feed_in")

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "feed_in_not_available"
    assert entry.data[CONF_QUALIFICATION_INPUTS] == STORED
    flow_client.get_details.assert_not_called()


async def test_periods_start_from_the_current_choice(hass: HomeAssistant) -> None:
    """After a new offer, the periods screen opens with today's choice ticked."""
    entry, client = await _setup(hass)
    flow_client = AsyncMock()
    flow_client.qualify = AsyncMock(
        return_value={"done": True, "questions": [], "inputs": {**HOME, **CONTRACT}}
    )
    flow_client.get_details = AsyncMock(return_value=TOU_DETAILS)

    result = await _choose(hass, entry, client, flow_client, "change_offer")

    assert result["step_id"] == "select_periods"
    marker = next(k for k in result["data_schema"].schema if k == "selected_periods")
    assert marker.default() == ["hc"]


async def test_start_over_sends_nothing(hass: HomeAssistant) -> None:
    """Everything again: the qualification starts from the country."""
    entry, client = await _setup(hass)
    flow_client = AsyncMock()
    flow_client.qualify = AsyncMock(
        return_value={
            "done": False,
            "questions": [{"type": "select", "field": "country_code", "options": {"fr": "France"}}],
            "inputs": {},
        }
    )

    result = await _choose(hass, entry, client, flow_client, "start_over")

    assert flow_client.qualify.await_args.args[0] == {}
    assert result["step_id"] == "qualification"
