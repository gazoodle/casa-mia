"""Jukebox: the house's music in one place. Built so far: announcements, and a page of
its own with a small card for a dashboard.

The page (page.py, /jukebox in the sidebar) shows what every Sonos room is playing, with
a big player for each: play, pause and skip, each room's volume, rooms joined and taken
out, and the Sonos favourites. Everything it does goes through feed.py.

The `announce` action plays a chime, a sound, some words, or all three in that order, in
the rooms asked for, each at its own announcement volume (number.py). It respects quiet
hours unless told the announcement has priority, lines announcements up on each speaker
(announce.py), and answers with each room's result. The same goes out as the
`casa_mia_jukebox_announced` event and shows on the Last announcement sensor
(sensor.py), so a speaker that didn't play is seen.

It adds no media players: each room stays the one entity Home Assistant's Sonos
integration makes. For Sonos S2 speakers, which can play a clip over their music; any
other player is refused with a result that says why.

An integration of its own, wholly in Home Assistant: it imports nothing from Casa Mia
and works with no app.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import voluptuous as vol
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import (
    Event,
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
)
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.typing import ConfigType
from voluptuous.humanize import humanize_error

from . import feed, lookup, may, page, pure
from .announce import Jukebox
from .const import (
    ANNOUNCE,
    CHIME,
    CONF_CHIME,
    CONF_LANGUAGE,
    CONF_PLAYERS,
    CONF_SIDEBAR,
    CONF_TTS,
    CONF_VOICE,
    CONTROL,
    DOMAIN,
    FAVOURITES,
    INSTALLED_EVENT,
    OPEN,
    PLAY,
    QUEUE,
    SEARCH,
    URL,
)
from .feed.common import Refused
from .restart_notice import async_check_restart, manifest_version

_LOGGER = logging.getLogger(__name__)
# The `play` action: a favourite by name, or what a search found by its `ref`; in rooms;
# where in the queue (none: now); and how loud. An automation that knows a thing's own
# address gives that and its kind in place of a ref.
FOUND = ("media_content_id", "media_content_type")


def _one_thing(data: dict[str, Any]) -> dict[str, Any]:
    """A favourite's name, a ref, or an address with its kind: exactly one of the three,
    and both halves of the third. A kind can't be told from an address, since the
    library's addresses don't say it."""
    found = [key for key in FOUND if key in data]
    ways = ("favourite" in data) + ("ref" in data) + bool(found)
    if ways != 1 or len(found) == 1:
        raise vol.Invalid(
            "Give one of: a favourite's name as favourite; a ref as the search or "
            "open action answered it; or both media_content_id and media_content_type"
        )
    return data


def _told(schema: Any) -> vol.Schema:
    """A schema whose refusal of a request says why to whoever asked.

    Home Assistant answers a request that fails its schema with "400: Bad Request" and
    nothing else, so an assistant that left a field out was told nothing and tried
    four variations before changing course (owner's house, 2026-12-06). As a
    `Refused` the same 400 carries the words, as every other refusal here does."""

    def checked(data: Any) -> Any:
        try:
            return schema(data)
        except vol.Invalid as err:
            raise Refused(humanize_error(data, err)) from err

    return vol.Schema(checked)


_TEXT = vol.All(cv.string, vol.Length(min=1))
PLAY_SCHEMA = vol.All(
    vol.Schema(
        {
            vol.Required("rooms"): vol.All(cv.entity_ids, vol.Length(min=1)),
            vol.Optional("favourite"): _TEXT,
            vol.Optional("ref"): _TEXT,
            **{vol.Optional(key): _TEXT for key in FOUND},
            vol.Optional("enqueue"): vol.In(feed.LINED_UP),
            vol.Optional("volume"): vol.All(vol.Coerce(int), vol.Range(min=1, max=100)),
        }
    ),
    _one_thing,
)
# The `control` action: what is already playing, changed. `to` is the room whose
# music the rooms join, `seconds` how far into the song to go, `song` a song's number
# in the queue, `place` the number a moved song is to have, and `name` what a saved
# queue is called.
CONTROL_SCHEMA = vol.Schema(
    {
        vol.Required("rooms"): vol.All(cv.entity_ids, vol.Length(min=1)),
        vol.Required("action"): vol.In(feed.CONTROLS),
        vol.Optional("volume"): vol.All(vol.Coerce(int), vol.Range(min=0, max=100)),
        vol.Optional("to"): cv.entity_id,
        vol.Optional("repeat"): vol.In(feed.REPEATS),
        vol.Optional("seconds"): vol.All(vol.Coerce(int), vol.Range(min=0)),
        vol.Optional("song"): vol.All(vol.Coerce(int), vol.Range(min=1)),
        vol.Optional("place"): vol.All(vol.Coerce(int), vol.Range(min=1)),
        vol.Optional("name"): vol.All(cv.string, vol.Length(min=1, max=100)),
    }
)
# The `queue` action: what is lined up where `room` is playing, a few songs at a time.
QUEUE_SCHEMA = vol.Schema(
    {
        vol.Required("room"): cv.entity_id,
        vol.Optional("start"): vol.All(vol.Coerce(int), vol.Range(min=1)),
        vol.Optional("limit", default=10): vol.All(
            vol.Coerce(int), vol.Range(min=1, max=50)
        ),
    }
)
# What there is to play. `room` is the speaker asked: any one will do, since the
# favourites and the library are the whole system's.
ROOM = {vol.Optional("room"): cv.entity_id}
FAVOURITES_SCHEMA = vol.Schema(ROOM)
SEARCH_SCHEMA = vol.Schema(
    {
        **ROOM,
        vol.Required("query"): vol.All(cv.string, vol.Length(min=1, max=100)),
        vol.Optional("limit", default=5): vol.All(
            vol.Coerce(int), vol.Range(min=1, max=20)
        ),
    }
)
# The `open` action: what a thing found holds, by the ref it was found with.
OPEN_SCHEMA = vol.Schema(
    {
        **ROOM,
        vol.Required("ref"): _TEXT,
        vol.Optional("limit", default=20): vol.All(
            vol.Coerce(int), vol.Range(min=1, max=50)
        ),
    }
)

PLATFORMS = [Platform.BINARY_SENSOR, Platform.BUTTON, Platform.NUMBER, Platform.SENSOR]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
# Read once, at import: a reload must not take newer files as loaded.
LOADED_VERSION = manifest_version()

SCHEMA = vol.Schema(
    {
        vol.Optional("message", default=""): cv.string,
        vol.Optional("media", default=""): cv.string,
        vol.Optional("players"): cv.entity_ids,
        vol.Optional("chime", default=True): cv.boolean,
        vol.Optional("volume"): vol.All(vol.Coerce(int), vol.Range(1, 100)),
        vol.Optional("priority", default=False): cv.boolean,
    }
)


def last_id(entry: ConfigEntry) -> str:
    return f"{entry.entry_id}_last"


def volume_id(entry: ConfigEntry, player: str) -> str:
    return f"{entry.entry_id}_{player}"


def _speech(hass: HomeAssistant, options: Mapping[str, Any], message: str) -> str:
    """The media id that has the chosen engine say a message, in the language and voice
    chosen with it. Home Assistant checks the language; the voice is checked here, as
    it isn't there: a voice the engine no longer has (one taken out of Piper) would
    only fail when the speaker fetched the clip, after the chime."""
    if not message:
        return ""
    # Imported here, as in config_flow.py.
    from homeassistant.components import tts  # noqa: PLC0415

    engine, language = options[CONF_TTS], options.get(CONF_LANGUAGE)
    voice = options.get(CONF_VOICE)
    if voice:
        found = tts.get_engine_instance(hass, engine)
        voices = (found.async_get_supported_voices(language) if found else None) or []
        if voice not in {v.voice_id for v in voices}:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="voice_gone",
                translation_placeholders={"voice": voice, "engine": engine},
            )
    return tts.generate_media_source_id(
        hass,
        message,
        engine,
        language,
        {"voice": voice} if voice else None,
    )


async def _made(hass: HomeAssistant, said: str) -> str | None:
    """The words made ahead of the speakers: None once they are ready, or why they
    can't be. Left to the speaker, they were made only when it fetched them, after the
    chime had played and the music had dipped, so the room heard a gap (owner,
    2026-11-25). Home Assistant keeps them in memory for minutes, and the speaker's
    fetch is served from there."""
    if not said:
        return None
    from homeassistant.components import tts  # noqa: PLC0415

    began = time.monotonic()
    try:
        await tts.async_get_media_source_audio(hass, said)
    except (HomeAssistantError, ValueError) as err:
        return f"the speech engine couldn't say it: {err or type(err).__name__}"
    _LOGGER.info(
        "An announcement's words made in %.1f s, before playing",
        time.monotonic() - began,
    )
    return None


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    async def announce(call: ServiceCall) -> ServiceResponse:
        entries = hass.config_entries.async_loaded_entries(DOMAIN)
        if not entries:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="not_set_up"
            )
        jukebox: Jukebox = entries[0].runtime_data
        options = entries[0].options

        message, media = call.data["message"].strip(), call.data["media"].strip()
        if not message and not media:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="nothing_to_play"
            )
        engine = options.get(CONF_TTS, "")
        if message and not engine:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="no_voice"
            )
        players = call.data.get("players") or options.get(CONF_PLAYERS, [])
        if not players:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="no_players"
            )

        chime = options.get(CONF_CHIME, CHIME) if call.data["chime"] else ""
        said = _speech(hass, options, message)
        return await jukebox.announce(
            players,
            pure.clips(chime, media, said),
            # Begun now, while the rooms wait their turns; each waits for it in its own.
            ready=hass.async_create_task(
                _made(hass, said), "jukebox announcement words"
            ),
            said=message or media,
            volume=call.data.get("volume"),
            priority=call.data["priority"],
        )

    hass.services.async_register(
        DOMAIN,
        ANNOUNCE,
        announce,
        schema=SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )

    async def play(call: ServiceCall) -> ServiceResponse:
        # Who asked, for the log: the person who pressed a button, or nobody's hand.
        asker = call.context.user_id
        user = await hass.auth.async_get_user(asker) if asker else None
        if "ref" in call.data:
            found = lookup.REFS.found(call.data["ref"])
        elif "media_content_id" in call.data:
            found = {key: call.data[key] for key in FOUND}
        else:
            found = None
        return await feed.play(
            hass.data[page.FEED],
            may.who(hass, user),
            call.data["rooms"],
            call.data.get("favourite"),
            found,
            call.data.get("enqueue"),
            call.data.get("volume"),
        )

    async def control(call: ServiceCall) -> ServiceResponse:
        asker = call.context.user_id
        user = await hass.auth.async_get_user(asker) if asker else None
        return await feed.control(
            hass.data[page.FEED],
            may.who(hass, user),
            call.data["rooms"],
            call.data["action"],
            {key: call.data.get(key) for key in feed.CONTROL_WITH},
        )

    hass.services.async_register(
        DOMAIN,
        CONTROL,
        control,
        schema=_told(CONTROL_SCHEMA),
        supports_response=SupportsResponse.OPTIONAL,
    )

    def a_room(call: ServiceCall) -> str:
        """The speaker to ask: the one named, or any of Sonos's."""
        if room := call.data.get("room"):
            return room
        for entity in er.async_get(hass).entities.values():
            sonos = entity.domain == "media_player" and entity.platform == "sonos"
            if sonos and not entity.disabled:
                return entity.entity_id
        # Nothing failed: the question can't be asked in this house.
        raise ServiceValidationError("Home Assistant has no Sonos speaker to ask")

    async def favourites(call: ServiceCall) -> ServiceResponse:
        return await lookup.favourites(hass, a_room(call))

    async def search(call: ServiceCall) -> ServiceResponse:
        asker = call.context.user_id
        user = await hass.auth.async_get_user(asker) if asker else None
        return await lookup.search(
            hass,
            may.who(hass, user),
            a_room(call),
            call.data["query"],
            call.data["limit"],
        )

    async def open_(call: ServiceCall) -> ServiceResponse:
        return await lookup.opened(
            hass, a_room(call), call.data["ref"], call.data["limit"]
        )

    async def queue(call: ServiceCall) -> ServiceResponse:
        return await feed.lined_up(
            hass.data[page.FEED],
            call.data["room"],
            call.data.get("start"),
            call.data["limit"],
        )

    for name, handler, schema in (
        (FAVOURITES, favourites, FAVOURITES_SCHEMA),
        (SEARCH, search, SEARCH_SCHEMA),
        (OPEN, open_, OPEN_SCHEMA),
        (QUEUE, queue, QUEUE_SCHEMA),
    ):
        hass.services.async_register(
            DOMAIN,
            name,
            handler,
            schema=_told(schema),
            supports_response=SupportsResponse.ONLY,
        )

    hass.services.async_register(
        DOMAIN,
        PLAY,
        play,
        schema=_told(PLAY_SCHEMA),
        supports_response=SupportsResponse.OPTIONAL,
    )
    # The chime that comes with Jukebox, where a speaker can fetch it, and the page's
    # bundle. Not cached by the path: the bundle's address changes with each version.
    await hass.http.async_register_static_paths(
        [StaticPathConfig(URL, str(Path(__file__).parent / "www"), False)]
    )
    page.setup(hass, LOADED_VERSION)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    # Newer files than this code, written by the Casa Mia app: ask for the restart. Now,
    # and when the app says it has written some.
    await async_check_restart(hass, LOADED_VERSION)

    async def installed(_event: Event) -> None:
        await async_check_restart(hass, LOADED_VERSION)

    entry.async_on_unload(hass.bus.async_listen(INSTALLED_EVENT, installed))

    # A room taken out of the options takes its volume with it. Only volumes: any other
    # entity removed here came back at once, but lost what was set for it (one disabled
    # was enabled again at every start).
    registry = er.async_get(hass)
    wanted = {volume_id(entry, p) for p in entry.options.get(CONF_PLAYERS, [])}
    for entity in er.async_entries_for_config_entry(registry, entry.entry_id):
        if entity.domain == "number" and entity.unique_id not in wanted:
            registry.async_remove(entity.entity_id)

    entry.runtime_data = Jukebox(hass, entry)
    # Before the sensors, which show it: the copy of the Sonos playlists (kept.py),
    # copied again once a day while Jukebox is set up.
    entry.async_on_unload(await hass.data[page.FEED].kept.start())
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    await page.show(hass, entry.options.get(CONF_SIDEBAR, True))
    # Started again when the options change. Not when the entry's data does: that is
    # the sign-in to Spotify, renewed there every hour and read where it is used
    # (phone.py), and starting again would take the entities away each time.
    options = dict(entry.options)

    async def changed(hass: HomeAssistant, entry: ConfigEntry) -> None:
        if dict(entry.options) != options:
            await hass.config_entries.async_reload(entry.entry_id)

    entry.async_on_unload(entry.add_update_listener(changed))
    _LOGGER.info("Jukebox %s started", LOADED_VERSION)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    page.hide(hass)
