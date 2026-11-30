"""Jukebox's search inside a real Home Assistant: the music library and Spotify searched
together, and browsing from the page. Its stand-ins are test_jukebox_page.py's."""

import logging

import pytest
from custom_components.casa_mia_jukebox.page import BROWSE as BROWSING
from custom_components.casa_mia_jukebox.page import SEARCH
from test_jukebox_page import (  # noqa: F401  (library and sent are fixtures)
    SPEAKER,
    a_spotify,
    ask,
    library,
    sent,
)

from test_jukebox import KITCHEN


@pytest.mark.usefixtures("library")
async def test_the_library_and_spotify_are_searched_together(
    hass, hass_ws_client, caplog, aioclient_mock
):
    asked = []

    async def search(query, kinds, limit):
        asked.append((query, kinds, limit))
        artists = [{"name": "The Marigolds", "uri": "spotify:artist:1"}]
        album = {
            "name": "Slow Sunday",
            "uri": "spotify:album:3",
            "artists": artists,
            "images": [{"url": "https://images.example/cover.jpg"}],
        }
        song = {"name": "Paper Lanterns", "uri": "spotify:track:2"}
        garden = {
            "name": "Garden Party",
            "uri": "spotify:playlist:4",
            "owner": {"display_name": "Ann"},
            "images": None,
        }
        return {
            # A song's cover is its album's.
            "tracks": {"items": [song | {"artists": artists, "album": album}]},
            "albums": {"items": [album]},
            # Spotify leaves a gap for a playlist it has withdrawn.
            "playlists": {"items": [None, garden]},
            "artists": {"items": [artists[0] | {"images": []}]},
        }

    await a_spotify(hass, aioclient_mock, search)
    client = await hass_ws_client(hass)
    caplog.set_level(logging.INFO)
    found = (await ask(client, SEARCH, entity_id=KITCHEN, query="paper"))["result"]
    # Asked with Jukebox's own sign-in, never Home Assistant's Spotify integration's.
    # (The speaker is asked too, for its playlists' change number, at the same time.)
    [spotify_asked] = [
        c for c in aioclient_mock.mock_calls if not str(c[1]).startswith(SPEAKER)
    ]
    assert spotify_asked[3]["Authorization"] == "Bearer abc"

    ours, spotify = found["sources"]
    assert (ours["name"], ours["why"]) == ("Music library", None)
    assert [(i["folder"], i["title"], i["can_expand"]) for i in ours["items"]] == [
        ("Songs", "Paper Lanterns", False),
        ("Albums", "Slow Sunday", True),
    ]
    assert (spotify["name"], spotify["why"]) == ("Spotify", None)
    # No more than 10 of a kind: Spotify refuses a request for more.
    assert asked == [("paper", ["track", "album", "playlist", "artist"], 10)]
    assert [(i["folder"], i["title"], i["by"]) for i in spotify["items"]] == [
        ("Songs", "Paper Lanterns", "The Marigolds"),
        ("Albums", "Slow Sunday", "The Marigolds"),
        ("Playlists", "Garden Party", "Ann"),
        ("Artists", "The Marigolds", ""),
    ]
    # A Spotify result is Spotify's own name for it, which Sonos plays as a share link,
    # with no need of Home Assistant's Spotify integration. Sonos has none for an
    # artist: one is opened, not played.
    song, album, _, artist = spotify["items"]
    assert (song["media_content_id"], song["media_content_type"]) == (
        "spotify:track:2",
        "track",
    )
    assert not song["can_expand"] and album["can_expand"]
    assert artist["can_expand"] and not artist["can_play"]
    assert song["picture"] == album["picture"] == "https://images.example/cover.jpg"
    assert "searched for 'paper': 2 in Music library, 4 in Spotify" in caplog.text


@pytest.mark.usefixtures("library")
async def test_one_source_failing_never_hides_the_other(
    hass, hass_ws_client, aioclient_mock
):
    client = await hass_ws_client(hass)

    async def why(query):
        """The two sources' answers to a search: the library's, and Spotify's."""
        found = await ask(client, SEARCH, entity_id=KITCHEN, query=query)
        return found["result"]["sources"]

    # Jukebox not signed in to Spotify: the library's results come, and Spotify says
    # why not.
    ours, spotify = await why("paper")
    assert len(ours["items"]) == 2 and not spotify["items"]
    assert "isn't signed in to Spotify" in spotify["why"]

    # Spotify refusing the search, and the library failing too.
    async def search(query, kinds, limit):
        return 401

    await a_spotify(hass, aioclient_mock, search)
    ours, spotify = await why("broken")
    assert ours["why"] == "the library is being indexed" and not ours["items"]
    assert spotify["why"] == "Spotify refused the search (401)"


@pytest.mark.usefixtures("library")
async def test_browsing_starts_without_the_favourites_and_opens_a_place(
    hass, hass_ws_client
):
    client = await hass_ws_client(hass)
    top = (await ask(client, BROWSING, entity_id=KITCHEN))["result"]
    assert [i["title"] for i in top["items"]] == ["Music Library"]

    inside = await ask(
        client,
        BROWSING,
        entity_id=KITCHEN,
        media_content_type="album",
        media_content_id="A:ALBUM/Slow%20Sunday",
    )
    assert inside["result"]["title"] == "Slow Sunday"
    assert [i["title"] for i in inside["result"]["items"]] == ["Paper Lanterns"]
