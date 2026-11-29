"""Jukebox's copy of the Sonos playlists (kept.py): kept in Home Assistant's storage for
its backups, with each playlist's earlier versions, and what a search says each song it
finds is in. The speaker is a stand-in that keeps playlists and one change number for
them all, as a real one does."""

import logging
import re
from datetime import timedelta
from xml.sax.saxutils import escape, unescape

import aiohttp
import pytest
from custom_components.casa_mia_jukebox.const import DOMAIN
from custom_components.casa_mia_jukebox.kept import EARLIER, holding, merge
from custom_components.casa_mia_jukebox.page import DO, SEARCH
from homeassistant.const import EVENT_HOMEASSISTANT_STARTED
from homeassistant.core import CoreState, SupportsResponse
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_fire_time_changed
from pytest_homeassistant_custom_component.test_util.aiohttp import (
    AiohttpClientMockResponse,
)
from test_jukebox_page import (  # noqa: F401  (sent is a fixture)
    BROWSE,
    TRANSPORT,
    answered,
    ask,
    node,
    sent,
)

from test_jukebox import KITCHEN

KEY = f"{DOMAIN}.playlists"
LANTERNS = "x-file-cifs://nas/music/The%20Marigolds/Paper%20Lanterns.mp3"
HARBOUR = "x-file-cifs://nas/music/The%20Marigolds/Harbour%20Lights.mp3"
# A song from Spotify, as a speaker writes it in a playlist.
SUNDAY = "x-sonos-spotify:spotify%3atrack%3aslowsunday?sid=9&flags=8232&sn=10"
DIDL = (
    '<DIDL-Lite xmlns="urn:schemas-upnp-org:metadata-1-0/DIDL-Lite/"'
    ' xmlns:dc="http://purl.org/dc/elements/1.1/">{}</DIDL-Lite>'
)


def song(uri, about="a"):
    return {"uri": uri, "about": about}


# ---- Folding a reading into the copy.


def test_a_playlist_keeps_its_versions_and_one_deleted_from_sonos_stays():
    kept = []
    said = merge(kept, {"SQ:4": ("Garden Party", [song(LANTERNS)])}, "t1")
    assert said == ["Garden Party is new"]

    # The speaker filling a song's details in after an index is no new version.
    assert merge(kept, {"SQ:4": ("Garden Party", [song(LANTERNS, "b")])}, "t2") == []
    [garden] = kept
    assert [v["songs"][0]["about"] for v in garden["versions"]] == ["b"]

    # A song more, and a new title, are each a version; the oldest go past EARLIER.
    for n in range(EARLIER + 2):
        merge(kept, {"SQ:4": ("Garden Party", [song(LANTERNS)] * (n + 2))}, f"u{n}")
    assert merge(kept, {"SQ:4": ("Garden Do", [song(LANTERNS)])}, "v") == [
        "Garden Do changed"
    ]
    assert len(garden["versions"]) == EARLIER + 1
    assert garden["versions"][-1]["title"] == "Garden Do"

    # Deleted from Sonos: kept, with when it went. A new playlist given the same id
    # is a record of its own, and never takes the old one's place.
    assert merge(kept, {}, "w") == ["Garden Do was deleted"]
    assert garden["gone"] == "w" and len(garden["versions"]) == EARLIER + 1
    assert merge(kept, {"SQ:4": ("Quiz Night", [])}, "x") == ["Quiz Night is new"]
    assert [(r["id"], r["gone"]) for r in kept] == [("SQ:4", "w"), ("SQ:4", None)]


def test_a_song_is_in_a_playlist_however_its_address_is_written():
    kept = []
    merge(
        kept,
        {
            "SQ:4": ("Garden Party", [song(LANTERNS), song(SUNDAY)]),
            # The same file, its address written with a space where the index has %20.
            "SQ:5": ("autumn leaves", [song(LANTERNS.replace("The%20", "The "))]),
            "SQ:6": ("Old Songs", [song(HARBOUR)]),
        },
        "t1",
    )
    held = holding(kept)
    assert held[LANTERNS.replace("%20", " ")] == ["autumn leaves", "Garden Party"]
    assert held["spotify:track:slowsunday"] == ["Garden Party"]

    # A deleted playlist holds nothing now.
    merge(kept, {"SQ:4": ("Garden Party", [song(LANTERNS), song(SUNDAY)])}, "t2")
    assert holding(kept)[LANTERNS.replace("%20", " ")] == ["Garden Party"]
    assert HARBOUR.replace("%20", " ") not in holding(kept)


# ---- Through Home Assistant.


class Playlists:
    """A stand-in for a speaker's Sonos playlists, and the one change number for them
    all, moved by every change to any of them."""

    def __init__(self, aioclient_mock):
        self.lists = {
            "SQ:4": ["Garden Party", [LANTERNS, HARBOUR, SUNDAY]],
            "SQ:5": ["Rainy Days", [LANTERNS]],
            # Jukebox's own copy of a queue: not one of the house's playlists.
            "SQ:9": ["Jukebox undo copy kitchen", [HARBOUR]],
        }
        self.changed = 7
        self.read = []  # the lists browsed, in order
        self.down = False
        aioclient_mock.post(BROWSE, side_effect=self.answer)
        aioclient_mock.post(TRANSPORT, side_effect=self.answer)

    async def answer(self, method, url, data):
        if self.down:
            raise aiohttp.ClientConnectionError("no route to host")
        body = data.decode()
        action = re.search(r"<u:(\w+) ", body).group(1)
        said = {k: unescape(v) for k, v in re.findall(r"<(\w+)>(.*?)</\1>", body, re.S)}
        service = "ContentDirectory" if action == "Browse" else "AVTransport"
        text = answered(service, action, **getattr(self, action)(said))
        return AiohttpClientMockResponse(method, url, text=text)

    def Browse(self, said):
        what = said["ObjectID"]
        self.read.append(what)
        if what == "SQ:":
            items = "".join(
                f'<container id="{id}" parentID="SQ:"><dc:title>{name}</dc:title>'
                "</container>"
                for id, (name, _) in self.lists.items()
            )
            total = len(self.lists)
        else:
            songs = self.lists[what][1]
            items = "".join(
                f'<item id="{what}/{n}" parentID="{what}"><res>{escape(uri)}</res>'
                f"<dc:title>Song {n}</dc:title></item>"
                for n, uri in enumerate(songs, 1)
            )
            total = len(songs)
        return {
            "Result": DIDL.format(items),
            "TotalMatches": total,
            "UpdateID": self.changed,
        }

    def ReorderTracksInSavedQueue(self, said):
        del self.lists[said["ObjectID"]][1][int(said["TrackList"])]
        self.changed += 1
        return {}


def found_in_the_library(hass, *songs):
    """Home Assistant's search of the music library, finding these songs."""

    async def search(call):
        kind = call.data["media_content_type"]
        tracks = [node(title, uri) for title, uri in songs]
        return {KITCHEN: {"result": tracks if kind == "track" else []}}

    hass.services.async_register(
        "media_player", "search_media", search, supports_response=SupportsResponse.ONLY
    )


def sensor(hass):
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    entity = er.async_get(hass).async_get_entity_id(
        "sensor", DOMAIN, f"{entry.entry_id}_playlists"
    )
    return hass.states.get(entity)


@pytest.mark.usefixtures("sent")
async def test_a_search_says_which_playlists_each_song_is_in(
    hass, hass_ws_client, aioclient_mock, hass_storage, caplog
):
    speaker = Playlists(aioclient_mock)
    other = "x-file-cifs://nas/music/Other.mp3"
    found_in_the_library(
        hass,
        ("Paper Lanterns", LANTERNS),
        ("Harbour Lights", HARBOUR),
        ("Other", other),
    )
    client = await hass_ws_client(hass)
    caplog.set_level(logging.INFO)

    async def search():
        found = (await ask(client, SEARCH, entity_id=KITCHEN, query="a"))["result"]
        return found, {i["title"]: i["in"] for i in found["sources"][0]["items"]}

    found, said = await search()
    assert found["playlists_unknown"] is None
    # Jukebox's own copy of a queue isn't a playlist of the house's.
    assert said == {
        "Paper Lanterns": ["Garden Party", "Rainy Days"],
        "Harbour Lights": ["Garden Party"],
        "Other": [],
    }
    assert "Copied the Sonos playlists: 2, with 4 songs" in caplog.text

    # Kept where Home Assistant's backups hold it: each song with what the speaker
    # says of it, as it could be put back.
    stored = hass_storage[KEY]["data"]
    assert stored["changed"] == 7
    garden = next(r for r in stored["playlists"] if r["id"] == "SQ:4")
    [now] = garden["versions"]
    assert [s["uri"] for s in now["songs"]] == [LANTERNS, HARBOUR, SUNDAY]
    assert "<dc:title>Song 1</dc:title>" in now["songs"][0]["about"]
    state = sensor(hass)
    assert dt_util.parse_datetime(state.state) is not None
    assert (state.attributes["playlists"], state.attributes["songs"]) == (2, 4)
    assert state.attributes["problem"] is None

    # Searched again with nothing changed: the change number alone is read.
    speaker.read.clear()
    await search()
    assert speaker.read == ["SQ:"]

    # A change from Jukebox is copied at once, as a new version.
    removed = await ask(
        client,
        DO,
        action="playlist_remove",
        entity_id=KITCHEN,
        playlist="SQ:4",
        value=2,
    )
    assert removed["success"]
    await hass.async_block_till_done()
    stored = hass_storage[KEY]["data"]
    garden = next(r for r in stored["playlists"] if r["id"] == "SQ:4")
    assert [len(v["songs"]) for v in garden["versions"]] == [3, 2]
    assert "Garden Party changed" in caplog.text
    assert (await search())[1]["Harbour Lights"] == []


@pytest.mark.usefixtures("sent")
async def test_a_speaker_that_cant_be_asked_says_why_and_shows_on_the_sensor(
    hass, hass_ws_client, aioclient_mock, caplog
):
    speaker = Playlists(aioclient_mock)
    found_in_the_library(hass, ("Paper Lanterns", LANTERNS))
    client = await hass_ws_client(hass)
    await ask(client, SEARCH, entity_id=KITCHEN, query="a")

    # Never "in no playlist" when it isn't known: the songs say nothing, the answer
    # says why, and the sensor keeps the last copy's time with the problem.
    speaker.down = True
    found = (await ask(client, SEARCH, entity_id=KITCHEN, query="a"))["result"]
    assert "didn't answer" in found["playlists_unknown"]
    assert found["sources"][0]["items"][0]["in"] == []
    state = sensor(hass)
    assert "didn't answer" in state.attributes["problem"]
    assert dt_util.parse_datetime(state.state) is not None
    assert "The Sonos playlists couldn't be copied" in caplog.text

    speaker.down = False
    await ask(client, SEARCH, entity_id=KITCHEN, query="a")
    assert sensor(hass).attributes["problem"] is None


@pytest.mark.usefixtures("sent")
async def test_the_playlists_are_copied_in_full_every_day(
    hass, hass_ws_client, aioclient_mock
):
    speaker = Playlists(aioclient_mock)
    found_in_the_library(hass)
    client = await hass_ws_client(hass)
    await ask(client, SEARCH, entity_id=KITCHEN, query="a")
    speaker.read.clear()

    # At 04:00, every playlist is read, though the change number hasn't moved.
    four = dt_util.now().replace(hour=4, minute=0, second=0, microsecond=0)
    async_fire_time_changed(hass, four + timedelta(days=1))
    await hass.async_block_till_done()
    assert speaker.read == ["SQ:", "SQ:", "SQ:4", "SQ:5"]


@pytest.mark.usefixtures("sent")
async def test_the_playlists_are_copied_when_home_assistant_starts(
    hass, aioclient_mock, hass_storage
):
    speaker = Playlists(aioclient_mock)
    entry = hass.config_entries.async_entries(DOMAIN)[0]

    # Set up again in a running Home Assistant (its options changed): nothing read.
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert speaker.read == []

    # Set up while Home Assistant starts: copied once it has started.
    hass.set_state(CoreState.not_running)
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert speaker.read == []
    hass.set_state(CoreState.running)
    hass.bus.async_fire(EVENT_HOMEASSISTANT_STARTED)
    await hass.async_block_till_done()
    assert "SQ:4" in speaker.read
    assert len(hass_storage[KEY]["data"]["playlists"]) == 2
