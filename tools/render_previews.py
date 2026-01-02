"""
Render multiple preview images of the generated city from different angles.
"""

import bpy
import math
import os
from pathlib import Path
from mathutils import Vector


def get_building_bounds(margin: float = 0.5) -> list[tuple]:
    """Get bounding boxes of all building objects with margin."""
    bounds = []

    # Find building collections
    building_collections = ["Buildings", "Skyscrapers"]

    for coll_name in building_collections:
        if coll_name in bpy.data.collections:
            for obj in bpy.data.collections[coll_name].objects:
                if obj.type == "MESH":
                    # Get world-space bounding box
                    bbox_corners = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
                    min_x = min(c.x for c in bbox_corners) - margin
                    max_x = max(c.x for c in bbox_corners) + margin
                    min_y = min(c.y for c in bbox_corners) - margin
                    max_y = max(c.y for c in bbox_corners) + margin
                    min_z = min(c.z for c in bbox_corners)
                    max_z = max(c.z for c in bbox_corners) + margin
                    bounds.append((min_x, max_x, min_y, max_y, min_z, max_z))

    return bounds


def is_inside_building(location: tuple, bounds: list[tuple]) -> bool:
    """Check if a point is inside any building bounding box."""
    x, y, z = location
    for min_x, max_x, min_y, max_y, min_z, max_z in bounds:
        if min_x <= x <= max_x and min_y <= y <= max_y and min_z <= z <= max_z:
            return True
    return False


def get_nearest_clear_position(
    location: tuple, bounds: list[tuple], min_clearance: float = 1.5
) -> tuple:
    """Find the nearest position that's clear of all buildings with minimum clearance."""
    x, y, z = location

    for min_x, max_x, min_y, max_y, min_z, max_z in bounds:
        if min_x <= x <= max_x and min_y <= y <= max_y and min_z <= z <= max_z:
            # We're inside this building - find nearest escape direction
            # Calculate distance to each face
            dist_to_min_x = x - min_x
            dist_to_max_x = max_x - x
            dist_to_min_y = y - min_y
            dist_to_max_y = max_y - y

            # Find minimum horizontal escape (don't escape through floor/ceiling)
            escapes = [
                (-dist_to_min_x - min_clearance, 0, 0),  # Escape through min_x
                (dist_to_max_x + min_clearance, 0, 0),  # Escape through max_x
                (0, -dist_to_min_y - min_clearance, 0),  # Escape through min_y
                (0, dist_to_max_y + min_clearance, 0),  # Escape through max_y
            ]

            # Choose shortest horizontal escape
            min_dist = float("inf")
            best_escape = (0, 0, min_clearance * 2)
            for ex, ey, ez in escapes:
                dist = abs(ex) + abs(ey) + abs(ez)
                if dist < min_dist:
                    min_dist = dist
                    best_escape = (ex, ey, ez)

            return (x + best_escape[0], y + best_escape[1], z + best_escape[2])

    return location


def find_safe_camera_position(
    location: tuple, look_at: tuple, bounds: list[tuple], max_attempts: int = 30
) -> tuple:
    """Find a safe camera position that's not inside any building.

    Uses multiple strategies: escape nearest face, move along view axis, move upward.
    Ensures minimum 2m clearance from buildings.
    """
    MIN_CLEARANCE = 2.0  # Minimum distance from building surfaces

    # First check if already safe
    if not is_inside_building(location, bounds):
        return location

    x, y, z = location
    lx, ly, lz = look_at

    # Strategy 1: Escape through nearest building face with clearance
    escaped = get_nearest_clear_position(location, bounds, MIN_CLEARANCE)
    if not is_inside_building(escaped, bounds):
        return escaped

    # Direction from look_at to camera (we'll move further along this direction)
    dx = x - lx
    dy = y - ly
    dz = z - lz
    dist = math.sqrt(dx * dx + dy * dy + dz * dz)
    if dist > 0:
        dx, dy, dz = dx / dist, dy / dist, dz / dist
    else:
        dx, dy, dz = 0, 0, 1  # Default to moving up

    # Strategy 2: Iteratively move outward along view axis with larger steps
    for attempt in range(max_attempts):
        offset = MIN_CLEARANCE * (attempt + 1)

        # Move outward from look_at point
        new_x = x + dx * offset
        new_y = y + dy * offset
        if not is_inside_building((new_x, new_y, z), bounds):
            return (new_x, new_y, z)

    # Strategy 3: Move significantly upward (escape vertically)
    for height in range(1, 10):
        new_z = z + height * 2.0
        if not is_inside_building((x, y, new_z), bounds):
            return (x, y, new_z)

    # Strategy 4: Move outward AND upward
    for attempt in range(max_attempts):
        offset = MIN_CLEARANCE * (attempt + 1)
        new_z = z + offset * 0.5
        new_x = x + dx * offset
        new_y = y + dy * offset
        if not is_inside_building((new_x, new_y, new_z), bounds):
            return (new_x, new_y, new_z)

    # Last resort: move significantly up and out
    return (x + dx * 10, y + dy * 10, z + 10.0)


def setup_render_settings(resolution: tuple[int, int] = (800, 600)):
    """Configure render settings for preview images."""
    scene = bpy.context.scene

    # Use EEVEE for instant rendering
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 16  # Minimal samples

    # Lower resolution for speed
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

    # Setup render settings (lower res for quick previews)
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
        # ============ FAR OVERVIEW SHOTS (8 views) ============
        # High corner views from all 4 corners
        (
            "far_overview_ne",
            (center_x + city_size * 0.7, center_y + city_size * 0.5, city_size * 0.6),
            (center_x, center_y, 0),
            35,
        ),
        (
            "far_overview_nw",
            (center_x - city_size * 0.7, center_y + city_size * 0.5, city_size * 0.6),
            (center_x, center_y, 0),
            35,
        ),
        (
            "far_overview_se",
            (center_x + city_size * 0.7, center_y - city_size * 0.5, city_size * 0.6),
            (center_x, center_y, 0),
            35,
        ),
        (
            "far_overview_sw",
            (center_x - city_size * 0.7, center_y - city_size * 0.5, city_size * 0.6),
            (center_x, center_y, 0),
            35,
        ),
        # Bird's eye views - center and quadrants
        (
            "far_birds_eye_center",
            (center_x, center_y, city_size * 0.8),
            (center_x, center_y, 0),
            50,
        ),
        (
            "far_birds_eye_north",
            (center_x, center_y + city_size * 0.25, city_size * 0.6),
            (center_x, center_y + city_size * 0.25, 0),
            50,
        ),
        (
            "far_birds_eye_south",
            (center_x, center_y - city_size * 0.25, city_size * 0.6),
            (center_x, center_y - city_size * 0.25, 0),
            50,
        ),
        (
            "far_birds_eye_east",
            (center_x + city_size * 0.25, center_y, city_size * 0.6),
            (center_x + city_size * 0.25, center_y, 0),
            50,
        ),
        # ============ MID-DISTANCE SHOTS (8 views) ============
        # Mid-height views looking at different city sections
        # Position further from center to avoid being inside buildings
        (
            "mid_district_center",
            (center_x + city_size * 0.45, center_y - city_size * 0.45, city_size * 0.35),
            (center_x, center_y, max_z * 0.2),
            35,
        ),
        (
            "mid_district_north",
            (center_x, center_y + city_size * 0.4, city_size * 0.25),
            (center_x, center_y + city_size * 0.1, max_z * 0.2),
            35,
        ),
        (
            "mid_district_south",
            (center_x, center_y - city_size * 0.4, city_size * 0.25),
            (center_x, center_y - city_size * 0.1, max_z * 0.2),
            35,
        ),
        (
            "mid_district_east",
            (center_x + city_size * 0.4, center_y, city_size * 0.25),
            (center_x + city_size * 0.1, center_y, max_z * 0.2),
            35,
        ),
        (
            "mid_district_west",
            (center_x - city_size * 0.4, center_y, city_size * 0.25),
            (center_x - city_size * 0.1, center_y, max_z * 0.2),
            35,
        ),
        # Rooftop views from different buildings
        (
            "mid_rooftop_central",
            (center_x, center_y, max_z * 0.7),
            (center_x + city_size * 0.3, center_y + city_size * 0.2, 0),
            28,
        ),
        (
            "mid_rooftop_north",
            (center_x, center_y + city_size * 0.2, max_z * 0.5),
            (center_x, center_y - city_size * 0.2, 0),
            35,
        ),
        (
            "mid_rooftop_panorama",
            (center_x - city_size * 0.1, center_y - city_size * 0.1, max_z * 0.6),
            (center_x + city_size * 0.2, center_y + city_size * 0.3, max_z * 0.2),
            24,
        ),
        # ============ STREET LEVEL SHOTS (8 views) ============
        # Pedestrian views at different intersections
        # Position cameras at actual road intersections - use larger offsets for small cities
        (
            "street_intersection_center",
            (center_x - city_size * 0.15, center_y - city_size * 0.15, eye_height),
            (center_x + city_size * 0.15, center_y + city_size * 0.15, max_z * 0.25),
            28,
        ),
        (
            "street_intersection_ne",
            (center_x + city_size * 0.2, center_y + city_size * 0.2, eye_height),
            (center_x, center_y, max_z * 0.3),
            28,
        ),
        (
            "street_intersection_sw",
            (center_x - city_size * 0.2, center_y - city_size * 0.2, eye_height),
            (center_x, center_y, max_z * 0.3),
            28,
        ),
        # Street corridor views
        (
            "street_corridor_ns",
            (center_x, center_y - city_size * 0.3, eye_height),
            (center_x, center_y + city_size * 0.2, eye_height),
            35,
        ),
        (
            "street_corridor_ew",
            (center_x - city_size * 0.3, center_y, eye_height),
            (center_x + city_size * 0.2, center_y, eye_height),
            35,
        ),
        (
            "street_corridor_diagonal",
            (center_x - city_size * 0.25, center_y - city_size * 0.25, eye_height),
            (center_x + city_size * 0.15, center_y + city_size * 0.15, eye_height * 2),
            35,
        ),
        # Sidewalk detail shots
        (
            "street_sidewalk_north",
            (center_x + city_size * 0.15, center_y + city_size * 0.15, eye_height),
            (center_x + city_size * 0.15, center_y - city_size * 0.1, eye_height),
            40,
        ),
        (
            "street_sidewalk_south",
            (center_x - city_size * 0.15, center_y - city_size * 0.15, eye_height),
            (center_x - city_size * 0.15, center_y + city_size * 0.1, eye_height),
            40,
        ),
        # ============ CLOSE-UP / DETAIL SHOTS (8 views) ============
        # Driver POV shots at different locations
        (
            "close_driver_center",
            (center_x, center_y, car_height),
            (center_x + city_size * 0.2, center_y, car_height),
            50,
        ),
        (
            "close_driver_north",
            (center_x, center_y + city_size * 0.15, car_height),
            (center_x, center_y - city_size * 0.15, car_height),
            50,
        ),
        (
            "close_driver_turning",
            (center_x - city_size * 0.1, center_y, car_height),
            (center_x, center_y + city_size * 0.15, car_height),
            45,
        ),
        # Very close ground level
        (
            "close_ground_dramatic",
            (center_x, center_y - city_size * 0.05, 0.5),
            (center_x, center_y + city_size * 0.05, max_z),
            18,
        ),
        (
            "close_bench_view",
            (center_x + city_size * 0.1, center_y + city_size * 0.1, 0.8),
            (center_x - city_size * 0.05, center_y - city_size * 0.05, max_z * 0.5),
            24,
        ),
        (
            "close_laying_down",
            (center_x + city_size * 0.15, center_y + city_size * 0.15, 0.3),
            (center_x - city_size * 0.1, center_y - city_size * 0.1, max_z * 0.8),
            18,
        ),
        # Third person / chase cam style
        (
            "close_third_person_a",
            (center_x - city_size * 0.15, center_y - 0.8, 2.5),
            (center_x + city_size * 0.1, center_y, 1.0),
            40,
        ),
        (
            "close_third_person_b",
            (center_x + city_size * 0.1, center_y + city_size * 0.1, 3.0),
            (center_x - city_size * 0.05, center_y - city_size * 0.05, 1.0),
            40,
        ),
        # ============ CORNER / EDGE COVERAGE (8 views) ============
        # Ensure we cover the outer 20% of city edges
        (
            "edge_north_street",
            (center_x, center_y + city_size * 0.35, eye_height),
            (center_x, center_y + city_size * 0.1, eye_height),
            35,
        ),
        (
            "edge_south_street",
            (center_x, center_y - city_size * 0.35, eye_height),
            (center_x, center_y - city_size * 0.1, eye_height),
            35,
        ),
        (
            "edge_east_street",
            (center_x + city_size * 0.35, center_y, eye_height),
            (center_x + city_size * 0.1, center_y, eye_height),
            35,
        ),
        (
            "edge_west_street",
            (center_x - city_size * 0.35, center_y, eye_height),
            (center_x - city_size * 0.1, center_y, eye_height),
            35,
        ),
        # Corner block views
        (
            "edge_corner_ne",
            (center_x + city_size * 0.3, center_y + city_size * 0.3, eye_height * 2),
            (center_x + city_size * 0.15, center_y + city_size * 0.15, eye_height),
            35,
        ),
        (
            "edge_corner_nw",
            (center_x - city_size * 0.3, center_y + city_size * 0.3, eye_height * 2),
            (center_x - city_size * 0.15, center_y + city_size * 0.15, eye_height),
            35,
        ),
        (
            "edge_corner_se",
            (center_x + city_size * 0.3, center_y - city_size * 0.3, eye_height * 2),
            (center_x + city_size * 0.15, center_y - city_size * 0.15, eye_height),
            35,
        ),
        (
            "edge_corner_sw",
            (center_x - city_size * 0.3, center_y - city_size * 0.3, eye_height * 2),
            (center_x - city_size * 0.15, center_y - city_size * 0.15, eye_height),
            35,
        ),
    ]

    # Create output directory
    os.makedirs(output_dir, exist_ok=True)

    # Get building bounds for camera collision detection (increased margin for better clearance)
    building_bounds = get_building_bounds(margin=1.5)
    print(f"Found {len(building_bounds)} building bounding boxes for collision detection")

    # Render each view
    for view_name, location, look_at, lens in views:
        print(f"\nRendering {view_name} view...")

        # Validate camera position - move if inside a building
        safe_location = find_safe_camera_position(location, look_at, building_bounds)
        if safe_location != location:
            print(f"  Adjusted camera from {location} to {safe_location}")

        # Create camera
        camera = create_camera_at(f"Camera_{view_name}", safe_location, look_at, lens)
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
