"""Build a millimetre-scale, printable tracker enclosure in Blender 5.2.

Send this file using blender_mcp_client.py code build_case.py.
All exported STL coordinates are millimetres, independent of UI unit scaling.
"""
import bpy, bmesh, math, json, struct, sys
from pathlib import Path
from mathutils import Vector, Quaternion

ROOT=Path(__file__).resolve().parent
P=json.loads((ROOT/'design/parameters.json').read_text())
M=json.loads((ROOT.parent/'tracker_bridge/design/layout_manifest.json').read_text())
for d in ['design','stl','preview','validation']: (ROOT/d).mkdir(exist_ok=True)
for o in list(bpy.context.scene.objects):bpy.data.objects.remove(o,do_unlink=True)
for c in list(bpy.data.collections):
    if c.name!='Collection':bpy.data.collections.remove(c)
scene=bpy.context.scene
for area in bpy.context.screen.areas if bpy.context.screen else []:
    if area.type=='CONSOLE':area.type='VIEW_3D'
scene.unit_settings.system='METRIC'; scene.unit_settings.scale_length=0.001
scene.unit_settings.length_unit='MILLIMETERS'
scene.render.engine='CYCLES'; scene.cycles.samples=48
scene.render.resolution_x=1500; scene.render.resolution_y=1100
scene.render.resolution_percentage=100
scene.world.color=(0.2,0.2,0.2)
parts=bpy.data.collections.new('01_PRINT_PARTS');scene.collection.children.link(parts)
refs=bpy.data.collections.new('02_REFERENCE_NOT_FOR_PRINT');scene.collection.children.link(refs)
coupons=bpy.data.collections.new('03_FIT_COUPONS');scene.collection.children.link(coupons)
rig=bpy.data.collections.new('04_RENDER');scene.collection.children.link(rig)

def move_col(o,c):
    for old in list(o.users_collection): old.objects.unlink(o)
    c.objects.link(o)
def mat(name,color,metal=0.0,rough=.5):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
    n=m.node_tree.nodes.get('Principled BSDF');n.inputs['Base Color'].default_value=(*color,1)
    n.inputs['Metallic'].default_value=metal;n.inputs['Roughness'].default_value=rough
    return m
case_mat=mat('PETG - warm white',(.73,.77,.73),0,.38)
deck_mat=mat('Insulating deck',(.33,.40,.40),0,.5)
pcb_mat=mat('PCB',(.02,.22,.14),0,.4)
xiao_mat=mat('Module PCB',(.04,.055,.06),0,.45)
imu_mat=mat('LSM6DSR PCB',(.025,.15,.34),0,.38)
metal_mat=mat('Metal',(.47,.50,.54),.72,.3)
gold_mat=mat('Pads',(.75,.45,.08),.7,.3)
batt_mat=mat('Battery pouch',(.65,.68,.71),.65,.38)
yellow_mat=mat('Battery tape',(.83,.49,.03),.0,.45)
led_mat=mat('LED window reference',(.05,.6,.23),0,.2)
dark_mat=mat('Switch actuator',(.015,.02,.023),0,.3)

def finish(o,name,material=None,col=None):
    o.name=name
    if material:o.data.materials.clear();o.data.materials.append(material)
    if col:move_col(o,col)
    return o
def prism(name,points,z0,z1):
    n=len(points);v=[(x,y,z) for z in (z0,z1) for x,y in points]
    faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]
    faces += [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    me=bpy.data.meshes.new(name);me.from_pydata(v,[],faces);me.update()
    o=bpy.data.objects.new(name,me);scene.collection.objects.link(o)
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(me);bm.free()
    return o
def rect(name,x0,x1,y0,y1,z0,z1):
    return prism(name,[(x0,y0),(x1,y0),(x1,y1),(x0,y1)],z0,z1)
def wedge_y(name,xz,y0,y1):
    o=prism(name,xz,y0,y1)
    for v in o.data.vertices:
        x,z,y=v.co.copy();v.co=(x,y,z)
    bm=bmesh.new();bm.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(o.data);bm.free()
    return o
def rr_points(x0,x1,y0,y1,r,steps=10):
    out=[]
    for cx,cy,start in [(x1-r,y1-r,0),(x0+r,y1-r,90),(x0+r,y0+r,180),(x1-r,y0+r,270)]:
        for j in range(steps+1):
            a=math.radians(start+j*90/steps);out.append((cx+r*math.cos(a),cy+r*math.sin(a)))
    return out
def rr(name,x0,x1,y0,y1,z0,z1,r=1.0):return prism(name,rr_points(x0,x1,y0,y1,r),z0,z1)
def cyl(name,x,y,z0,z1,r,n=48):
    return prism(name,[(x+r*math.cos(2*math.pi*i/n),y+r*math.sin(2*math.pi*i/n)) for i in range(n)],z0,z1)
def boolean(o,c,op='DIFFERENCE'):
    bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
    m=o.modifiers.new('CAD '+op,'BOOLEAN');m.operation=op;m.solver='EXACT';m.object=c
    bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.data.objects.remove(c,do_unlink=True)
    return o
def add(o,c):return boolean(o,c,'UNION')
def cut(o,c):return boolean(o,c,'DIFFERENCE')
def bevel(o,amount=.25,segments=2):
    bpy.context.view_layer.objects.active=o
    m=o.modifiers.new('Edge comfort','BEVEL');m.width=amount;m.segments=segments
    m.limit_method='ANGLE';m.angle_limit=.6
    bpy.ops.object.modifier_apply(modifier=m.name)
def ref_box(name,bounds,material):return finish(rect(name,*bounds),name,material,refs)
def offset_poly(points,d):
    # Constant outward offset of the known simple chamfered L outline.
    lines=[]
    for a,b in zip(points,points[1:]+points[:1]):
        dx,dy=b[0]-a[0],b[1]-a[1];length=math.hypot(dx,dy)
        nx,ny=dy/length,-dx/length;lines.append(((a[0]+nx*d,a[1]+ny*d),(dx,dy)))
    out=[]
    for i in range(len(lines)):
        a,u=lines[i-1];b,v=lines[i];cross=u[0]*v[1]-u[1]*v[0]
        t=((b[0]-a[0])*v[1]-(b[1]-a[1])*v[0])/cross
        out.append((a[0]+t*u[0],a[1]+t*u[1]))
    return out

bosses=[(-2.6,-4.6),(49.6,-4.6),(-2.6,34.6),(49.6,34.6)]
supports=[(.65,6.8,.9,4.0),(.65,15.0,.9,4.0),(39.35,5.0,.9,4.0),(39.35,21.3,.9,4.0),(29.0,28.4,6.0,.8)]
deck_press=[(-2,8),(-2,24),(48.5,6),(48.5,28)]

# Body: open tray, supported at z=0 for printing.
body=rr('Case_body',-6,53,-8,38,0,20.6,3)
cut(body,rr('Cavity',-4,51,-6,36,1.8,21.5,1.2))
for side,x0,x1 in [('L',-13,-4.5),('R',51.5,60)]:
    wing=rr('Strap_wing_'+side,x0,x1,.0,30.0,0,3.6,2.5)
    sx0,sx1=(x0+2.0,x0+5.5) if side=='L' else (x1-5.5,x1-2.0)
    cut(wing,rr('Strap_slot',sx0,sx1,1.75,28.25,-1,4.6,.8))
    add(body,wing)
for x,y in bosses:add(body,cyl('Screw_boss',x,y,1.7,18.3,3.2))
rim=rr('Battery_retainer',18.3,46.7,-5.2,34.2,1.7,5.2,1.2)
cut(rim,rr('Battery_pocket',19.5,45.5,-4,33,1.6,5.3,.65));add(body,rim)
cut(body,rect('Battery_lead_exit',19.0,26.0,-5.9,-2.0,1.8,6.0))
for x,y in deck_press:
    x0,x1=(-4.1,-.7) if x<0 else (47.2,51.1)
    add(body,rect('Deck_shelf',x0,x1,y-2.1,y+2.1,1.7,7.1))
# Switch loads go into the body walls, not its wires or the PCB.
add(body,rect('Switch_floor',45.1,51.1,10.25,21.75,13.5,14.7))
add(body,wedge_y('Switch_45deg_gusset',[(45.1,13.5),(51.1,7.5),(51.1,13.6)],10.25,21.75))
for y0,y1 in [(10.25,11.45),(20.55,21.75)]:
    add(body,rect('Switch_stop',45.1,51.1,y0,y1,14.6,18.8))
for y0,y1 in [(11.35,12.2),(19.8,20.65)]:
    add(body,rect('Switch_rear_stop',45.7,46.9,y0,y1,14.6,18.7))
cut(body,rr('USB_opening',4,18,-9,-1.0,14.7,23,.6))
cut(body,rect('Switch_actuator_slot',49.5,54,13.5,18.5,15.65,17.85))
for x,y in bosses:
    cut(body,cyl('Screw_clearance',x,y,-1,23,1.25))
    cut(body,cyl('Nut_socket_AF4.4',x,y,-.2,2.0,4.4/math.sqrt(3),6))
    cut(body,cyl('Screw_head_wall_relief',x,y,20.35,23,2.2))
finish(body,'Case_body',case_mat,parts)

# Separate insulating deck: prevents bridging a full battery-sized ceiling.
deck=rr('Insulating_deck',-3.65,50.65,-5.65,35.65,7.1,8.5,1.5)
for x,y in bosses:cut(deck,cyl('Boss_relief',x,y,6.8,8.8,3.55))
cut(deck,rr('Lead_notch',19.0,24.0,-6.0,-1.8,6.8,8.8,.5))
cut(deck,rect('Switch_gusset_relief',49.75,51.3,9.9,22.1,6.8,8.8))
for x,y,w,h in supports:add(deck,rect('PCB_support',x-w/2,x+w/2,y-h/2,y+h/2,8.4,11.3))
for y0,y1 in [(3,10),(12,17)]:add(deck,rect('PCB_left_guide',-1.15,-.35,y0,y1,8.4,13.0))
for y0,y1 in [(2,7),(19,24)]:add(deck,rect('PCB_right_guide',40.35,41.15,y0,y1,8.4,13.0))
add(deck,rect('PCB_USB_endstop',2,6,-1.15,-.35,8.4,13.0))
add(deck,rect('PCB_lower_endstop',24,33,29.35,30.15,8.4,13.0))
finish(deck,'Insulating_deck',deck_mat,parts)

# Lid is printed upside down. Its long hold-downs grow upward in print orientation.
lid=rr('Case_lid',-6,53,-8,38,20.6,22.4,3)
tongue=rr('Lid_locating_rim',-3.65,50.65,-5.65,35.65,19.2,20.7,1.5)
cut(tongue,rr('Lid_rim_inside',-2.35,49.35,-4.35,34.35,19.0,21.0,1.2))
for x,y in bosses:cut(tongue,cyl('Lid_boss_relief',x,y,18.9,21.1,3.55))
cut(tongue,rr('USB_rim_relief',3.7,18.3,-6,-1.0,18.9,21.1,.4));add(lid,tongue)
for x,y,w,h in supports:
    add(lid,rect('PCB_hold_down',x-w/2,x+w/2,y-h/2,y+h/2,13.15,20.7))
for x,y in deck_press:add(lid,rect('Deck_hold_down',x-1.1,x+1.1,y-1.6,y+1.6,8.7,20.7))
add(lid,rect('Switch_hold_down',47.0,49.0,12.0,20.0,18.85,20.7))
for x,y in bosses:
    add(lid,cyl('Lid_screw_land',x,y,18.6,20.7,3.2))
    cut(lid,cyl('Screw_through_lid',x,y,18.3,23,1.25))
    cut(lid,cyl('Screw_head_recess',x,y,20.4,23,2.2))
cut(lid,rr('LED_window',14.3,19.7,-1.1,4.3,19.9,23,.75))
finish(lid,'Case_lid',case_mat,parts)

# Reference envelopes, never exported as printable solids.
pcb=prism('Tracker_Bridge_R1',M['outline'],11.3,12.9)
for _,(x,y,_) in M['pads'].items():cut(pcb,cyl('PCB_drill',x,y,11.1,13.1,.5,24))
finish(pcb,'REF_PCB_40x29x1.6',pcb_mat,refs)
xiao=ref_box('REF_XIAO_board',[2.1,19.9,0,21,15.4,16.2],xiao_mat)
shield=ref_box('REF_XIAO_shield',[5.1,16.9,7.2,16.2,16.2,18.3],metal_mat)
usb=ref_box('REF_USB_C',[6.5,15.5,-1.5,4.7,16.2,19.4],metal_mat)
imu=ref_box('REF_LSM6DSR_board',[23.7,36.7,.8,18.8,15.4,16.4],imu_mat)
imu_chip=ref_box('REF_IMU_chip',[29.5,32,7.4,10.4,16.4,17.6],dark_mat)
battery=ref_box('REF_Battery_35x25x4',P['battery_bounds'],batt_mat)
battery_tape=ref_box('REF_Battery_protection_tape',[20,45,-3,1.5,6.3,6.5],yellow_mat)
led=finish(cyl('REF_XIAO_LED',17,1.6,16.2,16.9,.55,24),'REF_XIAO_LED',led_mat,refs)
switch=ref_box('REF_Switch_JS102011CQN',P['switch_body_bounds'],dark_mat)
act=ref_box('REF_Switch_actuator',[50.7,53.7,15.25,16.75,16.0,17.5],dark_mat)
for yy in [13.5,16.0,18.5]:ref_box('REF_Switch_terminal',[44.2,47.2,yy-.25,yy+.25,16.6,16.9],metal_mat)
for ref,(x,y,net) in M['pads'].items():
    p=cyl('REF_Pad',x,y,12.89,12.94,.9,24);cut(p,cyl('Hole',x,y,12.8,13.1,.5,24));finish(p,'REF_Pad_'+ref,gold_mat,refs)
    # All solder tails must be trimmed at or above z=9.3 (2 mm below the PCB).
    if ref.startswith(('U1.','J1.')):
        ref_box('REF_Header_pin_'+ref,[x-.32,x+.32,y-.32,y+.32,9.3,17.0],gold_mat)
        ref_box('REF_Header_spacer_'+ref,[x-1.0,x+1.0,y-1.0,y+1.0,12.9,15.4],dark_mat)
# Support the IMU's otherwise cantilevered right side, without touching the chip.
ref_box('REF_IMU_insulating_support',[34.6,36.2,13,17.5,12.9,15.4],deck_mat)
for i,(x,y) in enumerate(bosses,1):
    finish(cyl('REF_M2_screw',x,y,.4,20.4,1.0,24),'REF_M2x20_'+str(i),metal_mat,refs)
    finish(cyl('REF_M2_head',x,y,20.4,22.4,1.9,32),'REF_M2_head_'+str(i),metal_mat,refs)
    finish(cyl('REF_M2_nut',x,y,.3,1.9,4/math.sqrt(3),6),'REF_M2_nut_'+str(i),metal_mat,refs)
plug=ref_box('CHECK_USB_plug_envelope',[4.25,17.75,-13,-1.5,14.9,20.2],metal_mat)
plug.hide_render=True;plug.hide_set(True)
rf=ref_box('CHECK_Antenna_keepout',[5,16.5,17.2,22,0,22.4],yellow_mat)
rf.display_type='WIRE';rf.hide_render=True;rf.hide_set(True)

# Fast, low-material coupons for fit-first printing.
coupon=prism('PCB_fit_coupon',offset_poly(M['outline'],1.8),0,2.8)
cut(coupon,prism('PCB_clearance_0.35',offset_poly(M['outline'],.35),.8,3.2))
finish(coupon,'Coupon_PCB_clearance_035',case_mat,coupons)
hardware=rr('Hardware_fit_coupon',0,45,0,21,0,5,1.2)
cut(hardware,rect('Switch_body_test',3.45,12.55,8.45,12.55,.9,5.2))
for x,d,af in zip([20,29,38],[2.4,2.5,2.6],[4.2,4.4,4.6]):
    cut(hardware,cyl('Hole_'+str(d),x,5,-1,6,d/2))
    cut(hardware,cyl('Nut_'+str(af),x,15,3,6,af/math.sqrt(3),6))
    cut(hardware,cyl('Nut_through',x,15,-1,6,1.25))
finish(hardware,'Coupon_switch_M2',case_mat,coupons)
for o in coupons.objects:o.hide_render=True;o.hide_set(True)

def clean_solid(o):
    # Weld Boolean roundoff below 0.0001 mm, far below print clearances.
    bm=bmesh.new();bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=.0001)
    bmesh.ops.dissolve_degenerate(bm,edges=bm.edges,dist=.00001)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    bm.to_mesh(o.data);bm.free();o.data.update()
for o in list(parts.objects)+list(coupons.objects):clean_solid(o)

def write_stl(o,path,flip=False):
    me=o.data.copy();me.calc_loop_triangles()
    verts=[o.matrix_world@v.co for v in me.vertices]
    if flip:verts=[Vector((v.x,-v.y,-v.z)) for v in verts]
    mn=Vector(tuple(min(v[i] for v in verts) for i in range(3)))
    verts=[v-mn for v in verts]
    with open(path,'wb') as f:
        f.write(b'Tracker case R1 | millimetres | print orientation'.ljust(80,b' '));f.write(struct.pack('<I',len(me.loop_triangles)))
        for t in me.loop_triangles:
            a,b,c=[verts[i] for i in t.vertices];n=(b-a).cross(c-a).normalized()
            f.write(struct.pack('<12fH',*n,*a,*b,*c,0))
    bpy.data.meshes.remove(me)
for o,fn,flip in [(body,'case_body.stl',False),(deck,'insulating_deck.stl',False),(lid,'case_lid_print_upside_down.stl',True),(coupon,'coupon_pcb_035.stl',False),(hardware,'coupon_switch_m2.stl',False)]:
    write_stl(o,ROOT/'stl'/fn,flip)

def camera(name,pos,target,scale):
    bpy.ops.object.camera_add(location=pos);o=bpy.context.object;o.name=name;move_col(o,rig)
    o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
    o.data.type='ORTHO';o.data.ortho_scale=scale;o.data.lens=50;o.data.clip_end=1000;return o
cam=camera('Camera_assembled',(107,-111,108),(23.5,15,10),99);scene.camera=cam
for name,pos,power,size in [('Key',(-45,-60,100),180000,80),('Fill',(95,15,75),90000,65),('Rim',(10,85,85),150000,50)]:
    bpy.ops.object.light_add(type='AREA',location=pos);o=bpy.context.object;o.name=name;move_col(o,rig)
    o.data.energy=power;o.data.shape='DISK';o.data.size=size;o.rotation_euler=(Vector((23,15,8))-o.location).to_track_quat('-Z','Y').to_euler()
scene.render.film_transparent=True
try:scene.view_settings.view_transform='AgX'
except:pass
# Select only printable parts. Store an assembled editing view with the lid hidden.
lid.hide_set(True)
bpy.ops.object.select_all(action='DESELECT');body.select_set(True);bpy.context.view_layer.objects.active=body
for area in bpy.context.screen.areas if bpy.context.screen else []:
    if area.type=='VIEW_3D':
        space=area.spaces.active;space.shading.type='MATERIAL';space.clip_end=1000
        space.region_3d.view_distance=100;space.region_3d.view_location=(23.5,15,10)
        space.region_3d.view_rotation=cam.rotation_euler.to_quaternion();space.region_3d.view_perspective='ORTHO'
scene['case_revision']='R1 - prototype with clearances; see README'
scene['stl_units']='mm; 1 STL coordinate = 1 mm'
scene['print_parts']='Case_body, Insulating_deck, Case_lid only. Reference objects are not printable.'
scene['parameters_json']=str(ROOT/'design/parameters.json')
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'design/tracker_case_r1.blend'))
(ROOT/'validation/build_complete.json').write_text(json.dumps({'blender':bpy.app.version_string,'parts':[o.name for o in parts.objects],'stl':[p.name for p in (ROOT/'stl').glob('*.stl')]},indent=2))
print('CASE BUILD COMPLETE:',ROOT)
