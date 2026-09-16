"""Camera-only V4 detail renders. Execute bounded SHOT_IDS batches via Blender MCP.

Original .blend and all physical geometry remain unchanged. Lights and visibility
are restored after each batch; electronic parts are simplified placement models.
"""
from pathlib import Path
import bpy, json
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'preview' / 'details'
OUT.mkdir(parents=True, exist_ok=True)

# id, subject, visible geometry, camera, target, horizontal orthographic span
SHOTS = [
    ('01_body_inside', '本体：内側全体', ['Case_body'], (81,-91,144), (21.2,17,6.5), 79),
    ('02_body_bottom', '本体：底面・ナット受け・バンド穴', ['Case_body'], (76,-76,-136), (21.2,17,6), 79),
    ('03_body_switch', '本体：スイッチ受け', ['Case_body'], (29,4,44), (6.3,34.1,10), 22),
    ('04_body_deck_latch', '本体：仕切り板の留め爪', ['Case_body'], (30,-10,31), (-.1,10.75,5.8), 16),
    ('05_body_screw_socket', '本体：ネジ穴の補強・ふた位置決め受け', ['Case_body'], (73,-37,44), (45,-.7,13), 17),
    ('06_deck_overview', '仕切り板：全体', ['Insulating_deck'], (69,-78,115), (21.2,17,8.3), 61),
    ('07_deck_rear_clips', '仕切り板：基板を固定する後ろ爪', ['Insulating_deck'], (41,13,38), (31.7,28.8,9.4), 21),
    ('08_deck_front_lips', '仕切り板：前側の差し込み・基板ガイド', ['Insulating_deck'], (51,20,27), (34.5,1.5,9.5), 20),
    ('09_deck_with_pcb', '仕切り板：基板を載せた状態（参考）', 'populated', (76,83,100), (22,17,9), 63),
    ('10_lid_underside', 'ふた：裏面全体', ['Case_lid'], (73,-80,-126), (21.2,17,14), 77),
    ('11_lid_snap', 'ふた：本体に軽く留まる側面の爪', ['Case_lid'], (24,1,-16), (0,23,13), 19),
    ('12_lid_locator', 'ふた：ネジ穴の位置決め・差し込み先端', ['Case_lid'], (69,-29,-17), (45,-.9,16.5), 17),
    ('13_lid_top', 'ふた：表面・LED窓・ネジ頭のくぼみ', ['Case_lid'], (76,-86,135), (21.2,17,17.5), 77),
    ('14_deck_body_fit', '本体＋仕切り板：固定状態', ['Case_body','Insulating_deck'], (75,-95,159), (21.2,17,7), 79),
]

s = bpy.context.scene
cam = s.camera
if cam is None:
    raise RuntimeError('Saved V4 scene has no camera')
orig = {o.name: (o.hide_render, o.location.copy(), o.rotation_euler.copy()) for o in s.objects}
light_state = {o.name:(o.data.energy,o.data.size) for o in s.objects if o.type=='LIGHT'}
camera_state = (cam.data.type, cam.data.ortho_scale)
render_state = (s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage,
                s.render.filepath,s.render.film_transparent,s.render.image_settings.color_mode)
world_orig = s.world
world = bpy.data.worlds.new('Detail_render_world_temporary')
world.use_nodes = True
world.node_tree.nodes['Background'].inputs['Color'].default_value = (.43,.47,.53,1)
world.node_tree.nodes['Background'].inputs['Strength'].default_value = .30
s.world = world
s.render.engine = 'CYCLES'
s.cycles.samples = 32
s.cycles.use_denoising = True
s.render.resolution_x = 1800
s.render.resolution_y = 1350
s.render.resolution_percentage = 100
s.render.film_transparent = False
s.render.image_settings.file_format = 'PNG'
s.render.image_settings.color_mode = 'RGB'
cam.data.type = 'ORTHO'

def configure_lights(target, span):
    """Move existing softboxes with camera, including underside views."""
    q = cam.rotation_euler.to_quaternion()
    right = q @ Vector((1,0,0))
    up = q @ Vector((0,1,0))
    toward_camera = q @ Vector((0,0,1))
    rigs = [(-.72,.90,1.12,16,.55),(.85,.05,.60,3,.85),(-.05,-.9,.5,4,.65)]
    lights = [o for o in s.objects if o.type=='LIGHT']
    for i, light in enumerate(lights):
        if i >= len(rigs):
            light.hide_render = True
            continue
        x,y,z,power,size = rigs[i]
        light.hide_render = False
        light.location = target + (right*x + up*y + toward_camera*z)*span
        light.rotation_euler = (target-light.location).to_track_quat('-Z','Y').to_euler()
        light.data.energy = power * span * span
        light.data.size = size * span

done = []
try:
    for ident,title,visible,location,target,span in SHOTS:
        if ident not in globals().get('SHOT_IDS',[row[0] for row in SHOTS]):
            continue
        for o in s.objects:
            if o.type != 'MESH':
                continue
            if visible == 'populated':
                show = o.name == 'Insulating_deck' or (
                    o.name.startswith('REF_') and not o.name.startswith(
                        ('REF_Battery','REF_Switch','REF_M2','REF_Wire_solder')))
            else:
                show = o.name in visible
            o.hide_render = not show
        cam.location = location
        target = Vector(target)
        cam.rotation_euler = (target-cam.location).to_track_quat('-Z','Y').to_euler()
        cam.data.ortho_scale = span
        bpy.context.view_layer.update()
        if ident[:2] in ('01','02','06','09','10','13','14'):
            projected = [world_to_camera_view(s,cam,o.matrix_world @ v.co)
                         for o in s.objects if o.type=='MESH' and not o.hide_render
                         for v in o.data.vertices]
            ratio = max(max(abs(v.x-.5)/.43,abs(v.y-.5)/.43) for v in projected)
            cam.data.ortho_scale *= ratio
            span = cam.data.ortho_scale
        configure_lights(target,span)
        s.render.filepath = str(OUT / (ident+'.png'))
        bpy.ops.render.render(write_still=True)
        done.append(ident)
finally:
    for name,(hidden,location,rotation) in orig.items():
        o = bpy.data.objects.get(name)
        if o:
            o.hide_render=hidden
            o.location=location
            o.rotation_euler=rotation
    for name,(energy,size) in light_state.items():
        bpy.data.objects[name].data.energy=energy
        bpy.data.objects[name].data.size=size
    cam.data.type,cam.data.ortho_scale=camera_state
    (s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage,
     s.render.filepath,s.render.film_transparent,s.render.image_settings.color_mode)=render_state
    s.world=world_orig
    bpy.data.worlds.remove(world)

(OUT/'views.json').write_text(json.dumps([
    {'id':i,'title':t,'file':i+'.png','camera':c,'target':a,'span_mm':p}
    for i,t,v,c,a,p in SHOTS],ensure_ascii=False,indent=2)+'\n')
print('DETAIL_RENDERS_COMPLETE: '+', '.join(done))
