"""
Render a cinematic flythrough video introducing the city.

Creates a smooth camera animation with collision avoidance that:
1. Opens with a dramatic high overview
2. Orbits around the city
3. Swoops down toward streets (staying above buildings)
4. Cruises along the city perimeter at mid-height
5. Rises for a final panoramic view

Features:
- Collision detection using raycasting to avoid flying through buildings
- Safe camera paths that stay outside city geometry
- Smooth Bezier interpolation between keyframes
- Configurable duration and framerate

Usage:
    blender --background --python tools/render_cinematic.py -- city_preview.blend output.mp4 [duration] [fps]
"""

import bpy
import math
import os
import sys
from pathlib import Path
from mathutils import Vector


def get_city_bounds():
    """Find the bounds of the city."""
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

    center_x = (min_x + max_x) / 2
    center_y = (min_y + max_y) / 2
    city_size = max(max_x - min_x, max_y - min_y)

    return {
        "center_x": center_x,
        "center_y": center_y,
        "min_x": min_x,
        "max_x": max_x,
        "min_y": min_y,
        "max_y": max_y,
        "max_z": max_z,
        "size": city_size,
    }


def get_building_objects():
    """Get all building mesh objects for collision detection."""
    buildings = []
    for obj in bpy.data.objects:
        if obj.type == "MESH":
            # Include objects that look like buildings (have some height)
            bbox = obj.bound_box
            if bbox:
                heights = [obj.matrix_world @ Vector(c) for c in bbox]
                obj_height = max(h.z for h in heights) - min(h.z for h in heights)
                if obj_height > 1.0:  # Building threshold
                    buildings.append(obj)
    return buildings


def check_collision(point: Vector, buildings: list, margin: float = 2.0) -> bool:
    """
    Check if a point collides with any building.
    Uses bounding box check with margin for safety.
    """
    for obj in buildings:
        # Get world-space bounding box
        bbox_corners = [obj.matrix_world @ Vector(c) for c in obj.bound_box]

        min_x = min(c.x for c in bbox_corners) - margin
        max_x = max(c.x for c in bbox_corners) + margin
        min_y = min(c.y for c in bbox_corners) - margin
        max_y = max(c.y for c in bbox_corners) + margin
        min_z = min(c.z for c in bbox_corners)
        max_z = max(c.z for c in bbox_corners) + margin

        # Check if point is inside bounding box
        if min_x <= point.x <= max_x and min_y <= point.y <= max_y and min_z <= point.z <= max_z:
            return True

    return False


def find_safe_position(
    target: Vector, buildings: list, bounds: dict, margin: float = 3.0, max_attempts: int = 20
) -> Vector:
    """
    Find a safe camera position near the target that doesn't collide with buildings.
    If collision detected, move the point outward from city center or upward.
    """
    if not check_collision(target, buildings, margin):
        return target

    cx, cy = bounds["center_x"], bounds["center_y"]

    # Try moving outward from center
    for i in range(max_attempts):
        # Direction from center to target
        dx = target.x - cx
        dy = target.y - cy
        dist = math.sqrt(dx * dx + dy * dy)

        if dist > 0.1:
            # Move outward
            scale = 1.0 + (i + 1) * 0.1
            new_pos = Vector(
                (
                    cx + dx * scale,
                    cy + dy * scale,
                    target.z + i * 0.5,  # Also rise slightly
                )
            )
        else:
            # Move upward if at center
            new_pos = Vector((target.x, target.y, target.z + (i + 1) * 1.0))

        if not check_collision(new_pos, buildings, margin):
            return new_pos

    # Fallback: move high above
    return Vector((target.x, target.y, bounds["max_z"] + 10))


def setup_render_settings(fps: int = 30, resolution: tuple = (1920, 1080)):
    """Configure render settings for fast EEVEE video output."""
    scene = bpy.context.scene

    # Use EEVEE for fast rendering
    scene.render.engine = "BLENDER_EEVEE"

    # === KEY EEVEE OPTIMIZATIONS (Blender 5.0) ===

    # 1. Lower TAA samples - 8 is good for video (motion hides aliasing)
    scene.eevee.taa_render_samples = 8

    # 2. Disable ray-tracing (biggest speed gain)
    scene.eevee.use_raytracing = False

    # 3. Use fast GI instead of full ray-tracing
    scene.eevee.use_fast_gi = True
    scene.eevee.fast_gi_method = "GLOBAL_ILLUMINATION"
    scene.eevee.fast_gi_quality = 0.25  # Lower = faster (0-1 range)
    scene.eevee.fast_gi_ray_count = 1
    scene.eevee.fast_gi_step_count = 4

    # 4. Simplify shadows
    scene.eevee.shadow_ray_count = 1
    scene.eevee.shadow_step_count = 4

    # 5. Disable volumetric shadows (expensive)
    scene.eevee.use_volumetric_shadows = False

    # === GENERAL RENDER SETTINGS ===

    # Resolution
    scene.render.resolution_x = resolution[0]
    scene.render.resolution_y = resolution[1]
    scene.render.resolution_percentage = 100

    # Frame rate
    scene.render.fps = fps

    # Use auto threads
    scene.render.threads_mode = "AUTO"

    # Simplify scene during render
    scene.render.use_simplify = True
    scene.render.simplify_subdivision_render = 1

    # === OUTPUT: JPEG sequence (direct FFMPEG broken in headless mode) ===
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 90


def create_cinematic_camera(name: str = "CinematicCamera") -> bpy.types.Object:
    """Create a camera for cinematic shots."""
    cam_data = bpy.data.cameras.new(name)
    cam_data.lens = 35  # Standard cinematic lens
    cam_data.dof.use_dof = False

    camera = bpy.data.objects.new(name, cam_data)
    bpy.context.collection.objects.link(camera)

    return camera


# Track previous rotation to avoid 360° spins
_prev_rot_z = None


def add_camera_keyframe(
    camera: bpy.types.Object,
    frame: int,
    location: tuple,
    look_at: tuple,
    lens: float = None,
):
    """Add a keyframe for camera position and rotation."""
    global _prev_rot_z

    bpy.context.scene.frame_set(frame)

    camera.location = location

    # Calculate rotation to look at target
    direction = (
        look_at[0] - location[0],
        look_at[1] - location[1],
        look_at[2] - location[2],
    )

    rot_z = math.atan2(direction[1], direction[0]) - math.pi / 2
    dist_xy = math.sqrt(direction[0] ** 2 + direction[1] ** 2)
    rot_x = math.atan2(dist_xy, -direction[2])

    # Prevent 360° spins by keeping rot_z continuous with previous keyframe
    if _prev_rot_z is not None:
        # Adjust rot_z to be within π of previous rotation
        while rot_z - _prev_rot_z > math.pi:
            rot_z -= 2 * math.pi
        while rot_z - _prev_rot_z < -math.pi:
            rot_z += 2 * math.pi

    _prev_rot_z = rot_z

    camera.rotation_euler = (rot_x, 0, rot_z)

    # Insert keyframes
    camera.keyframe_insert(data_path="location", frame=frame)
    camera.keyframe_insert(data_path="rotation_euler", frame=frame)

    # Optional lens keyframe
    if lens is not None:
        camera.data.lens = lens
        camera.data.keyframe_insert(data_path="lens", frame=frame)


def smooth_camera_curves(camera: bpy.types.Object):
    """Apply smooth interpolation to camera animation curves.

    Blender 5.0 uses a new layered animation system:
    action.layers[].strips[].channelbags[].fcurves
    """

    def smooth_action_fcurves(action):
        """Apply smoothing to all fcurves in a layered action."""
        if not action or not action.is_action_layered:
            return

        for layer in action.layers:
            for strip in layer.strips:
                for channelbag in strip.channelbags:
                    for fcurve in channelbag.fcurves:
                        for keyframe in fcurve.keyframe_points:
                            keyframe.interpolation = "BEZIER"
                            keyframe.handle_left_type = "AUTO_CLAMPED"
                            keyframe.handle_right_type = "AUTO_CLAMPED"

    # Smooth camera object animation (location, rotation)
    if camera.animation_data and camera.animation_data.action:
        smooth_action_fcurves(camera.animation_data.action)

    # Also smooth lens animation if present (on camera data)
    if camera.data.animation_data and camera.data.animation_data.action:
        smooth_action_fcurves(camera.data.animation_data.action)


def create_city_intro_animation(
    camera: bpy.types.Object, bounds: dict, duration_seconds: float = 60, fps: int = 30
):
    """
    Create a cinematic city introduction animation with collision avoidance.

    The camera ALWAYS looks at the city center to avoid looking outside.
    Animation covers all corners with a full 720° orbit (2 complete rotations).

    The animation sequence (for 60s default):
    1. High establishing shot (0-8s) - Wide overview from above
    2. First full orbit - high altitude (8-28s) - 360° at high level
    3. Second full orbit - low altitude (28-52s) - 360° closer to buildings
    4. Final rise and panorama (52-60s) - Pull back for finale
    """
    global _prev_rot_z
    _prev_rot_z = None  # Reset rotation tracker for new animation
    cx = bounds["center_x"]
    cy = bounds["center_y"]
    size = bounds["size"]
    max_z = bounds["max_z"]

    # Get buildings for collision detection
    buildings = get_building_objects()
    print(f"Found {len(buildings)} buildings for collision detection")

    # Safe distances - stay outside the city footprint
    outer_radius = size * 0.75  # Distance from center to orbit
    safe_height_high = max_z + size * 0.4  # High above buildings
    safe_height_mid = max_z + 3  # Just above tallest building
    safe_height_low = max_z * 0.6 + 2  # Mid-height with margin

    total_frames = int(duration_seconds * fps)

    # City center target - camera ALWAYS looks here (with slight height variation)
    # This prevents the camera from ever looking outside the city
    city_target_high = (cx, cy, max_z * 0.3)
    city_target_mid = (cx, cy, max_z * 0.2)
    city_target_low = (cx, cy, max_z * 0.15)

    # Calculate section boundaries (in frames)
    s1_end = int(total_frames * 8 / 60)  # End of establishing (8s)
    s2_end = int(total_frames * 28 / 60)  # End of first orbit (28s)
    s3_end = int(total_frames * 52 / 60)  # End of second orbit (52s)
    # s3_end to total_frames is finale

    keyframes = []

    # ===== SECTION 1: High establishing shot (0-8s) =====
    # Start position - corner view
    start_angle = -math.pi * 0.25  # Start from SE corner
    pos = Vector(
        (
            cx + size * 1.0 * math.cos(start_angle),
            cy + size * 1.0 * math.sin(start_angle),
            safe_height_high,
        )
    )
    pos = find_safe_position(pos, buildings, bounds)
    keyframes.append((1, pos, city_target_high, 45))

    # Move closer while starting orbit
    angle = start_angle + math.pi * 0.15
    pos = Vector(
        (
            cx + outer_radius * 1.1 * math.cos(angle),
            cy + outer_radius * 1.1 * math.sin(angle),
            safe_height_high * 0.9,
        )
    )
    pos = find_safe_position(pos, buildings, bounds)
    keyframes.append((s1_end, pos, city_target_high, 40))

    # ===== SECTION 2: First full orbit - high altitude (8-28s) =====
    # Complete 360° orbit at high altitude, 8 waypoints for smooth motion
    orbit1_frames = s2_end - s1_end
    orbit1_waypoints = 8
    for i in range(orbit1_waypoints):
        progress = (i + 1) / orbit1_waypoints
        angle = start_angle + math.pi * 0.15 + (2 * math.pi * progress)
        frame = s1_end + int(orbit1_frames * progress)

        # Gradually descend during first orbit
        height = safe_height_high * 0.9 - (safe_height_high * 0.9 - safe_height_mid) * progress

        pos = Vector(
            (cx + outer_radius * math.cos(angle), cy + outer_radius * math.sin(angle), height)
        )
        pos = find_safe_position(pos, buildings, bounds)

        # Interpolate target height
        target = city_target_high if progress < 0.5 else city_target_mid
        lens = 40 - (progress * 8)  # 40 -> 32

        keyframes.append((frame, pos, target, lens))

    # ===== SECTION 3: Second full orbit - lower altitude (28-52s) =====
    # Complete another 360° orbit at lower altitude, closer to buildings
    # 10 waypoints for more detail at lower level
    orbit2_frames = s3_end - s2_end
    orbit2_waypoints = 10
    start_angle2 = angle  # Continue from where we left off

    for i in range(orbit2_waypoints):
        progress = (i + 1) / orbit2_waypoints
        angle = start_angle2 + (2 * math.pi * progress)
        frame = s2_end + int(orbit2_frames * progress)

        # Vary height slightly for dynamic feel
        height_variation = math.sin(progress * math.pi * 2) * 2
        height = safe_height_low + height_variation

        # Slightly vary radius to get closer/farther
        radius_variation = 1.0 + math.sin(progress * math.pi * 4) * 0.1
        radius = outer_radius * 0.85 * radius_variation

        pos = Vector((cx + radius * math.cos(angle), cy + radius * math.sin(angle), height))
        pos = find_safe_position(pos, buildings, bounds)

        lens = 32 + (math.sin(progress * math.pi * 2) * 5)  # Vary lens 27-37

        keyframes.append((frame, pos, city_target_low, lens))

    # ===== SECTION 4: Final rise and panorama (52-60s) =====
    # Rise up and pull back for grand finale
    finale_frames = total_frames - s3_end
    final_angle = angle  # Continue from last position

    # Rise waypoint
    pos = Vector(
        (
            cx + outer_radius * 0.9 * math.cos(final_angle + math.pi * 0.25),
            cy + outer_radius * 0.9 * math.sin(final_angle + math.pi * 0.25),
            safe_height_mid,
        )
    )
    pos = find_safe_position(pos, buildings, bounds)
    keyframes.append((s3_end + int(finale_frames * 0.4), pos, city_target_mid, 35))

    # Final wide shot
    pos = Vector(
        (
            cx + size * 1.0 * math.cos(final_angle + math.pi * 0.4),
            cy + size * 1.0 * math.sin(final_angle + math.pi * 0.4),
            safe_height_high * 0.85,
        )
    )
    pos = find_safe_position(pos, buildings, bounds)
    keyframes.append((total_frames, pos, city_target_high, 45))

    # Apply all keyframes
    for frame, location, look_at, lens in keyframes:
        add_camera_keyframe(camera, frame, tuple(location), look_at, lens)
        print(f"  Keyframe {frame}: pos=({location.x:.1f}, {location.y:.1f}, {location.z:.1f})")

    # Set scene frame range
    bpy.context.scene.frame_start = 1
    bpy.context.scene.frame_end = total_frames

    # Apply smooth interpolation
    smooth_camera_curves(camera)

    return total_frames


def convert_to_video(frame_dir: str, output_path: str, fps: int = 30):
    """Convert JPEG sequence to MP4 video using ffmpeg."""
    import subprocess

    frame_pattern = os.path.join(frame_dir, "frame_0001.jpg")
    if not os.path.exists(frame_pattern):
        # Try alternate naming
        frame_pattern = os.path.join(frame_dir, "frame_0001.jpg")

    frame_pattern = os.path.join(frame_dir, "frame_%04d.jpg")

    cmd = [
        "ffmpeg",
        "-y",
        "-framerate",
        str(fps),
        "-i",
        frame_pattern,
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-crf",
        "20",
        "-pix_fmt",
        "yuv420p",
        output_path,
    ]

    print(f"Converting frames to video: {output_path}")
    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.returncode != 0:
        print(f"FFmpeg error: {result.stderr}")
        return False

    print(f"Video saved: {output_path}")
    return True


def render_cinematic(blend_file: str, output_path: str, duration: float = 60, fps: int = 30):
    """Load city and render cinematic flythrough video."""

    print(f"Loading: {blend_file}")
    bpy.ops.wm.open_mainfile(filepath=blend_file)

    # Get city bounds
    bounds = get_city_bounds()
    print(
        f"City bounds: center=({bounds['center_x']:.1f}, {bounds['center_y']:.1f}), "
        f"size={bounds['size']:.1f}, height={bounds['max_z']:.1f}"
    )

    # Setup render settings (1080p for longer video)
    setup_render_settings(fps=fps, resolution=(1920, 1080))

    # Create cinematic camera
    camera = create_cinematic_camera("CinematicCamera")
    bpy.context.scene.camera = camera

    # Create animation with collision avoidance
    print(f"Creating {duration}s animation at {fps}fps with collision avoidance...")
    total_frames = create_city_intro_animation(camera, bounds, duration, fps)
    print(f"Animation created: {total_frames} frames")

    # Create frame output directory
    output_dir = Path(output_path).parent
    frame_dir = output_dir / "cinematic_frames"
    frame_dir.mkdir(parents=True, exist_ok=True)

    # Set output path for JPEG sequence
    frame_path = str(frame_dir / "frame_")
    bpy.context.scene.render.filepath = frame_path

    # Render animation
    print(f"Rendering {total_frames} frames to: {frame_dir}")
    print("This may take several minutes...")
    bpy.ops.render.render(animation=True)

    # Convert to video using ffmpeg
    if convert_to_video(str(frame_dir), output_path, fps):
        print(f"\nCinematic video saved to: {output_path}")
        # Clean up frames
        print("Cleaning up frame files...")
        for f in frame_dir.glob("*.jpg"):
            f.unlink()
        frame_dir.rmdir()
    else:
        print(f"\nFrames saved to: {frame_dir}")


if __name__ == "__main__":
    # Default paths
    blend_file = "city_preview.blend"
    output_path = "renders/city_cinematic.mp4"
    duration = 60  # Default to 60 seconds now
    fps = 30

    # Parse args after '--'
    try:
        idx = sys.argv.index("--")
        args = sys.argv[idx + 1 :]
        if len(args) >= 1:
            blend_file = args[0]
        if len(args) >= 2:
            output_path = args[1]
        if len(args) >= 3:
            duration = float(args[2])
        if len(args) >= 4:
            fps = int(args[3])
    except ValueError:
        pass

    render_cinematic(blend_file, output_path, duration, fps)
