"""
Test script for bpy-city.
Run this in Blender's scripting environment to verify all modules work.

Usage:
    1. Open Blender 5.0
    2. Go to Scripting workspace
    3. Open this file
    4. Click "Run Script"
"""

import sys
import os

# Add the project directory to the path
project_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_dir not in sys.path:
    sys.path.insert(0, project_dir)

import bpy
import time


def test_imports():
    """Test that all modules can be imported."""
    print("\n" + "=" * 60)
    print("TESTING IMPORTS")
    print("=" * 60)

    errors = []

    # Config
    try:
        from config.city_config import CityConfig, ZoneType, DetailLevel

        print("✓ config.city_config")
    except Exception as e:
        errors.append(f"✗ config.city_config: {e}")
        print(f"✗ config.city_config: {e}")

    # Utils
    try:
        from utils.random_utils import SeededRandom

        print("✓ utils.random_utils")
    except Exception as e:
        errors.append(f"✗ utils.random_utils: {e}")
        print(f"✗ utils.random_utils: {e}")

    try:
        from utils.mesh_utils import create_box, create_cylinder

        print("✓ utils.mesh_utils")
    except Exception as e:
        errors.append(f"✗ utils.mesh_utils: {e}")
        print(f"✗ utils.mesh_utils: {e}")

    try:
        from utils.cleanup import reset_scene

        print("✓ utils.cleanup")
    except Exception as e:
        errors.append(f"✗ utils.cleanup: {e}")
        print(f"✗ utils.cleanup: {e}")

    try:
        from utils.collections import create_city_collections

        print("✓ utils.collections")
    except Exception as e:
        errors.append(f"✗ utils.collections: {e}")
        print(f"✗ utils.collections: {e}")

    try:
        from utils.blender5_compat import setup_cpu_rendering

        print("✓ utils.blender5_compat")
    except Exception as e:
        errors.append(f"✗ utils.blender5_compat: {e}")
        print(f"✗ utils.blender5_compat: {e}")

    # Layout
    try:
        from generators.layout.grid import CityGrid

        print("✓ generators.layout.grid")
    except Exception as e:
        errors.append(f"✗ generators.layout.grid: {e}")
        print(f"✗ generators.layout.grid: {e}")

    try:
        from generators.layout.zones import ZoneManager

        print("✓ generators.layout.zones")
    except Exception as e:
        errors.append(f"✗ generators.layout.zones: {e}")
        print(f"✗ generators.layout.zones: {e}")

    try:
        from generators.layout.blocks import BlockGenerator

        print("✓ generators.layout.blocks")
    except Exception as e:
        errors.append(f"✗ generators.layout.blocks: {e}")
        print(f"✗ generators.layout.blocks: {e}")

    try:
        from generators.layout.parcels import ParcelGenerator

        print("✓ generators.layout.parcels")
    except Exception as e:
        errors.append(f"✗ generators.layout.parcels: {e}")
        print(f"✗ generators.layout.parcels: {e}")

    # Buildings
    try:
        from generators.buildings.skyscraper import SkyscraperGenerator

        print("✓ generators.buildings.skyscraper")
    except Exception as e:
        errors.append(f"✗ generators.buildings.skyscraper: {e}")
        print(f"✗ generators.buildings.skyscraper: {e}")

    try:
        from generators.buildings.apartment import ApartmentGenerator

        print("✓ generators.buildings.apartment")
    except Exception as e:
        errors.append(f"✗ generators.buildings.apartment: {e}")
        print(f"✗ generators.buildings.apartment: {e}")

    try:
        from generators.buildings.shophouse import ShophouseGenerator

        print("✓ generators.buildings.shophouse")
    except Exception as e:
        errors.append(f"✗ generators.buildings.shophouse: {e}")
        print(f"✗ generators.buildings.shophouse: {e}")

    try:
        from generators.buildings.colonial import ColonialGenerator

        print("✓ generators.buildings.colonial")
    except Exception as e:
        errors.append(f"✗ generators.buildings.colonial: {e}")
        print(f"✗ generators.buildings.colonial: {e}")

    try:
        from generators.buildings.industrial import IndustrialGenerator

        print("✓ generators.buildings.industrial")
    except Exception as e:
        errors.append(f"✗ generators.buildings.industrial: {e}")
        print(f"✗ generators.buildings.industrial: {e}")

    # Building components
    try:
        from generators.buildings.components.windows import WindowGenerator, WindowStyle

        print("✓ generators.buildings.components.windows")
    except Exception as e:
        errors.append(f"✗ generators.buildings.components.windows: {e}")
        print(f"✗ generators.buildings.components.windows: {e}")

    try:
        from generators.buildings.components.doors import DoorGenerator, DoorStyle

        print("✓ generators.buildings.components.doors")
    except Exception as e:
        errors.append(f"✗ generators.buildings.components.doors: {e}")
        print(f"✗ generators.buildings.components.doors: {e}")

    try:
        from generators.buildings.components.balconies import BalconyGenerator, BalconyStyle

        print("✓ generators.buildings.components.balconies")
    except Exception as e:
        errors.append(f"✗ generators.buildings.components.balconies: {e}")
        print(f"✗ generators.buildings.components.balconies: {e}")

    try:
        from generators.buildings.components.ac_units import ACUnitGenerator, ACUnitStyle

        print("✓ generators.buildings.components.ac_units")
    except Exception as e:
        errors.append(f"✗ generators.buildings.components.ac_units: {e}")
        print(f"✗ generators.buildings.components.ac_units: {e}")

    try:
        from generators.buildings.components.rooftop import RooftopGenerator

        print("✓ generators.buildings.components.rooftop")
    except Exception as e:
        errors.append(f"✗ generators.buildings.components.rooftop: {e}")
        print(f"✗ generators.buildings.components.rooftop: {e}")

    try:
        from generators.buildings.components.facades import FacadeGenerator, FacadeStyle

        print("✓ generators.buildings.components.facades")
    except Exception as e:
        errors.append(f"✗ generators.buildings.components.facades: {e}")
        print(f"✗ generators.buildings.components.facades: {e}")

    # Vehicles
    try:
        from generators.vehicles.motorbike import MotorbikeGenerator

        print("✓ generators.vehicles.motorbike")
    except Exception as e:
        errors.append(f"✗ generators.vehicles.motorbike: {e}")
        print(f"✗ generators.vehicles.motorbike: {e}")

    try:
        from generators.vehicles.car import CarGenerator

        print("✓ generators.vehicles.car")
    except Exception as e:
        errors.append(f"✗ generators.vehicles.car: {e}")
        print(f"✗ generators.vehicles.car: {e}")

    try:
        from generators.vehicles.bicycle import BicycleGenerator

        print("✓ generators.vehicles.bicycle")
    except Exception as e:
        errors.append(f"✗ generators.vehicles.bicycle: {e}")
        print(f"✗ generators.vehicles.bicycle: {e}")

    # Props
    try:
        from generators.props.street_lights import StreetLightGenerator

        print("✓ generators.props.street_lights")
    except Exception as e:
        errors.append(f"✗ generators.props.street_lights: {e}")
        print(f"✗ generators.props.street_lights: {e}")

    try:
        from generators.props.power_lines import PowerLineGenerator

        print("✓ generators.props.power_lines")
    except Exception as e:
        errors.append(f"✗ generators.props.power_lines: {e}")
        print(f"✗ generators.props.power_lines: {e}")

    try:
        from generators.props.street_furniture import StreetFurnitureGenerator

        print("✓ generators.props.street_furniture")
    except Exception as e:
        errors.append(f"✗ generators.props.street_furniture: {e}")
        print(f"✗ generators.props.street_furniture: {e}")

    try:
        from generators.props.vendors import VendorGenerator

        print("✓ generators.props.vendors")
    except Exception as e:
        errors.append(f"✗ generators.props.vendors: {e}")
        print(f"✗ generators.props.vendors: {e}")

    # Urban
    try:
        from generators.urban.trees import TreeGenerator

        print("✓ generators.urban.trees")
    except Exception as e:
        errors.append(f"✗ generators.urban.trees: {e}")
        print(f"✗ generators.urban.trees: {e}")

    try:
        from generators.urban.water import WaterGenerator

        print("✓ generators.urban.water")
    except Exception as e:
        errors.append(f"✗ generators.urban.water: {e}")
        print(f"✗ generators.urban.water: {e}")

    # Infrastructure
    try:
        from generators.infrastructure.roads import RoadGenerator

        print("✓ generators.infrastructure.roads")
    except Exception as e:
        errors.append(f"✗ generators.infrastructure.roads: {e}")
        print(f"✗ generators.infrastructure.roads: {e}")

    try:
        from generators.infrastructure.sidewalks import SidewalkGenerator

        print("✓ generators.infrastructure.sidewalks")
    except Exception as e:
        errors.append(f"✗ generators.infrastructure.sidewalks: {e}")
        print(f"✗ generators.infrastructure.sidewalks: {e}")

    # Main generator
    try:
        from generators.city import CityGenerator

        print("✓ generators.city")
    except Exception as e:
        errors.append(f"✗ generators.city: {e}")
        print(f"✗ generators.city: {e}")

    # Materials
    try:
        from materials.building_materials import BuildingMaterials

        print("✓ materials.building_materials")
    except Exception as e:
        errors.append(f"✗ materials.building_materials: {e}")
        print(f"✗ materials.building_materials: {e}")

    try:
        from materials.road_materials import RoadMaterials

        print("✓ materials.road_materials")
    except Exception as e:
        errors.append(f"✗ materials.road_materials: {e}")
        print(f"✗ materials.road_materials: {e}")

    print("\n" + "-" * 60)
    if errors:
        print(f"IMPORT TEST: {len(errors)} ERRORS")
        for e in errors:
            print(f"  {e}")
        return False
    else:
        print("IMPORT TEST: ALL PASSED")
        return True


def test_basic_geometry():
    """Test basic geometry creation."""
    print("\n" + "=" * 60)
    print("TESTING BASIC GEOMETRY")
    print("=" * 60)

    from utils.mesh_utils import create_box, create_cylinder
    from utils.cleanup import reset_scene

    # Clean scene
    reset_scene()

    errors = []

    # Test box creation
    try:
        box = create_box("TestBox", 2, 3, 4, (0, 0, 0))
        assert box is not None, "Box is None"
        assert box.dimensions.x == 2, f"Box width incorrect: {box.dimensions.x}"
        assert box.dimensions.y == 3, f"Box depth incorrect: {box.dimensions.y}"
        assert box.dimensions.z == 4, f"Box height incorrect: {box.dimensions.z}"
        print("✓ create_box")
    except Exception as e:
        errors.append(f"✗ create_box: {e}")
        print(f"✗ create_box: {e}")

    # Test cylinder creation
    try:
        cyl = create_cylinder("TestCylinder", 1.5, 5, (5, 0, 0))
        assert cyl is not None, "Cylinder is None"
        print("✓ create_cylinder")
    except Exception as e:
        errors.append(f"✗ create_cylinder: {e}")
        print(f"✗ create_cylinder: {e}")

    print("\n" + "-" * 60)
    if errors:
        print(f"GEOMETRY TEST: {len(errors)} ERRORS")
        return False
    else:
        print("GEOMETRY TEST: ALL PASSED")
        return True


def test_building_components():
    """Test building component generators."""
    print("\n" + "=" * 60)
    print("TESTING BUILDING COMPONENTS")
    print("=" * 60)

    from utils.random_utils import SeededRandom
    from utils.cleanup import reset_scene
    from generators.buildings.components.windows import WindowGenerator, WindowStyle
    from generators.buildings.components.doors import DoorGenerator, DoorStyle
    from generators.buildings.components.balconies import BalconyGenerator, BalconyStyle
    from generators.buildings.components.ac_units import ACUnitGenerator, ACUnitStyle
    from generators.buildings.components.rooftop import RooftopGenerator

    reset_scene()
    rng = SeededRandom(12345)
    errors = []

    # Test window generator
    try:
        win_gen = WindowGenerator(rng, detail_level="medium")
        windows = win_gen.generate(0, 0, 3, WindowStyle.MODERN)
        assert len(windows) > 0, "No window objects created"
        print(f"✓ WindowGenerator ({len(windows)} objects)")
    except Exception as e:
        errors.append(f"✗ WindowGenerator: {e}")
        print(f"✗ WindowGenerator: {e}")

    # Test door generator
    try:
        door_gen = DoorGenerator(rng, detail_level="medium")
        doors = door_gen.generate(5, 0, 0, DoorStyle.RESIDENTIAL)
        assert len(doors) > 0, "No door objects created"
        print(f"✓ DoorGenerator ({len(doors)} objects)")
    except Exception as e:
        errors.append(f"✗ DoorGenerator: {e}")
        print(f"✗ DoorGenerator: {e}")

    # Test balcony generator
    try:
        bal_gen = BalconyGenerator(rng, detail_level="medium")
        balconies = bal_gen.generate(10, 0, 3, BalconyStyle.TRADITIONAL)
        assert len(balconies) > 0, "No balcony objects created"
        print(f"✓ BalconyGenerator ({len(balconies)} objects)")
    except Exception as e:
        errors.append(f"✗ BalconyGenerator: {e}")
        print(f"✗ BalconyGenerator: {e}")

    # Test AC unit generator
    try:
        ac_gen = ACUnitGenerator(rng, detail_level="medium")
        ac_units = ac_gen.generate(15, 0, 4, ACUnitStyle.SPLIT_OUTDOOR)
        assert len(ac_units) > 0, "No AC unit objects created"
        print(f"✓ ACUnitGenerator ({len(ac_units)} objects)")
    except Exception as e:
        errors.append(f"✗ ACUnitGenerator: {e}")
        print(f"✗ ACUnitGenerator: {e}")

    # Test rooftop generator
    try:
        roof_gen = RooftopGenerator(rng, detail_level="medium")
        rooftop = roof_gen.generate_water_tank(20, 0, 10)
        assert len(rooftop) > 0, "No rooftop objects created"
        print(f"✓ RooftopGenerator ({len(rooftop)} objects)")
    except Exception as e:
        errors.append(f"✗ RooftopGenerator: {e}")
        print(f"✗ RooftopGenerator: {e}")

    print("\n" + "-" * 60)
    if errors:
        print(f"COMPONENT TEST: {len(errors)} ERRORS")
        return False
    else:
        print("COMPONENT TEST: ALL PASSED")
        return True


def test_mini_city():
    """Test generating a small city scene."""
    print("\n" + "=" * 60)
    print("TESTING MINI CITY GENERATION")
    print("=" * 60)

    from config.city_config import CityConfig
    from generators.city import CityGenerator
    from utils.cleanup import reset_scene

    reset_scene()

    try:
        # Create a small test city
        config = CityConfig.quick_test()  # Smallest config
        config.grid_size = (3, 3)  # Very small grid

        generator = CityGenerator(config)

        start_time = time.time()
        generator.generate(clean_scene=False)
        elapsed = time.time() - start_time

        # Print stats
        print(f"\nGeneration completed in {elapsed:.2f} seconds")
        print(f"Buildings: {generator.stats.get('buildings_generated', 0)}")
        print(f"Blocks: {generator.stats.get('blocks_generated', 0)}")

        # Check that objects were created
        obj_count = len(bpy.data.objects)
        assert obj_count > 10, f"Expected >10 objects, got {obj_count}"

        print(f"\n✓ Mini city generated with {obj_count} objects")
        return True

    except Exception as e:
        print(f"✗ Mini city generation failed: {e}")
        import traceback

        traceback.print_exc()
        return False


def run_all_tests():
    """Run all tests."""
    print("\n" + "=" * 60)
    print("BPY-CITY TEST SUITE")
    print("=" * 60)
    print(f"Blender version: {bpy.app.version_string}")
    print(f"Python version: {sys.version}")

    results = {}

    # Run tests
    results["imports"] = test_imports()
    results["geometry"] = test_basic_geometry()
    results["components"] = test_building_components()
    results["mini_city"] = test_mini_city()

    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)

    passed = sum(1 for v in results.values() if v)
    total = len(results)

    for name, result in results.items():
        status = "PASSED" if result else "FAILED"
        print(f"  {name}: {status}")

    print("-" * 60)
    print(f"TOTAL: {passed}/{total} tests passed")

    if passed == total:
        print("\n✓ ALL TESTS PASSED!")
    else:
        print(f"\n✗ {total - passed} TESTS FAILED")

    return passed == total


# Run tests when script is executed
if __name__ == "__main__":
    run_all_tests()
