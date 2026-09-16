"""V4.3 FORK INTERNAL lid only. Run via Blender MCP with the original V4 scene loaded.

All units are mm. Reuses exact V4 shell, deck and electronic reference meshes.
The new integral INTERNAL flexures engage the EXISTING V4 release windows.
"""
import bpy, bmesh, ast, math, json, struct, hashlib
from pathlib import Path
from mathutils import Vector

ROOT=Path(__file__).resolve().parent
SOURCE=ROOT.parent/'tracker_case_v4'
scene=bpy.context.scene
P={'debug_boolean':True}
parts=bpy.data.collections['01_PRINT_PARTS']
case_mat=bpy.data.materials['PETG - warm white']
helpers=ast.parse((SOURCE/'build_case.py').read_text())
names={'move_col','finish','prism','rect','wedge_y','wedge_x','rr_points','rr','cyl','lathe','engrave','boolean','add','cut','clean_solid'}
module=ast.Module(body=[n for n in helpers.body if isinstance(n,ast.FunctionDef) and n.name in names],type_ignores=[])
exec(compile(module,str(SOURCE/'build_case.py'),'exec'),globals())

def geometry(o):
    m=o.data;m.calc_loop_triangles()
    return {'vertices':[list(o.matrix_world@v.co) for v in m.vertices],
            'faces':[list(t.vertices) for t in m.loop_triangles]}

protected={o.name:geometry(o) for o in scene.objects if o.type=='MESH' and
           (o.name in ('Case_body','Insulating_deck') or o.name.startswith(('REF_','CHECK_USB','CHECK_Antenna')))}
for name in ('Case_lid_V4_3_FORK','Coupon_V4_3_FORK_lid_latch'):
    if bpy.data.objects.get(name):raise RuntimeError('Reload original V4 before rebuilding')
old=bpy.data.objects['Case_lid']
old.name='ORIGINAL_V4_LID_NOT_FOR_PRINT'
archive=bpy.data.collections.new('05_ORIGINAL_LID_NOT_FOR_PRINT');scene.collection.children.link(archive)
move_col(old,archive);old.hide_render=True;old.hide_set(True)
checks=bpy.data.collections.new('06_LID_VALIDATION_ONLY');scene.collection.children.link(checks)
def snapshot(o,name):
    q=o.copy();q.data=o.data.copy();checks.objects.link(q);q.name=name
    q.hide_render=True;q.hide_set(True)
    return q

bosses=[(-3.7,-.9),(46,-.9),(-3.7,36.2),(46,36.2)]
# FORK only: polygonal clearances with a raised screw seat and matching
# raised nut pockets. This keeps M2x16 engagement while preserving wall thickness.
def oct_prism(name,x,y,z0,z1,af):
    R=af/(2*math.cos(math.pi/8))
    return prism(name,[(x+R*math.cos(math.pi/8+i*math.pi/4),y+R*math.sin(math.pi/8+i*math.pi/4)) for i in range(8)],z0,z1)
def oct_lathe(name,x,y,rings):
    o=lathe(name,x,y,[(z,af/(2*math.cos(math.pi/8))) for z,af in rings],8)
    for v in o.data.vertices:
        dx,dy=v.co.x-x,v.co.y-y
        v.co.x=x+dx*math.cos(math.pi/8)-dy*math.sin(math.pi/8)
        v.co.y=y+dx*math.sin(math.pi/8)+dy*math.cos(math.pi/8)
    return o
original_body=bpy.data.objects['Case_body']
body=original_body.copy();body.data=original_body.data.copy();parts.objects.link(body)
finish(body,'Case_body_FORK',case_mat,parts)
original_body.hide_render=True;original_body.hide_set(True)
for x,y in bosses:
    add(body,cyl('Fill_old_locator_socket',x,y,14.69,17.5,3.25,64))
    cut(body,oct_prism('Socket_AF5p8',x,y,15.6,18,5.8))
    cut(body,oct_prism('Body_M2_AF2p8',x,y,-.2,18,2.8))
    # Hex nut AF4.4 remains anti-rotation; only pocket depth changes +1.2.
    cut(body,cyl('Raised_M2_nut_pocket',x,y,-.2,3.15,4.4/math.sqrt(3),6))
    # Make the exposed top collar octagonal. Keep the strap-level base intact.
    trim=cyl('Upper_collar_trim',x,y,12.75,17.6,4.05,64)
    cut(trim,oct_prism('Upper_collar_keep',x,y,12.7,17.7,2*3.95*math.cos(math.pi/8)))
    # Preserve the main rectangular shell; facet only the protruding ear.
    cut(trim,rect('Preserve_main_shell',-1.85,44.15,-4.5,38.5,12.7,17.7))
    cut(body,trim)
clean_solid(body)
fork_refs=[]
for source in list(scene.objects):
    if source.type!='MESH' or not source.name.startswith('REF_M2'):continue
    o=source.copy();o.data=source.data.copy();source.users_collection[0].objects.link(o)
    o.name='FORK_'+source.name;o.location.z+=1.2;o.hide_render=False;o.hide_set(False)
    source.hide_render=True;source.hide_set(True);fork_refs.append(o)

lid=rr('Case_lid_V4_3_FORK',-1.85,44.15,-4.5,38.5,17.5,19.5,2)
# Same external mating rim and seating plane. Inward wall thickened to 1.4 mm.
rim=rr('Lid_rim',-.05,42.35,-2.7,36.7,16.3,17.65,.7)
cut(rim,rr('Lid_rim_inner',1.35,40.95,-1.3,35.3,16.1,17.9,.5))
for x,y in bosses:cut(rim,cyl('Collar_rim_clearance',x,y,16.1,17.9,4.15,64))
cut(rim,rect('USB_rim_relief',3.7,18.3,-3,-1,16.1,17.9))
add(lid,rim)
# MAIN: remove the tall deck hold-down pillar at (7.5,23.5).
# The V4 body's own deck latches continue to retain the insulating deck.
add(lid,rect('Switch_hold_down',2.5,10,34,36.4,14.85,17.65))
for x,y in bosses:
    add(lid,oct_prism('Lid_octagonal_ear',x,y,17.5,19.5,2*3.95*math.cos(math.pi/8)))
    add(lid,oct_lathe('Lid_octagonal_locator',x,y,[(15.9,4.3),(16.4,5.0),(17.65,5.0)]))
    cut(lid,oct_prism('Lid_M2_AF2p8',x,y,14.7,20,2.8))
    # Seat and nut both raised1.2mm; M2x16 screw/nut engagement unchanged.
    cut(lid,oct_prism('M2_head_AF4p8',x,y,17.5,20,4.8))
cut(lid,rect('USB_plug_roof_relief',4,18,-4.6,-1.4,17.4,18.0))
cut(lid,rr('LED_window',14.3,19.7,-.4,5,17.3,20,.65))

def mirror(o):
    for v in o.data.vertices:v.co.x=42.3-v.co.x
    clean_solid(o)
    return o

# Flush roof flexures. All geometry remains inside the original lid outline.
# Two narrow roof slots free a 1.6 x 3.2 mm beam to bend INWARD.
# The fixed roof on the inner side also limits excessive movement.
for side in ('right','left'):
    slot=rr('Internal_spring_roof_relief_'+side,39.55,42.95,6.8,26.7,16.1,19.7,.6)
    if side=='left':mirror(slot)
    cut(lid,slot)

base=snapshot(lid,'CHECK_LID_RIGID_BASE')
spring_objects={}
for side in ('right','left'):
    outline=[(39.4,5.6),(43.55,5.6),(43.55,6.8)]
    outline += [(43.55+1.2*math.cos(math.radians(a)),8+1.2*math.sin(math.radians(a))) for a in range(-90,-181,-6)]
    outline += [(42.35,25.1)]
    outline += [(41.55+.8*math.cos(math.radians(a)),25.1+.8*math.sin(math.radians(a))) for a in range(0,181,6)]
    outline += [(40.75,8)]
    outline += [(39.55+1.2*math.cos(math.radians(a)),8+1.2*math.sin(math.radians(a))) for a in range(0,-91,-6)]
    outline += [(39.4,6.8)]
    spring=prism('Internal_spring_'+side,outline,16.3,19.5)
    # Only the broad, upper root reaches over the case wall. Its underside
    # stops at the unchanged seating plane to avoid the original shell.
    cut(spring,rect('Root_case_wall_clearance',42.35,44,4,9,16,17.5))
    add(spring,rect('Internal_latch_leg',40.75,42.35,21.8,24.2,12.65,16.5))
    # Sloped fore/aft gussets reinforce the drop-leg root without supports.
    add(spring,wedge_x('Leg_front_gusset',[(20.8,16.5),(21.8,15.3),(21.8,16.5)],40.75,42.35))
    add(spring,wedge_x('Leg_rear_gusset',[(24.2,15.3),(25.2,16.5),(24.2,16.5)],40.75,42.35))
    # Existing V4 side window: upper edge at z14.8, inner wall x42.65.
    # Positive overlap0.45, 0.20 vertical clearance, 0.60 flat tip.
    add(spring,wedge_y('Internal_snap_nib',[(42.2,12.65),(43.1,13.55),(43.1,14.15),(42.2,15.05)],21.8,24.2))
    if side=='left':mirror(spring)
    spring_objects[side]=snapshot(spring,'CHECK_LID_SPRING_'+side.upper())
    add(lid,spring)

# Interior-side marking opens upward during printing: no small letter bridges
# on the build plate surface, particularly at the reported 0.08 mm layer height.
engrave(lid,'V4.3F',21.5,29.5,17.55,True)
finish(lid,'Case_lid_V4_3_FORK',case_mat,parts)
clean_solid(lid)

# Optional low-material test piece fits directly over the existing body's
# right side. It is not a part needed to assemble the full lid.
coupon=lid.copy();coupon.data=lid.data.copy();scene.collection.objects.link(coupon)
boolean(coupon,rect('Coupon_section',37.8,44.15,4.8,28.5,12,20),'INTERSECT')
finish(coupon,'Coupon_V4_3_FORK_lid_latch',case_mat,bpy.data.collections['03_FIT_COUPONS'])
coupon.hide_render=True;coupon.hide_set(True)
clean_solid(coupon)

def write_stl(o,name,flip=True):
    me=o.data.copy();me.calc_loop_triangles()
    verts=[o.matrix_world@v.co for v in me.vertices]
    if flip:verts=[Vector((v.x,-v.y,-v.z)) for v in verts]
    origin=Vector([min(v[i] for v in verts) for i in range(3)])
    verts=[v-origin for v in verts]
    with (ROOT/'stl'/name).open('wb') as f:
        f.write(b'V4.3 FORK INTERNAL lid only | mm | flat exterior down'.ljust(80,b' '))
        f.write(struct.pack('<I',len(me.loop_triangles)))
        for t in me.loop_triangles:
            a,b,c=[verts[i] for i in t.vertices];n=(b-a).cross(c-a).normalized()
            f.write(struct.pack('<12fH',*n,*a,*b,*c,0))
    bpy.data.meshes.remove(me)

write_stl(lid,'case_lid_v4_3_fork_roundness_print_face_down.stl')
write_stl(coupon,'TEST_ONLY_v4_3_fork_roundness_latch_coupon.stl')

write_stl(body,'case_body_v4_3_FORK_roundness.stl',False)
# Matched corner pair for testing fit and M2 hardware before the whole set.
fit_parts=[]
for src,nm,fn,flip in [
    (body,'TEST_FORK_corner_body','TEST_ONLY_FORK_corner_body.stl',False),
    (lid,'TEST_FORK_corner_lid','TEST_ONLY_FORK_corner_lid.stl',True)]:
    q=src.copy();q.data=src.data.copy();scene.collection.objects.link(q)
    boolean(q,rect('Corner_coupon_clip',41.7,50.2,-5.2,3.4,-.1,20),'INTERSECT')
    finish(q,nm,case_mat,bpy.data.collections['03_FIT_COUPONS']);clean_solid(q)
    q.hide_render=True;q.hide_set(True);fit_parts.append(q);write_stl(q,fn,flip)

for name,data in protected.items():
    assert geometry(bpy.data.objects[name])==data,'Protected V4 geometry changed: '+name
raw={k:v for k,v in protected.items()}
for o in [lid,base,*spring_objects.values(),coupon,body,*fork_refs,*fit_parts]:raw[o.name]=geometry(o)
(ROOT/'validation/assembly_meshes.json').write_text(json.dumps(raw))
params={
 'revision':'V4.3 FORK INTERNAL lid-only replacement','units':'mm',
 'compatible_body':'Matched Case_body_FORK; print body and lid as a pair',
 'variant':'FORK_ROUNDNESS','deck_hold_down_pillar':False,
 'circle_geometry':'Octagonal functional holes and locators',
 'locator_male_AF':5.0,'locator_socket_AF':5.8,'locator_flat_clearance':.4,
 'through_hole_AF':2.8,'head_recess_AF':4.8,'nut_AF':4.4,
 'screw_head_seat_shift':1.2,'nut_pocket_depth':3.15,
 'body_required':'FORK body; do not mix with MAIN or original V4 body',
 'roof_thickness':2.0,'closed_height':19.5,
 'rim_thickness':1.4,'screw_centres':bosses,'screw_head_seat_z':17.5,
 'spring_thickness_xy':1.6,'spring_height_z':3.2,
 'spring_root_radius':1.2,'nominal_spring_load_span':15.0,
 'inner_spring_gap':1.2,'outer_spring_gap':.6,'end_spring_gap':.8,
 'fixed_outer_roof_edge_width':1.2,
 'latch_leg_thickness':1.6,'latch_leg_width':2.4,
 'latch_tip_flat_height':.6,'nominal_window_overlap':.45,
 'window_side_clearance':.3,'window_top_clearance_at_inner_wall':.2,
 'planned_inward_release_travel':.65,
 'retention':'Internal planar flexures engage existing V4 side release windows; push inward to release',
 'outer_envelope':'No external arms, guards or buttons. Original lid XY footprint retained.',
 'suggested_nozzle_mm':.4,'suggested_layer_mm':.2,
 'reported_failed_print_layer_mm':.08,'reported_failure':'Original V4 latch root cracked',
 'unchanged_objects_verified':len(protected),
 'scope':'Geometry and prescribed kinematics only; physical PETG fit and repeated release remain untested.'
}
(ROOT/'design/parameters.json').write_text(json.dumps(params,indent=2)+'\n')
for o in bpy.context.selected_objects:o.select_set(False)
lid.hide_set(False);lid.hide_render=False;lid.select_set(True);bpy.context.view_layer.objects.active=lid
scene['case_revision']='V4.3F FORK polygonal clearances; matched body and lid required; V4 deck retained'
scene['print_parts']='Case_body_FORK plus Case_lid_V4_3_FORK. Use unchanged V4 deck. TEST objects are optional fit checks only.'
scene['parameters_json']=str(ROOT/'design/parameters.json')
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'design/tracker_case_v4_3_fork_roundness_lid.blend'))
print('V4.3 FORK INTERNAL LID BUILT; unchanged V4 meshes:',len(protected))
