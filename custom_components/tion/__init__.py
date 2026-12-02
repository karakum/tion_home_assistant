import logging
from functools import partial
from threading import Timer

from homeassistant.const import CONF_USERNAME, CONF_PASSWORD, CONF_SCAN_INTERVAL, CONF_FILE_PATH, Platform
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers import device_registry as dr
from tion import TionApi, Breezer, MagicAir, ZonePreset
from tion.tion import TionZonesPresets, TionZones

from .const import DOMAIN, DEFAULT_SCAN_INTERVAL
from .coordinator import TionDataUpdateCoordinator

PLATFORMS: list[Platform] = [Platform.BINARY_SENSOR, Platform.SENSOR, Platform.CLIMATE, Platform.NUMBER, Platform.SWITCH]

MAGICAIR_DEVICE = "magicair"
BREEZER_DEVICE = "breezer"

_LOGGER = logging.getLogger(__name__)


async def async_setup(hass, config):
    return True


def create_api(user, password, interval, auth_fname):
    return TionApi(user, password, min_update_interval_sec=interval, auth_fname=auth_fname)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    # Setup DOMAIN as default
    hass.data.setdefault(DOMAIN, {})

    user_input = entry.data['user_input']

    api = await hass.async_add_executor_job(create_api,
                                            user_input[CONF_USERNAME],
                                            user_input[CONF_PASSWORD],
                                            user_input[CONF_SCAN_INTERVAL],
                                            user_input[CONF_FILE_PATH]
                                            )

    assert api.authorization, "Couldn't get authorisation data!"
    _LOGGER.info("Tion API initialized")

    # Get the device registry
    device_registry = dr.async_get(hass)

    devices = await hass.async_add_executor_job(api.get_devices)
    models = {
        "co2mb": "MagicAir",
        "co2Plus": "Модуль CO2+",
        "tionO2Rf": "Бризер O2",
        "tionClever": "Clever",
        "breezer3": "Бризер 3S",
        "breezer4": "Бризер 4S"
    }
    devices_map: dict = {}
    device: Breezer
    for device in devices:
        if device.valid:
            device_type = BREEZER_DEVICE if type(device) == Breezer else (
                MAGICAIR_DEVICE if type(device) == MagicAir else None)
            if device_type:
                devices_map[device.guid] = device
                device_registry.async_get_or_create(
                    config_entry_id=entry.entry_id,
                    connections={(dr.CONNECTION_NETWORK_MAC, device.mac)},
                    identifiers={(DOMAIN, device.guid)},
                    manufacturer="TION",
                    model=models.get(device.type, "Unknown device"),
                    hw_version=device.hardware,
                    sw_version=device.firmware,
                    suggested_area=device.room,
                    name=device.name,
                )
            else:
                _LOGGER.info(f"Unused device {device}")
        else:
            _LOGGER.info(f"Skipped device {device}, because of 'valid' property")

    zone_presets = await hass.async_add_executor_job(api.get_zone_presets)
    presets_map: dict = {}
    zone_preset: ZonePreset
    for zone_preset in zone_presets:
        if zone_preset.valid:
            presets_map[zone_preset.guid] = ZonePresetWrapper(zone_preset)
            device_registry.async_get_or_create(
                config_entry_id=entry.entry_id,
                identifiers={(DOMAIN, zone_preset.guid)},
                manufacturer="TION",
                model="Расписание",
                suggested_area=zone_preset.room,
                name=f"{zone_preset.room} {zone_preset.name}",
            )

    interval = user_input.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
    coordinator = TionDataUpdateCoordinator(hass, api, devices_map, presets_map, interval)

    # A preset is sent with a debounce from a worker thread. Refresh the
    # coordinator as soon as the data is actually sent, so entities show the
    # new state without waiting for the next scheduled poll.
    for preset in presets_map.values():
        preset.set_update_callback(partial(hass.add_job, coordinator.async_refresh))

    await coordinator.async_refresh()
    if not coordinator.last_update_success:
        raise ConfigEntryNotReady("Failed to fetch data from the Tion cloud")

    hass.data[DOMAIN][entry.entry_id] = {
        "api": api,
        "devices": devices_map,
        "presets": presets_map,
        "coordinator": coordinator,
    }

    # Forward to sensor platform
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        data = hass.data[DOMAIN].pop(entry.entry_id, None)
        if data is not None:
            for preset in data["presets"].values():
                preset.shutdown()
            coordinator = data.get("coordinator")
            if coordinator is not None:
                await coordinator.async_shutdown()
    return unload_ok


class ZonePresetWrapper(ZonePreset):
    _delay_save: bool = False
    _t: Timer = None
    _on_updated = None

    def __init__(self, zone_preset: ZonePreset):
        self._api = zone_preset._api
        self._zone = zone_preset._zone
        self._guid = zone_preset._guid
        super().load()

    def set_update_callback(self, callback) -> None:
        """Set a callback invoked after a debounced preset send."""
        self._on_updated = callback

    def shutdown(self) -> None:
        """Cancel a pending debounced send."""
        if self._t is not None:
            try:
                self._t.cancel()
            except AttributeError:
                pass
            self._t = None

    def load(self, preset_data: TionZonesPresets = None, zone_data: TionZones = None, force=False):
        if self._delay_save:
            # Keep the value currently being edited until it is sent.
            return self.valid

        return super().load(preset_data, zone_data, force)

    def send_internal(self) -> bool:
        res = super().send()
        self._delay_save = False
        # Do not reload the preset from the API here: the sent values are
        # already written to the library cache. The coordinator refresh below
        # will pick them up without racing the server-side update.
        if self._on_updated is not None:
            try:
                self._on_updated()
            except Exception:  # noqa: BLE001
                _LOGGER.debug("Failed to request a coordinator refresh", exc_info=True)
        return res

    def send(self) -> bool:
        self._delay_save = True

        if self._t is not None:
            try:
                self._t.cancel()
            except AttributeError:
                pass

        self._t = Timer(5, self.send_internal)
        self._t.start()

        return True
