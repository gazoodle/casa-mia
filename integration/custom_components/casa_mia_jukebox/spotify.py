"""Jukebox's requests to Spotify's Web API, every one made through `asked` with
Jukebox's own sign-in (config_flow.py): counted by what it was for, and held back while
Spotify has asked Jukebox to wait.

Spotify counts a Development Mode quota for the whole developer account, every app of
it together, and publishes neither its size nor the span it is counted over
(developer.spotify.com, 2026-07-23). So the record is kept here and shown on the Spotify
device's entities (sensor.py, binary_sensor.py), not left to a log that is too busy to
find anything in (owner, 2026-11-29). It is kept across restarts, the wait above all: a
restart had forgotten it, and Jukebox asked again during it, which only keeps it
waiting. Each refusal keeps what had been asked of Spotify before it, which is how the
quota's size is to be learned.
"""

from __future__ import annotations

import asyncio
import json
import logging
from bisect import bisect_left
from collections.abc import Callable, Iterable
from datetime import datetime, timedelta
from types import SimpleNamespace
from typing import Any

import aiohttp
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_entry_oauth2_flow
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.event import async_track_point_in_utc_time
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)
API = "https://api.spotify.com/v1"
# How long Spotify has to answer.
WAIT = aiohttp.ClientTimeout(total=10)
SIGN_IN = (
    "Jukebox isn't signed in to Spotify. In Settings, Devices & services, open Jukebox "
    "and choose Reconfigure from its menu."
)
# What a request was for, each counted on the Spotify device: a search on the page or a
# phone, a radio song's cover (find.Covers), an album, playlist or artist opened, and a
# song played by Spotify's player on a phone (phone.py).
KINDS = ("search", "cover", "opened", "play")
# What a refusal for the quota holds back, by the kind refused. Spotify counts its quota
# by groups of its endpoints, which it doesn't list: on 2026-11-29 it refused searches
# for the quota while a phone's player went on playing songs (owner's box). Searches
# and covers ask the same endpoint; each other kind waits only once it is refused itself.
# A refusal with no reason is for the rate limit, counted for the whole app: it holds
# every kind back.
_TOGETHER = {
    "search": ("search", "cover"),
    "cover": ("search", "cover"),
    "opened": ("opened",),
    "play": ("play",),
}
QUOTA = "QUOTA_EXCEEDED"
# The span of the Requests in the last 24 hours sensor. Spotify doesn't say what span
# its quota is counted over: the first refusal's record will show whether it is this.
DAY = timedelta(hours=24)
_USE = f"{DOMAIN}_spotify"  # hass.data
# How long to wait when Spotify doesn't say: its rate limit counts a rolling 30 seconds.
_WINDOW = 30
# The 24-hour count falls as each request ages out of it: its sensor is written at most
# once a minute for that, not at every request that ages out.
_SETTLE = timedelta(minutes=1)
# Seconds before the record is written after a request: once for a burst of them.
_SAVE = 10


class Waiting(HomeAssistantError):
    """Spotify has asked Jukebox to wait before asking it anything again."""


class Gone(HomeAssistantError):
    """Spotify doesn't know what was asked about (a 404): for a phone, the player in
    its page, which Spotify drops while the page sleeps."""


def device(entry: ConfigEntry) -> DeviceInfo:
    """The Spotify device, whose entities show Jukebox's use of Spotify. Its link is
    the developer's dashboard, whose graph also shows what Jukebox can't count: the
    other apps on the account, and Spotify's own player in the pages."""
    return DeviceInfo(
        identifiers={(DOMAIN, f"{entry.entry_id}_spotify")},
        name="Spotify",
        manufacturer="Spotify",
        model="Web API, Development Mode",
        entry_type=DeviceEntryType.SERVICE,
        configuration_url="https://developer.spotify.com/dashboard",
    )


class Use:
    """The record of Jukebox's requests to Spotify, and the waits Spotify asked for, kept
    in .storage/casa_mia_jukebox.spotify. One for each Home Assistant run (`of`), read
    before any request is made (`ready`)."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self._store: Store[dict[str, Any]] = Store(hass, 1, f"{DOMAIN}.spotify")
        self._loaded: asyncio.Task[None] | None = None
        # Each kind's requests made since the record began, and those the wait held back.
        self.totals = dict.fromkeys(KINDS, 0)
        self.held = 0
        # When each request of the last 24 hours was made (POSIX time), by kind, oldest
        # first: every count over a span is worked out from these.
        self._times: dict[str, list[float]] = {kind: [] for kind in KINDS}
        # Spotify's wait for each kind it holds back: until when, why, its Retry-After,
        # when it refused, and the kind it refused.
        self.waits: dict[str, dict[str, Any]] = {}
        # What had been asked of Spotify when it last refused a request for too many.
        self.refused: dict[str, Any] | None = None
        self._listeners: list[Callable[[], None]] = []
        self._timer: CALLBACK_TYPE | None = None

    async def ready(self) -> Use:
        """The record, once it has been read from storage."""
        if self._loaded is None:
            self._loaded = self.hass.async_create_task(
                self._load(), "Jukebox: the record of Spotify's requests"
            )
        await self._loaded
        return self

    async def _load(self) -> None:
        kept = await self._store.async_load() or {}
        self.totals |= {k: n for k, n in kept.get("totals", {}).items() if k in KINDS}
        self.held = kept.get("held", 0)
        times = kept.get("times", {})
        self._times = {kind: list(times.get(kind, [])) for kind in KINDS}
        self._age()
        self.waits, self.refused = kept.get("waits", {}), kept.get("refused")

    def _until(self, kind: str) -> datetime | None:
        """When Spotify's wait for `kind` ends, while it lasts; else None."""
        wait = self.waits.get(kind)
        until = dt_util.parse_datetime(wait["until"]) if wait else None
        return until if until and until > dt_util.utcnow() else None

    @property
    def holding_back(self) -> list[str]:
        """The kinds Spotify has asked Jukebox to wait before asking for."""
        return [kind for kind in KINDS if self._until(kind)]

    @property
    def wait(self) -> dict[str, Any] | None:
        """The wait that lasts longest of those still running."""
        held = self.holding_back
        return max(
            (self.waits[k] for k in held), key=lambda w: w["until"], default=None
        )

    def why(self, kind: str) -> str | None:
        """Why Spotify can't be asked for `kind` now, while it has asked Jukebox to
        wait; else None."""
        if (until := self._until(kind)) is None:
            return None
        local = dt_util.as_local(until)
        day = (
            ""
            if local.date() == dt_util.now().date()
            else f" on {local.day} {local:%b}"
        )
        reason = self.waits[kind]["reason"]
        return (
            f"Spotify has asked Jukebox to wait until {local:%H:%M}{day}, as it has had "
            f"too many requests{f' ({reason})' if reason else ''}"
        )

    def after(self, start: float, kinds: Iterable[str] = KINDS) -> int:
        """How many requests of `kinds` were made since `start` (POSIX time), up to 24
        hours ago."""
        return sum(
            len(self._times[k]) - bisect_left(self._times[k], start) for k in kinds
        )

    @property
    def today(self) -> int:
        return self.after(dt_util.start_of_local_day().timestamp())

    @property
    def day(self) -> int:
        return self.after((dt_util.utcnow() - DAY).timestamp())

    def made(self, kind: str) -> None:
        """One request of `kind` is being made of Spotify."""
        self.totals[kind] += 1
        self._times[kind].append(dt_util.utcnow().timestamp())
        self._changed()

    def hold(self) -> None:
        """One request wasn't made, as Spotify has asked Jukebox to wait."""
        self.held += 1
        self._changed()

    def refuse(self, kind: str, said: str | None, text: str) -> None:
        """Spotify refused a request of `kind` for too many (429): keep its wait
        (`Retry-After`, in seconds) for what it holds back (_TOGETHER), its reason, such
        as QUOTA_EXCEEDED for the quota (from 2026-07), and what had been asked of it
        before. The wait is said once."""
        seconds = int(said) if said and said.isdigit() else _WINDOW
        now = dt_util.utcnow()
        until = now + timedelta(seconds=seconds)
        reason = _error(text).get("reason")
        reason = reason if isinstance(reason, str) else ""
        held = _TOGETHER[kind] if reason == QUOTA else KINDS
        wait = {
            "until": until.isoformat(),
            "reason": reason,
            "retry_after": said,
            "refused_at": now.isoformat(),
            "kind": kind,
        }

        # What had been asked when it refused, over the spans its limits might have.
        start = now.timestamp()
        self.refused = {
            **wait,
            "holds_back": list(held),
            "last_30_seconds": self.after(start - _WINDOW),
            "last_hour": self.after(start - 3600),
            "today": self.today,
            "last_24_hours": self.day,
            "last_24_hours_by_kind": {
                kind: self.after(start - DAY.total_seconds(), [kind]) for kind in KINDS
            },
        }

        # Another refusal of a request made at the same time doesn't shorten a wait.
        longer = [k for k in held if (u := self._until(k)) is None or until > u]
        self.waits |= dict.fromkeys(longer, wait)
        if longer:
            _LOGGER.warning(
                "Spotify refused a request (%s) for too many (%s), and asked for %d s "
                "(Retry-After: %s): Jukebox asks Spotify for no %s until %s",
                kind,
                reason or "no reason given",
                seconds,
                said,
                ", ".join(longer),
                dt_util.as_local(until).isoformat(timespec="seconds"),
            )
        self._changed(save=0)

    def listen(self, heard: Callable[[], None]) -> Callable[[], None]:
        """Have `heard` called at each change, and as time moves the counts and the
        wait on. The timer for that runs only while something listens."""
        self._listeners.append(heard)
        self._schedule()

        def stop() -> None:
            self._listeners.remove(heard)
            if not self._listeners and self._timer:
                self._timer()
                self._timer = None

        return stop

    def _changed(self, save: int = _SAVE) -> None:
        self._age()
        self._store.async_delay_save(self._stored, save)
        self._tell()

    def _tell(self) -> None:
        for heard in self._listeners:
            heard()
        self._schedule()

    def _age(self) -> None:
        """Forget the requests made more than 24 hours ago."""
        start = (dt_util.utcnow() - DAY).timestamp()
        for times in self._times.values():
            del times[: bisect_left(times, start)]

    def _schedule(self) -> None:
        """When the counts or the wait next change by time alone: at midnight (today's
        count), as the oldest request ages out (the last 24 hours'), and as the wait
        ends."""
        if self._timer:
            self._timer()
            self._timer = None
        if not self._listeners:
            return
        now = dt_util.utcnow()
        tomorrow = dt_util.start_of_local_day(dt_util.now().date() + timedelta(days=1))
        when = [tomorrow, *filter(None, map(self._until, KINDS))]
        if oldest := [times[0] for times in self._times.values() if times]:
            ages = dt_util.utc_from_timestamp(min(oldest)) + DAY
            when.append(max(ages, now + _SETTLE))
        self._timer = async_track_point_in_utc_time(self.hass, self._tick, min(when))

    @callback
    def _tick(self, _now: datetime) -> None:
        self._timer = None
        self._age()
        self._tell()

    def _stored(self) -> dict[str, Any]:
        return {
            "totals": self.totals,
            "held": self.held,
            "times": self._times,
            "waits": self.waits,
            "refused": self.refused,
        }


def of(hass: HomeAssistant) -> Use:
    """The record of Jukebox's requests to Spotify."""
    if (use := hass.data.get(_USE)) is None:
        use = hass.data[_USE] = Use(hass)
    return use


def waiting(hass: HomeAssistant, kind: str) -> str | None:
    """Why Spotify can't be asked for `kind` now, while it has asked Jukebox to wait;
    else None. Before the record is read this is None, and `asked` still holds the
    request back."""
    return of(hass).why(kind)


async def signed_in(hass: HomeAssistant) -> config_entry_oauth2_flow.OAuth2Session:
    """Jukebox's own sign-in to Spotify (config_flow.py), its token renewed if it has
    run out. It is the house's one Spotify account."""
    entries = hass.config_entries.async_loaded_entries(DOMAIN)
    if not entries or "token" not in entries[0].data:
        raise HomeAssistantError(SIGN_IN)
    entry = entries[0]

    try:
        session = config_entry_oauth2_flow.OAuth2Session(
            hass,
            entry,
            await config_entry_oauth2_flow.async_get_config_entry_implementation(
                hass, entry
            ),
        )
        await session.async_ensure_token_valid()
    except (aiohttp.ClientError, HomeAssistantError, ValueError) as err:
        raise HomeAssistantError(
            f"Spotify wouldn't renew Jukebox's sign-in "
            f"({err or type(err).__name__}). {SIGN_IN}"
        ) from err
    return session


async def asked(
    hass: HomeAssistant,
    kind: str,
    url: str,
    params: dict[str, Any] | None = None,
    what: str = "the search",
    forbidden: str = "",
    *,
    method: str = "GET",
    body: dict[str, Any] | None = None,
    gone: str = "",
) -> Any:
    """Spotify's answer to one request of `kind` (KINDS), read by name
    (`found.tracks.items[0].album.images`), or None for an answer with nothing in it.
    `what` names it in a refusal; `forbidden` is said for a 403 in place of Spotify's
    own words, and `gone` raises Gone for a 404. Not made at all while Spotify has asked
    Jukebox to wait before asking for `kind`, and counted as held back."""
    use = await of(hass).ready()
    if why := use.why(kind):
        use.hold()
        raise Waiting(why)
    session = await signed_in(hass)

    use.made(kind)
    try:
        async with await session.async_request(
            method, url, params=params, json=body, timeout=WAIT
        ) as answer:
            text = await answer.text()
            if answer.status == 429:
                use.refuse(kind, answer.headers.get("Retry-After"), text)
                raise Waiting(use.why(kind) or "Spotify asked Jukebox to wait")
            if answer.status == 403 and forbidden:
                raise HomeAssistantError(forbidden)
            if answer.status == 404 and gone:
                raise Gone(gone)
            if answer.status in (202, 204):
                return None
            if answer.status != 200:
                raise HomeAssistantError(
                    f"Spotify refused {what} ({answer.status}{_reason(text)})"
                )
            return json.loads(
                text, object_hook=lambda fields: SimpleNamespace(**fields)
            )
    except (aiohttp.ClientError, TimeoutError, ValueError) as err:
        # No network, or an answer that isn't Spotify's JSON: this request's reason,
        # never the end of whatever asked it.
        raise HomeAssistantError(
            f"Spotify didn't answer: {err or type(err).__name__}"
        ) from err


def _error(text: str) -> dict[str, Any]:
    """Spotify's own account of a refusal, from the JSON it answers with: `message`,
    and for a 429 `reason`."""
    try:
        error = json.loads(text)["error"]
    except (ValueError, KeyError, TypeError):
        return {}
    return error if isinstance(error, dict) else {}


def _reason(text: str) -> str:
    """Spotify's own words for a refusal."""
    said = _error(text).get("message")
    return f": {said}" if isinstance(said, str) and said else ""
