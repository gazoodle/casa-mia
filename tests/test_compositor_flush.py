"""A flush (the Camera compositor page's Flush, the integration's button) empties the
compositor's pictures, to be drawn afresh. A draw already under way when it came, from
the cache as it was before, must not put its picture back after it: the tests of
release 2026.11.16 found a picture there just after a flush, on GitHub's runner."""

import asyncio
import threading

from casa_mia.modules.compositor import common
from conftest import set_compositor
from test_compositor import compositor  # noqa: F401  (a fixture)


def test_a_draw_under_way_during_a_flush_doesnt_keep_its_picture(
    compositor,  # noqa: F811
    monkeypatch,
):
    # One drawing of the commander, told from the generator's own by being a copy,
    # held in its worker thread. It holds the drawing lock, so no other draw comes
    # between it and the flush.
    ours = dict(compositor.cfg.commanders[0])
    drawing, go = threading.Event(), threading.Event()
    measured = common.measured

    def held(fn, *args):
        if args and args[0] is ours:
            drawing.set()
            go.wait(5)
        return measured(fn, *args)

    set_compositor(monkeypatch, "measured", held)

    async def drawn():
        await compositor._draw(ours)
        # Read at once, before the generator's next turn can draw it afresh.
        return compositor._pictures.get(common.key_of(ours))

    asked = asyncio.run_coroutine_threadsafe(drawn(), compositor._loop)
    assert drawing.wait(5)
    compositor.flush()
    go.set()
    assert asked.result(5) is None
