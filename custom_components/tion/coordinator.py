"""Data update coordinator for the Tion integration."""
from __future__ import annotations

import logging
from datetime import timedelta

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from tion import TionApi

from .const import DEFAULT_SCAN_INTERVAL, DOMAIN

_LOGGER = logging.getLogger(__name__)


class TionDataUpdateCoordinator(DataUpdateCoordinator[None]):
    """Fetch Tion cloud data once per interval and share it with entities."""

    def __init__(
        self,
        hass: HomeAssistant,
        api: TionApi,
        devices: dict,
        presets: dict,
        update_interval: int,
    ) -> None:
        try:
            seconds = int(update_interval)
        except (TypeError, ValueError):
            seconds = DEFAULT_SCAN_INTERVAL
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=max(10, seconds)),
        )
        self.api = api
        self.devices = devices
        self.presets = presets

    async def _async_update_data(self) -> None:
        await self.hass.async_add_executor_job(self._update_data)

    def _update_data(self) -> None:
        """Refresh all devices and presets in a single worker thread."""
        if not self.api.get_data(force=True):
            raise UpdateFailed("Failed to update data from the Tion cloud")

        for device in self.devices.values():
            device.load()
            # Breezer keeps a separate Zone object which is also used by the
            # climate entity, so it has to be refreshed as well.
            zone = getattr(device, "zone", None)
            if zone is not None:
                zone.load()

        for preset in self.presets.values():
            preset.load()
