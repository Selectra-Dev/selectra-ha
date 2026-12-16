"""The integration page: re-authenticate, Repairs and diagnostics.

What a user meets under Settings → Devices & services → Selectra when
something goes wrong, and what they attach to a GitHub issue.
"""

from __future__ import annotations

import json
from pathlib import Path
import re
from typing import Any
from unittest.mock import AsyncMock, patch

from homeassistant.components.repairs import repairs_flow_manager
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import issue_registry as ir
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.selectra import repairs
from custom_components.selectra.api import (
    SelectraAuthError,
    SelectraRateLimitError,
    SelectraRequalificationError,
    SelectraServerError,
)
from custom_components.selectra.const import (
    CONF_CATEGORY,
    CONF_MODE,
    CONF_QUALIFICATION_INPUTS,
    CONF_TOKEN,
    DOMAIN,
    MODE_FLAT,
)
from custom_components.selectra.coordinator import requalification_issue_id
from custom_components.selectra.diagnostics import async_get_config_entry_diagnostics

INPUTS = {"country_code": "fr", "postcode": "67000", "city_id": 4242, "offer_id": 166660}


def _entry(hass: HomeAssistant, title: str, token: str) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        title=title,
        data={
            CONF_TOKEN: token,
            CONF_QUALIFICATION_INPUTS: dict(INPUTS),
            CONF_MODE: MODE_FLAT,
            CONF_CATEGORY: "flat_rate",
        },
    )
    entry.add_to_hass(hass)
    return entry


def _client(flat_details: dict[str, Any], prices: dict[str, Any]) -> AsyncMock:
    client = AsyncMock()
    client.get_details = AsyncMock(return_value=flat_details)
    client.get_prices = AsyncMock(return_value=prices)
    return client


async def _setup_all(hass: HomeAssistant, client: AsyncMock) -> None:
    with patch(
        "custom_components.selectra.coordinator.SelectraApiClient",
        return_value=client,
    ):
        entry = hass.config_entries.async_entries(DOMAIN)[0]
        await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()


# --- Re-authenticate ---------------------------------------------------------


async def test_new_token_reaches_every_contract_that_shared_the_old_one(
    hass: HomeAssistant, flat_details, prices_without_feed_in
) -> None:
    """One token usually serves every contract: the user enters it once."""
    first = _entry(hass, "EDF - Tempo", "old-token")
    second = _entry(hass, "EDF - Base", "old-token")
    other = _entry(hass, "Engie - Elec", "someone-elses-token")
    client = _client(flat_details, prices_without_feed_in)
    await _setup_all(hass, client)

    # Both contracts on the old token asked to re-authenticate.
    first_flow = await first.start_reauth_flow(hass)
    await second.start_reauth_flow(hass)
    assert first_flow["step_id"] == "reauth_confirm"

    flow_client = AsyncMock()
    flow_client.qualify = AsyncMock(return_value={"done": False, "questions": []})
    with (
        patch("custom_components.selectra.config_flow.SelectraApiClient", return_value=flow_client),
        patch("custom_components.selectra.coordinator.SelectraApiClient", return_value=client),
    ):
        result = await hass.config_entries.flow.async_configure(
            first_flow["flow_id"], {CONF_TOKEN: "new-token"}
        )
        await hass.async_block_till_done()

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reauth_successful"
    assert first.data[CONF_TOKEN] == "new-token"
    assert second.data[CONF_TOKEN] == "new-token"
    assert other.data[CONF_TOKEN] == "someone-elses-token"
    # The answers stay as they were.
    assert first.data[CONF_QUALIFICATION_INPUTS] == INPUTS
    # The second contract's own request was closed: not asked twice.
    assert not [
        flow
        for flow in hass.config_entries.flow.async_progress_by_handler(DOMAIN)
        if flow["context"]["source"] == "reauth"
    ]


async def test_a_token_that_does_not_work_is_refused(
    hass: HomeAssistant, flat_details, prices_without_feed_in
) -> None:
    entry = _entry(hass, "EDF - Tempo", "old-token")
    await _setup_all(hass, _client(flat_details, prices_without_feed_in))
    flow = await entry.start_reauth_flow(hass)

    flow_client = AsyncMock()
    flow_client.qualify = AsyncMock(side_effect=SelectraAuthError("bad", status=401))
    with patch("custom_components.selectra.config_flow.SelectraApiClient", return_value=flow_client):
        result = await hass.config_entries.flow.async_configure(
            flow["flow_id"], {CONF_TOKEN: "still-wrong"}
        )

    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "invalid_auth"}
    assert entry.data[CONF_TOKEN] == "old-token"


# --- Repairs -----------------------------------------------------------------


async def test_a_contract_that_cannot_be_priced_gets_its_own_repairs_entry(
    hass: HomeAssistant, flat_details, prices_without_feed_in
) -> None:
    """One entry per contract, named after it, gone once prices are back."""
    entry = _entry(hass, "EDF - Tempo", "token")
    client = _client(flat_details, prices_without_feed_in)
    client.get_prices = AsyncMock(side_effect=SelectraRequalificationError("Your offer has ended."))
    await _setup_all(hass, client)

    issue = ir.async_get(hass).async_get_issue(DOMAIN, requalification_issue_id(entry.entry_id))
    assert issue is not None
    assert issue.is_fixable
    assert issue.translation_key == "requalification"
    assert issue.translation_placeholders["title"] == "EDF - Tempo"

    client.get_prices = AsyncMock(return_value=prices_without_feed_in)
    await hass.data[DOMAIN][entry.entry_id].async_refresh()
    await hass.async_block_till_done()

    assert ir.async_get(hass).async_get_issue(DOMAIN, requalification_issue_id(entry.entry_id)) is None


async def test_removing_the_contract_removes_its_repairs_entry(
    hass: HomeAssistant, flat_details, prices_without_feed_in
) -> None:
    entry = _entry(hass, "EDF - Tempo", "token")
    client = _client(flat_details, prices_without_feed_in)
    client.get_prices = AsyncMock(side_effect=SelectraRequalificationError("Your offer has ended."))
    await _setup_all(hass, client)

    await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()

    assert ir.async_get(hass).async_get_issue(DOMAIN, requalification_issue_id(entry.entry_id)) is None


async def test_fix_explains_why_then_points_to_reconfigure(
    hass: HomeAssistant, flat_details, prices_without_feed_in
) -> None:
    """Fix first says why; where Home Assistant cannot open Reconfigure itself, it says where it is."""
    assert await async_setup_component(hass, "repairs", {})
    entry = _entry(hass, "EDF - Tempo", "token")
    client = _client(flat_details, prices_without_feed_in)
    client.get_prices = AsyncMock(side_effect=SelectraRequalificationError("Your offer has ended."))
    await _setup_all(hass, client)
    manager = repairs_flow_manager(hass)

    # Opened the way the Fix button opens it: with the issue's own data.
    shown = await manager.async_init(
        DOMAIN, data={"issue_id": requalification_issue_id(entry.entry_id)}
    )
    assert shown["type"] is FlowResultType.FORM
    assert shown["step_id"] == "confirm"
    assert shown["description_placeholders"] == {
        "title": "EDF - Tempo",
        "reason": "Your offer has ended.",
    }

    with patch.object(repairs, "_CAN_HAND_OVER", False):
        result = await manager.async_configure(shown["flow_id"], {})
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_by_hand"


# --- Diagnostics -------------------------------------------------------------


async def test_diagnostics_leave_out_the_token_and_the_address(
    hass: HomeAssistant, flat_details, prices_without_feed_in
) -> None:
    """GitHub issues are public: nothing in the file may point to the user."""
    entry = _entry(hass, "EDF - Tempo", "secret-token")
    await _setup_all(hass, _client(flat_details, prices_without_feed_in))

    result = await async_get_config_entry_diagnostics(hass, entry)

    data = result["entry"]["data"]
    assert data[CONF_TOKEN] == "**REDACTED**"
    assert data[CONF_QUALIFICATION_INPUTS]["postcode"] == "**REDACTED**"
    assert data[CONF_QUALIFICATION_INPUTS]["city_id"] == "**REDACTED**"
    # What helps us find the problem stays.
    assert data[CONF_QUALIFICATION_INPUTS]["offer_id"] == 166660
    assert result["details"]["offer"]["provider_name"] == "Fixture Energy"
    assert result["coordinator"]["last_update_success"] is True
    assert result["data"]["prices"][0]["price"] == 0.2516
    assert "secret-token" not in repr(result)


# --- Errors in the user's language -------------------------------------------


async def test_a_token_that_stops_working_shows_a_translated_reason(
    hass: HomeAssistant, flat_details, prices_without_feed_in
) -> None:
    """The integration page tells why in the user's language, not in raw English."""
    entry = _entry(hass, "EDF - Tempo", "token")
    client = _client(flat_details, prices_without_feed_in)
    client.get_prices = AsyncMock(side_effect=SelectraAuthError("401", status=401))
    await _setup_all(hass, client)

    assert entry.state is ConfigEntryState.SETUP_ERROR
    assert entry.error_reason_translation_key == "auth_failed"
    # And Home Assistant asks for the new token.
    assert [
        flow
        for flow in hass.config_entries.flow.async_progress_by_handler(DOMAIN)
        if flow["context"]["source"] == "reauth"
    ]


async def test_update_failures_carry_a_translated_reason(
    hass: HomeAssistant, flat_details, prices_without_feed_in
) -> None:
    """Too many requests and an API outage are told in the user's language.

    Home Assistant 2026.3 and later show this reason on the integration page
    while it retries; earlier versions show a generic "retrying".
    """
    entry = _entry(hass, "EDF - Tempo", "token")
    client = _client(flat_details, prices_without_feed_in)
    await _setup_all(hass, client)
    coordinator = hass.data[DOMAIN][entry.entry_id]

    cases = [
        (SelectraRateLimitError("429", status=429, retry_after=60), "rate_limited", None),
        (SelectraServerError("503", status=503), "server_error", {"status": "503"}),
    ]
    for error, key, placeholders in cases:
        client.get_prices = AsyncMock(side_effect=error)
        with patch.object(coordinator, "_cached_prices", return_value=None):
            await coordinator.async_refresh()
        assert coordinator.last_exception.translation_domain == DOMAIN
        assert coordinator.last_exception.translation_key == key
        assert coordinator.last_exception.translation_placeholders == placeholders


def test_every_error_has_a_message_in_every_language() -> None:
    """A key raised without a text would show nothing at all."""
    root = Path(__file__).parent.parent / "custom_components" / "selectra"
    raised = set(re.findall(r'_failed\("(\w+)"', (root / "coordinator.py").read_text(encoding="utf-8")))
    raised.add("auth_failed")
    for path in [root / "strings.json", *sorted((root / "translations").glob("*.json"))]:
        messages = json.loads(path.read_text(encoding="utf-8"))["exceptions"]
        assert raised <= set(messages), path.name
