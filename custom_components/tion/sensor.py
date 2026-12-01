"""Platform for sensor integration."""
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.components.sensor import ATTR_STATE_CLASS as STATE_CLASS
from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorStateClass,
    SensorEntity,
)
from homeassistant.const import UnitOfTemperature

from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import TionDataUpdateCoordinator
from .utils import as_float
from tion import Breezer, MagicAir

_LOGGER = logging.getLogger(__name__)

# Sensor types
CO2_SENSOR = {
    "name": "co2",
    "native_unit_of_measurement": "ppm",
    STATE_CLASS: SensorStateClass.MEASUREMENT,
    "device_class": SensorDeviceClass.CO2,
    "suggested_display_precision": 0,
}
TEMP_SENSOR = {
    "name": "temperature",
    "native_unit_of_measurement": UnitOfTemperature.CELSIUS,
    STATE_CLASS: SensorStateClass.MEASUREMENT,
    "device_class": SensorDeviceClass.TEMPERATURE,
}
HUM_SENSOR = {
    "name": "humidity",
    "native_unit_of_measurement": "%",
    STATE_CLASS: SensorStateClass.MEASUREMENT,
    "device_class": SensorDeviceClass.HUMIDITY,
}
TEMP_IN_SENSOR = {
    "name": "temperature in",
    "native_unit_of_measurement": UnitOfTemperature.CELSIUS,
    STATE_CLASS: SensorStateClass.MEASUREMENT,
    "device_class": SensorDeviceClass.TEMPERATURE,
}
TEMP_OUT_SENSOR = {
    "name": "temperature out",
    "native_unit_of_measurement": UnitOfTemperature.CELSIUS,
    STATE_CLASS: SensorStateClass.MEASUREMENT,
    "device_class": SensorDeviceClass.TEMPERATURE,
}
SPEED_SENSOR = {
    "name": "speed",
    STATE_CLASS: SensorStateClass.MEASUREMENT,
    "suggested_display_precision": 0,
}


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities) -> bool:
    entities = []
    coordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    devices = hass.data[DOMAIN][entry.entry_id]["devices"]
    for guid in devices:
        device = devices[guid]
        if device.valid:
            if type(device) == MagicAir:
                entities.append(TionSensor(coordinator, device, CO2_SENSOR))
                entities.append(TionSensor(coordinator, device, TEMP_SENSOR))
                entities.append(TionSensor(coordinator, device, HUM_SENSOR))
            elif type(device) == Breezer:
                entities.append(TionSensor(coordinator, device, TEMP_IN_SENSOR))
                entities.append(TionSensor(coordinator, device, TEMP_OUT_SENSOR))
                entities.append(TionSensor(coordinator, device, SPEED_SENSOR))
        else:
            _LOGGER.info(f"Skipped device {device}, because of 'valid' property")

    async_add_entities(entities)
    return True


class TionSensor(CoordinatorEntity[TionDataUpdateCoordinator], SensorEntity):
    """Representation of a Sensor."""

    def __init__(self, coordinator: TionDataUpdateCoordinator, device: MagicAir | Breezer, sensor_type):
        super().__init__(coordinator)
        self._device = device
        self._sensor_type = sensor_type
        if sensor_type.get(STATE_CLASS, None) is not None:
            self._attr_state_class = sensor_type[STATE_CLASS]
        if sensor_type.get('device_class', None) is not None:
            self._attr_device_class = sensor_type['device_class']
        if sensor_type.get('native_unit_of_measurement', None) is not None:
            self._attr_native_unit_of_measurement = sensor_type['native_unit_of_measurement']
        if sensor_type.get('suggested_display_precision', None) is not None:
            self._attr_suggested_display_precision = sensor_type['suggested_display_precision']

    @property
    def device_info(self):
        return {
            "identifiers": {(DOMAIN, self._device.guid)},
        }

    @property
    def unique_id(self):
        """Return a unique id identifying the entity."""
        return self._device.guid + self._sensor_type["name"]

    @property
    def name(self):
        """Return the name of the sensor."""
        return f"{self._device.name} {self._sensor_type['name']}"

    @property
    def native_value(self):
        """Return the state of the sensor."""
        if not self._device.valid:
            return None
        if self._sensor_type == CO2_SENSOR:
            state = self._device.co2
        elif self._sensor_type == TEMP_SENSOR:
            state = self._device.temperature
        elif self._sensor_type == HUM_SENSOR:
            state = self._device.humidity
        elif self._sensor_type == TEMP_IN_SENSOR:
            state = self._device.t_in
        elif self._sensor_type == TEMP_OUT_SENSOR:
            state = self._device.t_out
        elif self._sensor_type == SPEED_SENSOR:
            state = self._device.speed
        else:
            state = None
        # The API may return "unknown"/"NaN" for sensors which have not
        # reported yet. Numeric entities must get a number or None.
        return as_float(state)

    @property
    def available(self) -> bool:
        """Return True if the device data is valid."""
        return super().available and self._device.valid
