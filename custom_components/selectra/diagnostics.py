"""Download diagnostics: one file to attach to a GitHub issue.

Issues on GitHub are public, so anything that identifies the user or their
home is blanked: the API token and every address field the setup asked for.
"""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import CONF_TOKEN, DOMAIN

# Location and identity fields a qualification can hold, whatever the
# country: postcodes, addresses, coordinates and meter numbers.
TO_REDACT = {
    CONF_TOKEN,
    "address",
    "address_line",
    "street",
    "street_name",
    "street_number",
    "house_number",
    "postcode",
    "postal_code",
    "zip",
    "zip_code",
    "zipcode",
    "city",
    "city_id",
    "city_name",
    "town",
    "latitude",
    "longitude",
    "lat",
    "lng",
    "lon",
    "meter_number",
    "meter_id",
    "ean",
    "mpan",
    "mprn",
    "pdl",
    "pce",
    "cups",
    "email",
    "phone",
}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: ConfigEntry
) -> dict[str, Any]:
    """The entry's answers and settings, its offer, and what the last update did."""
    coordinator = hass.data.get(DOMAIN, {}).get(entry.entry_id)
    result: dict[str, Any] = {
        "entry": {
            "title": entry.title,
            "version": entry.version,
            "data": async_redact_data(dict(entry.data), TO_REDACT),
            "options": async_redact_data(dict(entry.options), TO_REDACT),
        },
    }
    if coordinator is None:
        result["coordinator"] = None
        return result

    data = coordinator.data
    result["coordinator"] = {
        "mode": coordinator.mode,
        "last_update_success": coordinator.last_update_success,
        "last_exception": repr(coordinator.last_exception)
        if coordinator.last_exception
        else None,
        "update_interval": str(coordinator.update_interval),
    }
    result["details"] = async_redact_data(coordinator.details, TO_REDACT)
    result["data"] = (
        async_redact_data(asdict(data), TO_REDACT) if data is not None else None
    )
    return result
