"""Price status, the offer's last-checked date, and the peak-day forecast.

What has to keep holding:

 - the Current Price sensor says whether its price is final or estimated,
   and when the offer's prices were last checked, in both /details shapes;
 - a day summary says whether the day holds estimated prices;
 - a Tempo or Octopus Tempo contract gets a forecast sensor for the days
   not announced yet, from the same call as its peak days; other calendars
   get none.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from custom_components.selectra.coordinator import _day_summary, _parse_price_periods
from tests.test_peak_days import _client, _details, _entry, _fr_answer, _setup, _state, _us_answer

PARIS = ZoneInfo("Europe/Paris")


def _with_status(prices: dict[str, Any], status: str) -> dict[str, Any]:
    return {**prices, "prices": [{**p, "price_status": status} for p in prices["prices"]]}


def _forecast_answer(today: str, tomorrow: str | None) -> dict[str, Any]:
    answer = _fr_answer(today, tomorrow)
    paris = dt_util.now().astimezone(PARIS).date()
    day = lambda n: (paris + timedelta(days=n)).isoformat()  # noqa: E731
    answer["countries"]["fr"]["services"]["tempo"]["forecast"] = {
        "updated_at": "2026-12-23T06:00:00+01:00",
        "days": [
            # Tomorrow: dropped once it is announced.
            {"day": day(1), "chances": {"blue": 0.1, "white": 0.3, "red": 0.6}, "most_likely": "red", "reliability": "forecast"},
            {"day": day(2), "chances": {"blue": 0.2, "white": 0.5, "red": 0.3}, "most_likely": "white", "reliability": "forecast"},
            {"day": day(5), "chances": {"blue": 0.7, "white": 0.2, "red": 0.1}, "most_likely": "blue", "reliability": "trend"},
        ],
    }
    answer["countries"]["fr"]["services"]["octotempo"] = {"today": today, "tomorrow": tomorrow, "next_update_at": None}
    return answer


async def test_current_price_says_whether_it_is_final_and_when_it_was_checked(
    hass: HomeAssistant, prices_without_feed_in: dict[str, Any]
) -> None:
    entry = _entry(hass, "EDF Tempo")
    details = {**_details("tempo"), "supply": {"last_checked_at": "2026-12-20"}}
    await _setup(hass, _client(details, _with_status(prices_without_feed_in, "estimated"), _fr_answer("blue", None)))

    price = _state(hass, entry, "current_price")
    assert price.attributes["price_status"] == "estimated"
    assert price.attributes["prices_last_checked"] == "2026-12-20"


async def test_the_legacy_details_give_the_last_checked_date_too(
    hass: HomeAssistant, prices_without_feed_in: dict[str, Any]
) -> None:
    entry = _entry(hass, "Tarif Bleu", {"country_code": "fr", "offer_id": 166660, "option_id": 3})
    details = {**_details(None), "last_checked_at": {"supply": "2026-12-18", "network": None, "country": None}}
    await _setup(hass, _client(details, prices_without_feed_in, _fr_answer("blue", None)))

    price = _state(hass, entry, "current_price")
    assert price.attributes["prices_last_checked"] == "2026-12-18"
    # An answer without the field adds no attribute rather than a guess.
    assert "price_status" not in price.attributes


def test_a_day_summary_says_whether_the_day_holds_estimates() -> None:
    day = datetime(2026, 12, 24, tzinfo=PARIS)
    slot = lambda h, status: {  # noqa: E731
        "name": "base", "price": 0.2, "price_status": status,
        "start": (day + timedelta(hours=h)).isoformat(), "end": (day + timedelta(hours=h + 12)).isoformat(),
    }

    assert _day_summary(_parse_price_periods([slot(0, "final"), slot(12, "final")]), day).estimated is False
    assert _day_summary(_parse_price_periods([slot(0, "final"), slot(12, "estimated")]), day).estimated is True


async def test_tempo_gets_a_forecast_of_the_days_not_announced_yet(
    hass: HomeAssistant, prices_without_feed_in: dict[str, Any]
) -> None:
    entry = _entry(hass, "EDF Tempo")
    client = _client(_details("tempo"), prices_without_feed_in, _forecast_answer("blue", "white"))
    await _setup(hass, client)

    # No call of its own: the same answer as the peak days.
    client.get_demand_response.assert_awaited_once()
    forecast = _state(hass, entry, "peak_day_forecast")
    # Tomorrow is announced (white), so the next day still to come leads.
    assert forecast.state == "white"
    assert forecast.attributes["chance_red"] == 0.3
    assert forecast.attributes["reliability"] == "forecast"
    assert [d["most_likely"] for d in forecast.attributes["days"]] == ["white", "blue"]
    assert forecast.attributes["updated_at"] == "2026-12-23T06:00:00+01:00"


async def test_before_tomorrow_is_announced_the_forecast_starts_with_tomorrow(
    hass: HomeAssistant, prices_without_feed_in: dict[str, Any]
) -> None:
    entry = _entry(hass, "EDF Tempo")
    await _setup(hass, _client(_details("tempo"), prices_without_feed_in, _forecast_answer("blue", None)))

    assert _state(hass, entry, "peak_day_forecast").state == "red"


async def test_octopus_tempo_reads_the_tempo_forecast(
    hass: HomeAssistant, prices_without_feed_in: dict[str, Any]
) -> None:
    entry = _entry(hass, "Octopus Tempo")
    await _setup(hass, _client(_details("octotempo"), prices_without_feed_in, _forecast_answer("blue", "white")))

    assert _state(hass, entry, "peak_day_forecast").state == "white"


async def test_other_calendars_get_no_forecast(
    hass: HomeAssistant, prices_without_feed_in: dict[str, Any]
) -> None:
    entry = _entry(hass, "PG&E")
    await _setup(hass, _client(_details("pge_smartrate"), prices_without_feed_in, _us_answer([], "event")))

    assert _state(hass, entry, "peak_day_forecast") is None


async def test_no_forecast_in_the_answer_leaves_the_sensor_unknown(
    hass: HomeAssistant, prices_without_feed_in: dict[str, Any]
) -> None:
    entry = _entry(hass, "EDF Tempo")
    await _setup(hass, _client(_details("tempo"), prices_without_feed_in, _fr_answer("blue", None)))

    assert _state(hass, entry, "peak_day_forecast").state == "unknown"
