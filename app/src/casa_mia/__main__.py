"""Entry point: `python -m casa_mia`."""

from __future__ import annotations

import json
import logging
import os
import threading
from datetime import date
from pathlib import Path
from typing import Any

from . import app_version, header, settings, swap
from .components import INSTALLED_EVENT, ask_for_restart, install_bundled
from .ha import HA
from .log import configure_logging
from .modules.auto_dashboards import AutoDashboards
from .modules.cameras import Cameras
from .modules.commander import Commander
from .modules.compositor import (
    Clips,
    Compositor,
    Gatherer,
    admin_api,
    control,
    picture,
)
from .modules.fona import EVENT as FONA_EVENT
from .modules.fona import Fona
from .modules.gitproxy import GitProxy
from .modules.guest_login import (
    EVENT,
    GuestAPI,
    GuestLogin,
    fire_event,
    load_store,
    remember,
    runtime,
    supervisor_ha_port,
    supervisor_lan_ip,
    supervisor_mdns_name,
)
from .modules.kiosk_mode import KioskMode
from .modules.kiosks import Kiosks
from .modules.people import CHANGED_EVENT as PEOPLE_CHANGED
from .modules.people import People
from .server import PORT, integration_url, make_server
from .swap.api import SwapApi

# HA writes the app's options here; absent on the Mac, so defaults apply.
OPTIONS = Path("/data/options.json")
# The app's config folder (map addon_config): the module stores, backed up with the app.
CONFIG = Path("/config")
# Guest login's config store (logins, endpoints), edited on the admin page.
GUEST_STORE = CONFIG / "guest-login.json"
# The firmware server's settings (how many older releases to keep), set on the admin page.
GITPROXY_STORE = CONFIG / "gitproxy.json"
# Who may call or text the gate line (FONA), edited on the admin page.
PEOPLE_STORE = CONFIG / "people.json"
# The Kiosk Satellites: addresses added on the admin page and the app's login tokens.
KIOSKS_STORE = CONFIG / "kiosks.json"
# Sensor Watch's records as the app kept them until 2026.11.3. Sensor Watch runs in Home
# Assistant now and takes this file once (sensor_watch_export); never written or deleted.
SENSOR_WATCH_STORE = CONFIG / "sensor-watch.json"
# HA's media folder (map media): where QR codes are saved for dashboards to show.
MEDIA = Path("/media")


def banner(text: str) -> list[str]:
    """A box around the start line, so each restart stands out in the log."""
    rule = "━" * (len(text) + 4)
    return [f"┏{rule}┓", f"┃  {text}  ┃", f"┗{rule}┛"]


def sensor_watch_export(store: Path) -> dict[str, Any]:
    """What is in Sensor Watch's old file ({} if the app never kept one). A file that
    can't be read raises: the integration is refused, and says so in a Repair."""
    try:
        return json.loads(store.read_text())
    except FileNotFoundError:
        return {}


def main() -> int:
    options = json.loads(OPTIONS.read_text()) if OPTIONS.exists() else {}
    configure_logging(options.get("log_level", "info"))
    log = logging.getLogger("casa_mia")
    for line in banner(f"Casa Mia app {app_version()} starting"):
        log.info("%s", line)
    token = os.environ.get("SUPERVISOR_TOKEN", "")
    installed = install_bundled()
    ask_for_restart(installed, token)
    # Told to Home Assistant, for a component that needs no Casa Mia integration to hear
    # that its files changed under it (Sensor Watch: its restart Repair).
    changed = {r.domain: r.version for r in installed if r.changed}
    if changed:
        fire_event(token, INSTALLED_EVENT, {"components": changed})
    modules = {}
    actions = {}
    post_handlers = {}
    api = {}
    reads = {}  # GET paths the integration fetches beside /health
    lan_ip = remember(lambda: supervisor_lan_ip(token))
    header.FOLDER = CONFIG
    header.HOUSE = options.get("house_name") or header.HOUSE
    log.info("house name: %s", header.HOUSE)
    api["/api/header/"] = header.handle  # the house photo, set on the home page
    settings.FOLDER = CONFIG
    settings.DEVELOPER = options.get("developer_mode", False)
    log.info("developer mode: %s", "on" if settings.DEVELOPER else "off")
    # The screenshot swap: its rules, edited on the Swap page; the integration fetches
    # them when /health's stamp moves.
    swap.PATH = CONFIG / "swap.json"
    swap.adopt()
    reads["/swap"] = lambda _query: swap.for_integration()
    api["/api/settings/"] = (
        settings.handle
    )  # settings with no other home (home page cog)
    # Under s6 SUPERVISOR_TOKEN reaches us only via run.sh (with-contenv).
    # CM_HA_URL/CM_HA_TOKEN point a dev run at a real HA instead of the Supervisor proxy.
    direct = os.environ.get("CM_HA_URL")
    ha_url = direct or "http://supervisor/core"
    ha_token = os.environ.get("CM_HA_TOKEN", "") if direct else token
    ws_path = "/api/websocket" if direct else "/websocket"
    ha = HA(ha_url.replace("http", "ws", 1) + ws_path, ha_token)
    api["/api/swap/"] = SwapApi(ha).handle  # the Swap page (developer mode)
    # Always on: it is only a list, and FONA (and later guest login) look people up in it.
    # A change to the list is announced at once (on a thread: a save never waits on Home
    # Assistant), so Dash-Bored's household feed asks again.
    people = People(
        PEOPLE_STORE,
        ha,
        on_change=lambda: threading.Thread(
            target=fire_event, args=(token, PEOPLE_CHANGED, {}), daemon=True
        ).start(),
    )
    modules["people"] = people.health
    api["/api/people/"] = people.handle
    # The integration's check_plate service: may this car open the gates?
    reads["/people/plate"] = lambda query: people.check_plate(
        (query.get("plate") or [""])[0]
    )
    # The integration's people service. It sends HA's own date, so a birthday comes at
    # midnight where the house is, not where the app's clock thinks it is.
    reads["/people/about"] = lambda query: people.about(
        (query.get("person") or [None])[0],
        date.fromisoformat((query.get("today") or [""])[0] or date.today().isoformat()),
    )
    # Always on: an editor for kiosk-mode's settings in the dashboards (nothing runs).
    kiosk_mode = KioskMode(ha)
    kiosk_mode.start()
    modules["kiosk_mode"] = kiosk_mode.health
    api["/api/kiosk-mode/"] = kiosk_mode.handle
    # These run in the integration; the app only says whether each is switched on.
    for module in ("alarm", "intercom", "protect_talkback"):
        on = options.get(f"{module}_enabled", False)
        log.info(
            "%s: switched %s (it runs in the integration)",
            module,
            "on" if on else "off",
        )
        state = {"state": "running" if on else "disabled"}
        modules[module] = lambda state=state: state
    # Sensor Watch's records as the app kept them until 2026.11.3, for the Casa Mia
    # integration to hand to Sensor Watch's own, once.
    reads["/sensor-watch/export"] = lambda _query: sensor_watch_export(
        SENSOR_WATCH_STORE
    )
    if options.get("fona_enabled", False):
        fona = Fona(
            people.check,
            lambda event: fire_event(token, FONA_EVENT, event),
            on_change=lambda: fire_event(token, settings.CHANGED_EVENT, {"fona": True}),
        )
        fona.start()
        modules["fona"] = fona.health
        post_handlers["/fona/"] = fona.control
    else:
        modules["fona"] = lambda: {"state": "disabled"}
    if options.get("guest_login_enabled", False):
        store = load_store(GUEST_STORE)
        mdns = remember(lambda: supervisor_mdns_name(token))
        guest = GuestLogin(
            *runtime(store)[:3],
            state_path=OPTIONS.parent / "guest_login_state.json",
            ha_port=lambda: supervisor_ha_port(token),
            ha_hosts=lambda: [h for h in (lan_ip(), mdns()) if h],
            # The new count and time ride on the event, so the integration's sensors
            # change the moment a visitor signs in, not at its next poll.
            on_login=lambda ep, ip: fire_event(
                token,
                EVENT,
                {
                    "endpoint": ep.id,
                    "label": ep.label,
                    "ip": ip,
                    "logins": ep.logins,
                    "last_login": ep.last_login,
                },
            ),
        )
        guest.welcome, guest.house_info, guest.goodbye, guest.photo = runtime(store)[3:]
        guest.on_change = lambda ep: fire_event(
            token, settings.CHANGED_EVENT, {"endpoint": ep.id, "enabled": ep.enabled}
        )
        guest.start()
        modules["guest_login"] = guest.health
        post_handlers["/guest-login/"] = guest.control
        guest_api = GuestAPI(
            guest,
            GUEST_STORE,
            store,
            ha,
            MEDIA,
            lan_host=lan_ip,
            mdns_name=mdns,
        )
        api["/api/guest/"] = guest_api.handle
        reads["/guest-login/qr"] = guest_api.for_card  # the QR code card's codes
    else:
        modules["guest_login"] = lambda: {"state": "disabled"}
    gitproxy = None
    if options.get("gitproxy_enabled", False):
        gitproxy = GitProxy(
            OPTIONS.parent / "firmware", settings_path=GITPROXY_STORE, lan_host=lan_ip
        )
        gitproxy.start()
        modules["gitproxy"] = gitproxy.health
        actions["/gitproxy/check"] = gitproxy.mirror
        api["/api/gitproxy/"] = gitproxy.handle
    else:
        modules["gitproxy"] = lambda: {"state": "disabled"}
    proxies = {}
    helpers: set[str] = set()  # the integration's dashboard helpers (from /health)
    http: Any = None  # the admin and integration server, made last

    def helpers_known() -> set[str] | None:
        """The integration's helpers, or None until it has said since this start."""
        return helpers if http is not None and http.helpers_heard else None

    # The options keep their first keys (renaming one would reset it): Camera Commander is
    # compositor_enabled, Auto Dashboards camera_dashboard_enabled. Cameras and the
    # commanders are on with either; their pictures need Camera Commander.
    commander_on = options.get("compositor_enabled", False)
    dashboards_on = options.get("camera_dashboard_enabled", False)
    cameras_on = commander_on or dashboards_on
    compositor = None
    dashboards: AutoDashboards | None = None
    kiosks: Kiosks | None = None  # made below; the compositor names its viewers by it
    # The cameras' pictures.
    gather = Gatherer(
        ha_url,
        ha_token,
        ws_path,
        sizes_path=CONFIG / "camera_sizes.json",  # each channel's size, kept
        pace_path=CONFIG / "compositor_pace.json",  # its paces, as set on its page
    )
    if commander_on:
        compositor = Compositor(
            CONFIG,
            ha_url,
            ha_token,
            ws_path=ws_path,
            gatherer=gather,
            needs="a commander with cameras, on the Camera Commander page",
        )
    if cameras_on:
        # The cameras, the source the commanders and the dashboards read.
        cams = Cameras(CONFIG, ha, still=compositor.still if compositor else None)
        cams.start()
        modules["cameras"] = cams.health
        api["/api/cameras/"] = cams.handle
        # The commanders, saved straight to the live compositor.
        commander = Commander(
            CONFIG,
            ha,
            cams,
            lan_ip,
            live=compositor,
            state_path=OPTIONS.parent / "camera_dashboard_state.json",
            dashboard=lambda: dashboards.store["dashboard"] if dashboards else None,
        )
        if dashboards_on:
            dashboards = AutoDashboards(
                CONFIG,
                ha,
                lan_ip,
                live=compositor,
                helpers=helpers_known,
                cameras=cams,
                commander=commander,
            )
        commander.start()
        modules["commander"] = commander.health
        api["/api/commander/"] = commander.handle
        # The integration's choices of main camera and motion (the old paths for an
        # integration from before Camera Commander had its own page).
        post_handlers["/commander/"] = commander.control
        post_handlers["/camera-dashboard/"] = commander.control
    else:
        modules["cameras"] = lambda: {"state": "disabled"}
        modules["commander"] = lambda: {"state": "disabled"}
    if dashboards:
        dashboards.start()
        modules["auto_dashboards"] = dashboards.health
        api["/api/auto-dashboards/"] = dashboards.handle
    else:
        modules["auto_dashboards"] = lambda: {"state": "disabled"}
    if compositor:
        compositor.start()
        modules["compositor"] = compositor.health
        # The size test pages' address: the compositor host set on the Camera Commander
        # page, else this box's LAN address.
        mine = commander
        api["/api/compositor/"] = admin_api(
            compositor,
            None,
            lambda: (mine and mine.store["compositor_host"]) or lan_ip(),
            # Working together: a viewer that is a wall tablet is shown by its name.
            names=lambda: kiosks.names() if kiosks else {},
        )
        post_handlers["/compositor/"] = control(compositor, None)  # its buttons
        reads["/compositor/picture"] = picture(compositor)  # the casa_mia service's
        # A recording made smaller for a screen that can't play it (the clips dialog),
        # kept in cache/, which the app's backups leave out; the compositor sends it.
        live = compositor
        compositor.clips = Clips(
            CONFIG / "cache" / "clips", ha_url, ha_token, lambda: live.port
        )
        reads["/compositor/clip"] = compositor.clips.copy
    else:
        modules["compositor"] = lambda: {"state": "disabled"}
    on_cards: list = []  # told when HA serves new cards (server.make_server)
    if options.get("kiosks_enabled", False):
        firmware = gitproxy.health if gitproxy else dict
        kiosks = Kiosks(
            KIOSKS_STORE,
            OPTIONS.parent
            / "kiosks",  # their exports: in /data, so in the app's backups
            ha,
            latest=lambda: firmware().get("latest"),
            seeds=lambda: [ip for ip in [firmware().get("last_tablet")] if ip],
            firmware_url=gitproxy.tablet_url if gitproxy else lambda: None,
        )
        kiosks.start()
        modules["kiosks"] = kiosks.health
        api["/api/kiosks/"] = kiosks.handle
        proxies["/kiosk/"] = kiosks.proxy  # each kiosk's admin page, through ingress
        # Working together: when HA serves new cards, the tablets reload to run them.
        on_cards.append(
            lambda v: kiosks.reload_all(f"Home Assistant now serves the cards {v}")
        )
    else:
        modules["kiosks"] = lambda: {"state": "disabled"}

    def is_off(health) -> bool:
        try:
            return health().get("state") == "disabled"
        except Exception:  # a log line must never stop the app
            return False

    states = {name: is_off(health) for name, health in modules.items()}
    log.info(
        "features on: %s; off: %s",
        ", ".join(n for n, off in states.items() if not off) or "none",
        ", ".join(n for n, off in states.items() if off) or "none",
    )
    log.info("serving /health on :%d", PORT)
    log.info(
        "Casa Mia integration URL (Settings > Devices & services > Casa Mia): %s",
        integration_url(),
    )
    try:
        http = make_server(
            modules=modules,
            actions=actions,
            post_handlers=post_handlers,
            api=api,
            proxies=proxies,
            helpers=helpers,
            on_cards=on_cards,
            reads=reads,
            on_admin_change=(
                (lambda: fire_event(token, settings.CHANGED_EVENT, {"admin": True}))
                if token
                else None
            ),
        )
        if token:
            # Started (an update, say): have the integration ask now, so pages showing
            # this app's pictures hear of the restart in a second or two and start
            # afresh (the commander card's `run`), rather than at its next poll.
            threading.Timer(
                2.0, fire_event, (token, settings.CHANGED_EVENT, {"started": True})
            ).start()
        http.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
