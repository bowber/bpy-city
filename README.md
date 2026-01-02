# BPY-City

An asset-based city generator for Blender 5.0.

Generate cities using pre-made 3D assets (like Kenney's City Kit) with automatic placement of buildings, vehicles, trees, and street furniture.

## Features

- **Asset-based generation** - Uses pre-made GLB/glTF assets for high-quality visuals
- **Automatic city layout** - Grid-based placement with CBD skyscrapers in center
- **Multiple asset categories**:
  - Buildings (skyscrapers, low-rise, commercial)
  - Vehicles (cars, trucks, special vehicles)
  - Nature (trees, bushes, flowers)
  - Traffic lights and road props
  - Street furniture (benches, trash cans, planters)
- **Instancing** - Efficient memory usage through linked duplicates
- **CLI interface** - Generate cities without opening Blender GUI
- **Multiple export formats** - glTF (.glb/.gltf), FBX, OBJ, Blender (.blend)

## Requirements

- **Blender 5.0** or higher
- Python 3.11+ (bundled with Blender)
- **3D Assets** in `assets/` directory (GLB format)

### Supported Asset Packs

The generator is designed to work with asset packs like:
- [Kenney's City Kit Commercial](https://kenney.nl/assets/city-kit-commercial)
- [Kenney's Car Kit](https://kenney.nl/assets/car-kit)
- [Kenney's Nature Kit](https://kenney.nl/assets/nature-kit)
- [Kenney's Furniture Kit](https://kenney.nl/assets/furniture-kit)

Place assets in the `assets/` directory following this structure:
```
assets/
├── Models/GLB format/          # Buildings
├── cars/Models/GLB format/     # Vehicles
├── nature/Models/GLTF format/  # Trees & plants
├── roads/Models/GLB format/    # Traffic lights & signs
└── furniture/Models/GLTF format/ # Street furniture
```

### Development Dependencies (Optional)

```bash
pip install -r requirements.txt
```

## Installation

1. Clone or download this repository:
   ```bash
   git clone https://github.com/yourusername/bpy-city.git
   cd bpy-city
   ```

2. Add your 3D assets to the `assets/` directory

3. That's it!

## Usage

### Command Line (Recommended)

Generate cities without opening the Blender GUI:

```bash
# Basic city (8x8 blocks)
blender --background --python cli.py -- --output city.glb --stats

# Larger city with custom seed
blender --background --python cli.py -- --size 12 12 --seed 42 --output my_city.glb

# City without vehicles
blender --background --python cli.py -- --size 10 10 --no-cars --output city.glb

# High density city
blender --background --python cli.py -- --size 10 10 --car-density 0.8 --tree-density 0.8 --output dense_city.glb

# Render a preview image
blender --background --python cli.py -- --size 8 8 --output city.glb --render preview.png
```

### CLI Options

```
Usage: blender --background --python cli.py -- [options]

Options:
  --size, -s        Grid size in blocks (default: 8 8)
  --seed            Random seed for reproducible generation
  --output, -o      Output file path (default: city_output.glb)
  --no-cars         Skip car generation
  --no-trees        Skip tree generation
  --no-traffic      Skip traffic light generation
  --no-furniture    Skip street furniture generation
  --car-density     Car density 0.0-1.0 (default: 0.3)
  --tree-density    Tree density 0.0-1.0 (default: 0.5)
  --stats           Print generation statistics
  --render          Render an image after generation
  --render-size     Render resolution (default: 1920 1080)
```

### Python API

Use directly in Blender's Python console or scripts:

```python
import sys
sys.path.append("/path/to/bpy-city")

from generators.city import AssetCityGenerator

# Create generator
generator = AssetCityGenerator("/path/to/assets", seed=42)

# Generate city
generator.generate(
    grid_size=(10, 10),
    include_cars=True,
    include_trees=True,
    car_density=0.3,
    tree_density=0.5,
)

# Print stats
print(f"Buildings: {generator.stats['buildings']}")
print(f"Skyscrapers: {generator.stats['skyscrapers']}")
print(f"Cars: {generator.stats['cars']}")
print(f"Trees: {generator.stats['trees']}")
```

### Quick Function

```python
from generators.city import generate_asset_city

# One-liner city generation
generate_asset_city(
    grid_size=(8, 8),
    seed=42,
    output_path="my_city.blend",
)
```

## Project Structure

```
bpy-city/
├── cli.py                       # Command-line interface
├── main.py                      # Entry point for Blender GUI
├── requirements.txt             # Development dependencies
├── assets/                      # 3D asset files (GLB/glTF)
├── config/
│   └── city_config.py           # Configuration classes
├── generators/
│   ├── city.py                  # Asset-based city generator
│   └── layout/                  # Grid, zones, blocks, parcels
│       ├── grid.py
│       ├── zones.py
│       ├── blocks.py
│       └── parcels.py
├── utils/
│   ├── mesh_utils.py            # Mesh creation helpers
│   ├── lighting.py              # Lighting system
│   ├── lod.py                   # Level of detail system
│   ├── collections.py           # Blender collection utilities
│   ├── cleanup.py               # Scene cleanup utilities
│   ├── random_utils.py          # Random number utilities
│   └── blender5_compat.py       # Blender 5.0 compatibility layer
├── tools/
│   └── render_previews.py       # Preview rendering utility
├── examples/                    # Example scripts
└── tests/
    └── test_all.py              # Test suite
```

## How It Works

1. **Asset Scanning** - The generator scans the `assets/` directory for GLB files and categorizes them (buildings, cars, trees, etc.)

2. **Grid Generation** - Creates a grid of city blocks with roads between them

3. **Building Placement** - Places buildings on each block:
   - Skyscrapers in the center (CBD area)
   - Regular buildings elsewhere (1-4 per block)
   
4. **Vehicle Placement** - Distributes cars along roads based on density setting

5. **Tree Placement** - Places trees around block edges (sidewalk areas)

6. **Traffic & Furniture** - Places traffic lights at intersections and furniture along sidewalks

7. **Lighting & Camera** - Sets up sun light and positions camera for overview

## Output Formats

| Format | Extension | Notes |
|--------|-----------|-------|
| glTF Binary | `.glb` | Recommended, includes materials |
| glTF | `.gltf` | Separate files for textures |
| FBX | `.fbx` | Good for game engines |
| OBJ | `.obj` | Universal, no materials |
| Blender | `.blend` | Native, editable |

## Performance Tips

1. **Start small** - Use 8x8 grid first to verify assets load correctly
2. **Instancing** - Assets are automatically instanced for memory efficiency
3. **Lower density** - Use `--car-density 0.1` for faster generation
4. **Disable features** - Use `--no-cars --no-trees` for buildings only

## License

MIT License - See LICENSE file for details.

## Contributing

Contributions welcome! Please follow these guidelines:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Format code with `black` and lint with `ruff`
4. Add tests for new functionality
5. Commit your changes (`git commit -m 'Add amazing feature'`)
6. Push to the branch (`git push origin feature/amazing-feature`)
7. Open a Pull Request

## Acknowledgments

- Built for Blender 5.0 with Python 3.11+
- Designed to work with [Kenney's](https://kenney.nl/) excellent asset packs
