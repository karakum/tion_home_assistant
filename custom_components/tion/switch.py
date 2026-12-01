"""Support for Tion breezer schedule preset"""
import logging
from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import CoordinatorEntity

_LOGGER = logging.getLogger(__name__)

from . import DOMAIN, ZonePresetWrapper
from .coordinator import TionDataUpdateCoordinator

MODE_AUTO_SWITCH = {
    "name": "mode_auto",
    "title": "автоуправление",
    "param": "mode",
}
BREEZER_ON_SWITCH = {
    "name": "breezer_on",
    "title": "включен",
    "param": "is_on",
}
HEATER_ON_SWITCH = {
    "name": "heater_on",
    "title": "нагреватель",
    "param": "heater_enabled",
}


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities) -> bool:
    entities = []
    coordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    zone_presets = hass.data[DOMAIN][entry.entry_id]["presets"]
    zone_preset: ZonePresetWrapper
    for guid in zone_presets:
        zone_preset = zone_presets[guid]
        if zone_preset.valid:
            entities.append(TionPresetSwitch(coordinator, zone_preset, MODE_AUTO_SWITCH))
            entities.append(TionPresetSwitch(coordinator, zone_preset, BREEZER_ON_SWITCH))
            entities.append(TionPresetSwitch(coordinator, zone_preset, HEATER_ON_SWITCH))
        else:
            _LOGGER.info(f"Skipped preset {zone_preset}, because of 'valid' property")

    async_add_entities(entities)

    return True


class TionPresetSwitch(CoordinatorEntity[TionDataUpdateCoordinator], SwitchEntity):
    """Tion schedule preset"""

    _attr_has_entity_name = False

    def __init__(self, coordinator: TionDataUpdateCoordinator, preset: ZonePresetWrapper, switch_type):
        """Init climate device."""
        super().__init__(coordinator)
        self._preset: ZonePresetWrapper = preset
        self._switch_type = switch_type

    @property
    def device_info(self):
        return {
            "identifiers": {(DOMAIN, self._preset.guid)},
        }

    @property
    def unique_id(self):
        """Return a unique id identifying the entity."""
        return self._preset.guid + self._switch_type['name']

    @property
    def name(self):
        """Return the name of the sensor."""
        return f"{self._preset.room} {self._preset.name} {self._switch_type['title']}"

    @property
    def suggested_object_id(self):
        """Return the name of the sensor."""
        return f"tion_preset_{self._preset.room}_{self._preset.index}_{self._switch_type['name']}"

    @property
    def is_on(self) -> bool | None:
        """Return the current state."""
        if self._switch_type == MODE_AUTO_SWITCH:
            return self._preset.mode == "auto"
        if self._switch_type == BREEZER_ON_SWITCH:
            return self._preset.is_on
        if self._switch_type == HEATER_ON_SWITCH:
            return self._preset.heater_enabled
        return None

    def turn_on(self, **kwargs: Any) -> None:
        if self._switch_type == MODE_AUTO_SWITCH:
            self._preset.mode = "auto"
        elif self._switch_type == BREEZER_ON_SWITCH:
            self._preset.is_on = True
        elif self._switch_type == HEATER_ON_SWITCH:
            self._preset.heater_enabled = True
        self._preset.send()

    def turn_off(self, **kwargs: Any) -> None:
        if self._switch_type == MODE_AUTO_SWITCH:
            self._preset.mode = "manual"
        elif self._switch_type == BREEZER_ON_SWITCH:
            self._preset.is_on = False
        elif self._switch_type == HEATER_ON_SWITCH:
            self._preset.heater_enabled = False
        self._preset.send()

    async def async_turn_on(self, **kwargs: Any) -> None:
        await super().async_turn_on(**kwargs)
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        await super().async_turn_off(**kwargs)
        self.async_write_ha_state()

    @property
    def available(self) -> bool:
        """Return True if entity is available."""
        return super().available and self._preset.valid
