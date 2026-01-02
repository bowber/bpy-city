"""
Zone management for bpy-city.
Handles urban zoning and zone assignment.
"""

from dataclasses import dataclass, field
from typing import Optional
from enum import Enum, auto

from utils.random_utils import SeededRandom
from config.city_config import CityConfig, ZoneType, ZoneConfig
from .grid import CityGrid, CellType, GridCell


@dataclass
class Zone:
    """Represents an urban zone."""

    zone_id: int
    zone_type: ZoneType
    config: ZoneConfig

    # Zone bounds (grid coordinates)
    x_min: int = 0
    y_min: int = 0
    x_max: int = 0
    y_max: int = 0

    # Zone properties
    cells: list[GridCell] = field(default_factory=list)

    @property
    def width(self) -> int:
        """Zone width in cells."""
        return self.x_max - self.x_min

    @property
    def height(self) -> int:
        """Zone height in cells."""
        return self.y_max - self.y_min

    @property
    def cell_count(self) -> int:
        """Number of cells in zone."""
        return len(self.cells)

    def contains(self, x: int, y: int) -> bool:
        """Check if grid coordinate is within zone."""
        return self.x_min <= x < self.x_max and self.y_min <= y < self.y_max


class ZoneManager:
    """
    Manages urban zones for the city.

    Creates and assigns zones to grid cells based on configuration.
    Zones determine what types of buildings and features appear in each area.
    """

    def __init__(self, grid: CityGrid, config: CityConfig, rng: SeededRandom):
        """
        Initialize zone manager.

        Args:
            grid: The city grid
            config: City configuration
            rng: Seeded random generator
        """
        self.grid = grid
        self.config = config
        self.rng = rng
        self.zones: list[Zone] = []

    def generate_zones(self) -> None:
        """
        Generate and assign zones to the grid.

        Uses configuration to create a realistic zone layout
        inspired by Saigon's urban structure.
        """
        if self.config.auto_zone_layout:
            self._generate_saigon_layout()
        else:
            self._generate_simple_layout()

        # Assign zones to cells
        self._assign_cells_to_zones()

    def _generate_saigon_layout(self) -> None:
        """
        Generate a Saigon-inspired zone layout.

        Layout pattern:
        - River through center (if enabled)
        - Modern CBD on one side of river
        - Old downtown adjacent to CBD
        - Traditional residential spreading outward
        - Suburbs on edges
        - Industrial in corners
        """
        w, h = self.grid.width, self.grid.height
        zone_id = 0

        # Calculate zone boundaries
        river_y = h // 2 if self.config.include_river else -1

        # Modern CBD (Thu Thiem style) - one quadrant near river
        if self._has_zone_type(ZoneType.MODERN_CBD):
            zone_id += 1
            cbd = Zone(
                zone_id=zone_id,
                zone_type=ZoneType.MODERN_CBD,
                config=self._get_zone_config(ZoneType.MODERN_CBD),
                x_min=w // 2,
                y_min=river_y + 2 if river_y > 0 else h // 2,
                x_max=w - 2,
                y_max=h - 2,
            )
            self.zones.append(cbd)

        # Old Downtown (District 1 style) - center area
        if self._has_zone_type(ZoneType.OLD_DOWNTOWN):
            zone_id += 1
            downtown = Zone(
                zone_id=zone_id,
                zone_type=ZoneType.OLD_DOWNTOWN,
                config=self._get_zone_config(ZoneType.OLD_DOWNTOWN),
                x_min=w // 4,
                y_min=2 if river_y < 0 else 2,
                x_max=w // 2,
                y_max=river_y - 1 if river_y > 0 else h // 2,
            )
            self.zones.append(downtown)

        # Traditional Residential - spreading areas
        if self._has_zone_type(ZoneType.TRADITIONAL):
            zone_id += 1
            traditional = Zone(
                zone_id=zone_id,
                zone_type=ZoneType.TRADITIONAL,
                config=self._get_zone_config(ZoneType.TRADITIONAL),
                x_min=2,
                y_min=2,
                x_max=w // 4,
                y_max=h - 2,
            )
            self.zones.append(traditional)

        # Suburbs (Phu My Hung style) - outer areas
        if self._has_zone_type(ZoneType.SUBURB):
            zone_id += 1
            suburb = Zone(
                zone_id=zone_id,
                zone_type=ZoneType.SUBURB,
                config=self._get_zone_config(ZoneType.SUBURB),
                x_min=w // 2,
                y_min=2,
                x_max=w - 2,
                y_max=river_y - 1 if river_y > 0 else h // 2 - 1,
            )
            self.zones.append(suburb)

        # Industrial - corners
        if self._has_zone_type(ZoneType.INDUSTRIAL):
            # Top-left corner
            zone_id += 1
            industrial1 = Zone(
                zone_id=zone_id,
                zone_type=ZoneType.INDUSTRIAL,
                config=self._get_zone_config(ZoneType.INDUSTRIAL),
                x_min=2,
                y_min=h - h // 5,
                x_max=w // 5,
                y_max=h - 2,
            )
            self.zones.append(industrial1)

    def _generate_simple_layout(self) -> None:
        """Generate a simple single-zone layout."""
        if not self.config.zones:
            return

        zone_config = self.config.zones[0]
        zone = Zone(
            zone_id=1,
            zone_type=zone_config.zone_type,
            config=zone_config,
            x_min=2,
            y_min=2,
            x_max=self.grid.width - 2,
            y_max=self.grid.height - 2,
        )
        self.zones.append(zone)

    def _assign_cells_to_zones(self) -> None:
        """Assign grid cells to their appropriate zones."""
        for cell in self.grid.iterate_cells():
            if cell.cell_type != CellType.BLOCK:
                continue

            # Find which zone this cell belongs to
            for zone in self.zones:
                if zone.contains(cell.x, cell.y):
                    cell.zone_type = zone.zone_type
                    cell.zone_id = zone.zone_id
                    zone.cells.append(cell)
                    break

            # If no zone assigned, use default (traditional residential)
            if cell.zone_type is None:
                cell.zone_type = ZoneType.TRADITIONAL

    def _has_zone_type(self, zone_type: ZoneType) -> bool:
        """Check if configuration includes a zone type."""
        return any(z.zone_type == zone_type for z in self.config.zones)

    def _get_zone_config(self, zone_type: ZoneType) -> ZoneConfig:
        """Get configuration for a zone type."""
        for zone_config in self.config.zones:
            if zone_config.zone_type == zone_type:
                return zone_config

        # Return default config if not found
        return ZoneConfig(zone_type=zone_type)

    def get_zone(self, zone_id: int) -> Optional[Zone]:
        """Get zone by ID."""
        for zone in self.zones:
            if zone.zone_id == zone_id:
                return zone
        return None

    def get_zone_at(self, x: int, y: int) -> Optional[Zone]:
        """Get zone at grid coordinates."""
        for zone in self.zones:
            if zone.contains(x, y):
                return zone
        return None

    def get_cells_by_zone_type(self, zone_type: ZoneType) -> list[GridCell]:
        """Get all cells of a specific zone type."""
        cells = []
        for zone in self.zones:
            if zone.zone_type == zone_type:
                cells.extend(zone.cells)
        return cells

    def print_zone_summary(self) -> None:
        """Print summary of zones."""
        print("\n=== Zone Summary ===")
        for zone in self.zones:
            print(f"Zone {zone.zone_id}: {zone.zone_type.name}")
            print(f"  Bounds: ({zone.x_min}, {zone.y_min}) to ({zone.x_max}, {zone.y_max})")
            print(f"  Cells: {zone.cell_count}")
        print("====================\n")
