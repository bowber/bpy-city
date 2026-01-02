"""
City grid system for bpy-city.
Manages the overall grid layout of the city.
"""

from dataclasses import dataclass, field
from typing import Optional, Iterator
from enum import Enum, auto

from utils.random_utils import SeededRandom
from config.city_config import CityConfig, ZoneType


class CellType(Enum):
    """Type of grid cell."""

    EMPTY = auto()
    BLOCK = auto()
    ROAD = auto()
    INTERSECTION = auto()
    PARK = auto()
    WATER = auto()
    PLAZA = auto()


@dataclass
class GridCell:
    """Represents a single cell in the city grid."""

    x: int
    y: int
    cell_type: CellType = CellType.EMPTY
    zone_type: Optional[ZoneType] = None

    # World coordinates (set during grid generation)
    world_x: float = 0.0
    world_y: float = 0.0

    # Cell dimensions (can vary for irregular grids)
    width: float = 100.0
    depth: float = 100.0

    # Road adjacency (True if road on that side)
    road_north: bool = False
    road_south: bool = False
    road_east: bool = False
    road_west: bool = False

    # Additional metadata
    block_id: Optional[int] = None
    zone_id: Optional[int] = None

    @property
    def center(self) -> tuple[float, float]:
        """Get world center of cell."""
        return (
            self.world_x + self.width / 2,
            self.world_y + self.depth / 2,
        )

    @property
    def bounds(self) -> tuple[float, float, float, float]:
        """Get world bounds (x_min, y_min, x_max, y_max)."""
        return (
            self.world_x,
            self.world_y,
            self.world_x + self.width,
            self.world_y + self.depth,
        )

    def has_road(self) -> bool:
        """Check if cell has any adjacent road."""
        return self.road_north or self.road_south or self.road_east or self.road_west

    def road_count(self) -> int:
        """Count number of adjacent roads."""
        return sum([self.road_north, self.road_south, self.road_east, self.road_west])

    def is_corner(self) -> bool:
        """Check if cell is at a corner (two perpendicular roads)."""
        return self.road_count() >= 2


class CityGrid:
    """
    Manages the city's grid layout.

    The grid is the foundation of the city, determining where
    blocks, roads, and other features are placed.
    """

    def __init__(self, config: CityConfig, rng: SeededRandom):
        """
        Initialize city grid.

        Args:
            config: City configuration
            rng: Seeded random generator
        """
        self.config = config
        self.rng = rng

        self.width = config.city_size[0]
        self.height = config.city_size[1]
        self.block_size = config.block_size

        # Initialize grid
        self.cells: list[list[GridCell]] = []
        self._initialize_grid()

    def _initialize_grid(self) -> None:
        """Create the initial grid of cells."""
        for y in range(self.height):
            row = []
            for x in range(self.width):
                cell = GridCell(
                    x=x,
                    y=y,
                    world_x=x * self.block_size,
                    world_y=y * self.block_size,
                    width=self.block_size,
                    depth=self.block_size,
                )
                row.append(cell)
            self.cells.append(row)

    def get_cell(self, x: int, y: int) -> Optional[GridCell]:
        """Get cell at grid coordinates."""
        if 0 <= x < self.width and 0 <= y < self.height:
            return self.cells[y][x]
        return None

    def set_cell_type(self, x: int, y: int, cell_type: CellType) -> None:
        """Set the type of a cell."""
        cell = self.get_cell(x, y)
        if cell:
            cell.cell_type = cell_type

    def iterate_cells(self) -> Iterator[GridCell]:
        """Iterate over all cells."""
        for row in self.cells:
            for cell in row:
                yield cell

    def iterate_cells_of_type(self, cell_type: CellType) -> Iterator[GridCell]:
        """Iterate over cells of a specific type."""
        for cell in self.iterate_cells():
            if cell.cell_type == cell_type:
                yield cell

    def get_neighbors(self, x: int, y: int) -> list[GridCell]:
        """Get neighboring cells (4-connectivity)."""
        neighbors = []
        for dx, dy in [(0, 1), (0, -1), (1, 0), (-1, 0)]:
            cell = self.get_cell(x + dx, y + dy)
            if cell:
                neighbors.append(cell)
        return neighbors

    def get_neighbors_8(self, x: int, y: int) -> list[GridCell]:
        """Get neighboring cells (8-connectivity, includes diagonals)."""
        neighbors = []
        for dx in [-1, 0, 1]:
            for dy in [-1, 0, 1]:
                if dx == 0 and dy == 0:
                    continue
                cell = self.get_cell(x + dx, y + dy)
                if cell:
                    neighbors.append(cell)
        return neighbors

    def generate_road_network(self) -> None:
        """
        Generate the road network on the grid.

        Creates a hierarchical road system:
        - Major boulevards (every N blocks)
        - Main streets (every M blocks)
        - Side streets (between blocks)
        """
        # Major boulevard spacing
        boulevard_spacing = max(8, self.width // 5)
        main_street_spacing = max(4, self.width // 10)

        # Mark road cells
        for y in range(self.height):
            for x in range(self.width):
                cell = self.cells[y][x]

                # Check if this cell should be a road
                is_road_x = x % main_street_spacing == 0
                is_road_y = y % main_street_spacing == 0
                is_boulevard_x = x % boulevard_spacing == 0
                is_boulevard_y = y % boulevard_spacing == 0

                # Edge roads
                is_edge = x == 0 or x == self.width - 1 or y == 0 or y == self.height - 1

                if is_road_x or is_road_y or is_edge:
                    if is_road_x and is_road_y:
                        cell.cell_type = CellType.INTERSECTION
                    else:
                        cell.cell_type = CellType.ROAD
                else:
                    cell.cell_type = CellType.BLOCK

        # Update road adjacency for blocks
        self._update_road_adjacency()

    def _update_road_adjacency(self) -> None:
        """Update road adjacency information for all cells."""
        for cell in self.iterate_cells():
            if cell.cell_type == CellType.BLOCK:
                # Check each direction
                north = self.get_cell(cell.x, cell.y + 1)
                south = self.get_cell(cell.x, cell.y - 1)
                east = self.get_cell(cell.x + 1, cell.y)
                west = self.get_cell(cell.x - 1, cell.y)

                cell.road_north = north is not None and north.cell_type in [
                    CellType.ROAD,
                    CellType.INTERSECTION,
                ]
                cell.road_south = south is not None and south.cell_type in [
                    CellType.ROAD,
                    CellType.INTERSECTION,
                ]
                cell.road_east = east is not None and east.cell_type in [
                    CellType.ROAD,
                    CellType.INTERSECTION,
                ]
                cell.road_west = west is not None and west.cell_type in [
                    CellType.ROAD,
                    CellType.INTERSECTION,
                ]

    def add_river(self, width: float = 150.0) -> None:
        """
        Add a river running through the city.

        Args:
            width: River width in meters
        """
        if not self.config.include_river:
            return

        # River runs roughly through the center
        river_cells = int(width / self.block_size) + 1
        center_y = self.height // 2

        # Add some variation to river path
        river_y = center_y

        for x in range(self.width):
            # Meander slightly
            if self.rng.bool(0.3):
                river_y += self.rng.choice([-1, 0, 1])
                river_y = max(2, min(self.height - 3, river_y))

            # Mark river cells
            for dy in range(river_cells):
                cell = self.get_cell(x, river_y + dy)
                if cell:
                    cell.cell_type = CellType.WATER

    def add_parks(self, count: int = 3) -> None:
        """
        Add park areas to the city.

        Args:
            count: Number of parks to add
        """
        parks_added = 0
        attempts = 0
        max_attempts = count * 10

        while parks_added < count and attempts < max_attempts:
            attempts += 1

            # Random park location
            x = self.rng.randint(2, self.width - 4)
            y = self.rng.randint(2, self.height - 4)

            # Random park size (1-3 blocks)
            size = self.rng.randint(1, 2)

            # Check if area is available
            can_place = True
            for dy in range(size):
                for dx in range(size):
                    cell = self.get_cell(x + dx, y + dy)
                    if cell is None or cell.cell_type != CellType.BLOCK:
                        can_place = False
                        break
                if not can_place:
                    break

            if can_place:
                # Place park
                for dy in range(size):
                    for dx in range(size):
                        cell = self.get_cell(x + dx, y + dy)
                        if cell:
                            cell.cell_type = CellType.PARK
                parks_added += 1

    def get_total_area(self) -> float:
        """Get total city area in square meters."""
        return self.width * self.height * self.block_size * self.block_size

    def get_buildable_area(self) -> float:
        """Get total buildable area (blocks only)."""
        count = sum(1 for cell in self.iterate_cells() if cell.cell_type == CellType.BLOCK)
        return count * self.block_size * self.block_size

    def get_cell_counts(self) -> dict[CellType, int]:
        """Get count of each cell type."""
        counts = {ct: 0 for ct in CellType}
        for cell in self.iterate_cells():
            counts[cell.cell_type] += 1
        return counts

    def print_ascii(self) -> None:
        """Print ASCII representation of grid."""
        symbols = {
            CellType.EMPTY: ".",
            CellType.BLOCK: "#",
            CellType.ROAD: "-",
            CellType.INTERSECTION: "+",
            CellType.PARK: "P",
            CellType.WATER: "~",
            CellType.PLAZA: "O",
        }

        print(f"\nCity Grid ({self.width}x{self.height}):")
        for y in range(self.height - 1, -1, -1):
            row = ""
            for x in range(self.width):
                cell = self.cells[y][x]
                row += symbols.get(cell.cell_type, "?")
            print(row)
        print()
