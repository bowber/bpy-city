"""
Utilities package for bpy-city.
Contains helper functions for mesh operations, randomization, and Blender compatibility.
"""

from .blender5_compat import (
    BLENDER_VERSION,
    is_blender_5,
    get_eevee_identifier,
    set_render_engine,
)
from .mesh_utils import (
    create_box,
    create_cylinder,
    create_plane,
    extrude_face,
    join_objects,
)
from .random_utils import SeededRandom
from .cleanup import cleanup_scene, cleanup_orphans
from .collections import (
    create_collection,
    get_or_create_collection,
    link_object_to_collection,
)
from .lod import (
    LODLevel,
    LODConfig,
    LODManager,
    LODBuilder,
)
from .lighting import (
    LightingPreset,
    LightingSetup,
    setup_lighting,
    setup_lighting_by_time,
)

__all__ = [
    # Blender compatibility
    "BLENDER_VERSION",
    "is_blender_5",
    "get_eevee_identifier",
    "set_render_engine",
    # Mesh utilities
    "create_box",
    "create_cylinder",
    "create_plane",
    "extrude_face",
    "join_objects",
    # Random
    "SeededRandom",
    # Cleanup
    "cleanup_scene",
    "cleanup_orphans",
    # Collections
    "create_collection",
    "get_or_create_collection",
    "link_object_to_collection",
    # LOD
    "LODLevel",
    "LODConfig",
    "LODManager",
    "LODBuilder",
    # Lighting
    "LightingPreset",
    "LightingSetup",
    "setup_lighting",
    "setup_lighting_by_time",
]
