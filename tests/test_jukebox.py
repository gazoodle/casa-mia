"""Jukebox's parts that need no Home Assistant (pure.py): what an announcement plays, and
following a clip through a speaker's reports."""

from datetime import UTC, datetime, timedelta
from pathlib import Path

from conftest import load_component_file

pure = load_component_file("casa_mia_jukebox", "pure")


def report(*clips):
    return {"audioClips": [{"id": id, "status": status} for id, status in clips]}


def test_an_announcement_plays_its_chime_then_its_sound_then_its_words():
    said = "media-source://tts/tts.voice?message=Dinner%20is%20ready"
    assert pure.clips("/chime.wav", "/bell.mp3", said) == [
        "/chime.wav",
        "/bell.mp3",
        said,
    ]
    assert pure.clips("", "/bell.mp3", "") == ["/bell.mp3"]


def test_a_speakers_address_comes_from_its_devices_link():
    assert pure.address("http://192.0.2.7:1400/support/review") == "192.0.2.7"
    assert pure.address(None) is None


def test_the_speakers_first_report_is_an_old_clip_and_not_ours():
    watch = pure.Watch()
    assert not watch.ready

    # Subscribing answers with the last clip, long done: it must not end ours.
    assert watch.feed(report(("old", "DONE"))) is None
    assert watch.ready
    assert watch.feed(report(("old", "DONE"))) is None

    assert watch.feed(report(("ours", "ACTIVE"))) is None
    assert watch.feed(report(("ours", "DONE"))) == pure.PLAYED


def test_a_clip_cut_off_or_in_error_is_not_played():
    for status, result in (("INTERRUPTED", pure.INTERRUPTED), ("ERROR", pure.FAILED)):
        watch = pure.Watch()
        watch.feed(report())
        assert watch.feed(report(("ours", status))) == result


def test_other_messages_from_the_speaker_are_passed_over():
    watch = pure.Watch()
    assert watch.feed({}) is None
    assert not watch.ready


def test_a_speaker_says_whether_it_can_play_clips():
    assert pure.has_clips({"device": {"capabilities": ["PLAYBACK", "AUDIO_CLIP"]}})
    assert not pure.has_clips({"device": {"capabilities": ["PLAYBACK"]}})


def test_quiet_rooms_dont_make_an_announcement_partial():
    assert pure.summary({"a": pure.PLAYED, "b": pure.QUIET}) == pure.ALL
    assert pure.summary({"a": pure.PLAYED, "b": pure.UNAVAILABLE}) == pure.PARTLY
    assert pure.summary({"a": pure.QUIET}) == pure.NOTHING
    assert pure.summary({"a": pure.NO_ANSWER}) == pure.NOTHING


# ---- The house's music, as the page shows it (house.py) ----

house = load_component_file("casa_mia_jukebox", "house")

KITCHEN, GARDEN, PORCH, SHED = (
    f"media_player.{room}" for room in ("kitchen", "garden", "porch", "shed")
)
RADIO = {"media_title": "A song", "media_channel": "Harbour FM", "volume_level": 0.2}


def test_a_group_is_drawn_once_from_its_coordinator_and_a_lone_idle_room_is_quiet():
    together = {**RADIO, "group_members": [KITCHEN, GARDEN]}
    model = house.house(
        {
            GARDEN: ("Garden", "playing", {**together, "volume_level": 0.31}),
            KITCHEN: ("Kitchen", "playing", together),
            PORCH: ("Porch", "idle", {"group_members": [PORCH]}),
            SHED: ("Shed", "unavailable", {}),
        }
    )

    playing, quiet = model["groups"]
    assert (playing["id"], playing["rooms"]) == (KITCHEN, [KITCHEN, GARDEN])
    assert (playing["state"], playing["kind"]) == ("playing", house.RADIO)
    assert not playing["quiet"]
    assert (quiet["id"], quiet["quiet"], quiet["kind"]) == (PORCH, True, house.NOTHING)

    # Each room keeps its own volume. One that isn't answering is listed, in no group.
    assert model["rooms"][GARDEN] == {
        "name": "Garden",
        "volume": 31,
        "muted": False,
        "available": True,
    }
    assert not model["rooms"][SHED]["available"]
    assert house.group_of(model, GARDEN) is playing
    assert house.group_of(model, SHED) is None


def test_the_players_keep_the_order_the_owner_arranged_them_in():
    def ids(*order):
        playing = {name: (name.title(), "playing", RADIO) for name in "cba"}
        quiet = {"q": ("Quiet", "idle", {})}
        together = {"x": ("X", "playing", {**RADIO, "group_members": ["x", "y"]})}
        follows = {"y": ("Y", "playing", {**RADIO, "group_members": ["x", "y"]})}
        model = house.house({**playing, **quiet, **together, **follows}, order)
        return "".join(group["id"] for group in model["groups"])

    # Left alone: by name, and a quiet room after everything that plays.
    assert ids() == "abcxq"
    # Arranged: those first, in that order. A group stands where the first of its
    # rooms was put, and a room nobody has arranged comes after, by name.
    assert ids("c", "y", "a") == "cxabq"
    assert ids("q", "b") == "bacxq"


def test_what_a_speaker_is_playing_from():
    assert house.kind({"media_title": "A song"}) == house.QUEUE
    assert house.kind(RADIO) == house.RADIO
    assert house.kind({"media_content_id": "x-sonos-htastream:R:spdif"}) == house.TV
    assert house.kind({"media_content_id": "x-rincon-stream:R"}) == house.LINE_IN
    assert house.kind({}) == house.NOTHING


def test_a_groups_one_slider_moves_every_room_by_the_same_amount():
    # The slider shows the average, 20; moved to 30, each room goes up by 10.
    assert house.shifted({KITCHEN: 30, GARDEN: 10}, 30) == {KITCHEN: 40, GARDEN: 20}
    # No room goes below nothing or above full, and one with no volume is left alone.
    assert house.shifted({KITCHEN: 95, GARDEN: 5, SHED: None}, 60) == {
        KITCHEN: 100,
        GARDEN: 15,
    }
    assert house.shifted({SHED: None}, 60) == {}


def test_every_jukebox_card_can_be_edited_without_yaml():
    """A card that doesn't describe its options gets no visual editor in Home Assistant,
    only YAML (owner, 2026-11-24: the Quiet rooms card had none)."""
    cards = Path(__file__).parent.parent / "integration/cards/src/jukebox"
    registered = (cards / "index.ts").read_text().count("\nregister(")
    # Either a form Home Assistant draws, or an editor of the card's own.
    forms = sum(
        (cards / name).read_text().count(f"static {how}()")
        for name in ("card.ts", "micro.ts", "pieces.ts")
        for how in ("getConfigForm", "getConfigElement")
    )
    assert registered == forms == 5


def test_no_script_of_spotifys_is_put_into_home_assistants_page():
    """Spotify's player runs in Spotify's own frame, driven by the page (spotify.ts).
    Its script would run code fetched from Spotify with the access of whoever is signed
    in (hacs/default#14999)."""
    component = Path(__file__).parent.parent / "integration/custom_components"
    bundle = (component / "casa_mia_jukebox/www/cards.js").read_text()
    assert "sdk.scdn.co/spotify-player.js" not in bundle
    assert "sdk.scdn.co/embedded/index.html" in bundle


def test_a_speaker_playing_with_no_title_is_not_a_quiet_room():
    """Some streams give neither a title nor a station's name. Playing is playing."""
    bare = {"media_content_id": "aac://stream", "volume_level": 0.3}
    model = house.house({"media_player.den": ("Den", "playing", bare)})
    [group] = model["groups"]
    assert (
        group["kind"] == "radio" and not group["quiet"] and group["state"] == "playing"
    )

    # A station that Home Assistant has no name for is still a station, song or no song.
    assert house.kind({**bare, "media_title": "A song"}, True) == "radio"

    # Anything else playing with no title is a song of a queue, length or no length;
    # the same speaker stopped is quiet.
    assert house.kind({"media_content_id": "x-sonosapi-hls-static:a"}, True) == "queue"
    bare = {"media_content_id": "http://example/clip.mp3"}
    [idle] = house.house({"media_player.den": ("Den", "idle", bare)})["groups"]
    assert idle["kind"] == "nothing" and idle["quiet"]


cover = load_component_file("casa_mia_jukebox", "cover")
SONGS = [
    ("Paper Lanterns (Remastered 2011)", "The Marigolds, A Guest", "/right.jpg"),
    ("Paper Lanterns", "Somebody Else", "/wrong.jpg"),
]


def test_a_stations_song_is_found_on_spotify_whichever_way_round_it_is_named():
    assert cover.cover(("The Marigolds", "Paper Lanterns"), SONGS) == "/right.jpg"
    # A station that sends the two swapped, and one that shouts.
    assert cover.cover(("Paper Lanterns", "The Marigolds"), SONGS) == "/right.jpg"
    assert cover.cover(("THE MARIGOLDS", "PAPER LANTERNS"), SONGS) == "/right.jpg"
    # "Artist - Title" as the title, with no artist.
    assert cover.names("", "The Marigolds - Paper Lanterns") == (
        "The Marigolds",
        "Paper Lanterns",
    )
    # The title alone agreeing isn't enough: a wrong cover is worse than none.
    assert cover.cover(("Velvet Arcade", "Paper Lanterns"), SONGS) is None
    # The song whose cover is shown is the one a playlist is given: its address too.
    found = cover.best(("The Marigolds", "Paper Lanterns"), SONGS)
    assert found and found.picture == "/right.jpg" and found.uri == ""
    song = cover.Song(
        "Paper Lanterns", "The Marigolds", "/p.jpg", uri="spotify:track:x"
    )
    assert cover.best(("The Marigolds", "Paper Lanterns"), [song]) == song
    # One name only (a show's, an advert's) is never looked for.
    assert cover.names("", "The Breakfast Show") is None
    assert cover.names("Harbour FM", "  ") is None


def test_a_song_by_two_artists_is_found_however_the_station_joins_their_names():
    both = [("Paper Lanterns", "The Marigolds, VELVET ARCADE", "/both.jpg")]
    for artists in (
        "The Marigolds and Velvet Arcade",
        "The Marigolds & Velvet Arcade",
        "The Marigolds feat. Velvet Arcade",
        "The Marigolds ft Velvet Arcade",
        "The Marigolds featuring Velvet Arcade",
        "The Marigolds x Velvet Arcade",
        "The Marigolds with Velvet Arcade",
        "Velvet Arcade and The Marigolds",  # the other way round
        "The Marigolds",  # the first only
    ):
        assert cover.cover((artists, "Paper Lanterns"), both) == "/both.jpg", artists
    # The station names a guest that Spotify doesn't list.
    alone = [("Paper Lanterns", "The Marigolds", "/alone.jpg")]
    pair = ("The Marigolds feat. Velvet Arcade", "Paper Lanterns")
    assert cover.cover(pair, alone) == "/alone.jpg"
    # A band whose own name has "and" in it, which Spotify writes with a plus.
    tides = [("Low Tide Motel", "Juniper + The Tides", "/tides.jpg")]
    assert (
        cover.cover(("Juniper and the Tides", "Low Tide Motel"), tides) == "/tides.jpg"
    )
    # A band named by a joining word alone is still a name.
    assert (
        cover.cover(("X", "Low Tide Motel"), [("Low Tide Motel", "X", "/x.jpg")])
        == "/x.jpg"
    )
    # Somebody else joined to the right artist is not the same people.
    assert (
        cover.cover(("The Marigolds and Somebody Else", "Paper Lanterns"), both) is None
    )


def test_spotify_is_asked_for_a_song_by_its_title_and_first_artist_both_ways_round():
    # Owner's box, 2026-11-26: no cover for this one. Asked for with the guest's
    # "feat." in the words, Spotify sent karaoke versions and not the artist's own.
    pair = ("Calvin Harris feat. Rihanna", "This Is What You Came For (Radio Edit)")
    assert cover.searches(pair) == [
        'track:"this is what you came for" artist:"calvin harris"',
        # The station may have the two the wrong way round.
        'track:"calvin harris" artist:"this is what you came for"',
        # The plain words, without the asides, for what the filters are too strict for.
        "calvin harris this is what you came for",
    ]
    came = [("This Is What You Came For", "Calvin Harris, Rihanna", "/came.jpg")]
    assert cover.cover(pair, came) == "/came.jpg"

    def artist(named):
        return cover.searches((named, "Paper Lanterns"))[0].partition(" artist:")[2]

    # Only the first artist is asked for, however the station joins the rest on.
    for joined in (
        "The Marigolds and Velvet Arcade",
        "The Marigolds & Velvet Arcade",
        "The Marigolds, Velvet Arcade",
        "The Marigolds x Velvet Arcade",
        "The Marigolds ft. Velvet Arcade",
        "The Marigolds With Velvet Arcade",
    ):
        assert artist(joined) == '"the marigolds"', joined
    # A band named by a joining word, or with one inside a word, keeps its name.
    assert artist("X") == '"x"' and artist("Andover Sextet") == '"andover sextet"'
    # A name keeps its marks, and can't end the phrase it is asked in.
    assert artist('Beyoncé "B" Lantern') == '"beyoncé b lantern"'


def test_marks_hyphens_and_apostrophes_dont_stop_a_song_being_found():
    # Spotify's spelling of an artist with a mark the station leaves off.
    marked = [("Paper Lanterns", "MARIGÖLD-Z, Velvet Arcade", "/marked.jpg")]
    pair = ("Marigold-Z feat. Velvet Arcade", "Paper Lanterns")
    assert cover.cover(pair, marked) == "/marked.jpg"
    # A word one side hyphenates and the other doesn't, and an apostrophe.
    broken = [("Un-Break My Lantern", "The Marigolds", "/broken.jpg")]
    assert cover.cover(("The Marigolds", "Unbreak My Lantern"), broken) == "/broken.jpg"
    dont = [("Don't Stop The Lanterns", "The Marigolds", "/dont.jpg")]
    assert cover.cover(("The Marigolds", "Dont Stop The Lanterns"), dont) == "/dont.jpg"
    # A title's own " - " still parts it from what follows.
    live = [("Paper Lanterns - Live", "The Marigolds", "/live.jpg")]
    assert cover.cover(("The Marigolds", "Paper Lanterns"), live) == "/live.jpg"


def test_of_the_records_a_song_is_on_the_artists_own_single_gives_the_cover():
    def on(picture, by, kind, date, title="Paper Lanterns"):
        return (title, "The Marigolds", picture, by, kind, date)

    hits = on("/hits.jpg", "Various Artists", "compilation", "1979")
    best = on("/best-of.jpg", "The Marigolds", "compilation", "1995")
    album = on("/album.jpg", "The Marigolds", "album", "1982-07-02")
    single = on("/single.jpg", "The Marigolds", "single", "1982-10-22")
    live = on("/live.jpg", "The Marigolds", "single", "1981", "Paper Lanterns - Live")
    again = on("/reissue.jpg", "The Marigolds", "single", "2015-03-01")
    pair = ("The Marigolds", "Paper Lanterns")

    def chosen(*songs):
        return cover.cover(pair, songs)

    # The artist's own record before a collection of anyone's, however early.
    assert chosen(hits, best) == "/best-of.jpg"
    # The earliest of the artist's own, and the single before the album.
    assert chosen(hits, best, album) == "/album.jpg"
    assert chosen(hits, best, album, again, single) == "/single.jpg"
    # The song as the station named it before a live one.
    assert chosen(live, album) == "/album.jpg"
    # A station's own aside doesn't stop that: its "(Radio Edit)" is the song itself.
    edit = ("The Marigolds", "Paper Lanterns (Radio Edit)")
    assert cover.cover(edit, (live, album)) == "/album.jpg"
    # A song that is only on a collection still has a cover.
    assert chosen(hits) == "/hits.jpg"


tidy = load_component_file("casa_mia_jukebox", "tidy")


def a_song(title, artist="", album="", track=None):
    return {"title": title, "artist": artist, "album": album, "track": track}


def test_a_playlist_is_sorted_by_title_artist_or_album_and_can_be_put_back():
    songs = [
        a_song("10 Last", "Velvet Arcade", "Neon", 2),
        a_song("2 second", "The Marigolds", "Harbour Lights", 9),
        a_song("Borrowed", "the marigolds", "Harbour Lights", 1),
        a_song("1 First", "Velvet Arcade", "Neon", 1),
    ]
    # A number in a title is counted, not spelt: 1, 2, 10.
    assert tidy.order(songs, "title") == [3, 1, 0, 2]
    # Within an album, by track number; capitals make no difference.
    assert tidy.order(songs, "album") == [2, 1, 3, 0]
    assert tidy.order(songs, "artist") == [2, 1, 3, 0]

    # Applying an order and then its inverse leaves the list as it was.
    def apply(order, things):
        return [things[n] for n in order]

    new = tidy.order(songs, "title")
    assert apply(tidy.inverse(new), apply(new, "abcd")) == list("abcd")


def test_a_new_order_is_asked_of_the_speaker_a_few_songs_at_a_time():
    def speaker(now, tracks, places):
        """As a real speaker does it: the songs named land at their places, and the
        rest keep the order they had."""
        moved = [now[t] for t in tracks]
        rest = [x for n, x in enumerate(now) if n not in tracks]
        out = []
        for place in range(len(now)):
            out.append(moved.pop(0) if place in places else rest.pop(0))
        return out

    order = [6, 2, 5, 0, 1, 4, 3]
    now = list(range(7))
    asked = list(tidy.steps(order, each=3))
    for tracks, places in asked:
        assert places == sorted(places)  # a speaker refuses places that don't rise
        now = speaker(now, tracks, places)
    assert now == order and len(asked) == 2  # the last few were already in place
    # Nothing is asked for a list already in order.
    assert list(tidy.steps([0, 1, 2])) == []


def test_songs_that_are_in_a_playlist_twice_are_found_and_the_first_kept():
    assert tidy.repeats(["a", "b", "a", "c", "b", "a", ""]) == [2, 4, 5]


SAVED = ["Harbour FM", "80s Hits", "Christmas Party", "Christmas Carols", "Jazz"]


def test_a_name_is_the_saved_one_whatever_the_capitals():
    assert pure.named(" harbour fm ", SAVED) == ("Harbour FM", [])


def test_one_title_holding_every_word_asked_for_is_the_one_meant():
    # A person rarely knows the whole name.
    assert pure.named("80s", SAVED) == ("80s Hits", [])
    assert pure.named("party christmas", SAVED) == ("Christmas Party", [])


def test_several_that_fit_are_offered_and_none_is_chosen():
    assert pure.named("christmas", SAVED) == (
        None,
        ["Christmas Party", "Christmas Carols"],
    )


def test_a_near_miss_is_offered_and_not_played():
    assert pure.named("Harbor FM", SAVED) == (None, ["Harbour FM"])


def test_a_name_like_nothing_saved_offers_nothing():
    assert pure.named("Xmas", SAVED) == (None, [])
    assert pure.named("  ", SAVED) == (None, [])


def test_a_spotify_song_reached_by_itself_from_a_library_song_is_started_again():
    """A Sonos speaker cuts such a song off partway (pure.stumbled)."""
    room = "media_player.attic"
    library = "x-file-cifs://192.0.2.9/music/song.mp3"
    spotify = "x-sonos-spotify:spotify%3atrack%3aabc?sid=9&flags=8232&sn=10"

    began = datetime(2026, 12, 8, 12, 0, tzinfo=UTC)
    ended = began + timedelta(seconds=134)

    def at(song, address, state="playing", size=11, **more):
        return state, {
            "queue_position": song,
            "queue_size": size,
            "media_content_id": address,
            "media_position": 0,
            "media_position_updated_at": began,
            "media_duration": 134,
            **more,
        }

    def stumbled(was, now, when=ended):
        return pure.stumbled(room, was, now, when)

    assert stumbled(at(6, library), at(7, spotify)) == 7
    # Round from the last song to the first, with repeat on.
    assert stumbled(at(11, library), at(1, spotify)) == 1
    # The place last reported counts: paused a while, then played to the end.
    late = began + timedelta(seconds=600)
    resumed = at(6, library, media_position=100, media_position_updated_at=late)
    assert stumbled(resumed, at(7, spotify), late + timedelta(seconds=33)) == 7

    # Every other move plays through, so is left alone.
    assert stumbled(at(6, spotify), at(7, spotify)) is None
    assert stumbled(at(6, library), at(7, library)) is None
    assert stumbled(at(7, spotify), at(8, library)) is None
    # Next pressed before the library song's end: that move plays through too.
    assert (
        stumbled(at(6, library), at(7, spotify), ended - timedelta(seconds=20)) is None
    )
    # Nothing says how far the library song had got.
    assert stumbled(at(6, library, media_position=None), at(7, spotify)) is None
    # Chosen by hand (not the next song), or not playing on.
    assert stumbled(at(2, library), at(7, spotify)) is None
    assert stumbled(at(6, library, "paused"), at(7, spotify)) is None
    assert stumbled(at(6, library), at(7, spotify, "paused")) is None
    # Started again: the same song, so nothing more.
    assert stumbled(at(7, spotify), at(7, spotify)) is None
    # Only the group's coordinator answers for it.
    led = ["media_player.kitchen", room]
    assert stumbled(at(6, library), at(7, spotify, group_members=led)) is None


def test_a_title_wholly_inside_what_was_asked_for_is_the_one_meant():
    # A person says what kind of thing it is, and the saved name doesn't.
    assert pure.named("the jazz playlist", SAVED) == ("Jazz", [])
    assert pure.named("Harbour FM radio", SAVED) == ("Harbour FM", [])
    # Whole words only.
    assert pure.named("jazzy playlist", SAVED) == (None, [])


def test_several_titles_inside_what_was_asked_for_are_offered():
    assert pure.named("jazz or harbour fm", SAVED) == (None, ["Harbour FM", "Jazz"])


def test_a_spoken_name_has_no_apostrophe():
    saved = ["Dana's", "Dana's Road Trip"]
    assert pure.named("danas", saved) == ("Dana's", [])
    assert pure.named("Danas playlist", saved) == ("Dana's", [])
