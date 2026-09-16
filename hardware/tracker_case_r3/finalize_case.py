"""Save final scene and record the exact delivered STL set via MCP."""
import bpy,json
from pathlib import Path
root=Path(__file__).resolve().parent
s=bpy.context.scene
s['prototype_dimensions_mm']='Main 46 x 43 x 18.8; maximum including ears/switch 58 x 44.2 x 18.8'
s['manufacturing_fit']='Unbuilt prototype. See README; solder protrusion <= 1.2 mm.'
s['print_parts']='Case_body, Case_lid, Insulating_deck. REF objects are assembly envelopes.'
bpy.ops.wm.save_as_mainfile(filepath=str(root/'design/tracker_case_compact_r3.blend'))
record={'blender':bpy.app.version_string,'revision':'Compact R3','connection':'Blender MCP / local background adapter',
 'parts':[o.name for o in bpy.data.collections['01_PRINT_PARTS'].objects],
 'stl':[p.name for p in sorted((root/'stl').glob('*.stl'))]}
(root/'validation/build_complete.json').write_text(json.dumps(record,indent=2))
print(json.dumps(record))
