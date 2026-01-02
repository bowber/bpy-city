"""
Generators package for bpy-city.
Contains asset-based city generation modules.
"""

from .city import AssetCityGenerator, AssetLibrary, generate_asset_city

# Alias for backwards compatibility
CityGenerator = AssetCityGenerator

__all__ = ["AssetCityGenerator", "AssetLibrary", "generate_asset_city", "CityGenerator"]
