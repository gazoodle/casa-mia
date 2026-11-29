"""The songs' pictures (art.py): each fetched once for the whole house, through Jukebox,
kept on disk and shown at one address everywhere, to a page that holds the key. The
speakers are the page tests'."""

import asyncio
import re
from urllib.parse import quote

from custom_components.casa_mia_jukebox import art
from custom_components.casa_mia_jukebox.const import DOMAIN
from custom_components.casa_mia_jukebox.page import FEED, QUEUE, SEARCH
from homeassistant.core import SupportsResponse
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.test_util.aiohttp import (
    AiohttpClientMockResponse,
)
from test_jukebox_page import (  # noqa: F401  (sent is a fixture)
    BROWSE,
    SPEAKER,
    answered,
    ask,
    node,
    sent,  # noqa: F811
)

from test_jukebox import GARDEN, KITCHEN

# Two songs of one album: the speaker gives each a picture of its own, and the library's
# index number with it (`v`).
COVER = "/getaa?u=x-file-cifs%3a%2f%2fnas.example%2fa.mp3&v=7"
OTHER = "/getaa?u=x-file-cifs%3a%2f%2fnas.example%2fb.mp3&v=7"
NONE = "/getaa?u=x-file-cifs%3a%2f%2fnas.example%2fc.mp3&v=7"


def a_song(n, title, picture, album="Slow Sunday"):
    return (
        f'<item id="Q:0/{n}"><dc:title>{title}</dc:title>'
        f"<dc:creator>The Marigolds</dc:creator><upnp:album>{album}</upnp:album>"
        f"<upnp:albumArtURI>{picture.replace('&', '&amp;')}</upnp:albumArtURI></item>"
    )


LISTED = (
    '<DIDL-Lite xmlns:dc="http://purl.org/dc/elements/1.1/"'
    ' xmlns:upnp="urn:schemas-upnp-org:metadata-1-0/upnp/"'
    ' xmlns="urn:schemas-upnp-org:metadata-1-0/DIDL-Lite/">'
    + a_song(1, "Paper Lanterns", COVER)
    + a_song(2, "Harbour Lights", OTHER)
    + a_song(3, "Neon Arcade", NONE, album="Neon Arcade")
    + a_song(4, "From elsewhere", "https://covers.example/b.jpg", album="")
    + a_song(5, "Not to be trusted", "http://192.0.2.99/c.jpg", album="")
    + "</DIDL-Lite>"
)


def asked_of(aioclient_mock, path):
    return sum(1 for call in aioclient_mock.mock_calls if str(call[1]).endswith(path))


async def test_a_songs_picture_is_fetched_once_for_the_house_and_kept(
    hass,
    hass_ws_client,
    hass_client_no_auth,
    sent,  # noqa: F811
    aioclient_mock,
):
    aioclient_mock.post(
        BROWSE, text=answered("ContentDirectory", "Browse", Result=LISTED)
    )
    for path in (COVER, OTHER):
        aioclient_mock.get(
            f"{SPEAKER}{path}",
            content=b"a cover",
            headers={"Content-Type": "image/jpeg"},
        )
    aioclient_mock.get(f"{SPEAKER}{NONE}", status=404)
    client = await hass_ws_client(hass)
    songs = (await ask(client, QUEUE, entity_id=GARDEN))["result"]["songs"]
    pictures = hass.data[FEED].pictures
    key = pictures.key

    # The speaker's own pictures go through Jukebox, at an address of the album's: the
    # same for both its songs, and nothing in it of the room or the speaker's path. One
    # on the internet is shown from there; any other address isn't shown at all.
    album, neon, elsewhere, untrusted = [song["picture"] for song in songs[1:]]
    assert songs[0]["picture"] == album
    assert album.startswith(f"{art.URL}/{key}/") and "?" not in album
    assert neon != album and neon.startswith(f"{art.URL}/{key}/")
    assert (elsewhere, untrusted) == ("https://covers.example/b.jpg", None)

    # Asked for by two pages at once: fetched from the speaker once, for both.
    page = await hass_client_no_auth()
    got = await asyncio.gather(page.get(album), page.get(album))
    assert [g.status for g in got] == [200, 200]
    assert await got[0].read() == await got[1].read() == b"a cover"
    assert got[0].content_type == "image/jpeg"
    assert got[0].headers["Cache-Control"] == "private, max-age=31536000, immutable"
    fetched = asked_of(aioclient_mock, COVER) + asked_of(aioclient_mock, OTHER)
    assert fetched == 1

    # Listed in another room, and asked for again: the same address, from the disk.
    kitchen = (await ask(client, QUEUE, entity_id=KITCHEN))["result"]["songs"]
    assert kitchen[0]["picture"] == album
    assert (await page.get(album)).status == 200
    assert asked_of(aioclient_mock, COVER) + asked_of(aioclient_mock, OTHER) == 1

    # A song with no picture: said once by the speaker, and not asked about again.
    assert (await page.get(neon)).status == 404
    assert (await page.get(neon)).status == 404
    assert asked_of(aioclient_mock, NONE) == 1

    # After a restart: the same key, so the same addresses, and what was kept is still
    # kept, with that a song has none.
    restarted = art.Pictures(hass, lambda: frozenset({KITCHEN}), lambda: None)
    await restarted.load()
    assert restarted.key == key
    kept = await restarted.file(album.rpartition("/")[2])
    assert kept is not None and kept.read_bytes() == b"a cover"
    assert await restarted.file(neon.rpartition("/")[2]) is None
    assert asked_of(aioclient_mock, COVER) + asked_of(aioclient_mock, OTHER) == 1
    assert asked_of(aioclient_mock, NONE) == 1

    # Refused: a wrong key, and a picture Jukebox didn't list. Nothing is asked.
    asked = len(aioclient_mock.mock_calls)
    for wrong in (album.replace(key, "a-guess"), f"{art.URL}/{key}/{'0' * 24}"):
        assert (await page.get(wrong)).status == 404
    assert len(aioclient_mock.mock_calls) == asked

    # One of Spotify's comes through Jukebox too, for a tablet kept off the internet;
    # nothing else on the internet is ever fetched for a page.
    theirs = "https://i.scdn.co/image/ab67"
    relayed = pictures.shown(GARDEN, theirs)
    assert relayed == f"{art.URL}/{key}/web?u={quote(theirs, safe='')}"
    aioclient_mock.get(
        theirs, content=b"a sleeve", headers={"Content-Type": "image/jpeg"}
    )
    assert await (await page.get(relayed)).read() == b"a sleeve"
    elsewhere = quote("https://covers.example/b.jpg", safe="")
    assert (await page.get(f"{art.URL}/{key}/web?u={elsewhere}")).status == 404


async def test_a_picture_that_couldnt_be_fetched_is_fetched_again(
    hass,
    hass_ws_client,
    hass_client_no_auth,
    sent,  # noqa: F811
    aioclient_mock,
    caplog,
):
    aioclient_mock.post(
        BROWSE, text=answered("ContentDirectory", "Browse", Result=LISTED)
    )
    client = await hass_ws_client(hass)
    songs = (await ask(client, QUEUE, entity_id=GARDEN))["result"]["songs"]
    page = await hass_client_no_auth()

    # The speaker is busy: said, logged, and not kept as having no picture.
    aioclient_mock.get(f"{SPEAKER}{OTHER}", status=503)
    assert (await page.get(songs[0]["picture"])).status == 502
    assert "A song's picture couldn't be fetched" in caplog.text

    aioclient_mock.clear_requests()
    aioclient_mock.get(
        f"{SPEAKER}{OTHER}", content=b"a cover", headers={"Content-Type": "image/jpeg"}
    )
    assert await (await page.get(songs[0]["picture"])).read() == b"a cover"


async def test_the_button_fetches_every_picture_again(
    hass,
    hass_ws_client,
    hass_client_no_auth,
    sent,  # noqa: F811
    aioclient_mock,
):
    """For a cover changed in the music library: each picture is fetched again, at a
    new address, so the browsers fetch it again too."""
    aioclient_mock.post(
        BROWSE, text=answered("ContentDirectory", "Browse", Result=LISTED)
    )
    aioclient_mock.get(
        f"{SPEAKER}{OTHER}", content=b"a cover", headers={"Content-Type": "image/jpeg"}
    )
    client = await hass_ws_client(hass)
    page = await hass_client_no_auth()
    before = (await ask(client, QUEUE, entity_id=GARDEN))["result"]["songs"][0]
    assert (await page.get(before["picture"])).status == 200

    button = er.async_get(hass).async_get_entity_id(
        "button",
        DOMAIN,
        f"{hass.config_entries.async_entries(DOMAIN)[0].entry_id}_pictures_again",
    )
    await hass.services.async_call(
        "button", "press", {"entity_id": button}, blocking=True
    )

    after = (await ask(client, QUEUE, entity_id=GARDEN))["result"]["songs"][0]
    assert after["picture"] != before["picture"]
    assert (await page.get(before["picture"])).status == 404
    assert (await page.get(after["picture"])).status == 200
    assert asked_of(aioclient_mock, OTHER) == 2


async def test_a_picture_from_a_search_of_the_library_is_fetched_once(
    hass,
    hass_ws_client,
    hass_client_no_auth,
    sent,  # noqa: F811
    aioclient_mock,
    monkeypatch,
):
    """Home Assistant's search gives no album and no path for a library song's picture,
    only an address of its own player's, made for one room and new at each start: it
    is fetched through that player, once."""
    # The speaker has no Sonos playlists, asked for with each search (kept.py).
    aioclient_mock.post(
        BROWSE, text=answered("ContentDirectory", "Browse", Result="<x/>", UpdateID=1)
    )
    found = node("Paper Lanterns", "x-file-cifs://nas.example/a.mp3")
    found["thumbnail"] = "/api/media_player_proxy/media_player.kitchen/browse_media/x"
    asked = []

    async def search(call):
        return {
            KITCHEN: {
                "result": [found] if call.data["media_content_type"] == "track" else []
            }
        }

    hass.services.async_register(
        "media_player", "search_media", search, supports_response=SupportsResponse.ONLY
    )

    class Player(art.MediaPlayerEntity):
        async def async_get_browse_image(self, kind, thing, image=None):
            asked.append((kind, thing))
            return b"a cover", "image/png"

    class Players:
        def get_entity(self, room):
            return Player() if room == KITCHEN else None

    monkeypatch.setitem(hass.data, art.DATA_COMPONENT, Players())
    client = await hass_ws_client(hass)
    result = (await ask(client, SEARCH, entity_id=KITCHEN, query="paper"))["result"]
    picture = result["sources"][0]["items"][0]["picture"]
    assert picture.startswith(f"{art.URL}/{hass.data[FEED].pictures.key}/")

    page = await hass_client_no_auth()
    for _ in range(2):
        got = await page.get(picture)
        assert got.content_type == "image/png" and await got.read() == b"a cover"
    assert asked == [("track", "x-file-cifs://nas.example/a.mp3")]


async def test_a_playlists_tile_is_made_of_the_covers_of_its_first_albums(
    hass,
    sent,  # noqa: F811
    aioclient_mock,
):
    def song(n, album):
        return (
            f'<item id="SQ:4/{n}"><res>x-file-cifs://nas.example/{n}.mp3</res>'
            f"<upnp:album>{album}</upnp:album>"
            f"<upnp:albumArtURI>/getaa?u={n}</upnp:albumArtURI></item>"
        )

    albums = ["Harbour Lights", "Harbour Lights", "Neon Arcade", "Lido", "Slow", "More"]
    didl = (
        '<DIDL-Lite xmlns:dc="http://purl.org/dc/elements/1.1/"'
        ' xmlns:upnp="urn:schemas-upnp-org:metadata-1-0/upnp/"'
        ' xmlns="urn:schemas-upnp-org:metadata-1-0/DIDL-Lite/">{}</DIDL-Lite>'
    )
    lists = {
        "SQ:": '<container id="SQ:4"><dc:title>Lido Nights</dc:title></container>',
        "SQ:4": "".join(song(n, album) for n, album in enumerate(albums)),
    }
    asked = []

    async def browsed(method, url, data):
        what = re.search(r"<ObjectID>(.*?)</ObjectID>", data.decode())[1]
        asked.append(what)
        result = didl.format(lists[what])
        text = answered("ContentDirectory", "Browse", Result=result, UpdateID=5)
        return AiohttpClientMockResponse(method, url, text=text)

    aioclient_mock.post(BROWSE, side_effect=browsed)
    feed = hass.data[FEED]
    found = [
        {"playlist": True, "media_content_id": "SQ:4"},
        {"playlist": False, "media_content_id": "FV:2/1"},
    ]
    await art.tiled(feed, KITCHEN, found)

    # Four, one for each album and not two of the same; a favourite is left alone. Each
    # is its album's, the address any song of that album is shown with, in any room.
    shown = feed.pictures.shown
    pictures = [shown(GARDEN, f"/getaa?u={n}", "", albums[n]) for n in (1, 2, 3, 4)]
    assert found[0]["pictures"] == pictures
    assert "pictures" not in found[1]

    # From the copy of the playlists (kept.py): shown again with nothing changed, the
    # speaker is asked for its change number alone, not about every playlist. Shown in
    # another room, each picture has the same address, which the browser has kept.
    asked.clear()
    await art.tiled(feed, GARDEN, found)
    assert asked == ["SQ:"] and found[0]["pictures"] == pictures
