"""
City configuration module for bpy-city.
Defines all configuration options for procedural city generation.
"""

from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Optional
import random


class ZoneType(Enum):
    """Types of urban zones."""

    OLD_DOWNTOWN = auto()  # District 1 style - colonial + shophouses
    MODERN_CBD = auto()  # Thu Thiem style - skyscrapers
    SUBURB = auto()  # Phu My Hung style - planned mid-rise
    TRADITIONAL = auto()  # Districts 3,5,10 - tube houses, alleys
    INDUSTRIAL = auto()  # Warehouses, factories
    PARK = auto()  # Green spaces
    WATER = auto()  # Rivers, canals
    MIXED = auto()  # Automatic mixed zones


class DetailLevel(Enum):
    """Level of detail for generation."""

    LOW = auto()  # Fast generation, good for aerial views
    MEDIUM = auto()  # Balanced - recommended for most uses
    HIGH = auto()  # Detailed, slower generation


class TimeOfDay(Enum):
    """Time of day for lighting setup."""

    DAY = auto()  # Full sunlight
    DUSK = auto()  # Golden hour
    NIGHT = auto()  # Night with artificial lighting


@dataclass
class BuildingConfig:
    """Configuration for building generation."""

    # Height ranges by type (in floors)
    skyscraper_floors: tuple[int, int] = (30, 88)
    apartment_floors: tuple[int, int] = (10, 25)
    shophouse_floors: tuple[int, int] = (3, 6)
    colonial_floors: tuple[int, int] = (2, 4)
    tube_house_floors: tuple[int, int] = (3, 5)
    warehouse_floors: tuple[int, int] = (1, 2)

    # Floor height in meters
    floor_height: float = 3.2
    ground_floor_height: float = 4.0  # Taller for retail

    # Building dimensions (width x depth in meters)
    tube_house_width: tuple[float, float] = (3.5, 5.0)
    tube_house_depth: tuple[float, float] = (15.0, 30.0)
    shophouse_width: tuple[float, float] = (4.0, 8.0)
    shophouse_depth: tuple[float, float] = (20.0, 35.0)

    # Features
    include_windows: bool = True
    include_doors: bool = True
    include_balconies: bool = True
    include_ac_units: bool = True
    include_rooftop_elements: bool = True  # Water tanks, etc.
    include_signage: bool = True

    # Interior generation
    include_interiors: bool = False
    interior_furniture: bool = False


@dataclass
class RoadConfig:
    """Configuration for road network."""

    # Road widths in meters
    boulevard_width: float = 35.0
    main_street_width: float = 22.0
    side_street_width: float = 14.0
    alley_width: tuple[float, float] = (2.0, 6.0)

    # Sidewalk widths
    boulevard_sidewalk: float = 5.0
    main_sidewalk: float = 3.5
    side_sidewalk: float = 2.5

    # Features
    include_markings: bool = True
    include_crosswalks: bool = True
    include_medians: bool = True
    include_bike_lanes: bool = True

    # Traffic infrastructure
    include_traffic_lights: bool = True
    include_street_lights: bool = True
    include_signs: bool = True


@dataclass
class VegetationConfig:
    """Configuration for trees and plants."""

    include_street_trees: bool = True
    include_park_trees: bool = True
    include_potted_plants: bool = True

    # Tree density (trees per 100m of street)
    street_tree_density: float = 3.0
    park_tree_density: float = 8.0

    # Tree types (tropical)
    tree_types: list[str] = field(
        default_factory=lambda: ["palm", "banyan", "tamarind", "frangipani", "bougainvillea"]
    )


@dataclass
class VehicleConfig:
    """Configuration for vehicles."""

    include_cars: bool = True
    include_motorbikes: bool = True  # Essential for Saigon!
    include_bicycles: bool = True
    include_trucks: bool = True

    # Density (vehicles per 100m² of parking area)
    car_density: float = 0.5
    motorbike_density: float = 3.0  # Much higher - Saigon style
    bicycle_density: float = 0.3

    # Parking
    include_street_parking: bool = True
    include_sidewalk_parking: bool = True  # Motorbikes on sidewalks


@dataclass
class PropConfig:
    """Configuration for urban props."""

    include_street_furniture: bool = True  # Benches, trash cans
    include_vendors: bool = True  # Street food carts
    include_power_lines: bool = True  # Overhead wires
    include_neon_signs: bool = True
    include_banners: bool = True

    # Density
    vendor_density: float = 0.5  # Per 100m of street


@dataclass
class PerformanceConfig:
    """Performance optimization settings."""

    # Instancing - critical for performance
    use_instancing: bool = True
    instance_buildings: bool = True
    instance_props: bool = True
    instance_vehicles: bool = True
    instance_trees: bool = True

    # LOD (Level of Detail)
    lod_enabled: bool = True
    lod_distance_near: float = 100.0  # Full detail
    lod_distance_mid: float = 300.0  # Reduced detail
    lod_distance_far: float = 500.0  # Minimal detail

    # Viewport optimization
    viewport_simplify: bool = True
    max_viewport_subdivisions: int = 2

    # Rendering
    prefer_cpu_rendering: bool = True
    render_samples: int = 128
    viewport_samples: int = 32


@dataclass
class ZoneConfig:
    """Configuration for a specific zone."""

    zone_type: ZoneType
    weight: float = 1.0  # Relative probability

    # Zone-specific overrides
    building_density: float = 0.7  # 0.0 - 1.0
    max_building_height: int = 10  # Floors
    min_building_height: int = 2

    # Street pattern
    use_grid: bool = True
    grid_irregularity: float = 0.0  # 0.0 = perfect grid, 1.0 = organic
    include_alleys: bool = False
    alley_density: float = 0.0

    @classmethod
    def old_downtown(cls) -> "ZoneConfig":
        """District 1 style configuration."""
        return cls(
            zone_type=ZoneType.OLD_DOWNTOWN,
            building_density=0.85,
            max_building_height=6,
            min_building_height=2,
            use_grid=True,
            grid_irregularity=0.2,
            include_alleys=True,
            alley_density=0.3,
        )

    @classmethod
    def modern_cbd(cls) -> "ZoneConfig":
        """Thu Thiem style configuration."""
        return cls(
            zone_type=ZoneType.MODERN_CBD,
            building_density=0.5,
            max_building_height=88,
            min_building_height=15,
            use_grid=True,
            grid_irregularity=0.0,
            include_alleys=False,
        )

    @classmethod
    def suburb(cls) -> "ZoneConfig":
        """Phu My Hung style configuration."""
        return cls(
            zone_type=ZoneType.SUBURB,
            building_density=0.6,
            max_building_height=25,
            min_building_height=8,
            use_grid=True,
            grid_irregularity=0.1,
            include_alleys=False,
        )

    @classmethod
    def traditional(cls) -> "ZoneConfig":
        """Traditional residential configuration."""
        return cls(
            zone_type=ZoneType.TRADITIONAL,
            building_density=0.9,
            max_building_height=5,
            min_building_height=2,
            use_grid=False,
            grid_irregularity=0.5,
            include_alleys=True,
            alley_density=0.7,
        )

    @classmethod
    def industrial(cls) -> "ZoneConfig":
        """Industrial zone configuration."""
        return cls(
            zone_type=ZoneType.INDUSTRIAL,
            building_density=0.4,
            max_building_height=3,
            min_building_height=1,
            use_grid=True,
            grid_irregularity=0.1,
            include_alleys=False,
        )


@dataclass
class CityConfig:
    """Main configuration for city generation."""

    # City dimensions
    city_size: tuple[int, int] = (50, 50)  # Grid size in blocks
    block_size: float = 100.0  # Meters per block

    # Randomization
    seed: Optional[int] = None  # None = random seed

    # Detail and quality
    detail_level: DetailLevel = DetailLevel.MEDIUM

    # Zone configuration
    zones: list[ZoneConfig] = field(default_factory=list)
    auto_zone_layout: bool = True  # Automatically arrange zones

    # Sub-configurations
    buildings: BuildingConfig = field(default_factory=BuildingConfig)
    roads: RoadConfig = field(default_factory=RoadConfig)
    vegetation: VegetationConfig = field(default_factory=VegetationConfig)
    vehicles: VehicleConfig = field(default_factory=VehicleConfig)
    props: PropConfig = field(default_factory=PropConfig)
    performance: PerformanceConfig = field(default_factory=PerformanceConfig)

    # Features
    include_river: bool = True
    river_width: float = 150.0  # Saigon River width

    # Lighting
    time_of_day: TimeOfDay = TimeOfDay.DAY

    # Export
    collection_name: str = "City"

    def __post_init__(self):
        """Initialize seed if not provided."""
        if self.seed is None:
            self.seed = random.randint(0, 2**32 - 1)

        # Set up default zones if none provided
        if not self.zones and self.auto_zone_layout:
            self._setup_default_zones()

    def _setup_default_zones(self):
        """Set up default Saigon-inspired zone layout."""
        self.zones = [
            ZoneConfig.old_downtown(),
            ZoneConfig.modern_cbd(),
            ZoneConfig.suburb(),
            ZoneConfig.traditional(),
            ZoneConfig.industrial(),
        ]

    @classmethod
    def saigon_mixed(cls, size: tuple[int, int] = (50, 50)) -> "CityConfig":
        """
        Create a full Saigon-inspired mixed city configuration.
        Includes all zone types with realistic proportions.
        """
        config = cls(
            city_size=size,
            block_size=100.0,
            detail_level=DetailLevel.MEDIUM,
            auto_zone_layout=True,
            include_river=True,
            time_of_day=TimeOfDay.DAY,
        )

        # Enhance motorbike presence (Saigon signature)
        config.vehicles.motorbike_density = 5.0
        config.vehicles.include_sidewalk_parking = True

        # Add power lines (characteristic of Saigon)
        config.props.include_power_lines = True
        config.props.include_vendors = True

        # AC units everywhere
        config.buildings.include_ac_units = True

        return config

    @classmethod
    def modern_cbd(cls, size: tuple[int, int] = (20, 20)) -> "CityConfig":
        """Thu Thiem style modern CBD only."""
        config = cls(
            city_size=size,
            block_size=120.0,
            detail_level=DetailLevel.MEDIUM,
            auto_zone_layout=False,
            include_river=True,
        )
        config.zones = [ZoneConfig.modern_cbd()]

        # Modern CBD has fewer motorbikes, more cars
        config.vehicles.motorbike_density = 1.0
        config.vehicles.car_density = 1.5

        # Cleaner infrastructure
        config.props.include_power_lines = False
        config.props.include_vendors = False

        return config

    @classmethod
    def old_downtown(cls, size: tuple[int, int] = (30, 30)) -> "CityConfig":
        """District 1 style old downtown."""
        config = cls(
            city_size=size,
            block_size=80.0,
            detail_level=DetailLevel.MEDIUM,
            auto_zone_layout=False,
            include_river=False,
        )
        config.zones = [ZoneConfig.old_downtown()]

        # High activity
        config.vehicles.motorbike_density = 4.0
        config.props.include_vendors = True
        config.props.vendor_density = 1.0

        return config

    @classmethod
    def suburb(cls, size: tuple[int, int] = (40, 40)) -> "CityConfig":
        """Phu My Hung style planned suburb."""
        config = cls(
            city_size=size,
            block_size=100.0,
            detail_level=DetailLevel.MEDIUM,
            auto_zone_layout=False,
            include_river=False,
        )
        config.zones = [ZoneConfig.suburb()]

        # Quieter area
        config.vehicles.motorbike_density = 2.0
        config.props.include_vendors = False

        # More vegetation
        config.vegetation.street_tree_density = 5.0

        return config

    @classmethod
    def traditional_residential(cls, size: tuple[int, int] = (25, 25)) -> "CityConfig":
        """Traditional tube house neighborhood."""
        config = cls(
            city_size=size,
            block_size=60.0,  # Smaller blocks, denser
            detail_level=DetailLevel.MEDIUM,
            auto_zone_layout=False,
            include_river=False,
        )
        config.zones = [ZoneConfig.traditional()]

        # Very high density, local character
        config.vehicles.motorbike_density = 6.0
        config.props.include_vendors = True
        config.props.include_power_lines = True

        return config

    @classmethod
    def quick_demo(cls) -> "CityConfig":
        """Quick demo configuration for testing."""
        config = cls(
            city_size=(10, 10),
            block_size=100.0,
            detail_level=DetailLevel.LOW,
            auto_zone_layout=True,
            include_river=False,
        )

        # Reduce complexity
        config.buildings.include_interiors = False
        config.vegetation.include_potted_plants = False
        config.props.include_vendors = False
        config.props.include_power_lines = False

        # Maximize instancing
        config.performance.use_instancing = True

        return config

    def get_total_area(self) -> float:
        """Get total city area in square meters."""
        return self.city_size[0] * self.block_size * self.city_size[1] * self.block_size

    def get_estimated_buildings(self) -> int:
        """Estimate total number of buildings."""
        avg_density = sum(z.building_density for z in self.zones) / len(self.zones)
        blocks = self.city_size[0] * self.city_size[1]
        buildings_per_block = 4 * avg_density  # Rough estimate
        return int(blocks * buildings_per_block)

    def validate(self) -> list[str]:
        """Validate configuration, return list of warnings."""
        warnings = []

        if self.city_size[0] < 3 or self.city_size[1] < 3:
            warnings.append("City size very small, recommend at least 3x3 blocks")

        if self.city_size[0] > 100 or self.city_size[1] > 100:
            warnings.append("Very large city, generation may take a long time")

        if not self.zones:
            warnings.append("No zones configured, will generate empty city")

        if self.detail_level == DetailLevel.HIGH and not self.performance.use_instancing:
            warnings.append("High detail without instancing may cause memory issues")

        return warnings
