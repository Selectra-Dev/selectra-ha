"""The dashboard card is served by the integration and loaded once."""

from __future__ import annotations

import asyncio
import re
import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.core import HomeAssistant

from custom_components.selectra.card import (
    CARD_FILE,
    CARD_URL,
    _version,
    async_register_card,
)


async def test_card_is_served_and_loaded_once(hass: HomeAssistant) -> None:
    hass.http = SimpleNamespace(async_register_static_paths=AsyncMock())
    hass.config.components.add("frontend")

    with patch(
        "homeassistant.components.frontend.add_extra_js_url"
    ) as add_extra_js_url:
        await async_register_card(hass)
        await async_register_card(hass)

    hass.http.async_register_static_paths.assert_awaited_once()
    (config,) = hass.http.async_register_static_paths.await_args.args[0]
    assert config.url_path == CARD_URL
    assert config.path == str(CARD_FILE)
    add_extra_js_url.assert_called_once()
    assert add_extra_js_url.call_args.args[1].startswith(f"{CARD_URL}?v=")


def test_card_url_changes_with_the_card(tmp_path) -> None:
    """A changed card gets a new address, so browsers fetch it again."""
    card = tmp_path / "selectra-card.js"
    card.write_text("one")
    with patch("custom_components.selectra.card.CARD_FILE", card):
        first = _version()
        card.write_text("two")
        second = _version()

    assert first != second


async def test_no_card_without_a_frontend(hass: HomeAssistant) -> None:
    """Headless installs and tests have no web server to serve it from."""
    hass.http = None

    await async_register_card(hass)


def test_card_file_ships_with_the_integration() -> None:
    assert CARD_FILE.is_file()
    assert 'customElements.define("selectra-card"' in CARD_FILE.read_text(encoding="utf-8")


def test_dashboard_section_and_badge_ship_with_the_card() -> None:
    """Add dashboard, Create section and Add badge list Selectra from this one file."""
    card = CARD_FILE.read_text(encoding="utf-8")

    for element in (
        "ll-strategy-dashboard-selectra",
        "ll-strategy-section-selectra",
        "selectra-strategy-editor",
        "selectra-price-badge",
    ):
        assert f'customElements.define("{element}"' in card
    assert 'strategyType: "dashboard"' in card
    assert 'strategyType: "section"' in card
    assert "window.customBadges" in card
    # The tile feature: Edit tile → Features → Add feature lists it.
    assert 'customElements.define("selectra-price-bar"' in card
    assert "window.customCardFeatures" in card


async def test_entries_loading_together_register_the_card_once(
    hass: HomeAssistant,
) -> None:
    """Three contracts set up side by side must not register the path three times."""
    hass.http = SimpleNamespace(async_register_static_paths=AsyncMock())
    hass.config.components.add("frontend")

    with patch("homeassistant.components.frontend.add_extra_js_url"):
        await asyncio.gather(*(async_register_card(hass) for _ in range(3)))

    hass.http.async_register_static_paths.assert_awaited_once()


def test_every_card_text_is_in_every_language() -> None:
    """A text added in English only would show English to everyone else."""
    card = CARD_FILE.read_text(encoding="utf-8")
    for table in ("TEXT", "EXTRA"):
        block = card[card.index(f"const {table} = {{") : card.index("};", card.index(f"const {table} = {{"))]
        rows = re.findall(r"^  ([a-z]{2}): \{(.*)\},?$", block, re.MULTILINE)
        keys = {lang: set(re.findall(r'(\w+): "', body)) for lang, body in rows}
        assert len(keys) == 27, table
        for lang, found in keys.items():
            assert found == keys["en"], f"{table}.{lang}: {sorted(found ^ keys['en'])}"
    assert "negative_feed_in" in card


def test_card_logic_in_node() -> None:
    """Best time to run and price units, checked in the card's own JavaScript."""
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node.js is not installed")
    script = Path(__file__).parent / "js" / "card_logic.mjs"
    result = subprocess.run([node, str(script)], capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stdout + result.stderr
