"""Day summary and next planned run sensors, from a real config entry setup.

They are made from the prices the integration already holds, so none of
them may cost an API call; and a flat offer gets none of them.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any
from unittest.mock import AsyncMock, patch
from zoneinfo import ZoneInfo

from homeassistant.const import STATE_OFF, STATE_ON, STATE_UNKNOWN
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)

from tests.helpers import selectra_state
from custom_components.selectra.const import (
    CONF_CATEGORY,
    CONF_MODE,
    CONF_QUALIFICATION_INPUTS,
    CONF_RUN_WHEN_NEGATIVE,
    CONF_SELECTED_PERIODS,
    CONF_STRATEGY,
    CONF_STRATEGY_VALUE,
    CONF_TOKEN,
    DOMAIN,
    MODE_CLASSIC,
    MODE_DYNAMIC,
    MODE_FLAT,
    STRATEGY_CHEAPEST_CONSECUTIVE,
)
from custom_components.selectra.coordinator import _day_summary, _find_next_run

PARIS = ZoneInfo("Europe/Paris")
TOU_DETAILS = {
    "category": "time_of_use",
    "offer": {"name": {"en": "Heures Creuses"}, "provider_name": "Fixture Energy"},
    "option": {"name": "HP/HC"},
    "features": [
        {"key": "hc", "name": "Heures creuses"},
        {"key": "hp", "name": "Heures pleines"},
    ],
}
DYNAMIC_DETAILS = {
    "category": "dynamic",
    "offer": {"name": {"en": "Spot"}, "provider_name": "Fixture Energy"},
    "option": {"name": "Hourly"},
    "features": [],
}
SUMMARY_SENSORS = [
    f"{day}_{kind}_price"
    for day in ("today", "tomorrow")
    for kind in ("lowest", "highest", "average")
]
HOURS_SENSORS = [
    f"{day}_{kind}_hours"
    for day in ("today", "tomorrow")
    for kind in ("cheapest", "most_expensive")
]
NEXT_RUN = "next_planned_run"


def _tou_days(first_day: datetime, peaks: list[float]) -> list[dict[str, Any]]:
    """Off-peak 22:00-6:00 at 0.10, across midnight as the API sends it, and
    peak 6:00-22:00 at the given price, one per day."""
    at = lambda day, hour: (first_day + timedelta(days=day, hours=hour)).isoformat()  # noqa: E731
    hc = {"name": "Heures creuses", "key": "hc", "price": 0.10}
    periods = [{**hc, "start": at(0, 0), "end": at(0, 6)}]
    for day, peak in enumerate(peaks):
        periods.append(
            {"name": "Heures pleines", "key": "hp", "price": peak, "start": at(day, 6), "end": at(day, 22)}
        )
        last = day == len(peaks) - 1
        periods.append({**hc, "start": at(day, 22), "end": at(day, 24 if last else 30)})
    return periods


def _hourly(day: datetime, prices: list[float]) -> list[dict[str, Any]]:
    return [
        {
            "name": "spot",
            "price": price,
            "start": (day + timedelta(hours=h)).isoformat(),
            "end": (day + timedelta(hours=h + 1)).isoformat(),
        }
        for h, price in enumerate(prices)
    ]


async def _setup(
    hass: HomeAssistant,
    data: dict[str, Any],
    details: dict[str, Any],
    prices: list[dict[str, Any]],
) -> AsyncMock:
    await hass.config.async_set_time_zone("Europe/Paris")
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Fixture Energy",
        data={
            CONF_TOKEN: "fixture-token",
            CONF_QUALIFICATION_INPUTS: {"country_code": "fr"},
            **data,
        },
    )
    entry.add_to_hass(hass)

    client = AsyncMock()
    client.get_details = AsyncMock(return_value=details)
    client.get_prices = AsyncMock(
        return_value={
            "currency": "EUR",
            "next_update": (dt_util.now() + timedelta(days=5)).isoformat(),
            "prices": prices,
        }
    )
    with patch(
        "custom_components.selectra.coordinator.SelectraApiClient",
        return_value=client,
    ):
        await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    return client


async def test_time_of_use_day_summary_and_next_run(
    hass: HomeAssistant, freezer
) -> None:
    """The average is weighted by time; the next run is tonight's off-peak."""
    freezer.move_to(datetime(2026, 12, 16, 10, 0, tzinfo=PARIS))
    today = datetime(2026, 12, 16, tzinfo=PARIS)
    await _setup(
        hass,
        {CONF_MODE: MODE_CLASSIC, CONF_CATEGORY: "time_of_use", CONF_SELECTED_PERIODS: ["hc"]},
        TOU_DETAILS,
        _tou_days(today, [0.20, 0.30]),
    )

    lowest = selectra_state(hass, "today_lowest_price")
    assert float(lowest.state) == 0.10
    assert lowest.attributes["unit_of_measurement"] == "EUR/kWh"
    assert float(selectra_state(hass, "today_highest_price").state) == 0.20
    # 8 off-peak hours at 0.10 and 16 peak hours at 0.20, not (0.10 + 0.20) / 2.
    assert float(selectra_state(hass, "today_average_price").state) == 0.166667
    assert float(selectra_state(hass, "tomorrow_highest_price").state) == 0.30
    assert float(selectra_state(hass, "tomorrow_average_price").state) == 0.233333

    next_run = selectra_state(hass, NEXT_RUN)
    assert dt_util.parse_datetime(next_run.state) == today + timedelta(hours=22)

    # Off-peak twice: from midnight, and again from 22:00 to midnight.
    cheapest = selectra_state(hass, "today_cheapest_hours")
    assert cheapest.state == "00:00–06:00, 22:00–24:00"
    assert cheapest.attributes["windows"] == [
        {"start": today.isoformat(), "end": (today + timedelta(hours=6)).isoformat()},
        {
            "start": (today + timedelta(hours=22)).isoformat(),
            "end": (today + timedelta(days=1)).isoformat(),
        },
    ]
    assert selectra_state(hass, "today_most_expensive_hours").state == "06:00–22:00"
    assert selectra_state(hass, "tomorrow_most_expensive_hours").state == "06:00–22:00"


async def test_today_moves_on_at_midnight(hass: HomeAssistant, freezer) -> None:
    """Midnight falls inside the off-peak period, yet today still moves on."""
    freezer.move_to(datetime(2026, 12, 16, 23, 0, tzinfo=PARIS))
    today = datetime(2026, 12, 16, tzinfo=PARIS)
    client = await _setup(
        hass,
        {CONF_MODE: MODE_CLASSIC, CONF_CATEGORY: "time_of_use", CONF_SELECTED_PERIODS: ["hc"]},
        TOU_DETAILS,
        _tou_days(today, [0.20, 0.30]),
    )
    assert float(selectra_state(hass, "today_highest_price").state) == 0.20

    freezer.move_to(datetime(2026, 12, 17, 0, 0, 1, tzinfo=PARIS))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()

    assert float(selectra_state(hass, "today_highest_price").state) == 0.30
    # Nothing priced the day after: unknown, not the lowest of a few hours.
    assert selectra_state(hass, "tomorrow_highest_price").state == STATE_UNKNOWN
    assert client.get_prices.await_count == 1


async def test_dynamic_tomorrow_waits_for_day_ahead_prices(
    hass: HomeAssistant, freezer
) -> None:
    """Before the day-ahead prices are out, tomorrow is unknown."""
    freezer.move_to(datetime(2026, 12, 16, 10, 0, tzinfo=PARIS))
    today = datetime(2026, 12, 16, tzinfo=PARIS)
    await _setup(
        hass,
        {
            CONF_MODE: MODE_DYNAMIC,
            CONF_CATEGORY: "dynamic",
            CONF_STRATEGY: STRATEGY_CHEAPEST_CONSECUTIVE,
            CONF_STRATEGY_VALUE: 2,
        },
        DYNAMIC_DETAILS,
        _hourly(today, [0.2] * 13 + [0.05, 0.04] + [0.2] * 9),
    )

    assert float(selectra_state(hass, "today_lowest_price").state) == 0.04
    assert selectra_state(hass, "today_cheapest_hours").state == "14:00–15:00"
    for day_ahead in [*SUMMARY_SENSORS[3:], "tomorrow_cheapest_hours"]:
        assert selectra_state(hass, day_ahead).state == STATE_UNKNOWN
    next_run = selectra_state(hass, NEXT_RUN)
    assert dt_util.parse_datetime(next_run.state) == today + timedelta(hours=13)


async def test_dynamic_next_run_is_tomorrows_once_today_is_done(
    hass: HomeAssistant, freezer
) -> None:
    """After today's cheapest hours, the next run comes from tomorrow's prices."""
    freezer.move_to(datetime(2026, 12, 16, 20, 0, tzinfo=PARIS))
    today = datetime(2026, 12, 16, tzinfo=PARIS)
    tomorrow = datetime(2026, 12, 17, tzinfo=PARIS)
    await _setup(
        hass,
        {
            CONF_MODE: MODE_DYNAMIC,
            CONF_CATEGORY: "dynamic",
            CONF_STRATEGY: STRATEGY_CHEAPEST_CONSECUTIVE,
            CONF_STRATEGY_VALUE: 2,
        },
        DYNAMIC_DETAILS,
        _hourly(today, [0.2] * 13 + [0.05, 0.04] + [0.2] * 9)
        + _hourly(tomorrow, [0.2] * 3 + [0.01, 0.02] + [0.2] * 19),
    )

    assert float(selectra_state(hass, "tomorrow_lowest_price").state) == 0.01
    next_run = selectra_state(hass, NEXT_RUN)
    assert dt_util.parse_datetime(next_run.state) == tomorrow + timedelta(hours=3)


async def test_flat_offer_gets_no_summary(
    hass: HomeAssistant,
    flat_details: dict[str, Any],
    prices_without_feed_in: dict[str, Any],
) -> None:
    await _setup(
        hass,
        {CONF_MODE: MODE_FLAT, CONF_CATEGORY: "flat_rate"},
        flat_details,
        prices_without_feed_in["prices"],
    )

    assert selectra_state(hass, "current_price") is not None
    for entity_id in [*SUMMARY_SENSORS, *HOURS_SENSORS, NEXT_RUN]:
        assert selectra_state(hass, entity_id) is None


def test_summary_counts_a_25_hour_day_in_full() -> None:
    """The night the clocks go back has 25 hours, all of them priced."""
    day = datetime(2026, 10, 25, tzinfo=PARIS)
    utc_start = day.astimezone(dt_util.UTC)
    prices = [
        {
            "name": "spot",
            "price": 0.1 if h < 24 else 0.6,
            "start": (utc_start + timedelta(hours=h)).astimezone(PARIS),
            "end": (utc_start + timedelta(hours=h + 1)).astimezone(PARIS),
        }
        for h in range(25)
    ]

    summary = _day_summary(prices, day)

    assert summary is not None
    assert summary.highest == 0.6
    assert summary.average == round((24 * 0.1 + 0.6) / 25, 6)


def test_summary_unknown_for_a_partly_priced_day() -> None:
    day = datetime(2026, 12, 17, tzinfo=PARIS)
    prices = [
        {
            "name": "spot",
            "price": 0.1,
            "start": day + timedelta(hours=h),
            "end": day + timedelta(hours=h + 1),
        }
        for h in range(12)
    ]

    assert _day_summary(prices, day) is None


def test_next_run_skips_the_run_going_on_now() -> None:
    """A run in progress is not the next one, even across two periods."""
    now = datetime(2026, 12, 16, 1, 0, tzinfo=PARIS)
    at = lambda hour: datetime(2026, 12, 16, tzinfo=PARIS) + timedelta(hours=hour)  # noqa: E731
    prices = [
        {"name": "a", "price": 0.1, "start": at(0), "end": at(2), "is_active": True},
        {"name": "b", "price": 0.1, "start": at(2), "end": at(4), "is_active": True},
        {"name": "c", "price": 0.2, "start": at(4), "end": at(20), "is_active": False},
        {"name": "d", "price": 0.1, "start": at(20), "end": at(24), "is_active": True},
    ]

    assert _find_next_run(prices, now, True) == at(20)


async def test_day_sensors_keep_no_long_term_statistics(
    hass: HomeAssistant, freezer
) -> None:
    """A once-a-day value gets no five-minute statistics; Current Price keeps them."""
    freezer.move_to(datetime(2026, 12, 16, 10, 0, tzinfo=PARIS))
    await _setup(
        hass,
        {CONF_MODE: MODE_CLASSIC, CONF_CATEGORY: "time_of_use", CONF_SELECTED_PERIODS: ["hc"]},
        TOU_DETAILS,
        _tou_days(datetime(2026, 12, 16, tzinfo=PARIS), [0.20, 0.30]),
    )

    for key in SUMMARY_SENSORS:
        assert "state_class" not in selectra_state(hass, key).attributes
    assert selectra_state(hass, "current_price").attributes["state_class"] == "measurement"


def test_back_to_back_hours_at_the_same_price_are_one_window() -> None:
    day = datetime(2026, 12, 16, tzinfo=PARIS)
    prices = [
        {
            "name": "spot",
            "price": 0.04 if h in (3, 4, 20) else 0.2,
            "start": day + timedelta(hours=h),
            "end": day + timedelta(hours=h + 1),
        }
        for h in range(24)
    ]

    summary = _day_summary(prices, day)

    assert summary.lowest_windows == [
        (day + timedelta(hours=3), day + timedelta(hours=5)),
        (day + timedelta(hours=20), day + timedelta(hours=21)),
    ]



# A sunny Sunday: 10:00 to 16:00 below zero, deepest from 13:00 to 15:00.
NEGATIVE_DAY = [0.2] * 10 + [-0.02, -0.02, -0.02, -0.05, -0.05, -0.02] + [0.2] * 8


async def _negative_day(hass: HomeAssistant, freezer, **settings: Any) -> None:
    freezer.move_to(datetime(2026, 12, 20, 11, 0, tzinfo=PARIS))
    await _setup(
        hass,
        {
            CONF_MODE: MODE_DYNAMIC,
            CONF_CATEGORY: "dynamic",
            CONF_STRATEGY: STRATEGY_CHEAPEST_CONSECUTIVE,
            CONF_STRATEGY_VALUE: 2,
            **settings,
        },
        DYNAMIC_DETAILS,
        _hourly(datetime(2026, 12, 20, tzinfo=PARIS), NEGATIVE_DAY),
    )


async def test_negative_hours_are_counted_and_signalled(
    hass: HomeAssistant, freezer
) -> None:
    await _negative_day(hass, freezer)

    assert selectra_state(hass, "negative_price").state == STATE_ON
    negative = selectra_state(hass, "today_negative_hours")
    assert float(negative.state) == 6
    assert negative.attributes["unit_of_measurement"] == "h"
    assert negative.attributes["windows"] == [
        {
            "start": datetime(2026, 12, 20, 10, 0, tzinfo=PARIS).isoformat(),
            "end": datetime(2026, 12, 20, 16, 0, tzinfo=PARIS).isoformat(),
        }
    ]
    assert selectra_state(hass, "tomorrow_negative_hours").state == STATE_UNKNOWN
    assert float(selectra_state(hass, "today_lowest_price").state) == -0.05


async def test_planned_run_runs_in_every_negative_hour(
    hass: HomeAssistant, freezer
) -> None:
    """The strategy picks 13:00-15:00; at 11:00 power still earns money."""
    await _negative_day(hass, freezer)

    assert selectra_state(hass, "planned_run").state == STATE_ON


async def test_planned_run_can_keep_to_the_strategy_alone(
    hass: HomeAssistant, freezer
) -> None:
    await _negative_day(hass, freezer, **{CONF_RUN_WHEN_NEGATIVE: False})

    assert selectra_state(hass, "planned_run").state == STATE_OFF
    next_run = selectra_state(hass, NEXT_RUN)
    assert dt_util.parse_datetime(next_run.state) == datetime(
        2026, 12, 20, 13, 0, tzinfo=PARIS
    )


async def test_a_day_without_negative_prices_counts_zero(
    hass: HomeAssistant, freezer
) -> None:
    freezer.move_to(datetime(2026, 12, 16, 10, 0, tzinfo=PARIS))
    await _setup(
        hass,
        {
            CONF_MODE: MODE_DYNAMIC,
            CONF_CATEGORY: "dynamic",
            CONF_STRATEGY: STRATEGY_CHEAPEST_CONSECUTIVE,
            CONF_STRATEGY_VALUE: 2,
        },
        DYNAMIC_DETAILS,
        _hourly(datetime(2026, 12, 16, tzinfo=PARIS), [0.2] * 24),
    )

    assert float(selectra_state(hass, "today_negative_hours").state) == 0
    assert selectra_state(hass, "negative_price").state == STATE_OFF


async def test_time_of_use_has_no_negative_price_entities(
    hass: HomeAssistant, freezer
) -> None:
    freezer.move_to(datetime(2026, 12, 16, 10, 0, tzinfo=PARIS))
    await _setup(
        hass,
        {CONF_MODE: MODE_CLASSIC, CONF_CATEGORY: "time_of_use", CONF_SELECTED_PERIODS: ["hc"]},
        TOU_DETAILS,
        _tou_days(datetime(2026, 12, 16, tzinfo=PARIS), [0.20, 0.30]),
    )

    for key in ("negative_price", "today_negative_hours", "tomorrow_negative_hours"):
        assert selectra_state(hass, key) is None
