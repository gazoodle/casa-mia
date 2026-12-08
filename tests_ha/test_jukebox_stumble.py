"""Jukebox starts again a Spotify song that a Sonos speaker reached by itself from a
library song, which Sonos would cut off partway (stumble.py). The rule is pure.py's,
tested in tests/test_jukebox.py; this is the listener inside a real Home Assistant."""

from datetime import timedelta

import pytest
from custom_components.casa_mia_jukebox import stumble
from homeassistant.util import dt as dt_util

from test_jukebox import (  # noqa: F401  (no_speech_on_disk is a fixture)
    KITCHEN,
    add,
    no_speech_on_disk,
)

LIBRARY = "x-file-cifs://192.0.2.9/music/song.mp3"
SPOTIFY = "x-sonos-spotify:spotify%3atrack%3aabc?sid=9&flags=8232&sn=10"


async def at(hass, song, address, title, played=134):
    """The speaker reports this song, begun `played` seconds ago."""
    hass.states.async_set(
        KITCHEN,
        "playing",
        {
            "queue_position": song,
            "queue_size": 11,
            "media_content_id": address,
            "media_title": title,
            "media_position": 0,
            "media_position_updated_at": dt_util.utcnow() - timedelta(seconds=played),
            "media_duration": 134,
        },
    )
    await hass.async_block_till_done()


@pytest.fixture
async def asked(hass):
    """Every `sonos.play_queue` asked for."""
    await add(hass)
    asked = []

    async def play_queue(call):
        asked.append(dict(call.data))

    hass.services.async_register("sonos", "play_queue", play_queue)
    return asked


AGAIN = {"entity_id": KITCHEN, "queue_position": 6}


async def test_the_speakers_own_move_into_spotify_is_started_again_twice(hass, asked):
    await at(hass, 6, LIBRARY, "A Library Song")
    await at(hass, 7, SPOTIFY, "A Spotify Song", played=0)
    assert asked == [AGAIN]

    # The song started again reports the same place: nothing more is asked.
    await at(hass, 7, SPOTIFY, "A Spotify Song", played=1)
    assert asked == [AGAIN]

    # The speaker gives up on it and skips on: the start that holds.
    await at(hass, 8, SPOTIFY, "The Next Song", played=0)
    assert asked == [AGAIN, AGAIN]

    # Back on the song, and later on to the next by itself: left alone.
    await at(hass, 7, SPOTIFY, "A Spotify Song", played=0)
    await at(hass, 8, SPOTIFY, "The Next Song", played=0)
    assert asked == [AGAIN, AGAIN]


async def test_a_move_off_the_song_after_the_speaker_would_have_given_up_is_left(
    hass, asked, monkeypatch
):
    monkeypatch.setattr(stumble, "GIVES_UP_WITHIN", 0)
    await at(hass, 6, LIBRARY, "A Library Song")
    await at(hass, 7, SPOTIFY, "A Spotify Song", played=0)
    await at(hass, 8, SPOTIFY, "The Next Song", played=0)
    assert asked == [AGAIN]


async def test_next_pressed_before_the_library_songs_end_is_left(hass, asked):
    await at(hass, 6, LIBRARY, "A Library Song", played=60)
    await at(hass, 7, SPOTIFY, "A Spotify Song", played=0)
    assert asked == []
