"""
Thu Thiem Modern CBD example - generates modern skyscraper district.
"""

import sys
import os

project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from config.city_config import CityConfig, TimeOfDay
from generators.city import CityGenerator


def main():
    """Generate a Thu Thiem style modern CBD."""

    print("=== Thu Thiem Modern CBD ===")

    config = CityConfig.modern_cbd(size=(20, 20))

    # Modern area - cleaner, more cars, less motorbikes
    config.vehicles.motorbike_density = 1.5
    config.vehicles.car_density = 2.0

    # Green spaces
    config.vegetation.street_tree_density = 4.0

    # Include river
    config.include_river = True

    # Daytime for glass reflections
    config.time_of_day = TimeOfDay.DAY

    generator = CityGenerator(config)
    generator.generate()

    print("Done! Modern CBD generated.")


if __name__ == "__main__":
    main()
