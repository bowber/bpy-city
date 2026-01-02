"""
Level of Detail (LOD) system for bpy-city.
Provides mesh simplification and LOD management for large city scenes.

Key features:
- Distance-based LOD switching
- Mesh decimation for distant objects
- Instancing support for repeated elements
- Memory-efficient LOD caching
"""

import bpy
import bmesh
import math
from enum import Enum, auto
from dataclasses import dataclass, field
from typing import Optional, Callable


class LODLevel(Enum):
    """Level of detail levels."""

    FULL = 0  # Full detail, closest to camera
    HIGH = 1  # High detail, minor simplification
    MEDIUM = 2  # Medium detail, significant simplification
    LOW = 3  # Low detail, major simplification
    BILLBOARD = 4  # Billboard/impostor, furthest from camera


@dataclass
class LODConfig:
    """Configuration for LOD system."""

    # Distance thresholds (in Blender units / meters)
    full_distance: float = 20.0
    high_distance: float = 50.0
    medium_distance: float = 100.0
    low_distance: float = 200.0
    billboard_distance: float = 500.0

    # Decimation ratios (1.0 = no decimation)
    high_ratio: float = 0.7
    medium_ratio: float = 0.4
    low_ratio: float = 0.15
    billboard_ratio: float = 0.05

    # Enable/disable specific features
    use_billboards: bool = False
    use_instancing: bool = True
    cache_lod_meshes: bool = True

    # Memory limits
    max_cached_meshes: int = 1000


@dataclass
class LODObject:
    """Tracks an object with its LOD variants."""

    original: bpy.types.Object
    lod_meshes: dict[LODLevel, bpy.types.Mesh] = field(default_factory=dict)
    current_lod: LODLevel = LODLevel.FULL
    distance_to_camera: float = 0.0


class LODManager:
    """
    Manages Level of Detail for city objects.

    The LOD system helps maintain performance when rendering
    large cities by simplifying distant geometry.
    """

    def __init__(self, config: Optional[LODConfig] = None):
        """
        Initialize LOD manager.

        Args:
            config: LOD configuration
        """
        self.config = config or LODConfig()
        self.tracked_objects: dict[str, LODObject] = {}
        self._mesh_cache: dict[str, dict[LODLevel, bpy.types.Mesh]] = {}
        self._instance_sources: dict[str, bpy.types.Object] = {}

    def register_object(self, obj: bpy.types.Object, generate_lods: bool = True) -> LODObject:
        """
        Register an object for LOD management.

        Args:
            obj: Blender object to track
            generate_lods: If True, generate LOD meshes immediately

        Returns:
            LODObject tracking entry
        """
        lod_obj = LODObject(original=obj)
        self.tracked_objects[obj.name] = lod_obj

        if generate_lods:
            self._generate_lod_meshes(lod_obj)

        return lod_obj

    def unregister_object(self, obj: bpy.types.Object):
        """Remove an object from LOD tracking."""
        if obj.name in self.tracked_objects:
            lod_obj = self.tracked_objects[obj.name]
            # Clean up LOD meshes
            for mesh in lod_obj.lod_meshes.values():
                if mesh and mesh.users == 0:
                    bpy.data.meshes.remove(mesh)
            del self.tracked_objects[obj.name]

    def update_lods(self, camera: Optional[bpy.types.Object] = None):
        """
        Update LOD levels for all tracked objects based on camera distance.

        Args:
            camera: Camera object (uses active camera if None)
        """
        if camera is None:
            camera = bpy.context.scene.camera

        if camera is None:
            return

        camera_loc = camera.location

        for obj_name, lod_obj in self.tracked_objects.items():
            if lod_obj.original is None:
                continue

            # Calculate distance
            obj_loc = lod_obj.original.location
            distance = math.sqrt(
                (camera_loc.x - obj_loc.x) ** 2
                + (camera_loc.y - obj_loc.y) ** 2
                + (camera_loc.z - obj_loc.z) ** 2
            )
            lod_obj.distance_to_camera = distance

            # Determine appropriate LOD level
            new_lod = self._get_lod_level(distance)

            # Switch LOD if needed
            if new_lod != lod_obj.current_lod:
                self._switch_lod(lod_obj, new_lod)

    def _get_lod_level(self, distance: float) -> LODLevel:
        """Determine LOD level based on distance."""
        if distance < self.config.full_distance:
            return LODLevel.FULL
        elif distance < self.config.high_distance:
            return LODLevel.HIGH
        elif distance < self.config.medium_distance:
            return LODLevel.MEDIUM
        elif distance < self.config.low_distance:
            return LODLevel.LOW
        else:
            return LODLevel.BILLBOARD if self.config.use_billboards else LODLevel.LOW

    def _switch_lod(self, lod_obj: LODObject, new_lod: LODLevel):
        """Switch an object to a different LOD level."""
        if new_lod == LODLevel.FULL:
            # Restore original mesh
            pass  # Original mesh is always kept
        elif new_lod in lod_obj.lod_meshes:
            # Use cached LOD mesh
            lod_obj.original.data = lod_obj.lod_meshes[new_lod]

        lod_obj.current_lod = new_lod

    def _generate_lod_meshes(self, lod_obj: LODObject):
        """Generate LOD mesh variants for an object."""
        obj = lod_obj.original

        if obj.data is None or not isinstance(obj.data, bpy.types.Mesh):
            return

        original_mesh = obj.data

        # Generate each LOD level
        for level in [LODLevel.HIGH, LODLevel.MEDIUM, LODLevel.LOW]:
            ratio = self._get_decimation_ratio(level)
            lod_mesh = self._decimate_mesh(original_mesh, ratio, f"{obj.name}_LOD{level.value}")
            if lod_mesh:
                lod_obj.lod_meshes[level] = lod_mesh

    def _get_decimation_ratio(self, level: LODLevel) -> float:
        """Get decimation ratio for LOD level."""
        if level == LODLevel.HIGH:
            return self.config.high_ratio
        elif level == LODLevel.MEDIUM:
            return self.config.medium_ratio
        elif level == LODLevel.LOW:
            return self.config.low_ratio
        elif level == LODLevel.BILLBOARD:
            return self.config.billboard_ratio
        return 1.0

    def _decimate_mesh(
        self, mesh: bpy.types.Mesh, ratio: float, name: str
    ) -> Optional[bpy.types.Mesh]:
        """
        Create a decimated copy of a mesh.

        Args:
            mesh: Source mesh
            ratio: Target ratio (0-1, where 1 is no decimation)
            name: Name for the new mesh

        Returns:
            Decimated mesh copy
        """
        if ratio >= 1.0:
            return None

        # Create a copy of the mesh
        new_mesh = mesh.copy()
        new_mesh.name = name

        # Create temporary object for decimation
        temp_obj = bpy.data.objects.new("_temp_decimate", new_mesh)
        bpy.context.collection.objects.link(temp_obj)

        # Apply decimation modifier
        mod = temp_obj.modifiers.new("Decimate", "DECIMATE")
        mod.ratio = ratio
        mod.use_collapse_triangulate = True

        # Apply modifier
        bpy.context.view_layer.objects.active = temp_obj
        with bpy.context.temp_override(object=temp_obj):
            bpy.ops.object.modifier_apply(modifier=mod.name)

        # Get the modified mesh and clean up
        result_mesh = temp_obj.data
        bpy.data.objects.remove(temp_obj)

        return result_mesh

    def setup_instancing(
        self,
        source_obj: bpy.types.Object,
        positions: list[tuple[float, float, float]],
        rotations: Optional[list[tuple[float, float, float]]] = None,
        scales: Optional[list[tuple[float, float, float]]] = None,
        collection: Optional[bpy.types.Collection] = None,
    ) -> list[bpy.types.Object]:
        """
        Create instances of an object at multiple positions.

        Uses Blender's linked duplicates for memory efficiency.

        Args:
            source_obj: Object to instance
            positions: List of (x, y, z) positions
            rotations: Optional list of (rx, ry, rz) rotations
            scales: Optional list of (sx, sy, sz) scales
            collection: Target collection for instances

        Returns:
            List of instance objects
        """
        instances = []
        mesh = source_obj.data

        for i, pos in enumerate(positions):
            # Create linked duplicate
            instance = bpy.data.objects.new(f"{source_obj.name}_inst_{i}", mesh)
            instance.location = pos

            if rotations and i < len(rotations):
                instance.rotation_euler = rotations[i]

            if scales and i < len(scales):
                instance.scale = scales[i]

            # Link to collection
            if collection:
                collection.objects.link(instance)
            else:
                bpy.context.collection.objects.link(instance)

            instances.append(instance)

        return instances

    def create_proxy_collection(
        self,
        objects: list[bpy.types.Object],
        proxy_detail: float = 0.1,
        collection_name: str = "ProxyObjects",
    ) -> bpy.types.Collection:
        """
        Create a proxy collection with simplified objects.

        Useful for viewport navigation with large cities.

        Args:
            objects: Objects to create proxies for
            proxy_detail: Decimation ratio for proxies
            collection_name: Name for proxy collection

        Returns:
            Collection containing proxy objects
        """
        # Create or get collection
        if collection_name in bpy.data.collections:
            proxy_coll = bpy.data.collections[collection_name]
        else:
            proxy_coll = bpy.data.collections.new(collection_name)
            bpy.context.scene.collection.children.link(proxy_coll)

        for obj in objects:
            if not isinstance(obj.data, bpy.types.Mesh):
                continue

            # Create decimated proxy
            proxy_mesh = self._decimate_mesh(obj.data, proxy_detail, f"{obj.name}_proxy")

            if proxy_mesh:
                proxy_obj = bpy.data.objects.new(f"{obj.name}_proxy", proxy_mesh)
                proxy_obj.location = obj.location
                proxy_obj.rotation_euler = obj.rotation_euler
                proxy_obj.scale = obj.scale
                proxy_coll.objects.link(proxy_obj)

        return proxy_coll

    def get_stats(self) -> dict:
        """Get statistics about LOD usage."""
        stats = {
            "tracked_objects": len(self.tracked_objects),
            "lod_distribution": {level.name: 0 for level in LODLevel},
            "total_cached_meshes": sum(
                len(lod_obj.lod_meshes) for lod_obj in self.tracked_objects.values()
            ),
        }

        for lod_obj in self.tracked_objects.values():
            stats["lod_distribution"][lod_obj.current_lod.name] += 1

        return stats

    def clear_cache(self):
        """Clear all cached LOD meshes."""
        for lod_obj in self.tracked_objects.values():
            for mesh in lod_obj.lod_meshes.values():
                if mesh and mesh.users == 0:
                    bpy.data.meshes.remove(mesh)
            lod_obj.lod_meshes.clear()

        self._mesh_cache.clear()


class LODBuilder:
    """
    Helper class for building objects with LOD support.

    Use this when generating city geometry to automatically
    create LOD-friendly meshes.
    """

    def __init__(self, manager: LODManager, detail_level: str = "medium"):
        """
        Initialize LOD builder.

        Args:
            manager: LOD manager instance
            detail_level: Base detail level ("low", "medium", "high")
        """
        self.manager = manager
        self.detail_level = detail_level

        # Detail level affects base geometry complexity
        self.detail_multipliers = {"low": 0.5, "medium": 1.0, "high": 2.0}

    def get_segment_count(self, base_segments: int) -> int:
        """
        Get adjusted segment count based on detail level.

        Args:
            base_segments: Base number of segments

        Returns:
            Adjusted segment count
        """
        multiplier = self.detail_multipliers.get(self.detail_level, 1.0)
        return max(3, int(base_segments * multiplier))

    def should_include_detail(self, importance: float) -> bool:
        """
        Determine if a detail should be included based on importance.

        Args:
            importance: Importance value (0-1, higher = more important)

        Returns:
            True if detail should be included
        """
        thresholds = {"low": 0.7, "medium": 0.4, "high": 0.1}
        threshold = thresholds.get(self.detail_level, 0.5)
        return importance >= threshold

    def create_and_register(
        self, obj: bpy.types.Object, generate_lods: bool = True
    ) -> bpy.types.Object:
        """
        Create object and register it with LOD manager.

        Args:
            obj: Object to register
            generate_lods: Whether to generate LOD meshes

        Returns:
            The registered object
        """
        if self.manager.config.cache_lod_meshes:
            self.manager.register_object(obj, generate_lods)
        return obj


def setup_lod_animation_handler(manager: LODManager):
    """
    Set up a frame change handler to update LODs during animation.

    Args:
        manager: LOD manager instance
    """

    def update_lods_handler(scene):
        manager.update_lods()

    # Remove existing handler if present
    for handler in bpy.app.handlers.frame_change_post:
        if handler.__name__ == "update_lods_handler":
            bpy.app.handlers.frame_change_post.remove(handler)

    bpy.app.handlers.frame_change_post.append(update_lods_handler)


def setup_lod_viewport_handler(manager: LODManager):
    """
    Set up a viewport update handler for LOD switching.

    Note: This is a simplified version; full implementation
    would use a timer or draw handler.

    Args:
        manager: LOD manager instance
    """

    def update_lods_timer():
        manager.update_lods()
        return 0.5  # Update every 0.5 seconds

    bpy.app.timers.register(update_lods_timer)
