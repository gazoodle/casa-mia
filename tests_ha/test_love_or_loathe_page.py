"""Love it or Loathe it's page in Casa Mia, inside a real Home Assistant: what it is
pushed, and the commands it sends (admin.py). Its helpers are test_love_or_loathe.py's."""

import pytest
from custom_components.casa_mia_love_or_loathe.const import DOMAIN
from homeassistant.core import Context
from homeassistant.exceptions import ServiceValidationError
from pytest_homeassistant_custom_component.common import async_capture_events

from test_love_or_loathe import (
    GROUP,
    HOME,
    JAZZ,
    PLAYER,
    SENSOR,
    Page,
    a_group,
    a_station,
    add,
    play,
    settled,
)


async def test_the_page_is_pushed_what_each_player_is_playing(hass, hass_ws_client):
    entry, _calls = await add(
        hass, a_group("Dreadful", patterns="*dreadful*"), a_station("Jazz", JAZZ)
    )
    page = Page(hass, await hass_ws_client(hass))

    view = await page.open()
    (shown,) = view["entries"]
    (group,) = shown["groups"]
    assert shown["running"] and shown["players"] == [PLAYER]
    assert (group["name"], group["feeling"], group["home"]) == (
        "Dreadful",
        "loathe",
        "loathe",
    )
    assert (
        shown["stations"][0]
        == {"id": shown["stations"][0]["id"], "name": "Jazz"} | JAZZ
    )
    assert shown["playing"][PLAYER]["title"] == "Something Ordinary"
    assert shown["playing"][PLAYER]["group"] is None
    assert "christmas" in view["libraries"]
    assert {"entity_id": PLAYER, "name": "kitchen"} in view["players"]

    play(hass, "A Dreadful Song", "A Band", **HOME)
    (shown,) = (await page.view())["entries"]
    assert (
        shown["playing"][PLAYER]
        == {
            "state": "playing",
            "title": "A Dreadful Song",
            "artist": "A Band",
            "group": group["id"],
            "repeats": 0,
            "source": None,
        }
        | HOME
    )
    assert shown["last"]["result"] == "muted until the next track"

    # Not running, it says so, and nothing of what was playing.
    await hass.config_entries.async_unload(entry.entry_id)
    (shown,) = (await page.view())["entries"]
    assert not shown["running"] and shown["playing"] == {}
    assert shown["groups"] == [group]


async def test_the_page_saves_groups_and_stations_and_is_refused_as_the_form_is(
    hass, hass_ws_client
):
    entry, _calls = await add(hass)
    page = Page(hass, await hass_ws_client(hass))
    await page.open()

    switch = {"action": "switch", "amount": 0, "minutes": 5}
    refused = await page.change(
        "save_group", entry, name="Dreadful", **GROUP | {"loathe": switch}
    )
    assert refused.startswith("Add a station to switch to first")
    refused = await page.change(
        "save_group", entry, name="Dreadful", patterns="*", **GROUP
    )
    assert refused.startswith("A line of nothing but *")

    assert not await page.change("save_station", entry, name="Jazz", **JAZZ)
    assert not await page.change(
        "save_group",
        entry,
        name="Dreadful",
        patterns="*dreadful*",
        person="person.ann",
        **GROUP,
    )
    (shown,) = (await page.view())["entries"]
    (group,), (station,) = shown["groups"], shown["stations"]
    assert group["patterns"] == "*dreadful*" and group["person"] == "person.ann"
    assert station["name"] == "Jazz"

    # Saved, it acts at once on what is playing, as a save from the form does.
    play(hass, "A Dreadful Song", "A Band", **HOME)
    assert (await page.view())["entries"][0]["last"]["group"] == "Dreadful"

    # Ignored from the page, it is still Ann's loathed list.
    changed = GROUP | {"feeling": "ignore"}
    assert not await page.change(
        "save_group",
        entry,
        subentry_id=group["id"],
        name="Awful",
        patterns="*awful*",
        **changed,
    )
    (shown,) = (await page.view())["entries"]
    (group,) = shown["groups"]
    assert (group["name"], group["feeling"], group["home"]) == (
        "Awful",
        "ignore",
        "loathe",
    )
    assert "person" not in group

    assert not await page.change("remove", entry, subentry_id=station["id"])
    assert await page.change(
        "remove", entry, subentry_id=station["id"]
    )  # no longer there
    assert (await page.view())["entries"][0]["stations"] == []


async def test_the_page_orders_the_groups_and_changes_the_players(hass, hass_ws_client):
    entry, _calls = await add(
        hass,
        a_group("First", patterns="*song*"),
        a_group("Second", patterns="*song*"),
    )
    await add(hass, players=["media_player.shed"], title="Shed")
    page = Page(hass, await hass_ws_client(hass))
    first, second = [g["id"] for g in (await page.open())["entries"][0]["groups"]]

    play(hass, "A Song", "A Band", **HOME)
    assert (await page.view())["entries"][0]["last"]["group"] == "First"

    # A tie between two groups goes to the one the page puts first.
    assert not await page.change("order", entry, order=[second, first])
    shown = (await page.view())["entries"][0]
    assert [g["name"] for g in shown["groups"]] == ["Second", "First"]
    assert shown["playing"][PLAYER]["group"] == second

    taken = await page.change(
        "save_entry",
        entry,
        name="Kitchen",
        players=[PLAYER, "media_player.shed"],
        delay=0,
        raters=[],
        screens=[],
    )
    assert taken.startswith("One of those players is already watched")
    assert not await page.change(
        "save_entry",
        entry,
        name="Kitchen",
        players=[PLAYER, "media_player.hall"],
        delay=2,
        raters=[],
        screens=[],
    )
    shown = (await page.view())["entries"][0]
    assert (shown["title"], shown["delay"]) == ("Kitchen", 2)
    assert shown["players"] == [PLAYER, "media_player.hall"]
    # The players' own form keeps the order.
    assert [g["name"] for g in shown["groups"]] == ["Second", "First"]
    form = await hass.config_entries.options.async_init(entry.entry_id)
    await hass.config_entries.options.async_configure(
        form["flow_id"], {"players": [PLAYER], "delay": 0}
    )
    assert entry.options["order"] == [second, first]


async def test_what_happened_is_kept_and_an_entry_can_be_switched_off(
    hass, hass_ws_client
):
    entry, calls = await add(hass, a_group("Dreadful", patterns="*dreadful*"))
    page = Page(hass, await hass_ws_client(hass))
    await page.open()
    logbook = async_capture_events(hass, "logbook_entry")

    async def happened():
        """The trail's lines, the oldest first, as (what about, the words)."""
        (shown,) = (await page.view())["entries"]
        return [(line["kind"], line["text"]) for line in reversed(shown["trail"])]

    # A match, then what was done; and at the next track, what was put back.
    play(hass, "A Dreadful Song", "A Band")
    assert (await happened())[-2:] == [
        ("match", "A Dreadful Song by A Band is in Dreadful (loathe)"),
        ("change", "Muted until the next track"),
    ]
    play(hass, "A Fine Song", "A Band", is_volume_muted=True)
    assert (await happened())[-1] == ("back", "Unmuted")

    # Home Assistant's Logbook has each line too, against the Last match sensor.
    assert logbook[-1].data == {
        "name": "Love it or Loathe it",
        "message": "kitchen: Unmuted",
        "domain": DOMAIN,
        "entity_id": SENSOR,
    }

    # A match with nothing done says why.
    play(hass, "A Dreadful Tune", group_members=["media_player.hall", PLAYER])
    assert (await happened())[-1] == (
        "skip",
        "Nothing done: media_player.hall leads its speaker group and acts for it",
    )

    # Switched off, it watches nothing; the trail outlives the restart of the watching.
    switch = "switch.love_it_or_loathe_it_watching"
    assert hass.states.get(switch).state == "on"
    await hass.services.async_call(
        "switch", "turn_off", {"entity_id": switch}, blocking=True
    )
    (shown,) = (await page.view())["entries"]
    assert not shown["enabled"] and shown["playing"] == {}
    assert (await happened())[-2:] == [
        ("stop", "Stopped"),
        ("start", "Started, but switched off: nothing is watched"),
    ]
    muted = len(calls["volume_mute"])
    play(hass, "Another Dreadful Song", "A Band")
    await settled(hass)
    assert len(calls["volume_mute"]) == muted

    # On again from the page, it acts on what is playing. The change's own line may come
    # before or after the restart it causes: Home Assistant starts the reload eagerly,
    # and it can finish inside the call that made the change (it did on GitHub's
    # runners, 2026-11-13). What follows the restart is fixed: the song matched, muted.
    assert not await page.change("enable", entry, enabled=True)
    lines = await happened()
    assert ("edit", "Changed from the page: switched on") in lines
    restarted = max(n for n, (kind, _) in enumerate(lines) if kind == "start")
    assert lines[restarted][1].startswith("Started watching")
    assert ("change", "Muted until the next track") in lines[restarted:]
    assert hass.states.get(switch).state == "on"


async def test_the_thumbs_are_told_whether_the_song_is_already_rated(
    hass, hass_ws_client, hass_admin_user
):
    hass.states.async_set("person.ann", "home", {"user_id": hass_admin_user.id})
    hass.states.async_set("person.ben", "home", {"user_id": "ben-login"})
    entry, _calls = await add(
        hass,
        a_group("Stars", "love", "event", patterns="*song*"),
        raters=["person.ann", "person.ben"],
    )
    ws = await hass_ws_client(hass)
    n = iter(range(1, 100))

    async def follow(entity, **more):
        """Subscribe; the first thing sent."""
        await ws.send_json(
            {"id": next(n), "type": f"{DOMAIN}/song", "entity_id": entity, **more}
        )
        assert (await ws.receive_json())["success"]
        return (await ws.receive_json())["event"]

    async def rate(feeling, **more):
        await hass.services.async_call(
            DOMAIN,
            "rate",
            {"entity_id": PLAYER, "feeling": feeling, **more},
            blocking=True,
            context=Context(user_id=hass_admin_user.id),
        )
        await settled(hass)

    async def told():
        """What the thumbs were last sent, each subscription's by its id."""
        await settled(hass)
        await ws.send_json({"id": next(n), "type": "ping"})
        out = {}
        while (msg := await ws.receive_json())["type"] != "pong":
            out[msg["id"]] = msg["event"]
        return out

    # The login's own person; a song a star takes in is not a rating of it.
    play(hass, "A Song", "A Band")
    await settled(hass)
    assert await follow(PLAYER) == {
        "watched": True,
        "playing": True,
        "title": "A Song",
        "artist": "A Band",
        "person": "person.ann",
        "feeling": None,
        "refused": None,
    }
    # A card that names its person, as on a wall tablet; and a player nobody watches.
    assert (await follow(PLAYER, person="person.ben"))["person"] == "person.ben"
    assert not (await follow("media_player.shed"))["watched"]

    # Rated, the thumb lights for her and not for him; cleared, it goes out again.
    await rate("love")
    lit = await told()
    assert lit[1]["feeling"] == "love" and 2 not in lit
    await rate("loathe", person="person.ben")
    assert (await told())[2]["feeling"] == "loathe"
    await rate("clear")
    assert (await told())[1]["feeling"] is None

    # The next track is sent as it comes on.
    play(hass, "Another", "A Band")
    assert (await told())[1]["title"] == "Another"

    # The cards say which version is served, to offer a reload after an update.
    await ws.send_json({"id": next(n), "type": f"{DOMAIN}/cards"})
    assert (await ws.receive_json())["result"]["version"]


async def test_only_the_people_chosen_may_rate_and_nobody_at_first(
    hass, hass_ws_client, hass_admin_user
):
    hass.states.async_set("person.ann", "home", {"user_id": "ann-login"})
    hass.states.async_set("person.ben", "home", {"user_id": "ben-login"})
    entry, _calls = await add(hass)
    page = Page(hass, await hass_ws_client(hass))
    view = await page.open()
    assert view["entries"][0]["raters"] == [] and view["entries"][0]["screens"] == []
    assert {"id": hass_admin_user.id, "name": hass_admin_user.name} in view["users"]

    async def rate(login, **more):
        await hass.services.async_call(
            DOMAIN,
            "rate",
            {"entity_id": PLAYER, "feeling": "love", **more},
            blocking=True,
            context=Context(user_id=login),
        )
        await settled(hass)

    def refused(match):
        return pytest.raises(ServiceValidationError, match=match)

    # A new entry: nobody may rate, and no group is made for anyone.
    with refused("is not one of the people who may rate"):
        await rate("ann-login")
    assert not entry.subentries

    # Ann is chosen from the page, and the wall tablet's login may rate for her.
    assert not await page.change(
        "save_entry",
        entry,
        name=entry.title,
        players=[PLAYER],
        delay=0,
        raters=["person.ann"],
        screens=["the-tablet"],
    )
    await rate("ann-login")
    await rate("the-tablet", person="person.ann")
    assert [g.title for g in entry.subentries.values()] == ["Loved by ann"]

    # Ben isn't chosen, as himself or named by the tablet; a guest can't name Ann.
    with refused("person.ben is not one of the people"):
        await rate("ben-login")
    with refused("person.ben is not one of the people"):
        await rate("the-tablet", person="person.ben")
    with refused("may not rate for someone else"):
        await rate("a-guest", person="person.ann")
    assert len(entry.subentries) == 1

    # An administrator may name a person, and so may an automation (no login at all).
    await rate(hass_admin_user.id, person="person.ann")
    await rate(None, person="person.ann")

    # The form in Home Assistant shows the two lists, and an emptied one is empty.
    form = await hass.config_entries.options.async_init(entry.entry_id)
    assert {"raters", "screens"} <= {key.schema for key in form["data_schema"].schema}
    await hass.config_entries.options.async_configure(
        form["flow_id"],
        {"players": [PLAYER], "delay": 0, "screens": [hass_admin_user.id]},
    )
    await settled(hass)
    assert entry.options["raters"] == []
    assert entry.options["screens"] == [hass_admin_user.id]
    with refused("is not one of the people who may rate"):
        await rate("ann-login")
