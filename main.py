"""
BPY-City: Asset-Based City Generator for Blender 5.0

Usage:
    blender --background --python main.py

Output:
    city_preview.blend
"""

import sys
import os

# Add project root to path
project_root = os.path.dirname(os.path.abspath(__file__))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from generators.city import generate_asset_city


def main():
    """Generate the city and save to city_preview.blend."""
    print("=" * 60)
    print("BPY-City Generator")
    print("=" * 60)

    output_path = os.path.join(project_root, "city_preview.blend")

    generate_asset_city(
        grid_size=(8, 8),
        output_path=output_path,
    )

    print(f"\nSaved to: {output_path}")
    print("Done!")


if __name__ == "__main__":
    main()
