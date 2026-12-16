"""What every Selectra entity shares: the device of its entry."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo

from .const import DOMAIN, resolve_localized_name
from .coordinator import SelectraCoordinator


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
    lang = (coordinator.hass.config.language or "en")[:2].lower()
    offer = coordinator.details.get("offer", {}) if coordinator.details else {}
    return DeviceInfo(
        identifiers={(DOMAIN, entry.entry_id)},
        name=entry.title,
        manufacturer=resolve_localized_name(offer.get("provider_name"), lang) or None,
        model=resolve_localized_name(offer.get("name"), lang) or None,
        entry_type=DeviceEntryType.SERVICE,
        configuration_url="https://api.selectra.com/ha",
    )
