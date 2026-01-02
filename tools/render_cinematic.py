"""
Render a cinematic flythrough video introducing the city.

Creates a smooth camera animation that:
1. Opens with a dramatic high overview
2. Swoops down through the streets
3. Passes through intersections at street level
4. Rises up along a skyscraper
5. Ends with a panoramic view

Usage:
    blender --background --python tools/render_cinematic.py -- city_preview.blend output.mp4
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


def setup_render_settings(fps: int = 30, resolution: tuple = (1280, 720)):
    """Configure render settings for video output."""
    scene = bpy.context.scene

    # Use EEVEE for fast rendering
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 32  # Good quality for video

    # Resolution
    scene.render.resolution_x = resolution[0]
    scene.render.resolution_y = resolution[1]
    scene.render.resolution_percentage = 100

    # Frame rate
    scene.render.fps = fps

    # Output format - PNG sequence (Blender 5.0 doesn't have built-in FFMPEG)
    # We'll convert to video using ffmpeg after rendering
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.compression = 15  # Fast compression


def create_cinematic_camera(name: str = "CinematicCamera") -> bpy.types.Object:
    """Create a camera for cinematic shots."""
    cam_data = bpy.data.cameras.new(name)
    cam_data.lens = 35  # Standard cinematic lens
    cam_data.dof.use_dof = False  # Can enable for depth of field effect

    camera = bpy.data.objects.new(name, cam_data)
    bpy.context.collection.objects.link(camera)

    return camera


def add_camera_keyframe(
    camera: bpy.types.Object,
    frame: int,
    location: tuple,
    look_at: tuple,
    lens: float = None,
):
    """Add a keyframe for camera position and rotation."""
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
    camera: bpy.types.Object, bounds: dict, duration_seconds: float = 20, fps: int = 30
):
    """
    Create a cinematic city introduction animation.

    The animation sequence:
    1. High dramatic overview (0-4s) - Establishes the city from above
    2. Descend into streets (4-8s) - Dramatic swoop down
    3. Street level cruise (8-12s) - Drive through the city
    4. Rise along building (12-16s) - Dramatic vertical climb
    5. Final panorama (16-20s) - Wide establishing shot
    """
    cx = bounds["center_x"]
    cy = bounds["center_y"]
    size = bounds["size"]
    max_z = bounds["max_z"]

    total_frames = int(duration_seconds * fps)

    # Section timings (in frames)
    section_frames = total_frames // 5

    # ===== SECTION 1: High dramatic overview (0-4s) =====
    # Start far and high, slowly approaching
    frame = 1
    add_camera_keyframe(
        camera,
        frame,
        location=(cx + size * 1.0, cy - size * 0.8, size * 0.8),
        look_at=(cx, cy, max_z * 0.3),
        lens=50,
    )

    frame = section_frames
    add_camera_keyframe(
        camera,
        frame,
        location=(cx + size * 0.6, cy - size * 0.4, size * 0.5),
        look_at=(cx, cy, max_z * 0.2),
        lens=35,
    )

    # ===== SECTION 2: Descend into streets (4-8s) =====
    # Dramatic swoop down toward street level
    frame = section_frames * 2
    add_camera_keyframe(
        camera,
        frame,
        location=(cx + size * 0.2, cy - size * 0.1, 8.0),
        look_at=(cx, cy + size * 0.1, 2.0),
        lens=28,
    )

    # ===== SECTION 3: Street level cruise (8-12s) =====
    # Move through streets at eye level
    frame = int(section_frames * 2.5)
    add_camera_keyframe(
        camera,
        frame,
        location=(cx, cy - size * 0.15, 2.5),
        look_at=(cx, cy + size * 0.1, 4.0),
        lens=35,
    )

    frame = section_frames * 3
    add_camera_keyframe(
        camera,
        frame,
        location=(cx - size * 0.15, cy, 3.0),
        look_at=(cx + size * 0.15, cy + size * 0.15, max_z * 0.3),
        lens=28,
    )

    # ===== SECTION 4: Rise along building (12-16s) =====
    # Dramatic vertical climb while orbiting the city center
    frame = int(section_frames * 3.5)
    add_camera_keyframe(
        camera,
        frame,
        location=(cx - size * 0.25, cy + size * 0.1, max_z * 0.5),
        look_at=(cx, cy, max_z * 0.3),
        lens=28,
    )

    frame = section_frames * 4
    add_camera_keyframe(
        camera,
        frame,
        location=(cx - size * 0.35, cy - size * 0.1, max_z * 0.7),
        look_at=(cx + size * 0.1, cy + size * 0.05, max_z * 0.2),
        lens=32,
    )

    # ===== SECTION 5: Final panorama (16-20s) =====
    # Wide establishing shot, slowly pulling back
    frame = total_frames
    add_camera_keyframe(
        camera,
        frame,
        location=(cx - size * 0.5, cy - size * 0.3, size * 0.6),
        look_at=(cx + size * 0.1, cy + size * 0.1, max_z * 0.3),
        lens=35,
    )

    # Set scene frame range
    bpy.context.scene.frame_start = 1
    bpy.context.scene.frame_end = total_frames

    # Apply smooth interpolation
    smooth_camera_curves(camera)

    return total_frames


def convert_to_video(frame_dir: str, output_path: str, fps: int = 30):
    """Convert PNG sequence to MP4 video using ffmpeg."""
    import subprocess

    # Find the frame pattern
    frame_pattern = os.path.join(frame_dir, "frame_%04d.png")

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
        "medium",
        "-crf",
        "23",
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


def render_cinematic(blend_file: str, output_path: str, duration: float = 20, fps: int = 30):
    """Load city and render cinematic flythrough video."""

    print(f"Loading: {blend_file}")
    bpy.ops.wm.open_mainfile(filepath=blend_file)

    # Get city bounds
    bounds = get_city_bounds()
    print(
        f"City bounds: center=({bounds['center_x']:.1f}, {bounds['center_y']:.1f}), size={bounds['size']:.1f}, height={bounds['max_z']:.1f}"
    )

    # Setup render settings
    setup_render_settings(fps=fps, resolution=(1280, 720))

    # Create cinematic camera
    camera = create_cinematic_camera("CinematicCamera")
    bpy.context.scene.camera = camera

    # Create animation
    print(f"Creating {duration}s animation at {fps}fps...")
    total_frames = create_city_intro_animation(camera, bounds, duration, fps)
    print(f"Animation created: {total_frames} frames")

    # Create frame output directory
    output_dir = Path(output_path).parent
    frame_dir = output_dir / "cinematic_frames"
    frame_dir.mkdir(parents=True, exist_ok=True)

    # Set output path for PNG sequence
    frame_path = str(frame_dir / "frame_")
    bpy.context.scene.render.filepath = frame_path

    # Render animation
    print(f"Rendering {total_frames} frames to: {frame_dir}")
    print("This may take several minutes...")
    bpy.ops.render.render(animation=True)

    print(f"Frames rendered to: {frame_dir}")

    # Convert to video using ffmpeg
    if convert_to_video(str(frame_dir), output_path, fps):
        print(f"\nCinematic video saved to: {output_path}")
        # Clean up frames
        print("Cleaning up frame files...")
        for f in frame_dir.glob("*.png"):
            f.unlink()
        frame_dir.rmdir()
        print("Cleanup complete.")
    else:
        print(f"\nFrames saved to: {frame_dir}")
        print(
            "Convert manually with: ffmpeg -framerate 30 -i frame_%04d.png -c:v libx264 -pix_fmt yuv420p output.mp4"
        )


if __name__ == "__main__":
    # Default paths
    blend_file = "city_preview.blend"
    output_path = "renders/city_cinematic.mp4"
    duration = 20  # seconds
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
