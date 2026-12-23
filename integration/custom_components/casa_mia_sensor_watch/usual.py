"""Each sensor's usual value, for the watches judged against their own history
(levels.from_usual): the mean of Home Assistant's long-term statistics over the last 30
days, leaving out the most recent 24 hours, so a fault in progress doesn't become the
usual while it is being judged.

Worked out once a day and when such a watch is made, then kept (kept.py), so no reading
causes a calculation. A kept value carries when it was worked out: if a day's calculation
fails, the old one stays in use and the page says how old it is."""

from __future__ import annotations

import logging
from collections.abc import Callable, Iterable
from datetime import datetime, timedelta
from statistics import fmean
from typing import Any

from homeassistant.components.recorder.statistics import statistics_during_period
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers.start import async_at_started
from homeassistant.util import dt as dt_util

from .kept import Kept
from .source import _recorder
from .watch import Watcher

_LOGGER = logging.getLogger(__name__)
OVER = timedelta(days=30)
GAP = timedelta(hours=24)  # the most recent, left out
ENOUGH = 7 * 24  # hourly means: under a week of them, a sensor is still learning
AT = {"hour": 3, "minute": 17, "second": 0}  # each day, when little else is going on
FRESH = timedelta(hours=24)  # a kept value this new isn't worked out again at a start
# Why a sensor has no usual value, as its row says it.
LEARNING, NO_STATISTICS = "learning", "no statistics"


def wanted(records: dict[str, dict[str, Any]]) -> set[str]:
    """The sensors with a watch against their own history. Home Assistant keeps
    statistics of a sensor's state, so never one watched by an attribute or a date
    (a profile's follower can be; a record of its own is refused on save)."""
    return {
        eid
        for eid, r in records.items()
        if r.get("usual")
        and not (r.get("disabled") or r.get("attribute") or r.get("days_until"))
    }


def of(means: list[float], kept_statistics: bool, now: datetime) -> dict[str, Any]:
    """What is kept for a sensor with these hourly means: its usual value, or why not."""
    if len(means) >= ENOUGH:
        return {"value": round(fmean(means), 2), "at": now.isoformat(), "why": None}
    why = LEARNING if means or kept_statistics else NO_STATISTICS
    return {"value": None, "at": now.isoformat(), "why": why}


class Usual:
    def __init__(
        self, hass: HomeAssistant, entry: ConfigEntry, kept: Kept, watcher: Watcher
    ) -> None:
        self.hass, self.entry, self.kept, self.watcher = hass, entry, kept, watcher

    def start(self) -> Callable[[], None]:
        """Each day, at Home Assistant's start for those with nothing fresh, and as a
        watch is made or changed. Returns what stops it."""
        self.watcher.usual_wanted = self._changed
        daily = async_track_time_change(self.hass, self._daily, **AT)
        # Once started: the Recorder is answering by then.
        started = async_at_started(self.hass, self._found)

        def stop() -> None:
            self.watcher.usual_wanted = None
            daily()
            started()

        return stop

    @callback
    def _daily(self, _now: datetime) -> None:
        self._run(wanted(self.watcher.records))

    @callback
    def _found(self, _hass: HomeAssistant) -> None:
        self._changed(set(self.watcher.records))

    @callback
    def _changed(self, eids: Iterable[str]) -> None:
        """Watches made or changed: those with nothing fresh are worked out."""
        fresh = dt_util.utcnow() - FRESH
        self._run(
            eid
            for eid in wanted(self.watcher.records) & set(eids)
            if eid not in self.kept.usual
            or datetime.fromisoformat(self.kept.usual[eid]["at"]) < fresh
        )

    def _run(self, eids: Iterable[str]) -> None:
        if todo := sorted(eids):
            # The entry's task: cancelled with it, when Sensor Watch unloads.
            self.entry.async_create_background_task(
                self.hass, self.work_out(todo), "casa_mia_sensor_watch usual values"
            )

    async def work_out(self, eids: list[str]) -> None:
        """Work out and keep these sensors' usual values, and have the watcher judge
        each again. A failure is logged and changes nothing: each keeps what it had,
        with its date."""
        now = dt_util.utcnow()
        end = now - GAP
        try:
            # ponytail: in the unit the statistics are kept in, which is the state's
            # unless its unit was changed in Home Assistant since.
            found = await _recorder(self.hass).async_add_executor_job(
                statistics_during_period,
                self.hass,
                end - OVER,
                end,
                set(eids),
                "hour",
                None,
                {"mean"},
            )
        except Exception as exc:  # the Recorder not running, or whatever it raised
            _LOGGER.warning(
                "could not work out the usual value of %d sensors, so each keeps the "
                "one it had: %s",
                len(eids),
                exc,
                exc_info=True,
            )
            return

        for eid in eids:
            means = [r["mean"] for r in found.get(eid, []) if r.get("mean") is not None]
            state = self.hass.states.get(eid)
            keeps = bool(state and state.attributes.get("state_class"))
            self.kept.usual[eid] = of(means, keeps, now)
        # Those no longer watched this way are forgotten.
        for eid in set(self.kept.usual) - wanted(self.watcher.records):
            del self.kept.usual[eid]
        self.kept.changed()

        whys = [self.kept.usual[e]["why"] for e in eids if e in self.kept.usual]
        _LOGGER.info(
            "usual values worked out for %d sensors (%d still learning, %d keep no "
            "statistics)",
            len(eids),
            whys.count(LEARNING),
            whys.count(NO_STATISTICS),
        )
        self.watcher.usual_changed(eids)
