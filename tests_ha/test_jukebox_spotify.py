"""Jukebox and Spotify (find.py), with Jukebox's own sign-in alone. A wait Spotify asks
for after too many requests (429) is kept, nothing is asked of Spotify until it is over,
and the search says until when and Spotify's reason. Another refusal says Spotify's own
words. What Spotify answered for a station's song is kept across restarts, as its cover
doesn't change: it is asked for once (owner, 2026-11-29). And an album, a playlist or an
artist that Spotify found is opened by asking Spotify, never Home Assistant's Spotify
integration, which a house need not have (owner, 2026-11-29)."""

import json
import re
from datetime import timedelta
from pathlib import Path

import pytest
from custom_components.casa_mia_jukebox import application_credentials, find
from custom_components.casa_mia_jukebox.const import DOMAIN
from custom_components.casa_mia_jukebox.find import API, Covers
from custom_components.casa_mia_jukebox.find import SEARCH as SPOTIFY_SEARCH
from custom_components.casa_mia_jukebox.page import BROWSE, SEARCH
from homeassistant.const import EVENT_HOMEASSISTANT_FINAL_WRITE
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.test_util.aiohttp import (
    AiohttpClientMockResponse,
)
from test_jukebox_page import (  # noqa: F401  (library and sent are fixtures)
    ask,
    library,
    sent,
    signed_in,
)
from test_jukebox_station import a_catalogue, a_record

from test_jukebox import KITCHEN

LANTERNS = a_record(
    "Paper Lanterns", ["The Marigolds"], "own", "The Marigolds", "single", "2020-05-01"
)


class Spotify:
    """A stand-in for Spotify's search: refusing as `refusing` says (its status, its
    headers and what it says) while that is set, and otherwise answering from a few
    songs."""

    def __init__(self, aioclient_mock, *songs):
        self.asked = 0
        self.refusing: tuple[int, dict, str] | None = None
        self.catalogue = a_catalogue(*songs)
        aioclient_mock.get(SPOTIFY_SEARCH, side_effect=self.answer)

    async def answer(self, method, url, data):
        self.asked += 1
        if self.refusing:
            status, headers, said = self.refusing
            return AiohttpClientMockResponse(
                method, url, status=status, headers=headers, text=said
            )
        asked = url.query
        found = await self.catalogue(
            asked["q"], asked["type"].split(","), int(asked["limit"])
        )
        return AiohttpClientMockResponse(method, url, json=found)


@pytest.mark.usefixtures("library")
async def test_spotifys_wait_is_kept_and_said_and_nothing_is_asked_during_it(
    hass, hass_ws_client, aioclient_mock, caplog, freezer
):
    spotify = Spotify(aioclient_mock, LANTERNS)
    await signed_in(hass)
    client = await hass_ws_client(hass)

    async def why():
        found = await ask(client, SEARCH, entity_id=KITCHEN, query="paper")
        return found["result"]["sources"][1]["why"]

    # As Spotify words it from 2026-07, when the developer's quota is used up.
    said = '{"error": {"status": 429, "message": "Too many requests", '
    said += '"reason": "QUOTA_EXCEEDED"}}'
    spotify.refusing = (429, {"Retry-After": "120"}, said)
    said = await why()
    until = dt_util.as_local(dt_util.utcnow() + timedelta(seconds=120))
    assert said == (
        f"Spotify has asked Jukebox to wait until {until:%H:%M}, as it has had too "
        "many requests (QUOTA_EXCEEDED)"
    )
    assert "(QUOTA_EXCEEDED), and asked for 120 s (Retry-After: 120)" in caplog.text

    # Searched again during the wait: Spotify isn't asked at all, and the search says
    # the same.
    assert spotify.asked == 1
    assert await why() == said
    assert spotify.asked == 1

    # Once the wait is over, Spotify is asked again.
    spotify.refusing = None
    freezer.tick(timedelta(seconds=121))
    assert await why() is None
    assert spotify.asked == 2


@pytest.mark.usefixtures("library")
async def test_another_refusal_says_spotifys_own_reason(
    hass, hass_ws_client, aioclient_mock
):
    spotify = Spotify(aioclient_mock, LANTERNS)
    await signed_in(hass)
    client = await hass_ws_client(hass)
    said = '{"error": {"status": 403, "message": "Insufficient client scope"}}'
    spotify.refusing = (403, {}, said)

    found = await ask(client, SEARCH, entity_id=KITCHEN, query="paper")
    assert found["result"]["sources"][1]["why"] == (
        "Spotify refused the search (403: Insufficient client scope)"
    )


@pytest.mark.usefixtures("sent")
async def test_a_songs_cover_is_asked_for_once_and_kept_across_restarts(
    hass, aioclient_mock, hass_storage
):
    spotify = Spotify(aioclient_mock, LANTERNS)
    await signed_in(hass)
    covers = Covers(hass, lambda: None)

    async def found(covers, artist, title):
        covers.of(artist, title)
        await hass.async_block_till_done(wait_background_tasks=True)
        return covers.of(artist, title)

    assert (await found(covers, "The Marigolds", "Paper Lanterns")).uri == "own"
    # Kept a few seconds later, with that Spotify has no song for another.
    assert await found(covers, "The Marigolds", "Neon Arcade") == Covers.NOT_FOUND
    # Written once for the two, a few seconds after the last, or as Home Assistant
    # stops for a restart, whichever is first.
    assert f"{DOMAIN}.covers" not in hass_storage
    hass.bus.async_fire(EVENT_HOMEASSISTANT_FINAL_WRITE)
    await hass.async_block_till_done()
    assert len(hass_storage[f"{DOMAIN}.covers"]["data"]["songs"]) == 2

    # After a restart, both are known without asking Spotify again.
    asked = spotify.asked
    restarted = Covers(hass, lambda: None)
    await restarted.load()
    assert (await found(restarted, "The Marigolds", "Paper Lanterns")).uri == "own"
    assert await found(restarted, "The Marigolds", "Neon Arcade") == Covers.NOT_FOUND
    assert spotify.asked == asked

    # A song first heard while Spotify asks Jukebox to wait: its searches are refused,
    # nothing is kept, and it isn't asked for again until the wait is over.
    spotify.refusing = (429, {"Retry-After": "60"}, "")
    waited = await found(restarted, "The Marigolds", "Harbour Lights")
    assert waited.startswith("Spotify has asked Jukebox to wait until ")
    asked = spotify.asked
    assert await found(restarted, "The Marigolds", "Harbour Lights") == waited
    assert spotify.asked == asked
    assert not restarted.again("The Marigolds", "Harbour Lights")


@pytest.mark.usefixtures("library")
async def test_what_spotify_finds_is_opened_with_jukeboxs_own_sign_in(
    hass, hass_ws_client, aioclient_mock, monkeypatch
):
    await signed_in(hass)
    client = await hass_ws_client(hass)

    async def opened(kind, id):
        what = {"media_content_type": kind, "media_content_id": id}
        found = await ask(client, BROWSE, entity_id=KITCHEN, **what)
        return found.get("result") or found["error"]["message"]

    def song(n):
        by = [{"name": "The Marigolds"}]
        return {"name": f"Song {n}", "uri": f"spotify:track:{n}", "type": "track"} | {
            "artists": by
        }

    # An album, over two of Spotify's pages: its songs, each with its cover.
    later = f"{API}/albums/9/tracks?offset=2&limit=2"
    album = {"name": "Slow Sunday", "images": [{"url": "https://i.scdn.co/image/a"}]}
    aioclient_mock.get(
        f"{API}/albums/9",
        json=album | {"tracks": {"items": [song(1), song(2)], "next": later}},
    )
    aioclient_mock.get(later, json={"items": [song(3)], "next": None})
    songs = (await opened("album", "spotify:album:9"))["items"]
    assert [(s["title"], s["media_content_id"], s["by"]) for s in songs] == [
        (f"Song {n}", f"spotify:track:{n}", "The Marigolds") for n in (1, 2, 3)
    ]
    assert all(s["can_play"] and s["picture"] for s in songs)

    # Someone else's playlist: Spotify lists no songs of it (from 2026-03), and says so.
    aioclient_mock.get(f"{API}/playlists/4/items", status=403, text="{}")
    assert await opened("playlist", "spotify:playlist:4") == (
        "Spotify lists the songs only of the account's own playlists and those it "
        "collaborates on"
    )

    # The account's own: its songs, but not a podcast's episode, a file on someone's
    # computer, or a song Spotify has withdrawn.
    episode = {"name": "An episode", "uri": "spotify:episode:1", "type": "episode"}
    entries = [song(4), episode, song(5), None]
    aioclient_mock.get(
        f"{API}/playlists/6/items",
        json={
            "items": [
                {"item": item, "is_local": n == 2} for n, item in enumerate(entries)
            ],
            "next": None,
        },
    )
    songs = (await opened("playlist", "spotify:playlist:6"))["items"]
    assert [s["title"] for s in songs] == ["Song 4"]

    # An artist: its albums, which open in turn, as many as are shown (ARTIST_ALBUMS)
    # and no page more asked for.
    monkeypatch.setattr(find, "ARTIST_ALBUMS", 3)

    def albums(*numbers, next=None):
        return {
            "items": [
                {"name": f"Album {n}", "uri": f"spotify:album:{n}", "artists": []}
                | {"images": []}
                for n in numbers
            ],
            "next": next,
        }

    pages = [f"{API}/artists/5/albums?offset={n}&limit=2" for n in (2, 4)]
    # The pages after the first go first: one with no query would match them all.
    aioclient_mock.get(pages[0], json=albums(3, 4, next=pages[1]))
    aioclient_mock.get(pages[1], json=albums(5))
    aioclient_mock.get(f"{API}/artists/5/albums", json=albums(1, 2, next=pages[0]))
    shown = (await opened("artist", "spotify:artist:5"))["items"]
    assert [(a["title"], a["can_expand"]) for a in shown] == [
        (f"Album {n}", True) for n in (1, 2, 3)
    ]
    assert not [
        call for call in aioclient_mock.mock_calls if "offset=4" in str(call[1])
    ]


async def test_the_sign_in_dialog_is_given_every_address_its_text_names(hass):
    """hassfest refuses a URL in a translation (Jukebox's mirror of 2026.11.16), so the
    dialog's address comes as a placeholder; one not given would show as {its_name}."""
    text = json.loads(
        (
            Path(application_credentials.__file__).parent / "translations" / "en.json"
        ).read_text()
    )["application_credentials"]["description"]
    given = await application_credentials.async_get_description_placeholders(hass)
    assert set(re.findall(r"\{(\w+)\}", text)) == set(given)
    assert "://" not in text
