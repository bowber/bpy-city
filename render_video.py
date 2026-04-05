"""
Render a 360° camera flyover of the generated city as a video.
Usage: blender --background city_preview.blend --python render_video.py
"""

import bpy
import math
import os

# Settings
FRAMES = 120  # 5 seconds at 24fps
OUTPUT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "city_output.mp4")

scene = bpy.context.scene
scene.frame_start = 1
scene.frame_end = FRAMES
scene.render.fps = 24

# Render settings - low res for speed
scene.render.resolution_x = 640
scene.render.resolution_y = 360
scene.render.resolution_percentage = 100

# Use FFMPEG for video output
scene.render.image_settings.file_format = 'FFMPEG'
scene.render.ffmpeg.format = 'MPEG4'
scene.render.ffmpeg.codec = 'H264'
scene.render.ffmpeg.constant_rate_factor = 'MEDIUM'

scene.render.filepath = OUTPUT_PATH

# Use Workbench for headless rendering (no GPU needed)
scene.render.engine = 'BLENDER_WORKBENCH'
scene.display.shading.light = 'STUDIO'
scene.display.shading.color_type = 'MATERIAL'

# Get camera
camera = scene.camera
if not camera:
    raise RuntimeError("No camera found in scene")

# Calculate city center (approximate from grid)
center_x, center_y = 0, 0
# Find bounds of all mesh objects to determine center
all_meshes = [o for o in bpy.data.objects if o.type == 'MESH']
if all_meshes:
    xs = [o.location.x for o in all_meshes]
    ys = [o.location.y for o in all_meshes]
    center_x = (min(xs) + max(xs)) / 2
    center_y = (min(ys) + max(ys)) / 2
    extent = max(max(xs) - min(xs), max(ys) - min(ys))
else:
    extent = 100

radius = extent * 0.6
height = extent * 0.35

# Remove existing keyframes
camera.animation_data_clear()

# Create circular camera path
for frame in range(1, FRAMES + 1):
    scene.frame_set(frame)
    angle = (frame - 1) / FRAMES * 2 * math.pi

    camera.location.x = center_x + radius * math.cos(angle)
    camera.location.y = center_y + radius * math.sin(angle)
    camera.location.z = height

    # Point camera at city center
    dx = center_x - camera.location.x
    dy = center_y - camera.location.y
    dz = -height
    dist_xy = math.sqrt(dx * dx + dy * dy)

    camera.rotation_euler.x = math.pi / 2 - math.atan2(dz, dist_xy)
    camera.rotation_euler.y = 0
    camera.rotation_euler.z = math.atan2(dy, dx) - math.pi / 2

    camera.keyframe_insert(data_path="location", frame=frame)
    camera.keyframe_insert(data_path="rotation_euler", frame=frame)

# Make rotation smooth (linear interpolation to avoid jerky stops)
if camera.animation_data and camera.animation_data.action:
    for fc in camera.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'LINEAR'

print(f"Rendering {FRAMES} frames to {OUTPUT_PATH}...")
bpy.ops.render.render(animation=True)
print(f"Done! Video saved to: {OUTPUT_PATH}")
