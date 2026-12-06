"""What there is to play, answered to an assistant or an automation: the `favourites`
and `search` actions.

The page asks the same questions over its websocket (page.py) and is sent everything it
draws: pictures, what can be opened, which playlists hold a song. A caller that has to
read the answer, or say it aloud, is sent the names and what `play` needs to play one,
and only a few of each kind.
"""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant

from . import find
from .feed import favourites as saved_favourites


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
    Each thing found carries the address and kind that `play` plays it by. What can
    only be opened (an artist) is left out: it can't be played.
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


def _few(items: list[dict[str, Any]], limit: int) -> list[dict[str, Any]]:
    shown: dict[str, int] = {}
    few = []
    for item in items:
        kind = item["folder"]
        if not item["can_play"] or shown.get(kind, 0) >= limit:
            continue
        shown[kind] = shown.get(kind, 0) + 1
        few.append(
            {
                "title": item["title"],
                "by": item["by"],
                "kind": kind,
                "media_content_id": item["media_content_id"],
                "media_content_type": item["media_content_type"],
            }
        )
    return few
