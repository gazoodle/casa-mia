"""A workaround for a Sonos fault: a Spotify song the speaker reaches by itself from a song
of the music library is cut off partway, and the speaker skips on by one song or two.

Measured on real speakers (2026-12-03 to 2026-12-08): every such Spotify song stopped 40
to 44 s in, twelve times out of twelve, while every other kind of move played through.
Nothing in Home Assistant asked for the skips. Sonos's forum has the same fault, with no
fix. What the trials of 2026-12-08 showed, each after a library song played whole:

- Touching the song makes the speaker give up on it within 2.5 s and skip on: starting it
  again 0.1 s or 1.3 s in, or seeking 5 s in to the same place.
- The song started again after that skip played on (65 s and 100 s watched, twice of
  twice).

So it looks as though the speaker's first fetch from Spotify after library music fails
and a later one works. When a speaker makes that move by itself (`pure.stumbled` says
when), Jukebox starts the song again at once, which makes the speaker give up on it there
and then, and starts it once more when the speaker skips on. You hear two or three seconds
of stumbling, then the song from its start. The listener runs for as long as Home
Assistant does, page open or not (RULE FOUR: the speakers' own state changes, never a
timer).
"""

from __future__ import annotations

import logging
import time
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

# How long after the first start a move off the song is taken as the speaker giving up
# on it. It gave up 1.9 s and 2.3 s after (measured).
# ponytail: a Next pressed in these seconds is undone once. Look in `feed.asks` for a
# request if that is ever met.
GIVES_UP_WITHIN = 6.0


class Stumble:
    def __init__(
        self, hass: HomeAssistant, rooms: Callable[[], frozenset[str]]
    ) -> None:
        self.hass = hass
        self._rooms = rooms
        # Speakers whose song was started again and may yet be given up on: the song's
        # number and when that stops being expected. A lease: it lapses by the clock.
        self._started: dict[str, tuple[int, float]] = {}
        hass.bus.async_listen(EVENT_STATE_CHANGED, self._heard, event_filter=self._ours)

    @callback
    def _ours(self, data: Mapping[str, Any]) -> bool:
        return data[ATTR_ENTITY_ID] in self._rooms()

    @callback
    def _heard(self, event: Event[EventStateChangedData]) -> None:
        was, now = event.data["old_state"], event.data["new_state"]
        if was is None or now is None:
            return
        entity, room = now.entity_id, room_name(self.hass, now.entity_id)

        # The speaker gave up on the song started again: start it once more.
        song, until = self._started.get(entity, (0, 0.0))
        place = now.attributes.get("queue_position")
        if song and isinstance(place, int) and place != song:
            del self._started[entity]
            if time.monotonic() < until:
                _LOGGER.info(
                    "%s gave up on song %s, as expected: starting it again", room, song
                )
                self._start(entity, song)
                return

        song = stumbled(
            entity,
            (was.state, was.attributes),
            (now.state, now.attributes),
            now.last_updated,
        )
        if song is not None:
            _LOGGER.info(
                "%s went on by itself from a library song to “%s” from Spotify, which "
                "Sonos cuts off partway: starting it again (song %s)",
                room,
                now.attributes.get("media_title"),
                song,
            )
            self._started[entity] = (song, time.monotonic() + GIVES_UP_WITHIN)
            self._start(entity, song)

    def _start(self, entity: str, song: int) -> None:
        self.hass.async_create_background_task(
            self._again(entity, song), f"{DOMAIN} start again {entity}"
        )

    async def _again(self, entity: str, song: int) -> None:
        try:
            await self.hass.services.async_call(
                SONOS,
                "play_queue",
                {ATTR_ENTITY_ID: entity, "queue_position": song - 1},
                blocking=True,
            )
        except HomeAssistantError as err:
            _LOGGER.warning(
                "%s: song %s couldn't be started again, so Sonos may cut it off: %s",
                room_name(self.hass, entity),
                song,
                err,
            )
