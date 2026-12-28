"""Timeouts, the days the clock changes, and moving an entry to another contract."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch
from zoneinfo import ZoneInfo

from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.selectra.api import SelectraApiClient, SelectraApiError
from custom_components.selectra.config_flow import _async_strategy_value_form, _clean_question_label
from custom_components.selectra.const import DOMAIN, contract_unique_id
from custom_components.selectra.coordinator import (
    SelectraCoordinator,
    _day_summary,
    _get_day_periods,
    _is_in_active_periods,
)
from custom_components.selectra.peak import PeakDays

PARIS = ZoneInfo("Europe/Paris")
CLIENT = "custom_components.selectra.api.SelectraApiClient"
A = {"country_code": "nl", "provider_id": 1, "offer_id": 1, "option_id": 1}
B = {"country_code": "nl", "provider_id": 2, "offer_id": 2, "option_id": 2}
UID_A, UID_B = contract_unique_id(A), contract_unique_id(B)


# --- Timeouts ---------------------------------------------------------------


@pytest.mark.parametrize("error", [TimeoutError(), ValueError("not JSON")])
async def test_a_failed_request_is_an_api_error(error: Exception) -> None:
    session = MagicMock()
    session.request.return_value.__aenter__ = AsyncMock(side_effect=error)
    with pytest.raises(SelectraApiError, match="API request failed: .+"):
        await SelectraApiClient("token", session).get_demand_response()


@pytest.fixture
def timing_out():
    """Every request of the integration times out."""
    session = MagicMock()
    session.request.return_value.__aenter__ = AsyncMock(side_effect=TimeoutError())
    with (
        patch("custom_components.selectra.config_flow.async_get_clientsession", return_value=session),
        patch("custom_components.selectra.peak.async_get_clientsession", return_value=session),
    ):
        yield


async def test_peak_days_keep_asking_after_timeouts(hass: HomeAssistant, timing_out) -> None:
    peak_days = PeakDays.of(hass)
    await peak_days.async_follow("entry", "token", "tempo", AsyncMock())
    for _ in range(3):
        await peak_days.async_refresh()
        assert peak_days._timer is not None
    peak_days.async_unfollow("entry")


async def test_setup_says_it_cannot_connect_on_a_timeout(hass: HomeAssistant, timing_out) -> None:
    flow = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    result = await hass.config_entries.flow.async_configure(flow["flow_id"], {"token": "token"})
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}


# --- The days the clock changes ---------------------------------------------


def _hours(day: datetime, prices: dict[int, float] | None = None) -> list[dict[str, Any]]:
    """The real hours of a local day, 23, 24 or 25; dear unless `prices` says so."""
    start = day.astimezone(dt_util.UTC)
    end = (day + timedelta(days=1)).astimezone(dt_util.UTC)
    count = int((end - start).total_seconds() // 3600)
    return [
        {
            "name": str(i),
            "price": (prices or {}).get(i, 1.0 + i / 100),
            "start": start + timedelta(hours=i),
            "end": start + timedelta(hours=i + 1),
        }
        for i in range(count)
    ]


SPRING = datetime(2027, 3, 28, tzinfo=PARIS)
AUTUMN = datetime(2027, 10, 31, tzinfo=PARIS)
ORDINARY = datetime(2027, 6, 1, tzinfo=PARIS)


@pytest.mark.parametrize(("day", "count"), [(SPRING, 23), (AUTUMN, 25), (ORDINARY, 24)])
def test_every_hour_counts_once(day: datetime, count: int) -> None:
    hours = _hours(day)
    periods = _get_day_periods(hours, day.replace(hour=12), PARIS)
    assert len(periods) == count
    assert {p["end"] - p["start"] for p in periods} == {timedelta(hours=1)}
    for hour in hours:
        now = (hour["start"] + timedelta(minutes=30)).astimezone(PARIS)
        assert [p["name"] for p in periods if _is_in_active_periods(now, [p])] == [hour["name"]]


def _plan(strategy: str, value: int, periods: list[dict[str, Any]]) -> list[int]:
    coordinator = MagicMock()
    settings = {"strategy": strategy, "strategy_value": value}
    coordinator._setting = lambda key, default=None: settings.get(key, default)
    return sorted(int(p["name"]) for p in SelectraCoordinator._plan_day(coordinator, periods))


@pytest.mark.parametrize("day", [SPRING, AUTUMN, ORDINARY])
async def test_planned_run_picks_as_many_hours_as_asked(hass: HomeAssistant, day: datetime) -> None:
    await hass.config.async_set_time_zone("Europe/Paris")
    # Cheap around the clock change: hours 1 to 3 of the day.
    periods = _get_day_periods(_hours(day, {1: 0.1, 2: 0.1, 3: 0.1}), day.replace(hour=12), PARIS)
    assert _plan("cheapest_consecutive", 3, periods) == [1, 2, 3]
    assert _plan("cheapest_percent", 12, periods) == [1, 2, 3]
    assert len(_plan("cheapest_percent", 100, periods)) == len(periods)


async def test_day_summary_windows_stay_in_local_time(hass: HomeAssistant) -> None:
    await hass.config.async_set_time_zone("Europe/Paris")
    summary = _day_summary(_hours(ORDINARY, {13: 0.1, 14: 0.1}), ORDINARY)
    assert [(a.isoformat(), b.isoformat()) for a, b in summary.lowest_windows] == [
        ("2027-06-01T13:00:00+02:00", "2027-06-01T15:00:00+02:00")
    ]


# --- Texts ------------------------------------------------------------------


@pytest.mark.parametrize(
    ("language", "percent", "hours"),
    [
        ("de", "Prozentsatz des Tages", "Anzahl der günstigsten"),
        ("nl", "Percentage van de dag", "Aantal goedkoopste"),
        ("en", "Percentage of the day", "Number of consecutive"),
        # Not one of ours: English.
        ("fi", "Percentage of the day", "Number of consecutive"),
    ],
)
async def test_the_strategy_is_explained_in_the_users_language(
    hass: HomeAssistant, language: str, percent: str, hours: str
) -> None:
    hass.config.language = language
    for strategy, text in (("cheapest_percent", percent), ("cheapest_consecutive", hours)):
        _, placeholders = await _async_strategy_value_form(hass, strategy)
        assert placeholders["value_description"].startswith(text)


def test_the_apis_example_is_shown_as_it_is() -> None:
    assert _clean_question_label({"label": "Postcode", "placeholder": "bijv. 1011 AB"}) == (
        "Postcode (bijv. 1011 AB)"
    )


# --- Another contract -------------------------------------------------------


def _entry(hass: HomeAssistant, inputs: dict[str, Any], unique_id: str) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id=unique_id,
        data={"token": "token", "mode": "flat", "qualification_inputs": inputs},
    )
    entry.add_to_hass(hass)
    return entry


@pytest.fixture
def choose():
    """The answers the API settles on; no entry is really loaded."""
    chosen: dict[str, Any] = {}

    async def qualify(self, inputs, lang=None):
        return {"done": True, "inputs": dict(chosen), "questions": []}

    details = {"category": "flat_rate", "offer": {"name": "Offer", "provider_name": "P"}}
    with (
        patch(f"{CLIENT}.qualify", qualify),
        patch(f"{CLIENT}.get_details", AsyncMock(return_value=details)),
        patch("custom_components.selectra.async_setup_entry", return_value=True),
        patch("custom_components.selectra.async_unload_entry", return_value=True),
    ):
        yield chosen


async def _reconfigure(hass: HomeAssistant, entry: MockConfigEntry) -> str:
    flow = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": "reconfigure", "entry_id": entry.entry_id}
    )
    result = await hass.config_entries.flow.async_configure(
        flow["flow_id"], {"next_step_id": "start_over"}
    )
    await hass.async_block_till_done()
    return result["reason"]


async def _add(hass: HomeAssistant) -> FlowResultType:
    flow = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    result = await hass.config_entries.flow.async_configure(flow["flow_id"], {"token": "token"})
    await hass.async_block_till_done()
    return result["type"]


async def test_a_switched_entry_is_known_by_its_new_contract(hass: HomeAssistant, choose) -> None:
    entry = _entry(hass, A, UID_A)
    choose.update(B)
    assert await _reconfigure(hass, entry) == "reconfigure_successful"
    assert entry.unique_id == UID_B
    # The new contract is set up once, the old one can be added again.
    assert await _add(hass) is FlowResultType.ABORT
    choose.update(A)
    assert await _add(hass) is FlowResultType.CREATE_ENTRY


async def test_switching_to_a_contract_set_up_elsewhere_is_refused(hass: HomeAssistant, choose) -> None:
    entry = _entry(hass, A, UID_A)
    _entry(hass, B, UID_B)
    choose.update(B)
    assert await _reconfigure(hass, entry) == "already_configured"
    assert entry.data["qualification_inputs"] == A


async def test_a_contract_already_set_up_twice_can_still_change_its_answers(
    hass: HomeAssistant, choose
) -> None:
    double = _entry(hass, B, UID_A)
    _entry(hass, B, UID_B)
    choose.update({**B, "feed_in": "no"})
    assert await _reconfigure(hass, double) == "reconfigure_successful"
    assert double.data["qualification_inputs"]["feed_in"] == "no"
    assert double.unique_id == UID_A


async def test_an_entry_switched_before_this_version_is_put_right(hass: HomeAssistant) -> None:
    stale = _entry(hass, B, UID_A)
    # Set-up fails here (no answer from the API), but the ID is put right first.
    with patch(f"{CLIENT}.get_details", AsyncMock(side_effect=SelectraApiError("down"))):
        await hass.config_entries.async_setup(stale.entry_id)
        await hass.async_block_till_done()
    assert stale.unique_id == UID_B
