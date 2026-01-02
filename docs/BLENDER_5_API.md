# Blender 5.0 Python API Compatibility Guide

This document outlines the key API changes in Blender 5.0 (released November 2025) that affect this project, and how we handle them.

## Breaking Changes and Mitigations

### 1. bpy.props Storage Changes

**Change**: Properties defined by `bpy.props` are no longer accessible via dict-like syntax.

```python
# OLD (Blender 4.x) - NO LONGER WORKS
value = obj['my_property']
obj['my_property'] = new_value

# NEW (Blender 5.0)
value = obj.my_property
obj.my_property = new_value

# For resetting properties
obj.property_unset('my_property')
```

**New Callbacks**: `get_transform` and `set_transform` for value transformation while using default storage.

```python
# New in 5.0: Transform callbacks
from bpy.props import FloatProperty

def transform_get(self):
    return self * 2.0

def transform_set(self, value):
    return value / 2.0

my_prop: FloatProperty(
    get_transform=transform_get,
    set_transform=transform_set,
)
```

### 2. GPU/BGL API Removal

**Change**: The BGL (OpenGL wrapper) API is completely removed.

```python
# OLD - REMOVED
import bgl
bgl.glEnable(bgl.GL_BLEND)

# NEW - Use gpu module
import gpu
from gpu_extras.batch import batch_for_shader
```

**Image Binding**:
```python
# OLD - REMOVED
bindcode = image.bindcode

# NEW
texture = gpu.texture.from_image(image)
```

### 3. EEVEE Engine Identifier

**Change**: EEVEE's render engine identifier changed.

```python
# OLD (Blender 4.x)
bpy.context.scene.render.engine = 'BLENDER_EEVEE_NEXT'

# NEW (Blender 5.0)
bpy.context.scene.render.engine = 'BLENDER_EEVEE'
```

### 4. Compositor Node Tree

**Change**: `scene.node_tree` removed, `scene.use_nodes` deprecated.

```python
# OLD (Blender 4.x)
scene.use_nodes = True
tree = scene.node_tree

# NEW (Blender 5.0)
tree = bpy.data.node_groups.new("Compositing", "CompositorNodeTree")
scene.compositing_node_group = tree
```

### 5. Brush Property Renames

**Change**: Brush type enum properties renamed.

```python
# OLD
brush.sculpt_tool
brush.vertex_tool

# NEW
brush.sculpt_brush_type
brush.vertex_brush_type
```

### 6. Unified Paint Settings Location

**Change**: Moved from `tool_settings` to mode-specific `Paint` struct.

```python
# OLD
settings = scene.tool_settings.unified_paint_settings

# NEW
settings = scene.tool_settings.sculpt.unified_paint_settings
```

### 7. UV Selection Changes

**Change**: UV selection is now shared between all UV maps.

```python
# NEW attributes
mesh.attributes['.uv_select_vert']
mesh.attributes['.uv_select_edge']
mesh.attributes['.uv_select_face']

# OLD attributes REMOVED
uv_layer.vertex_selection
uv_layer.edge_selection
```

### 8. Boolean Solver Rename

**Change**: "FAST" boolean solver renamed to "FLOAT".

```python
# OLD
modifier.solver = 'FAST'

# NEW
modifier.solver = 'FLOAT'
```

### 9. Bundled Modules Now Private

The following modules can no longer be imported:
- `animsys_refactor`
- `bl_console_utils`
- `bl_i18n_utils`
- `bl_previews_utils`
- `bl_rna_utils`
- `bl_text_utils`
- `bl_ui_utils`
- `bpy_restrict_state`
- `console_python`
- `console_shell`
- `graphviz_export`
- `keyingsets_utils`
- `rna_info`
- `rna_manual_reference`
- `rna_xml`

### 10. Grease Pencil / Annotations Rename

**Change**: Annotation-related types renamed.

```python
# OLD -> NEW
GPencilStrokePoint -> AnnotationStrokePoint
GPencilStroke -> AnnotationStroke
GPencilFrame -> AnnotationFrame
GPencilLayer -> AnnotationLayer
GreasePencil -> Annotations (for annotation data)
```

### 11. Render Pass Renames

Render passes renamed for clarity:
- `DiffCol` -> `Diffuse Color`
- `IndexMA` -> `Material Index`
- `Z` -> `Depth`

### 12. VSE Scene Context

**Change**: VSE now uses workspace-specific scene.

```python
# NEW
sequencer_scene = context.workspace.sequencer_scene
# or
sequencer_scene = context.sequencer_scene
```

## Our Compatibility Layer

We provide a compatibility module at `utils/blender5_compat.py` that handles version detection and provides helper functions:

```python
from utils.blender5_compat import (
    get_render_engine,
    set_render_engine,
    get_eevee_identifier,
    create_compositor_tree,
    is_blender_5,
)

# Automatically uses correct API
set_render_engine(scene, 'EEVEE')
```

## Version Detection

```python
import bpy

version = bpy.app.version
is_5_or_later = version >= (5, 0, 0)

# Our helper
from utils.blender5_compat import BLENDER_VERSION, is_blender_5
```

## Resources

- [Official Blender 5.0 Release Notes](https://developer.blender.org/docs/release_notes/5.0/)
- [Python API Changes](https://developer.blender.org/docs/release_notes/5.0/python_api/)
- [Blender Python API Docs](https://docs.blender.org/api/5.0/)
