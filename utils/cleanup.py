"""
Scene cleanup utilities for bpy-city.
"""

import bpy
from typing import Optional, Set


def cleanup_scene(
    delete_objects: bool = True,
    delete_meshes: bool = True,
    delete_materials: bool = True,
    delete_collections: bool = False,
    keep_camera: bool = True,
    keep_lights: bool = True,
) -> dict[str, int]:
    """
    Clean up the Blender scene.

    Args:
        delete_objects: Delete all objects
        delete_meshes: Delete orphan meshes
        delete_materials: Delete orphan materials
        delete_collections: Delete non-default collections
        keep_camera: Keep camera objects
        keep_lights: Keep light objects

    Returns:
        Dict with counts of deleted items
    """
    deleted = {
        "objects": 0,
        "meshes": 0,
        "materials": 0,
        "collections": 0,
    }

    if delete_objects:
        # Collect objects to delete
        to_delete = []
        for obj in bpy.data.objects:
            if keep_camera and obj.type == "CAMERA":
                continue
            if keep_lights and obj.type == "LIGHT":
                continue
            to_delete.append(obj)

        # Delete objects
        for obj in to_delete:
            bpy.data.objects.remove(obj, do_unlink=True)
            deleted["objects"] += 1

    if delete_meshes:
        # Delete orphan meshes
        for mesh in bpy.data.meshes:
            if mesh.users == 0:
                bpy.data.meshes.remove(mesh)
                deleted["meshes"] += 1

    if delete_materials:
        # Delete orphan materials
        for mat in bpy.data.materials:
            if mat.users == 0:
                bpy.data.materials.remove(mat)
                deleted["materials"] += 1

    if delete_collections:
        # Delete non-master collections
        master = bpy.context.scene.collection
        to_delete = [c for c in bpy.data.collections if c != master]
        for coll in to_delete:
            bpy.data.collections.remove(coll)
            deleted["collections"] += 1

    return deleted


def cleanup_orphans() -> dict[str, int]:
    """
    Clean up all orphan data blocks.

    Returns:
        Dict with counts of deleted items
    """
    deleted = {
        "meshes": 0,
        "materials": 0,
        "textures": 0,
        "images": 0,
        "curves": 0,
        "cameras": 0,
        "lights": 0,
        "node_groups": 0,
    }

    # Meshes
    for mesh in bpy.data.meshes:
        if mesh.users == 0:
            bpy.data.meshes.remove(mesh)
            deleted["meshes"] += 1

    # Materials
    for mat in bpy.data.materials:
        if mat.users == 0:
            bpy.data.materials.remove(mat)
            deleted["materials"] += 1

    # Textures
    for tex in bpy.data.textures:
        if tex.users == 0:
            bpy.data.textures.remove(tex)
            deleted["textures"] += 1

    # Images
    for img in bpy.data.images:
        if img.users == 0 and not img.packed_file:
            bpy.data.images.remove(img)
            deleted["images"] += 1

    # Curves
    for curve in bpy.data.curves:
        if curve.users == 0:
            bpy.data.curves.remove(curve)
            deleted["curves"] += 1

    # Cameras
    for cam in bpy.data.cameras:
        if cam.users == 0:
            bpy.data.cameras.remove(cam)
            deleted["cameras"] += 1

    # Lights
    for light in bpy.data.lights:
        if light.users == 0:
            bpy.data.lights.remove(light)
            deleted["lights"] += 1

    # Node groups
    for group in bpy.data.node_groups:
        if group.users == 0:
            bpy.data.node_groups.remove(group)
            deleted["node_groups"] += 1

    return deleted


def purge_all() -> None:
    """
    Aggressive cleanup - purge all orphan data.

    This is equivalent to File > Clean Up > Purge All in Blender UI.
    """
    # Use Blender's built-in purge
    bpy.ops.outliner.orphans_purge(do_recursive=True)


def delete_collection_contents(
    collection: bpy.types.Collection,
    recursive: bool = True,
) -> int:
    """
    Delete all objects in a collection.

    Args:
        collection: The collection to clear
        recursive: Also clear child collections

    Returns:
        Number of objects deleted
    """
    deleted = 0

    # Delete objects in this collection
    for obj in list(collection.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
        deleted += 1

    # Recursively handle child collections
    if recursive:
        for child in list(collection.children):
            deleted += delete_collection_contents(child, recursive=True)

    return deleted


def reset_scene() -> None:
    """
    Reset scene to a clean state for city generation.

    Keeps camera and basic lighting, removes everything else.
    """
    # Clean up objects
    cleanup_scene(
        delete_objects=True,
        delete_meshes=True,
        delete_materials=True,
        delete_collections=True,
        keep_camera=True,
        keep_lights=False,  # We'll set up our own lighting
    )

    # Clean up orphans
    cleanup_orphans()

    # Reset world
    world = bpy.context.scene.world
    if world:
        world.use_nodes = True
        nodes = world.node_tree.nodes
        for node in nodes:
            nodes.remove(node)

        # Add basic background
        bg = nodes.new("ShaderNodeBackground")
        output = nodes.new("ShaderNodeOutputWorld")
        bg.inputs["Color"].default_value = (0.05, 0.05, 0.08, 1.0)
        world.node_tree.links.new(bg.outputs["Background"], output.inputs["Surface"])

    # Ensure camera exists
    if not any(obj.type == "CAMERA" for obj in bpy.data.objects):
        cam_data = bpy.data.cameras.new("Camera")
        cam_obj = bpy.data.objects.new("Camera", cam_data)
        bpy.context.collection.objects.link(cam_obj)
        bpy.context.scene.camera = cam_obj

        # Position camera for city overview
        cam_obj.location = (500, -500, 300)
        cam_obj.rotation_euler = (1.0, 0, 0.8)


def get_scene_stats() -> dict:
    """
    Get statistics about the current scene.

    Returns:
        Dict with scene statistics
    """
    stats = {
        "objects": len(bpy.data.objects),
        "meshes": len(bpy.data.meshes),
        "materials": len(bpy.data.materials),
        "textures": len(bpy.data.textures),
        "images": len(bpy.data.images),
        "collections": len(bpy.data.collections),
        "vertices": 0,
        "faces": 0,
    }

    # Count vertices and faces
    for obj in bpy.data.objects:
        if obj.type == "MESH":
            mesh = obj.data
            stats["vertices"] += len(mesh.vertices)
            stats["faces"] += len(mesh.polygons)

    return stats


def print_scene_stats() -> None:
    """Print formatted scene statistics."""
    stats = get_scene_stats()

    print("\n=== Scene Statistics ===")
    print(f"Objects:     {stats['objects']:,}")
    print(f"Meshes:      {stats['meshes']:,}")
    print(f"Materials:   {stats['materials']:,}")
    print(f"Textures:    {stats['textures']:,}")
    print(f"Images:      {stats['images']:,}")
    print(f"Collections: {stats['collections']:,}")
    print(f"Vertices:    {stats['vertices']:,}")
    print(f"Faces:       {stats['faces']:,}")
    print("========================\n")
