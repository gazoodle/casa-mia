"""A recording made smaller for a screen that can't play it, through Home Assistant
(casa_mia_commander/clips.py), against a stand-in for the app."""

from types import SimpleNamespace

import pytest
from aiohttp import web
from custom_components.casa_mia_commander import clips
from homeassistant.setup import async_setup_component

PROTECT = "media-source://unifiprotect/nvr1:event:ev1"
CLIP = "/api/unifiprotect/video/nvr1/cam1/2026-11-27T10:00:00+00:00/2026-11-27T10:00:10+00:00"
COPY = bytes(range(256)) * 40  # the made copy, as the app sends it
KEY = "k" * 32


async def _setup(hass, aiohttp_server, monkeypatch, tmp_path, guests=(), failing=""):
    """The app, Protect's clip and the Commander's copies, with `guests` a guest-login
    endpoint signs in as; `failing`, why the app can't make a copy."""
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
    endpoints = {f"ep{i}": {"user_id": user.id} for i, user in enumerate(guests)}
    coordinator = SimpleNamespace(
        url=str(upstream.make_url("")).rstrip("/"),
        data={"modules": {"guest_login": {"endpoints": endpoints}}},
    )
    monkeypatch.setattr(clips, "running_coordinator", lambda hass: coordinator)

    async def resolve(hass, media_content_id, target):
        assert media_content_id == PROTECT and target is None
        return SimpleNamespace(url=CLIP, mime_type="video/mp4")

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


async def test_a_guest_is_refused(
    hass,
    hass_ws_client,
    aiohttp_server,
    monkeypatch,
    tmp_path,
    hass_read_only_user,
    hass_read_only_access_token,
):
    asked = await _setup(
        hass, aiohttp_server, monkeypatch, tmp_path, [hass_read_only_user]
    )

    answer = await _ask(await hass_ws_client(hass, hass_read_only_access_token))

    assert not answer["success"] and "guest" in answer["error"]["message"]
    assert asked == []


async def test_why_the_app_made_no_copy_reaches_the_card(
    hass, hass_ws_client, aiohttp_server, monkeypatch, tmp_path
):
    why = "TimeoutError: making it smaller took longer than 300 s"
    await _setup(hass, aiohttp_server, monkeypatch, tmp_path, failing=why)

    answer = await _ask(await hass_ws_client(hass))

    assert not answer["success"]
    assert answer["error"]["message"] == f"No smaller copy: Casa Mia app: {why}"
