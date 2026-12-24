"""Casa Mia: the integration for the Casa Mia app."""

from __future__ import annotations

import logging
from collections.abc import Callable
from pathlib import Path
from typing import Any

import aiohttp
import voluptuous as vol
from homeassistant.components import frontend, websocket_api
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import (
    Event,
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
    callback,
)
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.util import dt as dt_util

from . import layout_resource, sensor_watch, topology, velux_startup
from .children import device_of, discover_children, reload_children
from .const import CARDS_JS, DOMAIN, FONA_EVENT, SCRIPTS_URL, SETTINGS_EVENT
from .coordinator import (
    CasaMiaCoordinator,
    async_post,
    helpers_on,
    running_coordinator,
)
from .restart_notice import manifest_version
from .sensor import MODULE_DEVICES, device_id, device_name, modules_off
from .swap_rules import swap_of

_LOGGER = logging.getLogger(__name__)

# The integration's layer of the FONA PING trace (see the app's modules/fona.py).
PING, PONG = "PING", "PONG from Integration"
SEND_SMS_SCHEMA = vol.Schema(
    {
        vol.Required("number"): cv.string,
        vol.Required("message"): vol.All(cv.string, vol.Length(min=1, max=160)),
    }
)
CHECK_PLATE_SCHEMA = vol.Schema({vol.Required("plate"): cv.string})
PEOPLE_SCHEMA = vol.Schema({vol.Optional("person"): cv.entity_domain("person")})
SERVICES = ("send_sms", "check_plate", "people", "camera_picture")
CAMERA_PICTURE_SCHEMA = vol.Schema(
    {
        vol.Required("entity_id"): cv.entity_id,
        vol.Optional("fresh", default=5): vol.All(vol.Coerce(float), vol.Range(0, 60)),
    }
)

PLATFORMS = [
    Platform.ALARM_CONTROL_PANEL,
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.EVENT,
    Platform.NUMBER,
    Platform.SENSOR,
    Platform.SWITCH,
]


# The version this code was loaded with, read once, at import: a reload of the entry runs
# setup again with this same code, so reading the manifest then would take the newer
# version the app may since have installed as loaded, and drop its restart Repair.
LOADED_VERSION = manifest_version()
# Set up from config entries only; local features can start at domain setup.
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, _config: dict[str, Any]) -> bool:
    """What belongs to Home Assistant and not the app, so is there while the app is
    down: the entry's set-up fails then (its first refresh asks the app)."""
    await velux_startup.async_install(hass)
    await topology.set_up(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    loaded_version = LOADED_VERSION
    coordinator = CasaMiaCoordinator(hass, entry, loaded_version)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    # Register the parent devices first, so child devices can name them in via_device.
    registry = dr.async_get(hass)
    app = (DOMAIN, entry.entry_id)
    app_device = registry.async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={app},
        name="Casa Mia app",
        manufacturer="Casa Mia",
    )
    # A module switched off in the app has no device (removing it removes its entities);
    # switching one on or off reloads, so its device comes or goes at once.
    off = modules_off(coordinator)
    house = coordinator.data.get("house")
    helpers = helpers_on(coordinator.data)
    for module in MODULE_DEVICES:
        name = device_name(coordinator, module)
        identifiers = {device_id(entry, module)}
        if module not in off:
            registry.async_get_or_create(
                config_entry_id=entry.entry_id,
                identifiers=identifiers,
                name=name,
                manufacturer="Casa Mia",
                via_device_id=app_device.id,
            )
        elif device := device_of(registry, device_id(entry, module), entry.entry_id):
            _LOGGER.info("%s is switched off in the app: removing its device", name)
            registry.async_remove_device(device.id)
    # The screenshot swap's rules, now and whenever /health's stamp moves.
    swap = swap_of(hass)
    await swap.follow(coordinator)
    entry.async_on_unload(
        coordinator.async_add_listener(
            lambda: hass.async_create_task(swap.follow(coordinator))
        )
    )
    # Sensor Watch was part of this integration to 2026.11.3-b1: a user who had it on is
    # handed over to its own, before the platforms (its entities change hands while
    # not loaded).
    await sensor_watch.hand_over(hass, entry, coordinator.url)
    sensor_watch.old_services(hass, entry)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    await _load_scripts(hass, entry, loaded_version, helpers)
    await layout_resource.watch(hass, entry)

    @callback
    def reload_on_switch() -> None:
        if modules_off(coordinator) != off:
            _LOGGER.info("a module was switched on or off in the app: reloading")
            hass.config_entries.async_schedule_reload(entry.entry_id)
        elif coordinator.data.get("house") != house:
            _LOGGER.info("the app's house name changed: reloading to rename devices")
            hass.config_entries.async_schedule_reload(entry.entry_id)
        elif helpers_on(coordinator.data) != helpers:
            _LOGGER.info("dashboard helpers changed in the app: reloading to load them")
            hass.config_entries.async_schedule_reload(entry.entry_id)

    entry.async_on_unload(coordinator.async_add_listener(reload_on_switch))
    # Guest Login and Camera Commander: onto this coordinator, and offered under
    # Discovered while their module is on.
    reload_children(hass)
    discover = lambda: discover_children(hass, coordinator)  # noqa: E731
    discover()
    entry.async_on_unload(coordinator.async_add_listener(discover))
    # Retired with the draft compositor (2026.10.4-b12): the preview's pipeline switches
    # and pace, gone from the registry rather than left "no longer provided".
    entities = er.async_get(hass)
    for domain, key in (
        ("switch", "pipeline_preview_generator"),
        ("switch", "pipeline_preview_server"),
        ("number", "preview_generator_pace"),
    ):
        if old := entities.async_get_entity_id(
            domain, DOMAIN, f"{entry.entry_id}_{key}"
        ):
            _LOGGER.info("removing %s: the draft compositor has retired", old)
            entities.async_remove(old)
    entry.async_on_unload(hass.bus.async_listen(FONA_EVENT, _pong(hass, coordinator)))

    async def _settings_changed(_event: Event) -> None:
        # The app says something changed (a Settings save, a guest endpoint opened or
        # closed, the app started): poll now, not within 30 s. Not async_request_refresh:
        # its debounce can hold a second ask for 10 s, longer than a guest's goodbye waits.
        await coordinator.async_refresh()

    entry.async_on_unload(hass.bus.async_listen(SETTINGS_EVENT, _settings_changed))

    async def send_sms(call: ServiceCall) -> None:
        await _send(hass, coordinator, call.data["number"], call.data["message"])

    hass.services.async_register(DOMAIN, "send_sms", send_sms, schema=SEND_SMS_SCHEMA)

    async def check_plate(call: ServiceCall) -> ServiceResponse:
        # The list lives in the app, so an edit there applies to the next car.
        plate = call.data["plate"]
        return await _ask_app(
            hass,
            coordinator,
            "/people/plate",
            {"plate": plate},
            f"Plate {plate} not checked",
        )

    hass.services.async_register(
        DOMAIN,
        "check_plate",
        check_plate,
        schema=CHECK_PLATE_SCHEMA,
        supports_response=SupportsResponse.ONLY,
    )

    async def people(call: ServiceCall) -> ServiceResponse:
        return await _people(hass, coordinator, call.data.get("person"))

    hass.services.async_register(
        DOMAIN,
        "people",
        people,
        schema=PEOPLE_SCHEMA,
        supports_response=SupportsResponse.ONLY,
    )

    async def camera_picture(call: ServiceCall) -> ServiceResponse:
        # From the app's compositor, which already fetches the cameras its commanders
        # show: how another integration gets a photograph without asking the camera
        # again (Dash-Bored's sightings do). `picture` is None, with `why`, when it
        # holds none from the last `fresh` seconds.
        camera = call.data["entity_id"]
        return await _ask_app(
            hass,
            coordinator,
            "/compositor/picture",
            {"camera": camera, "fresh": str(call.data["fresh"])},
            f"No picture of {camera}",
        )

    hass.services.async_register(
        DOMAIN,
        "camera_picture",
        camera_picture,
        schema=CAMERA_PICTURE_SCHEMA,
        supports_response=SupportsResponse.ONLY,
    )
    return True


async def _load_scripts(
    hass: HomeAssistant, entry: ConfigEntry, version: str | None, helpers: list[str]
) -> None:
    """Serve www/ at /casa_mia and the cards' settings commands (once per HA run), and
    load the cards (always) and the helpers switched on in the app into every HA page;
    each comes off again when the entry unloads. ?v= changes with each update, so
    browsers fetch the new copy."""
    if not hass.data.get(f"{DOMAIN}_www"):
        await hass.http.async_register_static_paths(
            [StaticPathConfig(SCRIPTS_URL, str(Path(__file__).parent / "www"), False)]
        )
        hass.data[f"{DOMAIN}_www"] = True
        websocket_api.async_register_command(hass, _ws_settings)
        websocket_api.async_register_command(hass, _ws_settings_subscribe)
        websocket_api.async_register_command(hass, _ws_cameras_subscribe)
        websocket_api.async_register_command(hass, _ws_cards)
    hass.data[f"{DOMAIN}_cards"] = version
    for name in [CARDS_JS, *helpers]:
        url = f"{SCRIPTS_URL}/{name}?v={version}"
        frontend.add_extra_js_url(hass, url)
        entry.async_on_unload(lambda u=url: frontend.remove_extra_js_url(hass, u))
    _LOGGER.info(
        "dashboard cards loaded (%s); helpers: %s",
        CARDS_JS,
        ", ".join(helpers) or "none",
    )


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/cards"})
@callback
def _ws_cards(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict
) -> None:
    """The version of the cards HA serves now (the ?v= on cm-cards.js), so a page still
    running older ones (open since before an update) can offer a reload; any user."""
    connection.send_result(msg["id"], {"version": hass.data.get(f"{DOMAIN}_cards")})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/settings"})
@callback
def _ws_settings(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict
) -> None:
    """The app's settings for the cards (its Settings page), as last polled; any user."""
    entries = [
        e
        for e in hass.config_entries.async_entries(DOMAIN)
        if isinstance(getattr(e, "runtime_data", None), CasaMiaCoordinator)
    ]
    data = (entries[0].runtime_data.data or {}) if entries else {}
    connection.send_result(msg["id"], data.get("settings", {}))


def _follow(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict,
    pick: Callable[[dict[str, Any]], Any],
) -> None:
    """Send a page one part of what the app last said (`pick`, of the coordinator's
    data), now and again whenever it differs. The app fires casa_mia_settings_changed on
    a save, so the coordinator asks at once and the page has the change in a moment.
    ponytail: follows the coordinator running when it subscribes; a page that outlives an
    integration reload gets nothing more until it shows again."""
    coordinator = running_coordinator(hass)
    last: list[Any] = []

    @callback
    def send() -> None:
        now = pick((coordinator.data if coordinator else None) or {})
        if not last or last[0] != now:
            last[:] = [now]
            connection.send_message(websocket_api.event_message(msg["id"], now))

    connection.subscriptions[msg["id"]] = (
        coordinator.async_add_listener(send) if coordinator else lambda: None
    )
    connection.send_result(msg["id"])
    send()


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/settings/subscribe"})
@callback
def _ws_settings_subscribe(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict
) -> None:
    """The app's settings for the cards, now and again at each change; any user."""
    _follow(hass, connection, msg, lambda data: data.get("settings", {}))


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/cameras/subscribe"})
@callback
def _ws_cameras_subscribe(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict
) -> None:
    """The app's cameras (its Cameras page: each one's title, streams, zoom entity, PTZ
    presets as calls, and page controls), now and again at each change; any user. For
    pages that draw the house's cameras: Dash-Bored follows it by name. None while the
    Cameras module is off. While the app is down these are the cameras as it last said:
    they are what was set up, not how anything stands."""
    _follow(
        hass,
        connection,
        msg,
        lambda data: data.get("modules", {}).get("cameras", {}).get("list", []),
    )


async def _send(
    hass: HomeAssistant, coordinator: CasaMiaCoordinator, number: str, message: str
) -> None:
    """Queue a text on the FONA; the app checks the number."""
    try:
        await async_post(
            hass,
            coordinator.url,
            "/fona/send",
            {"number": number, "message": message},
        )
    except aiohttp.ClientResponseError as exc:
        reason = "bad number or message" if exc.status == 400 else exc.message
        raise HomeAssistantError(f"Text not sent: {reason}") from exc
    except aiohttp.ClientError as exc:
        raise HomeAssistantError(
            f"Text not sent (is Phone and SMS switched on in the app?): {exc}"
        ) from exc


async def _ask_app(
    hass: HomeAssistant,
    coordinator: CasaMiaCoordinator,
    path: str,
    params: dict[str, str],
    failed: str,
    wait: float = 5,
) -> ServiceResponse:
    """The app's answer to one of its reads, for a service that asks it each time. No
    answer is an error, never an empty answer dressed as one, so an automation's trace
    says why (the gate stayed shut, the message went without a name). A read that
    failed in the app says why in its status line, which is what is passed on."""
    try:
        async with async_get_clientsession(hass).get(
            f"{coordinator.url}{path}",
            params=params,
            timeout=aiohttp.ClientTimeout(total=wait),
        ) as response:
            response.raise_for_status()
            return await response.json()
    except (aiohttp.ClientError, TimeoutError, ValueError) as exc:
        why = (
            exc.message
            if isinstance(exc, aiohttp.ClientResponseError)
            else f"no answer in {wait:.0f} s"
            if isinstance(exc, TimeoutError)
            else exc
        )
        _LOGGER.warning("%s: the app did not answer: %s", failed, exc)
        raise HomeAssistantError(f"{failed}: Casa Mia app: {why}") from exc


async def _people(
    hass: HomeAssistant, coordinator: CasaMiaCoordinator, entity_id: str | None
) -> ServiceResponse:
    """The People page's details for messages (gender, pronouns, age, birthday), for
    everyone or for the entries linked to one HA person. The app links by HA's person
    id; here each answer says the person's entity instead, as automations know them."""
    ids = {s.attributes.get("id"): s.entity_id for s in hass.states.async_all("person")}
    params = {"today": dt_util.now().date().isoformat()}
    if entity_id is not None:
        person = next((i for i, e in ids.items() if e == entity_id), None)
        if person is None:
            raise HomeAssistantError(
                f"{entity_id} is not one of Home Assistant's people."
            )
        params["person"] = person

    answer = await _ask_app(hass, coordinator, "/people/about", params, "No people")
    for each in answer["people"]:  # type: ignore[index, union-attr]
        each["person"] = ids.get(each["person"])
    return answer


def _pong(hass: HomeAssistant, coordinator: CasaMiaCoordinator):
    """Answer an authorised PING, proving the app reached Home Assistant."""

    @callback
    def fired(event: Event) -> None:
        data = event.data
        if data.get("kind") == "text" and data.get("authorised"):
            if data.get("message") == PING:
                hass.async_create_task(_pong_send(hass, coordinator, data["number"]))

    return fired


async def _pong_send(
    hass: HomeAssistant, coordinator: CasaMiaCoordinator, number: str
) -> None:
    try:
        await _send(hass, coordinator, number, PONG)
    except HomeAssistantError as exc:
        _LOGGER.warning("PING from %s not answered: %s", number, exc)


async def async_remove_config_entry_device(
    hass: HomeAssistant, entry: ConfigEntry, device: dr.DeviceEntry
) -> bool:
    """A device Casa Mia no longer provides may be deleted (the Guest login and Camera
    Commander devices from before their own integrations, 2026.10.4-b22); the app's and
    its modules' may not."""
    ours = {(DOMAIN, entry.entry_id)} | {device_id(entry, m) for m in MODULE_DEVICES}
    return device.identifiers.isdisjoint(ours)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    for service in SERVICES:
        hass.services.async_remove(DOMAIN, service)
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
