"""Authenticated camera view of the current Roborock map."""

from __future__ import annotations

from typing import Any

from homeassistant.components.camera import Camera
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .entity import RoborockLiveMapEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up one authenticated map camera per vacuum."""
    async_add_entities(
        RoborockLiveMapCamera(runtime.coordinator, runtime.device)
        for runtime in config_entry.runtime_data
    )


class RoborockLiveMapCamera(RoborockLiveMapEntity, Camera):
    """Expose the map through Home Assistant's authenticated camera proxy."""

    _attr_name = "Map"
    _attr_content_type = "image/png"

    def __init__(self, coordinator, device) -> None:
        """Initialize the camera and link it to the core Roborock device."""
        RoborockLiveMapEntity.__init__(
            self, coordinator, f"{coordinator.duid_slug}_live_map_camera", device
        )
        Camera.__init__(self)

    @property
    def available(self) -> bool:
        """Be available when the current rendered map is available."""
        content = self._map_content
        return super().available and content is not None and content.image_content is not None

    async def async_camera_image(
        self, width: int | None = None, height: int | None = None
    ) -> bytes | None:
        """Return the current map image through HA's camera proxy."""
        content = self._map_content
        return content.image_content if content is not None else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Expose map calibration and room metadata to the map card."""
        map_data = self._map_data
        if map_data is None:
            return {}
        rooms = {
            number: {
                "x0": room.x0,
                "y0": room.y0,
                "x1": room.x1,
                "y1": room.y1,
                "number": room.number,
                "name": getattr(room, "name", None),
                "pos_x": getattr(room, "pos_x", None),
                "pos_y": getattr(room, "pos_y", None),
            }
            for number, room in (map_data.rooms or {}).items()
        }
        zones = [zone.as_dict() for zone in map_data.zones] if map_data.zones else None
        return {
            "calibration_points": map_data.calibration(),
            "rooms": rooms,
            "zones": zones,
        }
