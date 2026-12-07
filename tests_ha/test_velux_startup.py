"""Velux rain readings must not hold up entity setup or leave stale tasks behind."""

import asyncio
import logging
from types import SimpleNamespace
from unittest.mock import AsyncMock

from custom_components.casa_mia import velux_startup
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from pytest_homeassistant_custom_component.common import MockConfigEntry


async def test_velux_registers_before_reading_rain_sensors(hass, monkeypatch):
    entry = MockConfigEntry(domain="velux")
    entry.add_to_hass(hass)
    first_read = asyncio.Event()
    release_first_read = asyncio.Event()
    second_read = asyncio.Event()

    class CoordinatorEntity:
        async def async_added_to_hass(self):
            self.added = True

        @property
        def available(self):
            return self.coordinator.last_update_success

        def async_on_remove(self, callback):
            self.remove_callbacks.append(callback)

    class VeluxRainSensor(CoordinatorEntity):
        def __init__(self, read_started):
            self.added = False
            self.remove_callbacks = []
            self.coordinator = DataUpdateCoordinator(
                hass,
                logging.getLogger(__name__),
                config_entry=entry,
                name="Test rain sensor",
                update_method=self.read,
            )
            self.read_started = read_started

        async def async_added_to_hass(self):
            await super().async_added_to_hass()
            if self.coordinator.data is None:
                await self.coordinator.async_request_refresh()

        async def read(self):
            self.read_started.set()
            await release_first_read.wait()
            return object()

    platform = SimpleNamespace(__name__=__name__, VeluxRainSensor=VeluxRainSensor)
    integration = SimpleNamespace(
        is_built_in=True, async_get_platform=AsyncMock(return_value=platform)
    )
    monkeypatch.setattr(velux_startup, "HA_VERSION", velux_startup.TRIAL_CORE_VERSION)
    monkeypatch.setattr(
        velux_startup,
        "async_get_integration_with_requirements",
        AsyncMock(return_value=integration),
    )
    await velux_startup.async_install(hass)

    first = VeluxRainSensor(first_read)
    second = VeluxRainSensor(second_read)
    async with asyncio.timeout(1):
        await first.async_added_to_hass()
        await second.async_added_to_hass()
        await hass.async_block_till_done()
        await first_read.wait()
    assert first.added and second.added
    assert not first.available and not second.available
    assert not second_read.is_set()

    for callback in second.remove_callbacks:
        callback()
    release_first_read.set()
    async with asyncio.timeout(1):
        await hass.async_block_till_done(wait_background_tasks=True)
    assert first.available
    assert not second.available
    assert not second_read.is_set()
    first.coordinator.last_update_success = False
    assert not first.available
