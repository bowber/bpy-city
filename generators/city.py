"""
Asset-based city generator for bpy-city.
Uses pre-made 3D assets (like Kenney's City Kit) to build cities.

Supports:
- Buildings (from City Kit Commercial)
- Cars/Vehicles (from Car Kit)
- Trees/Nature (from Nature Kit)
- Traffic Lights & Signs (from City Kit Roads)
- Street Furniture (from Furniture Kit)
"""

import bpy
import os
import math
import random
from typing import Optional
from pathlib import Path


class AssetLibrary:
    """Manages loading and caching of 3D assets."""

    def __init__(self, assets_dir: str):
        self.assets_dir = Path(assets_dir)
        self.loaded_objects: dict[str, bpy.types.Object] = {}
        self.asset_dimensions: dict[str, tuple[float, float, float]] = {}

    def scan_assets(self) -> dict[str, list[str]]:
        """Scan directory for available assets, organized by category."""
        categories = {
            # Buildings (City Kit Commercial)
            "buildings": [],
            "skyscrapers": [],
            "low_detail": [],
            "details": [],
            # Vehicles (Car Kit)
            "cars": [],
            "trucks": [],
            "special_vehicles": [],
            # Nature (Nature Kit) - separate temperate and tropical trees
            "trees": [],  # Temperate trees only (no palms)
            "trees_tropical": [],  # Palm trees for tropical biome
            "bushes": [],
            "flowers": [],
            # Roads (City Kit Roads)
            "traffic_lights": [],
            "road_props": [],
            # Furniture (outdoor-suitable)
            "benches": [],
            "street_furniture": [],
        }

        # Scan City Kit Commercial buildings
        buildings_dir = self.assets_dir / "Models" / "GLB format"
        if buildings_dir.exists():
            for f in buildings_dir.glob("*.glb"):
                name = f.stem
                if "skyscraper" in name:
                    categories["skyscrapers"].append(str(f))
                elif "low-detail" in name:
                    categories["low_detail"].append(str(f))
                elif "detail" in name:
                    categories["details"].append(str(f))
                elif "building" in name:
                    categories["buildings"].append(str(f))

        # Scan Car Kit
        cars_dir = self.assets_dir / "cars" / "Models" / "GLB format"
        if cars_dir.exists():
            for f in cars_dir.glob("*.glb"):
                name = f.stem
                # Skip debris, wheels, cones
                if any(x in name for x in ["debris", "wheel", "cone", "box"]):
                    continue
                if any(x in name for x in ["truck", "delivery", "garbage"]):
                    categories["trucks"].append(str(f))
                elif any(x in name for x in ["ambulance", "firetruck", "police", "tractor"]):
                    categories["special_vehicles"].append(str(f))
                else:
                    categories["cars"].append(str(f))

        # Scan Nature Kit
        nature_dir = self.assets_dir / "nature" / "Models" / "GLTF format"
        if nature_dir.exists():
            for f in nature_dir.glob("*.glb"):
                name = f.stem
                if "tree" in name:
                    # Separate palm/tropical trees from temperate trees
                    if "palm" in name.lower():
                        categories["trees_tropical"].append(str(f))
                    else:
                        categories["trees"].append(str(f))
                elif any(x in name for x in ["bush", "plant_bush"]):
                    categories["bushes"].append(str(f))
                elif "flower" in name:
                    categories["flowers"].append(str(f))

        # Scan City Kit Roads
        roads_dir = self.assets_dir / "roads" / "Models" / "GLB format"
        if roads_dir.exists():
            for f in roads_dir.glob("*.glb"):
                name = f.stem
                if "light-" in name:
                    categories["traffic_lights"].append(str(f))
                elif any(x in name for x in ["construction", "sign"]):
                    categories["road_props"].append(str(f))

        # Scan Furniture Kit (outdoor-suitable items)
        furniture_dir = self.assets_dir / "furniture" / "Models" / "GLTF format"
        if furniture_dir.exists():
            for f in furniture_dir.glob("*.glb"):
                name = f.stem
                if "bench" in name.lower():
                    categories["benches"].append(str(f))
                elif any(x in name.lower() for x in ["trashcan", "pottedplant", "plantsmall"]):
                    categories["street_furniture"].append(str(f))

        return categories

    def load_asset(self, filepath: str, name: Optional[str] = None) -> bpy.types.Object:
        """Load a GLB asset and return the main object."""
        if filepath in self.loaded_objects:
            return self.loaded_objects[filepath]

        # Import the GLB
        bpy.ops.import_scene.gltf(filepath=filepath)

        # Get the imported objects (newest objects in scene)
        imported = [obj for obj in bpy.context.selected_objects if obj.type == "MESH"]

        if not imported:
            raise ValueError(f"No mesh objects found in {filepath}")

        # If multiple objects, join them
        if len(imported) > 1:
            bpy.ops.object.select_all(action="DESELECT")
            for obj in imported:
                obj.select_set(True)
            bpy.context.view_layer.objects.active = imported[0]
            bpy.ops.object.join()
            main_obj = bpy.context.active_object
        else:
            main_obj = imported[0]

        # Rename
        asset_name = name or Path(filepath).stem
        main_obj.name = f"Asset_{asset_name}"

        # Store dimensions
        self.asset_dimensions[filepath] = tuple(main_obj.dimensions)

        # Hide the original (we'll create instances from it)
        main_obj.hide_viewport = True
        main_obj.hide_render = True

        self.loaded_objects[filepath] = main_obj
        return main_obj

    def create_instance(
        self,
        filepath: str,
        location: tuple[float, float, float],
        rotation: float = 0.0,
        scale: float = 1.0,
    ) -> bpy.types.Object:
        """Create an instance of a loaded asset."""
        if filepath not in self.loaded_objects:
            self.load_asset(filepath)

        original = self.loaded_objects[filepath]

        # Create linked duplicate (instance)
        instance = bpy.data.objects.new(name=f"{original.name}_instance", object_data=original.data)

        # Set transform
        instance.location = location
        instance.rotation_euler = (0, 0, rotation)
        instance.scale = (scale, scale, scale)

        # Link to scene
        bpy.context.collection.objects.link(instance)

        return instance

    def get_dimensions(self, filepath: str) -> tuple[float, float, float]:
        """Get dimensions of an asset (load if needed)."""
        if filepath not in self.asset_dimensions:
            self.load_asset(filepath)
        return self.asset_dimensions[filepath]


class AssetCityGenerator:
    """
    Generates a city using pre-made 3D assets.

    Usage:
        generator = AssetCityGenerator("/path/to/assets")
        generator.generate(grid_size=(10, 10))
    """

    def __init__(
        self,
        assets_dir: str,
        seed: Optional[int] = None,
    ):
        self.assets_dir = assets_dir
        self.seed = seed or random.randint(0, 2**32 - 1)
        self.rng = random.Random(self.seed)

        self.library = AssetLibrary(assets_dir)
        self.categories = self.library.scan_assets()

        # City parameters
        self.block_size = 4.0  # Size of each city block
        self.road_width = 1.0
        self.building_spacing = 0.4  # Increased from 0.2 for more realistic gaps

        # Stats
        self.stats = {
            "buildings": 0,
            "skyscrapers": 0,
            "cars": 0,
            "trees": 0,
            "traffic_lights": 0,
            "street_furniture": 0,
        }

    def generate(
        self,
        grid_size: tuple[int, int] = (10, 10),
        clean_scene: bool = True,
        include_ground: bool = True,
        include_skyscrapers: bool = True,
        include_cars: bool = True,
        include_trees: bool = True,
        include_traffic_lights: bool = True,
        include_street_furniture: bool = True,
        car_density: float = 0.3,  # 0.0 to 1.0
        tree_density: float = 0.5,  # 0.0 to 1.0
    ) -> None:
        """Generate the city."""
        print(f"Generating asset-based city ({grid_size[0]}x{grid_size[1]})...")
        print(f"Seed: {self.seed}")

        total_assets = sum(len(v) for v in self.categories.values())
        print(f"Available assets: {total_assets}")
        for cat, assets in self.categories.items():
            if assets:
                print(f"  - {cat}: {len(assets)}")

        if clean_scene:
            self._clean_scene()

        # Create collections
        self._setup_collections()

        # Generate ground
        if include_ground:
            self._create_ground(grid_size)

        # Generate roads
        self._create_roads(grid_size)

        # Place buildings
        self._place_buildings(grid_size, include_skyscrapers)

        # Place cars on roads
        if include_cars and (self.categories["cars"] or self.categories["trucks"]):
            self._place_cars(grid_size, car_density)

        # Place trees
        if include_trees and self.categories["trees"]:
            self._place_trees(grid_size, tree_density)

        # Place traffic lights at intersections
        if include_traffic_lights and self.categories["traffic_lights"]:
            self._place_traffic_lights(grid_size)

        # Place street furniture
        if include_street_furniture:
            self._place_street_furniture(grid_size)

        # Setup lighting
        self._setup_lighting()

        # Setup camera
        self._setup_camera(grid_size)

        print(f"\nCity generated!")
        for key, value in self.stats.items():
            if value > 0:
                print(f"  {key}: {value}")

    def _clean_scene(self) -> None:
        """Remove all objects from scene."""
        bpy.ops.object.select_all(action="SELECT")
        bpy.ops.object.delete()

        # Clean orphan data
        for block in [bpy.data.meshes, bpy.data.materials, bpy.data.images]:
            for item in block:
                if item.users == 0:
                    block.remove(item)

    def _setup_collections(self) -> None:
        """Create collections for organization."""
        self.collections = {}

        for name in [
            "Buildings",
            "Skyscrapers",
            "Roads",
            "Ground",
            "Cars",
            "Trees",
            "TrafficLights",
            "StreetFurniture",
        ]:
            coll = bpy.data.collections.new(name)
            bpy.context.scene.collection.children.link(coll)
            self.collections[name] = coll

    def _create_ground(self, grid_size: tuple[int, int]) -> None:
        """Create ground plane."""
        total_size = (
            grid_size[0] * (self.block_size + self.road_width),
            grid_size[1] * (self.block_size + self.road_width),
        )

        bpy.ops.mesh.primitive_plane_add(
            size=1, location=(total_size[0] / 2, total_size[1] / 2, -0.01)
        )
        ground = bpy.context.active_object
        ground.name = "Ground"
        ground.scale = (total_size[0] * 1.2, total_size[1] * 1.2, 1)

        # Green ground material
        mat = bpy.data.materials.new("Ground_Mat")
        mat.use_nodes = True
        mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (
            0.15,
            0.4,
            0.15,
            1,
        )
        mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.9
        ground.data.materials.append(mat)

        # Move to collection
        bpy.context.collection.objects.unlink(ground)
        self.collections["Ground"].objects.link(ground)

    def _create_roads(self, grid_size: tuple[int, int]) -> None:
        """Create road grid with proper intersections and sidewalks."""
        # Road material (dark asphalt)
        road_mat = bpy.data.materials.new("Road_Mat")
        road_mat.use_nodes = True
        road_mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (
            0.15,
            0.15,
            0.17,
            1,
        )
        road_mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.85

        # Sidewalk material (lighter concrete)
        sidewalk_mat = bpy.data.materials.new("Sidewalk_Mat")
        sidewalk_mat.use_nodes = True
        sidewalk_mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (
            0.55,
            0.53,
            0.50,
            1,
        )
        sidewalk_mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.9

        cell_size = self.block_size + self.road_width
        sidewalk_width = 0.35  # Wider sidewalks for visibility

        # Create one large road surface covering all roads
        total_width = grid_size[0] * cell_size + self.road_width
        total_height = grid_size[1] * cell_size + self.road_width

        # Horizontal road strips (between blocks)
        for y in range(grid_size[1] + 1):
            bpy.ops.mesh.primitive_plane_add(size=1)
            road = bpy.context.active_object
            road.name = f"Road_H_{y}"
            road.scale = (total_width, self.road_width, 1)
            road.location = (total_width / 2 - self.road_width / 2, y * cell_size, 0.001)
            road.data.materials.append(road_mat)

            bpy.context.collection.objects.unlink(road)
            self.collections["Roads"].objects.link(road)

        # Vertical road strips (between blocks)
        for x in range(grid_size[0] + 1):
            bpy.ops.mesh.primitive_plane_add(size=1)
            road = bpy.context.active_object
            road.name = f"Road_V_{x}"
            road.scale = (self.road_width, total_height, 1)
            road.location = (x * cell_size, total_height / 2 - self.road_width / 2, 0.001)
            road.data.materials.append(road_mat)

            bpy.context.collection.objects.unlink(road)
            self.collections["Roads"].objects.link(road)

        # Add intersection tiles to prevent z-fighting
        for ix in range(grid_size[0] + 1):
            for iy in range(grid_size[1] + 1):
                bpy.ops.mesh.primitive_plane_add(size=1)
                intersection = bpy.context.active_object
                intersection.name = f"Intersection_{ix}_{iy}"
                intersection.scale = (self.road_width * 1.1, self.road_width * 1.1, 1)
                intersection.location = (
                    ix * cell_size,
                    iy * cell_size,
                    0.002,
                )  # Slightly above roads
                intersection.data.materials.append(road_mat)
                bpy.context.collection.objects.unlink(intersection)
                self.collections["Roads"].objects.link(intersection)

        # Add crosswalk markings at intersections
        crosswalk_mat = bpy.data.materials.new("Crosswalk_Mat")
        crosswalk_mat.use_nodes = True
        crosswalk_mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (
            0.95,
            0.95,
            0.92,
            1,
        )  # Off-white
        crosswalk_mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.7

        stripe_width = 0.1
        stripe_length = self.road_width * 0.35
        stripe_spacing = 0.18
        num_stripes = 3  # Reduced from 5 for performance

        for ix in range(grid_size[0] + 1):
            for iy in range(grid_size[1] + 1):
                int_x = ix * cell_size
                int_y = iy * cell_size

                # Crosswalks in 4 directions from intersection
                crosswalk_positions = [
                    # North crosswalk
                    (int_x, int_y + self.road_width * 0.35, 0),
                    # South crosswalk
                    (int_x, int_y - self.road_width * 0.35, 0),
                    # East crosswalk
                    (int_x + self.road_width * 0.35, int_y, math.pi / 2),
                    # West crosswalk
                    (int_x - self.road_width * 0.35, int_y, math.pi / 2),
                ]

                for cx, cy, rot in crosswalk_positions:
                    # Create stripes for each crosswalk
                    for s in range(num_stripes):
                        offset = (s - num_stripes // 2) * stripe_spacing
                        bpy.ops.mesh.primitive_plane_add(size=1)
                        stripe = bpy.context.active_object
                        stripe.name = f"Crosswalk_{ix}_{iy}_{s}"
                        stripe.scale = (stripe_width, stripe_length, 1)
                        if rot == 0:
                            stripe.location = (cx + offset, cy, 0.003)
                        else:
                            stripe.location = (cx, cy + offset, 0.003)
                            stripe.rotation_euler = (0, 0, rot)
                        stripe.data.materials.append(crosswalk_mat)
                        bpy.context.collection.objects.unlink(stripe)
                        self.collections["Roads"].objects.link(stripe)

        # Add center lane markings on roads (sparse for performance)
        # Only add a few key lane markers, not continuous dashing
        lane_mark_mat = bpy.data.materials.new("LaneMark_Mat")
        lane_mark_mat.use_nodes = True
        lane_mark_mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (
            0.9,
            0.85,
            0.2,
            1,
        )  # Yellow
        lane_mark_mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.6

        # Use longer continuous line segments instead of many small dashes
        # Place one line segment per road section between intersections
        for y in range(grid_size[1] + 1):
            road_y = y * cell_size
            for gx in range(grid_size[0]):
                # One line segment per block section
                segment_start = gx * cell_size + self.road_width * 0.6
                segment_end = (gx + 1) * cell_size - self.road_width * 0.6
                segment_length = segment_end - segment_start
                if segment_length > 0.2:
                    bpy.ops.mesh.primitive_plane_add(size=1)
                    line = bpy.context.active_object
                    line.name = f"LaneLine_H_{y}_{gx}"
                    line.scale = (segment_length, 0.04, 1)
                    line.location = ((segment_start + segment_end) / 2, road_y, 0.003)
                    line.data.materials.append(lane_mark_mat)
                    bpy.context.collection.objects.unlink(line)
                    self.collections["Roads"].objects.link(line)

        # Vertical road lane lines
        for x in range(grid_size[0] + 1):
            road_x = x * cell_size
            for gy in range(grid_size[1]):
                segment_start = gy * cell_size + self.road_width * 0.6
                segment_end = (gy + 1) * cell_size - self.road_width * 0.6
                segment_length = segment_end - segment_start
                if segment_length > 0.2:
                    bpy.ops.mesh.primitive_plane_add(size=1)
                    line = bpy.context.active_object
                    line.name = f"LaneLine_V_{x}_{gy}"
                    line.scale = (0.04, segment_length, 1)
                    line.location = (road_x, (segment_start + segment_end) / 2, 0.003)
                    line.data.materials.append(lane_mark_mat)
                    bpy.context.collection.objects.unlink(line)
                    self.collections["Roads"].objects.link(line)

        # Add sidewalks around each block
        for gx in range(grid_size[0]):
            for gy in range(grid_size[1]):
                block_x = gx * cell_size + self.road_width / 2
                block_y = gy * cell_size + self.road_width / 2

                # Create sidewalk as a frame around the block
                # Bottom sidewalk
                bpy.ops.mesh.primitive_plane_add(size=1)
                sw = bpy.context.active_object
                sw.name = f"Sidewalk_{gx}_{gy}_B"
                sw.scale = (self.block_size, sidewalk_width, 1)
                sw.location = (block_x + self.block_size / 2, block_y + sidewalk_width / 2, 0.002)
                sw.data.materials.append(sidewalk_mat)
                bpy.context.collection.objects.unlink(sw)
                self.collections["Roads"].objects.link(sw)

                # Top sidewalk
                bpy.ops.mesh.primitive_plane_add(size=1)
                sw = bpy.context.active_object
                sw.name = f"Sidewalk_{gx}_{gy}_T"
                sw.scale = (self.block_size, sidewalk_width, 1)
                sw.location = (
                    block_x + self.block_size / 2,
                    block_y + self.block_size - sidewalk_width / 2,
                    0.002,
                )
                sw.data.materials.append(sidewalk_mat)
                bpy.context.collection.objects.unlink(sw)
                self.collections["Roads"].objects.link(sw)

                # Left sidewalk
                bpy.ops.mesh.primitive_plane_add(size=1)
                sw = bpy.context.active_object
                sw.name = f"Sidewalk_{gx}_{gy}_L"
                sw.scale = (sidewalk_width, self.block_size - 2 * sidewalk_width, 1)
                sw.location = (block_x + sidewalk_width / 2, block_y + self.block_size / 2, 0.002)
                sw.data.materials.append(sidewalk_mat)
                bpy.context.collection.objects.unlink(sw)
                self.collections["Roads"].objects.link(sw)

                # Right sidewalk
                bpy.ops.mesh.primitive_plane_add(size=1)
                sw = bpy.context.active_object
                sw.name = f"Sidewalk_{gx}_{gy}_R"
                sw.scale = (sidewalk_width, self.block_size - 2 * sidewalk_width, 1)
                sw.location = (
                    block_x + self.block_size - sidewalk_width / 2,
                    block_y + self.block_size / 2,
                    0.002,
                )
                sw.data.materials.append(sidewalk_mat)
                bpy.context.collection.objects.unlink(sw)
                self.collections["Roads"].objects.link(sw)

    def _place_buildings(self, grid_size: tuple[int, int], include_skyscrapers: bool) -> None:
        """Place buildings on the grid with gradient density from center."""
        cell_size = self.block_size + self.road_width

        # Determine CBD center and max radius for gradient
        center_x = grid_size[0] / 2
        center_y = grid_size[1] / 2
        max_dist = math.sqrt(center_x**2 + center_y**2)

        for gx in range(grid_size[0]):
            for gy in range(grid_size[1]):
                # Block center position
                block_x = gx * cell_size + self.road_width / 2 + self.block_size / 2
                block_y = gy * cell_size + self.road_width / 2 + self.block_size / 2

                # Calculate distance to center (normalized 0-1)
                dist_to_center = math.sqrt((gx - center_x + 0.5) ** 2 + (gy - center_y + 0.5) ** 2)
                normalized_dist = dist_to_center / max_dist if max_dist > 0 else 0

                # Skyscraper probability decreases with distance from center
                # High probability in center, decreasing outward
                skyscraper_prob = max(0, 1.0 - normalized_dist * 2.5) if include_skyscrapers else 0

                if self.categories["skyscrapers"] and self.rng.random() < skyscraper_prob:
                    # Place skyscraper
                    self._place_skyscraper(block_x, block_y)
                else:
                    # Place regular buildings
                    # More buildings in denser areas (closer to center)
                    # Increased minimums for denser city feel
                    min_buildings = 3 if normalized_dist < 0.5 else 2
                    max_buildings = 4  # Always try for max density
                    self._place_block_buildings(block_x, block_y, min_buildings, max_buildings)

    def _apply_building_tint(self, obj: bpy.types.Object) -> None:
        """Apply a colorful random tint to a building for variety."""
        # Extended color palette for buildings - MORE SATURATED colors
        tint_colors = [
            # Warm tones (more saturated)
            (1.0, 0.85, 0.70),  # Warm cream/peach
            (1.0, 0.78, 0.60),  # Salmon
            (0.95, 0.82, 0.65),  # Sandy beige
            (0.98, 0.75, 0.55),  # Terracotta
            (0.90, 0.72, 0.55),  # Adobe tan
            (1.0, 0.90, 0.70),  # Golden yellow
            # Cool tones (more saturated)
            (0.70, 0.85, 1.0),  # Sky blue
            (0.75, 0.80, 0.95),  # Periwinkle
            (0.65, 0.78, 0.90),  # Steel blue
            (0.75, 0.90, 0.88),  # Seafoam
            # Earth tones
            (0.85, 0.75, 0.65),  # Warm brown
            (0.80, 0.78, 0.70),  # Taupe
            (0.88, 0.82, 0.72),  # Sandstone
            # Accent colors
            (0.90, 0.80, 0.88),  # Lavender
            (0.78, 0.88, 0.75),  # Sage green
            (0.95, 0.75, 0.70),  # Dusty rose/coral
        ]

        tint = self.rng.choice(tint_colors)

        # Apply tint to all materials on the object with STRONG effect
        def apply_to_obj(o):
            if hasattr(o, "data") and hasattr(o.data, "materials"):
                for mat in o.data.materials:
                    if mat and mat.use_nodes:
                        for node in mat.node_tree.nodes:
                            if node.type == "BSDF_PRINCIPLED":
                                base_color = node.inputs.get("Base Color")
                                if base_color:
                                    current = list(base_color.default_value)
                                    # Strong blend (70%) for visible color variety
                                    blend = 0.70
                                    current[0] = min(
                                        1.0, current[0] * (1 - blend) + tint[0] * blend
                                    )
                                    current[1] = min(
                                        1.0, current[1] * (1 - blend) + tint[1] * blend
                                    )
                                    current[2] = min(
                                        1.0, current[2] * (1 - blend) + tint[2] * blend
                                    )
                                    base_color.default_value = tuple(current)

        apply_to_obj(obj)
        # Also apply to children
        for child in obj.children:
            apply_to_obj(child)

    def _place_skyscraper(self, x: float, y: float) -> None:
        """Place a skyscraper at position."""
        if not self.categories["skyscrapers"]:
            return

        asset_path = self.rng.choice(self.categories["skyscrapers"])

        # Random rotation (90 degree increments)
        rotation = self.rng.choice([0, math.pi / 2, math.pi, -math.pi / 2])

        # Scale to fit block
        dims = self.library.get_dimensions(asset_path)
        max_dim = max(dims[0], dims[1])
        scale = (self.block_size * 0.9) / max_dim if max_dim > 0 else 1.0

        instance = self.library.create_instance(
            asset_path,
            location=(x, y, 0),
            rotation=rotation,
            scale=scale,
        )

        # Apply random color tint to skyscraper for variety
        self._apply_building_tint(instance)

        # Move to collection
        bpy.context.collection.objects.unlink(instance)
        self.collections["Skyscrapers"].objects.link(instance)

        self.stats["skyscrapers"] += 1

    def _place_block_buildings(
        self, block_x: float, block_y: float, min_buildings: int = 2, max_buildings: int = 4
    ) -> None:
        """Place buildings in a block with guaranteed minimum and slight rotation variance."""
        # Choose building assets
        available = self.categories["buildings"] + self.categories["low_detail"]
        if not available:
            return

        # Random number of buildings per block (with minimum)
        num_buildings = self.rng.randint(min_buildings, max_buildings)

        # Subdivide block into quadrants
        half = self.block_size / 2 - self.building_spacing
        positions = [
            (-half / 2, -half / 2),
            (half / 2, -half / 2),
            (-half / 2, half / 2),
            (half / 2, half / 2),
        ]

        self.rng.shuffle(positions)

        for i in range(num_buildings):
            asset_path = self.rng.choice(available)
            px, py = positions[i]

            # Random rotation with slight variance (90° increments + small random offset)
            base_rotation = self.rng.choice([0, math.pi / 2, math.pi, -math.pi / 2])
            # Reduced variance to keep buildings more aligned with streets
            rotation_variance = self.rng.uniform(-0.05, 0.05)  # ~3 degree variance (was ~8.5)
            rotation = base_rotation + rotation_variance

            # Scale to fit - INCREASED scale for larger buildings
            dims = self.library.get_dimensions(asset_path)
            max_dim = max(dims[0], dims[1])
            scale = (half * 0.95) / max_dim if max_dim > 0 else 1.0  # Increased from 0.85

            # Less random scale variation for more consistent block fill
            scale *= self.rng.uniform(0.85, 1.0)  # Increased minimum from 0.8

            instance = self.library.create_instance(
                asset_path,
                location=(block_x + px, block_y + py, 0),
                rotation=rotation,
                scale=scale,
            )

            # Apply random color tint to building for variety
            self._apply_building_tint(instance)

            # Move to collection
            bpy.context.collection.objects.unlink(instance)
            self.collections["Buildings"].objects.link(instance)

            self.stats["buildings"] += 1

    def _place_cars(self, grid_size: tuple[int, int], density: float) -> None:
        """Place cars strictly on road lanes, avoiding intersections and overlapping."""
        cell_size = self.block_size + self.road_width
        all_cars = self.categories["cars"] + self.categories["trucks"]

        if not all_cars:
            return

        # Calculate intersection positions to avoid
        intersections = set()
        for ix in range(grid_size[0] + 1):
            for iy in range(grid_size[1] + 1):
                intersections.add((ix * cell_size, iy * cell_size))

        def is_near_intersection(x: float, y: float, margin: float = 0.8) -> bool:
            for ix, iy in intersections:
                if abs(x - ix) < margin and abs(y - iy) < margin:
                    return True
            return False

        # Track placed car positions to avoid overlapping
        placed_cars: list[tuple[float, float]] = []
        min_car_spacing = 0.8  # Minimum distance between cars

        def is_too_close_to_other_cars(x: float, y: float) -> bool:
            for px, py in placed_cars:
                if abs(x - px) < min_car_spacing and abs(y - py) < min_car_spacing:
                    return True
            return False

        # Lane offsets - cars must be strictly within road width
        lane_offset_options = [-0.2, 0.2]  # Closer to center line

        # Place cars on horizontal roads
        for y in range(grid_size[1] + 1):
            road_y = y * cell_size
            num_cars = int(grid_size[0] * density * 10)  # Increased density

            for _ in range(num_cars):
                # Place car between intersections
                gx = self.rng.randint(0, grid_size[0] - 1)
                segment_start = gx * cell_size + self.road_width * 0.8
                segment_end = (gx + 1) * cell_size - self.road_width * 0.8

                if segment_end <= segment_start:
                    continue

                car_x = self.rng.uniform(segment_start, segment_end)
                lane_offset = self.rng.choice(lane_offset_options)
                car_y = road_y + lane_offset

                # Skip if near intersection or too close to other cars
                if is_near_intersection(car_x, road_y):
                    continue
                if is_too_close_to_other_cars(car_x, car_y):
                    continue

                # Choose car type
                if self.categories["cars"] and self.rng.random() < 0.85:
                    asset_path = self.rng.choice(self.categories["cars"])
                else:
                    asset_path = self.rng.choice(all_cars)

                # Direction based on lane (cars face direction of travel)
                # Cars on horizontal roads should face East (+X) or West (-X)
                # Add pi/2 offset because car models face +Y by default
                rotation = math.pi / 2 if lane_offset > 0 else -math.pi / 2

                dims = self.library.get_dimensions(asset_path)
                max_dim = max(dims[0], dims[1])
                scale = 0.45 / max_dim if max_dim > 0 else 0.45

                instance = self.library.create_instance(
                    asset_path,
                    location=(car_x, car_y, 0.01),
                    rotation=rotation,
                    scale=scale,
                )

                placed_cars.append((car_x, car_y))
                bpy.context.collection.objects.unlink(instance)
                self.collections["Cars"].objects.link(instance)
                self.stats["cars"] += 1

        # Place cars on vertical roads
        for x in range(grid_size[0] + 1):
            road_x = x * cell_size
            num_cars = int(grid_size[1] * density * 10)  # Increased density

            for _ in range(num_cars):
                # Place car between intersections
                gy = self.rng.randint(0, grid_size[1] - 1)
                segment_start = gy * cell_size + self.road_width * 0.8
                segment_end = (gy + 1) * cell_size - self.road_width * 0.8

                if segment_end <= segment_start:
                    continue

                car_y = self.rng.uniform(segment_start, segment_end)
                lane_offset = self.rng.choice(lane_offset_options)
                car_x = road_x + lane_offset

                if is_near_intersection(road_x, car_y):
                    continue
                if is_too_close_to_other_cars(car_x, car_y):
                    continue

                if self.categories["cars"] and self.rng.random() < 0.85:
                    asset_path = self.rng.choice(self.categories["cars"])
                else:
                    asset_path = self.rng.choice(all_cars)

                # Direction based on lane (cars face direction of travel)
                # Cars on vertical roads should face North (+Y) or South (-Y)
                # Add pi/2 offset because car models face +Y by default
                rotation = 0 if lane_offset > 0 else math.pi

                dims = self.library.get_dimensions(asset_path)
                max_dim = max(dims[0], dims[1])
                scale = 0.45 / max_dim if max_dim > 0 else 0.45

                instance = self.library.create_instance(
                    asset_path,
                    location=(car_x, car_y, 0.01),
                    rotation=rotation,
                    scale=scale,
                )

                placed_cars.append((car_x, car_y))
                bpy.context.collection.objects.unlink(instance)
                self.collections["Cars"].objects.link(instance)
                self.stats["cars"] += 1

        # Add parked cars along block edges (near sidewalks)
        for gx in range(grid_size[0]):
            for gy in range(grid_size[1]):
                if self.rng.random() > 0.6:  # 60% of blocks have parked cars
                    continue

                block_x = gx * cell_size + self.road_width / 2
                block_y = gy * cell_size + self.road_width / 2

                # Add 1-3 parked cars per block
                num_parked = self.rng.randint(1, 3)
                edges = [
                    # (x, y, rotation) - parked along block edges
                    # Bottom edge (facing East, parallel to road) - car models face +Y, so rotate pi/2
                    (
                        block_x + self.rng.uniform(0.5, self.block_size - 0.5),
                        block_y + 0.15,
                        math.pi / 2,
                    ),
                    # Top edge (facing West, parallel to road)
                    (
                        block_x + self.rng.uniform(0.5, self.block_size - 0.5),
                        block_y + self.block_size - 0.15,
                        -math.pi / 2,
                    ),
                    # Left edge (facing North, parallel to road)
                    (
                        block_x + 0.15,
                        block_y + self.rng.uniform(0.5, self.block_size - 0.5),
                        0,
                    ),
                    # Right edge (facing South, parallel to road)
                    (
                        block_x + self.block_size - 0.15,
                        block_y + self.rng.uniform(0.5, self.block_size - 0.5),
                        math.pi,
                    ),
                ]
                self.rng.shuffle(edges)

                for i in range(min(num_parked, len(edges))):
                    px, py, rot = edges[i]

                    if is_too_close_to_other_cars(px, py):
                        continue

                    asset_path = self.rng.choice(
                        self.categories["cars"] if self.categories["cars"] else all_cars
                    )
                    dims = self.library.get_dimensions(asset_path)
                    max_dim = max(dims[0], dims[1])
                    scale = 0.4 / max_dim if max_dim > 0 else 0.4

                    instance = self.library.create_instance(
                        asset_path,
                        location=(px, py, 0.01),
                        rotation=rot,
                        scale=scale,
                    )

                    placed_cars.append((px, py))
                    bpy.context.collection.objects.unlink(instance)
                    self.collections["Cars"].objects.link(instance)
                    self.stats["cars"] += 1

    def _place_trees(self, grid_size: tuple[int, int], density: float) -> None:
        """Place trees along streets and in blocks, avoiding roads. Triple density for lush look."""
        cell_size = self.block_size + self.road_width
        trees = self.categories["trees"]  # Only temperate trees (no palms)
        bushes = self.categories["bushes"]

        if not trees:
            return

        # Define road zones to avoid - trees should NEVER be on roads
        # Increased buffer to keep trees well away from road surface
        road_buffer = 0.8  # Increased from 0.6 for safer margin

        def is_on_road(x: float, y: float) -> bool:
            """Check if position is on a road or too close to road surface."""
            # Check horizontal roads
            for ry in range(grid_size[1] + 1):
                road_y = ry * cell_size
                if abs(y - road_y) < road_buffer:
                    return True
            # Check vertical roads
            for rx in range(grid_size[0] + 1):
                road_x = rx * cell_size
                if abs(x - road_x) < road_buffer:
                    return True
            return False

        def is_in_block(x: float, y: float) -> bool:
            """Check if position is inside a city block (green area)."""
            for gx in range(grid_size[0]):
                for gy in range(grid_size[1]):
                    block_min_x = gx * cell_size + self.road_width / 2 + 0.2
                    block_max_x = (gx + 1) * cell_size - self.road_width / 2 - 0.2
                    block_min_y = gy * cell_size + self.road_width / 2 + 0.2
                    block_max_y = (gy + 1) * cell_size - self.road_width / 2 - 0.2
                    if block_min_x <= x <= block_max_x and block_min_y <= y <= block_max_y:
                        return True
            return False

        # TRIPLED tree density - tighter spacing
        tree_spacing = 0.5  # Reduced from 0.7 for even more trees

        for gx in range(grid_size[0]):
            for gy in range(grid_size[1]):
                block_x = gx * cell_size + self.road_width / 2
                block_y = gy * cell_size + self.road_width / 2

                # Place trees around the edges of blocks (near sidewalks but inside block)
                # Increased offset to keep trees away from sidewalk edges
                edge_offset = 0.6  # Increased from 0.4 to keep trees inside blocks

                # Bottom edge trees - higher probability
                x = block_x + edge_offset
                while x < block_x + self.block_size - edge_offset:
                    if self.rng.random() < density * 0.9:  # Increased from 0.7
                        tree_x = x + self.rng.uniform(-0.08, 0.08)
                        tree_y = block_y + edge_offset
                        if not is_on_road(tree_x, tree_y):
                            self._place_single_tree(trees, tree_x, tree_y)
                    x += tree_spacing

                # Top edge trees
                x = block_x + edge_offset
                while x < block_x + self.block_size - edge_offset:
                    if self.rng.random() < density * 0.9:
                        tree_x = x + self.rng.uniform(-0.08, 0.08)
                        tree_y = block_y + self.block_size - edge_offset
                        if not is_on_road(tree_x, tree_y):
                            self._place_single_tree(trees, tree_x, tree_y)
                    x += tree_spacing

                # Left edge trees
                y = block_y + edge_offset + tree_spacing
                while y < block_y + self.block_size - edge_offset - tree_spacing:
                    if self.rng.random() < density * 0.9:
                        tree_x = block_x + edge_offset
                        tree_y = y + self.rng.uniform(-0.08, 0.08)
                        if not is_on_road(tree_x, tree_y):
                            self._place_single_tree(trees, tree_x, tree_y)
                    y += tree_spacing

                # Right edge trees
                y = block_y + edge_offset + tree_spacing
                while y < block_y + self.block_size - edge_offset - tree_spacing:
                    if self.rng.random() < density * 0.9:
                        tree_x = block_x + self.block_size - edge_offset
                        tree_y = y + self.rng.uniform(-0.08, 0.08)
                        if not is_on_road(tree_x, tree_y):
                            self._place_single_tree(trees, tree_x, tree_y)
                    y += tree_spacing

                # SECOND ROW of trees slightly inward for denser coverage
                inner_offset = 0.9
                x = block_x + inner_offset
                while x < block_x + self.block_size - inner_offset:
                    if self.rng.random() < density * 0.6:
                        tree_x = x + self.rng.uniform(-0.1, 0.1)
                        tree_y = block_y + inner_offset
                        if not is_on_road(tree_x, tree_y) and is_in_block(tree_x, tree_y):
                            self._place_single_tree(trees, tree_x, tree_y, scale_factor=0.85)
                    if self.rng.random() < density * 0.6:
                        tree_x = x + self.rng.uniform(-0.1, 0.1)
                        tree_y = block_y + self.block_size - inner_offset
                        if not is_on_road(tree_x, tree_y) and is_in_block(tree_x, tree_y):
                            self._place_single_tree(trees, tree_x, tree_y, scale_factor=0.85)
                    x += tree_spacing * 1.3

                # Add MORE clustered trees in block interior (park-like areas)
                # Always add clusters per block for lush greenery
                num_clusters = self.rng.randint(2, 4) if self.rng.random() < density else 2
                for _ in range(num_clusters):
                    cluster_x = block_x + self.block_size / 2 + self.rng.uniform(-0.8, 0.8)
                    cluster_y = block_y + self.block_size / 2 + self.rng.uniform(-0.8, 0.8)
                    num_cluster = self.rng.randint(4, 8)  # More trees per cluster
                    for _ in range(num_cluster):
                        tx = cluster_x + self.rng.uniform(-0.5, 0.5)
                        ty = cluster_y + self.rng.uniform(-0.5, 0.5)
                        if not is_on_road(tx, ty) and is_in_block(tx, ty):
                            self._place_single_tree(trees, tx, ty, scale_factor=0.85)

        # Add MORE bushes within blocks
        for gx in range(grid_size[0]):
            for gy in range(grid_size[1]):
                block_x = gx * cell_size + self.road_width / 2
                block_y = gy * cell_size + self.road_width / 2

                if bushes:
                    num_bushes = self.rng.randint(4, 8)  # Increased from 2-4
                    for _ in range(num_bushes):
                        asset_path = self.rng.choice(bushes)
                        bx = block_x + self.rng.uniform(0.5, self.block_size - 0.5)
                        by = block_y + self.rng.uniform(0.5, self.block_size - 0.5)

                        if is_on_road(bx, by):
                            continue

                        dims = self.library.get_dimensions(asset_path)
                        max_dim = max(dims[0], dims[1])
                        scale = 0.5 / max_dim if max_dim > 0 else 0.5

                        instance = self.library.create_instance(
                            asset_path,
                            location=(bx, by, 0),
                            rotation=self.rng.uniform(0, 2 * math.pi),
                            scale=scale,
                        )
                        # Apply natural green tint to bush
                        self._apply_foliage_tint(instance)
                        bpy.context.collection.objects.unlink(instance)
                        self.collections["Trees"].objects.link(instance)

    def _apply_foliage_tint(self, obj: bpy.types.Object) -> None:
        """Apply natural green/autumn tints to tree and bush foliage - STRONG override."""
        # Natural foliage color palette - greens and autumn colors
        foliage_tints = [
            (0.25, 0.45, 0.18),  # Forest green (darker)
            (0.30, 0.50, 0.20),  # Grass green
            (0.22, 0.40, 0.15),  # Dark green
            (0.35, 0.55, 0.25),  # Light green
            (0.40, 0.48, 0.22),  # Yellow-green
            (0.45, 0.42, 0.20),  # Olive green
            (0.55, 0.42, 0.20),  # Autumn gold (rare)
            (0.60, 0.35, 0.18),  # Autumn orange (rare)
            (0.50, 0.30, 0.20),  # Autumn red-brown (rare)
        ]

        # Weighted selection - mostly greens, some autumn
        weights = [0.18, 0.20, 0.15, 0.18, 0.12, 0.10, 0.03, 0.02, 0.02]
        tint = self.rng.choices(foliage_tints, weights=weights, k=1)[0]

        def apply_to_obj(o):
            if hasattr(o, "data") and hasattr(o.data, "materials"):
                for mat in o.data.materials:
                    if mat and mat.use_nodes:
                        for node in mat.node_tree.nodes:
                            if node.type == "BSDF_PRINCIPLED":
                                base_color = node.inputs.get("Base Color")
                                if base_color:
                                    current = list(base_color.default_value)
                                    # Check if this looks like foliage (green/cyan component)
                                    # If G or B is the dominant color, it's likely foliage
                                    if current[1] > current[0] or current[2] > current[0]:
                                        # STRONG replacement - 95% tint for foliage
                                        blend = 0.95
                                        current[0] = current[0] * (1 - blend) + tint[0] * blend
                                        current[1] = current[1] * (1 - blend) + tint[1] * blend
                                        current[2] = current[2] * (1 - blend) + tint[2] * blend
                                        base_color.default_value = tuple(current)

        apply_to_obj(obj)
        for child in obj.children:
            apply_to_obj(child)

    def _place_single_tree(
        self, trees: list, x: float, y: float, scale_factor: float = 1.0
    ) -> None:
        """Place a single tree at the given position with natural color tint."""
        asset_path = self.rng.choice(trees)
        dims = self.library.get_dimensions(asset_path)
        max_dim = max(dims[0], dims[1], dims[2])
        # Increased scale for more visible trees (was 0.25-0.5)
        scale = self.rng.uniform(0.4, 0.8) * scale_factor / max_dim if max_dim > 0 else 0.5
        rotation = self.rng.uniform(0, 2 * math.pi)

        instance = self.library.create_instance(
            asset_path,
            location=(x, y, 0),
            rotation=rotation,
            scale=scale,
        )

        # Apply natural green/autumn tint to foliage
        self._apply_foliage_tint(instance)

        bpy.context.collection.objects.unlink(instance)
        self.collections["Trees"].objects.link(instance)
        self.stats["trees"] += 1

    def _place_traffic_lights(self, grid_size: tuple[int, int]) -> None:
        """Place traffic lights at ALL intersections with 4 corners each."""
        cell_size = self.block_size + self.road_width
        lights = self.categories["traffic_lights"]

        if not lights:
            return

        # Place at EVERY intersection including edges
        for x in range(grid_size[0] + 1):
            for y in range(grid_size[1] + 1):
                intersection_x = x * cell_size
                intersection_y = y * cell_size

                # Place traffic light at all 4 corners of each intersection
                corners = [
                    (intersection_x - 0.45, intersection_y - 0.45, 0),
                    (intersection_x + 0.45, intersection_y - 0.45, math.pi / 2),
                    (intersection_x + 0.45, intersection_y + 0.45, math.pi),
                    (intersection_x - 0.45, intersection_y + 0.45, -math.pi / 2),
                ]

                # Always place 4 traffic lights (one per corner)
                for cx, cy, rot in corners:
                    asset_path = self.rng.choice(lights)

                    dims = self.library.get_dimensions(asset_path)
                    max_dim = max(dims[0], dims[1])
                    scale = 0.4 / max_dim if max_dim > 0 else 0.4

                    instance = self.library.create_instance(
                        asset_path,
                        location=(cx, cy, 0),
                        rotation=rot,
                        scale=scale,
                    )

                    bpy.context.collection.objects.unlink(instance)
                    self.collections["TrafficLights"].objects.link(instance)
                    self.stats["traffic_lights"] += 1

    def _place_street_furniture(self, grid_size: tuple[int, int]) -> None:
        """Place benches, trash cans, and potted plants ON SIDEWALKS. Target 150+ items."""
        cell_size = self.block_size + self.road_width
        benches = self.categories["benches"]
        furniture = self.categories["street_furniture"]

        all_furniture = benches + furniture
        if not all_furniture:
            return

        # Sidewalk offset - furniture placed ON the sidewalk, not grass
        sidewalk_offset = 0.18  # Close to edge but on sidewalk

        # Place furniture along ALL blocks
        for gx in range(grid_size[0]):
            for gy in range(grid_size[1]):
                block_x = gx * cell_size + self.road_width / 2
                block_y = gy * cell_size + self.road_width / 2

                # Place 8-10 items per block on sidewalks (increased from 4-6)
                num_items = self.rng.randint(8, 10)

                # More positions for denser furniture coverage
                positions = [
                    # Left sidewalk - 4 positions
                    (block_x + sidewalk_offset, block_y + self.block_size * 0.15, math.pi / 2),
                    (block_x + sidewalk_offset, block_y + self.block_size * 0.38, math.pi / 2),
                    (block_x + sidewalk_offset, block_y + self.block_size * 0.62, math.pi / 2),
                    (block_x + sidewalk_offset, block_y + self.block_size * 0.85, math.pi / 2),
                    # Right sidewalk - 4 positions
                    (
                        block_x + self.block_size - sidewalk_offset,
                        block_y + self.block_size * 0.15,
                        -math.pi / 2,
                    ),
                    (
                        block_x + self.block_size - sidewalk_offset,
                        block_y + self.block_size * 0.38,
                        -math.pi / 2,
                    ),
                    (
                        block_x + self.block_size - sidewalk_offset,
                        block_y + self.block_size * 0.62,
                        -math.pi / 2,
                    ),
                    (
                        block_x + self.block_size - sidewalk_offset,
                        block_y + self.block_size * 0.85,
                        -math.pi / 2,
                    ),
                    # Bottom sidewalk - 4 positions
                    (block_x + self.block_size * 0.15, block_y + sidewalk_offset, 0),
                    (block_x + self.block_size * 0.38, block_y + sidewalk_offset, 0),
                    (block_x + self.block_size * 0.62, block_y + sidewalk_offset, 0),
                    (block_x + self.block_size * 0.85, block_y + sidewalk_offset, 0),
                    # Top sidewalk - 4 positions
                    (
                        block_x + self.block_size * 0.15,
                        block_y + self.block_size - sidewalk_offset,
                        math.pi,
                    ),
                    (
                        block_x + self.block_size * 0.38,
                        block_y + self.block_size - sidewalk_offset,
                        math.pi,
                    ),
                    (
                        block_x + self.block_size * 0.62,
                        block_y + self.block_size - sidewalk_offset,
                        math.pi,
                    ),
                    (
                        block_x + self.block_size * 0.85,
                        block_y + self.block_size - sidewalk_offset,
                        math.pi,
                    ),
                ]

                self.rng.shuffle(positions)

                for i in range(min(num_items, len(positions))):
                    # Mix of benches and other furniture
                    if benches and self.rng.random() < 0.4:
                        asset_path = self.rng.choice(benches)
                    else:
                        asset_path = self.rng.choice(all_furniture)

                    fx, fy, rot = positions[i]

                    dims = self.library.get_dimensions(asset_path)
                    max_dim = max(dims[0], dims[1])
                    scale = 0.25 / max_dim if max_dim > 0 else 0.25

                    instance = self.library.create_instance(
                        asset_path,
                        location=(fx, fy, 0.003),  # Slightly above sidewalk
                        rotation=rot,
                        scale=scale,
                    )

                    bpy.context.collection.objects.unlink(instance)
                    self.collections["StreetFurniture"].objects.link(instance)
                    self.stats["street_furniture"] += 1

    def _setup_lighting(self) -> None:
        """Setup scene lighting."""
        # Sun light
        sun_data = bpy.data.lights.new(name="Sun", type="SUN")
        sun_data.energy = 5.0
        sun_data.color = (1.0, 0.95, 0.9)

        sun = bpy.data.objects.new("Sun", sun_data)
        sun.rotation_euler = (0.8, 0.2, 0.5)
        bpy.context.collection.objects.link(sun)

        # World background
        world = bpy.context.scene.world
        if world is None:
            world = bpy.data.worlds.new("World")
            bpy.context.scene.world = world

        world.use_nodes = True
        bg = world.node_tree.nodes.get("Background")
        if bg:
            bg.inputs["Color"].default_value = (0.5, 0.7, 1.0, 1.0)
            bg.inputs["Strength"].default_value = 1.0

    def _setup_camera(self, grid_size: tuple[int, int]) -> None:
        """Setup camera to view the city."""
        total_size = max(grid_size) * (self.block_size + self.road_width)

        cam_data = bpy.data.cameras.new("Camera")
        cam_data.lens = 35

        camera = bpy.data.objects.new("Camera", cam_data)
        camera.location = (total_size * 0.8, -total_size * 0.3, total_size * 0.5)
        camera.rotation_euler = (1.1, 0, 0.8)

        bpy.context.collection.objects.link(camera)
        bpy.context.scene.camera = camera


def generate_asset_city(
    grid_size: tuple[int, int] = (10, 10),
    seed: Optional[int] = None,
    output_path: Optional[str] = None,
    **kwargs,
) -> None:
    """
    Quick function to generate an asset-based city.

    Args:
        grid_size: City grid dimensions
        seed: Random seed
        output_path: Path to save .blend file
        **kwargs: Additional arguments passed to generator.generate()
    """
    # Find assets directory
    script_dir = Path(__file__).parent.parent
    assets_dir = script_dir / "assets"

    if not assets_dir.exists():
        raise FileNotFoundError(f"Assets directory not found: {assets_dir}")

    generator = AssetCityGenerator(str(assets_dir), seed=seed)
    generator.generate(grid_size=grid_size, **kwargs)

    if output_path:
        bpy.ops.wm.save_as_mainfile(filepath=output_path)
        print(f"Saved to: {output_path}")


# CLI support
if __name__ == "__main__":
    import sys

    # Parse args after '--'
    try:
        idx = sys.argv.index("--")
        args = sys.argv[idx + 1 :]
    except ValueError:
        args = []

    # Defaults
    grid_x, grid_y = 8, 8
    output = "asset_city.blend"
    seed = None
    car_density = 0.3
    tree_density = 0.5
    no_cars = False
    no_trees = False
    no_traffic = False
    no_furniture = False

    # Simple arg parsing
    i = 0
    while i < len(args):
        if args[i] == "--size" and i + 2 < len(args):
            grid_x = int(args[i + 1])
            grid_y = int(args[i + 2])
            i += 3
        elif args[i] == "--output" and i + 1 < len(args):
            output = args[i + 1]
            i += 2
        elif args[i] == "--seed" and i + 1 < len(args):
            seed = int(args[i + 1])
            i += 2
        elif args[i] == "--car-density" and i + 1 < len(args):
            car_density = float(args[i + 1])
            i += 2
        elif args[i] == "--tree-density" and i + 1 < len(args):
            tree_density = float(args[i + 1])
            i += 2
        elif args[i] == "--no-cars":
            no_cars = True
            i += 1
        elif args[i] == "--no-trees":
            no_trees = True
            i += 1
        elif args[i] == "--no-traffic":
            no_traffic = True
            i += 1
        elif args[i] == "--no-furniture":
            no_furniture = True
            i += 1
        else:
            i += 1

    generate_asset_city(
        grid_size=(grid_x, grid_y),
        seed=seed,
        output_path=output,
        include_cars=not no_cars,
        include_trees=not no_trees,
        include_traffic_lights=not no_traffic,
        include_street_furniture=not no_furniture,
        car_density=car_density,
        tree_density=tree_density,
    )
