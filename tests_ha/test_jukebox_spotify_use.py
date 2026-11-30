"""The record of Jukebox's requests to Spotify (spotify.py) and the Spotify device that
shows it (owner, 2026-11-29: "Put the sensors in there and persist them"). Every
request is counted by what it was for, today's and the last 24 hours' counts move on
with the clock, a request held back during a wait is counted, and a refusal keeps what
had been asked before it. A refusal for the quota holds back only the kind refused, as
Spotify counts its quota by groups of endpoints; one with no reason holds back all. The record and the wait are kept across a restart: a restart
had forgotten the wait, and Jukebox asked Spotify again during it. A phone's Spotify
player is told to play by Jukebox, so that request is counted too."""

from datetime import timedelta

import pytest
from custom_components.casa_mia_jukebox import spotify
from custom_components.casa_mia_jukebox.const import DOMAIN
from custom_components.casa_mia_jukebox.find import API, Covers
from custom_components.casa_mia_jukebox.page import SEARCH
from homeassistant.const import EVENT_HOMEASSISTANT_FINAL_WRITE
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_fire_time_changed
from pytest_homeassistant_custom_component.test_util.aiohttp import (
    AiohttpClientMockResponse,
)
from test_jukebox_page import (  # noqa: F401  (library and sent are fixtures)
    ask,
    library,
    sent,
    signed_in,
)
from test_jukebox_phone import phoned
from test_jukebox_spotify import LANTERNS, Spotify

from test_jukebox import KITCHEN

QUOTA = '{"error": {"status": 429, "message": "Too many requests", '
QUOTA += '"reason": "QUOTA_EXCEEDED"}}'


def count(hass, name):
    return int(hass.states.get(f"sensor.spotify_{name}").state)


async def moved_on(hass, freezer, by):
    """The clock moved on, and what was waiting for that time run."""
    freezer.tick(by)
    async_fire_time_changed(hass, dt_util.utcnow())
    await hass.async_block_till_done()


@pytest.mark.usefixtures("library")
async def test_every_request_is_counted_by_what_it_was_for_as_time_moves_on(
    hass, hass_ws_client, aioclient_mock, freezer
):
    began = dt_util.utcnow()
    spotify_ = Spotify(aioclient_mock, LANTERNS)
    await signed_in(hass)
    client = await hass_ws_client(hass)

    await ask(client, SEARCH, entity_id=KITCHEN, query="paper")
    covers = Covers(hass, lambda: None)
    covers.of("The Marigolds", "Paper Lanterns")
    await hass.async_block_till_done(wait_background_tasks=True)

    # One search, and a radio song's cover looked for with three.
    assert spotify_.asked == 4
    assert (count(hass, "searches"), count(hass, "radio_covers")) == (1, 3)
    assert count(hass, "requests_today") == 4
    assert count(hass, "requests_in_the_last_24_hours") == 4
    assert count(hass, "opened") == count(hass, "played_on_phones") == 0

    # Past midnight: today's count starts again, the last 24 hours' doesn't.
    midnight = dt_util.start_of_local_day(dt_util.now().date() + timedelta(days=1))
    await moved_on(hass, freezer, midnight - dt_util.utcnow() + timedelta(seconds=1))
    assert count(hass, "requests_today") == 0
    assert count(hass, "requests_in_the_last_24_hours") == 4

    # A day after them, they have aged out of it; each kind's count is kept.
    await moved_on(
        hass, freezer, began + timedelta(hours=24, minutes=2) - dt_util.utcnow()
    )
    assert count(hass, "requests_in_the_last_24_hours") == 0
    assert (count(hass, "searches"), count(hass, "radio_covers")) == (1, 3)


@pytest.mark.usefixtures("library")
async def test_a_refusal_keeps_what_was_asked_and_its_wait_outlives_a_restart(
    hass, hass_ws_client, hass_client, aioclient_mock, freezer, hass_storage
):
    spotify_ = Spotify(aioclient_mock, LANTERNS)
    aioclient_mock.put(f"{API}/me/player/play", status=204)
    await signed_in(hass)
    client = await hass_ws_client(hass)

    async def why():
        found = await ask(client, SEARCH, entity_id=KITCHEN, query="paper")
        return found["result"]["sources"][1]["why"]

    async def played():
        asked = {"device": "an-ipad", "uri": "spotify:track:7"}
        return await phoned(await hass_client(), "play", **asked)

    assert await why() is None
    assert await why() is None
    waiting = hass.states.get("binary_sensor.spotify_asked_to_wait")
    assert waiting.state == "off" and "until" not in waiting.attributes
    assert hass.states.get("sensor.spotify_last_refusal").state == "unknown"

    # Refused for the quota: a problem until Spotify's wait is over, and the refusal
    # kept with what had been asked before it, this one included.
    spotify_.refusing = (429, {"Retry-After": "3600"}, QUOTA)
    assert (await why()).startswith("Spotify has asked Jukebox to wait until ")
    waiting = hass.states.get("binary_sensor.spotify_asked_to_wait")
    assert waiting.state == "on"
    assert (waiting.attributes["reason"], waiting.attributes["retry_after"]) == (
        "QUOTA_EXCEEDED",
        "3600",
    )
    # The quota holds back what asks Spotify's search: searches and covers.
    assert waiting.attributes["kind"] == "search"
    assert waiting.attributes["holding_back"] == ["search", "cover"]
    refused = hass.states.get("sensor.spotify_last_refusal")
    refused_at = dt_util.parse_datetime(refused.state)
    assert refused_at == dt_util.utcnow().replace(microsecond=0)
    assert refused.attributes["holds_back"] == ["search", "cover"]
    assert refused.attributes["last_30_seconds"] == 3
    assert refused.attributes["last_24_hours"] == 3
    assert refused.attributes["last_24_hours_by_kind"] == {
        "search": 3,
        "cover": 0,
        "opened": 0,
        "play": 0,
    }

    # A search during the wait isn't asked of Spotify, and is counted as held back.
    assert (await why()).startswith("Spotify has asked Jukebox to wait until ")
    assert spotify_.asked == 3
    assert count(hass, "held_back") == 1

    # A phone's Spotify player still plays: Spotify went on playing songs on an iPad
    # while it refused searches for the quota (owner's box, 2026-11-29).
    assert (await played())["result"] == {"played": True}
    assert count(hass, "played_on_phones") == 1

    # Kept at once, and read again after a restart: the wait still holds, and the
    # counts carry on.
    hass.bus.async_fire(EVENT_HOMEASSISTANT_FINAL_WRITE)
    await hass.async_block_till_done()
    kept = hass_storage[f"{DOMAIN}.spotify"]["data"]["waits"]
    assert sorted(kept) == ["cover", "search"]
    restarted = spotify.Use(hass)
    await restarted.ready()
    assert restarted.why("search") is not None and restarted.why("play") is None
    assert (restarted.totals["search"], restarted.held, restarted.day) == (3, 1, 4)
    assert restarted.refused["last_24_hours"] == 3

    # Over by itself when the wait ends, with nothing asked of Spotify.
    await moved_on(hass, freezer, timedelta(seconds=3601))
    assert hass.states.get("binary_sensor.spotify_asked_to_wait").state == "off"
    spotify_.refusing = None
    assert await why() is None
    assert spotify_.asked == 4


@pytest.mark.usefixtures("library")
async def test_a_refusal_with_no_reason_holds_every_kind_back(
    hass, hass_ws_client, hass_client, aioclient_mock, freezer
):
    """Spotify's rate limit is counted for the whole app over 30 seconds, and its
    refusal gives no reason."""
    spotify_ = Spotify(aioclient_mock, LANTERNS)
    aioclient_mock.put(f"{API}/me/player/play", status=204)
    await signed_in(hass)
    client = await hass_ws_client(hass)
    spotify_.refusing = (429, {"Retry-After": "20"}, "")
    await ask(client, SEARCH, entity_id=KITCHEN, query="paper")

    asked = {"device": "an-ipad", "uri": "spotify:track:7"}
    web = await hass_client()
    refused = await phoned(web, "play", **asked)
    assert refused["error"]["message"].startswith("Spotify has asked Jukebox to wait")
    waiting = hass.states.get("binary_sensor.spotify_asked_to_wait")
    assert waiting.attributes["holding_back"] == list(spotify.KINDS)
    assert (count(hass, "held_back"), count(hass, "played_on_phones")) == (1, 0)

    await moved_on(hass, freezer, timedelta(seconds=21))
    assert (await phoned(web, "play", **asked))["result"] == {"played": True}


@pytest.mark.usefixtures("sent")
async def test_a_phones_spotify_player_is_told_to_play_by_jukebox(
    hass, hass_client, aioclient_mock
):
    told = []
    status = 204

    async def play(method, url, data):
        told.append((url.query["device_id"], data))
        return AiohttpClientMockResponse(method, url, status=status)

    aioclient_mock.put(f"{API}/me/player/play", side_effect=play)
    await signed_in(hass)
    web = await hass_client()

    asked = {"device": "this-page", "uri": "spotify:track:7", "start": 1.5}
    assert (await phoned(web, "play", **asked))["result"] == {"played": True}
    assert told == [("this-page", {"uris": ["spotify:track:7"], "position_ms": 1500})]
    assert count(hass, "played_on_phones") == 1

    # Spotify forgot the page's player while it slept: the page connects it again.
    status = 404
    assert (await phoned(web, "play", **asked))["result"] == {"played": False}
    assert count(hass, "played_on_phones") == 2
