"""Render three views through Blender MCP; restore the saved assembly afterward."""
import bpy
from pathlib import Path
from mathutils import Vector
root=Path(__file__).resolve().parent
scene=bpy.context.scene
scene.render.engine='CYCLES';scene.cycles.samples=32
scene.cycles.use_denoising=True
scene.render.resolution_x=1400;scene.render.resolution_y=1100
scene.render.image_settings.file_format='PNG'
cam=scene.camera
orig={o.name:(o.location.copy(),o.hide_render) for o in scene.objects}
camloc=cam.location.copy();camrot=cam.rotation_euler.copy();scale=cam.data.ortho_scale
def render(name):
    scene.render.filepath=str(root/'preview'/name)
    bpy.ops.render.render(write_still=True)
try:
    render('case_assembled.png')
    bpy.data.objects['Case_lid'].hide_render=True
    for o in scene.objects:
        if o.name.startswith('REF_M2'):o.hide_render=True
    cam.location=(78,-92,155)
    cam.rotation_euler=(Vector((23.5,15,9))-cam.location).to_track_quat('-Z','Y').to_euler()
    render('case_open.png')
    bpy.data.objects['Case_lid'].hide_render=False
    for o in scene.objects:
        if o.name=='Case_lid':o.location.z+=62
        elif o.name=='IMU_support_spacer':o.location.z+=30
        elif o.name=='Insulating_deck':o.location.z+=14
        elif o.name.startswith('REF_Battery'):o.location.z+=5
        elif o.name.startswith(('REF_Switch',)):pass
        elif o.name.startswith('REF_') and not o.name.startswith('REF_M2'):o.location.z+=30
    cam.location=(125,-190,145)
    cam.rotation_euler=(Vector((23.5,15,42))-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale=143
    render('case_exploded.png')
finally:
    for n,(loc,hidden) in orig.items():
        o=bpy.data.objects.get(n)
        if o:o.location=loc;o.hide_render=hidden
    cam.location=camloc;cam.rotation_euler=camrot;cam.data.ortho_scale=scale
print('Rendered assembly, open case and exploded views.')
