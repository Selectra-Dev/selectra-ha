"""The "Avoid peak hours" blueprint, run by Home Assistant itself."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import async_mock_service

BLUEPRINT = (
    Path(__file__).parent.parent
    / "blueprints"
    / "automation"
    / "selectra"
    / "avoid_peak_hours.yaml"
)

PLANNED_RUN = "binary_sensor.edf_tempo_planned_run"
PEAK_NOW = "binary_sensor.utility_critical_peak_now"
PRICE = "sensor.edf_tempo_current_price"
PLUG = "switch.dishwasher"
HEATING = "climate.living_room"
COOLING = "climate.bedroom"
AUTO = "climate.office"
TANK = "water_heater.tank"
SNAPSHOT = "scene.selectra_avoid_peak_avoid_peak_test"


async def _set_up(hass: HomeAssistant, **inputs) -> dict[str, list]:
    """Install the blueprint, start one automation from it, record its actions."""
    target = Path(hass.config.path("blueprints/automation/selectra"))
    target.mkdir(parents=True, exist_ok=True)
    shutil.copy(BLUEPRINT, target / BLUEPRINT.name)

    hass.states.async_set(PLANNED_RUN, "on")
    hass.states.async_set(PEAK_NOW, "off")
    hass.states.async_set(PRICE, "0.25")
    hass.states.async_set(PLUG, "on")
    hass.states.async_set(
        HEATING, "heat", {"temperature": 21, "hvac_modes": ["heat", "off"]}
    )
    hass.states.async_set(
        COOLING, "cool", {"temperature": 24, "hvac_modes": ["cool", "off"]}
    )
    hass.states.async_set(
        AUTO, "heat_cool", {"target_temp_low": 20, "target_temp_high": 25}
    )
    hass.states.async_set(
        TANK,
        "electric",
        {"operation_mode": "electric", "operation_list": ["eco", "electric"]},
    )

    calls = {
        "switch_off": async_mock_service(hass, "switch", "turn_off"),
        "switch_on": async_mock_service(hass, "switch", "turn_on"),
        "temperature": async_mock_service(hass, "climate", "set_temperature"),
        "hvac_mode": async_mock_service(hass, "climate", "set_hvac_mode"),
        "water_mode": async_mock_service(hass, "water_heater", "set_operation_mode"),
        "notify": async_mock_service(hass, "notify", "mobile_app_phone"),
    }

    assert await async_setup_component(hass, "scene", {})
    assert await async_setup_component(
        hass,
        "automation",
        {
            "automation": {
                "id": "avoid_peak_test",
                "use_blueprint": {
                    "path": "selectra/avoid_peak_hours.yaml",
                    "input": {
                        "peak_sensor": PEAK_NOW,
                        "planned_run_sensor": PLANNED_RUN,
                        "price_sensor": PRICE,
                        "switches": [PLUG],
                        "thermostats": [HEATING, COOLING, AUTO],
                        "water_heaters": [TANK],
                        "notify_action": "notify.mobile_app_phone",
                        **inputs,
                    },
                },
            }
        },
    )
    await hass.async_block_till_done()
    return calls


async def test_outside_chosen_hours_switches_off_and_puts_everything_back(
    hass: HomeAssistant,
) -> None:
    calls = await _set_up(hass, signal="outside_hours")

    hass.states.async_set(PLANNED_RUN, "off")
    await hass.async_block_till_done()

    assert [c.data["entity_id"] for c in calls["switch_off"]] == [[PLUG]]
    temperatures = {
        c.data["entity_id"][0]: c.data.get("temperature")
        or (c.data["target_temp_low"], c.data["target_temp_high"])
        for c in calls["temperature"]
    }
    # Heating goes down, cooling goes up, and on auto the range widens.
    assert temperatures == {HEATING: 19.0, COOLING: 26.0, AUTO: (18.0, 27.0)}
    assert calls["water_mode"][0].data["operation_mode"] == "eco"
    assert calls["notify"][0].data["title"] == "Peak hours started"
    assert hass.states.get(SNAPSHOT) is not None

    # What the devices report once they followed the actions.
    hass.states.async_set(PLUG, "off")
    hass.states.async_set(HEATING, "heat", {"temperature": 19})
    hass.states.async_set(
        AUTO, "heat_cool", {"target_temp_low": 18, "target_temp_high": 27}
    )
    calls["temperature"].clear()

    hass.states.async_set(PLANNED_RUN, "on")
    await hass.async_block_till_done()

    assert [c.data["entity_id"] for c in calls["switch_on"]] == [PLUG]
    restored = {c.data["entity_id"]: c.data for c in calls["temperature"]}
    assert restored[HEATING]["temperature"] == 21
    assert (restored[AUTO]["target_temp_low"], restored[AUTO]["target_temp_high"]) == (
        20,
        25,
    )
    assert calls["notify"][-1].data["title"] == "Peak hours over"
    assert hass.states.get(SNAPSHOT) is None


async def test_price_above_the_amount(hass: HomeAssistant) -> None:
    calls = await _set_up(hass, signal="price_above", price_limit=0.3)

    hass.states.async_set(PRICE, "0.29")
    await hass.async_block_till_done()
    assert calls["switch_off"] == []

    hass.states.async_set(PRICE, "0.35")
    await hass.async_block_till_done()
    assert len(calls["switch_off"]) == 1
    hass.states.async_set(PLUG, "off")

    # Losing the price is not the end of the expensive period.
    hass.states.async_set(PRICE, "unavailable")
    await hass.async_block_till_done()
    assert calls["switch_on"] == []
    assert hass.states.get(SNAPSHOT) is not None

    hass.states.async_set(PRICE, "0.20")
    await hass.async_block_till_done()
    assert len(calls["switch_on"]) == 1


async def test_peak_event_and_the_other_signals_ignored(hass: HomeAssistant) -> None:
    calls = await _set_up(hass, signal="peak_event")

    # Only the chosen signal counts.
    hass.states.async_set(PLANNED_RUN, "off")
    hass.states.async_set(PRICE, "5")
    await hass.async_block_till_done()
    assert calls["switch_off"] == []

    hass.states.async_set(PEAK_NOW, "on")
    await hass.async_block_till_done()
    assert len(calls["switch_off"]) == 1


async def test_water_heater_without_eco_mode_is_left_alone(
    hass: HomeAssistant,
) -> None:
    calls = await _set_up(hass, signal="outside_hours", notify_action="")
    hass.states.async_set(
        TANK, "electric", {"operation_mode": "electric", "operation_list": ["electric"]}
    )

    hass.states.async_set(PLANNED_RUN, "off")
    await hass.async_block_till_done()

    assert calls["water_mode"] == []
    assert calls["notify"] == []
    assert len(calls["switch_off"]) == 1


@pytest.mark.parametrize("missing", ["switches", "thermostats", "water_heaters"])
async def test_each_kind_of_device_is_optional(
    hass: HomeAssistant, missing: str
) -> None:
    calls = await _set_up(hass, signal="outside_hours", **{missing: []})

    hass.states.async_set(PLANNED_RUN, "off")
    await hass.async_block_till_done()

    assert hass.states.get(SNAPSHOT) is not None
    assert calls["notify"][0].data["title"] == "Peak hours started"
