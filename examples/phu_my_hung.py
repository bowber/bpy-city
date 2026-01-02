"""
Phu My Hung example - generates planned suburban area.
"""

import sys
import os

project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from config.city_config import CityConfig
from generators.city import CityGenerator


def main():
    """Generate a Phu My Hung style planned suburb."""

    print("=== Phu My Hung Style Suburb ===")

    config = CityConfig.suburb(size=(30, 30))

    # Quieter, more organized
    config.vehicles.motorbike_density = 2.0
    config.props.include_vendors = False

    # Lots of greenery
    config.vegetation.street_tree_density = 6.0
    config.vegetation.park_tree_density = 10.0

    generator = CityGenerator(config)
    generator.generate()

    print("Done! Suburban area generated.")


if __name__ == "__main__":
    main()
