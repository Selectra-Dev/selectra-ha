"""Serve the Selectra dashboard card and load it in the frontend."""

from __future__ import annotations

import hashlib
from pathlib import Path

from homeassistant.core import HomeAssistant

from .const import DOMAIN

CARD_FILE = Path(__file__).parent / "frontend" / "selectra-card.js"
CARD_URL = f"/{DOMAIN}/selectra-card.js"
_REGISTERED = f"{DOMAIN}_card_registered"


def _version() -> str:
    """A fingerprint of the card, so browsers never keep a stale copy.

    The integration's version is not enough: a card change without a version
    bump would stay cached until the browser's cache is cleared by hand.
    """
    return hashlib.sha256(CARD_FILE.read_bytes()).hexdigest()[:12]


async def async_register_card(hass: HomeAssistant) -> None:
    """Make `custom:selectra-card` available on every dashboard.

    Shipped with the integration so nobody has to install a separate card
    first. Done once, whichever entry loads first. Skipped where there is no
    web server or frontend, as in tests and on headless installs.
    """
    if hass.data.get(_REGISTERED) or getattr(hass, "http", None) is None:
        return
    if "frontend" not in hass.config.components:
        return
    # Claimed before the first await: entries load side by side, and a second
    # registration of the same path fails that entry's whole setup.
    hass.data[_REGISTERED] = True

    from homeassistant.components.frontend import add_extra_js_url
    from homeassistant.components.http import StaticPathConfig

    await hass.http.async_register_static_paths(
        [StaticPathConfig(CARD_URL, str(CARD_FILE), True)]
    )
    version = await hass.async_add_executor_job(_version)
    add_extra_js_url(hass, f"{CARD_URL}?v={version}")
