"""What the parts of the feed share: the names of things, and a refusal."""

from __future__ import annotations

from homeassistant.exceptions import ServiceValidationError

PLAYER = "media_player"
SONOS = "sonos"
# Where a favourite can go in the queue, in Home Assistant's own words.
ENQUEUE = ("next", "add", "replace", "play")
# A Sonos favourite, as Home Assistant's browsing names its kind, and the two places in
# the queue that leave the rest of it alone.
FAVOURITE = "favorite_item_id"
LINED_UP = ("next", "add")
# What puts different music on: after one of these, what Love it or Loathe it did to the
# music before, and has finished with, is no longer said on the players.
NEW_MUSIC = frozenset({"play_media", "queue_play", "queue_clear", "queue_back", "stop"})
# The folder Home Assistant puts a favourite playlist in, and Jukebox the Sonos playlists.
PLAYLISTS = "Playlists"


class Refused(ServiceValidationError):
    """Something asked for that can't be done, in words for whoever asked.

    Home Assistant's own kind of error for a request that can't be met as it was
    made, which is what every refusal here is: no favourite of that name, a guest
    may not do this at a party. Raised from an action, Home Assistant answers its
    caller with 400 and the words, and logs no fault of Jukebox's. As a plain
    `HomeAssistantError` it answered 500, "the server failed", which was untrue and
    told an assistant calling `play` that something had broken (owner, 2026-12-06).
    It is still a `HomeAssistantError`, so everything that catches one catches this.
    """
