"""Jukebox starts again a Spotify song that a Sonos speaker reached by itself from a
library song, which Sonos would cut off partway (stumble.py). The rule is pure.py's,
tested in tests/test_jukebox.py; this is the listener inside a real Home Assistant."""

from test_jukebox import (  # noqa: F401  (no_speech_on_disk is a fixture)
    KITCHEN,
    add,
    no_speech_on_disk,
)

LIBRARY = "x-file-cifs://192.0.2.9/music/song.mp3"
SPOTIFY = "x-sonos-spotify:spotify%3atrack%3aabc?sid=9&flags=8232&sn=10"


def at(hass, song, address, title):
    hass.states.async_set(
        KITCHEN,
        "playing",
        {
            "queue_position": song,
            "queue_size": 11,
            "media_content_id": address,
            "media_title": title,
        },
    )


async def test_the_speakers_own_move_into_spotify_is_started_again(hass):
    await add(hass)
    asked = []

    async def play_queue(call):
        asked.append(dict(call.data))

    hass.services.async_register("sonos", "play_queue", play_queue)

    at(hass, 6, LIBRARY, "A Library Song")
    await hass.async_block_till_done()
    at(hass, 7, SPOTIFY, "A Spotify Song")
    await hass.async_block_till_done()
    assert asked == [{"entity_id": KITCHEN, "queue_position": 6}]

    # The song started again reports the same place: nothing more is asked.
    at(hass, 7, SPOTIFY, "A Spotify Song")
    await hass.async_block_till_done()
    assert len(asked) == 1
