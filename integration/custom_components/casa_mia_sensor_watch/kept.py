"""What must outlive a restart of Home Assistant, kept in its storage: which integrations
are failing and since when, for each lasting fault (an integration, the Recorder, an
unavailable sensor) since when and what was said of it, what is snoozed (snooze.py),
each sensor's usual value with when it was worked out (usual.py), and the level of each
sensor that is not nominal.

Why: a restart stamps every entity as just changed, so an outage of days said it began at
the restart; and with nothing remembered, "found" and "new" couldn't be told apart, so a
phone was told again of each old fault and never of a new one (to 2026.11.11)."""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.storage import Store

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)
KEY = f"{DOMAIN}_kept"
# seconds a write waits, so a storm is one write (Home Assistant writes it when stopping).
SAVE_AFTER = 5


class Kept:
    def __init__(self, hass: HomeAssistant) -> None:
        self._store: Store[dict[str, Any]] = Store(hass, 1, KEY)
        # entry id -> {since (a timestamp), state, reason}: levels.track_failures'.
        self.failing: dict[str, dict[str, Any]] = {}
        # row key -> {since (ISO), told: the level last said, or None for one only
        # rolled up, groups: those it was said for}.
        self.said: dict[str, dict[str, Any]] = {}
        # row key -> {until (ISO), by: who, or None, level, kind: what was snoozed
        # (levels.fault), clear (ISO): gone or nominal, and over if still so then}.
        self.snoozed: dict[str, dict[str, Any]] = {}
        # entity -> {value: its usual value, or None, at (ISO): when that was worked
        # out, why: None, or why it has none ("learning", "no statistics")}: usual.py's.
        self.usual: dict[str, dict[str, Any]] = {}
        # entity -> its reading's level, for those not nominal. `knew`: they were kept
        # before this start, so a sensor not among them was nominal then.
        self.levels: dict[str, str] = {}
        self.knew = False

    async def load(self) -> Kept:
        try:
            data = await self._store.async_load() or {}
            failing, said = data.get("failing", {}), data.get("said", {})
            snoozed, usual = data.get("snoozed", {}), data.get("usual", {})
            for failure in failing.values():
                if (
                    not isinstance(failure["since"], int | float)
                    or not failure["state"]
                ):
                    raise ValueError(f"not a failure: {failure}")
            times = [row["since"] for row in said.values()]
            for snooze in snoozed.values():
                if not snooze["level"] or "kind" not in snooze:
                    raise ValueError(f"not a snooze: {snooze}")
                times += [snooze["until"], *filter(None, [snooze.get("clear")])]
            for found in usual.values():
                if (
                    not isinstance(found["value"], int | float | None)
                    or "why" not in found
                ):
                    raise ValueError(f"not a usual value: {found}")
                times.append(found["at"])
            levels = data.get("levels")
            if not all(isinstance(level, str) for level in (levels or {}).values()):
                raise ValueError(f"not levels: {levels}")
            for time in times:
                if datetime.fromisoformat(time).tzinfo is None:
                    raise ValueError(f"a time with no zone: {time}")
        except (
            HomeAssistantError,
            AttributeError,
            KeyError,
            TypeError,
            ValueError,
        ) as exc:
            _LOGGER.warning(
                "can't read how long faults have lasted, what is snoozed or the sensors' "
                "usual values, so each fault is timed from now, nothing is snoozed and "
                "the usual values are worked out again: %s",
                exc,
            )
            return self
        self.failing, self.said, self.snoozed = failing, said, snoozed
        self.usual = usual
        self.levels, self.knew = levels or {}, levels is not None
        return self

    def note(self, key: str, **fields: Any) -> None:
        was = self.said.get(key, {"told": None})
        if (now := was | fields) != self.said.get(key):
            self.said[key] = now
            self.changed()

    def level(self, eid: str, level: str | None) -> None:
        """A sensor's level as it is now (none: no longer watched)."""
        was = self.levels.pop(eid, None)
        if level not in (None, "nominal"):
            self.levels[eid] = level
        if self.levels.get(eid) != was:
            self.changed()

    def forget(self, key: str) -> None:
        if self.said.pop(key, None) is not None:
            self.changed()

    def changed(self) -> None:
        self._store.async_delay_save(self._data, SAVE_AFTER)

    async def save(self) -> None:
        """At once: Sensor Watch is unloading, and may load again before the wait is up."""
        await self._store.async_save(self._data())

    def _data(self) -> dict[str, Any]:
        return {
            "failing": dict(self.failing),
            "said": dict(self.said),
            "snoozed": dict(self.snoozed),
            "usual": dict(self.usual),
            "levels": dict(self.levels),
        }


async def forget_all(hass: HomeAssistant) -> None:
    """Sensor Watch deleted: added again months later, nothing has been failing since."""
    await Store(hass, 1, KEY).async_remove()
