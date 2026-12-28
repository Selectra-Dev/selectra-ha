"""Sensor platform for the Selectra integration."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .const import (
    DOMAIN,
    FEED_IN_PRICE_KEY,
    MODE_DYNAMIC,
    MODE_FLAT,
    extract_feed_in_fields,
    ha_language,
    resolve_localized_name,
)
from .coordinator import DaySummary, SelectraCoordinator, SelectraData
from .entity import SelectraEntity, entry_has_feed_in, selectra_device_info
from .peak import FORECAST_OPTIONS, FORECASTS, OPTIONS, PeakDays


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Selectra sensors from a config entry."""
    coordinator: SelectraCoordinator = hass.data[DOMAIN][entry.entry_id]

    entities: list[SensorEntity] = [
        SelectraCurrentPriceSensor(coordinator, entry),
        SelectraProviderSensor(coordinator, entry),
        SelectraOfferSensor(coordinator, entry),
        SelectraOptionSensor(coordinator, entry),
    ]

    # Feed-in tariffs are optional: the sensor is only worth creating for a
    # contract that qualified with an injection tariff.
    if entry_has_feed_in(coordinator, entry):
        entities.append(SelectraFeedInPriceSensor(coordinator, entry))

    # A flat offer has one price all day and Planned Run always on, so a
    # summary of its day or a next run would say nothing.
    if coordinator.mode != MODE_FLAT:
        entities.extend(
            SelectraDaySummarySensor(coordinator, entry, day, kind)
            for day in DAYS
            for kind in SUMMARY_KINDS
        )
        entities.extend(
            SelectraHoursSensor(coordinator, entry, day, kind)
            for day in DAYS
            for kind in HOURS_KINDS
        )
        entities.append(SelectraNextRunSensor(coordinator, entry))

    # Only a dynamic price can fall below zero.
    if coordinator.mode == MODE_DYNAMIC:
        entities.extend(
            SelectraNegativeHoursSensor(coordinator, entry, day) for day in DAYS
        )

    # Tempo colours, EJP days, a utility's critical peak events: only for an
    # offer whose calendar is published.
    if coordinator.peak_calendar:
        peak_days = PeakDays.of(hass)
        entities.extend(
            SelectraPeakDaySensor(peak_days, coordinator, entry, offset) for offset in (0, 1)
        )
        # Blue, white and red days are forecast a week ahead; no extra call.
        if coordinator.peak_calendar in FORECASTS:
            entities.append(SelectraPeakDayForecastSensor(peak_days, coordinator, entry))

    async_add_entities(entities)


class SelectraPeakDaySensor(CoordinatorEntity[PeakDays], SensorEntity):
    """Today's or tomorrow's day on the contract's peak-day calendar."""

    _attr_has_entity_name = True
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = OPTIONS

    def __init__(
        self,
        peak_days: PeakDays,
        coordinator: SelectraCoordinator,
        entry: ConfigEntry,
        offset: int,
    ) -> None:
        super().__init__(peak_days)
        self._calendar = coordinator.peak_calendar
        self._offset = offset
        key = "peak_day_today" if offset == 0 else "peak_day_tomorrow"
        self._attr_translation_key = key
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_icon = "mdi:calendar-alert" if offset == 0 else "mdi:calendar-arrow-right"
        self._attr_device_info = selectra_device_info(coordinator, entry)

    @property
    def native_value(self) -> str | None:
        """Unknown until the day is announced."""
        return self.coordinator.state(self._calendar, self._offset)

    @property
    def extra_state_attributes(self) -> dict:
        found = self.coordinator.day(self._calendar, self._offset)
        attrs: dict = {"calendar": self._calendar}
        if found:
            attrs["date"] = found["date"]
            if found["events"]:
                attrs["events"] = [
                    {"start": e.get("start"), "end": e.get("end"), "level": e.get("level")}
                    for e in found["events"]
                ]
        return attrs


class SelectraPeakDayForecastSensor(CoordinatorEntity[PeakDays], SensorEntity):
    """The next day not announced yet: its most likely colour, and the days after.

    From the same answer as the peak-day sensors, so it costs no call. The
    state is the nearest day still to be announced (tomorrow in the morning,
    the day after once tomorrow is out); `days` holds each forecast day with
    the chance of every colour.
    """

    _attr_has_entity_name = True
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = FORECAST_OPTIONS
    _attr_translation_key = "peak_day_forecast"
    _attr_icon = "mdi:calendar-question"

    def __init__(
        self,
        peak_days: PeakDays,
        coordinator: SelectraCoordinator,
        entry: ConfigEntry,
    ) -> None:
        super().__init__(peak_days)
        self._calendar = coordinator.peak_calendar
        self._attr_unique_id = f"{entry.entry_id}_peak_day_forecast"
        self._attr_device_info = selectra_device_info(coordinator, entry)

    @property
    def native_value(self) -> str | None:
        """Unknown while there is no forecast."""
        days = self.coordinator.forecast(self._calendar)
        return days[0]["most_likely"] if days else None

    @property
    def extra_state_attributes(self) -> dict:
        days = self.coordinator.forecast(self._calendar)
        attrs: dict = {"calendar": self._calendar}
        if days:
            first = days[0]
            attrs.update(
                date=first["date"],
                chance_blue=first["chance_blue"],
                chance_white=first["chance_white"],
                chance_red=first["chance_red"],
                reliability=first["reliability"],
                days=days,
            )
        updated = self.coordinator.forecast_updated(self._calendar)
        if updated:
            attrs["updated_at"] = updated
        return attrs


class SelectraPriceSensor(SelectraEntity, SensorEntity):
    """A sensor whose value is a price per kWh, in the contract's currency."""

    @property
    def native_unit_of_measurement(self) -> str | None:
        data: SelectraData | None = self.coordinator.data
        if data is None or not data.currency:
            return None
        return f"{data.currency}/kWh"


class SelectraCurrentPriceSensor(SelectraPriceSensor):
    """Sensor showing the current electricity price per kWh."""

    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(
        self, coordinator: SelectraCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator, entry, "current_price")

    @property
    def native_value(self) -> float | None:
        data: SelectraData | None = self.coordinator.data
        if data is None or data.current_period is None:
            return None
        return data.current_period.get("price")

    @property
    def extra_state_attributes(self) -> dict:
        data: SelectraData | None = self.coordinator.data
        if data is None or data.current_period is None:
            return {}

        attrs: dict = {
            "period_name": data.current_period["name"],
            "period_start": data.current_period["start"].isoformat(),
            "period_end": data.current_period["end"].isoformat(),
        }

        if data.next_update:
            attrs["next_update"] = data.next_update.isoformat()

        # Whether this price is final or an estimate, and when the offer's
        # prices were last checked: both only when the API gives them.
        if data.current_period.get("price_status"):
            attrs["price_status"] = data.current_period["price_status"]
        if self.coordinator.last_checked:
            attrs["prices_last_checked"] = self.coordinator.last_checked

        return attrs


class SelectraProviderSensor(SelectraEntity, SensorEntity):
    """Diagnostic sensor showing the electricity provider name."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(
        self, coordinator: SelectraCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator, entry, "provider")

    @property
    def native_value(self) -> str | None:
        details = self.coordinator.details
        if not details:
            return None
        return resolve_localized_name(details.get("offer", {}).get("provider_name"), ha_language(self.hass))


class SelectraOfferSensor(SelectraEntity, SensorEntity):
    """Diagnostic sensor showing the electricity offer name."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(
        self, coordinator: SelectraCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator, entry, "offer")

    @property
    def native_value(self) -> str | None:
        details = self.coordinator.details
        if not details:
            return None
        return resolve_localized_name(details.get("offer", {}).get("name"), ha_language(self.hass))

    @property
    def extra_state_attributes(self) -> dict:
        details = self.coordinator.details
        if not details:
            return {}

        offer = details.get("offer", {})
        option = details.get("option", {})
        distributor = details.get("distributor")
        off_peak = details.get("distributor_off_peak_hours")

        attrs: dict = {
            "category": details.get("category"),
            "offer_type": offer.get("type"),
            "logo_url": offer.get("logo"),
            "option_slug": option.get("slug"),
            "option_description": option.get("description"),
            "period_set_name": option.get("period_set_name"),
            "distributor": distributor.get("name") if distributor else None,
            "tier": details.get("tier"),
            "features": details.get("features", []),
        }

        if off_peak:
            attrs["off_peak_hours_current"] = off_peak.get("current")
            attrs["off_peak_hours_future"] = off_peak.get("future")

        return attrs


class SelectraOptionSensor(SelectraEntity, SensorEntity):
    """Diagnostic sensor showing the electricity option name."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(
        self, coordinator: SelectraCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator, entry, "option")

    @property
    def native_value(self) -> str | None:
        details = self.coordinator.details
        if not details:
            return None
        return details.get("option", {}).get("name")


class SelectraFeedInPriceSensor(SelectraPriceSensor):
    """Sensor showing the current feed-in (injection) tariff per kWh."""

    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(
        self, coordinator: SelectraCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator, entry, "feed_in_price")

    @property
    def native_value(self) -> float | None:
        data: SelectraData | None = self.coordinator.data
        if data is None or data.current_period is None:
            return None
        return data.current_period.get(FEED_IN_PRICE_KEY)

    @property
    def extra_state_attributes(self) -> dict:
        data: SelectraData | None = self.coordinator.data
        if data is None or data.current_period is None:
            return {}

        # Every feed-in decoration except the rate itself, which is the state:
        # grid fees, scheme, band, and the free-form conditions some markets
        # attach. Which ones are present depends on the country.
        attrs: dict = {
            key: value
            for key, value in extract_feed_in_fields(data.current_period).items()
            if key != FEED_IN_PRICE_KEY
        }
        attrs["period_name"] = data.current_period.get("name")

        return attrs


DAYS: dict[str, Callable[[SelectraData], DaySummary | None]] = {
    "today": lambda data: data.today,
    "tomorrow": lambda data: data.tomorrow,
}
SUMMARY_KINDS = ("lowest", "highest", "average")


class SelectraDaySensor(SelectraEntity, SensorEntity):
    """A sensor about the whole of today or tomorrow."""

    def __init__(
        self, coordinator: SelectraCoordinator, entry: ConfigEntry, day: str, kind: str
    ) -> None:
        super().__init__(coordinator, entry, f"{day}_{kind}")
        self._day = day

    def _summary(self) -> DaySummary | None:
        data: SelectraData | None = self.coordinator.data
        if data is None:
            return None
        return DAYS[self._day](data)


def _windows_attribute(windows: list[tuple[datetime, datetime]]) -> dict:
    """Each window of the day with full timestamps, for templates and automations."""
    return {
        "windows": [{"start": start.isoformat(), "end": end.isoformat()} for start, end in windows]
    }


class SelectraDaySummarySensor(SelectraDaySensor, SelectraPriceSensor):
    """Lowest, highest or average price of today or tomorrow.

    Unknown until that whole day is priced: a dynamic offer's tomorrow stays
    unknown until the day-ahead prices are out.

    No state class: the value changes once a day, so long-term statistics
    would store a five-minute mean of a constant. The history still shows
    each day's value.
    """

    def __init__(
        self,
        coordinator: SelectraCoordinator,
        entry: ConfigEntry,
        day: str,
        kind: str,
    ) -> None:
        super().__init__(coordinator, entry, day, f"{kind}_price")
        self._kind = kind

    @property
    def native_value(self) -> float | None:
        summary = self._summary()
        if summary is None:
            return None
        return getattr(summary, self._kind)

    @property
    def extra_state_attributes(self) -> dict:
        """Whether the day holds estimated prices, so a dashboard can say so."""
        summary = self._summary()
        if summary is None:
            return {}
        return {"contains_estimated_prices": summary.estimated}


# Which price's hours each sensor lists, by the name in its translation key.
HOURS_KINDS = {"cheapest": "lowest", "most_expensive": "highest"}

# Longest a state may be in Home Assistant.
MAX_STATE_LENGTH = 255


class SelectraHoursSensor(SelectraDaySensor):
    """When today's or tomorrow's lowest or highest price applies.

    Text such as "00:00–08:00, 22:00–24:00", to be read next to the price
    on the device page or a dashboard. Each window is also an attribute with
    full timestamps, for templates and automations.
    """

    def __init__(
        self,
        coordinator: SelectraCoordinator,
        entry: ConfigEntry,
        day: str,
        kind: str,
    ) -> None:
        super().__init__(coordinator, entry, day, f"{kind}_hours")
        self._price = HOURS_KINDS[kind]

    def _windows(self) -> list[tuple[datetime, datetime]] | None:
        summary = self._summary()
        return None if summary is None else getattr(summary, f"{self._price}_windows")

    @property
    def native_value(self) -> str | None:
        windows = self._windows()
        if not windows:
            return None
        text = ""
        for start, end in windows:
            part = f"{_clock(start)}–{_clock(end, is_end=True)}"
            candidate = f"{text}, {part}" if text else part
            if len(candidate) > MAX_STATE_LENGTH - 2:
                return f"{text}, …"
            text = candidate
        return text

    @property
    def extra_state_attributes(self) -> dict:
        windows = self._windows()
        return _windows_attribute(windows) if windows else {}


def _clock(moment: datetime, is_end: bool = False) -> str:
    """Local time of day as HH:MM; a window ending at midnight ends at 24:00."""
    local = dt_util.as_local(moment)
    if is_end and local.hour == 0 and local.minute == 0:
        return "24:00"
    return local.strftime("%H:%M")


class SelectraNegativeHoursSensor(SelectraDaySensor):
    """How many hours of today or tomorrow have a negative price.

    0 on a day without any; unknown until the day is priced. The stretches
    themselves are in the `windows` attribute.
    """

    _attr_device_class = SensorDeviceClass.DURATION
    _attr_native_unit_of_measurement = UnitOfTime.HOURS

    def __init__(
        self, coordinator: SelectraCoordinator, entry: ConfigEntry, day: str
    ) -> None:
        super().__init__(coordinator, entry, day, "negative_hours")

    @property
    def native_value(self) -> float | None:
        summary = self._summary()
        return None if summary is None else summary.negative_hours

    @property
    def extra_state_attributes(self) -> dict:
        summary = self._summary()
        return {} if summary is None else _windows_attribute(summary.negative_windows)


class SelectraNextRunSensor(SelectraEntity, SensorEntity):
    """When Planned Run next turns on."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(
        self, coordinator: SelectraCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator, entry, "next_planned_run")

    @property
    def native_value(self) -> datetime | None:
        data: SelectraData | None = self.coordinator.data
        if data is None:
            return None
        return data.next_run
