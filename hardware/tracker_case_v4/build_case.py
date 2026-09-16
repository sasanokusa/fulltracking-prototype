"""Build a millimetre-scale, printable tracker enclosure in Blender 5.2.

Send this file using blender_mcp_client.py code build_case.py.
All exported STL coordinates are millimetres, independent of UI unit scaling.
"""
import bpy, bmesh, math, json, struct, sys
from pathlib import Path
from mathutils import Vector, Quaternion

ROOT=Path(__file__).resolve().parent
P=json.loads((ROOT/'design/parameters.json').read_text())
M=json.loads((ROOT/'references/pcb_layout_manifest.json').read_text())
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
    if material:
        o.data.materials.clear();o.data.materials.append(material)
        for poly in o.data.polygons:poly.material_index=0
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
def lathe(name,x,y,rings,n=64):
    verts=[(x+r*math.cos(i*math.tau/n),y+r*math.sin(i*math.tau/n),z) for z,r in rings for i in range(n)]
    faces=[tuple(reversed(range(n))),tuple(range((len(rings)-1)*n,len(rings)*n))]
    for k in range(len(rings)-1):
        faces.extend((k*n+i,k*n+(i+1)%n,(k+1)*n+(i+1)%n,(k+1)*n+i) for i in range(n))
    me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update()
    o=bpy.data.objects.new(name,me);scene.collection.objects.link(o)
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(me);bm.free()
    return o
def wedge_x(name,yz,x0,x1):
    o=wedge_y(name,yz,x0,x1)
    for v in o.data.vertices:v.co.x,v.co.y=v.co.y,v.co.x
    bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(o.data);bm.free()
    return o
def engrave(o,label,x,y,z,flip=False):
    curve=bpy.data.curves.new('Revision marking','FONT');curve.body=label;curve.size=2.8;curve.extrude=.2;curve.resolution_u=5
    mark=bpy.data.objects.new('Revision marking',curve);scene.collection.objects.link(mark);mark.location=(x,y,z)
    if flip:mark.rotation_euler.x=math.pi
    bpy.ops.object.select_all(action='DESELECT');mark.select_set(True);bpy.context.view_layer.objects.active=mark
    with bpy.context.temp_override(object=mark,active_object=mark,selected_objects=[mark],selected_editable_objects=[mark]):
        bpy.ops.object.convert(target='MESH')
    mark=bpy.context.view_layer.objects.active
    cut(o,mark)
def boolean(o,c,op='DIFFERENCE'):
    bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
    m=o.modifiers.new('CAD '+op,'BOOLEAN');m.operation=op;m.solver='EXACT' if c.name.startswith('Revision marking') else 'MANIFOLD';m.object=c
    modifier_name=m.name
    with bpy.context.temp_override(object=o,active_object=o,selected_objects=[o],selected_editable_objects=[o]):
        status=bpy.ops.object.modifier_apply(modifier=modifier_name)
    if 'FINISHED' not in status or modifier_name in o.modifiers:raise RuntimeError(f'Boolean not applied: {o.name} / {c.name}: {status}')
    # Keep intermediate operands watertight; do not feed unwelded seams into
    # the next constructive-solid operation.
    check=bmesh.new();check.from_mesh(o.data)
    bmesh.ops.remove_doubles(check,verts=list(check.verts),dist=.00001)
    bmesh.ops.dissolve_degenerate(check,edges=list(check.edges),dist=.000001)
    bmesh.ops.recalc_face_normals(check,faces=list(check.faces))
    bmesh.ops.delete(check,geom=[e for e in check.edges if not e.link_faces],context='EDGES')
    bmesh.ops.delete(check,geom=[v for v in check.verts if not v.link_edges],context='VERTS')
    bad=sum(not e.is_manifold for e in check.edges)
    check.to_mesh(o.data);check.free();o.data.update()
    if P.get('debug_boolean') and bad:raise RuntimeError(f'Boolean open edges: {o.name} {op} {c.name}: {bad}')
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

# V4. Main shell 46 x 43 x 18.8; fasteners share the strap ear footprint.
bosses=[(-3.7,-.9),(46,-.9),(-3.7,36.2),(46,36.2)]
supports=[(.65,6.8,1.2,4),(.65,15,1.2,4),(39.35,5,1.2,4),(39.35,21.3,1.2,4),(29,28.4,6,1)]
body=rr('Case_body',-1.85,44.15,-4.5,38.5,0,17.5,2)
cut(body,rr('Cavity',-.35,42.65,-3,37,1.2,18.5,.65))
for side,x0,x1,s0,s1 in [('L',-7.85,-.85,-6.25,-3.05),('R',43.15,50.15,45.35,48.55)]:
    wing=rr('Band_ear_'+side,x0,x1,0,35.3,0,3,1.6)
    cut(wing,rr('Band_slot',s0,s1,4.4,30.9,-1,4,.65));add(body,wing)
for x,y in bosses:
    add(body,cyl('Screw_boss',x,y,0,14.7,3.2))
    add(body,lathe('Printable_upper_collar',x,y,[(11.98,3.18),(12.75,3.95),(17.5,3.95)]))
# Side wall and this low rail locate the pouch, leaving the antenna side clear.
add(body,rect('Battery_left_rail',15.6,16.6,-2.9,36.9,1.1,4))
cut(body,rect('Battery_lead_exit',15.3,17,-2.5,1.5,1.2,4.5))
for y0,y1 in [(5,9),(13,17)]:
    add(body,rect('Left_deck_shelf',-.45,1.3,y0,y1,1.1,6.3))
add(body,cyl('Deck_pillar',7.5,23.5,1.1,6.3,2))
for y0,y1 in [(3.7,9.3),(20.7,26.3)]:
    cut(body,rect('Deck_tab_socket',42.55,43.3,y0,y1,6.3,7.4))
# Switch in unused L-shaped PCB cutout, actuator at the rear wall.
add(body,rect('Switch_floor',.8,11.7,32.1,37.1,9.5,10.7))
w=wedge_y('Switch_gusset',[(32.1,9.5),(37.1,4.5),(37.1,9.6)],.8,11.7)
for v in w.data.vertices:v.co.x,v.co.y=v.co.y,v.co.x
bm=bmesh.new();bm.from_mesh(w.data);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(w.data);bm.free()
add(body,w)
for x0,x1 in [(.8,1.7),(10.8,11.7)]:add(body,rect('Switch_side_stop',x0,x1,32.1,37.1,10.6,14.8))
for x0,x1 in [(1.6,2.7),(9.8,10.9)]:add(body,rect('Switch_rear_stop',x0,x1,32.0,32.9,10.6,14.7))
cut(body,rect('Switch_actuator_slot',4.2,8.3,36.8,40,11.65,13.85))
cut(body,rr('USB_opening',4,18,-5.5,-1,12.2,19.8,.45))
for x,y in bosses:
    cut(body,cyl('Lid_land_socket',x,y,14.7,19,3.15))
    cut(body,cyl('M2_through',x,y,-1,19,1.25))
    cut(body,cyl('M2_nut_AF4.4',x,y,-.2,1.95,4.4/math.sqrt(3),6))
# Two integral left-wall flexures retain the insulating deck independently
# of the lid. Deflection occurs outward, away from the battery.
for cy in [10.75,26.8]:
    cut(body,rect('Deck_latch_U_clearance',-2.05,.85,cy-2.1,cy+2.1,1.8,8.8))
    beam=rect('Deck_latch_beam',-1.45,-.65,cy-1.65,cy+1.65,1.1,8.3)
    add(beam,wedge_y('Deck_latch_hook',[(-.75,7.1),(-.3,7.3),(.3,7.3),(.3,7.45),(-.65,8.3),(-.75,8.3)],cy-1.65,cy+1.65))
    add(beam,rect('Deck_latch_release_lip',-2.25,-1.35,cy-1.65,cy+1.65,7.75,8.3))
    add(body,beam)
# Pocket for each lid snap; access window lets both tongues be pressed inward.
for side in ['left','right']:
    x0,x1=(-1.05,-.30) if side=='left' else (42.60,43.35)
    cut(body,rect('Lid_latch_pocket_'+side,x0,x1,20.5,25.5,9.4,10.7))
    x0,x1=(-2,.8) if side=='left' else (41.5,44.3)
    cut(body,rect('Lid_release_window_'+side,x0,x1,21.5,24.5,12.2,14.8))
engrave(body,'V4',7,29,.15,True)
finish(body,'Case_body',case_mat,parts)

deck=rr('Insulating_deck',-.05,42.35,-2.7,36.7,6.3,7.1,.7)
for y0,y1 in [(4,9),(21,26)]:add(deck,rect('Right_deck_tab',42.2,43,y0,y1,6.3,7.1))
# Open the switch notch through the left edge; do not leave a 0.55 mm finger.
cut(deck,rect('Switch_gusset_relief',-1,12,33.6,37,6.1,7.3))
cut(deck,rr('Battery_wire_notch',14.6,18.6,-3,-.5,6.1,7.3,.4))
for x,y,w,h in supports:add(deck,rect('PCB_support',x-w/2,x+w/2,y-h/2,y+h/2,7,8.8))
# Side datums locate the unchanged PCB with 0.20 mm clearance per side.
# The L-cutout guide makes the carrier locate the PCB without the case wall.
for y0,y1 in [(2,7),(19,24)]:
    add(deck,wedge_y('PCB_right_guide',[(40.2,7),(41.0,7),(41.0,10.9),(40.65,10.9),(40.2,10.45)],y0,y1))
add(deck,wedge_y('PCB_L_cutout_guide',[(20,7),(20.8,7),(20.8,10.45),(20.35,10.9),(20,10.9)],22,26))
# Front: fixed lips capture the upper bare board edge. Board top is 10.40 mm.
for x0,x1 in [(7,10.5),(28.5,32)]:
    add(deck,rect('PCB_front_lip_stem',x0,x1,-1,-.2,7,11.5))
    add(deck,wedge_x('PCB_front_capture_lip',[(-.3,10.55),(.45,10.55),(.45,10.90),(-.2,11.55),(-.3,11.55)],x0,x1))
# Rear: two horizontal flexures. Slots reach the bottom so the carrier prints
# flat and the beams remain free to bend without removing underside supports.
cut(deck,rr('PCB_latch_U_slot',24.9,38.5,28.95,31.35,6.1,7.3,.25))
for side in ['left','right']:
    def mirror_x(x):return x if side=='left' else 63.4-x
    outline=[(24.4,29.2),(25.8,29.2),(31.2,29.2),(31.2,30),(25.8,30),(24.4,30.5)]
    outline=[(mirror_x(x),y) for x,y in outline]
    add(deck,prism('PCB_rear_flexure_'+side,outline,6.3,11.5))
    x0,x1=sorted([mirror_x(29.2),mirror_x(31.2)])
    add(deck,wedge_x('PCB_rear_snap_nib_'+side,[(29.3,10.55),(28.65,10.55),(28.65,10.95),(29.25,11.55),(29.3,11.55)],x0,x1))
    add(deck,rect('PCB_rear_release_tab_'+side,x0,x1,29.9,30.7,10.95,11.5))
engrave(deck,'V4',4,28,7)
finish(deck,'Insulating_deck',deck_mat,parts)

lid=rr('Case_lid',-1.85,44.15,-4.5,38.5,17.5,18.8,2)
rim=rr('Lid_rim',-.05,42.35,-2.7,36.7,16.3,17.6,.7)
cut(rim,rr('Lid_rim_inner',1.05,41.25,-1.6,35.6,16.1,17.8,.5))
for x,y in bosses:cut(rim,cyl('Collar_rim_clearance',x,y,16.1,17.8,4.15,64))
cut(rim,rect('Left_latch_rim_relief',-.4,1.2,20.5,25.5,16.1,17.61))
cut(rim,rect('Right_latch_rim_relief',41.1,42.7,20.5,25.5,16.1,17.61))
cut(rim,rect('USB_rim_relief',3.7,18.3,-3,-1,16.1,17.8));add(lid,rim)
# Five PCB hold-down posts are removed; V4 carrier clips retain the board.
add(lid,cyl('Deck_hold_down',7.5,23.5,7.3,17.6,1))
add(lid,rect('Switch_hold_down',2.5,10,34,36.4,14.85,17.6))
for x,y in bosses:
    add(lid,cyl('Lid_ear',x,y,17.5,18.8,3.95))
    add(lid,lathe('Lid_land_with_lead',x,y,[(14.8,2.65),(15.4,2.95),(17.6,2.95)]))
    cut(lid,cyl('Lid_M2_through',x,y,14.8,19,1.25))
    cut(lid,cyl('M2_head_recess',x,y,16.3,19,2.2))
cut(lid,rect('USB_plug_roof_relief',4,18,-4.6,-1.4,17.4,18.0))
cut(lid,rr('LED_window',14.3,19.7,-.4,5.0,17.3,19,.65))
# Vertical tongues print from the upside-down lid without a floating beam.
# Outward nib projects 0.35 mm past the case wall; both faces are ramped.
for side in ['left','right']:
    x0,x1=(-.15,.65) if side=='left' else (41.65,42.45)
    add(lid,rect('Lid_snap_tongue_'+side,x0,x1,20.9,25.1,9.5,17.6))
    profile=[(-.1,9.5),(-.7,10.1),(-.7,10.25),(-.1,10.65)]
    if side=='right':profile=[(42.3-x,z) for x,z in profile]
    add(lid,wedge_y('Lid_snap_hook_'+side,profile,20.9,25.1))
engrave(lid,'V4',22,27,18.65)
finish(lid,'Case_lid',case_mat,parts)

# Reference envelopes, never exported as printable solids.
pcb=prism('Tracker_Bridge_R2',M['outline'],11.3,12.9)
for _,(x,y,_) in M['pads'].items():cut(pcb,cyl('PCB_drill',x,y,11.1,13.1,.5,24))
finish(pcb,'REF_PCB_40x29x1.6',pcb_mat,refs)
xiao=ref_box('REF_XIAO_board',[2.1,19.9,0,21,15.4,16.2],xiao_mat)
shield=ref_box('REF_XIAO_shield',[5.1,16.9,7.2,16.2,16.2,18.3],metal_mat)
usb=ref_box('REF_USB_C',[6.5,15.5,-1.5,4.7,16.2,19.4],metal_mat)
imu=ref_box('REF_LSM6DSR_board',[23.58,36.58,.96,18.96,15.4,16.4],imu_mat)
imu_chip=ref_box('REF_IMU_chip',[29.5,32,7.4,10.4,16.4,17.6],dark_mat)
battery=ref_box('REF_Battery_38x25x4',P['battery_bounds'],batt_mat)
battery_tape=ref_box('REF_Battery_protection_tape',[17.1,42.1,-2,2.5,5.5,5.7],yellow_mat)
led=finish(cyl('REF_XIAO_LED',17,1.6,16.2,16.9,.55,24),'REF_XIAO_LED',led_mat,refs)
switch=ref_box('REF_Switch_JS102011CQN',P['switch_body_bounds'],dark_mat)
act=ref_box('REF_Switch_actuator',[5.5,7,36.7,39.7,12,13.5],dark_mat)
for xx in [3.75,6.25,8.75]:ref_box('REF_Switch_terminal',[xx-.25,xx+.25,30.2,33.2,12.6,12.9],metal_mat)
for ref,(x,y,net) in M['pads'].items():
    p=cyl('REF_Pad',x,y,12.89,12.94,.9,24);cut(p,cyl('Hole',x,y,12.8,13.1,.5,24));finish(p,'REF_Pad_'+ref,gold_mat,refs)
    # All solder tails must be trimmed to 1.2 mm below the R2 PCB.
    if ref.startswith(('U1.','J1.','J4.')):
        ref_box('REF_Header_pin_'+ref,[x-.32,x+.32,y-.32,y+.32,10.1,17.0],gold_mat)
        ref_box('REF_Header_spacer_'+ref,[x-1.0,x+1.0,y-1.0,y+1.0,12.9,15.4],dark_mat)
for ref,(x,y,net) in M['pads'].items():
    if ref.startswith(('J2.','J3.','TP1.','TP2.')):
        ref_box('REF_Wire_solder_'+ref,[x-1.1,x+1.1,y-1.1,y+1.1,10.1,13.1],gold_mat)
for i,(x,y) in enumerate(bosses,1):
    finish(cyl('REF_M2_screw',x,y,.3,16.3,1.0,24),'REF_M2x16_'+str(i),metal_mat,refs)
    finish(cyl('REF_M2_head',x,y,16.3,18.3,1.9,32),'REF_M2_head_'+str(i),metal_mat,refs)
    finish(cyl('REF_M2_nut',x,y,.3,1.9,4/math.sqrt(3),6),'REF_M2_nut_'+str(i),metal_mat,refs)
plug=ref_box('CHECK_USB_plug_envelope',[4.25,17.75,-13,-1.5,14.9,20.2],metal_mat)
plug.hide_render=True;plug.hide_set(True)
rf=ref_box('CHECK_Antenna_keepout',[5,16.5,17.2,22,0,18.8],yellow_mat)
rf.display_type='WIRE';rf.hide_render=True;rf.hide_set(True)


# Existing module envelopes lowered 2.5 mm; battery and switch use R3 bounds.
for o in refs.objects:
    if (o.name.startswith('REF_') and not o.name.startswith(('REF_Battery','REF_Switch','REF_M2'))) or o.name.startswith('CHECK_USB'):
        o.location.z-=2.5

# Fast, low-material coupons for fit-first printing.
coupon=prism('PCB_fit_coupon',offset_poly(M['outline'],1.8),0,2.8)
cut(coupon,prism('PCB_clearance_0.20',offset_poly(M['outline'],.20),.8,3.2))
finish(coupon,'Coupon_PCB_clearance_020',case_mat,coupons)
hardware=rr('Hardware_fit_coupon',0,45,0,21,0,5,1.2)
cut(hardware,rect('Switch_body_test',3.45,12.55,8.45,12.55,.9,5.2))
for x,d,af in zip([20,29,38],[2.4,2.5,2.6],[4.2,4.4,4.6]):
    cut(hardware,cyl('Hole_'+str(d),x,5,-1,6,d/2))
    cut(hardware,cyl('Nut_'+str(af),x,15,3,6,af/math.sqrt(3),6))
    cut(hardware,cyl('Nut_through',x,15,-1,6,1.25))
finish(hardware,'Coupon_switch_M2',case_mat,coupons)
battery_gauge=rr('Battery_fit_coupon',0,28.45,0,42.4,0,3.5,.8)
cut(battery_gauge,rect('Battery_cavity_26.05x40',1.2,27.25,1.2,41.2,1,4))
cut(battery_gauge,rect('Battery_lead_notch',-.2,3,1.2,6,1,4))
finish(battery_gauge,'Coupon_Battery_40mm',case_mat,coupons)
def section_copy(source,name,bounds):
    o=source.copy();o.data=source.data.copy();scene.collection.objects.link(o)
    boolean(o,rect('Section_volume',*bounds),'INTERSECT')
    return finish(o,name,case_mat,coupons)
deck_lock_body=section_copy(body,'Coupon_Deck_lock_body',[-3,3,7.4,14.1,0,9.2])
deck_lock_plate=section_copy(deck,'Coupon_Deck_lock_plate',[-.05,3,7.7,13.8,6.3,9])
lid_lock_body=section_copy(body,'Coupon_Lid_lock_body',[39,44.15,19.4,26.6,8,17.5])
add(lid_lock_body,rect('Coupon_foot',39,44.15,19.4,26.6,7,8.1))
lid_lock_top=section_copy(lid,'Coupon_Lid_lock_top',[39,44.15,19.7,26.3,9.5,18.8])
pcb_lock=section_copy(deck,'Coupon_PCB_rear_lock',[23.4,31.5,26.4,31.2,6.3,11.6])
# A front support on the small fixture prevents the test tab from tipping.
add(pcb_lock,rect('Coupon_front_support',27,31.1,26.5,27.3,7,8.8))
pcb_tab=finish(rect('Coupon_PCB_tab_1p6',27.2,31.1,26.5,29,8.8,10.4),'Coupon_PCB_tab_1p6',pcb_mat,coupons)
for o in coupons.objects:o.hide_render=True;o.hide_set(True)

def clean_solid(o):
    # Weld Boolean roundoff below 0.0001 mm, far below print clearances.
    bm=bmesh.new();bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=.00001)
    bmesh.ops.dissolve_degenerate(bm,edges=bm.edges,dist=.000001)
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
        f.write(b'Tracker case V4 | millimetres | print orientation'.ljust(80,b' '));f.write(struct.pack('<I',len(me.loop_triangles)))
        for t in me.loop_triangles:
            a,b,c=[verts[i] for i in t.vertices];n=(b-a).cross(c-a).normalized()
            f.write(struct.pack('<12fH',*n,*a,*b,*c,0))
    bpy.data.meshes.remove(me)
for o,fn,flip in [(body,'case_body_v4.stl',False),(deck,'insulating_deck_v4.stl',False),(lid,'case_lid_v4_print_upside_down.stl',True),(coupon,'coupon_pcb_020.stl',False),(hardware,'coupon_switch_m2.stl',False),(battery_gauge,'coupon_battery_40mm.stl',False),(deck_lock_body,'coupon_deck_lock_body.stl',False),(deck_lock_plate,'coupon_deck_lock_plate.stl',False),(lid_lock_body,'coupon_lid_lock_body.stl',False),(lid_lock_top,'coupon_lid_lock_top_upside_down.stl',True),(pcb_lock,'coupon_pcb_rear_lock_v4.stl',False),(pcb_tab,'coupon_pcb_tab_1p6.stl',False)]:
    write_stl(o,ROOT/'stl'/fn,flip)

def camera(name,pos,target,scale):
    bpy.ops.object.camera_add(location=pos);o=bpy.context.object;o.name=name;move_col(o,rig)
    o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
    o.data.type='ORTHO';o.data.ortho_scale=scale;o.data.lens=50;o.data.clip_end=1000;return o
cam=camera('Camera_assembled',(94,-108,98),(21.5,15,9),82);scene.camera=cam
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
        space.region_3d.view_distance=82;space.region_3d.view_location=(21.5,15,9)
        space.region_3d.view_rotation=cam.rotation_euler.to_quaternion();space.region_3d.view_perspective='ORTHO'
scene['case_revision']='V4 - prototype; see README'
scene['stl_units']='mm; 1 STL coordinate = 1 mm'
scene['print_parts']='Case_body, Insulating_deck, Case_lid only. Reference objects are not printable.'
scene['parameters_json']=str(ROOT/'design/parameters.json')
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'design/tracker_case_v4.blend'))
(ROOT/'validation/build_complete.json').write_text(json.dumps({'blender':bpy.app.version_string,'parts':[o.name for o in parts.objects],'stl':[p.name for p in (ROOT/'stl').glob('*.stl')]},indent=2))
print('CASE BUILD COMPLETE:',ROOT)
