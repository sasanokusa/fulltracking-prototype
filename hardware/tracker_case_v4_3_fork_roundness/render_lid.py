"""Detailed V4.3 FORK INTERNAL render batches through Blender MCP; no geometry edits."""
from pathlib import Path
import bpy,json
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
ROOT=Path(__file__).resolve().parent
s=bpy.context.scene;c=s.camera
orig={o.name:(o.hide_render,o.hide_get(),o.location.copy(),o.rotation_euler.copy()) for o in s.objects}
light_orig={o.name:(o.data.energy,o.data.size) for o in s.objects if o.type=='LIGHT'}
vis_objects=[]
blue=bpy.data.materials.new('Moving spring illustration');blue.use_nodes=True
blue.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.035,.30,.48,1)
blue.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.4
for source,name in [('CHECK_LID_RIGID_BASE','VIS_RIGID'),('CHECK_LID_SPRING_LEFT','VIS_SPRING_LEFT'),('CHECK_LID_SPRING_RIGHT','VIS_SPRING_RIGHT')]:
 o=bpy.data.objects[source].copy();o.data=o.data.copy();s.collection.objects.link(o);o.name=name
 o.hide_set(False);o.hide_render=True;o.data.materials.clear()
 o.data.materials.append(blue if 'SPRING' in name else bpy.data.materials['PETG - warm white'])
 for face in o.data.polygons:face.material_index=0
 vis_objects.append(o)
# Remove overlapping root volumes to keep the illustration's colored boundary exact.
for spring in vis_objects[1:]:
 o=vis_objects[0];bpy.context.view_layer.objects.active=o
 m=o.modifiers.new('Illustration only root separation','BOOLEAN');m.operation='DIFFERENCE';m.solver='MANIFOLD';m.object=spring
 with bpy.context.temp_override(object=o,active_object=o,selected_objects=[o],selected_editable_objects=[o]):bpy.ops.object.modifier_apply(modifier=m.name)
world_old=s.world
world=bpy.data.worlds.new('Detail_light_world');world.use_nodes=True
world.node_tree.nodes['Background'].inputs['Color'].default_value=(.43,.47,.53,1)
world.node_tree.nodes['Background'].inputs['Strength'].default_value=.30;s.world=world
s.render.engine='CYCLES';s.cycles.samples=32;s.cycles.use_denoising=True
s.render.resolution_x=1800;s.render.resolution_y=1350;s.render.resolution_percentage=100
s.render.film_transparent=False;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
c.data.type='ORTHO'
shots=[
 ('01_assembled_v4_body','assembled',(88,-111,110),(21,17,10),85),
 ('02_lid_underside',['Case_lid_V4_3_FORK'],(77,-82,-133),(21,17,15),80),
 ('03_spring_detail',['VIS_RIGID','VIS_SPRING_LEFT','VIS_SPRING_RIGHT'],(68,8,-25),(40.8,17.5,17),32),
 ('04_test_coupon',['TEST_FORK_corner_lid'],(72,-18,-24),(46,-.9,17),20),
 ('06_body_corner',['Case_body_FORK'],(78,-36,42),(46,-.9,15),23),
 ('05_lid_top',['VIS_RIGID','VIS_SPRING_LEFT','VIS_SPRING_RIGHT'],(75,-100,138),(21,17,18),80),
]
try:
 for ident,vis,loc,tar,scale in shots:
  if ident not in globals().get('SHOT_IDS',[a[0] for a in shots]):continue
  for o in s.objects:
   if o.type!='MESH':continue
   show=o.name in ('Case_body_FORK','Case_lid_V4_3_FORK','REF_XIAO_LED') or o.name.startswith('FORK_REF_M2') if vis=='assembled' else o.name in vis
   o.hide_render=not show
   if show:o.hide_set(False)
  c.location=loc;target=Vector(tar)
  c.rotation_euler=(target-c.location).to_track_quat('-Z','Y').to_euler();c.data.ortho_scale=scale
  bpy.context.view_layer.update()
  if ident not in ('03_spring_detail','06_body_corner'):
   pp=[world_to_camera_view(s,c,o.matrix_world@v.co) for o in s.objects if o.type=='MESH' and not o.hide_render for v in o.data.vertices]
   c.data.ortho_scale*=max(max(abs(v.x-.5)/.43,abs(v.y-.5)/.43) for v in pp)
  scale=c.data.ortho_scale;q=c.rotation_euler.to_quaternion()
  right=q@Vector((1,0,0));up=q@Vector((0,1,0));near=q@Vector((0,0,1))
  for l,(x,y,z,e,size) in zip([o for o in s.objects if o.type=='LIGHT'],[(-.72,.9,1.12,16,.55),(.85,.05,.6,3,.85),(-.05,-.9,.5,4,.65)]):
   l.location=target+scale*(x*right+y*up+z*near);l.rotation_euler=(target-l.location).to_track_quat('-Z','Y').to_euler()
   l.data.energy=e*scale*scale;l.data.size=size*scale;l.hide_render=False
  s.render.filepath=str(ROOT/'preview'/f'{ident}.png');bpy.ops.render.render(write_still=True)
finally:
 for o in vis_objects:
  me=o.data;bpy.data.objects.remove(o,do_unlink=True);bpy.data.meshes.remove(me)
 bpy.data.materials.remove(blue)
 for n,(hidden,hidden_view,loc,rot) in orig.items():
  o=bpy.data.objects[n];o.hide_render=hidden;o.hide_set(hidden_view);o.location=loc;o.rotation_euler=rot
 for n,(power,size) in light_orig.items():bpy.data.objects[n].data.energy=power;bpy.data.objects[n].data.size=size
 s.world=world_old;bpy.data.worlds.remove(world)
print('Rendered: '+', '.join(globals().get('SHOT_IDS',[a[0] for a in shots])))
