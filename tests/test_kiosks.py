import json
import logging
import shutil
import socket
import subprocess
import threading
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from casa_mia.ha import HAError
from casa_mia.modules.kiosks import PAGE_SHIM, PAGE_TOKEN, Kiosks, page_head
from casa_mia.server import make_server

PASSWORD = "sesame"


class FakeKiosk(BaseHTTPRequestHandler):
    """Kiosk Satellite's remote API, as much as the module uses."""

    kiosk_id = "k1"
    name = "Kitchen"
    peers: list = []
    seen: list  # (method, path, authorization)
    imported: list
    profile: dict  # what the kiosk's exports contain
    exports = 0

    def log_message(self, *args):
        pass

    def _send(self, status, body, ctype="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("X-Frame-Options", "SAMEORIGIN")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _authorised(self):
        return self.headers.get("Authorization") == f"Bearer token-{self.kiosk_id}"

    def do_GET(self):
        self.seen.append(("GET", self.path, self.headers.get("Authorization")))
        if self.headers.get("Upgrade") == "websocket":
            self.send_response(101)
            self.send_header("Upgrade", "websocket")
            self.send_header("Connection", "Upgrade")
            self.end_headers()
            self.wfile.write(f"path={self.path}\n".encode())
            self.wfile.write(self.connection.recv(100))  # echo once
            return
        if self.path == "/api/fleet/identity":
            self._send(
                200,
                {
                    "id": self.kiosk_id,
                    "name": self.name,
                    "version": "2026.9.98",
                    "leader": self.kiosk_id == "k1",
                    "follows": None
                    if self.kiosk_id == "k1"
                    else "Kitchen",  # a name, as Kiosk Satellite gives it
                },
            )
        elif self.path == "/api/health":
            self._send(
                200,
                {
                    "name": self.name,
                    "ip": "127.0.0.1",
                    "battery": 51,
                    "link": {"rssi": -46},
                },
            )
        elif self.path in ("/api/settings/export", "/api/config/export"):
            if not self._authorised():
                return self._send(401, {})
            type(self).exports += 1  # exportedAt differs every time, as on a real kiosk
            self._send(
                200, {"exportedAt": f"t{self.exports}", "settings": dict(self.profile)}
            )
        elif self.path == "/":
            self._send(
                200,
                b"<html><head><title>KS</title></head></html>",
                "text/html; charset=utf-8",
            )
        elif self.path.startswith("/static/core.js"):
            self._send(
                200,
                b'fetch("/api/settings");new WebSocket(`ws://${location.host}/api/ws?token=x`)',
                "text/javascript",
            )
        else:
            self._send(404, {})

    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        self.seen.append(("POST", self.path, self.headers.get("Authorization")))
        if self.path == "/api/login":
            if json.loads(body)["password"] != PASSWORD:
                return self._send(401, {})
            self._send(200, {"token": f"token-{self.kiosk_id}"})
        elif self.path in (
            "/api/commands/checkUpdateNow",
            "/api/commands/installUpdate",
            "/api/commands/reload",
            "/api/commands/screenOff",
        ):
            if not self._authorised():
                return self._send(401, {})
            self.imported.append((self.path, None))
            self._send(200, {"ok": True, "data": {"availableVersion": "2026.10.2"}})
        elif self.path == "/api/commands/launchApp":
            if not self._authorised():
                return self._send(401, {})
            self.imported.append((self.path, json.loads(body)))
            self._send(200, {"ok": True})
        elif self.path == "/api/commands/fleet":
            if not self._authorised():
                return self._send(401, {})
            self._send(
                200, {"ok": True, "data": {"enabled": True, "devices": self.peers}}
            )
        elif self.path.startswith(("/api/settings/import", "/api/config/import")):
            if not self._authorised():
                return self._send(401, {})
            self.imported.append((self.path, json.loads(body)))
            self._send(200, {"ok": True})
        else:
            self._send(404, {})

    def do_PATCH(self):
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        self.seen.append(("PATCH", self.path, self.headers.get("Authorization")))
        if self.path != "/api/settings":
            return self._send(404, {})
        if not self._authorised():
            return self._send(401, {})
        self.imported.append((self.path, json.loads(body)))
        self._send(200, {"ok": True})


def kiosk(kiosk_id, name, peers=()):
    handler = type(
        f"Fake{kiosk_id}",
        (FakeKiosk,),
        {
            "kiosk_id": kiosk_id,
            "name": name,
            "peers": list(peers),
            "seen": [],
            "imported": [],
            "profile": {"device.name": name},
            "exports": 0,
        },
    )
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, handler, f"127.0.0.1:{server.server_port}"


class FakeHA:
    def __init__(self, devices):
        self.devices = devices

    def call(self, command):
        assert command == {"type": "config/device_registry/list"}
        if self.devices is None:
            raise HAError("down")
        return [self.devices]


@pytest.fixture
def two(tmp_path):
    """Kiosk 2 is known only to kiosk 1; kiosk 1 only to HA (through ESPHome)."""
    s2, h2, a2 = kiosk("k2", "Hall")
    s1, h1, a1 = kiosk(
        "k1",
        "Kitchen",
        [{"address": "127.0.0.1", "port": s2.server_port, "self": False}],
    )
    ha = FakeHA(
        [
            {"manufacturer": "kiosk_satellite", "configuration_url": f"http://{a1}"},
            {"manufacturer": "Shelly", "configuration_url": "http://10.0.0.9"},
        ]
    )
    k = Kiosks(
        tmp_path / "kiosks.json",
        tmp_path / "backups",
        ha,  # type: ignore[arg-type]
        latest=lambda: "2026.10.2",
    )
    yield k, (h1, a1), (h2, a2)
    for s in (s1, s2):
        s.shutdown()
        s.server_close()


def call(k, method, rest="", body=None, **query):
    status, _, data = k.handle(
        method,
        rest,
        {n: [v] for n, v in query.items()},
        json.dumps(body).encode() if body is not None else b"",
    )
    return status, json.loads(data)


def test_found_through_ha_then_through_each_other_once_logged_in(two, tmp_path):
    k, (h1, a1), (h2, a2) = two
    k.scan()
    assert list(k.kiosks) == ["k1"]
    assert k.health()["need_login"] == 1 and k.health()["behind"] == 1

    assert call(k, "POST", "login", {"password": "wrong"})[1]["results"] == {
        "k1": "refused"
    }
    status, view = call(k, "POST", "login", {"password": PASSWORD})
    assert status == 200 and view["results"] == {"k1": "ok"}
    k.scan()  # now kiosk 1 can be asked who else it has heard
    assert sorted(k.kiosks) == ["k1", "k2"]
    assert k.kiosks["k2"]["source"] == "another kiosk"
    assert k.kiosks["k1"]["leader"] and k.kiosks["k2"]["follows"] == "Kitchen"
    assert call(k, "POST", "login", {"password": PASSWORD})[1]["results"] == {
        "k1": "ok",
        "k2": "ok",
    }

    stored = (tmp_path / "kiosks.json").read_text()
    assert PASSWORD not in stored and "token-k2" in stored
    assert (tmp_path / "kiosks.json").stat().st_mode & 0o077 == 0


def test_offline_and_added_by_address(two, tmp_path):
    k, (h1, a1), (h2, a2) = two
    k.ha = FakeHA(None)  # type: ignore[assignment]
    k.scan()
    assert k.kiosks == {} and k.ha_error
    assert call(k, "POST", "addresses", {"address": "127.0.0.1:1"})[0] == 400
    status, view = call(k, "POST", "addresses", {"address": f"http://{a2}"})
    assert status == 200 and [r["name"] for r in view["kiosks"]] == ["Hall"]
    again = Kiosks(tmp_path / "kiosks.json", tmp_path / "backups")
    assert again.addresses == [a2] and again.kiosks["k2"]["online"] is False


def test_backups_keep_only_material_changes_and_restore(two, monkeypatch):
    k, (h1, a1), _ = two
    _use_clock(monkeypatch)
    k.scan()
    assert k.backup("k1") == {"error": "Not logged in to that kiosk."}
    k.login(PASSWORD)

    assert k.backup("k1") == {"saved": True, "changes": []}  # the first
    assert k.backup("k1") == {"saved": False, "changes": []}  # only exportedAt moved
    h1.profile["screen.brightness"] = 80
    assert k.backup("k1") == {"saved": True, "changes": ["settings/screen.brightness"]}
    status, listed = call(k, "GET", "k1/backups")
    assert status == 200 and [b["kind"] for b in listed["backups"]] == [
        "config",
        "config",
    ]
    assert listed["backups"][0]["changes"] == ["settings/screen.brightness"]
    assert listed["backups"][1]["changes"] is None  # nothing older to compare with
    assert k.view()["kiosks"][0]["backups"] == 2

    oldest = listed["backups"][1]["name"]
    status, data = k.handle("GET", f"k1/backups/{oldest}", {}, b"")[0::2]
    assert status == 200 and json.loads(data)["settings"] == {"device.name": "Kitchen"}
    status, _ = call(k, "POST", f"k1/backups/{oldest}")
    assert status == 200
    assert h1.imported[-1] == (
        "/api/config/import?adoptIdentity=0&importLocalStorage=1",
        json.loads(data),
    )
    assert call(k, "POST", "k1/backups/../kiosks.json")[0] == 404


def test_keep_prunes_and_settings_are_checked(two, monkeypatch):
    k, (h1, _), _ = two
    k.scan()
    k.login(PASSWORD)
    _use_clock(monkeypatch)
    for n in range(4):
        h1.profile["n"] = n
        k.backup("k1")
    assert len(k.backups("k1")) == 3  # the default keeps 3
    assert (
        call(k, "PUT", "backup", {"kind": "config", "keep": 7, "every_hours": 24})[0]
        == 400
    )
    assert (
        call(k, "PUT", "backup", {"kind": "secrets", "keep": 2, "every_hours": 24})[0]
        == 400
    )
    status, view = call(
        k, "PUT", "backup", {"kind": "settings", "keep": 1, "every_hours": 6}
    )
    assert status == 200 and view["backup"] == {
        "kind": "settings",
        "keep": 1,
        "every_hours": 6,
    }
    assert len(k.backups("k1")) == 1


def test_due_backs_up_once_per_interval(two):
    k, (h1, _), _ = two
    k.scan()
    k.login(PASSWORD)
    k._due()
    k._due()  # checked a moment ago: not due
    assert h1.exports == 1
    k.checked["k1"] = "2000-01-01T00:00:00+00:00"
    k._due()
    assert h1.exports == 2


def _use_clock(monkeypatch):
    """One _Clock for every part of the kiosks package that reads the time."""
    clock = _Clock()
    for part in ("backups", "common"):
        monkeypatch.setattr(f"casa_mia.modules.kiosks.{part}.datetime", clock)


class _Clock:
    """datetime with now() a second later on each call, so backups get distinct names."""

    def __init__(self):
        from datetime import datetime

        self._real, self._t = datetime, datetime(2026, 10, 2, 12, 0, 0)

    def now(self, tz=None):
        from datetime import timedelta

        self._t += timedelta(seconds=1)
        return self._t.replace(tzinfo=tz)

    def __getattr__(self, name):
        return getattr(self._real, name)


@pytest.fixture
def proxied(two, serve):
    k, (h1, a1), _ = two
    k.scan()
    k.login(PASSWORD)
    base = serve(make_server(0, admin_from=None, proxies={"/kiosk/": k.proxy}))
    return base.removeprefix("http://"), h1


def test_proxy_logs_in_for_the_page_and_leaves_its_scripts_alone(proxied):
    base, h1 = proxied
    req = urllib.request.Request(
        f"http://{base}/kiosk/k1/", headers={"Authorization": "Bearer from-browser"}
    )
    with urllib.request.urlopen(req) as r:
        page = r.read().decode()
        assert r.headers.get("X-Frame-Options") is None
    assert f'localStorage.setItem("ks_token","{PAGE_TOKEN}")' in page
    assert page.index(PAGE_SHIM) < page.index("<title>")
    assert h1.seen[-1] == ("GET", "/", "Bearer token-k1")
    with urllib.request.urlopen(f"http://{base}/kiosk/k1/static/core.js?v=1") as r:
        # their scripts test and slice "/api/..." strings, so they pass through as they are
        assert b'fetch("/api/settings")' in r.read()


def test_a_command_through_the_proxy_is_logged_as_an_action(proxied, caplog):
    # Remote control's Android Settings: the page posts Kiosk Satellite's launchApp.
    base, h1 = proxied
    req = urllib.request.Request(
        f"http://{base}/kiosk/k1/api/commands/launchApp",
        data=json.dumps({"package": "com.android.settings"}).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with caplog.at_level(logging.INFO), urllib.request.urlopen(req) as r:
        assert json.loads(r.read()) == {"ok": True}
    assert h1.imported[-1] == (
        "/api/commands/launchApp",
        {"package": "com.android.settings"},
    )
    assert "kiosk Kitchen: POST /api/commands/launchApp -> 200" in caplog.text


def test_proxy_unknown_kiosk_is_404(proxied):
    base, _ = proxied
    with pytest.raises(urllib.error.HTTPError) as err:
        urllib.request.urlopen(f"http://{base}/kiosk/nope/")
    assert err.value.code == 404


def test_websocket_is_tunnelled_with_the_apps_token(proxied):
    base, h1 = proxied
    host, port = base.split(":")
    with socket.create_connection((host, int(port))) as s:
        s.sendall(
            f"GET /kiosk/k1/api/ws?token={PAGE_TOKEN} HTTP/1.1\r\nHost: {base}\r\n"
            "Upgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: x\r\n"
            "Sec-WebSocket-Version: 13\r\n\r\n".encode()
        )
        s.settimeout(5)
        got = b""
        while b"path=" not in got or not got.endswith(b"\n"):
            got += s.recv(1000)
        assert b"101" in got.split(b"\r\n")[0]
        assert b"path=/api/ws?token=token-k1\n" in got
        s.sendall(b"hello")
        echoed = b""
        while not echoed.endswith(b"hello"):
            echoed += s.recv(100)


def test_log_out_forgets_only_the_apps_login(two):
    k, _, _ = two
    k.scan()
    k.login(PASSWORD)
    status, view = call(k, "DELETE", "k1/login")
    assert status == 200 and view["kiosks"][0]["logged_in"] is False
    assert "k1" in k.kiosks and "k1" not in k.tokens
    assert call(k, "DELETE", "k1/login")[0] == 404


def test_update_asks_the_kiosk_to_check_then_install(two):
    k, (h1, _), _ = two
    k.scan()
    assert call(k, "POST", "k1/update")[0] == 409  # not logged in
    k.login(PASSWORD)
    status, result = call(k, "POST", "k1/update")
    assert status == 200 and result == {"started": True, "version": "2026.10.2"}
    assert [path for path, _ in h1.imported] == [
        "/api/commands/checkUpdateNow",
        "/api/commands/installUpdate",
    ]


def test_check_now_backs_up_every_logged_in_kiosk(two):
    k, _, _ = two
    k.scan()
    assert call(k, "POST", "backup/check")[1]["check"]["checked"] == 0  # none logged in
    k.login(PASSWORD)
    status, view = call(k, "POST", "backup/check")
    first = view["check"]
    assert status == 200 and first["checked"] >= 1
    assert first["saved"] == first["checked"] and first["failed"] == 0
    again = call(k, "POST", "backup/check")[1]["check"]  # nothing changed: none kept
    assert again == {**first, "saved": 0}


def test_a_leader_is_pointed_at_the_firmware_server(two):
    k, (h1, _), _ = two
    k.scan()
    k.login(PASSWORD)
    assert call(k, "POST", "k1/firmware-server")[0] == 409  # the server is off
    k.firmware_url = lambda: "http://10.0.0.2:8000"
    assert call(k, "GET", "")[1]["firmware_url"] == "http://10.0.0.2:8000"
    status, result = call(k, "POST", "k1/firmware-server")
    assert status == 200 and result == {"url": "http://10.0.0.2:8000"}
    assert h1.imported[-1] == (
        "/api/settings",
        {"update.source": "custom", "update.source_url": "http://10.0.0.2:8000"},
    )
    assert call(k, "POST", "k2/firmware-server")[0] == 409  # a follower


NODE_CHECK = """
const seen = [];
globalThis.location = { pathname: "/api/hassio_ingress/TOK/kiosk/K/" };
globalThis.window = globalThis;
globalThis.fetch = (u) => seen.push(u);
globalThis.XMLHttpRequest = class { open(m, u) { seen.push(u); } };
globalThis.WebSocket = class { constructor(u) { this.url = u; seen.push(u); } };
eval(SHIM);
fetch("/api/settings"); fetch("api/setup/status");
new XMLHttpRequest().open("POST", "/api/update/upload");
new WebSocket(new WebSocket("wss://ha/api/ws?token=x").url);  // reconnects with its url
console.log(JSON.stringify(seen));
"""


@pytest.mark.skipif(not shutil.which("node"), reason="needs node")
def test_page_script_prefixes_api_calls_once_under_ingress():
    script = PAGE_SHIM.removeprefix("<script>").removesuffix("</script>")
    out = subprocess.run(
        ["node", "-e", NODE_CHECK.replace("SHIM", json.dumps(script))],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    base = "/api/hassio_ingress/TOK/kiosk/K/"
    assert json.loads(out) == [
        f"{base}api/settings",
        "api/setup/status",
        f"{base}api/update/upload",
        f"wss://ha{base}api/ws?token=x",
        f"wss://ha{base}api/ws?token=x",
    ]


def test_page_head_adds_the_shim_only_for_kiosks_older_than_subpath_support():
    for old in ("2026.9.98", "2026.10.7", None, "dev"):
        assert PAGE_SHIM in page_head(True, old).decode()
    for new in ("2026.10.8", "2026.10.9", "2026.11.1", "2027.1.1-b2"):
        head = page_head(True, new).decode()
        assert PAGE_SHIM not in head
        assert f'localStorage.setItem("ks_token","{PAGE_TOKEN}")' in head
        assert '"ks_token:"+location.pathname' in head
    assert page_head(False, "2026.10.8") == b""


@pytest.mark.skipif(not shutil.which("node"), reason="needs node")
def test_page_head_runs_and_sets_both_tokens():
    # Run as the page would: a syntax error stops the whole script, and the page then
    # shows its login (2026.10.3-b80 and before, from Kiosk Satellite 2026.10.8).
    script = page_head(True, "2026.10.13").decode()
    script = script.removeprefix("<script>").removesuffix("</script>")
    page = (
        "const s={};globalThis.localStorage={setItem:(k,v)=>s[k]=v};"
        'globalThis.location={pathname:"/api/hassio_ingress/x/kiosk/k1/"};'
        f"{script};console.log(JSON.stringify(s))"
    )
    out = subprocess.run(["node", "-e", page], capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    assert json.loads(out.stdout) == {
        "ks_token": PAGE_TOKEN,
        "ks_token:/api/hassio_ingress/x/kiosk/k1/": PAGE_TOKEN,
    }


def reloads(handler) -> int:
    """How many times the kiosk was asked to reload, once the reloads sent have ended."""
    for t in [t for t in threading.enumerate() if t.name == "kiosks-reload"]:
        t.join(5)
    return handler.imported.count(("/api/commands/reload", None))


def test_reload_asks_each_logged_in_kiosk_or_those_named(two):
    k, (h1, _), (h2, _) = two
    k.scan()
    k.login(PASSWORD)
    k.reload("test")
    assert reloads(h1) == 1
    assert reloads(h2) == 0  # not logged in to it
    k.reload("test", {"k2"})
    assert reloads(h1) == 1


def test_tablets_reload_when_home_assistant_is_back_or_serves_new_cards(two):
    k, (h1, _), _ = two
    now = [1000.0]
    k.clock = lambda: now[0]
    k.scan()
    k.login(PASSWORD)
    assert not k.ha_serving()

    k.ha_heard("2026.12.1")  # first heard since this start: a power cut restarts both
    assert reloads(h1) == 1 and k.ha_serving()
    now[0] += 30
    k.ha_heard("2026.12.1")  # an ordinary check-in
    assert reloads(h1) == 1
    now[0] += 30
    k.ha_heard("2026.12.2")  # restarted after an update, within a check-in
    assert reloads(h1) == 2

    now[0] += 91  # three check-ins missed: Home Assistant was down
    assert not k.ha_serving()
    k.ha_heard("2026.12.2")
    assert reloads(h1) == 3


def test_scan_names_the_kiosks_back_online(two):
    k, _, _ = two
    assert k.scan() == {"k1"}  # found (at a start, every stored one is offline)
    assert k.scan() == set()  # still answering
    k.login(PASSWORD)
    assert k.scan() == {"k2"}  # found through kiosk 1 once logged in
    k.kiosks["k1"]["online"] = False  # it missed a check (the network went)
    assert k.scan() == {"k1"}


def test_run_everywhere_sends_a_quick_control_to_each_kiosk_in_turn(two):
    k, (h1, _), (h2, _) = two
    k.scan()
    k.login(PASSWORD)
    # only the Quick controls: nothing else reaches the kiosks
    assert call(k, "POST", "everywhere", {"command": "installUpdate"})[0] == 400
    status, view = call(k, "POST", "everywhere", {"command": "screenOff"})
    assert status == 202 and view["everywhere"]["command"] == "screenOff"
    for t in [t for t in threading.enumerate() if t.name == "kiosks-everywhere"]:
        t.join(5)
    assert h1.imported == [("/api/commands/screenOff", None)]
    assert h2.imported == []  # not logged in to it
    run = call(k, "GET")[1]["everywhere"]
    assert run["running"] is False and run["total"] == 1
    assert run["results"] == [{"name": "Kitchen", "ok": True, "error": None}]


def test_kiosks_are_named_by_their_addresses(tmp_path):
    from casa_mia.modules.kiosks.store import Store

    store = Store(tmp_path / "kiosks.json", tmp_path / "backups")
    store.kiosks = {
        "a": {
            "id": "a",
            "name": "Barn",
            "ip": "192.0.2.5",
            "address": "barn.local:2323",
        },
        "b": {"id": "b", "name": "Annex", "address": "192.0.2.6:2323"},
        "c": {"id": "c", "ip": "192.0.2.7"},  # no name yet: nothing to say
    }
    assert store.names() == {
        "192.0.2.5": "Barn",
        "barn.local": "Barn",
        "192.0.2.6": "Annex",
    }
