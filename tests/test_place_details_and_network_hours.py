"""The same offer at two addresses, details read daily, a network that charges by the hour."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock, patch

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)

from custom_components.selectra.api import SelectraApiError
from custom_components.selectra.const import (
    CONF_CATEGORY,
    CONF_MODE,
    CONF_QUALIFICATION_INPUTS,
    CONF_TOKEN,
    DOMAIN,
    MODE_DYNAMIC,
    MODE_FLAT,
    contract_unique_id,
    has_network_hours,
    resolve_localized_name,
)
from tests.helpers import selectra_state

OFFER = {"country_code": "dk", "provider_id": 1, "offer_id": 2, "option_id": 3}
TRANSLATIONS = Path(__file__).parent.parent / "custom_components" / "selectra" / "translations"


def _details(network: str | None, checked: str = "2026-08-28") -> dict[str, Any]:
    details: dict[str, Any] = {
        "category": "flat_rate",
        "offer": {"name": {"en": "Solar Plus"}, "provider_name": "Fixture Energy"},
        "option": {"name": "Base"},
        "supply": {"last_checked_at": checked},
        "features": [],
    }
    if network is not None:
        details["network_category"] = network
    return details


def _hourly(start: datetime, hours: int = 48, next_update: datetime | None = None) -> dict[str, Any]:
    """The network's day: 1 kr at night, 3 kr from 17:00 to 21:00, else 2 kr."""
    rows = []
    for i in range(hours):
        at = start + timedelta(hours=i)
        price = 1.0 if at.hour < 6 else 3.0 if 17 <= at.hour < 21 else 2.0
        rows.append(
            {
                "name": "base",
                "price": price,
                "start": at.isoformat(),
                "end": (at + timedelta(hours=1)).isoformat(),
            }
        )
    return {
        "currency": "DKK",
        "next_update": (next_update or start + timedelta(hours=hours)).isoformat(),
        "prices": rows,
    }


def _client(details: dict[str, Any], prices: dict[str, Any], inputs: dict[str, Any]) -> AsyncMock:
    client = AsyncMock()
    client.qualify = AsyncMock(return_value={"done": True, "questions": [], "inputs": inputs})
    client.get_details = AsyncMock(return_value=details)
    client.get_prices = AsyncMock(return_value=prices)
    return client


def _patched(client: AsyncMock):
    return (
        patch("custom_components.selectra.config_flow.SelectraApiClient", return_value=client),
        patch("custom_components.selectra.coordinator.SelectraApiClient", return_value=client),
    )


async def _add(hass: HomeAssistant, client: AsyncMock) -> Any:
    flow = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    return await hass.config_entries.flow.async_configure(flow["flow_id"], {"token": "token"})


# --- The same offer at a second address --------------------------------------


async def test_the_same_offer_can_be_added_at_a_second_address(hass: HomeAssistant) -> None:
    prices = _hourly(datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0))
    results = []
    for postcode in ("1000", "8000", "1000"):
        client = _client(_details("flat_rate"), prices, {**OFFER, "postcode": postcode})
        flow, coordinator = _patched(client)
        with flow, coordinator:
            results.append(await _add(hass, client))
            await hass.async_block_till_done()

    assert [r["type"] for r in results] == [
        FlowResultType.CREATE_ENTRY,
        FlowResultType.CREATE_ENTRY,
        FlowResultType.ABORT,
    ]
    assert results[2]["reason"] == "already_configured"


def test_answers_other_than_the_place_do_not_make_another_contract() -> None:
    home = {**OFFER, "postcode": "1000", "distributor_id": 7}
    assert contract_unique_id(home) == contract_unique_id(
        {**home, "feed_in": "no", "lang": "da", "city_id": None}
    )
    assert contract_unique_id(home) != contract_unique_id({**home, "distributor_id": 8})


async def test_an_entry_from_before_gets_the_id_with_its_place(hass: HomeAssistant) -> None:
    inputs = {**OFFER, "postcode": "1000"}
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id="dk_1_2_3_",
        data={
            CONF_TOKEN: "token",
            CONF_QUALIFICATION_INPUTS: inputs,
            CONF_MODE: MODE_FLAT,
            CONF_CATEGORY: "flat_rate",
        },
    )
    entry.add_to_hass(hass)
    start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    client = _client(_details("flat_rate"), _hourly(start), inputs)
    with _patched(client)[1]:
        await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.LOADED
    assert entry.unique_id == contract_unique_id(inputs) == "dk_1_2_3__postcode=1000"


# --- A flat supply price on a network that charges by the hour ----------------


@pytest.mark.parametrize(
    ("category", "network", "expected"),
    [
        ("flat_rate", "time_of_use", True),
        ("flat_rate", "flat_rate", False),
        ("flat_rate", None, False),
        ("dynamic", "time_of_use", False),
        ("time_of_use", "time_of_use", False),
    ],
)
def test_network_hours_only_count_on_a_flat_supply_price(
    category: str, network: str | None, expected: bool
) -> None:
    assert has_network_hours({"category": category, "network_category": network}) is expected


async def test_planned_run_waits_for_the_networks_cheap_hours(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    await hass.config.async_set_time_zone("UTC")
    freezer.move_to("2026-08-28T18:30:00+00:00")
    start = datetime(2026, 8, 28, tzinfo=timezone.utc)
    client = _client(_details("time_of_use"), _hourly(start), OFFER)
    flow, coordinator = _patched(client)
    with flow, coordinator:
        result = await _add(hass, client)
        assert result["step_id"] == "strategy"
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"strategy": "cheapest_percent"}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"strategy_value": 25}
        )
        await hass.async_block_till_done()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_MODE] == MODE_DYNAMIC
    # 18:30 is the dearest part of the day; the cheap six hours start at midnight.
    assert selectra_state(hass, "planned_run").state == "off"
    assert selectra_state(hass, "today_lowest_price").state == "1.0"
    assert selectra_state(hass, "next_planned_run").state == "2026-08-29T00:00:00+00:00"
    # This price never follows the market below zero.
    assert selectra_state(hass, "negative_price") is None
    assert selectra_state(hass, "today_negative_hours") is None


async def test_a_flat_price_on_a_flat_network_still_needs_no_strategy(hass: HomeAssistant) -> None:
    start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    client = _client(_details("flat_rate"), _hourly(start), OFFER)
    flow, coordinator = _patched(client)
    with flow, coordinator:
        result = await _add(hass, client)
        await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_MODE] == MODE_FLAT


# --- Details once a day -------------------------------------------------------


async def test_details_are_read_again_each_day_while_running(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Also when the prices hold for a month, and a failure leaves them alone."""
    freezer.move_to("2026-08-28T10:00:00+00:00")
    start = datetime(2026, 8, 28, tzinfo=timezone.utc)
    prices = _hourly(start, hours=24 * 30)
    client = _client(_details("flat_rate"), prices, OFFER)
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            CONF_TOKEN: "token",
            CONF_QUALIFICATION_INPUTS: OFFER,
            CONF_MODE: MODE_FLAT,
            CONF_CATEGORY: "flat_rate",
        },
    )
    entry.add_to_hass(hass)

    async def move_to(when: str) -> None:
        freezer.move_to(when)
        async_fire_time_changed(hass)
        await hass.async_block_till_done(wait_background_tasks=True)

    def checked() -> str:
        return selectra_state(hass, "current_price").attributes["prices_last_checked"]

    with _patched(client)[1]:
        await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        assert client.get_details.await_count == 1
        assert checked() == "2026-08-28"

        client.get_details.return_value = _details("flat_rate", "2026-08-29")
        await move_to("2026-08-29T10:01:00+00:00")
        assert client.get_details.await_count == 2
        assert checked() == "2026-08-29"

        client.get_details.side_effect = SelectraApiError("down")
        await move_to("2026-08-30T10:03:00+00:00")
        assert client.get_details.await_count == 3
        assert checked() == "2026-08-29"
        assert selectra_state(hass, "current_price").state == "2.0"

    # The month's prices were asked for once.
    assert client.get_prices.await_count == 1


# --- Languages ----------------------------------------------------------------


def test_a_name_without_our_language_is_read_in_english() -> None:
    name = {"ar": "عرض", "en": "Offer", "fr": "Offre"}
    assert resolve_localized_name(name, "fr") == "Offre"
    assert resolve_localized_name(name, "is") == "Offer"
    assert resolve_localized_name({"fr": "", "en": "Offer"}, "fr") == "Offer"
    assert resolve_localized_name({"fr": "Offre"}, "is") == "Offre"
    assert resolve_localized_name({}, "is") == ""


def _leaves(node: Any, path: tuple[str, ...] = ()) -> dict[tuple[str, ...], str]:
    if isinstance(node, dict):
        return {k: v for key, child in node.items() for k, v in _leaves(child, (*path, key)).items()}
    return {path: node}


@pytest.mark.parametrize("language", ["cs", "fi", "hu", "nb", "sv"])
def test_new_languages_hold_every_text(language: str) -> None:
    english = _leaves(json.loads((TRANSLATIONS / "en.json").read_text(encoding="utf-8")))
    texts = _leaves(json.loads((TRANSLATIONS / f"{language}.json").read_text(encoding="utf-8")))
    assert texts.keys() == english.keys()
    assert all(texts.values())
    card = (TRANSLATIONS.parent / "frontend" / "selectra-card.js").read_text(encoding="utf-8")
    assert card.count(f"\n  {language}: {{ ") == 2
