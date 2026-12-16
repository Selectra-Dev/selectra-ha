"""Repairs: a contract that can no longer be priced, fixed by reconfiguring it."""

from __future__ import annotations

import inspect
from typing import Any

from homeassistant import data_entry_flow
from homeassistant.components.repairs import RepairsFlow
from homeassistant.config_entries import SOURCE_RECONFIGURE
from homeassistant.core import HomeAssistant

from .const import DOMAIN

# Home Assistant 2026.3 and later can carry the user straight on from a
# Repairs entry into the Reconfigure screen; earlier versions cannot.
_CAN_HAND_OVER = "next_flow" in inspect.signature(RepairsFlow.async_create_entry).parameters


class RequalificationRepairFlow(RepairsFlow):
    """Explain why the contract stopped, then open Reconfigure."""

    def __init__(self, entry_id: str, reason: str) -> None:
        self._entry_id = entry_id
        self._reason = reason

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> data_entry_flow.FlowResult:
        """Home Assistant opens a fix with the issue's data, not an answer."""
        return await self.async_step_confirm()

    async def async_step_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> data_entry_flow.FlowResult:
        entry = self.hass.config_entries.async_get_entry(self._entry_id)
        if entry is None:
            # The contract was deleted meanwhile: nothing left to fix.
            return self.async_create_entry(data={})

        if user_input is None:
            return self.async_show_form(
                step_id="confirm",
                description_placeholders={"title": entry.title, "reason": self._reason},
            )

        if not _CAN_HAND_OVER:
            return self.async_abort(
                reason="reconfigure_by_hand",
                description_placeholders={"title": entry.title},
            )

        from homeassistant.components.repairs.const import FlowType

        result = await self.hass.config_entries.flow.async_init(
            DOMAIN,
            context={"source": SOURCE_RECONFIGURE, "entry_id": entry.entry_id},
        )
        # Finishing here closes the Repairs entry. Should the user leave
        # Reconfigure halfway, the next hourly check raises it again.
        return self.async_create_entry(
            data={}, next_flow=(FlowType.CONFIG_FLOW, result["flow_id"])
        )


async def async_create_fix_flow(
    hass: HomeAssistant, issue_id: str, data: dict[str, Any] | None
) -> RepairsFlow:
    """The flow behind a Selectra entry's Fix button."""
    data = data or {}
    return RequalificationRepairFlow(data["entry_id"], str(data.get("reason", "")))
