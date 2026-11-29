"""A recording made smaller for a screen that can't play it (compositor/clips.py): the
copy itself, made once from a stand-in for Home Assistant, and sent by the compositor's
server with Range."""

from __future__ import annotations

import os
import threading
import urllib.error
import urllib.request
from fractions import Fraction
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import av
import pytest

from casa_mia.modules.compositor import Compositor, clips
from casa_mia.modules.compositor.clips import Clips, shrink
from conftest import stop_compositor

CLIP = "/api/unifiprotect/video/nvr1/cam1/2026-11-27T10:00:00+00:00/2026-11-27T10:00:10+00:00"


def recording(path: Path, width: int = 640, height: int = 480) -> bytes:
    """A second of picture (10 frames) and sound, as a camera's export has both."""
    with av.open(str(path), "w", format="mp4") as out:
        video = out.add_stream("libx264", rate=10)
        video.width, video.height, video.pix_fmt = width, height, "yuv420p"
        sound = out.add_stream("aac", rate=16000)
        sound.layout = "mono"
        for i in range(10):
            frame = av.VideoFrame(width, height, "yuv420p")
            for plane in frame.planes:
                plane.update(bytes([i * 20]) * plane.buffer_size)
            frame.pts, frame.time_base = i, Fraction(1, 10)
            out.mux(video.encode(frame))
        out.mux(video.encode())
        for i in range(16):
            part = av.AudioFrame(format="fltp", layout="mono", samples=1024)
            for plane in part.planes:
                plane.update(bytes(plane.buffer_size))
            part.sample_rate, part.pts, part.time_base = (
                16000,
                i * 1024,
                Fraction(1, 16000),
            )
            out.mux(sound.encode(part))
        out.mux(sound.encode())
    return path.read_bytes()


def test_a_clip_is_made_smaller_in_h264_with_its_sound_and_its_index_first(tmp_path):
    recording(tmp_path / "was.mp4")

    made = shrink(tmp_path / "was.mp4", tmp_path / "copy.mp4", 240, float("inf"))

    assert made == {"width": 320, "height": 240, "was": "640 × 480 h264"}
    with (
        av.open(str(tmp_path / "copy.mp4")) as copy,
        av.open(str(tmp_path / "was.mp4")) as was,
    ):
        video, sound = copy.streams.video[0], copy.streams.audio[0]
        assert (video.codec_context.name, video.width, video.height) == (
            "h264",
            320,
            240,
        )
        assert sound.codec_context.name == "aac"  # copied, not made again
        assert copy.duration == was.duration  # the picture keeps its times
        assert sum(1 for _ in copy.decode(video=0)) == 10
    data = (tmp_path / "copy.mp4").read_bytes()
    assert data.find(b"moov") < data.find(b"mdat")  # plays as it arrives


def test_a_clip_no_bigger_than_the_copy_keeps_its_size(tmp_path):
    recording(tmp_path / "was.mp4", 320, 180)
    made = shrink(tmp_path / "was.mp4", tmp_path / "copy.mp4", 720, float("inf"))
    assert (made["width"], made["height"]) == (320, 180)


class FakeHA(BaseHTTPRequestHandler):
    """Home Assistant's UniFi Protect clip (only with the app's token); `hold` keeps
    the answer back until it is set, so a second ask comes while the first fetches."""

    body = b""
    status = 200
    asked: list[str] = []
    entered = threading.Event()
    hold = threading.Event()

    def do_GET(self):
        type(self).asked.append(self.path)
        type(self).entered.set()
        type(self).hold.wait(5)
        if self.headers.get("Authorization") != "Bearer token":
            self.send_error(401)
            return
        if self.status != 200:
            self.send_error(self.status, "Invalid event ID")
            return
        self.send_response(200)
        self.send_header("Content-Type", "video/mp4")
        self.send_header("Content-Length", str(len(self.body)))
        self.end_headers()
        self.wfile.write(self.body)

    def log_message(self, *args):
        pass


@pytest.fixture
def ha(tmp_path, serve, monkeypatch):
    monkeypatch.setattr(clips, "HEIGHT", 240)  # the stand-in's 480 made smaller
    FakeHA.body = recording(tmp_path / "export.mp4")
    FakeHA.status, FakeHA.asked = 200, []
    FakeHA.entered, FakeHA.hold = threading.Event(), threading.Event()
    FakeHA.hold.set()
    return serve(ThreadingHTTPServer(("127.0.0.1", 0), FakeHA))


def test_a_copy_is_made_once_however_many_ask_and_sent_with_range(tmp_path, ha):
    made = Clips(tmp_path / "clips", ha, "token", lambda: 8781)
    FakeHA.hold.clear()  # the first ask is still fetching when the second comes
    answers: list[dict] = []
    first = threading.Thread(target=lambda: answers.append(made.copy({"path": [CLIP]})))
    first.start()
    assert FakeHA.entered.wait(5)
    second = threading.Thread(
        target=lambda: answers.append(made.copy({"path": [CLIP]}))
    )
    second.start()
    FakeHA.hold.set()
    first.join(10)
    second.join(10)

    assert len(answers) == 2 and answers[0] == answers[1]
    assert FakeHA.asked == [CLIP]  # fetched once
    answer = answers[0]
    assert (answer["width"], answer["height"], answer["was"]) == (
        320,
        240,
        "640 × 480 h264",
    )
    assert answer["url"].endswith(f":8781/clips/{answer['key']}.mp4")
    assert made.copy({"path": [CLIP]}) == answer and FakeHA.asked == [CLIP]  # kept
    assert list((tmp_path / "clips").iterdir()) == [made.file(answer["key"])]

    # Sent by the compositor's server, a part at a time as Safari asks; nothing else is.
    comp = Compositor(tmp_path, "http://127.0.0.1:1", "token", port=0)
    comp.clips = made
    comp.start()
    try:
        base = f"http://127.0.0.1:{comp.port}/clips"
        part = urllib.request.Request(
            f"{base}/{answer['key']}.mp4", headers={"Range": "bytes=0-99"}
        )
        with urllib.request.urlopen(part) as got:
            assert got.status == 206 and got.headers["Content-Type"] == "video/mp4"
            assert len(got.read()) == 100
        for other in ("x" * 32, "../clips"):
            with pytest.raises(urllib.error.HTTPError) as err:
                urllib.request.urlopen(f"{base}/{other}.mp4")
            assert err.value.code == 404
    finally:
        stop_compositor(comp)


@pytest.mark.parametrize(
    "path",
    [
        "/api/states",
        "/api/unifiprotect/video/../../states",
        "/api/unifiprotect/video/nvr1/../../../states",
        f"{CLIP}?then=more",
        f"http://elsewhere{CLIP}",
        "",
    ],
)
def test_only_home_assistants_protect_clips_are_fetched(tmp_path, ha, path):
    with pytest.raises(ValueError, match="not a UniFi Protect clip"):
        Clips(tmp_path / "clips", ha, "token", lambda: 1).copy({"path": [path]})
    assert FakeHA.asked == []


def test_a_copy_that_fails_says_why_and_the_next_ask_tries_again(tmp_path, ha):
    made = Clips(tmp_path / "clips", ha, "token", lambda: 1)
    FakeHA.status = 404
    with pytest.raises(urllib.error.HTTPError, match="Invalid event ID"):
        made.copy({"path": [CLIP]})
    assert list((tmp_path / "clips").iterdir()) == []  # nothing half made is left

    FakeHA.status = 200
    assert made.copy({"path": [CLIP]})["height"] == 240
    assert len(FakeHA.asked) == 2


def test_a_copy_that_takes_too_long_is_given_up(tmp_path, ha, monkeypatch):
    monkeypatch.setattr(clips, "DEADLINE", 0.0)
    with pytest.raises(TimeoutError, match="longer than 0 s"):
        Clips(tmp_path / "clips", ha, "token", lambda: 1).copy({"path": [CLIP]})
    assert list((tmp_path / "clips").iterdir()) == []


def test_the_copies_over_the_limit_go_oldest_first_and_a_start_empties_them(
    tmp_path, monkeypatch
):
    folder = tmp_path / "clips"
    made = Clips(folder, "http://127.0.0.1:1", "token", lambda: 1)
    for age, name in enumerate(["c" * 32, "b" * 32, "a" * 32]):
        (folder / f"{name}.mp4").write_bytes(b"x" * 10)
        stamp = 1_000_000 + age
        os.utime(folder / f"{name}.mp4", (stamp, stamp))
    monkeypatch.setattr(clips, "KEEP_BYTES", 20)

    made._prune()

    assert sorted(f.name[0] for f in folder.iterdir()) == [
        "a",
        "b",
    ]  # c, the oldest, went
    Clips(folder, "http://127.0.0.1:1", "token", lambda: 1)
    assert list(folder.iterdir()) == []  # last run's names are known to nobody now
