"""
Full mixed city example - generates complete Saigon-inspired city.
"""

import sys
import os

project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from config.city_config import CityConfig, DetailLevel, TimeOfDay
from generators.city import CityGenerator


def main():
    """Generate a full mixed city with all zone types."""

    print("=== Full Saigon-Inspired City ===")
    print("This may take several minutes for large cities...")

    # Large mixed city
    config = CityConfig.saigon_mixed(size=(40, 40))

    # Medium detail for balance
    config.detail_level = DetailLevel.MEDIUM

    # Include all features
    config.include_river = True
    config.buildings.include_interiors = False  # Disable for performance
    config.buildings.include_ac_units = True
    config.buildings.include_signage = True

    # Full Vietnamese character
    config.vehicles.motorbike_density = 4.0
    config.props.include_vendors = True
    config.props.include_power_lines = True

    # Dusk for dramatic lighting
    config.time_of_day = TimeOfDay.DUSK

    # CPU rendering
    config.performance.prefer_cpu_rendering = True
    config.performance.use_instancing = True

    generator = CityGenerator(config)
    generator.generate()

    print("Done! Full city generated.")
    print(f"Total buildings: {generator.stats['buildings_generated']}")
    print(f"Generation time: {generator.stats['generation_time']:.2f}s")


if __name__ == "__main__":
    main()
