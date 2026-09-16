"""V4.1 PETG lid only. Run via Blender MCP with the original V4 scene loaded.

All units are mm. Reuses exact V4 shell, deck and electronic reference meshes.
The new integral exterior flexures engage the EXISTING V4 release windows.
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
for name in ('Case_lid_V4_1','Coupon_V4_1_lid_latch'):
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
lid=rr('Case_lid_V4_1',-1.85,44.15,-4.5,38.5,17.5,19.5,2)
# Same external mating rim and seating plane. Inward wall thickened to 1.4 mm.
rim=rr('Lid_rim',-.05,42.35,-2.7,36.7,16.3,17.65,.7)
cut(rim,rr('Lid_rim_inner',1.35,40.95,-1.3,35.3,16.1,17.9,.5))
for x,y in bosses:cut(rim,cyl('Collar_rim_clearance',x,y,16.1,17.9,4.15,64))
cut(rim,rect('USB_rim_relief',3.7,18.3,-3,-1,16.1,17.9))
add(lid,rim)
# Keep original contact positions; broader pillar and a sloped root for printing.
add(lid,lathe('Deck_hold_down',7.5,23.5,[(7.3,1.2),(16.3,1.2),(17.4,2.3),(17.65,2.3)]))
add(lid,rect('Switch_hold_down',2.5,10,34,36.4,14.85,17.65))
for x,y in bosses:
    add(lid,cyl('Lid_ear',x,y,17.5,19.5,3.95))
    add(lid,lathe('Lid_land_with_lead',x,y,[(14.8,2.65),(15.4,2.95),(17.65,2.95)]))
    cut(lid,cyl('Lid_M2_through',x,y,14.7,20,1.25))
    # Unchanged screw-head seating height: existing M2x16 hardware still fits.
    cut(lid,cyl('M2_head_recess',x,y,16.3,20,2.2))
cut(lid,rect('USB_plug_roof_relief',4,18,-4.6,-1.4,17.4,18.0))
cut(lid,rr('LED_window',14.3,19.7,-.4,5,17.3,20,.65))

def mirror(o):
    for v in o.data.vertices:v.co.x=42.3-v.co.x
    clean_solid(o)
    return o

# Outer guard is fixed to the lid at both ends. It prevents finger-pad travel
# beyond 1.00 mm at the finger pad and protects against snagging.
for side in ('right','left'):
    guard=rr('Lid_guard_outer_'+side,48.2,49.8,4.4,29.8,17.5,19.5,.7)
    add(guard,rr('Lid_guard_front_root',42.6,49.8,4.4,6.2,17.5,19.5,.7))
    add(guard,rr('Lid_guard_rear_root',42.6,49.8,28.2,29.8,17.5,19.5,.7))
    if side=='left':mirror(guard)
    add(lid,guard)

base=snapshot(lid,'CHECK_LID_RIGID_BASE')
spring_objects={}
for side in ('right','left'):
    # XY spring. A 1.2 mm concave root radius and 15 mm nominal load span.
    outline=[(42.6,4.4),(45.2,4.4)]
    outline += [(45.2+1.2*math.cos(math.radians(a)),5.6+1.2*math.sin(math.radians(a))) for a in range(-90,1,6)]
    outline += [(46.4,25.8),(44.8,25.8),(44.8,8.0)]
    outline += [(43.6+1.2*math.cos(math.radians(a)),8+1.2*math.sin(math.radians(a))) for a in range(0,-91,-6)]
    outline += [(42.6,6.8)]
    spring=prism('Lid_spring_'+side,outline,17.5,19.5)
    add(spring,rr('Finger_pad',44.8,47.2,21.4,27,17.5,19.5,.75))
    # A solid 2.4 x 2.4 mm finger grip under the pad, no thin release pin.
    add(spring,rr('Finger_grip',44.8,47.2,24.6,27,16.7,17.65,.65))
    add(spring,rect('External_latch_leg',44.8,46.4,21.8,24.2,12.4,17.65))
    add(spring,wedge_y('Latch_leg_root_gusset',[(46.25,16),(47.15,16.9),(47.15,17.65),(46.25,17.65)],21.8,24.2))
    # Both faces are 45-degree ramps; the tip has a 0.60 mm flat rather than a
    # knife edge. It enters the existing window at y=21.5..24.5, z=12.2..14.8.
    add(spring,wedge_y('External_snap_nib',[(44.9,12.4),(43.75,13.55),(43.75,14.15),(44.9,15.3)],21.8,24.2))
    if side=='left':mirror(spring)
    spring_objects[side]=snapshot(spring,'CHECK_LID_SPRING_'+side.upper())
    add(lid,spring)

# Interior-side marking opens upward during printing: no small letter bridges
# on the build plate surface, particularly at the reported 0.08 mm layer height.
engrave(lid,'V4.1',21.5,29.5,17.55,True)
finish(lid,'Case_lid_V4_1',case_mat,parts)
clean_solid(lid)

# Optional low-material test piece fits directly over the existing body's
# right side. It is not a part needed to assemble the full lid.
coupon=lid.copy();coupon.data=lid.data.copy();scene.collection.objects.link(coupon)
boolean(coupon,rect('Coupon_section',39.0,50.0,3.7,30.5,11.9,20),'INTERSECT')
finish(coupon,'Coupon_V4_1_lid_latch',case_mat,bpy.data.collections['03_FIT_COUPONS'])
coupon.hide_render=True;coupon.hide_set(True)
clean_solid(coupon)

def write_stl(o,name):
    me=o.data.copy();me.calc_loop_triangles()
    verts=[o.matrix_world@v.co for v in me.vertices]
    verts=[Vector((v.x,-v.y,-v.z)) for v in verts]
    origin=Vector([min(v[i] for v in verts) for i in range(3)])
    verts=[v-origin for v in verts]
    with (ROOT/'stl'/name).open('wb') as f:
        f.write(b'V4.1 PETG lid only | mm | flat exterior down'.ljust(80,b' '))
        f.write(struct.pack('<I',len(me.loop_triangles)))
        for t in me.loop_triangles:
            a,b,c=[verts[i] for i in t.vertices];n=(b-a).cross(c-a).normalized()
            f.write(struct.pack('<12fH',*n,*a,*b,*c,0))
    bpy.data.meshes.remove(me)

write_stl(lid,'case_lid_v4_1_petg_print_face_down.stl')
write_stl(coupon,'TEST_ONLY_v4_1_lid_latch_coupon.stl')

for name,data in protected.items():
    assert geometry(bpy.data.objects[name])==data,'Protected V4 geometry changed: '+name
raw={k:v for k,v in protected.items()}
for o in [lid,base,*spring_objects.values(),coupon]:raw[o.name]=geometry(o)
(ROOT/'validation/assembly_meshes.json').write_text(json.dumps(raw))
params={
 'revision':'V4.1 PETG lid-only replacement', 'units':'mm',
 'compatible_body':'Unmodified V4 Case_body', 'roof_thickness':2.0,
 'original_roof_thickness':1.3, 'closed_height':19.5,
 'rim_thickness':1.4, 'rim_outer_bounds':[-.05,42.35,-2.7,36.7],
 'screw_centres':bosses, 'screw_head_seat_z':16.3,
 'spring_thickness_xy':1.6,'spring_thickness_z':2.0,
 'spring_root_radius':1.2,'nominal_spring_load_span':15.0,
 'spring_roof_gap':.65,'finger_pad_stop_gap':1.0,
 'latch_tip_width_y':2.4,'latch_tip_flat_height':.6,
 'nominal_window_overlap':.4,'window_side_clearance':.3,
 'window_top_clearance_at_outer_wall':.25,'planned_outward_release_travel':.55,
 'retention':'Two exterior planar flexures engage existing V4 side release windows',
 'suggested_nozzle_mm':.4,'suggested_layer_mm':.2,
 'reported_failed_print_layer_mm':.08,'reported_failure':'Latch root cracked',
 'unchanged_objects_verified':len(protected),
 'scope':'Geometry and kinematics only; PETG strength and repeated release require physical testing.'
}
(ROOT/'design/parameters.json').write_text(json.dumps(params,indent=2)+'\n')
for o in bpy.context.selected_objects:o.select_set(False)
lid.hide_set(False);lid.hide_render=False;lid.select_set(True);bpy.context.view_layer.objects.active=lid
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'design/tracker_case_v4_1_petg_lid.blend'))
print('V4.1 LID BUILT; unchanged V4 meshes:',len(protected))
