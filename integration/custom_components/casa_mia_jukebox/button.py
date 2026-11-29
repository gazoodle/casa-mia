"""Jukebox's button: Fetch the pictures again. Each song's picture is fetched once for
the house and kept (art.py), so a cover changed in the music library is shown only
once they are fetched again."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .art import Pictures
from .number import device
from .page import FEED


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities([PicturesAgain(entry, hass.data[FEED].pictures)])


class PicturesAgain(ButtonEntity):
    _attr_has_entity_name = True
    _attr_translation_key = "pictures_again"
    _attr_icon = "mdi:image-refresh-outline"

    def __init__(self, entry: ConfigEntry, pictures: Pictures) -> None:
        self._pictures = pictures
        self._attr_unique_id = f"{entry.entry_id}_pictures_again"
        self._attr_device_info = device(entry)

    async def async_press(self) -> None:
        await self._pictures.again()
