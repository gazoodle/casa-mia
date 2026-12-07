"""The parts of Jukebox that need no Home Assistant: what an announcement plays, and
following a clip on a speaker from the speaker's own reports.

A Sonos speaker reports its clips over its local websocket as `audioClipStatus` messages.
Measured on real speakers, 2026-11-23:

- A clip sent while another plays cuts the first off (`INTERRUPTED`): Sonos does not line
  them up, so Jukebox does, and needs to know when each has ended.
- The first report after subscribing is the speaker's last clip, already `DONE`, from
  whenever that was. Home Assistant doesn't hand back the id of the clip it sent, so ours
  is the first one that wasn't in that report.
"""

from __future__ import annotations

from collections.abc import Mapping
from difflib import get_close_matches
from typing import Any
from urllib.parse import urlsplit

# A room's result.
PLAYED = "played"
QUIET = "quiet_hours"
UNAVAILABLE = "unavailable"
NOT_SONOS = "not_sonos"
NO_CLIPS = "no_audio_clips"
NO_ANSWER = "no_answer"
TOO_LATE = "too_late"
INTERRUPTED = "interrupted"
FAILED = "failed"

# The whole announcement's: every room, some, or none. A room in quiet hours was not
# meant to play, so it counts for neither.
ALL, PARTLY, NOTHING = "played", "partly", "nothing"

# A clip's statuses that are not its end.
_GOING = {"ACTIVE", "QUEUED"}
_ENDS = {"DONE": PLAYED, "INTERRUPTED": INTERRUPTED}


def clips(chime: str, media: str, said: str) -> list[str]:
    """What one announcement plays, in order: `said` is the message's media id. Empty
    strings are left out."""
    return [clip for clip in (chime, media, said) if clip]


def address(configuration_url: str | None) -> str | None:
    """A speaker's address, from the link Home Assistant's Sonos integration gives its
    device (`http://<address>:1400/...`)."""
    return urlsplit(configuration_url or "").hostname


def has_clips(info: dict) -> bool:
    """Whether a speaker can play a clip over what it is playing. An S1 speaker can't."""
    return "AUDIO_CLIP" in info.get("device", info).get("capabilities", ())


class Watch:
    """Follows one clip through a speaker's reports. Give it every report in turn:
    the first only says which clips are old; after that it answers with our clip's
    result once it has ended."""

    def __init__(self) -> None:
        self.old: set[str] | None = None

    @property
    def ready(self) -> bool:
        return self.old is not None

    def feed(self, body: dict) -> str | None:
        if "audioClips" not in body:
            return None
        if self.old is None:
            self.old = {clip["id"] for clip in body["audioClips"]}
            return None

        for clip in body["audioClips"]:
            if clip["id"] not in self.old and clip.get("status") not in _GOING:
                return _ENDS.get(clip.get("status"), FAILED)
        return None


def summary(rooms: dict[str, str]) -> str:
    """One word for a whole announcement, from each room's result."""
    meant = [result for result in rooms.values() if result != QUIET]
    played = meant.count(PLAYED)
    if meant and played == len(meant):
        return ALL
    return PARTLY if played else NOTHING


# How many near names a miss answers with: enough to choose from, said aloud or read.
NEAR = 5


def named(wanted: str, titles: list[str]) -> tuple[str | None, list[str]]:
    """Which saved title a name means, or the closest ones when it means none.

    The name as it is saved, whatever the capitals. Failing that, the one title that
    holds every word asked for ("80s" for "80s Hits"), since a person rarely knows the
    whole name. When several hold them, or none does, nothing is chosen: the caller is
    given the near ones to offer. Only ever among the titles handed in, so a favourite
    is never mistaken for something else in the house.
    """
    said = wanted.strip().casefold()
    saved = {title.strip().casefold(): title for title in titles}
    if said in saved:
        return saved[said], []

    words = said.split()
    holding = [title for key, title in saved.items() if all(w in key for w in words)]
    if words and len(holding) == 1:
        return holding[0], []
    if words and holding:
        return None, holding[:NEAR]

    close = get_close_matches(said, list(saved), n=NEAR, cutoff=0.6)
    return None, [saved[key] for key in close]


# A Sonos speaker that goes on by itself from a song of the music library to a song from
# Spotify cuts the Spotify song off partway (41 to 44 s in, every time, measured on a
# real speaker 2026-12-03 and 2026-12-07), then skips on by one song or two. Spotify to
# Spotify, Spotify to library and library to library played through; the same song
# started by hand, with Jukebox's "play song N", played whole every time (stumble.py).
LIBRARY = "x-file-cifs:"
SPOTIFY_SONG = "x-sonos-spotify:"


def stumbled(
    entity: str,
    was: tuple[str, Mapping[str, Any]],
    now: tuple[str, Mapping[str, Any]],
) -> int | None:
    """The queue's song number (from 1) to start again by hand, when a speaker has just
    gone on by itself from a library song to the next song in its queue and that is a
    Spotify song. None for anything else. `was` and `now` are the player's state and
    attributes before and after; only a group's coordinator answers, since every room
    of a group reports the same move.

    ponytail: only a library file before, as seen. Widen it if another source is heard
    to do the same."""
    (was_state, before), (now_state, after) = was, now
    members = after.get("group_members") or [entity]
    if was_state != "playing" or now_state != "playing" or members[0] != entity:
        return None
    if not str(before.get("media_content_id") or "").startswith(LIBRARY):
        return None
    if not str(after.get("media_content_id") or "").startswith(SPOTIFY_SONG):
        return None

    left, reached = before.get("queue_position"), after.get("queue_position")
    size = after.get("queue_size")
    if not isinstance(left, int) or not isinstance(reached, int):
        return None
    went_on = reached == left + 1 or (reached == 1 and left == size)
    return reached if went_on else None
