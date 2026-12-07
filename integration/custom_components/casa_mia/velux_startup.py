"""Trial patch for the first rain-sensor reads on Home Assistant 2026.12.0."""

from __future__ import annotations

import asyncio
import inspect
import logging

from homeassistant.const import EVENT_HOMEASSISTANT_STOP
from homeassistant.const import __version__ as HA_VERSION
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.requirements import async_get_integration_with_requirements

from .const import DOMAIN
from .patching import PatchError, Patches

_LOGGER = logging.getLogger(__name__)
TRIAL_CORE_VERSION = "2026.12.0"


async def async_install(hass: HomeAssistant) -> None:
    """Patch the stock Velux platform before it adds rain sensors."""
    if HA_VERSION != TRIAL_CORE_VERSION or not any(
        entry.disabled_by is None
        for entry in hass.config_entries.async_entries("velux")
    ):
        return

    try:
        integration = await async_get_integration_with_requirements(hass, "velux")
        if not integration.is_built_in:
            return
        platform = await integration.async_get_platform("binary_sensor")
        sensor = platform.VeluxRainSensor
        original = sensor.async_added_to_hass
        original_available = sensor.available.fget
        if (
            original.__module__ != platform.__name__
            or not inspect.iscoroutinefunction(original)
            or "async_request_refresh" not in original.__code__.co_names
            or original_available is None
        ):
            raise PatchError("the Velux rain sensor setup hook changed")
    except Exception:
        _LOGGER.exception("Velux startup trial could not be installed")
        return

    patches = Patches(DOMAIN)
    # Keep the initial reads serial so HA can start without a burst of requests to the KLF.
    initial_reads = asyncio.Lock()

    async def async_added_to_hass(self) -> None:
        await super(sensor, self).async_added_to_hass()
        coordinator = self.coordinator
        if coordinator.data is not None:
            return

        async def refresh() -> None:
            async with initial_reads:
                if coordinator.data is None:
                    # The debounced request creates a task HA waits for at startup.
                    await coordinator.async_refresh()

        task = coordinator.config_entry.async_create_background_task(
            hass, refresh(), "Velux initial rain sensor read", eager_start=False
        )
        # Velux removes its entities before disconnecting the gateway during unload.
        self.async_on_remove(task.cancel)

    def available(self) -> bool:
        return self.coordinator.data is not None and original_available(self)

    @callback
    def remove_patch(_event: Event) -> None:
        patches.remove()

    patches.apply(
        (
            (sensor, "async_added_to_hass", async_added_to_hass),
            (sensor, "available", property(available)),
        )
    )
    hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, remove_patch)
    _LOGGER.info(
        "Velux startup trial installed: initial rain readings run in the background"
    )
