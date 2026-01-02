"""
Lighting system for bpy-city.
Provides realistic time-of-day lighting presets.
"""

import bpy
import math
from typing import Optional
from enum import Enum, auto


class LightingPreset(Enum):
    """Predefined lighting presets."""

    # Time of day
    DAWN = auto()  # Early morning, soft pink/orange
    MORNING = auto()  # Mid-morning, warm light
    MIDDAY = auto()  # Harsh overhead sun
    AFTERNOON = auto()  # Warm afternoon
    GOLDEN_HOUR = auto()  # Golden hour before sunset
    DUSK = auto()  # Twilight, blue hour
    NIGHT = auto()  # Night with street lights

    # Weather conditions
    OVERCAST = auto()  # Cloudy, soft shadows
    RAINY = auto()  # Dark, wet look (monsoon season)

    # Special
    NEON_NIGHT = auto()  # Night with emphasis on neon signs


# Lighting preset configurations
LIGHTING_CONFIGS = {
    LightingPreset.DAWN: {
        "sun_energy": 2.0,
        "sun_color": (1.0, 0.85, 0.75),
        "sun_angle": (0.15, 0.0, 0.2),  # Low on horizon
        "sky_color": (0.9, 0.6, 0.5, 1.0),
        "sky_strength": 0.6,
        "ambient_color": (0.3, 0.25, 0.35),
        "fog_density": 0.02,
        "use_fog": True,
    },
    LightingPreset.MORNING: {
        "sun_energy": 4.0,
        "sun_color": (1.0, 0.95, 0.85),
        "sun_angle": (0.6, 0.1, 0.4),
        "sky_color": (0.6, 0.75, 0.95, 1.0),
        "sky_strength": 0.8,
        "ambient_color": (0.4, 0.4, 0.5),
        "fog_density": 0.005,
        "use_fog": False,
    },
    LightingPreset.MIDDAY: {
        "sun_energy": 6.0,
        "sun_color": (1.0, 1.0, 0.95),
        "sun_angle": (1.3, 0.0, 0.5),  # Nearly overhead
        "sky_color": (0.5, 0.7, 1.0, 1.0),
        "sky_strength": 1.0,
        "ambient_color": (0.5, 0.5, 0.55),
        "fog_density": 0.001,
        "use_fog": False,
    },
    LightingPreset.AFTERNOON: {
        "sun_energy": 5.0,
        "sun_color": (1.0, 0.95, 0.85),
        "sun_angle": (0.8, 0.2, -0.5),
        "sky_color": (0.55, 0.7, 0.95, 1.0),
        "sky_strength": 0.9,
        "ambient_color": (0.45, 0.45, 0.5),
        "fog_density": 0.002,
        "use_fog": False,
    },
    LightingPreset.GOLDEN_HOUR: {
        "sun_energy": 3.5,
        "sun_color": (1.0, 0.75, 0.45),
        "sun_angle": (0.2, 0.1, -0.7),  # Low sun
        "sky_color": (1.0, 0.7, 0.4, 1.0),
        "sky_strength": 0.7,
        "ambient_color": (0.5, 0.35, 0.25),
        "fog_density": 0.008,
        "use_fog": True,
    },
    LightingPreset.DUSK: {
        "sun_energy": 1.5,
        "sun_color": (1.0, 0.6, 0.4),
        "sun_angle": (0.05, 0.0, -0.8),  # Just below horizon
        "sky_color": (0.4, 0.3, 0.6, 1.0),  # Blue hour
        "sky_strength": 0.5,
        "ambient_color": (0.2, 0.2, 0.4),
        "fog_density": 0.01,
        "use_fog": True,
    },
    LightingPreset.NIGHT: {
        "sun_energy": 0.05,
        "sun_color": (0.6, 0.7, 1.0),  # Moonlight
        "sun_angle": (0.8, 0.0, 0.3),
        "sky_color": (0.02, 0.02, 0.05, 1.0),
        "sky_strength": 0.3,
        "ambient_color": (0.05, 0.05, 0.1),
        "fog_density": 0.005,
        "use_fog": True,
        "enable_street_lights": True,
    },
    LightingPreset.NEON_NIGHT: {
        "sun_energy": 0.02,
        "sun_color": (0.5, 0.6, 1.0),
        "sun_angle": (0.8, 0.0, 0.3),
        "sky_color": (0.01, 0.01, 0.03, 1.0),
        "sky_strength": 0.2,
        "ambient_color": (0.03, 0.03, 0.08),
        "fog_density": 0.015,
        "use_fog": True,
        "enable_street_lights": True,
        "boost_emission": 2.0,  # Boost neon sign emission
    },
    LightingPreset.OVERCAST: {
        "sun_energy": 2.5,
        "sun_color": (0.9, 0.9, 0.95),
        "sun_angle": (1.0, 0.0, 0.5),
        "sky_color": (0.6, 0.65, 0.7, 1.0),
        "sky_strength": 1.2,  # Higher ambient
        "ambient_color": (0.5, 0.5, 0.55),
        "fog_density": 0.01,
        "use_fog": True,
    },
    LightingPreset.RAINY: {
        "sun_energy": 1.0,
        "sun_color": (0.7, 0.75, 0.8),
        "sun_angle": (1.0, 0.0, 0.5),
        "sky_color": (0.35, 0.4, 0.45, 1.0),
        "sky_strength": 0.8,
        "ambient_color": (0.3, 0.32, 0.35),
        "fog_density": 0.03,
        "use_fog": True,
        "wet_look": True,
    },
}


class LightingSetup:
    """
    Comprehensive lighting system for the city.

    Usage:
        lighting = LightingSetup()
        lighting.apply_preset(LightingPreset.GOLDEN_HOUR)
    """

    def __init__(self):
        self.sun: Optional[bpy.types.Object] = None
        self.world: Optional[bpy.types.World] = None
        self.street_lights: list[bpy.types.Object] = []

    def apply_preset(self, preset: LightingPreset) -> None:
        """Apply a lighting preset to the scene."""
        config = LIGHTING_CONFIGS.get(preset)
        if config is None:
            print(f"Warning: Unknown preset {preset}, using MIDDAY")
            config = LIGHTING_CONFIGS[LightingPreset.MIDDAY]

        self._setup_sun(config)
        self._setup_world(config)

        if config.get("use_fog"):
            self._setup_fog(config)

        if config.get("enable_street_lights"):
            self._enable_street_lights()
        else:
            self._disable_street_lights()

        if config.get("boost_emission"):
            self._boost_emission_materials(config["boost_emission"])

        if config.get("wet_look"):
            self._apply_wet_look()

        print(f"Applied lighting preset: {preset.name}")

    def _setup_sun(self, config: dict) -> None:
        """Setup or update the sun light."""
        # Find existing sun or create new
        self.sun = None
        for obj in bpy.data.objects:
            if obj.type == "LIGHT" and obj.data.type == "SUN":
                self.sun = obj
                break

        if self.sun is None:
            sun_data = bpy.data.lights.new(name="Sun", type="SUN")
            self.sun = bpy.data.objects.new("Sun", sun_data)
            bpy.context.scene.collection.objects.link(self.sun)

        # Apply settings
        self.sun.data.energy = config["sun_energy"]
        self.sun.data.color = config["sun_color"]
        self.sun.rotation_euler = config["sun_angle"]

        # Soft shadows for more realism
        self.sun.data.angle = math.radians(0.5)  # Sun angular diameter

    def _setup_world(self, config: dict) -> None:
        """Setup world/sky background."""
        scene = bpy.context.scene

        if scene.world is None:
            scene.world = bpy.data.worlds.new("World")

        self.world = scene.world
        self.world.use_nodes = True

        nodes = self.world.node_tree.nodes
        links = self.world.node_tree.links

        # Clear existing nodes
        nodes.clear()

        # Create gradient sky
        sky_color = config["sky_color"]
        ambient_color = config.get("ambient_color", (0.3, 0.3, 0.4))

        # Background node
        bg = nodes.new("ShaderNodeBackground")
        bg.inputs["Color"].default_value = sky_color
        bg.inputs["Strength"].default_value = config["sky_strength"]
        bg.location = (0, 0)

        # Output node
        output = nodes.new("ShaderNodeOutputWorld")
        output.location = (300, 0)

        links.new(bg.outputs["Background"], output.inputs["Surface"])

    def _setup_fog(self, config: dict) -> None:
        """Setup volumetric fog effect."""
        scene = bpy.context.scene

        # Enable mist pass for compositing
        if hasattr(scene, "view_layers"):
            for vl in scene.view_layers:
                vl.use_pass_mist = True

        # Set mist settings
        if hasattr(scene.world, "mist_settings"):
            mist = scene.world.mist_settings
            mist.use_mist = True
            mist.intensity = 0.0
            mist.depth = 500.0
            mist.start = 50.0
            mist.falloff = "QUADRATIC"

    def _enable_street_lights(self) -> None:
        """Enable emission on street light materials."""
        for mat in bpy.data.materials:
            if "street_light" in mat.name.lower() or "lamp" in mat.name.lower():
                if mat.use_nodes:
                    for node in mat.node_tree.nodes:
                        if node.type == "EMISSION":
                            node.inputs["Strength"].default_value = 50.0

    def _disable_street_lights(self) -> None:
        """Reduce street light emission for daytime."""
        for mat in bpy.data.materials:
            if "street_light" in mat.name.lower() or "lamp" in mat.name.lower():
                if mat.use_nodes:
                    for node in mat.node_tree.nodes:
                        if node.type == "EMISSION":
                            node.inputs["Strength"].default_value = 0.0

    def _boost_emission_materials(self, factor: float) -> None:
        """Boost emission materials (neon signs, etc.)."""
        for mat in bpy.data.materials:
            if (
                "neon" in mat.name.lower()
                or "sign" in mat.name.lower()
                or "emission" in mat.name.lower()
            ):
                if mat.use_nodes:
                    for node in mat.node_tree.nodes:
                        if node.type == "EMISSION":
                            current = node.inputs["Strength"].default_value
                            node.inputs["Strength"].default_value = current * factor

    def _apply_wet_look(self) -> None:
        """Apply wet/reflective look to ground materials."""
        for mat in bpy.data.materials:
            if (
                "road" in mat.name.lower()
                or "ground" in mat.name.lower()
                or "sidewalk" in mat.name.lower()
            ):
                if mat.use_nodes:
                    # Find principled BSDF
                    for node in mat.node_tree.nodes:
                        if node.type == "BSDF_PRINCIPLED":
                            node.inputs["Roughness"].default_value = 0.1  # Very reflective
                            node.inputs["Specular IOR Level"].default_value = 0.8

    def set_time(self, hour: float) -> None:
        """
        Set lighting based on time of day (0-24 hours).

        Args:
            hour: Time in 24-hour format (e.g., 14.5 = 2:30 PM)
        """
        if hour < 5 or hour >= 21:
            preset = LightingPreset.NIGHT
        elif hour < 6:
            preset = LightingPreset.DAWN
        elif hour < 9:
            preset = LightingPreset.MORNING
        elif hour < 15:
            preset = LightingPreset.MIDDAY
        elif hour < 17:
            preset = LightingPreset.AFTERNOON
        elif hour < 19:
            preset = LightingPreset.GOLDEN_HOUR
        else:
            preset = LightingPreset.DUSK

        self.apply_preset(preset)

        # Fine-tune sun angle based on exact time
        if self.sun:
            # Calculate sun position (simplified)
            # Hour angle: sun moves 15 degrees per hour
            hour_offset = hour - 12  # Offset from noon

            # Adjust azimuth (east to west)
            azimuth = hour_offset * math.radians(15)

            # Altitude varies with time
            if 6 <= hour <= 18:
                # Day time: altitude peaks at noon
                noon_offset = abs(hour - 12)
                altitude = math.radians(90 - noon_offset * 7.5)  # Max 90 at noon
            else:
                # Night: sun below horizon
                altitude = math.radians(-10)

            self.sun.rotation_euler = (altitude, 0, azimuth)


def setup_lighting(preset_name: str = "midday") -> LightingSetup:
    """
    Quick setup function for lighting.

    Args:
        preset_name: Name of the preset (dawn, morning, midday, afternoon,
                     golden_hour, dusk, night, neon_night, overcast, rainy)

    Returns:
        LightingSetup instance
    """
    preset_map = {
        "dawn": LightingPreset.DAWN,
        "morning": LightingPreset.MORNING,
        "midday": LightingPreset.MIDDAY,
        "day": LightingPreset.MIDDAY,
        "afternoon": LightingPreset.AFTERNOON,
        "golden_hour": LightingPreset.GOLDEN_HOUR,
        "golden": LightingPreset.GOLDEN_HOUR,
        "dusk": LightingPreset.DUSK,
        "twilight": LightingPreset.DUSK,
        "night": LightingPreset.NIGHT,
        "neon_night": LightingPreset.NEON_NIGHT,
        "neon": LightingPreset.NEON_NIGHT,
        "overcast": LightingPreset.OVERCAST,
        "cloudy": LightingPreset.OVERCAST,
        "rainy": LightingPreset.RAINY,
        "rain": LightingPreset.RAINY,
    }

    preset = preset_map.get(preset_name.lower(), LightingPreset.MIDDAY)

    lighting = LightingSetup()
    lighting.apply_preset(preset)

    return lighting


def setup_lighting_by_time(hour: float) -> LightingSetup:
    """
    Setup lighting based on time of day.

    Args:
        hour: Time in 24-hour format (e.g., 14.5 = 2:30 PM)

    Returns:
        LightingSetup instance
    """
    lighting = LightingSetup()
    lighting.set_time(hour)
    return lighting
