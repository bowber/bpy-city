# BPY-City

A test project for exploring Blender's Python API (bpy) capabilities.

This asset-based procedural city generator for Blender 5.0 serves as a sandbox for testing and demonstrating bpy functionality, including mesh manipulation, asset importing, instancing, and scene management.

Generate realistic cities using pre-made 3D assets with automatic placement of buildings, vehicles, trees, and street furniture.

## Quick Start

```bash
# Generate city
blender --background --python main.py

# Render preview images (16 different angles)
blender --background --python tools/render_previews.py -- city_preview.blend renders/

# Open in Blender GUI
blender city_preview.blend
```

## Output Files

- `city_preview.blend` - Generated city (Blender file)
- `renders/` - Preview images from multiple angles

## Features

- **Asset-based generation** - Uses pre-made GLB/glTF assets for high-quality visuals
- **Automatic city layout** - Grid-based placement with CBD skyscrapers in center
- **Multiple asset categories**:
  - Buildings (skyscrapers, low-rise, commercial)
  - Vehicles (cars, trucks, special vehicles)
  - Nature (trees, bushes, flowers)
  - Traffic lights and road props
  - Street furniture (benches, trash cans, planters)
- **16 camera angles** - Human perspectives including driver POV, pedestrian views, rooftop, park views
- **Instancing** - Efficient memory usage through linked duplicates

## Iterative Improvement Loop

The project supports an iterative workflow to continuously improve city quality:

```
1. Generate city     → blender --background --python main.py
2. Render previews   → blender --background --python tools/render_previews.py -- city_preview.blend renders/
3. Review images     → Check renders/ folder
4. Adjust parameters → Edit generators/city.py
5. Commit changes    → git commit
6. Repeat
```

### Key Parameters to Tune (in `generators/city.py`)

| Parameter | Location | Default | Description |
|-----------|----------|---------|-------------|
| Tree scale | `_place_trees()` | 0.8-1.2 | Size of trees |
| Tree spacing | `_place_trees()` | 0.8 | Distance between street trees |
| Car density multiplier | `_place_cars()` | 8 | Cars per road segment |
| Car scale | `_place_cars()` | 0.5 | Size of vehicles |
| Traffic light count | `_place_traffic_lights()` | 2-4 | Lights per intersection |
| Street furniture coverage | `_place_street_furniture()` | 60% | Blocks with benches/etc |

## Camera Angles (renders/)

### Overview Shots
- `city_overview.png` - High angle corner view
- `city_birds_eye.png` - Top-down view

### Human Perspectives
- `city_pedestrian_street.png` - Walking down the street
- `city_pedestrian_intersection.png` - Standing at intersection
- `city_park_bench.png` - Sitting on bench looking up
- `city_laying_in_park.png` - Laying in grass, wide angle

### Driver/Car Views
- `city_driver_pov.png` - First person from car interior
- `city_driver_left.png` - Looking left at intersection
- `city_third_person_car.png` - Behind car view

### Building Views
- `city_window_view_mid.png` - Mid-floor window looking out
- `city_skyscraper_window.png` - High floor looking down
- `city_rooftop_down.png` - Rooftop looking at street
- `city_rooftop_panorama.png` - Rooftop panoramic view

### Cinematic
- `city_dramatic_lookup.png` - Low angle at skyscrapers
- `city_street_corner.png` - Atmospheric corner shot
- `city_alley_walk.png` - Walking between buildings

## Requirements

- **Blender 5.0** or higher
- 3D Assets in `assets/` directory (included)

### Supported Asset Packs

Works with [Kenney's](https://kenney.nl/) asset packs:
- City Kit Commercial
- Car Kit  
- Nature Kit
- Furniture Kit

## Project Structure

```
bpy-city/
├── main.py                      # Generate city → city_preview.blend
├── city_preview.blend           # Generated city file
├── assets/                      # 3D asset files (GLB/glTF)
├── generators/
│   └── city.py                  # Main city generator
├── tools/
│   └── render_previews.py       # Multi-angle renderer
├── renders/                     # Output preview images
└── config/
    └── city_config.py           # Configuration classes
```

## Python API

```python
from generators.city import generate_asset_city

# Generate city with custom settings
generate_asset_city(
    grid_size=(8, 8),
    seed=42,
    output_path="my_city.blend",
)
```

Or use the class directly for more control:

```python
from generators.city import AssetCityGenerator

generator = AssetCityGenerator("assets/", seed=42)
generator.generate(
    grid_size=(10, 10),
    include_cars=True,
    include_trees=True,
    car_density=0.5,
    tree_density=0.7,
)
```

## License

MIT License - See LICENSE file.

## Acknowledgments

- Built for Blender 5.0
- Designed for [Kenney's](https://kenney.nl/) asset packs
