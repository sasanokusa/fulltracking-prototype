import bpy
from pathlib import Path
from mathutils import Vector
root=Path(__file__).resolve().parent
s=bpy.context.scene;c=s.camera
old={o.name:o.hide_render for o in s.objects}
pos=c.location.copy();rot=c.rotation_euler.copy();scale=c.data.ortho_scale
try:
    for o in s.objects:
        if o.type=='MESH':o.hide_render=o.name!='Insulating_deck'
    c.location=(70,-83,145);c.rotation_euler=(Vector((21,17,7))-c.location).to_track_quat('-Z','Y').to_euler();c.data.ortho_scale=62
    s.render.filepath=str(root/'preview/insulating_deck.png');bpy.ops.render.render(write_still=True)
    for o in s.objects:
        if o.type=='MESH':o.hide_render=o.name not in ['Case_body','Insulating_deck']
    c.location=(75,-95,159);c.rotation_euler=(Vector((21,17,7))-c.location).to_track_quat('-Z','Y').to_euler();c.data.ortho_scale=76
    s.render.filepath=str(root/'preview/deck_retention.png');bpy.ops.render.render(write_still=True)
    for o in s.objects:
        if o.type=='MESH':o.hide_render=o.name!='Case_lid'
    c.location=(74,-77,-90);c.rotation_euler=(Vector((21,17,14))-c.location).to_track_quat('-Z','Y').to_euler();c.data.ortho_scale=76
    s.render.filepath=str(root/'preview/lid_underside.png');bpy.ops.render.render(write_still=True)
finally:
    for n,h in old.items():bpy.data.objects[n].hide_render=h
    c.location=pos;c.rotation_euler=rot;c.data.ortho_scale=scale
print('Rendered deck, retention and lid underside.')
