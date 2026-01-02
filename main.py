"""
BPY-City: Procedural Modern City Generator for Blender 5.0

Main entry point for running city generation.

Usage:
    1. Open Blender 5.0+
    2. Go to Scripting workspace
    3. Open this file (main.py)
    4. Run the script

Or from command line:
    blender --background --python main.py
"""

import sys
import os

# Add project root to path
project_root = os.path.dirname(os.path.abspath(__file__))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

# Import after path setup
import bpy
from config.city_config import CityConfig, DetailLevel, TimeOfDay
from generators.city import CityGenerator
from utils.blender5_compat import print_version_info


def main():
    """Main entry point for city generation."""

    # Print Blender version info
    print_version_info()

    # ===========================================
    # CONFIGURATION
    # Choose your city type by uncommenting one:
    # ===========================================

    # Option 1: Full Saigon-inspired mixed city (default)
    config = CityConfig.saigon_mixed(size=(30, 30))

    # Option 2: Quick demo (fast generation for testing)
    # config = CityConfig.quick_demo()

    # Option 3: Modern CBD only (Thu Thiem style)
    # config = CityConfig.modern_cbd(size=(15, 15))

    # Option 4: Old downtown only (District 1 style)
    # config = CityConfig.old_downtown(size=(20, 20))

    # Option 5: Suburban area (Phu My Hung style)
    # config = CityConfig.suburb(size=(25, 25))

    # Option 6: Traditional residential
    # config = CityConfig.traditional_residential(size=(15, 15))

    # ===========================================
    # CUSTOMIZATION
    # ===========================================

    # Set a specific seed for reproducible results
    # config.seed = 42

    # Adjust time of day
    # config.time_of_day = TimeOfDay.DUSK
    # config.time_of_day = TimeOfDay.NIGHT

    # Adjust detail level
    # config.detail_level = DetailLevel.LOW  # Fast
    # config.detail_level = DetailLevel.HIGH  # Slow but detailed

    # CPU optimization (already enabled by default for weak GPU)
    config.performance.prefer_cpu_rendering = True
    config.performance.use_instancing = True

    # ===========================================
    # GENERATE CITY
    # ===========================================

    generator = CityGenerator(config)
    generator.generate(clean_scene=True)

    print("\nCity generation complete!")
    print("You can now:")
    print("  - Press F12 to render")
    print("  - Navigate viewport with middle mouse")
    print("  - Adjust materials in the Shading workspace")


if __name__ == "__main__":
    main()
