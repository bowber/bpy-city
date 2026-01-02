#!/usr/bin/env python3
"""
CLI script for bpy-city.
Generates an asset-based city and exports it without opening the Blender GUI.

Usage:
    blender --background --python cli.py -- [options]

Examples:
    # Generate small test city and export to glTF
    blender --background --python cli.py -- --size 8 8 --output city.glb

    # Generate larger city with custom seed
    blender --background --python cli.py -- --size 12 12 --seed 42 --output my_city.glb

    # City without vehicles
    blender --background --python cli.py -- --size 10 10 --no-cars --output city.glb
"""

import sys
import os
import argparse
import time

# Add project directory to path
project_dir = os.path.dirname(os.path.abspath(__file__))
if project_dir not in sys.path:
    sys.path.insert(0, project_dir)

import bpy


def parse_args():
    """Parse command line arguments after '--'."""
    # Find arguments after '--'
    try:
        idx = sys.argv.index("--")
        args = sys.argv[idx + 1 :]
    except ValueError:
        args = []

    parser = argparse.ArgumentParser(
        description="Generate an asset-based city and export it.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Output formats (determined by extension):
  .obj   - Wavefront OBJ
  .fbx   - Autodesk FBX
  .glb   - glTF Binary (recommended)
  .gltf  - glTF
  .blend - Blender file
        """,
    )

    parser.add_argument(
        "--size",
        "-s",
        nargs=2,
        type=int,
        metavar=("WIDTH", "HEIGHT"),
        default=[8, 8],
        help="Grid size in blocks (default: 8 8)",
    )

    parser.add_argument(
        "--seed", type=int, default=None, help="Random seed for reproducible generation"
    )

    parser.add_argument(
        "--output",
        "-o",
        type=str,
        default="city_output.glb",
        help="Output file path (default: city_output.glb)",
    )

    parser.add_argument("--no-cars", action="store_true", help="Skip car generation")

    parser.add_argument("--no-trees", action="store_true", help="Skip tree generation")

    parser.add_argument("--no-traffic", action="store_true", help="Skip traffic light generation")

    parser.add_argument(
        "--no-furniture", action="store_true", help="Skip street furniture generation"
    )

    parser.add_argument(
        "--car-density",
        type=float,
        default=0.3,
        help="Car density 0.0-1.0 (default: 0.3)",
    )

    parser.add_argument(
        "--tree-density",
        type=float,
        default=0.5,
        help="Tree density 0.0-1.0 (default: 0.5)",
    )

    parser.add_argument("--stats", action="store_true", help="Print generation statistics")

    parser.add_argument(
        "--render", type=str, metavar="IMAGE_PATH", help="Render an image after generation"
    )

    parser.add_argument(
        "--render-size",
        nargs=2,
        type=int,
        metavar=("WIDTH", "HEIGHT"),
        default=[1920, 1080],
        help="Render resolution (default: 1920 1080)",
    )

    return parser.parse_args(args)


def export_scene(output_path: str):
    """Export the scene to the specified format."""
    ext = os.path.splitext(output_path)[1].lower()

    # Ensure output directory exists
    output_dir = os.path.dirname(output_path)
    if output_dir and not os.path.exists(output_dir):
        os.makedirs(output_dir)

    # Make path absolute
    if not os.path.isabs(output_path):
        output_path = os.path.join(os.getcwd(), output_path)

    print(f"Exporting to: {output_path}")

    # Select all mesh objects
    bpy.ops.object.select_all(action="DESELECT")
    for obj in bpy.data.objects:
        if obj.type == "MESH":
            obj.select_set(True)

    if ext == ".obj":
        bpy.ops.wm.obj_export(
            filepath=output_path,
            export_selected_objects=True,
            export_materials=True,
        )
    elif ext == ".fbx":
        bpy.ops.export_scene.fbx(
            filepath=output_path,
            use_selection=True,
            embed_textures=True,
        )
    elif ext in [".glb", ".gltf"]:
        bpy.ops.export_scene.gltf(
            filepath=output_path,
            use_selection=True,
            export_format="GLB" if ext == ".glb" else "GLTF_SEPARATE",
        )
    elif ext == ".blend":
        bpy.ops.wm.save_as_mainfile(filepath=output_path)
    else:
        print(f"Warning: Unknown format '{ext}', saving as .blend")
        output_path = output_path.rsplit(".", 1)[0] + ".blend"
        bpy.ops.wm.save_as_mainfile(filepath=output_path)

    return output_path


def render_image(output_path: str, resolution: tuple[int, int]):
    """Render an image of the scene."""
    scene = bpy.context.scene
    scene.render.resolution_x = resolution[0]
    scene.render.resolution_y = resolution[1]
    scene.render.filepath = output_path
    scene.render.image_settings.file_format = "PNG"

    # Use EEVEE for faster rendering
    scene.render.engine = "BLENDER_EEVEE_NEXT" if bpy.app.version >= (4, 2, 0) else "BLENDER_EEVEE"

    print(f"Rendering to: {output_path}")
    bpy.ops.render.render(write_still=True)


def main():
    args = parse_args()

    print("=" * 60)
    print("BPY-CITY Asset-Based Generator")
    print("=" * 60)
    print(f"Size: {args.size[0]}x{args.size[1]} blocks")
    print(f"Output: {args.output}")
    if args.seed:
        print(f"Seed: {args.seed}")
    print(f"Car density: {args.car_density}")
    print(f"Tree density: {args.tree_density}")
    print("=" * 60)

    # Import generator
    from generators.city import AssetCityGenerator
    from pathlib import Path

    # Find assets directory
    assets_dir = Path(project_dir) / "assets"

    if not assets_dir.exists():
        print(f"WARNING: Assets directory not found: {assets_dir}")
        print("City will be generated with procedural fallbacks only.")

    start_time = time.time()

    # Create generator
    generator = AssetCityGenerator(str(assets_dir), seed=args.seed)

    # Generate city
    generator.generate(
        grid_size=tuple(args.size),
        clean_scene=True,
        include_cars=not args.no_cars,
        include_trees=not args.no_trees,
        include_traffic_lights=not args.no_traffic,
        include_street_furniture=not args.no_furniture,
        car_density=args.car_density,
        tree_density=args.tree_density,
    )

    elapsed = time.time() - start_time
    print(f"\nGeneration completed in {elapsed:.2f} seconds")

    # Print stats
    if args.stats:
        print("\n" + "-" * 40)
        print("Statistics:")
        print("-" * 40)
        for key, value in generator.stats.items():
            if value > 0:
                print(f"  {key}: {value}")
        print(f"  Total objects: {len(bpy.data.objects)}")
        print(f"  Total meshes: {len(bpy.data.meshes)}")

    # Export
    print("\n" + "-" * 40)
    output_path = export_scene(args.output)
    print(f"Exported to: {output_path}")

    # Render if requested
    if args.render:
        print("\n" + "-" * 40)
        render_image(args.render, tuple(args.render_size))
        print(f"Rendered to: {args.render}")

    print("\n" + "=" * 60)
    print("Done!")
    print("=" * 60)


if __name__ == "__main__":
    main()
