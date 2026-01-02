"""
Collection management utilities for bpy-city.
"""

import bpy
from typing import Optional


def create_collection(
    name: str,
    parent: Optional[bpy.types.Collection] = None,
    color_tag: str = "NONE",
) -> bpy.types.Collection:
    """
    Create a new collection.

    Args:
        name: Collection name
        parent: Parent collection (None = scene collection)
        color_tag: Color tag for organization ('NONE', 'COLOR_01' to 'COLOR_08')

    Returns:
        The created collection
    """
    collection = bpy.data.collections.new(name)
    collection.color_tag = color_tag

    if parent is None:
        parent = bpy.context.scene.collection

    parent.children.link(collection)

    return collection


def get_or_create_collection(
    name: str,
    parent: Optional[bpy.types.Collection] = None,
) -> bpy.types.Collection:
    """
    Get existing collection or create if doesn't exist.

    Args:
        name: Collection name
        parent: Parent collection (None = scene collection)

    Returns:
        The collection
    """
    # Check if collection exists
    if name in bpy.data.collections:
        return bpy.data.collections[name]

    # Create new collection
    return create_collection(name, parent)


def link_object_to_collection(
    obj: bpy.types.Object,
    collection: bpy.types.Collection,
    exclusive: bool = True,
) -> None:
    """
    Link object to collection.

    Args:
        obj: Object to link
        collection: Target collection
        exclusive: If True, remove from other collections
    """
    if exclusive:
        # Remove from all current collections
        for coll in obj.users_collection:
            coll.objects.unlink(obj)

    # Link to target collection
    if obj.name not in collection.objects:
        collection.objects.link(obj)


def unlink_object_from_collection(
    obj: bpy.types.Object,
    collection: bpy.types.Collection,
) -> None:
    """Unlink object from collection."""
    if obj.name in collection.objects:
        collection.objects.unlink(obj)


def move_to_collection(
    objects: list[bpy.types.Object],
    collection: bpy.types.Collection,
) -> None:
    """
    Move multiple objects to a collection (exclusive).

    Args:
        objects: List of objects to move
        collection: Target collection
    """
    for obj in objects:
        link_object_to_collection(obj, collection, exclusive=True)


def create_city_collections(
    parent: Optional[bpy.types.Collection] = None,
) -> dict[str, bpy.types.Collection]:
    """
    Create the standard collection hierarchy for a city.

    Returns:
        Dict mapping collection names to collection objects
    """
    if parent is None:
        parent = bpy.context.scene.collection

    # Main city collection
    city = create_collection("City", parent, color_tag="COLOR_04")

    collections = {"City": city}

    # Sub-collections with color coding
    sub_collections = [
        ("Terrain", "COLOR_03"),  # Green - ground, terrain
        ("Roads", "COLOR_07"),  # Gray - infrastructure
        ("Buildings", "COLOR_01"),  # Red - buildings
        ("Vegetation", "COLOR_03"),  # Green - trees, plants
        ("Props", "COLOR_05"),  # Yellow - street furniture
        ("Vehicles", "COLOR_02"),  # Orange - cars, bikes
        ("Lighting", "COLOR_06"),  # Blue - lights
        ("Water", "COLOR_06"),  # Blue - rivers, fountains
    ]

    for name, color in sub_collections:
        coll = create_collection(name, city, color_tag=color)
        collections[name] = coll

    # Building sub-collections
    building_types = [
        "Skyscrapers",
        "Apartments",
        "Shophouses",
        "Colonial",
        "Industrial",
        "Residential",
    ]

    for btype in building_types:
        coll = create_collection(btype, collections["Buildings"])
        collections[f"Buildings/{btype}"] = coll

    # Road sub-collections
    road_types = ["Boulevards", "MainStreets", "SideStreets", "Alleys", "Sidewalks"]
    for rtype in road_types:
        coll = create_collection(rtype, collections["Roads"])
        collections[f"Roads/{rtype}"] = coll

    return collections


def get_collection_hierarchy(
    collection: bpy.types.Collection,
    indent: int = 0,
) -> str:
    """
    Get string representation of collection hierarchy.

    Args:
        collection: Root collection
        indent: Current indentation level

    Returns:
        Formatted string of hierarchy
    """
    lines = []
    prefix = "  " * indent

    obj_count = len(collection.objects)
    lines.append(f"{prefix}- {collection.name} ({obj_count} objects)")

    for child in collection.children:
        lines.append(get_collection_hierarchy(child, indent + 1))

    return "\n".join(lines)


def print_collection_hierarchy(
    collection: Optional[bpy.types.Collection] = None,
) -> None:
    """Print collection hierarchy."""
    if collection is None:
        collection = bpy.context.scene.collection

    print("\n=== Collection Hierarchy ===")
    print(get_collection_hierarchy(collection))
    print("============================\n")


def set_collection_visibility(
    collection: bpy.types.Collection,
    visible: bool,
    viewport: bool = True,
    render: bool = True,
) -> None:
    """
    Set collection visibility.

    Args:
        collection: The collection
        visible: Visibility state
        viewport: Apply to viewport
        render: Apply to render
    """
    if viewport:
        collection.hide_viewport = not visible
    if render:
        collection.hide_render = not visible


def set_collection_instance_offset(
    collection: bpy.types.Collection,
    offset: tuple[float, float, float],
) -> None:
    """
    Set the instance offset for a collection.

    This is used when the collection is instanced - the offset
    determines where the instance origin is relative to the geometry.
    """
    collection.instance_offset = offset


def get_all_objects_in_collection(
    collection: bpy.types.Collection,
    recursive: bool = True,
) -> list[bpy.types.Object]:
    """
    Get all objects in a collection.

    Args:
        collection: The collection
        recursive: Include objects in child collections

    Returns:
        List of all objects
    """
    objects = list(collection.objects)

    if recursive:
        for child in collection.children:
            objects.extend(get_all_objects_in_collection(child, recursive=True))

    return objects


def duplicate_collection(
    collection: bpy.types.Collection,
    new_name: str,
    parent: Optional[bpy.types.Collection] = None,
    linked: bool = True,
) -> bpy.types.Collection:
    """
    Duplicate a collection.

    Args:
        collection: Collection to duplicate
        new_name: Name for new collection
        parent: Parent for new collection
        linked: If True, objects are linked (shared data). If False, full copy.

    Returns:
        The new collection
    """
    new_coll = create_collection(new_name, parent)

    for obj in collection.objects:
        if linked:
            # Link same object to new collection
            new_coll.objects.link(obj)
        else:
            # Create full copy
            new_obj = obj.copy()
            if obj.data:
                new_obj.data = obj.data.copy()
            new_coll.objects.link(new_obj)

    # Recursively handle children
    for child in collection.children:
        child_name = child.name.replace(collection.name, new_name)
        duplicate_collection(child, child_name, new_coll, linked)

    return new_coll
