"""
City block generation for bpy-city.
Handles individual city blocks and their subdivision.
"""

from dataclasses import dataclass, field
from typing import Optional
from enum import Enum, auto

from utils.random_utils import SeededRandom
from config.city_config import CityConfig, ZoneType
from .grid import CityGrid, GridCell, CellType


class BlockType(Enum):
    """Type of city block."""

    STANDARD = auto()  # Regular rectangular block
    L_SHAPED = auto()  # L-shaped block
    IRREGULAR = auto()  # Irregular shape
    OPEN = auto()  # Open space (plaza, parking)


@dataclass
class Block:
    """Represents a city block."""

    block_id: int
    cell: GridCell
    block_type: BlockType = BlockType.STANDARD

    # World coordinates
    x: float = 0.0
    y: float = 0.0
    width: float = 100.0
    depth: float = 100.0

    # Block properties
    zone_type: Optional[ZoneType] = None
    building_count: int = 0

    # Road frontage
    frontage_north: bool = False
    frontage_south: bool = False
    frontage_east: bool = False
    frontage_west: bool = False

    # Parcels within this block
    parcels: list = field(default_factory=list)

    @property
    def center(self) -> tuple[float, float]:
        """Get block center."""
        return (self.x + self.width / 2, self.y + self.depth / 2)

    @property
    def bounds(self) -> tuple[float, float, float, float]:
        """Get block bounds (x_min, y_min, x_max, y_max)."""
        return (self.x, self.y, self.x + self.width, self.y + self.depth)

    @property
    def area(self) -> float:
        """Get block area in square meters."""
        return self.width * self.depth

    def has_frontage(self) -> bool:
        """Check if block has any road frontage."""
        return any(
            [
                self.frontage_north,
                self.frontage_south,
                self.frontage_east,
                self.frontage_west,
            ]
        )

    def frontage_count(self) -> int:
        """Count number of road frontages."""
        return sum(
            [
                self.frontage_north,
                self.frontage_south,
                self.frontage_east,
                self.frontage_west,
            ]
        )


class BlockGenerator:
    """
    Generates city blocks from grid cells.

    Takes grid cells marked as BLOCK and creates Block objects
    with appropriate properties based on their zone and surroundings.
    """

    def __init__(self, grid: CityGrid, config: CityConfig, rng: SeededRandom):
        """
        Initialize block generator.

        Args:
            grid: The city grid
            config: City configuration
            rng: Seeded random generator
        """
        self.grid = grid
        self.config = config
        self.rng = rng
        self.blocks: list[Block] = []
        self._block_counter = 0

    def generate_blocks(self) -> list[Block]:
        """
        Generate blocks from grid cells.

        Returns:
            List of generated blocks
        """
        self.blocks = []
        self._block_counter = 0

        for cell in self.grid.iterate_cells_of_type(CellType.BLOCK):
            block = self._create_block_from_cell(cell)
            if block:
                self.blocks.append(block)

        return self.blocks

    def _create_block_from_cell(self, cell: GridCell) -> Block:
        """Create a block from a grid cell."""
        self._block_counter += 1

        # Determine block type based on zone
        block_type = self._determine_block_type(cell)

        # Calculate setbacks (distance from road)
        setback = self._get_setback(cell)

        block = Block(
            block_id=self._block_counter,
            cell=cell,
            block_type=block_type,
            x=cell.world_x + setback,
            y=cell.world_y + setback,
            width=cell.width - 2 * setback,
            depth=cell.depth - 2 * setback,
            zone_type=cell.zone_type,
            frontage_north=cell.road_north,
            frontage_south=cell.road_south,
            frontage_east=cell.road_east,
            frontage_west=cell.road_west,
        )

        return block

    def _determine_block_type(self, cell: GridCell) -> BlockType:
        """Determine block type based on cell properties."""
        zone_type = cell.zone_type

        if zone_type == ZoneType.MODERN_CBD:
            # CBD has more regular blocks
            return BlockType.STANDARD

        elif zone_type == ZoneType.TRADITIONAL:
            # Traditional areas have more irregular blocks
            if self.rng.bool(0.2):
                return BlockType.L_SHAPED
            elif self.rng.bool(0.1):
                return BlockType.IRREGULAR
            return BlockType.STANDARD

        elif zone_type == ZoneType.OLD_DOWNTOWN:
            # Old downtown - mix of types
            if self.rng.bool(0.15):
                return BlockType.L_SHAPED
            return BlockType.STANDARD

        elif zone_type == ZoneType.SUBURB:
            # Suburbs - mostly standard
            return BlockType.STANDARD

        return BlockType.STANDARD

    def _get_setback(self, cell: GridCell) -> float:
        """Get setback distance from road edge."""
        zone_type = cell.zone_type

        # Default setback if no zone type
        if zone_type is None:
            return 3.0

        # Setback varies by zone type
        setbacks: dict[ZoneType, float] = {
            ZoneType.MODERN_CBD: 5.0,  # Larger setbacks in CBD
            ZoneType.SUBURB: 4.0,  # Medium setbacks
            ZoneType.OLD_DOWNTOWN: 2.0,  # Minimal setbacks
            ZoneType.TRADITIONAL: 1.0,  # Very tight to street
            ZoneType.INDUSTRIAL: 3.0,
        }

        return setbacks.get(zone_type, 3.0)

    def get_blocks_by_zone(self, zone_type: ZoneType) -> list[Block]:
        """Get all blocks in a specific zone type."""
        return [b for b in self.blocks if b.zone_type == zone_type]

    def get_block_count(self) -> int:
        """Get total number of blocks."""
        return len(self.blocks)

    def get_total_block_area(self) -> float:
        """Get total block area in square meters."""
        return sum(b.area for b in self.blocks)
