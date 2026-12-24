"""A feed to the pages: everything held when a page subscribes, then each item as it
comes. Each message says whether it is the `whole` of what is held, so that a page which
subscribes again after a break starts from it, and keeps nothing that ended while it was
away (RULE FIVE: its copy is a lease). A page can't listen to an integration's bus events itself (Home Assistant lets
only an admin, and a wall tablet's login isn't one), and an event is a moment that a
page opened afterwards has missed."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from typing import Any

from homeassistant.components import websocket_api
from homeassistant.core import callback

Send = Callable[[dict[str, Any]], None]


@callback
def follow(
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
    feeds: list[Send],
    held: Iterable[dict[str, Any]],
    shape: Callable[[dict[str, Any]], dict[str, Any]] = lambda item: item,
) -> None:
    """Subscribe the connection: `held` now, as the whole, then whatever is given to each
    of `feeds`, each item as `shape` makes it for this connection."""

    @callback
    def tell(items: Iterable[dict[str, Any]], whole: bool) -> None:
        told = {"whole": whole, "items": [shape(item) for item in items]}
        connection.send_message(websocket_api.event_message(msg["id"], told))

    @callback
    def send(item: dict[str, Any]) -> None:
        tell([item], False)

    feeds.append(send)
    connection.subscriptions[msg["id"]] = lambda: feeds.remove(send)
    connection.send_result(msg["id"])
    tell(held, True)
