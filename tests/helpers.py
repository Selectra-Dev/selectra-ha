"""Helpers shared by the entity tests."""

from __future__ import annotations

from homeassistant.core import HomeAssistant, State
from homeassistant.helpers import entity_registry as er

from custom_components.selectra.const import DOMAIN


def selectra_state(hass: HomeAssistant, key: str) -> State | None:
    """The state of the Selectra entity whose unique ID is `<entry id>_<key>`.

    Entity IDs start with the device's name, which is the entry's title, so
    tests find an entity by what it is rather than by an ID that changes
    with the title and the language. None if no such entity was created.
    """
    for entity in er.async_get(hass).entities.values():
        if entity.platform == DOMAIN and entity.unique_id.partition("_")[2] == key:
            return hass.states.get(entity.entity_id)
    return None
