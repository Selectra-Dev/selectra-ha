"""What every Selectra entity shares: the device of its entry."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import (
    CONF_QUALIFICATION_INPUTS,
    DOMAIN,
    ha_language,
    has_feed_in_opt_in,
    resolve_localized_name,
)
from .coordinator import SelectraCoordinator, SelectraData


def selectra_device_info(
    coordinator: SelectraCoordinator, entry: ConfigEntry
) -> DeviceInfo:
    """One device per contract, holding all of its entities.

    Without it, the entities of an entry had no page of their own: to read
    a value, each had to be opened from the long list of all entities, and
    two contracts mixed their sensors together there, told apart only by a
    `_2` at the end of the ID. The device page shows them together, sorted
    into sensors and diagnostics.

    Named after the entry, so a reconfigure that changes the offer renames
    it too. Shown as "<offer> by <provider>".
    """
    lang = ha_language(coordinator.hass)
    offer = coordinator.details.get("offer", {}) if coordinator.details else {}
    return DeviceInfo(
        identifiers={(DOMAIN, entry.entry_id)},
        name=entry.title,
        manufacturer=resolve_localized_name(offer.get("provider_name"), lang) or None,
        model=resolve_localized_name(offer.get("name"), lang) or None,
        entry_type=DeviceEntryType.SERVICE,
        configuration_url="https://api.selectra.com/ha",
    )


def entry_has_feed_in(coordinator: SelectraCoordinator, entry: ConfigEntry) -> bool:
    """Tell whether this entry carries a feed-in tariff.

    Reading the opt-in from the stored inputs (rather than from the current
    payload alone) keeps the entities stable across restarts and days
    without a rate.
    """
    if has_feed_in_opt_in(entry.data.get(CONF_QUALIFICATION_INPUTS, {})):
        return True
    data: SelectraData | None = coordinator.data
    return data is not None and data.has_feed_in


class SelectraEntity(CoordinatorEntity[SelectraCoordinator]):
    """An entity made from the contract's prices and details.

    `key` is both its translation key and the end of its unique ID.
    """

    _attr_has_entity_name = True

    def __init__(self, coordinator: SelectraCoordinator, entry: ConfigEntry, key: str) -> None:
        super().__init__(coordinator)
        self._attr_translation_key = key
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = selectra_device_info(coordinator, entry)

    @property
    def available(self) -> bool:
        """Not while the contract has to be set up again."""
        data: SelectraData | None = self.coordinator.data
        if data is not None and data.requalification:
            return False
        return super().available
