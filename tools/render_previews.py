"""
Render multiple preview images of the generated city from different angles.
"""

import bpy
import math
import os
from pathlib import Path
from mathutils import Vector


def setup_render_settings(resolution: tuple[int, int] = (800, 600)):
    """Configure render settings for preview images."""
    scene = bpy.context.scene

    # Use Cycles for better quality (but faster settings)
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 64  # Lower samples for faster preview
    scene.cycles.use_denoising = True

    # Resolution
    scene.render.resolution_x = resolution[0]
    scene.render.resolution_y = resolution[1]
    scene.render.resolution_percentage = 100

    # Output format
    scene.render.image_settings.file_format = "PNG"


def create_camera_at(
    name: str, location: tuple, look_at: tuple, lens: float = 35
) -> bpy.types.Object:
    """Create a camera at a specific location looking at a target point."""
    cam_data = bpy.data.cameras.new(name)
    cam_data.lens = lens

    camera = bpy.data.objects.new(name, cam_data)
    bpy.context.collection.objects.link(camera)

    camera.location = location

    # Point camera at target
    direction = (look_at[0] - location[0], look_at[1] - location[1], look_at[2] - location[2])

    # Calculate rotation to look at target
    rot_z = math.atan2(direction[1], direction[0]) - math.pi / 2
    dist_xy = math.sqrt(direction[0] ** 2 + direction[1] ** 2)
    rot_x = math.atan2(dist_xy, -direction[2])

    camera.rotation_euler = (rot_x, 0, rot_z)

    return camera


def render_city_previews(blend_file: str, output_dir: str):
    """Load a city blend file and render from multiple angles."""

    # Load the blend file
    bpy.ops.wm.open_mainfile(filepath=blend_file)

    # Setup render settings (HD size)
    setup_render_settings((640, 480))

    # Find city bounds
    min_x, max_x = float("inf"), float("-inf")
    min_y, max_y = float("inf"), float("-inf")
    max_z = 0

    for obj in bpy.data.objects:
        if obj.type == "MESH":
            for corner in obj.bound_box:
                world_corner = obj.matrix_world @ Vector(corner)
                min_x = min(min_x, world_corner.x)
                max_x = max(max_x, world_corner.x)
                min_y = min(min_y, world_corner.y)
                max_y = max(max_y, world_corner.y)
                max_z = max(max_z, world_corner.z)

    # City center and size
    center_x = (min_x + max_x) / 2
    center_y = (min_y + max_y) / 2
    city_size = max(max_x - min_x, max_y - min_y)

    # Define camera positions (name, location, look_at, lens)
    # Human eye height ~1.7m, car interior ~1.2m
    eye_height = 1.7
    car_height = 1.2

    views = [
        # ============ OVERVIEW SHOTS ============
        # Overview - high angle corner view
        (
            "overview",
            (center_x + city_size * 0.7, center_y - city_size * 0.5, city_size * 0.6),
            (center_x, center_y, 0),
            35,
        ),
        # Bird's eye - top down
        ("birds_eye", (center_x, center_y, city_size * 0.8), (center_x, center_y, 0), 50),
        # ============ HUMAN PERSPECTIVE SHOTS ============
        # Pedestrian on sidewalk - looking down the street
        (
            "pedestrian_street",
            (center_x - city_size * 0.3, center_y, eye_height),
            (center_x + city_size * 0.2, center_y, eye_height),
            35,
        ),
        # Pedestrian at intersection - looking at downtown
        (
            "pedestrian_intersection",
            (center_x - city_size * 0.15, center_y - city_size * 0.15, eye_height),
            (center_x + city_size * 0.1, center_y + city_size * 0.1, max_z * 0.3),
            28,
        ),
        # Sitting in park - looking up at buildings (low angle)
        (
            "park_bench",
            (center_x + city_size * 0.1, center_y + city_size * 0.1, 0.8),  # Sitting height
            (center_x, center_y, max_z * 0.5),
            24,
        ),
        # Laying in grass - looking at sky and buildings
        (
            "laying_in_park",
            (center_x + city_size * 0.15, center_y + city_size * 0.15, 0.3),  # Near ground
            (center_x - city_size * 0.1, center_y - city_size * 0.1, max_z * 0.8),
            18,  # Wide angle for dramatic effect
        ),
        # ============ DRIVER/CAR VIEWS ============
        # Driver POV - inside car looking forward
        (
            "driver_pov",
            (center_x - city_size * 0.2, center_y, car_height),
            (center_x + city_size * 0.3, center_y, car_height),
            50,  # Narrower like windshield view
        ),
        # Driver looking left at intersection
        (
            "driver_left",
            (center_x, center_y - city_size * 0.1, car_height),
            (center_x - city_size * 0.2, center_y - city_size * 0.1, eye_height),
            35,
        ),
        # Third person behind car
        (
            "third_person_car",
            (center_x - city_size * 0.25, center_y - 0.8, 2.5),
            (center_x + city_size * 0.15, center_y, 1.0),
            40,
        ),
        # ============ BUILDING VIEWS ============
        # Looking out window from mid-height building
        (
            "window_view_mid",
            (center_x + city_size * 0.05, center_y + city_size * 0.05, max_z * 0.3),
            (center_x - city_size * 0.3, center_y - city_size * 0.3, 0),
            35,
        ),
        # Looking out from skyscraper (high floor)
        (
            "skyscraper_window",
            (center_x, center_y, max_z * 0.7),
            (center_x + city_size * 0.4, center_y + city_size * 0.2, 0),
            28,
        ),
        # Rooftop looking down at street
        (
            "rooftop_down",
            (center_x + city_size * 0.1, center_y, max_z * 0.5),
            (center_x + city_size * 0.1, center_y - city_size * 0.15, 0),
            35,
        ),
        # Rooftop panorama
        (
            "rooftop_panorama",
            (center_x, center_y - city_size * 0.1, max_z * 0.6),
            (center_x, center_y + city_size * 0.3, max_z * 0.2),
            24,
        ),
        # ============ CINEMATIC SHOTS ============
        # Low angle looking up at skyscrapers (dramatic)
        (
            "dramatic_lookup",
            (center_x, center_y - city_size * 0.05, 0.5),
            (center_x, center_y + city_size * 0.05, max_z),
            18,  # Ultra wide for drama
        ),
        # Street corner atmosphere
        (
            "street_corner",
            (center_x - city_size * 0.12, center_y - city_size * 0.12, eye_height),
            (center_x + city_size * 0.05, center_y + city_size * 0.05, eye_height * 2),
            35,
        ),
        # Walking between buildings
        (
            "alley_walk",
            (center_x + city_size * 0.08, center_y - city_size * 0.2, eye_height),
            (center_x + city_size * 0.08, center_y + city_size * 0.1, eye_height),
            40,
        ),
    ]

    # Create output directory
    os.makedirs(output_dir, exist_ok=True)

    # Render each view
    for view_name, location, look_at, lens in views:
        print(f"\nRendering {view_name} view...")

        # Create camera
        camera = create_camera_at(f"Camera_{view_name}", location, look_at, lens)
        bpy.context.scene.camera = camera

        # Set output path
        output_path = os.path.join(output_dir, f"city_{view_name}.png")
        bpy.context.scene.render.filepath = output_path

        # Render
        bpy.ops.render.render(write_still=True)

        print(f"Saved: {output_path}")

        # Remove camera after render
        bpy.data.objects.remove(camera)

    print(f"\nAll renders complete! Images saved to: {output_dir}")


if __name__ == "__main__":
    import sys

    # Default paths
    blend_file = "/home/bowber/projects/bpy-city/test_city.blend"
    output_dir = "/home/bowber/projects/bpy-city/renders"

    # Parse args after '--'
    try:
        idx = sys.argv.index("--")
        args = sys.argv[idx + 1 :]
        if len(args) >= 1:
            blend_file = args[0]
        if len(args) >= 2:
            output_dir = args[1]
    except ValueError:
        pass

    render_city_previews(blend_file, output_dir)
