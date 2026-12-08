"""What there is to play, answered to an assistant or an automation: the `favourites`,
`search` and `open` actions.

The page asks the same questions over its websocket (page.py) and is sent everything it
draws: pictures, what can be opened, which playlists hold a song. A caller that has to
read the answer, or say it aloud, is sent the names and one short `ref` for each thing
found, and only a few of each kind. `play` plays a thing by its `ref` and `open` lists
what it holds.
"""

from __future__ import annotations

import hashlib
from typing import Any

from homeassistant.core import HomeAssistant

from . import find, playable
from .feed import favourites as saved_favourites
from .feed.common import Refused


class Refs:
    """A short name for each thing a search or an opening found.

    A song of the music library is addressed by where its file is on the network, some
    200 characters, and an answer of 25 things was mostly addresses (5,000 characters
    read by whoever asked, and again with every later request of a conversation). A
    `ref` is Spotify's own name for a thing of Spotify's, which is short already, and
    `lib:` with eight characters for a thing of the library.

    The same thing always has the same ref, so one given earlier still plays.
    """

    # ponytail: kept in memory, the newest KEPT, so a library ref from before a restart
    # of Home Assistant is refused and has to be searched for again. Keep them in
    # Home Assistant's storage if that is seen to matter.
    KEPT = 5000

    def __init__(self) -> None:
        self._known: dict[str, tuple[str, str]] = {}

    def of(self, id: str, kind: str) -> str:
        if playable.spotify(id) and id.startswith("spotify:"):
            ref = id
        else:
            ref = "lib:" + hashlib.sha1(f"{kind}\n{id}".encode()).hexdigest()[:8]
        self._known.pop(ref, None)
        self._known[ref] = (id, kind)
        while len(self._known) > self.KEPT:
            del self._known[next(iter(self._known))]
        return ref

    def found(self, ref: str) -> dict[str, str]:
        """The address and kind a ref stands for, as `play` and `browse` take them."""
        ref = ref.strip()
        if ref in self._known:
            id, kind = self._known[ref]
        elif ref.startswith("spotify:") and (spotify := playable.spotify(ref)):
            kind, id = spotify
        else:
            raise Refused(
                f"Jukebox doesn't know '{ref}'. A ref is what the search or open "
                "action answered for a thing: search for it again"
            )
        return {"media_content_id": id, "media_content_type": kind}


REFS = Refs()


async def favourites(hass: HomeAssistant, room: str) -> dict[str, Any]:
    """Every favourite, station and Sonos playlist, by the name `play` takes."""
    return {
        "favourites": [
            {"title": one["title"], "folder": one["folder"], "station": one["live"]}
            for one in await saved_favourites(hass, room)
        ]
    }


async def search(
    hass: HomeAssistant, who: object, room: str, query: str, limit: int
) -> dict[str, Any]:
    """The music library and Spotify searched together, `limit` of each kind from each.

    A source that fails comes with its reason beside the other's results (find.search).
    Each thing found carries the `ref` that `play` plays it by and `open` opens it by.
    """
    found = await find.search(hass, who, room, query)
    return {
        "sources": [
            {
                "name": source["name"],
                "items": _few(source["items"], limit),
                "why": source["why"],
            }
            for source in found["sources"]
        ]
    }


async def opened(
    hass: HomeAssistant, room: str, ref: str, limit: int
) -> dict[str, Any]:
    """What a thing found holds: an artist's albums, an album's or a playlist's songs.

    The music library names an artist and says nothing of what the artist made until
    the artist is opened, so a search for a name alone found "nothing by them" in a
    library that had their albums (owner's house, 2026-12-08).

    `total` is how many it holds, when that is more than the `limit` listed."""
    thing = REFS.found(ref)
    found = await find.browse(
        hass, room, thing["media_content_type"], thing["media_content_id"]
    )
    items = [item for item in found["items"] if item["can_play"] or item["can_expand"]]
    return {
        "title": found["title"],
        "items": [_shown(item, item["media_content_type"]) for item in items[:limit]],
        **({"total": len(items)} if len(items) > limit else {}),
    }


def _shown(item: dict[str, Any], kind: str) -> dict[str, Any]:
    """One thing as a reader is told of it. `open` is said only of what holds more, and
    `play` only of what can't be played (an artist of Spotify's)."""
    return {
        "title": item["title"],
        **({"by": item["by"]} if item["by"] else {}),
        "kind": kind,
        "ref": REFS.of(item["media_content_id"], item["media_content_type"]),
        **({"open": True} if item["can_expand"] else {}),
        **({} if item["can_play"] else {"play": False}),
    }


def _few(items: list[dict[str, Any]], limit: int) -> list[dict[str, Any]]:
    shown: dict[str, int] = {}
    few = []
    for item in items:
        kind = item["folder"]
        playable_or_open = item["can_play"] or item["can_expand"]
        if not playable_or_open or shown.get(kind, 0) >= limit:
            continue
        shown[kind] = shown.get(kind, 0) + 1
        few.append(_shown(item, kind))
    return few
