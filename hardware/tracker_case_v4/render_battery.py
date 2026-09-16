"""MCP render of the battery pocket, with upper parts temporarily hidden."""
import bpy
from pathlib import Path
from mathutils import Vector
root=Path(__file__).resolve().parent
s=bpy.context.scene;c=s.camera
old={o.name:o.hide_render for o in s.objects}
pos=c.location.copy();rot=c.rotation_euler.copy();scale=c.data.ortho_scale
try:
    for o in s.objects:
        if o.type=='MESH':
            o.hide_render=not (o.name=='Case_body' or o.name.startswith(('REF_Battery','REF_Switch')))
    c.location=(66,-88,169)
    c.rotation_euler=(Vector((21.5,15,6))-c.location).to_track_quat('-Z','Y').to_euler()
    c.data.ortho_scale=76
    s.render.filepath=str(root/'preview/case_battery_layer.png')
    bpy.ops.render.render(write_still=True)
finally:
    for name,hidden in old.items():bpy.data.objects[name].hide_render=hidden
    c.location=pos;c.rotation_euler=rot;c.data.ortho_scale=scale
print('Battery pocket rendered.')
