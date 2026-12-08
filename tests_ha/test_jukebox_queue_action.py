"""The queue from outside the page, inside a real Home Assistant: the `queue` action,
and what `control` does to a queue and to how it is played. The speaker is the party
tests' stand-in, with three songs queued and the second playing."""

import pytest
from homeassistant.exceptions import ServiceValidationError
from test_jukebox_page import sent  # noqa: F401  (sent is a fixture)
from test_jukebox_undo import room  # noqa: F401  (room is a fixture)

from test_jukebox import GARDEN, KITCHEN

PLAYING = {
    "group_members": [KITCHEN, GARDEN],
    "media_title": "A song",
    "queue_position": 2,
    "shuffle": True,
}


async def _queue(hass, **data):
    return await hass.services.async_call(
        "casa_mia_jukebox", "queue", data, blocking=True, return_response=True
    )


async def _control(hass, **data):
    return await hass.services.async_call(
        "casa_mia_jukebox", "control", data, blocking=True, return_response=True
    )


@pytest.fixture
def asked(hass):
    """What the speakers were asked that the `sent` fixture has no stand-in for."""
    asked = []

    async def record(call):
        asked.append((call.service, dict(call.data)))

    for service in ("shuffle_set", "repeat_set", "media_seek"):
        hass.services.async_register("media_player", service, record)
    hass.services.async_register("sonos", "play_queue", record)
    return asked


async def test_the_queue_is_listed_from_the_song_that_is_playing(hass, room):  # noqa: F811
    hass.states.async_set(KITCHEN, "playing", PLAYING)

    answer = await _queue(hass, room=KITCHEN)

    assert answer | {"songs": None} == {
        "room": KITCHEN,
        "playing": 2,
        "total": 3,
        "shuffle": True,
        "repeat": "off",
        "songs": None,
    }
    # Each song carries its number in the queue, which `play_from` takes.
    assert [song["song"] for song in answer["songs"]] == [2, 3]
    assert set(answer["songs"][0]) == {"song", "title", "by", "album"}


async def test_the_queue_is_listed_a_few_at_a_time_from_any_song(hass, room):  # noqa: F811
    hass.states.async_set(KITCHEN, "playing", PLAYING)

    answer = await _queue(hass, room=KITCHEN, start=1, limit=2)

    assert [song["song"] for song in answer["songs"]] == [1, 2]
    assert answer["total"] == 3


async def test_a_queue_that_is_not_what_plays_is_listed_from_its_start(hass, room):  # noqa: F811
    """A radio station plays beside the queue, which is still there."""
    station = {"group_members": [KITCHEN], "media_channel": "Harbour FM"}
    hass.states.async_set(KITCHEN, "playing", {**station, "queue_position": 2})

    answer = await _queue(hass, room=KITCHEN)

    assert answer["playing"] is None
    assert [song["song"] for song in answer["songs"]] == [1, 2, 3]


async def test_the_queue_of_a_room_that_is_not_sonos_is_refused(hass, room):  # noqa: F811
    with pytest.raises(ServiceValidationError, match="not a Sonos room"):
        await _queue(hass, room="media_player.nowhere")


async def test_control_clears_the_queue_and_puts_it_back(hass, room):  # noqa: F811
    """Asked of the kitchen and garden together, which have one queue: once."""
    await _control(hass, rooms=[KITCHEN, GARDEN], action="clear_queue")
    assert room.speaker.queue == []
    assert room.speaker.asked.count("RemoveAllTracksFromQueue") == 1

    await _control(hass, rooms=[KITCHEN], action="restore_queue")
    assert room.speaker.queue == ["a", "b", "c"]


async def test_control_changes_how_the_queue_is_played(hass, room, asked):  # noqa: F811
    await _control(hass, rooms=[KITCHEN, GARDEN], action="shuffle")
    await _control(hass, rooms=[KITCHEN], action="unshuffle")
    await _control(hass, rooms=[KITCHEN], action="repeat", repeat="all")
    await _control(hass, rooms=[KITCHEN], action="seek", seconds=90)
    await _control(hass, rooms=[KITCHEN], action="play_from", song=3)

    assert asked == [
        ("shuffle_set", {"entity_id": KITCHEN, "shuffle": True}),
        ("shuffle_set", {"entity_id": KITCHEN, "shuffle": False}),
        ("repeat_set", {"entity_id": KITCHEN, "repeat": "all"}),
        ("media_seek", {"entity_id": KITCHEN, "seek_position": 90}),
        # The speaker numbers its queue from 0.
        ("play_queue", {"entity_id": KITCHEN, "queue_position": 2}),
    ]


async def test_control_refuses_a_queue_action_given_too_little(hass, room, asked):  # noqa: F811
    for action, say in (
        ("repeat", "how to repeat"),
        ("seek", "how far into the song"),
        ("play_from", "which song of the queue"),
    ):
        with pytest.raises(ServiceValidationError, match=say):
            await _control(hass, rooms=[KITCHEN], action=action)
    assert asked == []


async def test_control_moves_a_song_and_takes_one_out(hass, room):  # noqa: F811
    await _control(hass, rooms=[KITCHEN, GARDEN], action="move", song=3, place=1)
    assert room.speaker.queue == ["c", "a", "b"]

    await _control(hass, rooms=[KITCHEN], action="remove", song=2)
    assert room.speaker.queue == ["c", "b"]


async def test_control_saves_the_queue_as_a_playlist(hass, room):  # noqa: F811
    await _control(hass, rooms=[KITCHEN], action="save_queue", name="Sunday morning")

    assert ("Sunday morning", ["a", "b", "c"]) in room.speaker.saved.values()


async def test_control_refuses_a_queue_change_given_too_little(hass, room):  # noqa: F811
    for action, data, say in (
        ("move", {"song": 2}, "what number the song is to have"),
        ("move", {"place": 2}, "which song of the queue to move"),
        ("remove", {}, "which song of the queue to take out"),
        ("save_queue", {}, "what to call the playlist"),
    ):
        with pytest.raises(ServiceValidationError, match=say):
            await _control(hass, rooms=[KITCHEN], action=action, **data)
    assert room.speaker.queue == ["a", "b", "c"]
