"""
Saigon Downtown example - generates District 1 style area.
"""

import sys
import os

project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from config.city_config import CityConfig, TimeOfDay
from generators.city import CityGenerator


def main():
    """Generate a District 1 style downtown area."""

    print("=== Saigon Downtown (District 1 Style) ===")

    config = CityConfig.old_downtown(size=(25, 25))

    # High density, lots of activity
    config.vehicles.motorbike_density = 5.0
    config.props.include_vendors = True
    config.props.vendor_density = 1.5
    config.props.include_neon_signs = True

    # Evening atmosphere
    config.time_of_day = TimeOfDay.DUSK

    generator = CityGenerator(config)
    generator.generate()

    print("Done! District 1 style city generated.")


if __name__ == "__main__":
    main()
