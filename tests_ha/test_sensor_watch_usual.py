"""Bands against a sensor's own history (usual.py), inside a real Home Assistant: the
usual value worked out from the Recorder's statistics, kept, and judged by; and a long
hold-off with a reading that moves between two worse levels.

Why these: a group of Wi-Fi devices ran from -24 to -87 dBm in ordinary running, so one
set of bands kept the far ones in warning for ever and missed a near one that dropped
19 dB; and their readings are noisy, so the level waits hours to count."""

import logging
from datetime import timedelta
from itertools import count
from unittest.mock import patch

import pytest
from custom_components.casa_mia_sensor_watch import admin, source, usual
from custom_components.casa_mia_sensor_watch.kept import KEY
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_fire_time_changed
from test_sensor_watch import add

WIFI = "sensor.shed_wifi_signal"
ATTRS = {"unit_of_measurement": "dBm", "state_class": "measurement"}
RECORD = {
    "kind": "numeric",
    "hold_off": 3 * 3600,
    "bands": [
        {
            "from": None,
            "to": -85,
            "level": "error",
            "message": "Wi-Fi barely connected",
        },
        {"from": -85, "to": None, "level": "nominal", "message": ""},
    ],
    "usual": {
        "worse": "lower",
        "steps": [
            {"by": 6, "level": "task", "message": "Wi-Fi weaker than usual"},
            {"by": 10, "level": "warning", "message": "Wi-Fi much weaker than usual"},
        ],
    },
    "otherwise": "error",
    "unavailable": "error",
}


class Statistics:
    """The Recorder's long-term statistics, as usual.py asks for them: `means` hourly
    means for each sensor asked of, or `fails` raised."""

    def __init__(self, hass):
        self.hass, self.means, self.fails, self.asked = hass, [-33.0] * 300, None, []

    def async_add_executor_job(self, *args):
        return self.hass.async_add_executor_job(*args)

    def during(self, _hass, start, end, ids, period, _units, types):
        self.asked.append((start, end, period, types))
        if self.fails:
            raise self.fails
        return {eid: [{"mean": m} for m in self.means] for eid in ids}


@pytest.fixture
async def watch(hass, hass_ws_client, freezer):
    """Sensor Watch, added, with the shed's Wi-Fi signal at its usual -33 dBm."""
    statistics = Statistics(hass)
    with (
        patch.object(source, "get_instance", lambda _hass: statistics),
        patch.object(usual, "statistics_during_period", statistics.during),
    ):
        hass.states.async_set(WIFI, "-33", ATTRS)
        entry = await add(hass)
        ws = await hass_ws_client(hass)

        class Watch:
            watcher = entry.runtime_data
            stats = statistics
            ids = count(1)

            async def save(self, record=RECORD, eid=WIFI):
                body = {"type": admin.API, "method": "PUT", "path": eid, "body": record}
                await ws.send_json({"id": next(self.ids), **body})
                assert (await ws.receive_json())["result"]["status"] == 200
                await hass.async_block_till_done(wait_background_tasks=True)

            async def reads(self, value, hours=0.0):
                """The signal reads `value`, and that many hours pass."""
                hass.states.async_set(WIFI, str(value), ATTRS)
                await self.later(hours)

            async def later(self, hours):
                freezer.tick(timedelta(hours=hours))
                async_fire_time_changed(hass)
                await hass.async_block_till_done(wait_background_tasks=True)

            def row(self):
                return self.watcher.now[WIFI]

        yield Watch()


async def test_the_usual_value_is_worked_out_kept_and_judged_by(watch, hass_storage):
    await watch.save(RECORD | {"hold_off": 0})
    # 30 days of hourly means, leaving out the most recent 24 hours.
    [(start, end, period, types)] = watch.stats.asked
    assert (dt_util.utcnow() - end, end - start) == (
        timedelta(hours=24),
        timedelta(days=30),
    )
    assert (period, types) == ("hour", {"mean"})
    assert watch.row()["usual"]["value"] == -33.0
    assert watch.row()["level"] == "nominal"

    await watch.reads(-38)
    assert watch.row()["level"] == "nominal"
    await watch.reads(-52)  # 19 dB below its usual, though a fine signal in itself
    assert (watch.row()["level"], watch.row()["message"]) == (
        "warning",
        "Wi-Fi much weaker than usual",
    )
    await watch.reads(-20)  # better than usual: worse only
    assert watch.row()["level"] == "nominal"

    # Kept, so a restart of Home Assistant works nothing out again.
    await watch.later(0.01)
    assert hass_storage[KEY]["data"]["usual"][WIFI]["value"] == -33.0
    await watch.save(RECORD | {"hold_off": 60})
    assert len(watch.stats.asked) == 1


async def test_each_day_it_is_worked_out_again_and_judged_by(watch):
    await watch.save(RECORD | {"hold_off": 0})
    await watch.reads(-38)
    assert watch.row()["level"] == "nominal"

    # An access point was moved a month ago: -28 is its usual now, and -38 is 10 below.
    watch.stats.means = [-28.0] * 300
    await watch.later(25)
    assert len(watch.stats.asked) == 2
    assert watch.row()["usual"]["value"] == -28.0
    assert watch.row()["level"] == "warning"


async def test_a_failed_calculation_keeps_the_old_value_and_says_so(watch, caplog):
    await watch.save(RECORD | {"hold_off": 0})
    worked_out = watch.row()["usual"]["at"]

    watch.stats.fails = OSError("database is locked")
    with caplog.at_level(logging.WARNING, logger=usual.__name__):
        await watch.later(25)
    assert "each keeps the one it had: database is locked" in caplog.text
    # The old value, with the date it was worked out: the page says how old it is.
    assert watch.row()["usual"] == {"value": -33.0, "at": worked_out, "why": None}
    await watch.reads(-52)
    assert watch.row()["level"] == "warning"


@pytest.mark.parametrize(
    ("means", "attrs", "why"),
    [
        ([-33.0] * 100, ATTRS, "learning"),  # under a week of statistics
        ([], ATTRS, "learning"),  # a new sensor: none yet
        ([], {"unit_of_measurement": "dBm"}, "no statistics"),  # no state class
    ],
)
async def test_with_too_little_history_only_the_bands_apply(
    hass, watch, means, attrs, why
):
    watch.stats.means = means
    hass.states.async_set(WIFI, "-33", attrs)
    await watch.save(RECORD | {"hold_off": 0})
    assert watch.row()["usual"] == {
        "value": None,
        "at": dt_util.utcnow().isoformat(),
        "why": why,
    }

    hass.states.async_set(WIFI, "-60", attrs)
    await watch.later(0)
    assert watch.row()["level"] == "nominal"
    hass.states.async_set(WIFI, "-86", attrs)
    await watch.later(0)
    assert watch.row()["level"] == "error"


async def test_a_reading_that_moves_between_two_worse_levels_still_counts(watch):
    """It was a task or worse for the whole hold-off, so it is a task: before, each move
    between task and warning started the wait again, and nothing was ever said."""
    await watch.save()
    await watch.reads(-40, hours=1)  # a task
    await watch.reads(-44, hours=1)  # a warning
    await watch.reads(-41, hours=0.9)  # a task again
    assert watch.row()["level"] == "nominal"
    await watch.reads(-45, hours=0.2)  # a warning as the three hours end
    assert (watch.row()["level"], watch.row()["message"]) == (
        "task",
        "Wi-Fi weaker than usual",
    )

    # The warning then waits its own three hours, from when the reading became one.
    await watch.later(2.7)
    assert watch.row()["level"] == "task"
    await watch.later(0.2)
    assert watch.row()["level"] == "warning"


async def test_one_good_reading_ends_the_wait(watch):
    await watch.save()
    await watch.reads(-44, hours=2)
    await watch.reads(-34, hours=0.5)  # back to its usual: a blip, not a fault
    await watch.reads(-44, hours=2)
    assert watch.row()["level"] == "nominal"
    await watch.later(1.1)
    assert watch.row()["level"] == "warning"
