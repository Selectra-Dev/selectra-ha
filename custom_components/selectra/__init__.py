"""The Selectra integration."""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir

from .cache import SelectraCache
from .card import async_register_card
from .const import CONF_QUALIFICATION_INPUTS, CONF_TOKEN, DOMAIN, contract_unique_id
from .coordinator import SelectraCoordinator, requalification_issue_id
from .peak import DATA_KEY, PeakDays

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [Platform.BINARY_SENSOR, Platform.SENSOR]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Selectra from a config entry."""
    # Older entries hold the custom hours under the name of their question.
    inputs = entry.data.get(CONF_QUALIFICATION_INPUTS, {})
    if "custom_off_peak_hours" in inputs and "off_peak_hours" not in inputs:
        new_inputs = dict(inputs)
        new_inputs["off_peak_hours"] = new_inputs.pop("custom_off_peak_hours")
        hass.config_entries.async_update_entry(
            entry,
            data={**entry.data, CONF_QUALIFICATION_INPUTS: new_inputs},
        )

    # Up to 1.3.0 Reconfigure left the old contract's ID on the entry, so the
    # old contract could not be added again and the new one could be twice.
    # Up to 1.4.0 the ID left out where the household lives.
    unique_id = contract_unique_id(entry.data.get(CONF_QUALIFICATION_INPUTS, {}))
    if entry.unique_id != unique_id and not hass.config_entries.async_entry_for_domain_unique_id(
        DOMAIN, unique_id
    ):
        hass.config_entries.async_update_entry(entry, unique_id=unique_id)

    coordinator = SelectraCoordinator(hass, entry)

    await coordinator.async_config_entry_first_refresh()

    hass.data.setdefault(DOMAIN, {})
    hass.data[DOMAIN][entry.entry_id] = coordinator

    if coordinator.peak_calendar:
        await PeakDays.of(hass).async_follow(
            entry.entry_id,
            entry.data[CONF_TOKEN],
            coordinator.peak_calendar,
            coordinator.async_peak_day_announced,
        )

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    try:
        await async_register_card(hass)
    except Exception:
        _LOGGER.warning("Could not load the Selectra card", exc_info=True)

    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id, None)
        if DATA_KEY in hass.data:
            hass.data[DATA_KEY].async_unfollow(entry.entry_id)
    return unload_ok


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Drop the cached API responses and any open Repairs entry with the entry."""
    await SelectraCache(hass, entry.entry_id).async_remove()
    ir.async_delete_issue(hass, DOMAIN, requalification_issue_id(entry.entry_id))
