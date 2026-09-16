import bpy
from pathlib import Path
from mathutils import Vector
root=Path(__file__).resolve().parent;s=bpy.context.scene;c=s.camera
s.render.engine='CYCLES';s.cycles.samples=32;s.cycles.use_denoising=True
s.render.resolution_x=1400;s.render.resolution_y=1100;s.render.image_settings.file_format='PNG'
old={o.name:o.hide_render for o in s.objects};pos=c.location.copy();rot=c.rotation_euler.copy();scale=c.data.ortho_scale
try:
    for o in s.objects:
        if o.type=='MESH':o.hide_render=not (o.name=='Insulating_deck' or (o.name.startswith('REF_') and not o.name.startswith(('REF_Battery','REF_Switch','REF_M2'))))
    c.location=(76,83,100);c.rotation_euler=(Vector((22,17,9))-c.location).to_track_quat('-Z','Y').to_euler();c.data.ortho_scale=64
    s.render.filepath=str(root/'preview/pcb_retention_v4.png');bpy.ops.render.render(write_still=True)
    c.location=(42,51,43);c.rotation_euler=(Vector((31.7,28.5,9.6))-c.location).to_track_quat('-Z','Y').to_euler();c.data.ortho_scale=22
    s.render.filepath=str(root/'preview/pcb_rear_clips_v4.png');bpy.ops.render.render(write_still=True)
finally:
    for n,h in old.items():bpy.data.objects[n].hide_render=h
    c.location=pos;c.rotation_euler=rot;c.data.ortho_scale=scale
print('Rendered V4 populated PCB carrier and close-up of rear clips.')
