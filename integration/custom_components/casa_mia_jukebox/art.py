"""The pictures of the songs in a queue, a Sonos playlist or a search: each fetched once
for the whole house, kept, and shown at one address everywhere.

A speaker lists each song's picture as a path on itself (`/getaa?…`) and serves it over
plain http on its own address. A Home Assistant page reached over https won't load
that, and a page away from home can't reach the speaker at all, so Jukebox fetches the
picture and passes it on.

Each picture is fetched once and kept on disk, in Home Assistant's `.cache` folder,
which its backups leave out (owner, 2026-11-29: every room, tablet and restart had
fetched every song's picture again, through a speaker that answers one request at a
time). A song's picture is its album's: the speaker gives each song of an album a path
of its own, so the album, by its artist, is what a picture is known by, and its cover
is fetched once for all its songs. The path can't be: it carries the library's index
number (`&v=7`), which moves when Sonos indexes the library again. A song with no album
is known by its path. A thing found by searching or browsing the library comes from
Home Assistant's browsing, which gives neither: it is known by the thing, and fetched
through Home Assistant's player.

The address is the same in every room, on every device and after a restart, and the
browser keeps the picture for a year. A page's `<img>` can't sign in, so the address
carries a key instead, as Home Assistant's own player pictures do. The key is kept
across restarts, and made anew only by the Fetch the pictures again button, which
forgets every picture, for a cover changed in the music library. The key opens only the
pictures Jukebox listed itself.

Spotify's pictures are passed on too, as they are asked for: a wall tablet kept off the
internet can reach Home Assistant and nothing else, and showed a song's coloured tile in
place of its cover (owner's tablet, 2026-11-25). Only Spotify's picture servers are
asked. Their addresses don't change, so the browser keeps them as well.
"""

from __future__ import annotations

import asyncio
import hashlib
import hmac
import logging
import mimetypes
import secrets
from collections.abc import Awaitable, Callable
from functools import partial
from pathlib import Path
from typing import TYPE_CHECKING, Any
from urllib.parse import quote

import aiohttp
from aiohttp import web
from homeassistant.components.http import HomeAssistantView
from homeassistant.components.media_player import MediaPlayerEntity
from homeassistant.components.media_player.const import DATA_COMPONENT
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.storage import Store
from yarl import URL as Address

from . import upnp
from .announce import address
from .const import DOMAIN

if TYPE_CHECKING:
    from .feed import Feed

_LOGGER = logging.getLogger(__name__)

URL = f"/api/{DOMAIN}/art"
# How a speaker addresses a picture it serves itself.
_OWN = "/getaa?"
# How Home Assistant's player addresses a picture of what it browsed, when the page
# that asked isn't at home; at home, it gives the speaker's own (`_OWN`).
_PLAYERS = "/api/media_player_proxy/"
# How many pictures a playlist's tile is made of.
TILE = 4
# In a picture's address where a picture's id goes, for one on the internet.
WEB = "web"
# Whose pictures on the internet are passed on: Spotify's servers for them.
_SPOTIFY = (".scdn.co", ".spotifycdn.com")
# A cover is tens of kilobytes; nothing bigger than this is passed on.
_MOST = 4 * 1024 * 1024
# Where the pictures are kept, in Home Assistant's config folder.
# ponytail: not bounded in size, a cover for each album shown; forget the least lately
# shown if a house's folder is seen to grow large.
FOLDER = (".cache", DOMAIN, "pictures")
# The ending of the empty file that says a song has no picture, so it isn't asked again.
NONE = ".none"
# Kept by the browser for a year and never asked about again: a picture's address
# changes only when the pictures are fetched again.
KEEP = {"Cache-Control": "private, max-age=31536000, immutable"}

# Fetches one picture: its bytes and type, or None when there is none. Raises
# HomeAssistantError when that can't be told, and it is tried again next time.
Fetch = Callable[[], Awaitable[tuple[bytes, str] | None]]


class Pictures:
    """The songs' pictures as the house has them. `rooms` gives the Sonos players;
    `changed` is called when every picture has a new address."""

    def __init__(
        self,
        hass: HomeAssistant,
        rooms: Callable[[], frozenset[str]],
        changed: Callable[[], None],
    ) -> None:
        self.hass = hass
        self._rooms = rooms
        self._changed = changed
        self._folder = Path(hass.config.path(*FOLDER))
        self._store: Store[dict[str, str]] = Store(hass, 1, f"{DOMAIN}.art")
        # What a page's address carries (see the top).
        self.key = ""
        # Each picture kept, by its id: its file, or "" for a song that has none.
        self._kept: dict[str, str] = {}
        # Where each picture listed since the start is fetched from, as last listed.
        self._from: dict[str, Fetch] = {}
        # A picture being fetched, for everyone who asks for it meanwhile.
        self._fetching: dict[str, asyncio.Task[str]] = {}

    async def load(self) -> None:
        """The key, and what is kept. Once, before the page is shown."""
        stored = await self._store.async_load() or {}
        self.key = stored.get("key") or await self._new_key()
        self._kept = await self.hass.async_add_executor_job(_scan, self._folder)
        _LOGGER.debug("%d song pictures are kept", len(self._kept))

    async def again(self) -> None:
        """Forget every picture, so each is fetched again when it is next shown: for a
        cover changed in the music library. A new key gives each a new address, so the
        browsers fetch it again too."""
        forgotten = len(self._kept)
        self._kept = {}
        await self._new_key()
        await self.hass.async_add_executor_job(_empty, self._folder)
        _LOGGER.info(
            "Forgot the %d song pictures kept: each is fetched again when next shown",
            forgotten,
        )
        self._changed()

    async def _new_key(self) -> str:
        self.key = secrets.token_urlsafe(16)
        await self._store.async_save({"key": self.key})
        return self.key

    # ---- The addresses a page is given

    def shown(
        self, room: str, picture: str | None, artist: str = "", album: str = ""
    ) -> str | None:
        """The address a page shows a song's picture from, as `room`'s speaker listed
        it: the speaker's own and Spotify's through Jukebox, another on the internet as
        it is, and nothing else."""
        if not picture:
            return None
        if picture.startswith(_OWN):
            known = f"album\x1f{artist}\x1f{album}" if album else f"path\x1f{picture}"
            return self._address(
                known.casefold(), partial(self._speaker, room, picture)
            )
        return self.relayed(picture) if picture.startswith("https://") else None

    def browsed(self, room: str, item: dict[str, Any]) -> str | None:
        """The address of the picture of a thing Home Assistant's browsing or searching
        found through `room`'s player (find.item): the library's fetched through that
        player, any other as `relayed` gives it."""
        picture = item.get("picture")
        if not picture or not (_OWN in picture or picture.startswith(_PLAYERS)):
            return self.relayed(picture)
        kind, thing = item["media_content_type"], item["media_content_id"]
        fetch = partial(self._browse, room, kind, thing)
        return self._address(f"browsed\x1f{kind}\x1f{thing}", fetch)

    def relayed(self, picture: str | None) -> str | None:
        """A picture's address as a page is given it: one of Spotify's through Jukebox,
        any other as it is."""
        if picture and picture.startswith("https://"):
            if (Address(picture).host or "").endswith(_SPOTIFY):
                return f"{URL}/{self.key}/{WEB}?u={quote(picture, safe='')}"
        return picture

    def _address(self, known: str, fetch: Fetch) -> str:
        id = hashlib.sha256(known.encode()).hexdigest()[:24]
        self._from[id] = fetch
        return f"{URL}/{self.key}/{id}"

    # ---- A picture asked for

    async def file(self, id: str) -> Path | None:
        """The file of picture `id`, fetched first if it isn't kept yet: once, however
        many ask for it meanwhile. None when the song has no picture, or it isn't one
        Jukebox listed. Raises HomeAssistantError when it couldn't be fetched."""
        kept = self._kept.get(id)
        if kept is None:
            if id not in self._from:
                return None
            if id not in self._fetching:
                task = self.hass.async_create_background_task(
                    self._fetch(id), f"{DOMAIN} picture {id}"
                )
                self._fetching[id] = task
                task.add_done_callback(lambda _: self._fetching.pop(id, None))
            # Shielded: a page that stops waiting doesn't stop it for the others.
            kept = await asyncio.shield(self._fetching[id])
        return self._folder / kept if kept else None

    async def _fetch(self, id: str) -> str:
        try:
            found = await self._from[id]()
        except HomeAssistantError as err:
            _LOGGER.warning("A song's picture couldn't be fetched: %s", err)
            raise
        picture, kind = found or (b"", "")
        name = id + (_ending(kind) if found else NONE)
        await self.hass.async_add_executor_job(_write, self._folder / name, picture)
        self._kept[id] = name if found else ""
        _LOGGER.debug("Kept a song's picture: %s", name)
        return self._kept[id]

    async def _speaker(self, room: str, path: str) -> tuple[bytes, str] | None:
        host = address(self.hass, room)
        if room not in self._rooms() or not host:
            raise HomeAssistantError(f"{room} has no Sonos speaker Jukebox can reach")
        # The path exactly as the speaker wrote it: it is already encoded.
        where = Address(f"http://{host}:{upnp.PORT}{path}", encoded=True)
        return await self.fetched(where, room)

    async def fetched(self, where: Address, whose: str) -> tuple[bytes, str] | None:
        """A picture from `where`: None when there is none there. One of Spotify's
        servers (`whose` is WEB) is never followed to somewhere else."""
        session = async_get_clientsession(self.hass)
        try:
            ask = session.get(
                where, timeout=aiohttp.ClientTimeout(10), allow_redirects=whose != WEB
            )
            async with ask as got:
                kind = got.content_type
                if got.status == 404 or (
                    got.status == 200 and not kind.startswith("image/")
                ):
                    # Usual for a song with no cover: the page draws its own tile.
                    return None
                if got.status != 200:
                    raise HomeAssistantError(f"{whose} answered {got.status}")
                if int(got.headers.get("Content-Length") or 0) > _MOST:
                    _LOGGER.warning("%s: a song's picture is too big to pass on", whose)
                    return None
                # All of it. Reading "up to" a size gives only what has arrived so
                # far, and the page was then sent the top part of a cover (b21 to b23).
                return await got.read(), kind
        except (aiohttp.ClientError, OSError, TimeoutError) as err:
            raise HomeAssistantError(f"{whose}: {err or type(err).__name__}") from err

    async def _browse(self, room: str, kind: str, thing: str) -> tuple[bytes, str]:
        component = self.hass.data.get(DATA_COMPONENT)
        player = component.get_entity(room) if component else None
        if not isinstance(player, MediaPlayerEntity):
            raise HomeAssistantError(f"Home Assistant has no player {room}")
        picture, type_ = await player.async_get_browse_image(kind, thing)
        # Not kept as none: its answer is the same when its fetch failed.
        if not picture or not type_:
            raise HomeAssistantError(f"{room} gave no picture for {kind} {thing}")
        return picture, type_


async def tiled(feed: Feed, room: str, favourites: list[dict[str, Any]]) -> None:
    """Give each Sonos playlist among the favourites the pictures of its first albums
    (`pictures`), for a tile that shows what is in it: a playlist has no picture of
    its own, and a row of the same blank tiles isn't told apart (owner, 2026-11-24).

    From the copy of the playlists (kept.py), made sure of first by the speaker's one
    change number for them, where the speaker had been asked about every playlist each
    time the favourites were shown (owner, 2026-11-29: "only do it once"). If it can't
    be asked, which is logged, the pictures are as the copy was last read: they only
    remind a person of what is in a playlist. Fetched, if they aren't kept, from the
    speaker the copy is read from, which listed them."""
    await feed.kept.current()
    room = feed.kept.room or room
    for playlist in favourites:
        if playlist["playlist"]:
            found = feed.kept.pictures(playlist["media_content_id"])
            addresses = (feed.pictures.shown(room, *picture) for picture in found)
            playlist["pictures"] = [a for a in addresses if a][:TILE]


class View(HomeAssistantView):
    """One picture: kept, or fetched once and kept; or one of Spotify's, passed on."""

    url = URL + "/{key}/{id}"
    name = f"api:{DOMAIN}:art"
    requires_auth = False  # the key in the address stands for it (see the top)

    def __init__(self, feed: Feed) -> None:
        self.feed = feed

    async def get(self, request: web.Request, key: str, id: str) -> web.StreamResponse:
        pictures = self.feed.pictures
        if not hmac.compare_digest(key, pictures.key):
            return web.Response(status=404)
        if id == WEB:
            return await self._web(pictures, request.query.get("u", ""))
        try:
            kept = await pictures.file(id)
        except HomeAssistantError:
            return web.Response(status=502)  # logged as it was fetched
        if kept is None:
            return web.Response(status=404)
        return web.FileResponse(kept, headers=KEEP)

    async def _web(self, pictures: Pictures, path: str) -> web.Response:
        # Only what `relayed` would have sent here: never any address at all.
        if pictures.relayed(path) == path:
            return web.Response(status=404)
        try:
            found = await pictures.fetched(Address(path), WEB)
        except HomeAssistantError as err:
            _LOGGER.warning("A song's picture couldn't be fetched: %s", err)
            return web.Response(status=502)
        if found is None:
            return web.Response(status=404)
        picture, kind = found
        return web.Response(body=picture, content_type=kind, headers=KEEP)


def _ending(kind: str) -> str:
    return mimetypes.guess_extension(kind) or ""


def _scan(folder: Path) -> dict[str, str]:
    """What is kept, by each picture's id."""
    folder.mkdir(parents=True, exist_ok=True)
    kept = {}
    for each in folder.iterdir():
        if each.suffix == ".part":
            each.unlink()  # left half-written when Home Assistant stopped
        else:
            kept[each.stem] = "" if each.suffix == NONE else each.name
    return kept


def _write(path: Path, picture: bytes) -> None:
    """Written whole or not at all: a file half-written isn't taken for a picture."""
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + ".part")
    part.write_bytes(picture)
    part.replace(path)


def _empty(folder: Path) -> None:
    for each in folder.iterdir():
        each.unlink()
