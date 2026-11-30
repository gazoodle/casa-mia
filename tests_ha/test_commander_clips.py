"""A recording made smaller for a screen that can't play it, through Home Assistant
(casa_mia_commander/clips.py), against a stand-in for the app."""

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest
from aiohttp import web
from custom_components.casa_mia_commander import clips
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util

PROTECT = "media-source://unifiprotect/nvr1:event:ev1"


def _video(start: datetime) -> str:
    """A clip's address as Home Assistant's UniFi Protect integration resolves it."""
    end = start + timedelta(seconds=10)
    return f"/api/unifiprotect/video/nvr1/cam1/{start.isoformat()}/{end.isoformat()}"


CLIP = _video(datetime(2026, 11, 27, 10, tzinfo=UTC))
COPY = bytes(range(256)) * 40  # the made copy, as the app sends it
KEY = "k" * 32


async def _setup(
    hass,
    aiohttp_server,
    monkeypatch,
    tmp_path,
    guests=(),
    failing="",
    open_code=True,
    clip=CLIP,
):
    """The app, Protect's clip and the Commander's copies, with `guests` a guest-login
    endpoint signs in as (open or not); `failing`, why the app can't make a copy."""
    (tmp_path / "copy.mp4").write_bytes(COPY)
    asked = []

    async def make(request: web.Request) -> web.Response:
        asked.append(request.query["path"])
        if failing:
            return web.Response(status=500, reason=failing)
        url = str(request.url.with_path(f"/clips/{KEY}.mp4").with_query(None))
        made = {"key": KEY, "url": url, "width": 1280, "height": 720}
        return web.json_response(made | {"was": "3840 × 2160 hevc", "took_s": 4.2})

    app = web.Application()
    app.router.add_get("/compositor/clip", make)

    async def send(_request: web.Request) -> web.FileResponse:
        return web.FileResponse(tmp_path / "copy.mp4")

    app.router.add_get(f"/clips/{KEY}.mp4", send)
    upstream = await aiohttp_server(app)
    endpoints = {
        f"ep{i}": {"user_id": user.id, "enabled": open_code}
        for i, user in enumerate(guests)
    }
    coordinator = SimpleNamespace(
        url=str(upstream.make_url("")).rstrip("/"),
        data={"modules": {"guest_login": {"state": "running", "endpoints": endpoints}}},
    )
    monkeypatch.setattr(clips, "running_coordinator", lambda hass: coordinator)

    async def resolve(hass, media_content_id, target):
        assert media_content_id == PROTECT and target is None
        return SimpleNamespace(url=clip, mime_type="video/mp4")

    monkeypatch.setattr(clips.media_source, "async_resolve_media", resolve)
    assert await async_setup_component(hass, "websocket_api", {})  # brings http
    clips.setup(hass)
    return asked


async def _ask(client, clip=PROTECT):
    await client.send_json_auto_id(
        {"type": "casa_mia_commander/clip_copy", "media_content_id": clip}
    )
    return await client.receive_json()


async def test_a_copy_is_made_by_the_app_and_passed_on_by_a_signed_link_with_range(
    hass, hass_ws_client, hass_client_no_auth, aiohttp_server, monkeypatch, tmp_path
):
    asked = await _setup(hass, aiohttp_server, monkeypatch, tmp_path)

    answer = await _ask(await hass_ws_client(hass))

    assert answer["success"], answer
    made = answer["result"]
    assert (made["width"], made["height"], made["was"]) == (
        1280,
        720,
        "3840 × 2160 hevc",
    )
    assert asked == [
        CLIP
    ]  # the clip's own address, from Home Assistant's media sources
    assert made["url"].startswith(f"/api/casa_mia_commander/clip/{KEY}.mp4?authSig=")

    player = await hass_client_no_auth()
    part = await player.get(made["url"], headers={"Range": "bytes=10-19"})
    assert (
        part.status == 206
        and part.headers["Content-Range"] == f"bytes 10-19/{len(COPY)}"
    )
    assert await part.read() == COPY[10:20]
    whole = await player.get(made["url"])
    assert whole.status == 200 and await whole.read() == COPY

    # Unsigned, or a name it never gave: nothing.
    assert (await player.get(f"/api/casa_mia_commander/clip/{KEY}.mp4")).status == 401


@pytest.mark.parametrize(
    "clip", ["media-source://media_source/local/clip.mp4", "http://elsewhere/clip.mp4"]
)
async def test_only_a_protect_recording_is_made_smaller(
    hass, hass_ws_client, aiohttp_server, monkeypatch, tmp_path, clip
):
    asked = await _setup(hass, aiohttp_server, monkeypatch, tmp_path)

    answer = await _ask(await hass_ws_client(hass), clip)

    assert not answer["success"]
    assert "only a UniFi Protect recording" in answer["error"]["message"]
    assert asked == []


async def _as_guest(
    hass,
    ws_client,
    aiohttp_server,
    monkeypatch,
    tmp_path,
    user,
    token,
    *,
    started,
    signed_in=timedelta(0),
    open_code=True,
):
    """A guest whose browser signed in `signed_in` ago asking for a clip that started
    `started` ago, while their code is open (or not): what the app was asked, and the
    answer."""
    now = dt_util.utcnow()
    hass.auth.async_validate_access_token(token).created_at = now - signed_in
    started = now - started
    asked = await _setup(
        hass,
        aiohttp_server,
        monkeypatch,
        tmp_path,
        [user],
        open_code=open_code,
        clip=_video(started),
    )
    return asked, await _ask(await ws_client(hass, token))


MINUTE, HOUR = timedelta(minutes=1), timedelta(hours=1)


# Signed in a moment ago, a clip since; signed in two days ago, a clip of the last day.
@pytest.mark.parametrize(
    ("signed_in", "started"), [(MINUTE, timedelta(0)), (48 * HOUR, 23 * HOUR)]
)
async def test_a_guest_gets_a_clip_of_their_stay_in_the_last_day(
    hass,
    hass_ws_client,
    aiohttp_server,
    monkeypatch,
    tmp_path,
    hass_read_only_user,
    hass_read_only_access_token,
    signed_in,
    started,
):
    asked, answer = await _as_guest(
        hass,
        hass_ws_client,
        aiohttp_server,
        monkeypatch,
        tmp_path,
        hass_read_only_user,
        hass_read_only_access_token,
        signed_in=signed_in,
        started=started,
    )

    assert answer["success"], answer
    assert len(asked) == 1


# Before they signed in; more than a day ago; their code closed.
@pytest.mark.parametrize(
    ("signed_in", "started", "open_code", "why"),
    [
        (MINUTE, 2 * MINUTE, True, "since they signed in"),
        (48 * HOUR, 25 * HOUR, True, "of the last 24 hours"),
        (MINUTE, timedelta(0), False, "only while their code is"),
    ],
)
async def test_a_guest_is_refused_a_clip_from_outside_their_stay(
    hass,
    hass_ws_client,
    aiohttp_server,
    monkeypatch,
    tmp_path,
    hass_read_only_user,
    hass_read_only_access_token,
    signed_in,
    started,
    open_code,
    why,
):
    asked, answer = await _as_guest(
        hass,
        hass_ws_client,
        aiohttp_server,
        monkeypatch,
        tmp_path,
        hass_read_only_user,
        hass_read_only_access_token,
        signed_in=signed_in,
        started=started,
        open_code=open_code,
    )

    assert not answer["success"] and why in answer["error"]["message"]
    assert asked == []


async def test_why_the_app_made_no_copy_reaches_the_card(
    hass, hass_ws_client, aiohttp_server, monkeypatch, tmp_path
):
    why = "TimeoutError: making it smaller took longer than 300 s"
    await _setup(hass, aiohttp_server, monkeypatch, tmp_path, failing=why)

    answer = await _ask(await hass_ws_client(hass))

    assert not answer["success"]
    assert answer["error"]["message"] == f"No smaller copy: Casa Mia app: {why}"
