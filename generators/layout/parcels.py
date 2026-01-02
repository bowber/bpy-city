"""
Parcel generation for bpy-city.
Handles subdivision of blocks into individual building lots.
"""

from dataclasses import dataclass, field
from typing import Optional
from enum import Enum, auto

from utils.random_utils import SeededRandom
from config.city_config import CityConfig, ZoneType, BuildingConfig
from .blocks import Block, BlockType


class ParcelType(Enum):
    """Type of parcel/lot."""

    BUILDING = auto()  # Regular building lot
    COURTYARD = auto()  # Interior courtyard
    ALLEY = auto()  # Alley space
    PARKING = auto()  # Parking area
    SETBACK = auto()  # Required setback area


@dataclass
class Parcel:
    """Represents a building parcel/lot within a block."""

    parcel_id: int
    block: Block
    parcel_type: ParcelType = ParcelType.BUILDING

    # World coordinates
    x: float = 0.0
    y: float = 0.0
    width: float = 10.0
    depth: float = 20.0

    # Rotation (0, 90, 180, 270 degrees)
    rotation: float = 0.0

    # Building parameters (if parcel_type == BUILDING)
    min_floors: int = 1
    max_floors: int = 5
    building_type: Optional[str] = None

    # Frontage (which direction faces the road)
    frontage_direction: str = "south"  # north, south, east, west

    @property
    def center(self) -> tuple[float, float]:
        """Get parcel center."""
        return (self.x + self.width / 2, self.y + self.depth / 2)

    @property
    def bounds(self) -> tuple[float, float, float, float]:
        """Get parcel bounds."""
        return (self.x, self.y, self.x + self.width, self.y + self.depth)

    @property
    def area(self) -> float:
        """Get parcel area in square meters."""
        return self.width * self.depth


class ParcelGenerator:
    """
    Generates parcels (building lots) within city blocks.

    Subdivides blocks into individual lots based on zone type
    and building configuration.
    """

    def __init__(self, config: CityConfig, rng: SeededRandom):
        """
        Initialize parcel generator.

        Args:
            config: City configuration
            rng: Seeded random generator
        """
        self.config = config
        self.rng = rng
        self._parcel_counter = 0

    def generate_parcels(self, block: Block) -> list[Parcel]:
        """
        Generate parcels for a block.

        Args:
            block: The block to subdivide

        Returns:
            List of parcels
        """
        zone_type = block.zone_type

        if zone_type == ZoneType.MODERN_CBD:
            return self._generate_cbd_parcels(block)
        elif zone_type == ZoneType.TRADITIONAL:
            return self._generate_traditional_parcels(block)
        elif zone_type == ZoneType.OLD_DOWNTOWN:
            return self._generate_downtown_parcels(block)
        elif zone_type == ZoneType.SUBURB:
            return self._generate_suburb_parcels(block)
        elif zone_type == ZoneType.INDUSTRIAL:
            return self._generate_industrial_parcels(block)
        else:
            return self._generate_standard_parcels(block)

    def _generate_cbd_parcels(self, block: Block) -> list[Parcel]:
        """
        Generate parcels for CBD zone.

        CBD typically has 1-2 large buildings per block with
        podium bases and towers.
        """
        parcels = []

        # CBD: Usually one or two large parcels per block
        if self.rng.bool(0.7):
            # Single large parcel
            parcel = self._create_parcel(
                block=block,
                x=block.x,
                y=block.y,
                width=block.width,
                depth=block.depth,
                building_type="skyscraper",
                min_floors=15,
                max_floors=88,
            )
            parcels.append(parcel)
        else:
            # Two parcels
            split = block.width * self.rng.uniform(0.4, 0.6)
            gap = 5.0  # Gap between buildings

            parcel1 = self._create_parcel(
                block=block,
                x=block.x,
                y=block.y,
                width=split - gap / 2,
                depth=block.depth,
                building_type="skyscraper",
                min_floors=20,
                max_floors=60,
            )
            parcels.append(parcel1)

            parcel2 = self._create_parcel(
                block=block,
                x=block.x + split + gap / 2,
                y=block.y,
                width=block.width - split - gap / 2,
                depth=block.depth,
                building_type="skyscraper",
                min_floors=15,
                max_floors=50,
            )
            parcels.append(parcel2)

        return parcels

    def _generate_traditional_parcels(self, block: Block) -> list[Parcel]:
        """
        Generate parcels for traditional residential zone.

        Traditional areas have narrow, deep tube houses (nhà ống)
        with minimal spacing.
        """
        parcels = []

        # Tube house dimensions
        min_width, max_width = self.config.buildings.tube_house_width
        min_depth, max_depth = self.config.buildings.tube_house_depth

        # Include alley through block?
        include_alley = self.rng.bool(0.6)
        alley_width = self.rng.uniform(2.0, 4.0) if include_alley else 0.0

        # Determine primary frontage direction
        if block.frontage_south:
            primary_direction = "south"
        elif block.frontage_north:
            primary_direction = "north"
        elif block.frontage_east:
            primary_direction = "east"
        else:
            primary_direction = "west"

        # Fill block with tube houses
        current_x = block.x
        row = 0

        while current_x < block.x + block.width - min_width:
            # Random width for this house
            house_width = self.rng.uniform(min_width, max_width)
            house_width = min(house_width, block.x + block.width - current_x)

            if house_width < min_width:
                break

            # House depth depends on block depth and alley
            if include_alley:
                # Houses on both sides of alley
                house_depth = (block.depth - alley_width) / 2

                # Front row
                parcel = self._create_parcel(
                    block=block,
                    x=current_x,
                    y=block.y,
                    width=house_width,
                    depth=min(house_depth, max_depth),
                    building_type="tube_house",
                    min_floors=3,
                    max_floors=5,
                    frontage_direction=primary_direction,
                )
                parcels.append(parcel)

                # Back row (faces alley)
                parcel_back = self._create_parcel(
                    block=block,
                    x=current_x,
                    y=block.y + house_depth + alley_width,
                    width=house_width,
                    depth=min(house_depth, max_depth),
                    building_type="tube_house",
                    min_floors=2,
                    max_floors=4,
                    frontage_direction="south" if primary_direction == "north" else "north",
                )
                parcels.append(parcel_back)
            else:
                # Single row of deeper houses
                house_depth = min(block.depth, max_depth)

                parcel = self._create_parcel(
                    block=block,
                    x=current_x,
                    y=block.y,
                    width=house_width,
                    depth=house_depth,
                    building_type="tube_house",
                    min_floors=3,
                    max_floors=5,
                    frontage_direction=primary_direction,
                )
                parcels.append(parcel)

            current_x += house_width + 0.1  # Minimal gap

        return parcels

    def _generate_downtown_parcels(self, block: Block) -> list[Parcel]:
        """
        Generate parcels for old downtown zone.

        Mix of shophouses (wider than tube houses) and
        occasional colonial buildings.
        """
        parcels = []

        min_width, max_width = self.config.buildings.shophouse_width
        min_depth, max_depth = self.config.buildings.shophouse_depth

        current_x = block.x

        while current_x < block.x + block.width - min_width:
            house_width = self.rng.uniform(min_width, max_width)
            house_width = min(house_width, block.x + block.width - current_x)

            if house_width < min_width:
                break

            house_depth = min(block.depth, self.rng.uniform(min_depth, max_depth))

            # Determine building type
            if self.rng.bool(0.15):
                building_type = "colonial"
                min_floors, max_floors = 2, 4
            else:
                building_type = "shophouse"
                min_floors, max_floors = 3, 6

            parcel = self._create_parcel(
                block=block,
                x=current_x,
                y=block.y,
                width=house_width,
                depth=house_depth,
                building_type=building_type,
                min_floors=min_floors,
                max_floors=max_floors,
            )
            parcels.append(parcel)

            current_x += house_width + 0.5  # Small gap

        return parcels

    def _generate_suburb_parcels(self, block: Block) -> list[Parcel]:
        """
        Generate parcels for suburban zone.

        Planned developments with apartment buildings,
        more regular spacing and green areas.
        """
        parcels = []

        # Larger footprints for apartments
        building_width = self.rng.uniform(25.0, 40.0)
        building_depth = self.rng.uniform(15.0, 30.0)

        # Grid of buildings with spacing
        spacing = self.rng.uniform(10.0, 20.0)

        current_y = block.y
        while current_y + building_depth <= block.y + block.depth:
            current_x = block.x

            while current_x + building_width <= block.x + block.width:
                parcel = self._create_parcel(
                    block=block,
                    x=current_x,
                    y=current_y,
                    width=building_width,
                    depth=building_depth,
                    building_type="apartment",
                    min_floors=8,
                    max_floors=20,
                )
                parcels.append(parcel)

                current_x += building_width + spacing

            current_y += building_depth + spacing

        return parcels

    def _generate_industrial_parcels(self, block: Block) -> list[Parcel]:
        """
        Generate parcels for industrial zone.

        Large warehouse and factory buildings.
        """
        parcels = []

        # Industrial buildings are large
        if self.rng.bool(0.6):
            # Single large building
            parcel = self._create_parcel(
                block=block,
                x=block.x,
                y=block.y,
                width=block.width,
                depth=block.depth,
                building_type="warehouse",
                min_floors=1,
                max_floors=2,
            )
            parcels.append(parcel)
        else:
            # Multiple smaller warehouses
            count = self.rng.randint(2, 4)
            warehouse_width = (block.width - (count - 1) * 5) / count

            for i in range(count):
                parcel = self._create_parcel(
                    block=block,
                    x=block.x + i * (warehouse_width + 5),
                    y=block.y,
                    width=warehouse_width,
                    depth=block.depth * 0.8,
                    building_type="warehouse",
                    min_floors=1,
                    max_floors=2,
                )
                parcels.append(parcel)

        return parcels

    def _generate_standard_parcels(self, block: Block) -> list[Parcel]:
        """Generate standard parcels when zone type is unknown."""
        return self._generate_downtown_parcels(block)

    def _create_parcel(
        self,
        block: Block,
        x: float,
        y: float,
        width: float,
        depth: float,
        building_type: str,
        min_floors: int,
        max_floors: int,
        frontage_direction: str = "south",
    ) -> Parcel:
        """Create a parcel with given parameters."""
        self._parcel_counter += 1

        return Parcel(
            parcel_id=self._parcel_counter,
            block=block,
            parcel_type=ParcelType.BUILDING,
            x=x,
            y=y,
            width=width,
            depth=depth,
            building_type=building_type,
            min_floors=min_floors,
            max_floors=max_floors,
            frontage_direction=frontage_direction,
        )
