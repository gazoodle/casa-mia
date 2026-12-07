"""A workaround for a Sonos fault: a Spotify song the speaker reaches by itself from a song
of the music library is cut off partway, and the speaker skips on by one song or two.

Measured on a real speaker (2026-12-03 and 2026-12-07): every such Spotify song stopped
41 to 44 s in, nine times out of nine, while every other kind of move played through,
and the same song started by hand ("play song N") played whole every time. Nothing in
Home Assistant asked for the skips. Sonos's forum has the same fault, with no fix.

So when a speaker makes that move by itself, Jukebox starts the song again at once, by
hand, as "play song N" does (`pure.stumbled` says when). The listener runs for as long as
Home Assistant does, page open or not (RULE FOUR: the speakers' own state changes, never
a timer).
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Mapping
from typing import Any

from homeassistant.const import ATTR_ENTITY_ID, EVENT_STATE_CHANGED
from homeassistant.core import Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError

from .announce import room_name
from .const import DOMAIN
from .pure import stumbled

_LOGGER = logging.getLogger(__name__)
SONOS = "sonos"


class Stumble:
    def __init__(
        self, hass: HomeAssistant, rooms: Callable[[], frozenset[str]]
    ) -> None:
        self.hass = hass
        self._rooms = rooms
        hass.bus.async_listen(EVENT_STATE_CHANGED, self._heard, event_filter=self._ours)

    @callback
    def _ours(self, data: Mapping[str, Any]) -> bool:
        return data[ATTR_ENTITY_ID] in self._rooms()

    @callback
    def _heard(self, event: Event[EventStateChangedData]) -> None:
        was, now = event.data["old_state"], event.data["new_state"]
        if was is None or now is None:
            return
        song = stumbled(
            now.entity_id, (was.state, was.attributes), (now.state, now.attributes)
        )
        if song is not None:
            self.hass.async_create_background_task(
                self._again(
                    now.entity_id, song, str(now.attributes.get("media_title"))
                ),
                f"{DOMAIN} start again {now.entity_id}",
            )

    async def _again(self, entity: str, song: int, title: str) -> None:
        room = room_name(self.hass, entity)
        _LOGGER.info(
            "%s went on by itself from a library song to “%s” from Spotify, which "
            "Sonos cuts off partway: starting it again (song %s)",
            room,
            title,
            song,
        )
        try:
            await self.hass.services.async_call(
                SONOS,
                "play_queue",
                {ATTR_ENTITY_ID: entity, "queue_position": song - 1},
                blocking=True,
            )
        except HomeAssistantError as err:
            _LOGGER.warning(
                "%s: “%s” couldn't be started again, so Sonos may cut it off: %s",
                room,
                title,
                err,
            )
