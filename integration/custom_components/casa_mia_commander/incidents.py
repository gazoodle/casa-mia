"""Every UniFi Protect event Home Assistant hears of, kept for a week, for the Camera
Commander card's Around then line: the recordings on all the cameras near a clip's time,
so a car at the gate and then a ring at the door are seen as one (owner, 2026-11-29; the
Incidents item in BACKLOG.md).

Why a log of our own: Protect's media library gives a clip no time the card can read (its
titles are in the server's locale and are never parsed), and the recorder keeps an event
entity's time but not its event id (Protect leaves it out: entity.py,
_unrecorded_attributes), so history can't lead to a clip. An event entity's live state has
both, pushed as it fires (RULE FOUR), so each fire is noted here: its time, entity, event
id and kind. A clip is media-source://unifiprotect/<console>:event:<event id>, so the card
makes each one's id from the console in its camera's folder.

Only events since this started noting them are known, and the card says from when. The
time is when the entity fired, which Protect does when it first hears of the kind: at the
event's start, at an update or at its end (event.py: ProtectFireOnceMixin)."""

from __future__ import annotations

import logging
from bisect import bisect_left, insort
from datetime import datetime, timedelta
from typing import Any

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.const import EVENT_STATE_CHANGED
from homeassistant.core import (
    CALLBACK_TYPE,
    Event,
    EventStateChangedData,
    HomeAssistant,
    callback,
)
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util
from homeassistant.util.hass_dict import HassKey

from ..casa_mia.coordinator import running_coordinator
from ..casa_mia_guest_login.guest import is_guest
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)
INCIDENTS: HassKey[Incidents] = HassKey(f"{DOMAIN}_incidents")
KEEP = timedelta(days=7)
# An incident: the events chained to a clip's, each fired within GAP of the one before,
# and none further than SPAN from the clip's own, so a busy afternoon isn't one incident.
GAP_MS = 60_000
SPAN_MS = 600_000
# Seconds a write waits, so a burst of detections is one write (Home Assistant writes
# it when stopping).
SAVE_AFTER = 10


def _at(event: dict[str, Any]) -> int:
    return event["at"]


def _ms(when: datetime) -> int:
    return int(when.timestamp() * 1000)


@callback
def _an_event(data: EventStateChangedData) -> bool:
    """Only an event entity's changes reach the log: the rest of the house's are dropped
    here, before a listener is scheduled."""
    return data["entity_id"].startswith("event.")


class Incidents:
    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self._store: Store[list[dict[str, Any]]] = Store(hass, 1, INCIDENTS)
        # {at (ms), entity, event_id, kind}, oldest first; and each event id's time, which
        # finds an event in it without a pass over a week of them.
        self.events: list[dict[str, Any]] = []
        self._at: dict[str, int] = {}
        self._unsub: CALLBACK_TYPE | None = None

    async def start(self) -> Incidents:
        try:
            data = await self._store.async_load() or []
            self.events = sorted(
                (
                    e
                    for e in data
                    if isinstance(e, dict)
                    and isinstance(e.get("at"), int)
                    and e.get("event_id")
                ),
                key=_at,
            )
        except (HomeAssistantError, ValueError, AttributeError, TypeError) as exc:
            _LOGGER.warning(
                "the cameras' events noted for Around then could not be read (%s): "
                "they are noted again from now",
                exc,
            )
        self._at = {e["event_id"]: e["at"] for e in self.events}
        self._unsub = self.hass.bus.async_listen(
            EVENT_STATE_CHANGED, self._changed, event_filter=_an_event
        )
        _LOGGER.info(
            "noting the cameras' events for Around then: %d kept from before",
            len(self.events),
        )
        return self

    @callback
    def _changed(self, event: Event[EventStateChangedData]) -> None:
        new = event.data["new_state"]
        event_id = str(new.attributes.get("event_id") or "") if new else ""
        # Not a fire, or one noted already: Home Assistant restores the last one as it
        # starts, and Protect reports one vehicle on two entities under one id.
        if not new or not event_id or event_id in self._at:
            return
        at = dt_util.parse_datetime(new.state)
        entry = er.async_get(self.hass).async_get(new.entity_id)
        if at is None or entry is None or entry.platform != "unifiprotect":
            return

        # A `detected` takes its kind from its entity's key (vehicle, package), as the
        # card's chips do (detect.ts: detected). Plain motion is left out: the
        # detections say what was there, and the wind in a tree would join everything.
        kind = str(new.attributes.get("event_type") or "")
        if kind == "detected":
            kind = entry.translation_key or kind
        if kind == "motion":
            return

        ms = _ms(at)
        noted = {"at": ms, "entity": new.entity_id, "event_id": event_id, "kind": kind}
        insort(self.events, noted, key=_at)
        self._at[event_id] = ms
        self._store.async_delay_save(self._kept, SAVE_AFTER)
        _LOGGER.debug("noted %s on %s at %s", kind, new.entity_id, new.state)

    @callback
    def _kept(self) -> list[dict[str, Any]]:
        """What is saved: the last KEEP of it, the older dropped here, once a write rather
        than once an event."""
        old = bisect_left(self.events, _ms(dt_util.utcnow() - KEEP), key=_at)
        for e in self.events[:old]:
            self._at.pop(e["event_id"], None)
        del self.events[:old]
        return self.events

    @callback
    def around(self, event_id: str) -> list[dict[str, Any]]:
        """The incident an event is in, oldest first, itself included; [] when it isn't
        noted (from before, plain motion, or older than KEEP)."""
        at = self._at.get(event_id)
        if at is None:
            return []
        es = self.events
        lo = hi = bisect_left(es, at, key=_at)
        while lo and es[lo]["at"] - es[lo - 1]["at"] <= GAP_MS:
            if at - es[lo - 1]["at"] > SPAN_MS:
                break
            lo -= 1
        while hi + 1 < len(es) and es[hi + 1]["at"] - es[hi]["at"] <= GAP_MS:
            if es[hi + 1]["at"] - at > SPAN_MS:
                break
            hi += 1
        return es[lo : hi + 1]

    @callback
    def unload(self) -> None:
        if self._unsub:
            self._unsub()
        self._unsub = None


def setup(hass: HomeAssistant) -> None:
    """Once per HA run."""
    websocket_api.async_register_command(hass, _ws_incident)


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/incident",
        vol.Required("event_id"): str,
    }
)
@callback
def _ws_incident(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict
) -> None:
    """The incident a clip's event is in, and since when events are noted (ms, None for
    none yet). Never a guest's: it spans every camera, and a guest has their
    commander's."""
    log = hass.data.get(INCIDENTS)
    coordinator = running_coordinator(hass)
    if log is None or coordinator is None:
        connection.send_error(
            msg["id"], "not_ready", "the Camera Commanders are switched off in the app"
        )
        return
    if is_guest(coordinator, connection.user):
        connection.send_error(
            msg["id"], "unauthorized", "a guest has only their commander's cameras"
        )
        return
    found = log.around(msg["event_id"])
    _LOGGER.debug(
        "around event %s for %s: %d events",
        msg["event_id"],
        connection.user.name or connection.user.id,
        len(found),
    )
    connection.send_result(
        msg["id"],
        {"events": found, "since": log.events[0]["at"] if log.events else None},
    )
