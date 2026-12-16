"""Peak days: Tempo colours, EJP days and a utility's critical peak events.

What has to keep holding:

 - only an offer whose calendar is published gets the sensors; one its
   utility tells enrolled customers only (`critical_peak`) gets none;
 - every contract of a Home Assistant shares one call, as the answer is the
   same for all;
 - Critical Peak Now is on during an event, and only calendars with event
   hours get it;
 - a call is made only when an answer can have changed;
 - a newly announced day makes the contract fetch its prices again.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any
from unittest.mock import AsyncMock, patch
from zoneinfo import ZoneInfo

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.selectra.const import (
    CONF_CATEGORY,
    CONF_MODE,
    CONF_QUALIFICATION_INPUTS,
    CONF_TOKEN,
    DOMAIN,
    MODE_FLAT,
)
from custom_components.selectra.peak import DATA_KEY, PeakDays, follows_calendar

LA = ZoneInfo("America/Los_Angeles")


def _details(service: str | None) -> dict[str, Any]:
    details: dict[str, Any] = {
        "category": "demand_response",
        "offer": {"name": {"en": "SmartRate"}, "provider_name": "PG&E"},
        "option": {"name": "E-1"},
        "features": [],
    }
    if service:
        details["demand_response"] = {"service": service, "today": {}, "tomorrow": {}}
    return details


def _us_answer(today_events: list[dict], tomorrow_status: str | None) -> dict[str, Any]:
    local = dt_util.now().astimezone(LA).date()
    return {
        "countries": {
            "fr": {
                "timezone": "Europe/Paris",
                "today": "2026-01-14",
                "tomorrow": "2026-01-15",
                "services": {"tempo": {"today": "white", "tomorrow": None, "next_update_at": None}},
            },
            "us": {
                "services": {
                    "pge_smartrate": {
                        "timezone": "America/Los_Angeles",
                        "today": {
                            "date": local.isoformat(),
                            "status": "event" if today_events else "no_event",
                            "events": today_events,
                        },
                        "tomorrow": {
                            "date": (local + timedelta(days=1)).isoformat(),
                            "status": tomorrow_status,
                            "events": [{"start": "16:00", "end": "21:00", "level": None}] if tomorrow_status == "event" else [],
                        },
                    }
                }
            },
        }
    }


def _fr_answer(today: str, tomorrow: str | None) -> dict[str, Any]:
    paris = dt_util.now().astimezone(ZoneInfo("Europe/Paris")).date()
    return {
        "countries": {
            "fr": {
                "timezone": "Europe/Paris",
                "today": paris.isoformat(),
                "tomorrow": (paris + timedelta(days=1)).isoformat(),
                "services": {"tempo": {"today": today, "tomorrow": tomorrow, "next_update_at": None}},
            }
        }
    }


def _entry(
    hass: HomeAssistant, title: str, inputs: dict[str, Any] | None = None
) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        title=title,
        data={
            CONF_TOKEN: "token",
            CONF_QUALIFICATION_INPUTS: inputs or {"country_code": "us", "offer_id": len(title)},
            CONF_MODE: MODE_FLAT,
            CONF_CATEGORY: "demand_response",
        },
    )
    entry.add_to_hass(hass)
    return entry


def _client(details: dict[str, Any], prices: dict[str, Any], answer: dict[str, Any]) -> AsyncMock:
    client = AsyncMock()
    client.get_details = AsyncMock(return_value=details)
    client.get_prices = AsyncMock(return_value=prices)
    client.get_demand_response = AsyncMock(return_value=answer)
    return client


async def _setup(hass: HomeAssistant, client: AsyncMock) -> None:
    with (
        patch("custom_components.selectra.coordinator.SelectraApiClient", return_value=client),
        patch("custom_components.selectra.peak.SelectraApiClient", return_value=client),
    ):
        for entry in hass.config_entries.async_entries(DOMAIN):
            # Setting up the first loads the integration, and with it the rest.
            if entry.state is ConfigEntryState.NOT_LOADED:
                await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()


def _state(hass: HomeAssistant, entry: MockConfigEntry, key: str, domain: str = "sensor"):
    entity_id = er.async_get(hass).async_get_entity_id(domain, DOMAIN, f"{entry.entry_id}_{key}")
    return hass.states.get(entity_id) if entity_id else None


def test_an_offer_follows_only_a_published_calendar() -> None:
    assert follows_calendar(_details("pge_smartrate")) == "pge_smartrate"
    assert follows_calendar(_details("tempo")) == "tempo"
    assert follows_calendar(_details("critical_peak")) is None
    assert follows_calendar(_details(None)) is None


def test_a_french_option_names_its_calendar_when_details_do_not() -> None:
    # France answers /details in its legacy shape, without the block.
    tarif_bleu = {"country_code": "fr", "offer_id": 166660, "option_id": 3}
    assert follows_calendar(_details(None), tarif_bleu) == "tempo"
    assert follows_calendar(_details(None), {**tarif_bleu, "option_id": "830"}) == "octotempo"
    # Base, an unknown option, or another country: no calendar.
    assert follows_calendar(_details(None), {**tarif_bleu, "option_id": 1}) is None
    assert follows_calendar(_details(None), {**tarif_bleu, "country_code": "be"}) is None
    # A block, even one naming no published calendar, is the answer.
    assert follows_calendar(_details("critical_peak"), tarif_bleu) is None


async def test_contracts_share_one_call_and_read_their_days(
    hass: HomeAssistant, prices_without_feed_in: dict[str, Any]
) -> None:
    first, second = _entry(hass, "PG&E one"), _entry(hass, "PG&E two")
    client = _client(_details("pge_smartrate"), prices_without_feed_in, _us_answer([], "event"))

    await _setup(hass, client)

    client.get_demand_response.assert_awaited_once()
    for entry in (first, second):
        assert _state(hass, entry, "peak_day_today").state == "no_event"
        tomorrow = _state(hass, entry, "peak_day_tomorrow")
        assert tomorrow.state == "event"
        assert tomorrow.attributes["events"] == [{"start": "16:00", "end": "21:00", "level": None}]
        assert _state(hass, entry, "critical_peak_now", "binary_sensor").state == "off"


async def test_critical_peak_now_is_on_during_an_event(
    hass: HomeAssistant, prices_without_feed_in: dict[str, Any]
) -> None:
    entry = _entry(hass, "PG&E")
    local = dt_util.now().astimezone(LA)
    event = {
        "start": (local - timedelta(minutes=30)).strftime("%H:%M") if local.hour else "00:00",
        "end": "24:00",
        "level": None,
    }
    await _setup(hass, _client(_details("pge_smartrate"), prices_without_feed_in, _us_answer([event], "no_event")))

    now = _state(hass, entry, "critical_peak_now", "binary_sensor")
    assert now.state == "on"
    assert "end" in now.attributes
    assert _state(hass, entry, "peak_day_today").state == "event"


async def test_tempo_gets_its_colours_and_no_event_hours(
    hass: HomeAssistant, prices_without_feed_in: dict[str, Any]
) -> None:
    entry = _entry(hass, "EDF Tempo")
    await _setup(hass, _client(_details("tempo"), prices_without_feed_in, _fr_answer("red", None)))

    assert _state(hass, entry, "peak_day_today").state == "red"
    # Not announced yet: unknown, not "no event".
    assert _state(hass, entry, "peak_day_tomorrow").state == "unknown"
    assert _state(hass, entry, "critical_peak_now", "binary_sensor") is None


async def test_tarif_bleu_tempo_gets_its_colours_from_the_legacy_details(
    hass: HomeAssistant, prices_without_feed_in: dict[str, Any]
) -> None:
    entry = _entry(hass, "Tarif Bleu", {"country_code": "fr", "offer_id": 166660, "option_id": 3})
    await _setup(hass, _client(_details(None), prices_without_feed_in, _fr_answer("white", "white")))

    assert _state(hass, entry, "peak_day_today").state == "white"
    assert _state(hass, entry, "peak_day_tomorrow").state == "white"


async def test_an_unpublished_calendar_gets_no_sensors_and_no_call(
    hass: HomeAssistant, prices_without_feed_in: dict[str, Any]
) -> None:
    entry = _entry(hass, "Duke")
    client = _client(_details("critical_peak"), prices_without_feed_in, _us_answer([], "event"))

    await _setup(hass, client)

    client.get_demand_response.assert_not_awaited()
    assert _state(hass, entry, "peak_day_today") is None
    assert _state(hass, entry, "critical_peak_now", "binary_sensor") is None


async def test_a_call_is_made_only_when_the_answer_can_have_changed(hass: HomeAssistant) -> None:
    peak = PeakDays(hass)
    peak._followers = {"a": ("token", "pge_smartrate", AsyncMock())}
    morning = datetime(2026, 7, 9, 10, 0, tzinfo=LA)

    with patch("custom_components.selectra.peak.dt_util.now", return_value=morning):
        peak.data = {}
        # Nothing held yet: ask now.
        assert peak._next_call(morning) == morning

        peak._last_call = morning
        peak.data = {
            "pge_smartrate": {
                "timezone": "America/Los_Angeles",
                "days": {"2026-07-09": {"status": "no_event", "events": []}, "2026-07-10": {"status": None, "events": []}},
                "next_update_at": None,
                "events": True,
            }
        }
        # Tomorrow not announced: ask once the afternoon notice can be out.
        assert peak._next_call(morning) == datetime(2026, 7, 9, 15, 0, tzinfo=LA)

        late = datetime(2026, 7, 9, 22, 30, tzinfo=LA)
        assert peak._next_call(late) is None

        # Tomorrow announced: nothing to ask until it is today.
        peak.data["pge_smartrate"]["days"]["2026-07-10"]["status"] = "event"
        assert peak._next_call(morning) is None


async def test_a_newly_announced_day_fetches_the_prices_again(
    hass: HomeAssistant, prices_without_feed_in: dict[str, Any]
) -> None:
    _entry(hass, "PG&E")
    client = _client(_details("pge_smartrate"), prices_without_feed_in, _us_answer([], None))
    await _setup(hass, client)
    priced = client.get_prices.await_count

    client.get_demand_response = AsyncMock(return_value=_us_answer([], "event"))
    with patch("custom_components.selectra.peak.SelectraApiClient", return_value=client):
        await hass.data[DATA_KEY].async_refresh()
        await hass.async_block_till_done()

    assert client.get_prices.await_count == priced + 1


async def test_the_last_contract_out_stops_following(
    hass: HomeAssistant, prices_without_feed_in: dict[str, Any]
) -> None:
    entry = _entry(hass, "PG&E")
    await _setup(hass, _client(_details("pge_smartrate"), prices_without_feed_in, _us_answer([], "event")))
    assert DATA_KEY in hass.data

    await hass.config_entries.async_unload(entry.entry_id)

    assert DATA_KEY not in hass.data
