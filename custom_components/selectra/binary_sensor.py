"""Binary sensor platform for the Selectra integration."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .const import (
    CONF_QUALIFICATION_INPUTS,
    DOMAIN,
    FEED_IN_PRICE_KEY,
    MODE_DYNAMIC,
    extract_feed_in_fields,
    has_feed_in_opt_in,
)
from .coordinator import SelectraCoordinator, SelectraData
from .entity import selectra_device_info
from .peak import PeakDays


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Selectra binary sensor from a config entry."""
    coordinator: SelectraCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities: list[BinarySensorEntity] = [SelectraPlannedRunSensor(coordinator, entry)]

    # Only a dynamic price follows the market below zero; a flat or
    # time-of-use price never does.
    if coordinator.mode == MODE_DYNAMIC:
        entities.append(
            SelectraNegativePriceSensor(coordinator, entry, "negative_price", "price")
        )
    # Exporting in a negative feed-in hour costs money, whatever the
    # consumption price does: worth a signal to stop exporting on.
    data: SelectraData | None = coordinator.data
    if has_feed_in_opt_in(entry.data.get(CONF_QUALIFICATION_INPUTS, {})) or (
        data is not None and data.has_feed_in
    ):
        entities.append(
            SelectraNegativePriceSensor(
                coordinator, entry, "negative_feed_in_price", FEED_IN_PRICE_KEY
            )
        )

    # A utility's critical peak events come with their hours; Tempo and EJP
    # days do not, so only the former get a sensor that is on during them.
    calendar = coordinator.peak_calendar
    if calendar and PeakDays.of(hass).has_events(calendar):
        entities.append(SelectraCriticalPeakNowSensor(PeakDays.of(hass), coordinator, entry))

    async_add_entities(entities)


class SelectraCriticalPeakNowSensor(CoordinatorEntity[PeakDays], BinarySensorEntity):
    """On during a critical peak event of the contract's utility."""

    _attr_has_entity_name = True
    _attr_translation_key = "critical_peak_now"
    _attr_icon = "mdi:flash-alert"

    def __init__(
        self, peak_days: PeakDays, coordinator: SelectraCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(peak_days)
        self._calendar = coordinator.peak_calendar
        self._attr_unique_id = f"{entry.entry_id}_critical_peak_now"
        self._attr_device_info = selectra_device_info(coordinator, entry)

    @property
    def is_on(self) -> bool | None:
        if self.coordinator.day(self._calendar, 0) is None:
            return None
        return self.coordinator.event_now(self._calendar) is not None

    @property
    def extra_state_attributes(self) -> dict:
        """The event going on, else the next one announced."""
        now = dt_util.now()
        upcoming = [w for w in self.coordinator.events(self._calendar, now) if w[1] > now]
        if not upcoming:
            return {}
        start, end = upcoming[0]
        return {"start": start.isoformat(), "end": end.isoformat()}


class SelectraPlannedRunSensor(
    CoordinatorEntity[SelectraCoordinator], BinarySensorEntity
):
    """Binary sensor indicating whether now is a good time to run devices."""

    _attr_device_class = BinarySensorDeviceClass.POWER
    _attr_has_entity_name = True
    _attr_translation_key = "planned_run"
    # The price series runs well past the Recorder's 16 KB attribute cap,
    # which then drops every attribute from history, and its `is_active`
    # flags would write a fresh copy at each period boundary anyway. It stays
    # in the live state for dashboards and templates.
    _unrecorded_attributes = frozenset({"prices"})

    def __init__(
        self, coordinator: SelectraCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_planned_run"
        self._attr_device_info = selectra_device_info(coordinator, entry)

    @property
    def is_on(self) -> bool | None:
        """Return true if current period is optimal for running devices."""
        data: SelectraData | None = self.coordinator.data
        if data is None or data.requalification:
            return None
        return data.binary_state

    @property
    def available(self) -> bool:
        """Return False if requalification is needed."""
        data: SelectraData | None = self.coordinator.data
        if data is not None and data.requalification:
            return False
        return super().available

    @property
    def extra_state_attributes(self) -> dict:
        """Return extra state attributes."""
        data: SelectraData | None = self.coordinator.data
        if data is None:
            return {}

        attrs: dict = {
            "mode": self.coordinator.mode,
            "category": self.coordinator.category,
        }

        if data.current_period:
            attrs["current_period_name"] = data.current_period.get("name")
            attrs["current_price"] = data.current_period.get("price")
            attrs.update(extract_feed_in_fields(data.current_period))

        if data.currency:
            attrs["currency"] = data.currency

        if data.next_change:
            attrs["next_change"] = data.next_change.isoformat()

        # Build prices list for attribute
        prices_attr = []
        for p in data.prices:
            # Feed-in keys are only present when the contract qualified with
            # an injection tariff, so charts can plot both series at once.
            prices_attr.append(
                {
                    "name": p.get("name", ""),
                    "key": p.get("key"),
                    "price": p.get("price", 0.0),
                    "start": p["start"].isoformat()
                    if hasattr(p["start"], "isoformat")
                    else p["start"],
                    "end": p["end"].isoformat()
                    if hasattr(p["end"], "isoformat")
                    else p["end"],
                    "is_active": p.get("is_active", False),
                    **extract_feed_in_fields(p),
                }
            )
        attrs["prices"] = prices_attr

        return attrs


class SelectraNegativePriceSensor(
    CoordinatorEntity[SelectraCoordinator], BinarySensorEntity
):
    """On while the current price, or feed-in rate, is below zero."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: SelectraCoordinator,
        entry: ConfigEntry,
        key: str,
        price_key: str,
    ) -> None:
        super().__init__(coordinator)
        self._price_key = price_key
        self._attr_translation_key = key
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = selectra_device_info(coordinator, entry)

    @property
    def is_on(self) -> bool | None:
        data: SelectraData | None = self.coordinator.data
        if data is None or data.requalification or data.current_period is None:
            return None
        price = data.current_period.get(self._price_key)
        if price is None:
            return None
        return price < 0

    @property
    def available(self) -> bool:
        data: SelectraData | None = self.coordinator.data
        if data is not None and data.requalification:
            return False
        return super().available
