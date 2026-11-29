"""A recording made smaller for a screen that can't play it: the Camera Commander card's
clips dialog asks once its player failed to decode one (the app makes it:
compositor/clips.py). Home Assistant's UniFi Protect proxy always gives the camera's
best channel, H.265 at the sensor's full size, which the wall tablets can't decode.

The card asks with the clip's media-source id (websocket casa_mia_commander/clip_copy),
never an address: only a UniFi Protect clip is looked up, through Home Assistant's media
sources, and only that clip's address is passed to the app, which accepts no other. A
guest's login gets only a clip of their own stay, as the card shows them (owner,
2026-11-29): one that started after their browser signed in and in the last 24 hours,
while their code is open. The answer is a
link to /api/casa_mia_commander/clip/<name>.mp4, signed for the login that asked, as
Home Assistant signs the clip itself for a <video>, which can't sign in. That view
passes the app's copy on, with Range, which Safari asks with before it plays."""

from __future__ import annotations

import logging
import re
from datetime import datetime, timedelta
from typing import Any
from urllib.parse import unquote

import aiohttp
import voluptuous as vol
from aiohttp import web
from homeassistant.components import media_source, websocket_api
from homeassistant.components.http import HomeAssistantView
from homeassistant.components.http.auth import async_sign_path
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.util import dt as dt_util

from ..casa_mia import _ask_app
from ..casa_mia.coordinator import CasaMiaCoordinator, running_coordinator
from ..casa_mia_guest_login.guest import guest_module, is_guest
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

PROTECT = "media-source://unifiprotect/"
VIDEO = re.compile(r"/api/unifiprotect/video/[^/]+/[^/]+/([^/?]+)/")
CLIP = f"/api/{DOMAIN}/clip"
WAIT = 330  # s: the app gives a copy up after 300 (clips.py DEADLINE)
LINK = timedelta(days=1)  # as long as Home Assistant signs the clip itself
COPIES = f"{DOMAIN}_clip_copies"  # hass.data: a copy's name -> the app's address of it
KEPT = 500  # names remembered; the app keeps fewer copies than that
# How far back a guest's recordings go at most: the card's GUEST_WINDOW_MS (clips.ts).
GUEST_WINDOW = timedelta(hours=24)
# What is passed on of the app's answer, so a part of it (Range) reaches the player.
PASSED = ("Content-Type", "Content-Length", "Content-Range", "Accept-Ranges")


def setup(hass: HomeAssistant) -> None:
    """Once per HA run."""
    hass.data[COPIES] = {}
    hass.http.register_view(ClipView(hass))
    websocket_api.async_register_command(hass, _ws_copy)


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/clip_copy",
        vol.Required("media_content_id"): str,
    }
)
@websocket_api.async_response
async def _ws_copy(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict
) -> None:
    who = connection.user.name or connection.user.id
    try:
        made = await _copy(hass, connection, msg["media_content_id"])
    except HomeAssistantError as err:
        _LOGGER.warning("a smaller copy of a clip for %s: %s", who, err)
        connection.send_error(msg["id"], "failed", str(err))
        return
    _LOGGER.info(
        "a smaller copy of a clip for %s: %d × %d, from %s, made in %.1f s",
        who,
        made["width"],
        made["height"],
        made["was"],
        made["took_s"],
    )
    connection.send_result(msg["id"], made)


async def _copy(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, clip: str
) -> dict[str, Any]:
    """The copy the app made, with the link to it signed for this login."""
    coordinator = running_coordinator(hass)
    if coordinator is None:
        raise HomeAssistantError("the Casa Mia app is not running")
    if not clip.startswith(PROTECT):
        raise HomeAssistantError("only a UniFi Protect recording can be made smaller")

    found = await media_source.async_resolve_media(hass, clip, None)
    if is_guest(coordinator, connection.user):
        _of_their_stay(hass, coordinator, connection, found.url)
    made = await _ask_app(
        hass,
        coordinator,
        "/compositor/clip",
        {"path": found.url},
        "No smaller copy",
        wait=WAIT,
    )

    copies: dict[str, str] = hass.data[COPIES]
    copies[made["key"]] = made["url"]
    while len(copies) > KEPT:  # the oldest name first
        del copies[next(iter(copies))]
    signed = async_sign_path(
        hass,
        f"{CLIP}/{made['key']}.mp4",
        LINK,
        refresh_token_id=connection.refresh_token_id,
    )
    return {k: made[k] for k in ("width", "height", "was", "took_s")} | {"url": signed}


def _of_their_stay(
    hass: HomeAssistant,
    coordinator: CasaMiaCoordinator,
    connection: websocket_api.ActiveConnection,
    url: str,
) -> None:
    """Refuse a guest a clip from outside their stay, the card's rule (clips.ts:
    guestSince): while no code that signs them in is open, or one that started before
    this browser signed in (its session's start) or more than GUEST_WINDOW ago."""
    user = connection.user
    endpoints = guest_module(coordinator).get("endpoints", {}).values()
    if not any(ep.get("user_id") == user.id and ep.get("enabled") for ep in endpoints):
        raise HomeAssistantError(
            "a guest's recordings are open only while their code is"
        )

    session = hass.auth.async_get_refresh_token(connection.refresh_token_id or "")
    started = _start_of(url)
    if session is None or started is None:
        raise HomeAssistantError("it isn't known when this recording or sign-in began")
    if started < max(session.created_at, dt_util.utcnow() - GUEST_WINDOW):
        raise HomeAssistantError(
            "a guest can open only the recordings since they signed in, "
            "of the last 24 hours"
        )


def _start_of(url: str) -> datetime | None:
    """When a clip started, from the address Home Assistant's UniFi Protect integration
    gives it (/api/unifiprotect/video/<console>/<camera>/<start>/<end>); None if it
    doesn't say."""
    found = VIDEO.search(unquote(url))
    try:
        return datetime.fromisoformat(found[1]) if found else None
    except ValueError:
        return None


class ClipView(HomeAssistantView):
    """A copy the app made, passed on to the player that a signed link names. Signed in
    (requires_auth): Home Assistant checks the link's signature."""

    url = CLIP + "/{key}.mp4"
    name = f"api:{DOMAIN}:clip"

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass

    async def get(self, request: web.Request, key: str) -> web.StreamResponse:
        where = self.hass.data[COPIES].get(key)
        if where is None:
            return web.Response(status=404)

        asked = {
            h: request.headers[h] for h in ("Range", "If-Range") if h in request.headers
        }
        wait = aiohttp.ClientTimeout(total=None, sock_connect=10, sock_read=30)
        passing: web.StreamResponse | None = None
        try:
            async with async_get_clientsession(self.hass).get(
                where, headers=asked, timeout=wait
            ) as got:
                if got.status not in (200, 206):
                    _LOGGER.warning("a clip's copy: the app answered %s", got.status)
                    return web.Response(status=404 if got.status == 404 else 502)
                passing = web.StreamResponse(
                    status=got.status,
                    headers={h: got.headers[h] for h in PASSED if h in got.headers},
                )
                await passing.prepare(request)
                async for chunk in got.content.iter_any():
                    await passing.write(chunk)
        except ConnectionError:  # the player had what it wanted, or the page closed
            pass
        except (aiohttp.ClientError, TimeoutError) as err:
            _LOGGER.warning(
                "a clip's copy stopped coming from the app: %s",
                err or type(err).__name__,
            )
        return passing if passing is not None else web.Response(status=502)
