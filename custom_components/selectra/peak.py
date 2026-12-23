"""Peak days: the demand-response calendars a contract follows.

Tempo's red days, EJP days, a US utility's critical peak events: days on
which the price jumps, announced the day before. `/planning/demand-response`
gives today's and tomorrow's day of every published calendar at once, so
one Home Assistant makes one call for all its contracts, kept here.

Every call counts against the monthly allowance, so it is made only when
something can have changed:

- tomorrow's day not announced yet: at the calendar's publication time
  (France gives it as `next_update_at`), else once an hour from 15:00 local
  until 22:00, as US and Canadian utilities announce in the afternoon;
- today's day unknown (a calendar announced with no fixed time): once an
  hour.

At midnight tomorrow's day becomes today's without a call: every day is kept
by its date and read on the calendar's own clock.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import date, datetime, time, timedelta
import logging
from typing import Any
from zoneinfo import ZoneInfo

from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import async_track_point_in_time
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from .api import SelectraApiClient, SelectraApiError, SelectraRateLimitError
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

DATA_KEY = f"{DOMAIN}_peak_days"

# The calendar /details names for an offer whose days are not published:
# its utility tells enrolled customers only. No sensors for those.
UNPUBLISHED = "critical_peak"

# The French calendars name whole days; the US and Canadian ones give event hours.
FRENCH = {"tempo", "octotempo", "ejp", "pp", "zen_flex", "flexiwatt", "heures_eco_plus", "modulo"}

# US and Canadian utilities announce tomorrow's events in the afternoon.
ASK_FROM = time(15, 0)
ASK_UNTIL = time(22, 0)
RETRY = timedelta(hours=1)

# A day's status as each calendar gives it => the sensor's state. Home
# Assistant states are lowercase ASCII, and some calendars answer in French.
STATUSES: dict[str, str] = {
    # US and Canada
    "event": "event",
    "no_event": "no_event",
    "low": "low",
    "standard": "standard",
    "high": "high",
    "critical": "critical",
    # Tempo, Octopus Tempo
    "blue": "blue",
    "white": "white",
    "red": "red",
    # EJP
    "EJP": "ejp",
    "NON_EJP": "not_ejp",
    # Flexiwatt
    "normal": "normal",
    "pointe": "peak",
    # Modulo
    "équilibre": "equilibre",
    "sérénité": "serenite",
    # Heures Éco+, Zen Flex
    "eco": "eco",
    "éclair": "eclair",
    "sobriété": "sobriete",
    "bonus": "bonus",
}
OPTIONS = sorted(set(STATUSES.values()))

# Calendars that follow the French grid's blue, white and red days. The API
# forecasts those days (`forecast` on its `tempo` calendar), up to seven days
# ahead, so a contract on either gets the same forecast.
FORECAST_SOURCE = "tempo"
FORECASTS = {"tempo", "octotempo"}
FORECAST_OPTIONS = ["blue", "white", "red"]

# A day without a price jump: Critical Peak Now never turns on on these.
CALM = {"no_event", "low", "standard", "blue", "white", "not_ejp", "normal", "equilibre", "eco", "bonus"}


# France answers /details in its legacy shape, which has no `demand_response`
# block. Its calendars belong to fixed options, the same list energy-core
# keeps (FrDemandResponseResolver::SERVICE_BY_OPTION).
FRENCH_OPTIONS: dict[int, str] = {
    3: "tempo",
    4: "ejp",
    13: "zen_flex",
    17: "heures_eco_plus",
    36: "modulo",
    47: "flexiwatt",
    830: "octotempo",
}


def follows_calendar(
    details: dict[str, Any], inputs: dict[str, Any] | None = None
) -> str | None:
    """The published calendar an offer follows, from its /details or, in France, its option."""
    block = details.get("demand_response") if details else None
    service = block.get("service") if isinstance(block, dict) else None
    if service is None and not isinstance(block, dict):
        service = _french_calendar(inputs)
    if not isinstance(service, str) or not service or service == UNPUBLISHED:
        return None
    return service


def _french_calendar(inputs: dict[str, Any] | None) -> str | None:
    """The calendar of a French option, read from the contract's answers."""
    if not inputs or str(inputs.get("country_code", "")).lower() != "fr":
        return None
    try:
        return FRENCH_OPTIONS.get(int(inputs.get("option_id")))
    except (TypeError, ValueError):
        return None


def _calendars(countries: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Every calendar in one shape: its clock, its days by date, when it next changes."""
    calendars: dict[str, dict[str, Any]] = {}
    for country in (countries or {}).values():
        if not isinstance(country, dict):
            continue
        services = country.get("services")
        if not isinstance(services, dict):
            continue
        for name, service in services.items():
            if not isinstance(service, dict):
                continue
            if isinstance(service.get("today"), dict):
                # US and Canada: each calendar on its own clock, with its events.
                days = [service["today"], service.get("tomorrow") or {}]
                calendars[name] = {
                    "timezone": service.get("timezone"),
                    "days": {
                        d["date"]: {"status": d.get("status"), "events": d.get("events") or []}
                        for d in days
                        if isinstance(d.get("date"), str)
                    },
                    "next_update_at": None,
                    "events": True,
                }
            else:
                # France: one clock for the country, a status per day.
                calendars[name] = {
                    "timezone": country.get("timezone"),
                    "days": {
                        country[side]: {"status": service.get(side), "events": []}
                        for side in ("today", "tomorrow")
                        if isinstance(country.get(side), str)
                    },
                    "next_update_at": dt_util.parse_datetime(str(service.get("next_update_at") or "")),
                    "events": False,
                    "forecast": service.get("forecast") if isinstance(service.get("forecast"), dict) else None,
                }
    return calendars


def _local_time(day: date, value: str, tz: ZoneInfo) -> datetime:
    """An event's "HH:MM" on its own day; "24:00" is the next midnight."""
    hours, minutes = (int(part) for part in value.split(":", 1))
    start = datetime.combine(day, time(0, 0), tz)
    return start + timedelta(hours=hours, minutes=minutes)


class PeakDays(DataUpdateCoordinator[dict[str, dict[str, Any]]]):
    """Today's and tomorrow's day of every calendar a contract here follows."""

    def __init__(self, hass: HomeAssistant) -> None:
        super().__init__(hass, _LOGGER, name=f"{DOMAIN} peak days", update_interval=None)
        self._followers: dict[str, tuple[str, str, Callable[[], Any]]] = {}
        self._last_call: datetime | None = None
        self._wait_until: datetime | None = None
        self._timer: CALLBACK_TYPE | None = None
        self.data = {}

    @classmethod
    def of(cls, hass: HomeAssistant) -> PeakDays:
        """The one instance of this Home Assistant."""
        if DATA_KEY not in hass.data:
            hass.data[DATA_KEY] = cls(hass)
        return hass.data[DATA_KEY]

    async def async_follow(
        self, entry_id: str, token: str, calendar: str, on_change: Callable[[], Any]
    ) -> None:
        """Start following a calendar for a contract; `on_change` when its days move."""
        self._followers[entry_id] = (token, calendar, on_change)
        if calendar not in self.data:
            await self.async_refresh()
        else:
            self._schedule()

    @callback
    def async_unfollow(self, entry_id: str) -> None:
        """Stop following for a contract; the last one out stops the timer."""
        self._followers.pop(entry_id, None)
        if not self._followers:
            self._cancel_timer()
            self.hass.data.pop(DATA_KEY, None)

    def day(self, calendar: str, offset: int, now: datetime | None = None) -> dict[str, Any] | None:
        """Today's (0) or tomorrow's (1) day on the calendar's clock, if announced."""
        held = self.data.get(calendar)
        if not held:
            return None
        local = self._today(held, now)
        found = held["days"].get((local + timedelta(days=offset)).isoformat())
        if not found or found.get("status") is None:
            return None
        return {"date": (local + timedelta(days=offset)).isoformat(), **found}

    def state(self, calendar: str, offset: int) -> str | None:
        found = self.day(calendar, offset)
        return STATUSES.get(found["status"]) if found else None

    def forecast(self, calendar: str, now: datetime | None = None) -> list[dict[str, Any]]:
        """The days still to be announced, most likely colour and chances, nearest first.

        Only for the blue-white-red calendars. A day already announced, or
        past, is left out: the peak-day sensors give it for sure.
        """
        if calendar not in FORECASTS:
            return []
        held = self.data.get(FORECAST_SOURCE) or self.data.get(calendar)
        forecast = (held or {}).get("forecast") or {}
        days = forecast.get("days") if isinstance(forecast, dict) else None
        if not held or not isinstance(days, list):
            return []
        today = self._today(held, now)
        announced = {
            day for day, found in held["days"].items() if found.get("status") is not None
        }
        upcoming: list[dict[str, Any]] = []
        for day in days:
            if not isinstance(day, dict) or not isinstance(day.get("day"), str):
                continue
            try:
                on = date.fromisoformat(day["day"])
            except ValueError:
                continue
            if on <= today or day["day"] in announced or day.get("most_likely") not in FORECAST_OPTIONS:
                continue
            chances = day.get("chances") if isinstance(day.get("chances"), dict) else {}
            upcoming.append({
                "date": day["day"],
                "most_likely": day["most_likely"],
                "chance_blue": chances.get("blue"),
                "chance_white": chances.get("white"),
                "chance_red": chances.get("red"),
                # `forecast` up to three days ahead, `trend` beyond.
                "reliability": day.get("reliability"),
            })
        return sorted(upcoming, key=lambda found: found["date"])

    def forecast_updated(self, calendar: str) -> str | None:
        """When the forecast was last worked out."""
        if calendar not in FORECASTS:
            return None
        held = self.data.get(FORECAST_SOURCE) or self.data.get(calendar) or {}
        forecast = held.get("forecast")
        return forecast.get("updated_at") if isinstance(forecast, dict) else None

    def has_events(self, calendar: str) -> bool:
        """Whether the calendar gives event hours (US, Canada) or whole days (France)."""
        held = self.data.get(calendar)
        return bool(held["events"]) if held else calendar not in FRENCH

    def event_now(self, calendar: str, now: datetime | None = None) -> tuple[datetime, datetime] | None:
        """The event going on now, if any."""
        now = now or dt_util.now()
        for start, end in self.events(calendar, now):
            if start <= now < end:
                return start, end
        return None

    def events(self, calendar: str, now: datetime | None = None) -> list[tuple[datetime, datetime]]:
        """Today's and tomorrow's events on a jumping day, as instants."""
        held = self.data.get(calendar)
        if not held:
            return []
        tz = self._zone(held)
        windows: list[tuple[datetime, datetime]] = []
        for offset in (0, 1):
            found = self.day(calendar, offset, now)
            if not found or STATUSES.get(found["status"]) in CALM:
                continue
            on = date.fromisoformat(found["date"])
            for event in found["events"]:
                try:
                    windows.append((_local_time(on, event["start"], tz), _local_time(on, event["end"], tz)))
                except (KeyError, TypeError, ValueError):
                    continue
        return sorted(windows)

    def _zone(self, held: dict[str, Any]) -> ZoneInfo:
        try:
            return ZoneInfo(held.get("timezone") or "UTC")
        except (KeyError, ValueError):
            return ZoneInfo("UTC")

    def _today(self, held: dict[str, Any], now: datetime | None = None) -> date:
        return (now or dt_util.now()).astimezone(self._zone(held)).date()

    async def _async_update_data(self) -> dict[str, dict[str, Any]]:
        if not self._followers:
            return self.data or {}
        token = next(iter(self._followers.values()))[0]
        client = SelectraApiClient(token, async_get_clientsession(self.hass))
        self._last_call = dt_util.now()
        known = set(self.data or {})
        previous = {name: self.state(name, 0) for name in self._calendars_followed()} | {
            f"{name}+1": self.state(name, 1) for name in self._calendars_followed()
        }
        try:
            response = await client.get_demand_response()
        except SelectraRateLimitError as err:
            self._wait_until = dt_util.now() + timedelta(seconds=err.retry_after or 3600)
            _LOGGER.debug("Peak days: rate limited until %s", self._wait_until)
            return self.data or {}
        except SelectraApiError as err:
            # Peak days are extra: keep what is held and ask again in an hour.
            _LOGGER.debug("Peak days: could not ask the API: %s", err)
            return self.data or {}

        fresh = _calendars(response.get("countries", {}) if isinstance(response, dict) else {})
        merged = dict(self.data or {})
        for name, calendar in fresh.items():
            # Keep yesterday's answer for a day the new one does not hold yet.
            kept = merged.get(name, {}).get("days", {})
            calendar["days"] = {**kept, **{k: v for k, v in calendar["days"].items() if v.get("status") is not None or k not in kept}}
            # The forecast is extra: an answer without one keeps the last.
            if calendar.get("forecast") is None and merged.get(name, {}).get("forecast"):
                calendar["forecast"] = merged[name]["forecast"]
            merged[name] = calendar
        self.data = merged
        self._tell_followers(previous, known)
        return merged

    def _calendars_followed(self) -> set[str]:
        return {calendar for _, calendar, _ in self._followers.values()}

    def _tell_followers(self, previous: dict[str, str | None], known: set[str]) -> None:
        """A newly announced day can change the price: those contracts fetch theirs again."""
        for _, calendar, on_change in list(self._followers.values()):
            if calendar not in known:
                # First answer since start-up: the prices held were fetched knowing it already.
                continue
            if previous.get(calendar) != self.state(calendar, 0) or previous.get(f"{calendar}+1") != self.state(calendar, 1):
                self.hass.async_create_task(on_change())

    @callback
    def async_update_listeners(self) -> None:
        super().async_update_listeners()
        self._schedule()

    def _next_call(self, now: datetime) -> datetime | None:
        """When an answer can have changed for a calendar followed here."""
        earliest = (self._last_call + RETRY) if self._last_call else now
        if self._wait_until and self._wait_until > earliest:
            earliest = self._wait_until
        best: datetime | None = None
        for calendar in self._calendars_followed():
            held = self.data.get(calendar)
            if held is None:
                when = earliest
            elif self.day(calendar, 0, now) is None:
                when = earliest
            elif self.day(calendar, 1, now) is None:
                tz = self._zone(held)
                local = now.astimezone(tz)
                published = held.get("next_update_at")
                if published and published > now:
                    when = max(published + timedelta(minutes=5), earliest)
                elif local.time() >= ASK_UNTIL:
                    continue
                else:
                    when = max(datetime.combine(local.date(), ASK_FROM, tz), earliest)
            else:
                continue
            best = when if best is None or when < best else best
        return best

    def _next_tick(self, now: datetime) -> datetime | None:
        """The next moment something shows differently: a call, a midnight or an event edge."""
        moments: list[datetime] = []
        call = self._next_call(now)
        if call:
            moments.append(call)
        for calendar in self._calendars_followed():
            held = self.data.get(calendar)
            if not held:
                continue
            tz = self._zone(held)
            moments.append(datetime.combine(now.astimezone(tz).date() + timedelta(days=1), time(0, 0), tz))
            for start, end in self.events(calendar, now):
                moments.extend(edge for edge in (start, end) if edge > now)
        return min(moments) if moments else None

    @callback
    def _schedule(self) -> None:
        self._cancel_timer()
        if not self._followers:
            return
        now = dt_util.now()
        tick = self._next_tick(now)
        if tick is None:
            return
        self._timer = async_track_point_in_time(self.hass, self._handle_tick, max(tick, now + timedelta(seconds=1)))

    async def _handle_tick(self, _now: datetime) -> None:
        self._timer = None
        now = dt_util.now()
        call = self._next_call(now)
        if call is not None and call <= now + timedelta(seconds=5):
            await self.async_refresh()
        else:
            # A midnight or an event edge: the same answer, read anew.
            self.async_update_listeners()

    @callback
    def _cancel_timer(self) -> None:
        if self._timer is not None:
            self._timer()
            self._timer = None
