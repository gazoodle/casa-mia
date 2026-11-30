"""The Party binary sensor: on while the party lock is on for any group of rooms
(party.py). It is what an automation follows to turn on a disco ball and the lights.

Asked to wait, on the Spotify device: a problem while Spotify has asked Jukebox to wait
before asking for any kind of request (spotify.py), off by itself when the waits are
over. It is how a wait is seen on a dashboard and by Sensor Watch, not only in a search
that fails."""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import spotify
from .number import device
from .page import FEED
from .party import Parties


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    use = await spotify.of(hass).ready()
    async_add_entities([Party(entry, hass.data[FEED].parties), AskedToWait(entry, use)])


class AskedToWait(BinarySensorEntity):
    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_translation_key = "spotify_waiting"
    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    def __init__(self, entry: ConfigEntry, use: spotify.Use) -> None:
        self.use = use
        self._attr_unique_id = f"{entry.entry_id}_spotify_waiting"
        self._attr_device_info = spotify.device(entry)

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self.use.listen(self.async_write_ha_state))

    @property
    def is_on(self) -> bool:
        return bool(self.use.holding_back)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        # While it waits: what is held back, and the longest wait's end, reason,
        # Retry-After, refusal time and the kind refused.
        wait = self.use.wait
        return {**wait, "holding_back": self.use.holding_back} if wait else None


class Party(BinarySensorEntity):
    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_translation_key = "party"
    _attr_icon = "mdi:party-popper"

    def __init__(self, entry: ConfigEntry, parties: Parties) -> None:
        self.parties = parties
        self._attr_unique_id = f"{entry.entry_id}_party"
        self._attr_device_info = device(entry)

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self.parties.listen(self.async_write_ha_state))

    @property
    def is_on(self) -> bool:
        return bool(self.parties.rooms)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        # Each party's rooms, so an automation can act for one room and not another.
        return {"rooms": self.parties.rooms}
