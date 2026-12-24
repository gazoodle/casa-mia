"""The memory the app's video decoders may hold (compositor/budget.py). Each holds its
share while it runs and gives it back however it ends; one that doesn't fit isn't
started, and says why. The survey decodes only a camera's own channel and reads the
others' size and codec without decoding them. A box short of memory stops the largest
stream read, and the compositor's health says so. Why: on an ODROID-N2+ (4 GB) the
kernel killed the app within seconds of its start, as the survey decoded four 4K
streams at once (2026-11-30)."""

import asyncio
import logging
import time
from types import SimpleNamespace
from typing import Any

import pytest
from PIL import Image

from casa_mia.modules import streams
from casa_mia.modules.compositor import budget
from casa_mia.modules.compositor.clips import shrink
from test_clips import recording
from test_gatherer import gatherer
from test_streams import Chatty, h264_file

GB = 1_000_000_000
FOUR_K = budget.cost((3840, 2160))


def a_box(free: int = 3 * GB) -> dict:
    """A 4 GB box as common.memory says it: change its "free" as the test goes on."""
    return {"rss": 300_000_000, "total": 4 * GB, "free": free}


@pytest.fixture
def box(monkeypatch) -> dict:
    """The app's budget, on a 4 GB box: 1 GB for the decoders, 400 MB kept free."""
    said = a_box()
    monkeypatch.setattr(budget, "BUDGET", budget.Budget(lambda: said))
    return said


def refuse():
    raise MemoryError(f"{budget.SHORT}: for the test")


def test_a_decoder_holds_its_share_and_gives_it_back_however_it_ends(box):
    b = budget.BUDGET
    assert b.limit() == GB
    assert 170e6 < FOUR_K < 180e6  # 8 MB and 20 B a pixel: 113 to 217 MB measured

    with b.hold(FOUR_K), b.hold(FOUR_K), b.hold(FOUR_K), b.hold(FOUR_K), b.hold(FOUR_K):
        assert b.held == 5 * FOUR_K
        with pytest.raises(MemoryError, match="short of memory: .* already hold"):
            with b.hold(FOUR_K):
                pass
        assert budget.short(b.room(FOUR_K) or "")
    assert b.held == 0
    with pytest.raises(RuntimeError), b.hold(FOUR_K):
        raise RuntimeError  # a decoder that failed gives its share back too
    assert b.held == 0

    # Something else has taken the box's memory: a 4K decoder would leave it under the
    # 400 MB kept free, a small one wouldn't.
    box["free"] = 500_000_000
    assert "kept for everything else" in (b.room(FOUR_K) or "")
    assert b.room(budget.cost((640, 360))) is None
    assert "the box has 500 MB free of 4000 MB" in b.said()

    # A box that doesn't say what it has (not Linux): no limit.
    unknown = budget.Budget(lambda: {"rss": 1, "total": None, "free": None})
    assert unknown.room(10 * GB) is None


def test_a_streams_size_and_codec_are_read_without_decoding_it(tmp_path, monkeypatch):
    url = h264_file(tmp_path / "s.ts")

    def decoded(*_):
        raise AssertionError("decoded")

    with monkeypatch.context() as m:
        m.setattr(streams, "_frames", decoded)  # the decoding path, never taken
        assert streams.probe(url)[:3] == ((64, 48), "h264", "")
    size, _, why, _ = streams.probe(str(tmp_path / "none.ts"))
    assert size is None and why

    # One with no picture is given up, as a read for a frame is.
    monkeypatch.setattr(streams, "FRAME_TIMEOUT", 0.2)
    monkeypatch.setattr(streams, "_open", lambda url: Chatty())
    assert "no video frame" in streams.probe("rtsp://x")[2]


def test_a_decoder_there_is_no_room_for_never_opens_its_stream(tmp_path, monkeypatch):
    opened = []
    monkeypatch.setattr(streams, "_open", lambda url: opened.append(url))

    image, why, _ = streams.first_frame("rtsp://x", refuse)
    assert image is None and budget.short(why)
    reader = streams.Reader("camera.a", "rtsp://x", hold=refuse)
    for _ in range(100):
        if not reader.alive:
            break
        time.sleep(0.01)
    assert budget.short(reader.error or "") and not opened


def test_the_survey_decodes_only_a_cameras_own_channel(tmp_path, monkeypatch, box):
    g = gatherer(tmp_path)
    g.go2rtc = True
    g.cfg.entities["camera.a"] = {"high": "camera.a_high"}
    decoded, probed = [], []

    async def name(entity):
        return entity

    def first_frame(url, hold):  # as the real one: its hold first
        try:
            with hold():
                decoded.append(url.rsplit("/", 1)[1])
                return Image.new("RGB", (640, 360)), "", 0.01
        except MemoryError as exc:
            return None, str(exc), 0.0

    def probe(url):
        probed.append(url.rsplit("/", 1)[1])
        return (3840, 2160), "hevc", "", 0.0

    g._name = name  # type: ignore[method-assign]
    monkeypatch.setattr(streams, "first_frame", first_frame)
    monkeypatch.setattr(streams, "probe", probe)

    async def survey(*entities):
        return [await g._survey_one(e) for e in entities]

    # The camera's own channel, its tile's: decoded, its first frame its picture. Its
    # 4K channel: sized from its description, no picture, nothing decoded.
    assert asyncio.run(survey("camera.a", "camera.a_high")) == ["stream", "stream"]
    assert (decoded, probed) == (["camera.a"], ["camera.a_high"])
    assert isinstance(g.shots["camera.a"][1], Image.Image)
    assert g.res["camera.a_high"] == (3840, 2160) and "camera.a_high" in g._streamed
    assert g.codecs["camera.a_high"] == "hevc" and "camera.a_high" not in g.shots

    # No room even for the small one: it is only sized this time, and still plays.
    box["free"] = 405_000_000
    assert asyncio.run(survey("camera.a")) == ["stream"]
    assert (decoded, probed) == (["camera.a"], ["camera.a_high", "camera.a"])
    record = g.status()["channels"][0]["surveys"][0]  # newest first
    assert record["outcome"] == "stream" and record["size"] == [3840, 2160]


def stub(entity: str) -> Any:
    """A stream reader that is reading (a stand-in: Any, to stand where one goes)."""
    return SimpleNamespace(
        entity=entity,
        alive=True,
        frame=None,
        cpu_s=0.0,
        convert_s=0.0,
        stop=lambda: None,
        outcome=lambda: "no frame in 1 s",
    )


def test_a_stream_there_is_no_room_for_isnt_read_and_the_health_says_so(
    tmp_path, monkeypatch, box, caplog
):
    g = gatherer(tmp_path)
    g.go2rtc = True
    g.cfg.entities["camera.a"] = {"high": "camera.a_high"}
    g.res |= {"camera.a": (640, 360), "camera.a_high": (3840, 2160)}

    async def name(entity):
        return entity

    g._name = name  # type: ignore[method-assign]
    monkeypatch.setattr(streams, "Reader", lambda entity, url, **kw: stub(entity))
    caplog.set_level(logging.WARNING)

    # The other decoders hold 900 MB of the 1 GB: no room for 4K.
    with budget.BUDGET.hold(900_000_000):
        assert asyncio.run(g._reader("camera.a_high")) is None
        assert budget.short(g._no_stream["camera.a_high"][1])
        verdict = g.verdict()
        assert verdict["state"] == "short_of_memory"
        assert verdict["headline"].startswith(
            "1 camera stream not read: the box is short of memory"
        )
        # Tried again when its wait is over, and said once while it lasts.
        g._no_stream["camera.a_high"] = (0.0, g._no_stream["camera.a_high"][1])
        assert asyncio.run(g._reader("camera.a_high")) is None
        assert len([r for r in caplog.records if "short of memory" in r.message]) == 1

    # Room again: read, and the health no longer says so.
    g._no_stream["camera.a_high"] = (0.0, g._no_stream["camera.a_high"][1])
    assert asyncio.run(g._reader("camera.a_high")) is not None
    assert "camera.a_high" not in g._no_stream
    assert g.verdict()["state"] != "short_of_memory"

    # Something else in the box grows, under the 400 MB kept free: the largest stream
    # read stops first, one at each of the monitor's samples, and only while short.
    g._readers["camera.a"] = stub("camera.a")
    box["free"] = 300_000_000
    g._shed(box)
    assert set(g._readers) == {"camera.a"}
    assert budget.short(g._no_stream["camera.a_high"][1])
    box["free"] = 2 * GB
    g._shed(box)
    assert set(g._readers) == {"camera.a"}


def test_a_recording_there_is_no_room_to_make_smaller_says_why(tmp_path, box):
    recording(tmp_path / "was.mp4")

    def made_smaller():
        return shrink(tmp_path / "was.mp4", tmp_path / "copy.mp4", 240, float("inf"))

    with budget.BUDGET.hold(990_000_000):
        with pytest.raises(MemoryError, match="the box is short of memory"):
            made_smaller()
    assert made_smaller()["height"] == 240
    assert budget.BUDGET.held == 0
