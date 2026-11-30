"""Jukebox's sensors. The Last announcement sensor: whether the last one played in every room it was meant
for, in some, or in none, with each room's result. It is where a speaker that didn't
play shows on a dashboard, and what Sensor Watch or an automation can watch. Changes put
back, by the party lock; and Playlists copied, the copy of the Sonos playlists.

On the Spotify device, Jukebox's requests to Spotify (spotify.py): today's, the last 24
hours', each kind's since the record began and those held back during a wait, which
Home Assistant's statistics show by the hour and the day; and the Last refusal, with
what had been asked of Spotify when it refused."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from datetime import datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from . import last_id, pure, spotify
from .announce import Jukebox, room_name
from .kept import Kept
from .number import device
from .page import FEED
from .party import Parties


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    feed = hass.data[FEED]
    use = await spotify.of(hass).ready()
    async_add_entities(
        [
            LastAnnouncement(entry),
            PutBack(entry, feed.parties),
            PlaylistsCopied(entry, feed.kept),
            *_counted(entry, use),
            LastRefusal(entry, use),
        ]
    )


def _counted(entry: ConfigEntry, use: spotify.Use) -> Iterator[Counted]:
    """The Spotify device's counts. Today's starts again at midnight; each kind's and
    the held back only ever grow, so the statistics give them by the hour and the day."""
    rising, now = SensorStateClass.TOTAL_INCREASING, SensorStateClass.MEASUREMENT
    yield Counted(entry, use, "today", lambda use: use.today, rising)
    yield Counted(entry, use, "day", lambda use: use.day, now)
    for kind in spotify.KINDS:
        yield Counted(entry, use, kind, lambda use, k=kind: use.totals[k], rising, True)
    yield Counted(entry, use, "held", lambda use: use.held, rising, True)


class LastAnnouncement(SensorEntity):
    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_translation_key = "last"
    _attr_icon = "mdi:bullhorn-outline"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = [pure.ALL, pure.PARTLY, pure.NOTHING]

    def __init__(self, entry: ConfigEntry) -> None:
        self.jukebox: Jukebox = entry.runtime_data
        self._attr_unique_id = last_id(entry)
        self._attr_device_info = device(entry)

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self.jukebox.listen(self.async_write_ha_state))

    @property
    def native_value(self) -> str | None:
        return self.jukebox.last["result"] if self.jukebox.last else None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        last = self.jukebox.last
        if last is None:
            return None
        return {
            "said": last["said"],
            "at": last["at"],
            "rooms": {
                room_name(self.hass, player): room["result"]
                for player, room in last["rooms"].items()
            },
        }


class PutBack(SensorEntity):
    """How many changes the party lock has put back since Home Assistant started, with
    the last one. A number that climbs during a party says someone keeps trying."""

    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_translation_key = "put_back"
    _attr_icon = "mdi:undo-variant"

    def __init__(self, entry: ConfigEntry, parties: Parties) -> None:
        self.parties = parties
        self._attr_unique_id = f"{entry.entry_id}_put_back"
        self._attr_device_info = device(entry)

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self.parties.listen(self.async_write_ha_state))

    @property
    def native_value(self) -> int:
        return self.parties.put_back

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        return self.parties.last


class PlaylistsCopied(SensorEntity):
    """When the Sonos playlists were last copied into Home Assistant's storage
    (kept.py), with how many there are, and why the last try failed if it did. They are
    copied in full every day, so a time more than a day old says the copying has
    stopped."""

    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_translation_key = "playlists"
    _attr_icon = "mdi:playlist-check"
    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, entry: ConfigEntry, kept: Kept) -> None:
        self.kept = kept
        self._attr_unique_id = f"{entry.entry_id}_playlists"
        self._attr_device_info = device(entry)

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self.kept.listen(self.async_write_ha_state))

    @property
    def native_value(self) -> datetime | None:
        copied = self.kept.data["copied"]
        return dt_util.parse_datetime(copied) if copied else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return self.kept.counts()


class OnSpotify(SensorEntity):
    """A sensor of the Spotify device, written at each change to the record of
    Jukebox's requests (spotify.Use), and as time moves it on."""

    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_icon = "mdi:spotify"

    def __init__(self, entry: ConfigEntry, use: spotify.Use, key: str) -> None:
        self.use = use
        self._attr_translation_key = f"spotify_{key}"
        self._attr_unique_id = f"{entry.entry_id}_spotify_{key}"
        self._attr_device_info = spotify.device(entry)

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self.use.listen(self.async_write_ha_state))


class Counted(OnSpotify):
    """A count of Jukebox's requests to Spotify."""

    _attr_native_unit_of_measurement = "requests"

    def __init__(
        self,
        entry: ConfigEntry,
        use: spotify.Use,
        key: str,
        count: Callable[[spotify.Use], int],
        state_class: SensorStateClass,
        diagnostic: bool = False,
    ) -> None:
        super().__init__(entry, use, key)
        self._count = count
        self._attr_state_class = state_class
        if diagnostic:
            self._attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def native_value(self) -> int:
        return self._count(self.use)


class LastRefusal(OnSpotify):
    """When Spotify last refused a request for too many, with its reason, its wait,
    and how many requests had been made over the spans its limits might be counted
    over. Its history is the list of refusals."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, entry: ConfigEntry, use: spotify.Use) -> None:
        super().__init__(entry, use, "refused")

    @property
    def native_value(self) -> datetime | None:
        refused = self.use.refused
        return dt_util.parse_datetime(refused["refused_at"]) if refused else None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        refused = self.use.refused
        return (
            {k: v for k, v in refused.items() if k != "refused_at"} if refused else None
        )
