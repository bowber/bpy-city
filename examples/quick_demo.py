"""
Quick demo example - generates a small city for testing.
"""

import sys
import os

project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from config.city_config import CityConfig
from generators.city import CityGenerator


def main():
    """Generate a quick demo city."""

    print("=== BPY-City Quick Demo ===")
    print("Generating a small test city...")

    # Small, fast configuration
    config = CityConfig.quick_demo()

    # Even smaller for very fast testing
    config.city_size = (8, 8)

    # Generate
    generator = CityGenerator(config)
    generator.generate()

    print("Done! Press F12 to render.")


if __name__ == "__main__":
    main()
