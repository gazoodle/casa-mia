"""What there is to play, asked from outside the page, inside a real Home Assistant:
the `search` and `open` actions and the refs they answer with, which `play` plays by.
The library and Spotify are test_jukebox_page.py's stand-ins."""

import pytest
from custom_components.casa_mia_jukebox import lookup
from homeassistant.exceptions import ServiceValidationError
from test_jukebox_page import (  # noqa: F401  (library and sent are fixtures)
    a_spotify,
    library,
    sent,
)

from test_jukebox import KITCHEN

SONG = "x-file-cifs://nas.example/a.mp3"


async def _ask(hass, action, **data):
    return await hass.services.async_call(
        "casa_mia_jukebox", action, data, blocking=True, return_response=True
    )


@pytest.mark.usefixtures("library")
async def test_a_search_answers_a_short_ref_and_no_address(hass):
    ours, _spotify = (await _ask(hass, "search", query="paper"))["sources"]

    song, album = ours["items"]
    assert song == {
        "title": "Paper Lanterns",
        "kind": "Songs",
        "ref": lookup.REFS.of(SONG, song_kind := "track"),
    }
    assert song["ref"].startswith("lib:") and len(song["ref"]) == 12
    assert lookup.REFS.found(song["ref"]) == {
        "media_content_id": SONG,
        "media_content_type": song_kind,
    }
    # An album holds songs, so it says it can be opened.
    assert album["open"] is True and "play" not in album


@pytest.mark.usefixtures("library")
async def test_a_thing_of_spotifys_is_its_own_ref_and_an_artist_is_listed(
    hass, aioclient_mock
):
    async def search(query, kinds, limit):
        artist = {"name": "The Marigolds", "uri": "spotify:artist:1", "images": []}
        return {"artists": {"items": [artist]}}

    await a_spotify(hass, aioclient_mock, search)
    _ours, spotify = (await _ask(hass, "search", query="marigolds"))["sources"]

    # An artist of Spotify's can't be played, and is still told of: it can be opened.
    assert spotify["items"] == [
        {
            "title": "The Marigolds",
            "kind": "Artists",
            "ref": "spotify:artist:1",
            "open": True,
            "play": False,
        }
    ]
    # Spotify's own name needs no remembering: it is known after a restart too.
    assert lookup.Refs().found("spotify:album:3") == {
        "media_content_id": "spotify:album:3",
        "media_content_type": "album",
    }


@pytest.mark.usefixtures("library")
async def test_what_a_thing_found_holds_is_listed_by_its_ref(hass):
    ours, _spotify = (await _ask(hass, "search", query="paper"))["sources"]
    album = ours["items"][1]

    inside = await _ask(hass, "open", ref=album["ref"])

    assert inside == {
        "title": "Slow Sunday",
        "items": [
            {"title": "Paper Lanterns", "kind": "track", "ref": ours["items"][0]["ref"]}
        ],
    }


@pytest.mark.usefixtures("library")
async def test_a_ref_nobody_was_given_is_refused_with_what_to_do(hass):
    with pytest.raises(ServiceValidationError, match="search for it again"):
        await _ask(hass, "open", ref="lib:00000000")
    with pytest.raises(ServiceValidationError, match="search for it again"):
        await _ask(hass, "play", rooms=[KITCHEN], ref="lib:00000000")


@pytest.mark.usefixtures("library")
async def test_play_plays_a_thing_by_its_ref(hass, sent):  # noqa: F811
    ours, _spotify = (await _ask(hass, "search", query="paper"))["sources"]

    answer = await _ask(hass, "play", rooms=[KITCHEN], ref=ours["items"][0]["ref"])

    assert answer["media_content_id"] == SONG
    assert sent[-1][1]["media_content_id"] == SONG


async def test_play_takes_one_way_of_saying_what_to_play(hass, sent):  # noqa: F811
    for data in (
        {},
        {"favourite": "Jazz", "ref": "spotify:album:3"},
        {"ref": "spotify:album:3", "media_content_id": "x", "media_content_type": "y"},
    ):
        with pytest.raises(ServiceValidationError, match="Give one of"):
            await _ask(hass, "play", rooms=[KITCHEN], **data)


def test_the_oldest_refs_are_forgotten_first():
    refs = lookup.Refs()
    refs.KEPT = 2
    first, second = refs.of("a", "track"), refs.of("b", "track")
    refs.of("a", "track")  # given again, so it is the newest
    refs.of("c", "track")

    assert refs.found(first)["media_content_id"] == "a"
    with pytest.raises(ServiceValidationError):
        refs.found(second)
