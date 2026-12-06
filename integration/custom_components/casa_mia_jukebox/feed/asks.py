"""What is asked of the feed from outside: an action carried out and logged, the
queue and the favourites read, and a favourite played by name."""

from __future__ import annotations

import logging
from collections.abc import Awaitable, Callable
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .. import find, house, may, pure, upnp
from ..announce import address
from ..may import Who
from .common import FAVOURITE, NEW_MUSIC, PLAYLISTS, Refused
from .doing import ACTIONS, _Doing
from .model import Feed

_LOGGER = logging.getLogger(__name__)


async def do(
    feed: Feed, who: Who, action: str, entity: str, data: dict[str, Any]
) -> dict[str, Any] | None:
    """Carry out one thing the page asked for, and write down who asked. Raises
    HomeAssistantError, with the reason, when it can't be done, or when this asker may
    not do it while a party is on (may.py)."""
    doing = _Doing(
        feed.hass,
        feed.model(),
        entity,
        data,
        feed.parties,
        feed.curator,
        feed.covers,
        feed.undo,
    )
    party = feed.parties.led_by(doing.group["id"])
    # The addresses of what is played stay out of the log: a link can carry a key.
    said = {k: v for k, v in data.items() if k != "media_content_id"}
    try:
        opened = bool(party and party.open)
        partying = feed.parties.on
        if why := may.refusal(who, action, party is not None, opened, partying):
            raise Refused(why)
        if party is None or action in may.PARTY:
            await ACTIONS[action](doing)
        else:
            # Held while the speakers are asked and the party's copy is renewed, so
            # that this is never compared as if a guest had done it.
            async with party.lock:
                await ACTIONS[action](doing)
                await party.own(action, doing)
    except HomeAssistantError as err:
        _LOGGER.warning("%s: %s in %s %s failed: %s", who, action, entity, said, err)
        # A change the speaker failed part of the way through may still have changed a
        # playlist; one refused here changed nothing, and nothing is asked for it.
        if not isinstance(err, Refused):
            _copy(feed, action)
        raise
    _copy(feed, action)
    if doing.source is not None:
        feed.sources[doing.group["id"]] = doing.source
        feed._changed()
    if action in NEW_MUSIC:
        feed.renewed(doing.group["id"])
    _LOGGER.info("%s: %s in %s %s %s", who, action, entity, said, doing.result or "")
    return doing.result


def _copy(feed: Feed, action: str) -> None:
    """The copy of the playlists (kept.py) follows a change to one at once."""
    if action.startswith("playlist_") or action == "queue_save":
        feed.kept.later()


async def queue(feed: Feed, entity: str, playlist: str = "") -> dict[str, Any]:
    """The queue of the group `entity` is in, or the songs of a Sonos playlist, read
    through that group's speaker (upnp.queue)."""
    doing = _Doing(feed.hass, feed.model(), entity, {}, feed.parties)
    if playlist and not playlist.startswith(upnp.SAVED_QUEUES):
        raise Refused("Only a Sonos playlist's songs can be listed")
    found = await upnp.queue(*doing._speaker(), playlist or upnp.QUEUE)
    for song in found["songs"]:
        song["picture"] = feed.pictures.shown(
            doing.group["id"], song["picture"], song["artist"], song["album"]
        )
    return found


async def favourites(hass: HomeAssistant, entity: str) -> list[dict[str, Any]]:
    """The Sonos favourites and playlists, as one list: each with the folder Sonos keeps
    it in (playlists, radio, tracks), its picture, and the address `play_media` takes
    back. The favourites are Home Assistant's; the playlists are read from the speaker,
    since Home Assistant's list of those goes out of date (upnp.playlists)."""

    async def browse(**what: str) -> list[dict[str, Any]]:
        node = await find.ask(hass, entity, "browse_media", **what)
        return node.get("children") or []

    def one(folder: str, title: str, id: str, **more: Any) -> dict[str, Any]:
        return {
            "folder": folder,
            "title": title,
            "live": False,
            "playlist": False,
            "picture": None,
            "media_content_id": id,
            "media_content_type": FAVOURITE,
            **more,
        }

    items, pictures = [], {}
    for folder in await browse(media_content_type="favorites", media_content_id=""):
        for item in await browse(
            media_content_type=folder["media_content_type"],
            media_content_id=folder["media_content_id"],
        ):
            id = item["media_content_id"]
            if id.startswith(upnp.SAVED_QUEUES):
                # A playlist as Home Assistant last knew it: only its picture is kept.
                pictures[id] = item.get("thumbnail")
            elif item.get("can_play"):
                items.append(
                    one(
                        folder["title"],
                        item["title"],
                        id,
                        # A station (Sonos files those as a genre) plays at once and
                        # leaves the queue alone; the rest is lined up in it.
                        live=item["media_class"] == "genre",
                        picture=item.get("thumbnail"),
                        media_content_type=item["media_content_type"],
                    )
                )

    host = address(hass, entity)
    if host is None:
        raise Refused("Home Assistant has no address for this speaker")
    playlists = [
        one(
            PLAYLISTS, p["title"], p["id"], playlist=True, picture=pictures.get(p["id"])
        )
        for p in await upnp.playlists(async_get_clientsession(hass), host)
        if not p["title"].startswith(upnp.COPIES)
    ]
    # The playlists lead, in their folder with any favourite that is a playlist too.
    return (
        playlists
        + [item for item in items if item["folder"] == PLAYLISTS]
        + [item for item in items if item["folder"] != PLAYLISTS]
    )


async def play(
    feed: Feed,
    who: Who,
    rooms: list[str],
    name: str | None,
    found: dict[str, str] | None,
    enqueue: str | None,
    volume: int | None,
) -> dict[str, Any]:
    """Play something in these rooms together: the `play` action, for a dashboard
    button, an automation or a voice command. It goes the way the page's own requests
    go (`do`), so it is logged with who asked and a party doesn't take it for a guest's
    change. The first room leads; the others join it. Without `enqueue` it plays now.

    What is played is a favourite or a Sonos playlist by `name`, or `found`: the
    address and kind a search answered with (the `search` action). A name need not be
    exact (pure.named). One that fits nothing, or several, plays nothing and is refused
    with the closest names, so that whoever asked can offer them.

    `volume` sets each room's level first, so the music never starts at the old one.

    Answers with what the speakers accepted, for a caller that has to tell somebody:
    what it was, whether it is a station, the rooms, and when it plays. Not whether
    the speaker is playing yet: straight after the request a Sonos speaker still says
    it is idle or changing over, which would read as a failure.

    And how loud each room is, with any that is muted, because music started at a
    volume of 0 plays to nobody and the caller would otherwise say only that it is
    playing (owner, 2026-12-06). A volume doesn't change on being asked to play, so
    Home Assistant's own figure for it is good at once."""
    leader, *others = rooms
    if found is not None:
        what, live, said = found, False, {"media_content_id": found["media_content_id"]}
    else:
        match = await _favourite(feed.hass, leader, name or "")
        what = {key: match[key] for key in ("media_content_id", "media_content_type")}
        live, said = match["live"], {"favourite": match["title"]}

    for room in others:
        await do(feed, who, "join", leader, {"room": room})
    if volume is not None:
        for room in rooms:
            await do(feed, who, "volume", room, {"value": volume})
    # A station has no place in a queue: it plays now, whatever was asked.
    where = {"enqueue": enqueue} if enqueue and not live else {}
    await do(feed, who, "play_media", leader, {**what, **where})

    volumes, muted = _loudness(feed.hass, rooms, volume)
    return {
        **said,
        "station": live,
        "rooms": rooms,
        "when": where.get("enqueue", "now"),
        "volumes": volumes,
        **({"muted": muted} if muted else {}),
    }


def _loudness(
    hass: HomeAssistant, rooms: list[str], asked: int | None
) -> tuple[dict[str, int], list[str]]:
    """Each room's volume from 0 to 100, and the rooms that are muted.

    The volume just asked for is the answer where one was: Home Assistant's own
    figure follows the speaker a moment later. A room it has no figure for is left
    out."""
    volumes: dict[str, int] = {}
    muted: list[str] = []
    for room in rooms:
        state = hass.states.get(room)
        known = state.attributes if state is not None else {}
        level = known.get("volume_level")
        if asked is not None:
            volumes[room] = asked
        elif isinstance(level, int | float):
            volumes[room] = round(level * 100)
        if known.get("is_volume_muted"):
            muted.append(room)
    return volumes, muted


async def _favourite(hass: HomeAssistant, room: str, name: str) -> dict[str, Any]:
    """The favourite or playlist a name means, or a refusal that names the near ones."""
    saved = await favourites(hass, room)
    title, near = pure.named(name, [f["title"] for f in saved])
    if title is None:
        closest = f" The closest are: {'; '.join(near)}." if near else ""
        raise Refused(
            f"Sonos has no favourite or playlist called '{name.strip()}'.{closest}"
        )
    return next(f for f in saved if f["title"] == title)


async def _each_group(feed: Feed, who: Who, rooms: list[str], what: str) -> None:
    """Something a group does as one, asked once of each group the rooms are in.

    Two rooms playing together are one group with one queue: asked of each room,
    "next" would skip two songs."""
    model = feed.model()
    leaders = dict.fromkeys(
        (house.group_of(model, room) or {"id": room})["id"] for room in rooms
    )
    for leader in leaders:
        await do(feed, who, what, leader, {})


async def _each_room(
    feed: Feed, who: Who, rooms: list[str], what: str, data: dict[str, Any]
) -> None:
    for room in rooms:
        await do(feed, who, what, room, data)


async def _volume(feed: Feed, who: Who, rooms: list[str], ask: dict[str, Any]) -> None:
    if ask["volume"] is None:
        raise Refused("Say what volume to set, from 0 to 100")
    await _each_room(feed, who, rooms, "volume", {"value": ask["volume"]})


async def _join(feed: Feed, who: Who, rooms: list[str], ask: dict[str, Any]) -> None:
    if ask["to"] is None:
        raise Refused("Say which room's music to join, as `to`")
    for room in rooms:
        await do(feed, who, "join", ask["to"], {"room": room})


async def _leave(feed: Feed, who: Who, rooms: list[str], ask: dict[str, Any]) -> None:
    for room in rooms:
        await do(feed, who, "leave", room, {"room": room})


# What `control` can be asked, and how each is carried out.
_Controlled = Callable[[Feed, Who, list[str], dict[str, Any]], Awaitable[None]]
_CONTROL: dict[str, _Controlled] = {
    "resume": lambda feed, who, rooms, ask: _each_group(feed, who, rooms, "play"),
    "pause": lambda feed, who, rooms, ask: _each_group(feed, who, rooms, "pause"),
    "stop": lambda feed, who, rooms, ask: _each_group(feed, who, rooms, "stop"),
    "next": lambda feed, who, rooms, ask: _each_group(feed, who, rooms, "next"),
    "previous": lambda feed, who, rooms, ask: _each_group(feed, who, rooms, "previous"),
    "volume": _volume,
    "mute": lambda feed, who, rooms, ask: _each_room(
        feed, who, rooms, "mute", {"on": True}
    ),
    "unmute": lambda feed, who, rooms, ask: _each_room(
        feed, who, rooms, "mute", {"on": False}
    ),
    "join": _join,
    "leave": _leave,
}
CONTROLS = tuple(_CONTROL)


async def control(
    feed: Feed,
    who: Who,
    rooms: list[str],
    action: str,
    volume: int | None,
    to: str | None,
) -> dict[str, Any]:
    """Change what is already playing in these rooms: the `control` action.

    For whoever can't use the page: an automation, or an assistant asked to turn it
    down, skip a song or bring another room in. Until this existed the only action
    was `play`, so an assistant asked for a volume played the music again to set
    it, and one asked to join a room to the music started the same music there by
    itself (owner's house, 2026-12-06).

    It goes the way the page's own requests go (`do`), so it is logged with who
    asked, a party doesn't take it for a guest's change, and a party's refusals are
    the same ones the page gets.

    Answers with the rooms and how loud each is now. For a volume or a mute just
    asked for, what was asked is the answer: Home Assistant's own figure follows
    the speaker a moment later."""
    await _CONTROL[action](feed, who, rooms, {"volume": volume, "to": to})

    asked = volume if action == "volume" else None
    volumes, muted = _loudness(feed.hass, rooms, asked)
    if action in ("mute", "unmute"):
        muted = rooms if action == "mute" else []
    return {
        "action": action,
        "rooms": rooms,
        "volumes": volumes,
        **({"muted": muted} if muted else {}),
    }
