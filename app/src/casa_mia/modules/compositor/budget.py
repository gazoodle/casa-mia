"""The memory the app's video decoders may hold, so that Casa Mia never runs the box out
of it (owner, 2026-11-30: "we defo shouldn't crash from out of memory"). On an
ODROID-N2+ (4 GB, the board of a Home Assistant Blue) the kernel killed the app within
seconds of its start, while the survey decoded four 4K streams at once.

Decoding is what costs, not the pictures kept (measured with PyAV 18, 2026-11-30): a 4K
H.265 stream's first frame took 113 to 217 MB, nearly all of it the decoder (the picture
is 25 MB), and a 1080p H.264 one 40 MB: about 20 bytes a pixel either way. Reading only a
stream's size and codec took 3 to 9 MB. Making a 4K recording smaller, every core
decoding, took 491 MB on 10 cores: about 60 bytes a pixel.

Every decoder (a channel's stream reader, the survey's read of a camera's own channel, a
recording made smaller) holds its share while it runs (`hold`, a `with`, so the share is
given back however the decoder ends). One that doesn't fit isn't started: it fails at
once with a MemoryError saying why, and its channel shows a smaller one or a snapshot
meanwhile. Together they may hold SHARE of the box's memory, and none is started that
would leave the box less than FLOOR of it free."""

from __future__ import annotations

import threading
from collections.abc import Callable, Iterator
from contextlib import contextmanager

from .common import memory

SHARE = 0.25  # of the box's memory, the most the decoders may hold together
FLOOR = 0.10  # of the box's memory, kept free for everything else
DECODER = 8_000_000  # bytes a decoder takes, whatever its size
PER_PIXEL = 20  # bytes a pixel, for a stream's decoder and its picture (measured above)
CLIP_PER_PIXEL = 60  # bytes a pixel, for a recording made smaller (measured above)
UNKNOWN = (3840, 2160)  # a channel whose size isn't known yet counts as 4K
SHORT = "the box is short of memory"  # how every refusal starts (`short`)


def cost(size: tuple[int, int] | None, per_pixel: int = PER_PIXEL) -> int:
    """The bytes a decoder of that size holds (bytes)."""
    w, h = size or UNKNOWN
    return DECODER + per_pixel * w * h


def mb(n: float) -> str:
    return f"{n / 1e6:.0f} MB"


def short(why: str) -> bool:
    """Whether a reason is a refusal for memory."""
    return why.startswith(SHORT)


class Budget:
    """What the decoders hold now, against what the box can spare. Thread-safe."""

    def __init__(self, box: Callable[[], dict[str, int | None]] = memory) -> None:
        self._box = box
        self._lock = threading.Lock()
        self.held = 0  # bytes, the decoders running now

    def limit(self) -> int | None:
        """The most the decoders may hold together (bytes); None when the box doesn't
        say how much memory it has (not Linux): no limit then."""
        total = self._box()["total"]
        return int(SHARE * total) if total else None

    def said(self) -> str:
        """The memory in words, for the log: the app's, the box's and the decoders'."""
        box, limit = self._box(), self.limit()
        out = f"the app holds {mb(box['rss'] or 0)}"
        if box["total"]:
            out += f", the box has {mb(box['free'] or 0)} free of {mb(box['total'])}"
        if limit:
            out += f", the decoders hold {mb(self.held)} of the {mb(limit)} they may"
        return out

    def room(self, need: int) -> str | None:
        """Why a decoder holding `need` bytes can't start now; None when it can."""
        with self._lock:
            return self._why(need)

    def _why(self, need: int) -> str | None:
        box = self._box()
        total, free = box["total"], box["free"]
        if not total:
            return None
        if self.held + need > SHARE * total:
            return (
                f"{SHORT}: {mb(need)} wanted, and the cameras' decoders already hold "
                f"{mb(self.held)} of the {mb(SHARE * total)} they may"
            )
        if free is not None and free - need < FLOOR * total:
            return (
                f"{SHORT}: {mb(need)} wanted, and it has {mb(free)} free, "
                f"{mb(FLOOR * total)} of which is kept for everything else"
            )
        return None

    @contextmanager
    def hold(self, need: int) -> Iterator[None]:
        """`need` bytes held for the block; MemoryError, saying why, if they don't fit."""
        with self._lock:
            if why := self._why(need):
                raise MemoryError(why)
            self.held += need
        try:
            yield
        finally:
            with self._lock:
                self.held -= need


# One for the app: the box's memory is the whole process's to share.
BUDGET = Budget()
