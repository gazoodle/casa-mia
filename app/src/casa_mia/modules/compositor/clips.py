"""Clips: a recording made smaller, for a screen that can't play it as UniFi Protect gives
it (the Camera Commander card's clips dialog, once its player failed to decode one).
Home Assistant's UniFi Protect proxy always asks the console for the camera's best
channel: H.265 at the sensor's full size, which the wall tablets' decoders can't take
(owner, 2026-11-27). Not live viewing, so the wait is acceptable.

The integration asks with a read (GET /compositor/clip?path=<the clip's address in Home
Assistant>), on the app's own port, which only Home Assistant's network reaches. Only
an address of Home Assistant's UniFi Protect clips is fetched (PATH), never another one.
This fetches the clip from Home Assistant, makes it HEIGHT px high in H.264 with its
sound as it was and its index first (it plays as it arrives), and answers where the
compositor's server sends it (GET /clips/<key>.mp4, Range and all, so Safari can seek).

Each copy is made once: another ask for the same clip waits for the first, and one
already made is answered at once. One is made at a time, as decoding a 4K clip takes
every core of the box, and on Linux its threads run at a lower priority (NICE), so the
commanders' live pictures keep going meanwhile. Copies are kept in `folder` (the app's
cache/, which its backups leave out) up to KEEP_BYTES, the oldest removed first. The
folder is emptied at start: each name is random and known only to this run, to the
integration it was told to, and to the page given the link. The compositor's port is
open on the LAN, as its live pictures are, so a copy is reached there by its name
alone."""

from __future__ import annotations

import logging
import os
import re
import secrets
import shutil
import socket
import sys
import tempfile
import threading
import time
import urllib.request
from collections.abc import Callable, Iterator
from concurrent.futures import Future
from contextlib import contextmanager
from fractions import Fraction
from pathlib import Path
from typing import Any

import av

from . import budget

_LOGGER = logging.getLogger(__name__)

HEIGHT = 720  # the copy's height (px): 720p H.264 is what every decoder takes
DEADLINE = 300.0  # s an ask may take, waiting its turn and fetching included
KEEP_BYTES = 500_000_000  # the copies kept, at most
FETCH_TIMEOUT = 30.0  # s Home Assistant may go without sending a byte
NICE = 10  # how much lower a copy's threads run than the rest of the app (Linux)
# Home Assistant's UniFi Protect clip, /api/unifiprotect/video/<nvr>/<camera>/<start>/
# <end> (or <nvr>/<event>): never an address of the asker's choosing. No dots, so no
# ".." climbs out of it: its ids have none, and its times are to the second.
PATH = re.compile(r"/api/unifiprotect/video/[\w:+-]+(?:/[\w:+-]+){1,3}")
KEY = re.compile(r"[\w-]{32}")  # a copy's name: secrets.token_urlsafe(24)


@contextmanager
def _turn(lock: threading.Lock, until: float) -> Iterator[None]:
    """`lock` held for the block, after waiting for it until `until` (monotonic)."""
    if not lock.acquire(timeout=max(until - time.monotonic(), 0)):
        raise TimeoutError(
            f"another recording was still being made smaller after {DEADLINE:.0f} s"
        )
    try:
        yield
    finally:
        lock.release()


def _in_time(until: float) -> None:
    if time.monotonic() > until:
        raise TimeoutError(f"making it smaller took longer than {DEADLINE:.0f} s")


def shrink(src: Path, dst: Path, height: int, until: float) -> dict[str, Any]:
    """`src` made `height` px high (never larger) in H.264, its sound copied as it was,
    into `dst` with its index first. What it was and is, for the log and the card."""
    with (
        av.open(str(src)) as was,
        av.open(str(dst), "w", format="mp4", options={"movflags": "+faststart"}) as out,
    ):
        if not was.streams.video:
            raise ValueError("it has no picture")
        vin = was.streams.video[0]
        vin.thread_type = "AUTO"
        ain = was.streams.audio[0] if was.streams.audio else None

        # The same shape; H.264's colour at a quarter of the size wants even sides.
        high = min(height, vin.height) // 2 * 2
        wide = round(vin.width * high / vin.height / 2) * 2
        vout = out.add_stream("libx264", rate=vin.average_rate or Fraction(25))
        vout.width, vout.height, vout.pix_fmt = wide, high, "yuv420p"
        # Its frames keep their own times, so the sound stays with the picture.
        if vin.time_base:  # a demuxed stream always has one
            vout.codec_context.time_base = vin.time_base
        vout.options = {"preset": "veryfast", "crf": "23"}
        aout = out.add_stream_from_template(ain) if ain else None

        # Every core decoding holds frames of its own: its share of the decoders'
        # memory, or a MemoryError saying the box can't spare it now (budget.py).
        need = budget.cost((vin.width, vin.height), budget.CLIP_PER_PIXEL)
        with budget.BUDGET.hold(need):
            for packet in was.demux(*(s for s in (vin, ain) if s)):
                _in_time(until)
                if packet.stream.type == "video":
                    for frame in vin.decode(packet):
                        small = frame.reformat(
                            width=wide, height=high, format="yuv420p"
                        )
                        out.mux(vout.encode(small))
                elif aout and packet.dts is not None:  # not the demuxer's empty last
                    packet.stream = aout
                    out.mux(packet)
            out.mux(vout.encode())
        return {
            "width": wide,
            "height": high,
            "was": f"{vin.width} × {vin.height} {vin.codec_context.name}",
        }


class Clips:
    """The copies: made on the integration's ask (`copy`), served by the compositor's
    server (`file`). Thread-safe: each ask runs in a thread of the app's server."""

    def __init__(
        self, folder: Path, ha_url: str, token: str, port: Callable[[], int]
    ) -> None:
        self.folder = folder
        self.ha_url = ha_url.rstrip("/")  # the Supervisor proxy, or http://host:8123
        self.token = token
        self.port = port  # the compositor's, once it serves
        self._lock = threading.Lock()  # guards the two below
        self._made: dict[str, dict[str, Any]] = {}  # clip address -> its copy
        self._making: dict[str, Future[dict[str, Any]]] = {}
        self._one = threading.Lock()  # one copy made at a time
        shutil.rmtree(folder, ignore_errors=True)
        folder.mkdir(parents=True, exist_ok=True)

    def file(self, key: str) -> Path | None:
        """A copy's file, by the name it was given; None for one there isn't."""
        path = self.folder / f"{key}.mp4"
        return path if KEY.fullmatch(key) and path.is_file() else None

    def copy(self, query: dict[str, list[str]]) -> dict[str, Any]:
        """The read: a clip's copy, made now unless it has been. Raises when it can't
        be, with why, which the integration shows on the card."""
        path = (query.get("path") or [""])[0]
        if not PATH.fullmatch(path):
            raise ValueError(
                f"not a UniFi Protect clip of Home Assistant's: {path:.80}"
            )
        until = time.monotonic() + DEADLINE

        with self._lock:
            made = self._made.get(path)
            if made and self.file(made["key"]):
                return made
            asked = self._making.get(path)
            mine = asked is None
            if asked is None:
                asked = self._making[path] = Future()
        if not mine:  # another ask is making it: its answer, or its failure
            return asked.result(timeout=max(until - time.monotonic(), 0))

        try:
            with _turn(self._one, until):
                made = self._make(path, until)
        except BaseException as exc:
            asked.set_exception(exc)
            raise
        else:
            asked.set_result(made)
            return made
        finally:
            with self._lock:  # a failure is not kept: the next ask tries again
                del self._making[path]
                if not asked.exception():
                    self._made[path] = asked.result()

    def _make(self, path: str, until: float) -> dict[str, Any]:
        _LOGGER.info("clips: making %s smaller for a screen that can't play it", path)
        began = time.monotonic()
        key = secrets.token_urlsafe(24)
        if sys.platform == "linux":  # Linux: the thread's own, inherited by ffmpeg's
            os.setpriority(os.PRIO_PROCESS, threading.get_native_id(), NICE)

        with tempfile.TemporaryDirectory(dir=self.folder) as work:
            src, dst = Path(work) / "was.mp4", Path(work) / "copy.mp4"
            fetched = self._fetch(path, src, until)
            fetched_s = time.monotonic() - began
            made = shrink(src, dst, HEIGHT, until)
            os.replace(dst, self.folder / f"{key}.mp4")

        made |= {
            "key": key,
            "url": f"http://{socket.gethostname()}:{self.port()}/clips/{key}.mp4",
            "bytes": (self.folder / f"{key}.mp4").stat().st_size,
            "took_s": round(time.monotonic() - began, 1),
        }
        _LOGGER.info(
            "clips: %s made smaller: %s, %.1f MB fetched in %.1f s, to %d × %d H.264, "
            "%.1f MB, in %.1f s in all",
            path,
            made["was"],
            fetched / 1e6,
            fetched_s,
            made["width"],
            made["height"],
            made["bytes"] / 1e6,
            made["took_s"],
        )
        self._prune()
        return made

    def _fetch(self, path: str, to: Path, until: float) -> int:
        """The clip from Home Assistant into `to`; its size."""
        asked = urllib.request.Request(
            self.ha_url + path, headers={"Authorization": f"Bearer {self.token}"}
        )
        with (
            urllib.request.urlopen(asked, timeout=FETCH_TIMEOUT) as got,
            to.open("wb") as out,
        ):
            while chunk := got.read(1 << 20):
                _in_time(until)
                out.write(chunk)
        return to.stat().st_size

    def _prune(self) -> None:
        """The copies over KEEP_BYTES: the oldest removed first. One being sent goes on
        being sent: on Linux an open file outlives its name."""
        copies = sorted(self.folder.glob("*.mp4"), key=lambda f: f.stat().st_mtime)
        kept = sum(f.stat().st_size for f in copies)
        while copies and kept > KEEP_BYTES:
            old = copies.pop(0)
            kept -= old.stat().st_size
            old.unlink(missing_ok=True)
            _LOGGER.info(
                "clips: %s removed, to keep the copies under %d MB",
                old.name,
                KEEP_BYTES // 1_000_000,
            )
