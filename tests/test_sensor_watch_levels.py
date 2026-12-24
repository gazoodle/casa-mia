"""Sensor Watch's levels, as the integration works them out (levels.py, loaded by path):
bands, on/off, exact states, the summary, and Home Assistant's own health."""

from datetime import UTC, datetime

import pytest

from sensor_watch_fakes import (
    ALARM,
    SALT,
    _entry,
    _now,
    common,
    levels,
    profiles,
    records,
)

LEVELS = records.LEVELS
BadRequest, clean = common.BadRequest, common.clean
precision_of = common.precision_of


@pytest.mark.parametrize(
    ("state", "level", "message"),
    [
        ("40", "nominal", None),
        ("25", "nominal", None),  # from is inclusive
        ("24.9", "task", "Top up the salt"),
        ("10", "task", "Top up the salt"),
        ("9", "critical", "Out of salt"),
        ("unavailable", "error", "unavailable"),
        (None, "error", "unavailable"),  # gone from HA altogether
        ("lots", "error", "not a number: lots"),
    ],
)
def test_a_numeric_state_lands_in_its_band(state, level, message):
    assert levels.level_of(SALT, state) == (level, message)


def test_a_value_in_no_band_takes_otherwise_and_unavailable_can_be_ignored():
    gappy = {
        "kind": "numeric",
        "bands": [{"from": 0, "to": 1, "level": "nominal"}],
        "otherwise": "warning",
    }
    assert levels.level_of(gappy, "5") == ("warning", "outside every band")
    assert levels.level_of(gappy | {"unavailable": "ignore"}, "unknown") == (None, None)


def test_binary():
    door = {
        "kind": "binary",
        "nominal": "off",
        "other": "warning",
        "message": "Door open",
    }
    assert levels.level_of(door, "off") == ("nominal", None)  # the form before b20
    assert levels.level_of(door, "on") == ("warning", "Door open")
    # Today's: each state its own level and message, so neither need be nominal.
    pump = {
        "kind": "binary",
        "off": {"level": "task", "message": "Pump idle"},
        "on": {"level": "error", "message": "Pump running dry"},
    }
    assert levels.level_of(pump, "off") == ("task", "Pump idle")
    assert levels.level_of(pump, "on") == ("error", "Pump running dry")


def test_summary_counts_lists_and_caps():
    now = _now(
        **{f"s{n}": "warning" for n in range(levels.MAX_LISTED + 3)},
        a="nominal",
        b="critical",
    )
    s = levels.summary(now)
    assert s["worst"] == "critical"
    assert s["warning"] == levels.MAX_LISTED + 3
    assert len(s["warning_list"]) == levels.MAX_LISTED
    assert s["warning_list"][0]["entity_id"] == "s0"  # longest standing first
    assert s["watching"] == len(now)
    assert levels.summary({})["worst"] == "nominal"


def test_listing_is_worst_first_and_skips_nominal_unless_asked():
    now = _now(a="warning", b="nominal", c="critical", d="task")
    assert [r["entity_id"] for r in levels.listing(now)] == ["c", "a", "d"]
    assert [r["entity_id"] for r in levels.listing(now, ["nominal"])] == ["b"]


@pytest.mark.parametrize(
    ("value", "precision", "shown"),
    [
        ("49.9500007629395", 2, "49.95"),  # a grid frequency, as HA shows it
        ("230", 1, "230.0"),  # its precision's digits, as HA shows them
        ("242.4", 0, "242"),
        (
            "49.9500007629395",
            None,
            "49.9500007629395",
        ),  # no precision: every digit, as HA
        ("unavailable", 1, "unavailable"),
        ("on", 2, "on"),
        (None, 2, None),
    ],
)
def test_a_value_is_shown_rounded_as_home_assistant_shows_it(value, precision, shown):
    assert levels.displayed(value, precision) == shown


def test_a_sensors_display_precision_as_home_assistant_takes_it():
    def entry(eid, **sensor):
        return {"entity_id": eid, "options": {"sensor": sensor} if sensor else {}}

    assert precision_of(entry("sensor.freq", suggested_display_precision=2)) == 2
    assert (
        precision_of(
            entry("sensor.freq", suggested_display_precision=2, display_precision=0)
        )
        == 0
    )
    assert precision_of(entry("sensor.freq")) is None
    assert (
        precision_of(entry("number.pace", display_precision=1)) is None
    )  # sensors only
    assert precision_of({}) is None


def test_one_entitys_watch_for_the_eye_in_its_dialog():
    now = {
        "sensor.salt": {
            "level": "warning",
            "message": "m",
            "since": "t",
            "value": "9",
            "real": "task",
            "escalated": True,
        }
    }
    records = {"sensor.salt": SALT, "sensor.new": SALT}
    # What the gauge card draws: a numeric watch's bands, without their messages.
    gauge = {
        "kind": "numeric",
        "bands": [
            {"from": b.get("from"), "to": b.get("to"), "level": b["level"]}
            for b in SALT["bands"]
        ],
        "otherwise": SALT.get("otherwise", "error"),
    }
    assert levels.watching(records, now, "sensor.salt") == gauge | {
        "watched": True,
        "level": "warning",
        "message": "m",
        "since": "t",
        "real": "task",
        "escalated": True,
    }
    assert (
        levels.watching(records, now, "sensor.new") == {"watched": True} | gauge
    )  # no level yet
    # One with no bands, reading an attribute, switched off; stale, as its row says.
    door = {"kind": "binary", "attribute": "contact", "disabled": True}
    assert (
        levels.watching(
            {"binary_sensor.door": door},
            {"binary_sensor.door": {"level": "warning", "stale": True}},
            "binary_sensor.door",
        )
        == {"watched": True, "level": "warning", "stale": True} | door
    )
    # Snoozed: until when and by whom, so the eye and the gauge can say it counts for nothing.
    snoozed = {"until": "2026-12-25T09:00:00+00:00", "by": "Ann"}
    assert (
        levels.watching(
            records,
            {"sensor.salt": {"level": "task", "snoozed": snoozed}},
            "sensor.salt",
        )["snoozed"]
        == snoozed
    )
    # Not watched: HA's own health rows (in `now`, not records) and anything else.
    assert levels.watching(
        records, now | {"recorder": {"level": "error"}}, "recorder"
    ) == {"watched": False}
    assert levels.watching(records, now, "light.hall") == {"watched": False}


def test_home_assistants_own_health():
    failing: dict[str, dict] = {}
    rows = levels.system_rows(
        {"recorder", "history"}, [_entry("a", "loaded")], failing, 0.0
    )
    assert {k: r["level"] for k, r in rows.items()} == {
        "homeassistant.recorder": "nominal",
        "homeassistant.history": "nominal",
    }
    # The Recorder down (its database unreachable) takes History with it: both critical.
    rows = levels.system_rows(set(), [], failing, 0.0)
    assert (
        rows["homeassistant.recorder"]["level"]
        == rows["homeassistant.history"]["level"]
        == "critical"
    )
    assert "no history" in rows["homeassistant.recorder"]["message"]


def _health(components, entries, failing, now, settings=None):
    levels.track_failures(entries, failing, now)
    return levels.system_rows(components, entries, failing, now, settings)


def test_a_failing_integration_counts_after_it_has_had_time_to_set_up():
    failing: dict[str, dict] = {}
    on = {"recorder", "history"}
    broken = [
        _entry("a", "setup_retry", reason="Cannot connect"),
        _entry("b", "setup_error", disabled=True),
    ]
    assert "integration.a" not in _health(on, broken, failing, 0.0)  # still settling
    row = _health(on, broken, failing, levels.SETTLE)["integration.a"]
    assert row == {
        "name": "Barn blinds (acme_hub)",
        "level": "error",
        "value": "setup_retry",
        "message": "not connecting: Cannot connect",
        "since": "1970-01-01T00:00:00+00:00",
    }
    assert "integration.b" not in _health(
        on, broken, failing, levels.SETTLE
    )  # disabled: not a fault
    # Recovered: gone, and its clock starts again if it fails later.
    assert "integration.a" not in _health(
        on, [_entry("a", "loaded")], failing, levels.SETTLE + 1
    )
    assert failing == {}


@pytest.mark.parametrize(
    "between",
    ["setup_in_progress", "unload_in_progress", "failed_unload"],
)
def test_only_loaded_ends_a_failure(between):
    failing: dict[str, dict] = {}
    levels.track_failures([_entry("a", "setup_retry", reason="503")], failing, 10.0)
    was = {"a": {"since": 10.0, "state": "setup_retry", "reason": "503"}}
    levels.track_failures([_entry("a", between)], failing, 900.0)
    assert failing == was  # on the way somewhere: no proof, and nothing changed

    levels.track_failures([_entry("a", "setup_error")], failing, 999.0)
    assert failing["a"]["since"] == 10.0  # failing differently, for as long
    levels.track_failures([], failing, 1000.0)
    assert failing == {}  # deleted


def test_setting_up_for_the_first_time_is_no_failure():
    failing: dict[str, dict] = {}
    levels.track_failures([_entry("a", "setup_in_progress")], failing, 0.0)
    assert failing == {}


def test_an_integrations_row_is_named_by_the_integration_first():
    entry = _entry("a", "loaded")
    named = levels.titled(entry | {"integration": "Acme Hub"})
    assert named == "Acme Hub (Barn blinds)"
    same = entry | {"integration": "Acme Hub", "title": "acme hub"}
    assert levels.titled(same) == "acme hub"
    assert levels.titled(entry) == "Barn blinds (acme_hub)"


def test_the_rolled_up_are_sorted_as_people_count():
    names = ["Plug 10", "Plug 2", "plug", "Attic fan", "Plug b"]
    got = [r["name"] for r in sorted([{"name": n} for n in names], key=levels.by_name)]
    assert got == ["Attic fan", "plug", "Plug 2", "Plug 10", "Plug b"]


def test_rolled_up_sensors_count_as_their_integration():
    now = _now(**{"integration.a": "error"}, oven="error", hob="task", salt="task")
    for eid in ("oven", "hob"):
        now[eid]["under"] = "integration.a"
    found = levels.summary(now)
    assert (found["error"], found["task"], found["rolled_up"]) == (1, 1, 2)

    rows = levels.listing(now)
    assert [r["entity_id"] for r in rows] == ["integration.a", "salt"]
    assert [s["entity_id"] for s in rows[0]["sensors"]] == ["hob", "oven"]

    # A group's, though the integration is in none: its row, with the group's own.
    group = levels.in_group({"hob": {"group": "Kitchen"}}, now, "Kitchen")
    assert levels.summary(group)["worst"] == "error"
    [row] = levels.listing(group)
    assert [s["entity_id"] for s in row["sensors"]] == ["hob"]


def test_the_snoozed_dont_count_but_are_listed_apart():
    """A known fault held the worst level, so what came after it changed nothing."""
    now = _now(**{"integration.a": "error"}, oven="error", pump="warning", salt="task")
    now["oven"]["under"] = "integration.a"
    now["integration.a"]["snoozed"] = {
        "until": "2026-12-02T09:00:00+00:00",
        "by": "Sam",
    }
    now["pump"]["snoozed"] = {"until": "2026-12-01T09:00:00+00:00", "by": None}
    found = levels.summary(now)
    assert (found["worst"], found["error"], found["warning"]) == ("task", 0, 0)
    assert (found["snoozed"], found["rolled_up"]) == (2, 1)
    assert found["error_list"] == []
    # The first to end first, each with who and until when.
    first, second = found["snoozed_list"]
    assert (first["entity_id"], first["level"], first["by"]) == (
        "pump",
        "warning",
        None,
    )
    assert (second["entity_id"], second["until"]) == (
        "integration.a",
        "2026-12-02T09:00:00+00:00",
    )


def test_a_snooze_tells_one_kind_of_fault_from_another():
    row = {"value": "setup_retry"}
    assert levels.fault("integration.a", row) == "setup_retry"
    assert levels.fault("integration.a", {"value": "setup_error"}) == "setup_error"
    # Each reload passes through this: it says nothing of what is wrong.
    assert levels.fault("integration.a", {"value": "not_loaded"}) is None
    assert levels.fault("sensor.pump", {"gone": True}) == "gone"
    assert levels.fault("sensor.pump", {"stale": True}) == "stale"
    assert levels.fault("sensor.pump", {"value": "3"}) == "reading"


def test_what_is_said_as_a_snooze_runs_out():
    now = datetime(2026, 12, 17, 9, 0, tzinfo=UTC)
    row = {"since": "2026-12-01T09:00:00+00:00", "message": "not connecting: 503"}
    assert levels.still("integration.a", row, now) == (
        "still failing, down 16 days: not connecting: 503"
    )
    assert levels.still("sensor.pump", row | {"message": None}, now) == (
        "still so after 16 days"
    )


@pytest.mark.parametrize(
    ("state", "level"),
    [
        ("0", "nominal"),
        ("0.0", "nominal"),
        ("3", "error"),
        ("idle", "error"),
        ("unavailable", "error"),
    ],
)
def test_exact_states(state, level):
    assert levels.level_of(ALARM, state)[0] == level
    washer = {"kind": "state", "states": ["idle", "standby"], "other": "warning"}
    assert levels.level_of(washer, "standby") == ("nominal", None)
    assert levels.level_of(washer, "spin")[0] == "warning"


def test_ignored_discoveries_and_the_pages_settings():
    on = {"recorder", "history"}
    late = levels.SETTLE
    ignored_discovery = _entry("d", "not_loaded") | {"source": "ignore"}
    really_broken = _entry("e", "not_loaded") | {"source": "user"}
    failing: dict[str, dict] = {}
    _health(on, [ignored_discovery, really_broken], failing, 0.0)
    rows = _health(on, [ignored_discovery, really_broken], failing, late)
    assert (
        "integration.d" not in rows and "integration.e" in rows
    )  # Ignore pressed: never a fault
    # The page's settings: one integration left out, then all of them, then the Recorder too.
    assert "integration.e" not in _health(
        on, [really_broken], failing, late, {"ignore": ["e"]}
    )
    assert "integration.e" not in _health(
        on, [really_broken], failing, late, {"integrations": False}
    )
    # Watch again: it has been failing all along.
    assert "integration.e" in _health(on, [really_broken], failing, late)
    assert (
        levels.system_rows(set(), [], {}, 0.0, {"core": False, "integrations": False})
        == {}
    )


def test_a_state_with_its_own_level():
    lock = {
        "kind": "state",
        "states": ["locked"],
        "other": "task",
        "message": "Unlocked",
        "exceptions": [{"state": "jammed", "level": "error", "message": "Jammed"}],
    }
    assert levels.level_of(lock, "locked") == ("nominal", None)
    assert levels.level_of(lock, "jammed") == ("error", "Jammed")
    assert levels.level_of(lock, "unlocked") == ("task", "Unlocked")
    record = clean("lock.back_door", lock)
    assert record["exceptions"] == lock["exceptions"]
    with pytest.raises(BadRequest, match="which state"):
        clean(
            "lock.back_door", lock | {"exceptions": [{"state": "", "level": "error"}]}
        )


def test_an_attribute_is_read_instead_of_the_state():
    from types import SimpleNamespace

    rec = {"attribute": "current_temperature"}
    on = SimpleNamespace(state="heat", attributes={"current_temperature": 21.5})
    assert levels.reading(rec, on) == "21.5"
    assert levels.reading({}, on) == "heat"
    gone = SimpleNamespace(state="unavailable", attributes={})
    assert levels.reading(rec, gone) == "unavailable"
    assert levels.reading(rec, SimpleNamespace(state="off", attributes={})) is None
    assert levels.reading(rec, None) is None


def test_available_watches_only_whether_it_is_there():
    rec = clean(
        "light.bulb",
        {
            "kind": "available",
            "unavailable": "warning",
            "message": "Bulb gone",
            "available": {"level": "nominal"},
        },
    )
    assert levels.level_of(rec, "on") == ("nominal", None)
    assert levels.level_of(rec, "unknown") == ("nominal", None)  # there, no value yet
    assert levels.level_of(rec, "unavailable") == ("warning", "Bulb gone")
    assert levels.level_of(rec, None) == ("warning", "Bulb gone")  # renamed, removed
    # The other way round: something that should stay gone has come back.
    gone = clean(
        "switch.old_relay",
        {
            "kind": "available",
            "unavailable": "nominal",
            "available": {"level": "error", "message": "The old relay is back"},
        },
    )
    assert levels.level_of(gone, "off") == ("error", "The old relay is back")
    assert levels.level_of(gone, "unavailable") == ("nominal", "unavailable")


def test_a_date_is_read_as_the_days_until_it():
    from datetime import UTC, datetime
    from types import SimpleNamespace

    now = datetime(2026, 10, 12, 12, 0, tzinfo=UTC)
    rec = clean(
        "date.rinse_filter_due",
        {
            "kind": "numeric",
            "days_until": True,
            "bands": [
                {"from": None, "to": 0, "level": "warning", "message": "Overdue"},
                {"from": 0, "to": 3, "level": "task", "message": "Due soon"},
                {"from": 3, "to": None, "level": "nominal", "message": ""},
            ],
        },
    )
    assert rec["days_until"] is True

    def at(state):
        value = levels.reading(rec, SimpleNamespace(state=state, attributes={}), now)
        return value, levels.level_of(rec, value)

    assert at("2026-10-25") == ("12.5", ("nominal", None))  # a date: its midnight
    assert at("2026-10-14T00:00:00+00:00") == ("1.5", ("task", "Due soon"))
    assert at("2026-10-12T00:00:00+00:00") == ("-0.5", ("warning", "Overdue"))
    assert at("unavailable") == ("unavailable", ("error", "unavailable"))
    assert at("soon")[1] == ("error", "not a number: soon")


UK_MAINS = {
    "kind": "numeric",
    "bands": [
        {"from": None, "to": 207, "level": "critical", "message": "Very low"},
        {"from": 207, "to": 216.2, "level": "warning", "message": "Low"},
        {"from": 216.2, "to": 253, "level": "nominal", "message": ""},
        {"from": 253, "to": 262, "level": "warning", "message": "High"},
        {"from": 262, "to": None, "level": "critical", "message": "Very high"},
    ],
    "otherwise": "error",
    "accuracy": {"amount": 1, "percent": True},  # ±2.53 V at 253 V, ±2.62 V at 262 V
}


@pytest.mark.parametrize(
    ("current", "state", "level"),
    [
        (None, "254", "nominal"),  # the start: the doubt goes the better way
        ("nominal", "254", "nominal"),  # within the accuracy: holds
        ("nominal", "255.6", "warning"),  # surely past 253
        ("warning", "254", "warning"),  # holds on the way back too
        ("warning", "252.9", "nominal"),  # back inside the real edge: at once
        ("nominal", "263", "warning"),  # past 253 surely, 262 not yet
        ("nominal", "265", "critical"),
        ("critical", "261", "warning"),
        ("nominal", "215", "nominal"),  # the low edge: ±2.16 V at 216.2 V
        ("nominal", "214", "warning"),
        (None, "205.5", "warning"),  # critical only once surely below 207
        ("error", "240", "nominal"),  # back from unavailable
    ],
)
def test_accuracy_holds_a_level_near_an_edge(current, state, level):
    assert levels.level_of(UK_MAINS, state, current)[0] == level


def test_accuracy_as_an_amount_and_none_at_all():
    fixed = UK_MAINS | {"accuracy": {"amount": 0.5, "percent": False}}
    assert levels.level_of(fixed, "253.4", "nominal")[0] == "nominal"
    assert levels.level_of(fixed, "253.6", "nominal") == ("warning", "High")
    plain = {k: v for k, v in UK_MAINS.items() if k != "accuracy"}
    assert levels.level_of(plain, "253.4", "nominal")[0] == "warning"


def test_accuracy_is_checked_and_kept_for_numbers_only():
    rec = clean("sensor.volts", UK_MAINS)
    assert rec["accuracy"] == {"amount": 1.0, "percent": True}
    assert "accuracy" not in clean(
        "sensor.volts", UK_MAINS | {"accuracy": {"amount": 0}}
    )
    for bad in ({"amount": -1}, {"amount": 60, "percent": True}, "1%"):
        with pytest.raises(BadRequest):
            clean("sensor.volts", UK_MAINS | {"accuracy": bad})


def test_a_band_narrower_than_the_accuracy_is_stepped_through_not_skipped():
    us = next(p for p in profiles.library() if p["name"].startswith("US mains"))
    assert us["accuracy"] == {"amount": 1, "percent": True}
    # 126-127 V is the warning; 127.5 V is surely past 126 V, not surely past 127 V.
    assert levels.level_of(us, "127.5", "nominal")[0] == "warning"
    assert levels.level_of(us, "128.5", "warning")[0] == "error"


DAY = 86400
LADDER = {"escalate": {"task": 7 * DAY, "warning": 7 * DAY}}


@pytest.mark.parametrize(
    ("real", "days", "shown", "next_in"),
    [
        ("task", 0, "task", 7),
        ("task", 6.5, "task", 0.5),
        ("task", 7, "warning", 7),  # each rung timed from reaching it
        ("task", 13, "warning", 1),
        ("task", 14, "error", None),  # no rung from error: it stops there
        ("task", 400, "error", None),
        ("warning", 7, "error", None),  # worse on its own: its own rung
        ("error", 30, "error", None),
        ("nominal", 30, "nominal", None),  # never from nominal
    ],
)
def test_escalation_climbs_the_ladder_by_how_long_a_level_has_stood(
    real, days, shown, next_in
):
    level, wait = levels.escalation(LADDER, real, days * DAY)
    assert level == shown
    assert wait == (None if next_in is None else pytest.approx(next_in * DAY))


def test_escalation_stops_at_critical_and_needs_a_ladder():
    assert levels.escalation({"escalate": {"error": 60}}, "error", 600) == (
        "critical",
        None,
    )
    assert levels.escalation({}, "task", 10 * DAY) == ("task", None)


def test_escalate_is_checked_and_kept_for_any_kind():
    rec = clean(
        "binary_sensor.leak",
        {"kind": "binary", "escalate": {"task": 3600, "warning": 0}},
    )
    assert rec["escalate"] == {"task": 3600}
    assert "escalate" not in clean("sensor.salt", SALT | {"escalate": {}})
    for bad in ({"nominal": 3600}, {"critical": 3600}, {"task": 5}, ["task"]):
        with pytest.raises(BadRequest):
            clean("sensor.salt", SALT | {"escalate": bad})


def test_stale_is_checked_and_kept_for_any_kind():
    rec = clean("binary_sensor.leak", {"kind": "binary", "stale": {"after": 21600}})
    assert rec["stale"] == {
        "after": 21600,
        "by": "report",
        "level": "warning",
        "message": "",
    }
    for off in (None, {}, {"after": 0}):
        assert "stale" not in clean("sensor.salt", SALT | {"stale": off})
    for bad in (
        {"after": 30},
        {"after": 2 * 365 * DAY},
        {"after": 3600, "by": "poll"},
        {"after": 3600, "level": "ignore"},
        ["report"],
    ):
        with pytest.raises(BadRequest):
            clean("sensor.salt", SALT | {"stale": bad})


def test_a_stale_sensors_message():
    m = levels.stale_message
    assert m({"after": 21600, "by": "report"}) == "no report for 6 h"
    assert m({"after": 90, "by": "report"}) == "no report for 1.5 min"
    assert m({"after": DAY, "by": "change"}) == "no change for 1 day"
    assert m({"after": 1.5 * DAY, "by": "change"}) == "no change for 1.5 days"
    # A restart stamps a restored sensor as just reported: only the start is known.
    started = "no report since Home Assistant started"
    assert m({"after": 3600, "by": "report"}, restamped=True) == started
    assert m({"after": 3600, "message": "Dead?"}, restamped=True) == "Dead?"


def test_device_triggers_match_the_events_that_count():
    m = levels.trigger_matches
    assert m("reached", "error") == [
        {"initial": False, "for_group": False, "level": "error"},
        {
            "initial": False,
            "for_group": False,
            "level": "critical",
        },  # or worse: a jump straight there counts
    ]
    assert [d["level"] for d in m("reached", "task")] == [
        "task",
        "warning",
        "error",
        "critical",
    ]
    assert m("reached", "nominal") == m(
        "reached", "task"
    )  # nominal is no level to reach
    assert m("escalated", group="Water") == [
        {"initial": False, "group": "Water", "escalated": True}
    ]
    assert m("back") == [{"initial": False, "for_group": False, "level": "nominal"}]
    with pytest.raises(ValueError):
        m("louder")


def test_each_device_trigger_is_named_and_matches_what_the_event_carries():
    import json
    import re
    from pathlib import Path

    root = (
        Path(__file__).resolve().parents[1]
        / "integration"
        / "custom_components"
        / "casa_mia_sensor_watch"
    )
    names = json.loads((root / "translations" / "en.json").read_text())[
        "device_automation"
    ]
    assert set(names["trigger_type"]) == set(levels.TRIGGERS)
    assert set(names["extra_fields"]) == {"level", "group"}
    fire = (root / "watch.py").read_text().split("def _fire(", 1)[1]
    fired = set(
        re.findall(r'^\s+"(\w+)":', fire.split("\n    def ", 1)[0], re.MULTILINE)
    )
    for kind in levels.TRIGGERS:
        for data in levels.trigger_matches(kind, "warning", "Water"):
            assert set(data) <= fired, set(data) - fired
