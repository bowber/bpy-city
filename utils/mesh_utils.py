"""
Mesh creation utilities for bpy-city.
Provides helper functions for creating common 3D primitives and mesh operations.
"""

import bpy
import bmesh
import math
from typing import Optional, Union
from mathutils import Vector, Matrix


def create_box(
    name: str,
    width: float,
    depth: float,
    height: float,
    location: tuple[float, float, float] = (0, 0, 0),
    collection: Optional[bpy.types.Collection] = None,
) -> bpy.types.Object:
    """
    Create a box mesh.

    Args:
        name: Object name
        width: Size in X axis
        depth: Size in Y axis
        height: Size in Z axis
        location: World location (center of box base)
        collection: Collection to link to (None = active collection)

    Returns:
        The created mesh object
    """
    # Create mesh and object
    mesh = bpy.data.meshes.new(f"{name}_mesh")
    obj = bpy.data.objects.new(name, mesh)

    # Create box geometry using bmesh
    bm = bmesh.new()

    # Create vertices (box centered on XY, base at Z=0)
    hw, hd = width / 2, depth / 2
    verts = [
        bm.verts.new((-hw, -hd, 0)),
        bm.verts.new((hw, -hd, 0)),
        bm.verts.new((hw, hd, 0)),
        bm.verts.new((-hw, hd, 0)),
        bm.verts.new((-hw, -hd, height)),
        bm.verts.new((hw, -hd, height)),
        bm.verts.new((hw, hd, height)),
        bm.verts.new((-hw, hd, height)),
    ]

    # Create faces
    bm.faces.new([verts[0], verts[1], verts[2], verts[3]])  # Bottom
    bm.faces.new([verts[4], verts[7], verts[6], verts[5]])  # Top
    bm.faces.new([verts[0], verts[4], verts[5], verts[1]])  # Front
    bm.faces.new([verts[2], verts[6], verts[7], verts[3]])  # Back
    bm.faces.new([verts[0], verts[3], verts[7], verts[4]])  # Left
    bm.faces.new([verts[1], verts[5], verts[6], verts[2]])  # Right

    bm.to_mesh(mesh)
    bm.free()

    # Set location
    obj.location = location

    # Link to collection
    if collection:
        collection.objects.link(obj)
    else:
        bpy.context.collection.objects.link(obj)

    return obj


def create_cylinder(
    name: str,
    radius: float,
    height: float,
    segments: int = 16,
    location: tuple[float, float, float] = (0, 0, 0),
    collection: Optional[bpy.types.Collection] = None,
) -> bpy.types.Object:
    """
    Create a cylinder mesh.

    Args:
        name: Object name
        radius: Cylinder radius
        height: Cylinder height
        segments: Number of segments around circumference
        location: World location (center of base)
        collection: Collection to link to

    Returns:
        The created mesh object
    """
    mesh = bpy.data.meshes.new(f"{name}_mesh")
    obj = bpy.data.objects.new(name, mesh)

    bm = bmesh.new()

    # Create top and bottom circles
    bottom_verts = []
    top_verts = []

    for i in range(segments):
        angle = 2 * math.pi * i / segments
        x = radius * math.cos(angle)
        y = radius * math.sin(angle)

        bottom_verts.append(bm.verts.new((x, y, 0)))
        top_verts.append(bm.verts.new((x, y, height)))

    # Create bottom face
    bm.faces.new(bottom_verts)

    # Create top face (reversed winding)
    bm.faces.new(reversed(top_verts))

    # Create side faces
    for i in range(segments):
        next_i = (i + 1) % segments
        bm.faces.new(
            [
                bottom_verts[i],
                bottom_verts[next_i],
                top_verts[next_i],
                top_verts[i],
            ]
        )

    bm.to_mesh(mesh)
    bm.free()

    obj.location = location

    if collection:
        collection.objects.link(obj)
    else:
        bpy.context.collection.objects.link(obj)

    return obj


def create_plane(
    name: str,
    width: float,
    depth: float,
    location: tuple[float, float, float] = (0, 0, 0),
    collection: Optional[bpy.types.Collection] = None,
) -> bpy.types.Object:
    """
    Create a flat plane mesh.

    Args:
        name: Object name
        width: Size in X axis
        depth: Size in Y axis
        location: World location (center of plane)
        collection: Collection to link to

    Returns:
        The created mesh object
    """
    mesh = bpy.data.meshes.new(f"{name}_mesh")
    obj = bpy.data.objects.new(name, mesh)

    bm = bmesh.new()

    hw, hd = width / 2, depth / 2
    verts = [
        bm.verts.new((-hw, -hd, 0)),
        bm.verts.new((hw, -hd, 0)),
        bm.verts.new((hw, hd, 0)),
        bm.verts.new((-hw, hd, 0)),
    ]

    bm.faces.new(verts)

    bm.to_mesh(mesh)
    bm.free()

    obj.location = location

    if collection:
        collection.objects.link(obj)
    else:
        bpy.context.collection.objects.link(obj)

    return obj


def create_l_shaped_building(
    name: str,
    width: float,
    depth: float,
    height: float,
    wing_width: float,
    wing_depth: float,
    location: tuple[float, float, float] = (0, 0, 0),
    collection: Optional[bpy.types.Collection] = None,
) -> bpy.types.Object:
    """
    Create an L-shaped building footprint extruded to height.

    Args:
        name: Object name
        width: Total width (X)
        depth: Total depth (Y)
        height: Building height
        wing_width: Width of the L wing
        wing_depth: Depth of the L wing
        location: World location
        collection: Collection to link to

    Returns:
        The created mesh object
    """
    mesh = bpy.data.meshes.new(f"{name}_mesh")
    obj = bpy.data.objects.new(name, mesh)

    bm = bmesh.new()

    # L-shape vertices (bottom)
    bottom = [
        bm.verts.new((0, 0, 0)),
        bm.verts.new((width, 0, 0)),
        bm.verts.new((width, wing_depth, 0)),
        bm.verts.new((wing_width, wing_depth, 0)),
        bm.verts.new((wing_width, depth, 0)),
        bm.verts.new((0, depth, 0)),
    ]

    # L-shape vertices (top)
    top = [
        bm.verts.new((0, 0, height)),
        bm.verts.new((width, 0, height)),
        bm.verts.new((width, wing_depth, height)),
        bm.verts.new((wing_width, wing_depth, height)),
        bm.verts.new((wing_width, depth, height)),
        bm.verts.new((0, depth, height)),
    ]

    # Bottom face
    bm.faces.new(bottom)

    # Top face (reversed)
    bm.faces.new(reversed(top))

    # Side faces
    n = len(bottom)
    for i in range(n):
        next_i = (i + 1) % n
        bm.faces.new(
            [
                bottom[i],
                bottom[next_i],
                top[next_i],
                top[i],
            ]
        )

    bm.to_mesh(mesh)
    bm.free()

    obj.location = location

    if collection:
        collection.objects.link(obj)
    else:
        bpy.context.collection.objects.link(obj)

    return obj


def extrude_face(
    obj: bpy.types.Object,
    face_index: int,
    distance: float,
    direction: Optional[Vector] = None,
) -> None:
    """
    Extrude a face of a mesh object.

    Args:
        obj: The mesh object
        face_index: Index of face to extrude
        distance: Extrusion distance
        direction: Extrusion direction (None = face normal)
    """
    mesh = obj.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.faces.ensure_lookup_table()

    face = bm.faces[face_index]

    if direction is None:
        direction = face.normal

    # Extrude
    result = bmesh.ops.extrude_face_region(bm, geom=[face])
    extruded_verts = [v for v in result["geom"] if isinstance(v, bmesh.types.BMVert)]

    # Move extruded vertices
    bmesh.ops.translate(bm, verts=extruded_verts, vec=direction * distance)

    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def inset_face(
    obj: bpy.types.Object,
    face_index: int,
    thickness: float,
    depth: float = 0.0,
) -> None:
    """
    Inset a face of a mesh object.

    Args:
        obj: The mesh object
        face_index: Index of face to inset
        thickness: Inset thickness
        depth: Optional depth (negative = inward)
    """
    mesh = obj.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.faces.ensure_lookup_table()

    face = bm.faces[face_index]

    bmesh.ops.inset_individual(
        bm,
        faces=[face],
        thickness=thickness,
        depth=depth,
    )

    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def join_objects(objects: list[bpy.types.Object], name: str = "Joined") -> bpy.types.Object:
    """
    Join multiple mesh objects into one.

    Args:
        objects: List of objects to join
        name: Name for the resulting object

    Returns:
        The joined object
    """
    if not objects:
        raise ValueError("No objects to join")

    if len(objects) == 1:
        objects[0].name = name
        return objects[0]

    # Create combined mesh using bmesh
    bm = bmesh.new()

    for obj in objects:
        if obj.type != "MESH":
            continue

        # Get world matrix for correct positioning
        matrix = obj.matrix_world

        # Add mesh to bmesh
        temp_mesh = obj.data.copy()
        temp_mesh.transform(matrix)
        bm.from_mesh(temp_mesh)
        bpy.data.meshes.remove(temp_mesh)

    # Create new mesh and object
    new_mesh = bpy.data.meshes.new(f"{name}_mesh")
    bm.to_mesh(new_mesh)
    bm.free()

    new_obj = bpy.data.objects.new(name, new_mesh)

    # Link to same collection as first object
    for coll in objects[0].users_collection:
        coll.objects.link(new_obj)
        break
    else:
        bpy.context.collection.objects.link(new_obj)

    # Delete original objects
    for obj in objects:
        bpy.data.objects.remove(obj, do_unlink=True)

    return new_obj


def subdivide_face(
    obj: bpy.types.Object,
    face_index: int,
    cuts: int = 1,
) -> None:
    """
    Subdivide a face.

    Args:
        obj: The mesh object
        face_index: Index of face to subdivide
        cuts: Number of cuts
    """
    mesh = obj.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.faces.ensure_lookup_table()

    face = bm.faces[face_index]
    edges = list(face.edges)

    bmesh.ops.subdivide_edges(
        bm,
        edges=edges,
        cuts=cuts,
    )

    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def apply_transforms(obj: bpy.types.Object) -> None:
    """Apply all transforms to object."""
    mesh = obj.data
    mesh.transform(obj.matrix_world)
    obj.matrix_world = Matrix.Identity(4)


def calculate_bounding_box(obj: bpy.types.Object) -> tuple[Vector, Vector]:
    """
    Calculate world-space bounding box of an object.

    Returns:
        Tuple of (min_corner, max_corner) vectors
    """
    bbox = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]

    min_corner = Vector(
        (
            min(v.x for v in bbox),
            min(v.y for v in bbox),
            min(v.z for v in bbox),
        )
    )

    max_corner = Vector(
        (
            max(v.x for v in bbox),
            max(v.y for v in bbox),
            max(v.z for v in bbox),
        )
    )

    return min_corner, max_corner


def set_smooth_shading(obj: bpy.types.Object, smooth: bool = True) -> None:
    """Set smooth or flat shading on all faces."""
    if obj.type != "MESH":
        return

    mesh = obj.data
    for poly in mesh.polygons:
        poly.use_smooth = smooth


def add_edge_split_modifier(obj: bpy.types.Object, angle: float = 30.0) -> None:
    """
    Add edge split modifier for sharp edges.

    Args:
        obj: The mesh object
        angle: Split angle in degrees
    """
    modifier = obj.modifiers.new(name="EdgeSplit", type="EDGE_SPLIT")
    modifier.split_angle = math.radians(angle)


def create_window_cutout(
    wall_obj: bpy.types.Object,
    position: tuple[float, float],  # Position on wall face (0-1, 0-1)
    width: float,
    height: float,
    wall_face_index: int = 0,
) -> bpy.types.Object:
    """
    Create a window cutout in a wall using boolean.

    This creates the cutout geometry - actual window frame/glass
    should be created separately.
    """
    # This is a placeholder - full implementation would use
    # boolean modifiers or direct mesh editing
    pass
