"""Every UniFi Protect event Home Assistant hears of, kept a week, and the incident a clip's
event is in, for the Camera Commander card's Around then line
(casa_mia_commander/incidents.py)."""

from datetime import datetime, timedelta
from types import SimpleNamespace

import pytest
from custom_components.casa_mia_commander import incidents
from custom_components.casa_mia_commander.incidents import (
    GAP_MS,
    INCIDENTS,
    SPAN_MS,
    Incidents,
)
from homeassistant.const import EVENT_HOMEASSISTANT_FINAL_WRITE
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util


def _entity(hass, name: str, key: str, platform: str = "unifiprotect") -> str:
    return (
        er.async_get(hass)
        .async_get_or_create(
            "event", platform, name, suggested_object_id=name, translation_key=key
        )
        .entity_id
    )


def _fire(hass, entity: str, at: datetime, event_id: str, kind: str) -> None:
    hass.states.async_set(
        entity, at.isoformat(), {"event_type": kind, "event_id": event_id}
    )


def _write(hass) -> None:
    """The write Home Assistant makes of what waits to be saved as it stops. A second
    save within SAVE_AFTER puts the write off by Home Assistant's own clock, which
    async_fire_time_changed doesn't move."""
    hass.bus.async_fire(EVENT_HOMEASSISTANT_FINAL_WRITE)


def _ms(at: datetime) -> int:
    return int(at.timestamp() * 1000)


async def test_each_protect_detection_is_noted_once_with_its_kind(hass, hass_storage):
    gate = _entity(hass, "gate_vehicle", "vehicle")
    door = _entity(hass, "door_ring", "doorbell")
    motion = _entity(hass, "gate_motion", "motion_detection")
    other = _entity(hass, "other_thing", "detected", platform="another")
    log = await Incidents(hass).start()
    now = dt_util.utcnow().replace(microsecond=0)

    _fire(hass, gate, now, "v1", "detected")  # its kind from its entity's key
    _fire(hass, door, now + timedelta(seconds=30), "r1", "ring")
    _fire(hass, motion, now, "m1", "motion")  # plain motion: left out
    _fire(hass, other, now, "o1", "detected")  # not Protect's
    hass.states.async_set(gate, "unknown", {"event_id": "v2"})  # no time: not a fire
    await hass.async_block_till_done()
    # The same event again (Home Assistant restoring it as it starts): noted once.
    hass.states.async_set(gate, "unavailable", {})
    _fire(hass, gate, now, "v1", "detected")
    await hass.async_block_till_done()

    assert log.events == [
        {"at": _ms(now), "entity": gate, "event_id": "v1", "kind": "vehicle"},
        {"at": _ms(now) + 30_000, "entity": door, "event_id": "r1", "kind": "ring"},
    ]
    _write(hass)
    await hass.async_block_till_done()
    assert hass_storage[INCIDENTS]["data"] == log.events
    log.unload()


async def test_an_incident_is_the_events_chained_to_it_up_to_its_span(hass):
    cam = _entity(hass, "drive_object", "smart_detection")
    log = await Incidents(hass).start()
    start = dt_util.utcnow().replace(microsecond=0) - timedelta(hours=1)
    gap = timedelta(milliseconds=GAP_MS)

    # A chain a gap apart, past the span either way; then a lull longer than a gap, and
    # one more on its own. Fired out of order: the log keeps them in time order.
    chain = [start + gap * n for n in range(2 * SPAN_MS // GAP_MS + 5)]
    alone = chain[-1] + gap * 2
    for n, at in reversed(list(enumerate(chain))):
        _fire(hass, cam, at, f"e{n}", "person")
    _fire(hass, cam, alone, "alone", "person")
    await hass.async_block_till_done()

    middle = len(chain) // 2
    found = [e["event_id"] for e in log.around(f"e{middle}")]
    reach = SPAN_MS // GAP_MS
    assert found == [f"e{n}" for n in range(middle - reach, middle + reach + 1)]
    assert [e["event_id"] for e in log.around("alone")] == ["alone"]
    assert log.around("never noted") == []
    log.unload()


async def test_a_week_is_kept_across_a_restart(hass, hass_storage):
    cam = _entity(hass, "yard_object", "smart_detection")
    now = dt_util.utcnow()
    old, recent = _ms(now - timedelta(days=8)), _ms(now - timedelta(days=2))
    hass_storage[INCIDENTS] = {
        "version": 1,
        "key": INCIDENTS,
        "data": [
            {"at": recent, "entity": cam, "event_id": "new", "kind": "animal"},
            {"at": old, "entity": cam, "event_id": "old", "kind": "person"},
            "not a record",
            {"at": "yesterday", "event_id": "bad"},
        ],
    }
    log = await Incidents(hass).start()
    assert [e["event_id"] for e in log.events] == ["old", "new"]

    # The next write drops what is older than a week.
    _fire(hass, cam, now, "now", "person")
    await hass.async_block_till_done()
    _write(hass)
    await hass.async_block_till_done()
    assert [e["event_id"] for e in hass_storage[INCIDENTS]["data"]] == ["new", "now"]
    assert log.around("old") == []
    log.unload()


async def _ask(
    hass, ws_client, monkeypatch, token=None, guests=(), log=True, state="running"
):
    # As the app's /health has it: no state is an app too old to say.
    guest_login = {"state": state} if state else {}
    guest_login["endpoints"] = {
        f"ep{i}": {"user_id": user.id, "enabled": True} for i, user in enumerate(guests)
    }
    coordinator = SimpleNamespace(data={"modules": {"guest_login": guest_login}})
    monkeypatch.setattr(incidents, "running_coordinator", lambda hass: coordinator)
    assert await async_setup_component(hass, "websocket_api", {})
    incidents.setup(hass)
    if log:
        cam = _entity(hass, "gate_object", "smart_detection")
        hass.data[INCIDENTS] = await Incidents(hass).start()
        _fire(hass, cam, dt_util.utcnow(), "e1", "person")
        await hass.async_block_till_done()
    client = await ws_client(hass, token) if token else await ws_client(hass)
    await client.send_json_auto_id(
        {"type": "casa_mia_commander/incident", "event_id": "e1"}
    )
    answer = await client.receive_json()
    if log:
        hass.data[INCIDENTS].unload()
    return answer


async def test_the_card_is_given_an_incident_and_since_when_events_are_noted(
    hass, hass_ws_client, monkeypatch
):
    answer = await _ask(hass, hass_ws_client, monkeypatch)
    assert answer["success"], answer
    events = answer["result"]["events"]
    assert [e["event_id"] for e in events] == ["e1"]
    assert answer["result"]["since"] == events[0]["at"]


@pytest.mark.parametrize(
    ("guest", "log", "code"),
    [(True, True, "unauthorized"), (False, False, "not_ready")],
)
async def test_a_guest_or_no_commanders_gets_no_incident(
    hass,
    hass_ws_client,
    monkeypatch,
    hass_read_only_user,
    hass_read_only_access_token,
    guest,
    log,
    code,
):
    answer = await _ask(
        hass,
        hass_ws_client,
        monkeypatch,
        hass_read_only_access_token,
        [hass_read_only_user] if guest else [],
        log,
    )
    assert not answer["success"]
    assert answer["error"]["code"] == code


@pytest.mark.parametrize(("state", "answered"), [(None, False), ("disabled", True)])
async def test_a_login_that_isnt_an_administrator_while_guest_login_is_unknown_or_off(
    hass,
    hass_ws_client,
    monkeypatch,
    hass_read_only_access_token,
    state,
    answered,
):
    """Unknown (an app too old to say) fails closed: it might be a guest's. Switched
    off, no login is a guest's, so a wall tablet's login is still answered."""
    answer = await _ask(
        hass,
        hass_ws_client,
        monkeypatch,
        hass_read_only_access_token,
        state=state,
    )
    assert answer["success"] is answered, answer
    if not answered:
        assert answer["error"]["code"] == "unauthorized"
