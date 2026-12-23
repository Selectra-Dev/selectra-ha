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
    CONF_QUALIFICATION_INPUTS,
    DOMAIN,
    FEED_IN_PRICE_KEY,
    MODE_DYNAMIC,
    MODE_FLAT,
    extract_feed_in_fields,
    has_feed_in_opt_in,
    resolve_localized_name,
)
from .coordinator import DaySummary, SelectraCoordinator, SelectraData
from .entity import selectra_device_info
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
    # contract that qualified with an injection tariff. Reading the opt-in
    # from the stored inputs (rather than from the current payload alone)
    # keeps the entity stable across restarts and days without a rate.
    if _entry_has_feed_in(coordinator, entry):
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


def _entry_has_feed_in(
    coordinator: SelectraCoordinator, entry: ConfigEntry
) -> bool:
    """Tell whether this entry carries a feed-in tariff."""
    if has_feed_in_opt_in(entry.data.get(CONF_QUALIFICATION_INPUTS, {})):
        return True
    data: SelectraData | None = coordinator.data
    return data is not None and data.has_feed_in


class SelectraBaseSensor(CoordinatorEntity[SelectraCoordinator], SensorEntity):
    """Base class for Selectra sensors."""

    _attr_has_entity_name = True

    def __init__(
        self, coordinator: SelectraCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator)
        self._attr_device_info = selectra_device_info(coordinator, entry)

    @property
    def available(self) -> bool:
        data: SelectraData | None = self.coordinator.data
        if data is not None and data.requalification:
            return False
        return super().available


class SelectraCurrentPriceSensor(SelectraBaseSensor):
    """Sensor showing the current electricity price per kWh."""

    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_translation_key = "current_price"

    def __init__(
        self, coordinator: SelectraCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_current_price"

    @property
    def native_value(self) -> float | None:
        data: SelectraData | None = self.coordinator.data
        if data is None or data.current_period is None:
            return None
        return data.current_period.get("price")

    @property
    def native_unit_of_measurement(self) -> str | None:
        data: SelectraData | None = self.coordinator.data
        if data is None or not data.currency:
            return None
        return f"{data.currency}/kWh"

    @property
    def extra_state_attributes(self) -> dict:
        data: SelectraData | None = self.coordinator.data
        if data is None or data.current_period is None:
            return {}

        attrs: dict = {
            "period_name": data.current_period.get("name"),
        }

        start = data.current_period.get("start")
        end = data.current_period.get("end")
        if start:
            attrs["period_start"] = (
                start.isoformat() if hasattr(start, "isoformat") else start
            )
        if end:
            attrs["period_end"] = (
                end.isoformat() if hasattr(end, "isoformat") else end
            )

        if data.next_update:
            attrs["next_update"] = data.next_update.isoformat()

        # Whether this price is final or an estimate, and when the offer's
        # prices were last checked: both only when the API gives them.
        if data.current_period.get("price_status"):
            attrs["price_status"] = data.current_period["price_status"]
        if self.coordinator.last_checked:
            attrs["prices_last_checked"] = self.coordinator.last_checked

        return attrs


class SelectraProviderSensor(SelectraBaseSensor):
    """Diagnostic sensor showing the electricity provider name."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_translation_key = "provider"

    def __init__(
        self, coordinator: SelectraCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_provider"

    @property
    def native_value(self) -> str | None:
        details = self.coordinator.details
        if not details:
            return None
        lang = self.hass.config.language[:2].lower() if self.hass.config.language else "en"
        return resolve_localized_name(details.get("offer", {}).get("provider_name"), lang)


class SelectraOfferSensor(SelectraBaseSensor):
    """Diagnostic sensor showing the electricity offer name."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_translation_key = "offer"

    def __init__(
        self, coordinator: SelectraCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_offer"

    @property
    def native_value(self) -> str | None:
        details = self.coordinator.details
        if not details:
            return None
        lang = self.hass.config.language[:2].lower() if self.hass.config.language else "en"
        return resolve_localized_name(details.get("offer", {}).get("name"), lang)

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


class SelectraOptionSensor(SelectraBaseSensor):
    """Diagnostic sensor showing the electricity option name."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_translation_key = "option"

    def __init__(
        self, coordinator: SelectraCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_option"

    @property
    def native_value(self) -> str | None:
        details = self.coordinator.details
        if not details:
            return None
        return details.get("option", {}).get("name")


class SelectraFeedInPriceSensor(SelectraBaseSensor):
    """Sensor showing the current feed-in (injection) tariff per kWh."""

    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_translation_key = "feed_in_price"

    def __init__(
        self, coordinator: SelectraCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_feed_in_price"

    @property
    def native_value(self) -> float | None:
        data: SelectraData | None = self.coordinator.data
        if data is None or data.current_period is None:
            return None
        return data.current_period.get(FEED_IN_PRICE_KEY)

    @property
    def native_unit_of_measurement(self) -> str | None:
        data: SelectraData | None = self.coordinator.data
        if data is None or not data.currency:
            return None
        return f"{data.currency}/kWh"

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


class SelectraDaySummarySensor(SelectraBaseSensor):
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
        super().__init__(coordinator, entry)
        self._day = day
        self._kind = kind
        self._attr_translation_key = f"{day}_{kind}_price"
        self._attr_unique_id = f"{entry.entry_id}_{day}_{kind}_price"

    def _summary(self) -> DaySummary | None:
        data: SelectraData | None = self.coordinator.data
        if data is None:
            return None
        return DAYS[self._day](data)

    @property
    def native_value(self) -> float | None:
        summary = self._summary()
        if summary is None:
            return None
        return getattr(summary, self._kind)

    @property
    def native_unit_of_measurement(self) -> str | None:
        data: SelectraData | None = self.coordinator.data
        if data is None or not data.currency:
            return None
        return f"{data.currency}/kWh"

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


class SelectraHoursSensor(SelectraBaseSensor):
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
        super().__init__(coordinator, entry)
        self._day = day
        self._price = HOURS_KINDS[kind]
        self._attr_translation_key = f"{day}_{kind}_hours"
        self._attr_unique_id = f"{entry.entry_id}_{day}_{kind}_hours"

    def _windows(self) -> list[tuple[datetime, datetime]] | None:
        data: SelectraData | None = self.coordinator.data
        if data is None:
            return None
        summary = DAYS[self._day](data)
        if summary is None:
            return None
        return getattr(summary, f"{self._price}_windows")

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
        if not windows:
            return {}
        return {
            "windows": [
                {"start": start.isoformat(), "end": end.isoformat()}
                for start, end in windows
            ]
        }


def _clock(moment: datetime, is_end: bool = False) -> str:
    """Local time of day as HH:MM; a window ending at midnight ends at 24:00."""
    local = dt_util.as_local(moment)
    if is_end and local.hour == 0 and local.minute == 0:
        return "24:00"
    return local.strftime("%H:%M")


class SelectraNegativeHoursSensor(SelectraBaseSensor):
    """How many hours of today or tomorrow have a negative price.

    0 on a day without any; unknown until the day is priced. The stretches
    themselves are in the `windows` attribute.
    """

    _attr_device_class = SensorDeviceClass.DURATION
    _attr_native_unit_of_measurement = UnitOfTime.HOURS

    def __init__(
        self, coordinator: SelectraCoordinator, entry: ConfigEntry, day: str
    ) -> None:
        super().__init__(coordinator, entry)
        self._day = day
        self._attr_translation_key = f"{day}_negative_hours"
        self._attr_unique_id = f"{entry.entry_id}_{day}_negative_hours"

    def _summary(self) -> DaySummary | None:
        data: SelectraData | None = self.coordinator.data
        if data is None:
            return None
        return DAYS[self._day](data)

    @property
    def native_value(self) -> float | None:
        summary = self._summary()
        return None if summary is None else summary.negative_hours

    @property
    def extra_state_attributes(self) -> dict:
        summary = self._summary()
        if summary is None:
            return {}
        return {
            "windows": [
                {"start": start.isoformat(), "end": end.isoformat()}
                for start, end in summary.negative_windows
            ]
        }


class SelectraNextRunSensor(SelectraBaseSensor):
    """When Planned Run next turns on."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_translation_key = "next_planned_run"

    def __init__(
        self, coordinator: SelectraCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_next_planned_run"

    @property
    def native_value(self) -> datetime | None:
        data: SelectraData | None = self.coordinator.data
        if data is None:
            return None
        return data.next_run
