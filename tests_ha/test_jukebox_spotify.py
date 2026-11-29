"""Jukebox and Spotify's refusals (find.py). A wait Spotify asks for after too many
requests (429) is kept, nothing is asked of Spotify until it is over, and the search says
until when. Another refusal says Spotify's own reason. And what Spotify answered for a
station's song is kept across restarts, as its cover doesn't change: it is asked for
once (owner, 2026-11-29)."""

from datetime import timedelta

import pytest
from custom_components.casa_mia_jukebox.const import DOMAIN
from custom_components.casa_mia_jukebox.find import SEARCH as SPOTIFY_SEARCH
from custom_components.casa_mia_jukebox.find import Covers
from custom_components.casa_mia_jukebox.page import SEARCH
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
    spotify_set_up,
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
    hass, hass_ws_client, monkeypatch, aioclient_mock, caplog, freezer
):
    spotify = Spotify(aioclient_mock, LANTERNS)
    await signed_in(hass)
    spotify_set_up(hass, monkeypatch)
    client = await hass_ws_client(hass)

    async def why():
        found = await ask(client, SEARCH, entity_id=KITCHEN, query="paper")
        return found["result"]["sources"][1]["why"]

    spotify.refusing = (429, {"Retry-After": "120"}, "")
    said = await why()
    until = dt_util.as_local(dt_util.utcnow() + timedelta(seconds=120))
    assert said == (
        f"Spotify has asked Jukebox to wait until {until:%H:%M}, as it had too many "
        "requests from Jukebox in a short time"
    )
    assert "asked for 120 s (Retry-After: 120)" in caplog.text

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
    hass, hass_ws_client, monkeypatch, aioclient_mock
):
    spotify = Spotify(aioclient_mock, LANTERNS)
    await signed_in(hass)
    spotify_set_up(hass, monkeypatch)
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
