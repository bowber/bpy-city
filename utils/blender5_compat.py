"""
Blender 5.0 compatibility layer for bpy-city.
Handles API differences between Blender versions.
"""

import bpy
from typing import Optional

# Version detection
BLENDER_VERSION = bpy.app.version
BLENDER_VERSION_STRING = bpy.app.version_string


def is_blender_5() -> bool:
    """Check if running Blender 5.0 or later."""
    return BLENDER_VERSION >= (5, 0, 0)


def is_blender_4() -> bool:
    """Check if running Blender 4.x."""
    return (4, 0, 0) <= BLENDER_VERSION < (5, 0, 0)


def get_eevee_identifier() -> str:
    """
    Get the correct EEVEE render engine identifier.

    Blender 5.0 changed from 'BLENDER_EEVEE_NEXT' to 'BLENDER_EEVEE'.
    """
    if is_blender_5():
        return "BLENDER_EEVEE"
    else:
        # Blender 4.2+ uses EEVEE Next
        return "BLENDER_EEVEE_NEXT"


def get_cycles_identifier() -> str:
    """Get Cycles render engine identifier."""
    return "CYCLES"


def set_render_engine(scene: bpy.types.Scene, engine: str) -> None:
    """
    Set render engine with version compatibility.

    Args:
        scene: The Blender scene
        engine: 'EEVEE', 'CYCLES', or 'WORKBENCH'
    """
    engine_map = {
        "EEVEE": get_eevee_identifier(),
        "CYCLES": "CYCLES",
        "WORKBENCH": "BLENDER_WORKBENCH",
    }

    actual_engine = engine_map.get(engine.upper(), engine)
    scene.render.engine = actual_engine


def create_compositor_node_tree(
    scene: bpy.types.Scene, name: str = "Compositing"
) -> bpy.types.NodeTree:
    """
    Create a compositor node tree with version compatibility.

    Blender 5.0 removed scene.node_tree, use scene.compositing_node_group instead.
    """
    if is_blender_5():
        # Blender 5.0+ method
        tree = bpy.data.node_groups.new(name, "CompositorNodeTree")
        scene.compositing_node_group = tree
        return tree
    else:
        # Blender 4.x method
        scene.use_nodes = True
        return scene.node_tree


def get_compositor_node_tree(scene: bpy.types.Scene) -> Optional[bpy.types.NodeTree]:
    """Get the compositor node tree for a scene."""
    if is_blender_5():
        return scene.compositing_node_group
    else:
        if scene.use_nodes:
            return scene.node_tree
        return None


def property_unset(obj: bpy.types.bpy_struct, prop_name: str) -> None:
    """
    Reset a property to its default value.

    Blender 5.0 no longer supports del obj['prop'] for bpy.props.
    """
    obj.property_unset(prop_name)


def get_boolean_solver_fast() -> str:
    """
    Get the 'fast' boolean solver identifier.

    Renamed from 'FAST' to 'FLOAT' in Blender 5.0.
    """
    if is_blender_5():
        return "FLOAT"
    else:
        return "FAST"


def get_brush_type_property(brush_mode: str) -> str:
    """
    Get the brush type property name for a given mode.

    Renamed from '*_tool' to '*_brush_type' in Blender 5.0.
    """
    if is_blender_5():
        return f"{brush_mode}_brush_type"
    else:
        return f"{brush_mode}_tool"


def setup_cpu_rendering(scene: bpy.types.Scene) -> None:
    """
    Configure scene for CPU rendering (optimal for weak GPU).
    """
    scene.cycles.device = "CPU"

    # Optimize for CPU
    scene.cycles.use_auto_tile = True

    # Reasonable sample count
    scene.cycles.samples = 128
    scene.cycles.preview_samples = 32

    # Denoising
    scene.cycles.use_denoising = True
    if hasattr(scene.cycles, "denoiser"):
        scene.cycles.denoiser = "OPENIMAGEDENOISE"  # CPU-based denoiser


def setup_eevee_optimized(scene: bpy.types.Scene) -> None:
    """
    Configure EEVEE for better performance on limited hardware.
    """
    set_render_engine(scene, "EEVEE")

    eevee = scene.eevee

    # Reduce quality for performance
    eevee.taa_render_samples = 64
    eevee.taa_samples = 16

    # Shadows - balanced
    eevee.shadow_cube_size = "512"
    eevee.shadow_cascade_size = "1024"

    # Disable expensive effects
    eevee.use_ssr = False  # Screen space reflections
    eevee.use_motion_blur = False

    # Keep ambient occlusion (looks good, not too expensive)
    eevee.use_gtao = True


def create_instance_collection(name: str, objects: list[bpy.types.Object]) -> bpy.types.Collection:
    """
    Create a collection for instancing.

    This is the recommended way to instance multiple objects for performance.
    """
    collection = bpy.data.collections.new(name)

    for obj in objects:
        collection.objects.link(obj)
        # Remove from scene collection to avoid double rendering
        if obj.users_collection:
            for coll in obj.users_collection:
                if coll != collection:
                    coll.objects.unlink(obj)

    return collection


def create_collection_instance(
    collection: bpy.types.Collection,
    location: tuple[float, float, float] = (0, 0, 0),
    name: Optional[str] = None,
) -> bpy.types.Object:
    """
    Create an instance of a collection at a given location.

    Collection instancing is much more efficient than duplicating geometry.
    """
    instance_name = name or f"{collection.name}_instance"

    empty = bpy.data.objects.new(instance_name, None)
    empty.instance_type = "COLLECTION"
    empty.instance_collection = collection
    empty.location = location

    return empty


def get_gpu_texture_from_image(image: bpy.types.Image):
    """
    Get GPU texture from image (Blender 5.0 compatible).

    BGL and Image.bindcode are removed in Blender 5.0.
    """
    import gpu

    return gpu.texture.from_image(image)


# Material helpers
def create_principled_material(
    name: str,
    base_color: tuple[float, float, float, float] = (0.8, 0.8, 0.8, 1.0),
    metallic: float = 0.0,
    roughness: float = 0.5,
) -> bpy.types.Material:
    """
    Create a Principled BSDF material.

    Works consistently across Blender versions.
    """
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True

    nodes = mat.node_tree.nodes
    principled = nodes.get("Principled BSDF")

    if principled:
        principled.inputs["Base Color"].default_value = base_color
        principled.inputs["Metallic"].default_value = metallic
        principled.inputs["Roughness"].default_value = roughness

    return mat


# Print version info
def print_version_info() -> None:
    """Print Blender version and compatibility information."""
    print(f"Blender Version: {BLENDER_VERSION_STRING}")
    print(f"Is Blender 5.0+: {is_blender_5()}")
    print(f"EEVEE Identifier: {get_eevee_identifier()}")
    print(f"Boolean Fast Solver: {get_boolean_solver_fast()}")
