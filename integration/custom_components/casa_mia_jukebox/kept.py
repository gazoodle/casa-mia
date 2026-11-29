"""A copy of every Sonos playlist, kept in Home Assistant's own storage
(`.storage/casa_mia_jukebox.playlists`) so that Home Assistant's backups hold them (owner,
2026-11-29). It is what a playlist could later be put back from, and what a search says
each song it finds is in. Not in the integration's own folder: the Casa Mia app writes
that afresh at every start.

The speaker keeps one change number for all its playlists (`SQ:`'s UpdateID), and it
moves with every change to any of them, from any app: a song added to a playlist and
taken out again moved it by one each time (a real speaker, 2026-11-29). Reading it took
0.1 s there, where reading every playlist took 2.5 s, and no less asked in parallel, as
the speaker answers one request at a time. So the number is read with each search, and
the playlists only when it has moved; again after Jukebox changes one; and in full once
a day and when Home Assistant starts (the owner's choice), whatever the number says, so
a change it missed is copied within a day.

A copy that followed the speaker exactly would protect nothing: a playlist emptied by
mistake would be emptied here too. So each playlist keeps the versions it had before
this one (EARLIER), and one deleted from Sonos stays, with when it went.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator, Callable, Iterable
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Any
from xml.etree.ElementTree import ParseError, fromstring

import aiohttp
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers.start import async_at_started
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from . import upnp
from .announce import address
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)
# How many versions of a playlist are kept from before its current one.
EARLIER = 5
# When the daily copy is made: an hour nobody is choosing music.
DAILY = {"hour": 4, "minute": 0, "second": 0}
# How many of a playlist's first songs its tile's pictures are chosen from (art.tiled).
FIRST = 16

# One song as kept: its address, and the speaker's own description of it.
Song = dict[str, str]


def _addresses(songs: list[Song]) -> list[str]:
    return [song["uri"] for song in songs]


def merge(
    kept: list[dict[str, Any]], read: dict[str, tuple[str, list[Song]]], at: str
) -> list[str]:
    """Fold a reading of the speaker's playlists (each one's id: its title and songs)
    into the copy `kept`, and say what changed, for the log.

    A playlist whose title or songs differ gets a new version. Its descriptions alone
    changing doesn't make one: the speaker fills a song's details in itself once the
    library is indexed again, and they are only brought up to date. A playlist no
    longer there is marked gone and kept. Sonos can give a deleted playlist's id to a
    new one, so a gone playlist is never matched again: the new one is a new record."""
    waiting = dict(read)
    said = []

    for record in kept:
        if record["gone"]:
            continue
        now = record["versions"][-1]
        if record["id"] not in waiting:
            record["gone"] = at
            said.append(f"{now['title']} was deleted")
            continue
        title, songs = waiting.pop(record["id"])
        if (title, _addresses(songs)) == (now["title"], _addresses(now["songs"])):
            now["songs"] = songs
            continue
        version = {"at": at, "title": title, "songs": songs}
        record["versions"] = [*record["versions"], version][-1 - EARLIER :]
        said.append(f"{title} changed")

    for id, (title, songs) in waiting.items():
        version = {"at": at, "title": title, "songs": songs}
        kept.append({"id": id, "gone": None, "versions": [version]})
        said.append(f"{title} is new")
    return said


def holding(kept: list[dict[str, Any]]) -> dict[str, list[str]]:
    """Each song in a playlist now, by `upnp.same`: the playlists it is in, by title,
    in alphabetical order."""
    held: dict[str, set[str]] = {}
    for record in kept:
        if record["gone"]:
            continue
        now = record["versions"][-1]
        for song in now["songs"]:
            held.setdefault(upnp.same(song["uri"]), set()).add(now["title"])
    return {song: sorted(titles, key=str.casefold) for song, titles in held.items()}


# A picture for a tile: the speaker's own address for it, and its song's artist and
# album, which it is known by (art.Pictures.shown).
Picture = tuple[str, str, str]


def tiles(kept: list[dict[str, Any]]) -> dict[str, list[Picture]]:
    """Each playlist's pictures for its tile (art.tiled), by its id: the speaker's own
    picture of each album among its first songs, one for each album, in order. Every
    song has a picture address of its own, even two of one album, so they are told
    apart by the album. Made from the copy once for each reading of it, where the
    speaker had been asked about every playlist each time the favourites were shown
    (owner, 2026-11-29: "only do it once")."""
    found = {}
    for record in kept:
        if record["gone"]:
            continue
        pictures: dict[str, Picture] = {}
        for song in record["versions"][-1]["songs"][:FIRST]:
            try:
                item = next(iter(fromstring(song["about"])), None)
            except ParseError:
                continue
            if item is None:
                continue
            if picture := item.findtext(f"{upnp.UPNP}albumArtURI"):
                album = item.findtext(f"{upnp.UPNP}album") or ""
                artist = item.findtext(f"{upnp.DC}creator") or ""
                pictures.setdefault(album or picture, (picture, artist, album))
        found[record["id"]] = list(pictures.values())
    return found


class Kept:
    """The copy: read from storage at the start, and kept current from a speaker."""

    def __init__(self, hass: HomeAssistant, rooms: Callable[[], Iterable[str]]) -> None:
        self.hass = hass
        # The Sonos players. Any one that answers will do: the playlists are the
        # house's, not a room's.
        self._rooms = rooms
        # The room whose speaker the copy was last read from or checked with. The
        # playlists' pictures are fetched from it, since it listed them (art.tiled).
        self.room = ""
        self._store: Store[dict[str, Any]] = Store(hass, 1, f"{DOMAIN}.playlists")
        # The change number the copy was read at, when it was read, and the playlists.
        self.data: dict[str, Any] = {"changed": None, "copied": None, "playlists": []}
        # Worked out from the copy once for each reading of it: the playlists each
        # song is in, and each playlist's pictures for its tile.
        self._held: dict[str, list[str]] = {}
        self._tiles: dict[str, list[Picture]] = {}
        # Why the last reading failed, until one succeeds: the sensor shows it.
        self.why: str | None = None
        # One reading at a time: a search made during a copy waits for it.
        self._lock = asyncio.Lock()
        self._heard: list[Callable[[], None]] = []

    async def start(self) -> Callable[[], None]:
        """Read the copy from storage. Then copy in full once a day, and once when Home
        Assistant has started, but not when Jukebox is only set up again in one that
        is running (a change of its options). Gives what stops that."""
        self.data = await self._store.async_load() or self.data
        self._worked_out()

        stops = [async_track_time_change(self.hass, self._daily, **DAILY)]
        if not self.hass.is_running:
            stops.append(async_at_started(self.hass, self._daily))

        def stop() -> None:
            for each in stops:
                each()

        return stop

    @callback
    def _daily(self, _when: datetime | HomeAssistant) -> None:
        self.hass.async_create_background_task(
            self.copy(), "Jukebox: copying the Sonos playlists"
        )

    def listen(self, heard: Callable[[], None]) -> Callable[[], None]:
        """Call `heard` whenever the copy is read again, or a reading fails."""
        self._heard.append(heard)
        return lambda: self._heard.remove(heard)

    def of(self, address: str) -> list[str]:
        """The playlists a song is in, by its address, as of the last reading."""
        return self._held.get(upnp.same(address), [])

    def pictures(self, playlist: str) -> list[Picture]:
        """A playlist's pictures for its tile, as the speaker addresses them, each with
        its song's artist and album."""
        return self._tiles.get(playlist, [])

    def _worked_out(self) -> None:
        self._held = holding(self.data["playlists"])
        self._tiles = tiles(self.data["playlists"])

    def counts(self) -> dict[str, Any]:
        """What the copy holds, and why the last reading failed: for the sensor."""
        live = [r for r in self.data["playlists"] if not r["gone"]]
        return {
            "playlists": len(live),
            "songs": sum(len(r["versions"][-1]["songs"]) for r in live),
            "deleted": len(self.data["playlists"]) - len(live),
            "problem": self.why,
        }

    async def current(self) -> str | None:
        """Make the copy the speaker's playlists as they are now, read again only if
        its change number has moved. None when it is; otherwise why it couldn't be."""
        return await self._reading(full=False)

    async def copy(self) -> str | None:
        """Read every playlist again, whatever the change number says."""
        return await self._reading(full=True)

    def later(self) -> None:
        """Bring the copy up to date after Jukebox changed a playlist, without holding
        up the answer to the change."""
        self.hass.async_create_background_task(
            self.current(), "Jukebox: copying a changed playlist"
        )

    @asynccontextmanager
    async def own(self) -> AsyncIterator[None]:
        """Around Jukebox making or deleting a playlist of its own (upnp.COPIES), which
        the copy leaves out. That moves the change number as any change does, and every
        playlist was read again for nothing: twice for each favourite played, when the
        queue was kept to put back (undo.py) and when that copy went. So if the copy
        was current before, it is taken as current after. A change from another app at
        the same moment is copied with the daily copy."""
        async with self._lock:
            before = await self._changes()
            yield
            if before is not None and before == self.data["changed"]:
                self.data["changed"] = await self._changes()

    async def _changes(self) -> int | None:
        """The change number, or None when no speaker answers: the next reading then
        reads every playlist, and says why if it can't."""
        try:
            return await upnp.changes(*self._speaker(), upnp.SAVED_QUEUES)
        except HomeAssistantError:
            return None

    async def _reading(self, full: bool) -> str | None:
        try:
            async with self._lock:
                session, host = self._speaker()
                changed = await upnp.changes(session, host, upnp.SAVED_QUEUES)
                if full or changed != self.data["changed"]:
                    await self._read(session, host, changed)
                elif not self.why:
                    return None
        except HomeAssistantError as err:
            self.why = str(err)
            _LOGGER.warning("The Sonos playlists couldn't be copied: %s", err)
            self._tell()
            return self.why
        self.why = None
        self._tell()
        return None

    def _speaker(self) -> tuple[aiohttp.ClientSession, str]:
        for room in sorted(self._rooms()):
            state = self.hass.states.get(room)
            answering = state is not None and state.state != STATE_UNAVAILABLE
            if answering and (host := address(self.hass, room)):
                self.room = room
                return async_get_clientsession(self.hass), host
        raise HomeAssistantError(
            "No Sonos speaker is answering, and the playlists are read from one"
        )

    async def _read(
        self, session: aiohttp.ClientSession, host: str, changed: int
    ) -> None:
        """Every playlist, as the speaker has it now, folded into the copy and saved.
        The change number was read first, so a change made while this reads is read
        again next time."""
        read: dict[str, tuple[str, list[Song]]] = {}
        for playlist in await upnp.playlists(session, host):
            # Jukebox's own copies of a queue come and go: not the house's playlists.
            if playlist["title"].startswith(upnp.COPIES):
                continue
            songs, total = await upnp.for_keeping(session, host, playlist["id"])
            if total > len(songs):
                _LOGGER.warning(
                    "Only the first %d of the %d songs of %s are copied",
                    len(songs),
                    total,
                    playlist["title"],
                )
            read[playlist["id"]] = (playlist["title"], songs)

        at = dt_util.utcnow().isoformat()
        said = merge(self.data["playlists"], read, at)
        self.data.update(changed=changed, copied=at)
        await self._store.async_save(self.data)
        self._worked_out()
        _LOGGER.info(
            "Copied the Sonos playlists: %d, with %d songs; %s",
            len(read),
            sum(len(songs) for _, songs in read.values()),
            "; ".join(said) or "none changed",
        )

    def _tell(self) -> None:
        for heard in list(self._heard):
            heard()
