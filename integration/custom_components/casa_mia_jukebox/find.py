"""Finding music to play: searching the Sonos music library and Spotify together, and
browsing what a speaker can play.

The library is searched and browsed through Home Assistant's Sonos integration. Spotify
is searched, and an album, a playlist or an artist of its opened (`opened`), with
Jukebox's own sign-in (config_flow.py), on Spotify's public Web API, each request
through spotify.py, which counts it and holds it back during a wait. A thing of
Spotify's is given Spotify's own name for it (`spotify:album:…`), which Sonos plays as a
share link through the Spotify account linked to it, honouring where in the queue it
should go. Home Assistant's Spotify integration isn't needed (owner, 2026-11-29: it was
installed for Jukebox alone, and its requests, among them a poll every 30 seconds, count
against the same quota of Spotify's as Jukebox's own).

One source failing never hides the other: each comes back with its results, or the
reason there are none.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable
from typing import Any

from homeassistant.const import ATTR_ENTITY_ID
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.storage import Store

from . import cover, playable
from .const import DOMAIN
from .spotify import API, Waiting, asked, waiting

_LOGGER = logging.getLogger(__name__)
PLAYER = "media_player"
SEARCH = f"{API}/search"
LIBRARY_NAME = "Music library"
SPOTIFY_NAME = "Spotify"
# What Sonos keeps the favourites under, which have a tab of their own on the page.
FAVOURITES = "favorites"
# What the library is searched for, and the heading each is shown under.
LIBRARY = (("track", "Songs"), ("album", "Albums"), ("artist", "Artists"))
# How many of each a search shows. Spotify refuses a request for more than 10 of a kind
# (owner's box, 2026-11-23: "limit must be between 1 and 10").
EACH = 20
SPOTIFY_EACH = 10
# How many of an artist's albums and singles are shown when it is opened. Spotify sends
# 10 at a time, each page a request of its own.
# ponytail: the first 50; ask for the rest when one opened is seen to be cut short.
ARTIST_ALBUMS = 50


async def ask(hass: HomeAssistant, entity: str, service: str, **what: Any) -> dict:
    """What one of Home Assistant's media player actions answers for a speaker: its
    browsing of a place, or a search."""
    answer = await hass.services.async_call(
        PLAYER,
        service,
        {ATTR_ENTITY_ID: entity, **what},
        blocking=True,
        return_response=True,
    )
    found: Any = (answer or {}).get(entity)
    return found.as_dict() if hasattr(found, "as_dict") else found or {}


def item(folder: str, node: dict[str, Any], **more: Any) -> dict[str, Any]:
    """One thing to play or to open, as the page shows it. `node` is as Home
    Assistant's browsing gives it."""
    return {
        "folder": folder,
        "title": node.get("title") or "",
        "by": "",
        "live": False,
        "playlist": False,
        "picture": node.get("thumbnail"),
        "can_play": bool(node.get("can_play")),
        "can_expand": bool(node.get("can_expand")),
        "media_content_id": node.get("media_content_id") or "",
        "media_content_type": node.get("media_content_type") or "",
        **more,
    }


async def browse(
    hass: HomeAssistant, entity: str, kind: str | None, id: str | None
) -> dict[str, Any]:
    """One place in what a speaker can play, and what is in it. With no place, the
    top: the music library, and Spotify's own browsing when Home Assistant's Spotify
    integration is set up. A thing of Spotify's, however it was found, is opened with
    Jukebox's own sign-in."""
    if id and (spotify := playable.spotify(id)):
        return await opened(hass, *spotify)
    where = {"media_content_type": kind, "media_content_id": id or ""} if kind else {}
    node = await ask(hass, entity, "browse_media", **where)
    children = [
        child
        for child in node.get("children") or []
        if kind or child.get("media_content_type") != FAVOURITES
    ]
    title = node.get("title") or ""
    return {"title": title, "items": [item(title, child) for child in children]}


async def search(
    hass: HomeAssistant, who: object, entity: str, query: str
) -> dict[str, Any]:
    """Search the music library and Spotify at once. Each source comes with what it
    found, or with why it found nothing."""

    async def source(name: str, found: Any) -> dict[str, Any]:
        try:
            return {"name": name, "items": await found, "why": None}
        except HomeAssistantError as err:
            _LOGGER.warning("Searching %s failed: %s", name, err)
            return {"name": name, "items": [], "why": str(err)}

    sources = await asyncio.gather(
        source(LIBRARY_NAME, _library(hass, entity, query)),
        source(SPOTIFY_NAME, _spotify(hass, query)),
    )
    _LOGGER.info(
        "%s searched for %r: %s",
        who,
        query,
        ", ".join(f"{len(s['items'])} in {s['name']}" for s in sources),
    )
    return {"sources": list(sources)}


async def _library(hass: HomeAssistant, entity: str, query: str) -> list[dict]:
    async def of(kind: str, heading: str) -> list[dict]:
        found = await ask(
            hass, entity, "search_media", search_query=query, media_content_type=kind
        )
        return [item(heading, node) for node in (found.get("result") or [])[:EACH]]

    kinds = await asyncio.gather(*(of(kind, heading) for kind, heading in LIBRARY))
    return [found for kind in kinds for found in kind]


async def _seek(
    hass: HomeAssistant, query: str, kinds: list[str], kind: str = "search"
) -> Any:
    """What Spotify's own search finds, counted as `kind` (spotify.KINDS). Spotify's
    answer, not a library's reading of it: a song's album is what has its cover, and
    Home Assistant's Spotify integration drops it (owner's box, 2026-11-25)."""
    wanted = {"q": query, "limit": SPOTIFY_EACH, "type": ",".join(kinds)}
    return await asked(hass, kind, SEARCH, wanted)


async def _all(hass: HomeAssistant, page: Any, what: str, most: int = 0) -> list[Any]:
    """Every entry of one of Spotify's pages of things, or the first `most`, the next
    page asked for in turn. Spotify leaves a gap for a thing it has withdrawn."""
    found: list[Any] = []
    while True:
        found += [one for one in page.items if one is not None]
        if not page.next or 0 < most <= len(found):
            return found[: most or None]
        page = await asked(hass, "opened", page.next, what=what)


async def _album(hass: HomeAssistant, id: str) -> dict[str, Any]:
    album = await asked(hass, "opened", f"{API}/albums/{id}", what="the album")
    songs = await _all(hass, album.tracks, "the album")
    # A song of an album's listing has no album of its own: the album's cover is its.
    items = [_item("Songs", "track", s, _by(s), pictures=album.images) for s in songs]
    return {"title": album.name, "items": items}


async def _playlist(hass: HomeAssistant, id: str) -> dict[str, Any]:
    # Spotify lists the songs of the account's own playlists alone (from 2026-03), and
    # refuses the rest with a 403. Sonos still plays one, through its own Spotify.
    page = await asked(
        hass,
        "opened",
        f"{API}/playlists/{id}/items",
        {"limit": 50},
        "the playlist",
        forbidden="Spotify lists the songs only of the account's own playlists and "
        "those it collaborates on",
    )
    entries = await _all(hass, page, "the playlist")
    songs = [
        song
        for entry in entries
        if (song := getattr(entry, "item", None)) is not None
        and getattr(song, "type", "") == "track"
        and not getattr(entry, "is_local", False)  # a file on someone's computer
    ]
    return {"title": "", "items": [_item("Songs", "track", s, _by(s)) for s in songs]}


async def _artist(hass: HomeAssistant, id: str) -> dict[str, Any]:
    page = await asked(
        hass,
        "opened",
        f"{API}/artists/{id}/albums",
        {"include_groups": "album,single", "limit": 10},
        "the artist",
    )
    albums = await _all(hass, page, "the artist", ARTIST_ALBUMS)
    items = [_item("Albums", "album", a, _by(a), expand=True) for a in albums]
    return {"title": "", "items": items}


_OPENED = {"album": _album, "playlist": _playlist, "artist": _artist}


async def opened(hass: HomeAssistant, kind: str, uri: str) -> dict[str, Any]:
    """What is in an album, a playlist or an artist of Spotify's (`uri` is Spotify's
    name for it): their songs, or the artist's albums, as `browse` gives a place. A
    page only shows an album's title; a phone uses it (phone.py)."""
    if kind not in _OPENED:
        raise HomeAssistantError("A song of Spotify's holds nothing to open")
    return await _OPENED[kind](hass, uri.rpartition(":")[2])


def _images(thing: Any) -> list[Any]:
    """A thing's pictures, biggest first. A song has none of its own: its album's."""
    album = getattr(thing, "album", None)
    return getattr(thing, "images", None) or getattr(album, "images", None) or []


def _each(found: Any, kind: str) -> list[Any]:
    """What Spotify found of one kind. It leaves a gap in a list for something it has
    withdrawn, and leaves out a kind it wasn't asked for."""
    things = getattr(getattr(found, kind, None), "items", None) or []
    return [thing for thing in things if thing is not None]


def _by(thing: Any) -> str:
    return ", ".join(artist.name for artist in thing.artists)


class Covers:
    """The song a radio station is playing, found on Spotify from the station's own
    words for it (cover.py): its cover is shown, and it is what is added to a playlist.
    Asked once for each song, when a speaker is first seen playing it, never on a
    timer; `changed` is called when the answer comes. The station's logo stays the
    group's picture: the cover is shown as well, not in its place (owner, 2026-11-24)."""

    # The newest few hundred songs are remembered. What Spotify answered for one (its
    # match, or that it has none) is kept across restarts, as a song's cover doesn't
    # change (owner, 2026-11-29: "only do it once"): each restart had asked again, three
    # searches a song. A failure to ask is remembered until a restart only.
    KEPT = 500
    NOT_NAMED = "The station didn't say an artist and a title for it"
    ASKING = "It is still being looked for on Spotify"
    NOT_FOUND = "Spotify has no song that matches what the station says"

    def __init__(self, hass: HomeAssistant, changed: Callable[[], None]) -> None:
        self.hass, self._changed = hass, changed
        # Each song's match on Spotify, or why there is none.
        self._known: dict[tuple[str, str], cover.Song | str] = {}
        self._asking: set[tuple[str, str]] = set()
        self._why = ""
        self._store: Store[dict[str, Any]] = Store(hass, 1, f"{DOMAIN}.covers")

    async def load(self) -> None:
        """Read what Spotify answered for the songs already looked for. Once, before
        the page is shown."""
        stored = (await self._store.async_load() or {}).get("songs", {})
        for key, found in stored.items():
            artist, _, title = key.partition("\n")
            match = cover.Song(*found) if isinstance(found, list) else found
            self._known.setdefault((artist, title), match)

    def of(self, artist: str, title: str) -> cover.Song | str:
        """The song on Spotify, if it is known, or why it isn't; if it hasn't been
        asked for, it is now."""
        pair = cover.names(artist, title)
        if pair is None:
            # Said once for each thing a station says, so the log shows why a song
            # has no cover: nothing was asked.
            if (artist or title) and (artist, title) not in self._known:
                self._keep((artist, title), self.NOT_NAMED)
                _LOGGER.info(
                    "A station's words, %r / %r, aren't an artist and a title: "
                    "no cover is looked for",
                    artist,
                    title,
                )
            return self.NOT_NAMED
        if pair not in self._known and pair not in self._asking:
            # Asked once the wait is over, when the music next changes.
            if why := waiting(self.hass, "cover"):
                return why
            self._asking.add(pair)
            self.hass.async_create_background_task(
                self._ask(pair), f"{PLAYER} cover on Spotify"
            )
        return self._known.get(pair, self.ASKING)

    def again(self, artist: str, title: str) -> bool:
        """Forget that a song wasn't found, or that Spotify didn't answer for it, and
        ask once more: for someone who wants to add it. A failure is otherwise kept,
        since asking at every change would be a poll. True when it is asked."""
        pair = cover.names(artist, title)
        known = self._known.get(pair) if pair else None
        if pair is None or pair in self._asking or isinstance(known, cover.Song):
            return False
        if waiting(self.hass, "cover"):
            return False
        self._known.pop(pair, None)
        self.of(artist, title)
        self._changed()
        return True

    async def _ask(self, pair: tuple[str, str]) -> None:
        found: cover.Song | str | None = self.NOT_FOUND
        try:
            # Several searches at once, and the best of all they find (cover.searches
            # says why). If one fails, the song has that reason, and is looked for
            # again when someone asks.
            answers = await asyncio.gather(
                *(
                    _seek(self.hass, query, ["track"], "cover")
                    for query in cover.searches(pair)
                )
            )
            songs = [
                cover.Song(
                    song.name,
                    _by(song),
                    images[0].url,
                    _by(song.album) if hasattr(song.album, "artists") else "",
                    getattr(song.album, "album_type", ""),
                    getattr(song.album, "release_date", ""),
                    getattr(song, "uri", ""),
                )
                for answer in answers
                for song in _each(answer, "tracks")
                if (images := _images(song))
            ]
            found = cover.best(pair, songs) or self.NOT_FOUND
            if isinstance(found, cover.Song):
                said = "its cover found"
            else:
                # What Spotify did send, each once, so the log shows why none was it.
                sent = dict.fromkeys(f"{s.title!r} by {s.artists!r}" for s in songs)
                said = f"none of {len(songs)} songs is it ({', '.join(sent)})"
            _LOGGER.info("A station's song, %s / %s: %s on Spotify", *pair, said)
            self._why = ""
        except Waiting:
            # Spotify asked Jukebox to wait (said once, by _wait): nothing is kept, and
            # the song is looked for when the music changes after the wait.
            found = None
        except HomeAssistantError as err:
            found = str(err)
            # Said once for each reason, not at every song: a house without Spotify
            # would otherwise fill its log.
            if str(err) != self._why:
                self._why = str(err)
                _LOGGER.warning("No covers for stations' songs: %s", err)
        finally:
            self._asking.discard(pair)
        if found is not None:
            self._keep(pair, found)
        # Told either way: the page says why a song can't be added until it can.
        self._changed()

    def _keep(self, pair: tuple[str, str], found: cover.Song | str) -> None:
        self._known[pair] = found
        while len(self._known) > self.KEPT:
            del self._known[next(iter(self._known))]
        if isinstance(found, cover.Song) or found == self.NOT_FOUND:
            # Written a few seconds later, once for a burst of songs.
            self._store.async_delay_save(self._stored, 10)

    def _stored(self) -> dict[str, Any]:
        """What Spotify answered for each song, as kept across restarts."""
        return {
            "songs": {
                "\n".join(pair): list(found) if isinstance(found, cover.Song) else found
                for pair, found in self._known.items()
                if isinstance(found, cover.Song) or found == self.NOT_FOUND
            }
        }


def _item(
    heading: str,
    kind: str,
    thing: Any,
    by: str = "",
    expand: bool = False,
    pictures: list[Any] | None = None,
) -> dict[str, Any]:
    """One thing of Spotify's as the page shows it, by Spotify's own name for it
    (`spotify:album:…`), which Sonos plays as a share link."""
    images = pictures or _images(thing)
    return {
        "folder": heading,
        "title": thing.name,
        "by": by,
        "live": False,
        "playlist": False,
        "picture": images[0].url if images else None,
        # Sonos has no share link for an artist: one is opened, never played.
        "can_play": kind != "artist",
        "can_expand": expand,
        "media_content_id": thing.uri,
        "media_content_type": kind,
    }


async def _spotify(hass: HomeAssistant, query: str) -> list[dict]:
    found = await _seek(hass, query, ["track", "album", "playlist", "artist"])
    return [
        *(_item("Songs", "track", t, _by(t)) for t in _each(found, "tracks")),
        *(
            _item("Albums", "album", a, _by(a), expand=True)
            for a in _each(found, "albums")
        ),
        *(
            _item("Playlists", "playlist", p, p.owner.display_name or "", expand=True)
            for p in _each(found, "playlists")
        ),
        *(_item("Artists", "artist", a, expand=True) for a in _each(found, "artists")),
    ]
