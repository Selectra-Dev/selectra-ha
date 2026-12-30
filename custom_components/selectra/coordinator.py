"""Data update coordinator for the Selectra integration."""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry, ConfigEntryAuthFailed
from homeassistant.core import CALLBACK_TYPE, HomeAssistant
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import (
    async_track_point_in_time,
    async_track_time_change,
)
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import (
    SelectraApiClient,
    SelectraApiError,
    SelectraAuthError,
    SelectraRateLimitError,
    SelectraRequalificationError,
    SelectraServerError,
    normalize_details,
)
from .cache import SelectraCache
from .const import (
    CACHE_DETAILS,
    CACHE_PRICES,
    CATEGORY_FLAT_RATE,
    CONF_CATEGORY,
    CONF_MODE,
    CONF_QUALIFICATION_INPUTS,
    CONF_RUN_WHEN_NEGATIVE,
    CONF_SELECTED_PERIODS,
    CONF_STRATEGY,
    CONF_STRATEGY_VALUE,
    CONF_TOKEN,
    DEFAULT_POLL_INTERVAL_SECONDS,
    DETAILS_CACHE_TTL,
    DETAILS_RETRY_INTERVAL,
    DOMAIN,
    FEED_IN_PRICE_KEY,
    MIN_POLL_INTERVAL_SECONDS,
    MODE_CLASSIC,
    MODE_DYNAMIC,
    MODE_FLAT,
    STRATEGY_CHEAPEST_PERCENT,
    extract_feed_in_fields,
)
from .peak import follows_calendar

_LOGGER = logging.getLogger(__name__)


def _failed(key: str, retry_after: float | None = None, **placeholders: str) -> UpdateFailed:
    """An update failure the integration page shows in the user's language."""
    return UpdateFailed(
        translation_domain=DOMAIN,
        translation_key=key,
        translation_placeholders=placeholders or None,
        retry_after=retry_after,
    )


def _auth_failed() -> ConfigEntryAuthFailed:
    """The token stopped working: Home Assistant offers Re-authenticate."""
    return ConfigEntryAuthFailed(translation_domain=DOMAIN, translation_key="auth_failed")


def requalification_issue_id(entry_id: str) -> str:
    """One Repairs entry per contract, so two never overwrite each other."""
    return f"requalification_{entry_id}"


@dataclass
class SelectraData:
    """Processed data from the Selectra API."""

    prices: list[dict[str, Any]] = field(default_factory=list)
    currency: str | None = None
    next_update: datetime | None = None
    binary_state: bool | None = None
    current_period: dict[str, Any] | None = None
    next_change: datetime | None = None
    active_periods: list[dict[str, Any]] = field(default_factory=list)
    requalification: bool = False
    has_feed_in: bool = False
    # Lowest, highest and average price of today and tomorrow (local days);
    # None while that day is not fully priced. See _day_summary.
    today: DaySummary | None = None
    tomorrow: DaySummary | None = None
    # When Planned Run next turns on, from off; None when not known yet.
    next_run: datetime | None = None


@dataclass
class DaySummary:
    """One local day's prices, summed up."""

    lowest: float
    highest: float
    # Weighted by how long each price lasts: a one-hour peak counts for one
    # hour, not as much as a nine-hour off-peak period.
    average: float
    # Every stretch of the day at the lowest and at the highest price, as
    # (start, end) in order: a time-of-use day often has its lowest price
    # twice, from midnight and again late in the evening.
    lowest_windows: list[tuple[datetime, datetime]]
    highest_windows: list[tuple[datetime, datetime]]
    # The stretches below zero, and how many hours they add up to.
    negative_windows: list[tuple[datetime, datetime]] = field(default_factory=list)
    negative_hours: float = 0.0
    # Whether any price of the day is an estimate rather than final: a market
    # price not published yet, or the last known price list standing in for
    # one not out yet. The figures are still the best we have.
    estimated: bool = False


class SelectraCoordinator(DataUpdateCoordinator[SelectraData]):
    """Coordinator to fetch and process Selectra price data."""

    config_entry: ConfigEntry

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self._entry = entry
        self._client = SelectraApiClient(
            entry.data[CONF_TOKEN], async_get_clientsession(hass)
        )
        self._details: dict[str, Any] = {}
        self._cache = SelectraCache(hass, entry.entry_id)
        self._next_change_unsub: CALLBACK_TYPE | None = None
        self._midnight_unsub: CALLBACK_TYPE | None = None
        self._details_retry_at: datetime | None = None

        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=timedelta(seconds=DEFAULT_POLL_INTERVAL_SECONDS),
        )

    @property
    def mode(self) -> str:
        return self._entry.data.get(CONF_MODE, MODE_CLASSIC)

    def _setting(self, key: str, default: Any = None) -> Any:
        """What Planned Run follows: the Configure screen's choice, else setup's."""
        return self._entry.options.get(key, self._entry.data.get(key, default))

    @property
    def category(self) -> str | None:
        return self._entry.data.get(CONF_CATEGORY)

    @property
    def follows_market(self) -> bool:
        """Whether the price itself follows the market, and so can fall below zero.

        A flat supply price on a network that charges by the hour picks its
        hours like a dynamic plan, but never falls below zero.
        """
        return self.mode == MODE_DYNAMIC and self.category != CATEGORY_FLAT_RATE

    @property
    def details(self) -> dict[str, Any]:
        return self._details

    @property
    def last_checked(self) -> str | None:
        """When the offer's own prices were last checked against their source.

        `/details` gives it per part; this is the supplier's part (`supply`).
        v2 countries carry it on the `supply` block, the legacy shape (FR, CH,
        DE) in a `last_checked_at` map. Details are read once a day, so the
        date can lag by as much.
        """
        supply = self._details.get("supply")
        if isinstance(supply, dict) and supply.get("last_checked_at"):
            return str(supply["last_checked_at"])
        legacy = self._details.get("last_checked_at")
        if isinstance(legacy, dict) and legacy.get("supply"):
            return str(legacy["supply"])
        return None

    @property
    def peak_calendar(self) -> str | None:
        """The published peak-day calendar this contract follows (Tempo, a utility's events)."""
        return follows_calendar(self._details, self._entry.data.get(CONF_QUALIFICATION_INPUTS))

    async def async_peak_day_announced(self) -> None:
        """A peak day was announced: the prices held may predate it, so fetch them again."""
        await self._cache.async_forget(CACHE_PRICES)
        await self.async_request_refresh()

    async def _async_setup(self) -> None:
        """Fetch initial details data. Called once before the first poll."""
        inputs = self._entry.data[CONF_QUALIFICATION_INPUTS]

        # "Today" and "tomorrow" move on at midnight, which is not always a
        # period boundary (an off-peak period often runs from 22:00 to 6:00).
        if self._midnight_unsub is None:
            self._midnight_unsub = async_track_time_change(
                self.hass, self._handle_midnight, hour=0, minute=0, second=0
            )

        await self._cache.async_load()
        cached = self._cache.get(CACHE_DETAILS, inputs)
        if cached is not None:
            # Entries cached before normalization still hold the raw v2 shape.
            self._details = normalize_details(cached)
            return

        try:
            self._details = await self._client.get_details(inputs)
        except SelectraRateLimitError as err:
            raise _failed("rate_limited", retry_after=err.retry_after) from err
        except SelectraServerError as err:
            raise _failed("server_error", status=str(err.status)) from err
        except SelectraAuthError as err:
            raise _auth_failed() from err
        except SelectraApiError as err:
            raise _failed("api_error", error=str(err)) from err

        await self._cache.async_store(
            CACHE_DETAILS, inputs, self._details, dt_util.utcnow() + DETAILS_CACHE_TTL
        )

    async def _async_refresh_details(self, inputs: dict[str, Any]) -> None:
        """Read the offer's details again once a day.

        They were read at startup only, so names, price lines and the date the
        prices were last checked stayed as they were until a restart. Prices do
        not wait for this: when it fails, the details held stay in use.
        """
        now = dt_util.utcnow()
        if self._cache.get(CACHE_DETAILS, inputs) is not None:
            return
        if self._details_retry_at is not None and now < self._details_retry_at:
            return

        try:
            details = await self._client.get_details(inputs)
        except SelectraApiError as err:
            _LOGGER.debug("Could not refresh the offer details: %s", err)
            self._details_retry_at = now + DETAILS_RETRY_INTERVAL
            return

        self._details = details
        self._details_retry_at = None
        await self._cache.async_store(
            CACHE_DETAILS, inputs, details, now + DETAILS_CACHE_TTL
        )

    async def _async_update_data(self) -> SelectraData:
        """Fetch price data and compute binary sensor state."""
        inputs = self._entry.data[CONF_QUALIFICATION_INPUTS]
        data = SelectraData()

        await self._cache.async_load()
        await self._async_refresh_details(inputs)
        price_data = self._cached_prices(inputs)
        from_cache = price_data is not None

        try:
            if price_data is None:
                price_data = await self._client.get_prices(inputs)
        except SelectraRequalificationError as err:
            _LOGGER.warning("Requalification required: %s", err.reason)
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                requalification_issue_id(self._entry.entry_id),
                is_fixable=True,
                severity=ir.IssueSeverity.WARNING,
                translation_key="requalification",
                translation_placeholders={
                    "title": self._entry.title,
                    "reason": err.reason,
                },
                data={"entry_id": self._entry.entry_id, "reason": err.reason},
            )
            self._cancel_next_change_timer()
            data.requalification = True
            self.update_interval = timedelta(hours=1)
            return data
        # API errors are logged at debug level: HA's DataUpdateCoordinator
        # already emits a single warning on unavailable/recovered transitions.
        except SelectraAuthError as err:
            _LOGGER.debug("Authentication error: %s", err)
            self._cancel_next_change_timer()
            raise _auth_failed() from err
        except SelectraRateLimitError as err:
            retry_after = err.retry_after if err.retry_after is not None else 86400
            _LOGGER.debug(
                "Rate limited by Selectra API, retry_after=%s", retry_after
            )
            raise _failed("rate_limited", retry_after=retry_after) from err
        except SelectraServerError as err:
            _LOGGER.debug("Selectra server error %s", err.status)
            raise _failed("server_error", retry_after=1800, status=str(err.status)) from err
        except SelectraApiError as err:
            raise _failed("api_error", error=str(err)) from err

        # Prices again: whatever needed fixing is fixed.
        ir.async_delete_issue(
            self.hass, DOMAIN, requalification_issue_id(self._entry.entry_id)
        )

        # `next_update` is both what paces the polling and how long the
        # payload stays worth keeping, so it is read once for both uses.
        next_update = _parse_api_datetime(price_data.get("next_update"))
        if not from_cache:
            await self._cache.async_store(
                CACHE_PRICES, inputs, price_data, next_update
            )

        try:
            # Parse price periods
            data.currency = price_data.get("currency")
            data.prices = _parse_price_periods(price_data.get("prices", []))
            data.has_feed_in = any(FEED_IN_PRICE_KEY in p for p in data.prices)

            # Name each slot after the /details line it is priced by
            _match_lines(data.prices, self._details.get("features", []))

            # Adjust the poll interval to the API's own deadline
            data.next_update = next_update
            self._update_poll_interval(data.next_update)

            self._work_out_state(data)

        except Exception as err:
            raise _failed("processing_error", error=str(err)) from err

        return data

    def _selected_keys(self, features: list[dict[str, Any]]) -> list[str]:
        """The chosen periods as line keys, stored that way once resolved.

        A choice saved as display names stops matching the day a name is
        translated or corrected; once every name resolves to a line, the
        entry keeps the keys instead, so that cannot happen again.
        """
        selected = self._setting(CONF_SELECTED_PERIODS, [])
        keys = _selected_to_keys(selected, features)
        names = _line_names(features)
        if keys != selected and all(k in names for k in keys):
            # Rewritten where it was read from: a choice made on the
            # Configure screen lives in the options, a setup one in data.
            if CONF_SELECTED_PERIODS in self._entry.options:
                self.hass.config_entries.async_update_entry(
                    self._entry,
                    options={**self._entry.options, CONF_SELECTED_PERIODS: keys},
                )
            else:
                self.hass.config_entries.async_update_entry(
                    self._entry,
                    data={**self._entry.data, CONF_SELECTED_PERIODS: keys},
                )
        return keys

    def _cached_prices(self, inputs: dict[str, Any]) -> dict[str, Any] | None:
        """Return cached prices, unless they no longer cover the present.

        `next_update` is the API's own deadline and normally falls well
        before the series runs out. A long enough gap defeats that — Home
        Assistant off for days on an offer that only refreshes monthly can
        leave an unexpired payload whose every period is in the past.
        Serving it would report `unknown` until the deadline, so refetch.
        """
        cached = self._cache.get(CACHE_PRICES, inputs)
        if cached is None:
            return None

        if not _covers_now(cached.get("prices", []), dt_util.now()):
            _LOGGER.debug("Cached prices have run out, fetching fresh ones")
            return None

        return cached

    def _update_poll_interval(self, next_update: datetime | None) -> None:
        """Dynamically adjust the polling interval based on next_update.

        At least once a day, for the offer's details: a price list can hold
        for months. The prices held then come from the cache, not the API.
        """
        now = dt_util.now()
        if next_update and next_update > now:
            seconds = (next_update - now).total_seconds()
            interval = min(
                max(seconds, MIN_POLL_INTERVAL_SECONDS), DETAILS_CACHE_TTL.total_seconds()
            )
        else:
            interval = DEFAULT_POLL_INTERVAL_SECONDS

        self.update_interval = timedelta(seconds=interval)

    async def async_shutdown(self) -> None:
        """Stop the timers when the entry is unloaded."""
        self._cancel_next_change_timer()
        if self._midnight_unsub is not None:
            self._midnight_unsub()
            self._midnight_unsub = None
        await super().async_shutdown()

    def _summarize(self, data: SelectraData, now: datetime) -> None:
        """Fill in the day summaries and the next planned run.

        Made from the prices already held, so they cost no API call. A flat
        offer has one price all day and Planned Run always on: nothing to sum
        up, and no sensors are made for it.
        """
        if self.mode == MODE_FLAT:
            return
        local_tz = dt_util.get_default_time_zone()
        today_start = now.astimezone(local_tz).replace(
            hour=0, minute=0, second=0, microsecond=0
        )
        tomorrow_start = _next_local_midnight(today_start)
        data.today = _day_summary(data.prices, today_start)
        data.tomorrow = _day_summary(data.prices, tomorrow_start)
        data.next_run = _find_next_run(data.prices, now, data.binary_state)
        if data.next_run is None and self.mode != MODE_CLASSIC:
            # Today's cheapest hours are only picked for today; once they
            # have passed, the next run is among tomorrow's, if published.
            data.next_run = self._first_run_on(data.prices, tomorrow_start, now)

    def _first_run_on(
        self, prices: list[dict[str, Any]], day_start: datetime, now: datetime
    ) -> datetime | None:
        """Where the dynamic strategy will start Planned Run on a given day."""
        day_periods = _get_day_periods(prices, day_start, day_start.tzinfo)
        if not _covers_day(day_periods, day_start):
            return None
        active = self._plan_day(day_periods)
        starts = [p["start"] for p in active if p["start"] > now]
        return min(starts) if starts else None

    def _plan_day(self, day_periods: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """The periods of one day in which the dynamic strategy runs.

        Plus, unless turned off, every period with a negative price: using
        power then earns money, even outside the cheapest block the strategy
        picked.
        """
        strategy = self._setting(CONF_STRATEGY, STRATEGY_CHEAPEST_PERCENT)
        value = self._setting(CONF_STRATEGY_VALUE, 30)
        if strategy == STRATEGY_CHEAPEST_PERCENT:
            day_start = dt_util.start_of_local_day(dt_util.as_local(day_periods[0]["start"]))
            active = _compute_cheapest_percent(day_periods, value, _day_seconds(day_start))
        else:
            active = _compute_cheapest_consecutive(day_periods, value)
        if self._setting(CONF_RUN_WHEN_NEGATIVE, True):
            chosen = {id(p) for p in active}
            active = active + [
                p for p in day_periods if p["price"] < 0 and id(p) not in chosen
            ]
            active.sort(key=lambda p: p["start"])
        return active

    def _cancel_next_change_timer(self) -> None:
        """Cancel the timer for the next period."""
        if self._next_change_unsub is not None:
            self._next_change_unsub()
            self._next_change_unsub = None

    def _schedule_next_change_timer(self, next_change: datetime | None) -> None:
        """Work the state out again at `next_change`."""
        self._cancel_next_change_timer()
        if next_change is None:
            return
        _LOGGER.debug("Scheduling next change timer at %s", next_change)
        self._next_change_unsub = async_track_point_in_time(
            self.hass, self._handle_next_change, next_change
        )

    async def _handle_next_change(self, _now: datetime) -> None:
        """The next period began: work the state out again, without an API call."""
        _LOGGER.debug("Timer fired, recalculating local state")
        self._next_change_unsub = None
        try:
            self._recalculate_local_state()
        except Exception:
            _LOGGER.exception("Error in local state recalculation")

    async def _handle_midnight(self, _now: datetime) -> None:
        """Move today and tomorrow on, without an API call."""
        try:
            self._recalculate_local_state()
        except Exception:
            _LOGGER.exception("Error in local state recalculation")

    def _recalculate_local_state(self) -> None:
        """Work the state out again from the prices held, without an API call."""
        if self.data is None or not self.data.prices:
            return

        self._work_out_state(self.data)
        self.async_update_listeners()

    def _work_out_state(self, data: SelectraData) -> None:
        """Everything that follows from the prices held and the time now."""
        now = dt_util.now()
        data.current_period = _find_current_period(data.prices, now)

        if self.mode == MODE_FLAT:
            data.binary_state = True
            data.active_periods = list(data.prices)
        elif self.mode == MODE_CLASSIC:
            selected = self._selected_keys(self._details.get("features", []))
            data.active_periods = _compute_classic_active(data.prices, selected)
            data.binary_state = data.current_period is not None and _is_selected(
                data.current_period, selected
            )
        else:
            today_periods = _get_day_periods(data.prices, now, dt_util.get_default_time_zone())
            if today_periods:
                data.active_periods = self._plan_day(today_periods)
                data.binary_state = _is_in_active_periods(now, data.active_periods)
            else:
                _LOGGER.debug("No prices for today: Planned Run is unknown")
                data.active_periods = []
                data.binary_state = None

        # The active periods of a day are cut to it: matched by the start of
        # the slot they come from, in UTC as the time zones can differ.
        active_starts = {
            p.get("_original_start", p["start"]).astimezone(dt_util.UTC)
            for p in data.active_periods
        }
        for p in data.prices:
            p["is_active"] = p["start"].astimezone(dt_util.UTC) in active_starts

        data.next_change = _find_next_change(data.prices, now, data.binary_state)
        self._summarize(data, now)

        # Work it out again at the end of this period, without an API call.
        self._schedule_next_change_timer(_find_next_period_boundary(data.prices, now))


def _parse_api_datetime(value: Any) -> datetime | None:
    """Parse an ISO timestamp coming from the API, tolerating junk."""
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value))
    except (ValueError, TypeError):
        return None


def _covers_now(raw_prices: list[dict[str, Any]], now: datetime) -> bool:
    """Tell whether any raw price period still ends in the future."""
    for p in raw_prices:
        end = _parse_api_datetime(p.get("end"))
        if end is None:
            continue
        if end.tzinfo is None:
            end = dt_util.as_utc(end)
        if end > now:
            return True
    return False


def _parse_price_periods(raw_prices: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Parse raw price period dicts, converting datetimes."""
    periods = []
    for p in raw_prices:
        try:
            start = datetime.fromisoformat(p["start"])
            end = datetime.fromisoformat(p["end"])
        except (ValueError, KeyError, TypeError):
            continue
        # Feed-in decorations are optional and country-specific: the rate
        # itself, plus fees, scheme or free-form conditions where the market
        # has them. Carry whatever the API sent through untouched.
        periods.append(
            {
                "name": p.get("name", ""),
                # The /details line this slot is priced by, and its name in
                # the request's language; see _match_lines.
                **{k: p[k] for k in ("key", "label") if p.get(k)},
                "price": p.get("price", 0.0),
                "start": start,
                "end": end,
                # `final` or `estimated`; missing from older answers.
                **({"price_status": p["price_status"]} if p.get("price_status") else {}),
                **extract_feed_in_fields(p),
            }
        )
    periods.sort(key=lambda x: x["start"])
    return periods


def _find_current_period(
    periods: list[dict[str, Any]], now: datetime
) -> dict[str, Any] | None:
    """Find the price period that contains the current time."""
    for p in periods:
        if p["start"] <= now < p["end"]:
            return p
    return None


def _match_lines(
    periods: list[dict[str, Any]], features: list[dict[str, Any]]
) -> None:
    """Give each price slot the key and name of the /details line behind it.

    The API names a slot by the line's stored display name, while /details
    translates line names into the request's language: a Swiss contract set
    up in German got "Tarif haut" slots and "Hochtarif" lines, so nothing
    matched and Planned Run never turned on. Each slot now carries the key
    of its line, which no language changes. Responses without one (cached
    before the API sent it) are matched as before, by a name that is a line
    key, then by the slot's translated label or name against the line names.
    """
    names = _line_names(features)
    keys_by_name = _line_keys_by_name(names)
    for p in periods:
        key = p.get("key")
        if key not in names:
            key = p["name"] if p["name"] in names else (
                keys_by_name.get(p.get("label")) or keys_by_name.get(p["name"])
            )
        if key is not None:
            p["key"] = key
            p["name"] = names[key]


def _line_names(features: list[dict[str, Any]]) -> dict[str, str]:
    """Each /details line's display name, by its key."""
    return {f["key"]: f.get("name") or f["key"] for f in features if f.get("key")}


def _line_keys_by_name(names: dict[str, str]) -> dict[str, str]:
    """Each line's key by its display name; the first line wins a shared name."""
    keys: dict[str, str] = {}
    for key, name in names.items():
        keys.setdefault(name, key)
    return keys


def _selected_to_keys(
    selected: list[str], features: list[dict[str, Any]]
) -> list[str]:
    """The user's chosen periods as line keys.

    Entries are line keys since 1.2.4. Older ones hold the display name
    shown at setup (and before that, keys again), so a name is turned into
    the key of the line it names; one no line has is kept as it is.
    """
    names = _line_names(features)
    keys_by_name = _line_keys_by_name(names)
    return [s if s in names else keys_by_name.get(s, s) for s in selected]


def _is_selected(period: dict[str, Any], selected: list[str]) -> bool:
    """Whether a slot belongs to a chosen period, by its line key or name."""
    return period.get("key", period["name"]) in selected or period["name"] in selected


def _compute_classic_active(
    periods: list[dict[str, Any]], selected: list[str]
) -> list[dict[str, Any]]:
    """Mark periods whose line the user selected as active."""
    return [p for p in periods if _is_selected(p, selected)]


def _get_day_periods(
    periods: list[dict[str, Any]], now: datetime, local_tz: Any
) -> list[dict[str, Any]]:
    """Get all price periods within the current day (midnight to midnight local).

    Cut to the day and given in UTC: Python compares and subtracts two times
    of one time zone by their clock, which makes an hour count as two or as
    none on the days the clock changes.
    """
    local_day = now.astimezone(local_tz).replace(hour=0, minute=0, second=0, microsecond=0)
    day_start = local_day.astimezone(dt_util.UTC)
    day_end = _next_local_midnight(local_day).astimezone(dt_util.UTC)

    day_periods = []
    for p in periods:
        p_start = p["start"].astimezone(dt_util.UTC)
        p_end = p["end"].astimezone(dt_util.UTC)

        # Include periods that overlap with the day window
        if p_start < day_end and p_end > day_start:
            # Clamp to day boundaries
            clamped_start = max(p_start, day_start)
            clamped_end = min(p_end, day_end)
            day_periods.append(
                {
                    **p,
                    "_original_start": p["start"],
                    "start": clamped_start,
                    "end": clamped_end,
                }
            )

    return day_periods


def _compute_cheapest_percent(
    periods: list[dict[str, Any]], percent: int, day_seconds: float = 24 * 3600
) -> list[dict[str, Any]]:
    """Find periods that fill the cheapest X% of the day."""
    target_seconds = day_seconds * percent / 100.0

    sorted_periods = sorted(periods, key=lambda p: p["price"])

    active = []
    cumulative = 0.0
    for p in sorted_periods:
        duration = (p["end"] - p["start"]).total_seconds()
        if cumulative + duration <= target_seconds:
            active.append(p)
            cumulative += duration
        else:
            # Include partial coverage if needed
            remaining = target_seconds - cumulative
            if remaining > 0:
                active.append(p)
            break

    return active


def _compute_cheapest_consecutive(
    periods: list[dict[str, Any]], hours: int
) -> list[dict[str, Any]]:
    """Find the consecutive window of X hours with the lowest weighted average price."""
    window_seconds = hours * 3600.0
    sorted_periods = sorted(periods, key=lambda p: p["start"])

    if not sorted_periods:
        return []

    best_cost = float("inf")
    best_start: datetime | None = None
    best_end: datetime | None = None

    # Generate candidate window start times: start of each period and
    # any point where a window ending at a period boundary would start.
    candidate_starts: set[datetime] = set()
    for p in sorted_periods:
        candidate_starts.add(p["start"])
        # Also consider window starting such that it ends at this period's end
        candidate_start = p["end"] - timedelta(seconds=window_seconds)
        if candidate_start >= sorted_periods[0]["start"]:
            candidate_starts.add(candidate_start)

    for w_start in sorted(candidate_starts):
        w_end = w_start + timedelta(seconds=window_seconds)

        # Compute weighted cost for this window
        total_cost = 0.0
        total_duration = 0.0

        for p in sorted_periods:
            # Overlap between window and period
            overlap_start = max(w_start, p["start"])
            overlap_end = min(w_end, p["end"])
            if overlap_start < overlap_end:
                duration = (overlap_end - overlap_start).total_seconds()
                total_cost += p["price"] * duration
                total_duration += duration

        # Skip windows not fully covered by data — a 4h window with
        # only 1h of overlap would win on raw cost despite being partial
        if total_duration < window_seconds * 0.99:
            continue

        if total_duration > 0 and total_cost < best_cost:
            best_cost = total_cost
            best_start = w_start
            best_end = w_end

    if best_start is None or best_end is None:
        return []

    # Collect periods that fall within the best window
    active = []
    for p in sorted_periods:
        overlap_start = max(best_start, p["start"])
        overlap_end = min(best_end, p["end"])
        if overlap_start < overlap_end:
            active.append(p)

    return active


def _is_in_active_periods(
    now: datetime, active_periods: list[dict[str, Any]]
) -> bool:
    """Check if now falls within any active period."""
    return any(p["start"] <= now < p["end"] for p in active_periods)


def _find_next_change(
    prices: list[dict[str, Any]], now: datetime, current_state: bool | None
) -> datetime | None:
    """Find when the binary state will next change."""
    if current_state is None:
        return None

    for p in sorted(prices, key=lambda p: p["start"]):
        if p["end"] > now and p.get("is_active", False) != current_state:
            return p["start"]
    return None


def _find_next_period_boundary(
    prices: list[dict[str, Any]], now: datetime
) -> datetime | None:
    """When the current period ends or, between periods, when the next one starts."""
    for p in prices:
        if p["start"] <= now < p["end"]:
            return p["end"]
    return min((p["start"] for p in prices if p["start"] > now), default=None)


def _next_local_midnight(day_start: datetime) -> datetime:
    """The local midnight after `day_start`, also on a 23- or 25-hour day."""
    tz = day_start.tzinfo
    return (day_start + timedelta(hours=26)).astimezone(tz).replace(
        hour=0, minute=0, second=0, microsecond=0
    )


def _day_seconds(day_start: datetime) -> float:
    """How long a local day lasts: 23 or 25 hours when the clock changes."""
    day_end = _next_local_midnight(day_start)
    return (day_end.astimezone(dt_util.UTC) - day_start.astimezone(dt_util.UTC)).total_seconds()


def _covers_day(day_periods: list[dict[str, Any]], day_start: datetime) -> bool:
    """Whether the clamped periods price the whole local day."""
    covered = sum((p["end"] - p["start"]).total_seconds() for p in day_periods)
    return covered >= _day_seconds(day_start) * 0.99


def _day_summary(
    prices: list[dict[str, Any]], day_start: datetime
) -> DaySummary | None:
    """Lowest, highest and time-weighted average price of one local day.

    None unless the whole day is priced: a dynamic offer's tomorrow before
    the day-ahead prices are out, or the end of a series, would otherwise
    show the lowest of a few hours as the lowest of the day.
    """
    periods = _get_day_periods(prices, day_start, day_start.tzinfo)
    if not periods or not _covers_day(periods, day_start):
        return None

    total = 0.0
    seconds = 0.0
    for p in periods:
        duration = (p["end"] - p["start"]).total_seconds()
        total += p["price"] * duration
        seconds += duration

    lowest = min(p["price"] for p in periods)
    highest = max(p["price"] for p in periods)
    negative = _windows_where(periods, lambda price: price < 0)
    return DaySummary(
        lowest=lowest,
        highest=highest,
        average=round(total / seconds, 6),
        lowest_windows=_windows_at(periods, lowest),
        highest_windows=_windows_at(periods, highest),
        negative_windows=negative,
        negative_hours=round(
            sum(
                (end.astimezone(dt_util.UTC) - start.astimezone(dt_util.UTC)).total_seconds()
                for start, end in negative
            )
            / 3600,
            2,
        ),
        estimated=any(p.get("price_status") == "estimated" for p in periods),
    )


def _windows_at(
    periods: list[dict[str, Any]], price: float
) -> list[tuple[datetime, datetime]]:
    """The stretches of time at `price`, back-to-back periods joined.

    Hourly prices of 0.04 from 14:00 and from 15:00 make one 14:00-16:00
    window, not two.
    """
    return _windows_where(periods, lambda other: abs(other - price) <= 1e-9)


def _windows_where(
    periods: list[dict[str, Any]], matches: Callable[[float], bool]
) -> list[tuple[datetime, datetime]]:
    """The stretches of time whose price matches, back-to-back periods joined, in local time."""
    windows: list[tuple[datetime, datetime]] = []
    for p in sorted(periods, key=lambda p: p["start"]):
        if not matches(p["price"]):
            continue
        if windows and windows[-1][1] == p["start"]:
            windows[-1] = (windows[-1][0], p["end"])
        else:
            windows.append((p["start"], p["end"]))
    return [(dt_util.as_local(start), dt_util.as_local(end)) for start, end in windows]


def _find_next_run(
    prices: list[dict[str, Any]], now: datetime, current_state: bool | None
) -> datetime | None:
    """When Planned Run next turns on: the next active period after an off one.

    A run going on now does not count; the answer is the start of the run
    after it. A gap between periods counts as off.
    """
    if current_state is None:
        return None
    was_on = current_state
    current = _find_current_period(prices, now)
    previous_end = current["end"] if current else now
    for p in sorted(prices, key=lambda p: p["start"]):
        if p["start"] <= now:
            continue
        if p["start"] > previous_end:
            was_on = False
        is_on = p.get("is_active", False)
        if is_on and not was_on:
            return p["start"]
        was_on = is_on
        previous_end = p["end"]
    return None
