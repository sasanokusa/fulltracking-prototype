"""Independent geometric, release-envelope and layer-support checks.

This does not model PETG material, toolpaths, bonding, fatigue or print accuracy.
"""
from pathlib import Path
import json,hashlib,math,warnings
import numpy as np,trimesh,manifold3d as md
warnings.filterwarnings('ignore',category=RuntimeWarning,module='trimesh')
ROOT=Path(__file__).resolve().parent
OLD=ROOT.parent/'tracker_case_v4'
report={'failures':[],'stl':{},'collisions_mm3':{},'release':{},'layer_sections':{}}
def require(ok,msg):
    if not ok:report['failures'].append(msg)
raw=json.loads((ROOT/'validation/assembly_meshes.json').read_text())
old_raw=json.loads((OLD/'validation/assembly_meshes.json').read_text())
mesh={k:trimesh.Trimesh(vertices=v['vertices'],faces=v['faces'],process=True) for k,v in raw.items()}
def intersects(a,b):
    if np.any(np.minimum(a.bounds[1],b.bounds[1])-np.maximum(a.bounds[0],b.bounds[0])<=1e-6):return 0.0
    return abs(float(trimesh.boolean.intersection([a,b],engine='manifold').volume))
def manifold(m):
    return md.Manifold(md.Mesh(vert_properties=np.asarray(m.vertices,dtype=np.float32),tri_verts=np.asarray(m.faces,dtype=np.uint32)))
hashes=json.loads((ROOT/'validation/original_v4_sha256.json').read_text())
for p,h in hashes.items():require(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h,'Changed original file: '+p)
unchanged=[]
for k,v in raw.items():
    if k in old_raw:
        ok=v['vertices']==old_raw[k]['vertices'] and v['faces']==old_raw[k]['faces']
        require(ok,'Changed original reference mesh: '+k)
        if ok:unchanged.append(k)
report['original_files_unchanged']=not any(s.startswith('Changed original file:') for s in report['failures'])
report['unchanged_mesh_count']=len(unchanged)

for p in sorted((ROOT/'stl').glob('*.stl')):
    m=trimesh.load_mesh(p)
    row={'watertight':bool(m.is_watertight),'consistent_winding':bool(m.is_winding_consistent),
         'connected_solids':len(m.split(only_watertight=False)),
         'size_mm':np.round(m.extents,4).tolist(),'volume_mm3':round(float(m.volume),3)}
    report['stl'][p.name]=row
    require(row['watertight'] and row['consistent_winding'] and row['connected_solids']==1 and m.volume>0,'Bad STL: '+p.name)
    if p.name.startswith('case_body_'):
        # Original shell regions are unchanged; the new hardware features are
        # checked in the extracted full-height corner coupon below.
        continue
    shoulder_z=3.15 if p.name=='TEST_ONLY_FORK_corner_body.stl' else 2.0
    mf=manifold(m)
    for h in (.08,.2):
        prev=None;floating=[];overhang=[];layers=0
        for z in np.arange(h/2,m.bounds[1,2],h):
            cur=mf.slice(float(z));layers+=1
            if prev is not None:
                for island in cur.decompose():
                    if island.area()>.01 and (island ^ prev).area()<1e-5:
                        floating.append({'z':round(float(z),4),'area':round(island.area(),5)})
                # 45-degree growth plus 0.03 mm numerical allowance.
                excess=(cur-prev.offset(h+.03)).area()
                if excess>.05:overhang.append({'z':round(float(z),4),'area':round(excess,5)})
            prev=cur
        # The original M2 recess shoulder is a short radial bridge, below 1 mm.
        other=[x for x in overhang if abs(x['z']-shoulder_z)>h*1.1]
        row={'layers_sampled':layers,'floating_islands':floating,
             'overhang_sections_beyond_45deg':overhang,
             'overhangs_outside_m2_recess_shoulder':other}
        report['layer_sections'][p.name+' @ '+str(h)+' mm']=row
        require(not floating,'Floating print island: '+p.name+' @ '+str(h))
        require(not other,'Unexpected unsupported expansion: '+p.name+' @ '+str(h))
print('Topology, preservation and layer-section checks complete.',flush=True)

lid=mesh['Case_lid_V4_3_FORK'];body=mesh['Case_body_FORK'];base=mesh['CHECK_LID_RIGID_BASE']
refs=[k for k in mesh if k in ('Case_body_FORK','Insulating_deck') or (k.startswith(('REF_','CHECK_USB')) and not k.startswith('REF_M2')) or k.startswith('FORK_REF_M2')]
for k in refs:
    vol=intersects(lid,mesh[k])
    if vol>1e-3:report['collisions_mm3'][k]=round(vol,5)
require(not report['collisions_mm3'],'Assembled interference')
report['nominal_pairs_checked']=len(refs)

# Check the four lower cylindrical locators and M2 head seats against V4.
original=trimesh.Trimesh(vertices=old_raw['Case_lid']['vertices'],faces=old_raw['Case_lid']['faces'],process=True)
# Compare complete XY projections, including rounded corners and screw ears.
new_projection=manifold(lid).project();old_projection=manifold(original).project()
new_projection=md.CrossSection(new_projection.to_polygons(),md.FillRule.Positive)
old_projection=md.CrossSection(old_projection.to_polygons(),md.FillRule.Positive)
outside_area=float((new_projection-old_projection).area())
report['xy_area_outside_original_lid_mm2']=outside_area
require(outside_area<1e-3,'New protrusion outside original lid footprint')
locator_differences=[]
for x,y in [(-3.7,-.9),(46,-.9),(-3.7,36.2),(46,36.2)]:
    region=trimesh.creation.cylinder(radius=3.0,height=2.5,sections=64)
    region.apply_translation((x,y,16.0))
    a=trimesh.boolean.intersection([original,region],engine='manifold')
    b=trimesh.boolean.intersection([lid,region],engine='manifold')
    delta=(manifold(a)-manifold(b)).volume()+(manifold(b)-manifold(a)).volume()
    locator_differences.append(float(delta))
# Locator changes are intentional in this fork. Main remains unchanged.
report['intentional_locator_changes_vs_V4_mm3']=locator_differences

def bent_arm(side,travel):
    m=mesh['CHECK_LID_SPRING_'+side.upper()].copy()
    y=m.vertices[:,1]
    t=np.clip((y-8)/15,0,1)
    shape=t*t*(3-t)/2
    shape=np.where(y>23,1+1.5*(y-23)/15,shape)
    m.vertices[:,0]+=(-1 if side=='right' else 1)*travel*shape
    return m

retention={}
for dz in (.15,.25,.35,.5):
    volumes=[]
    for side in ('left','right'):
        m=bent_arm(side,0);m.apply_translation((0,0,dz));volumes.append(intersects(m,body))
    retention[str(dz)]=[round(v,6) for v in volumes]
require(all(v>1e-3 for v in retention['0.5']),'Hooks do not retain against upward motion')
report['release']['unreleased_lift_contacts_mm3']=retention

release_collisions=[]
for side in ('left','right'):
    moving=bent_arm(side,.65)
    for dz in np.arange(0,7.01,.25):
        m=moving.copy();m.apply_translation((0,0,dz))
        for k in refs:
            if k.startswith(('REF_M2','FORK_REF_M2')):continue
            v=intersects(m,mesh[k])
            if v>1e-3:release_collisions.append({'side':side,'part':k,'lift':float(dz),'volume':v})
# Pressing inward while seated must also be clear of all unchanged parts.
for side in ('left','right'):
    for travel in np.arange(0,.651,.05):
        moving=bent_arm(side,float(travel))
        for k in refs:
            if k.startswith(('REF_M2','FORK_REF_M2')):continue
            v=intersects(moving,mesh[k])
            if v>1e-3:release_collisions.append({'phase':'press','side':side,'part':k,'travel':float(travel),'volume':v})
for dz in np.arange(0,7.01,.25):
    m=base.copy();m.apply_translation((0,0,dz))
    for k in refs:
        if k.startswith(('REF_M2','FORK_REF_M2')):continue # screws are removed before opening
        v=intersects(m,mesh[k])
        if v>1e-3:release_collisions.append({'part':k,'lift':float(dz),'volume':v})
require(not release_collisions,'Released lid path collides')
report['release']['inward_latch_travel_mm']=.65
report['release']['lift_range_mm']=[0,7]
report['release']['lift_step_mm']=.25
report['release']['path_collisions']=release_collisions

# Only the free arm is tested against the fixed guard: root overlap is intentional.
region=trimesh.creation.box(extents=[80,30,40]);region.apply_translation((21,24,15)) # y>=9
stop={}
for travel in (.65,1.05):
    vals=[]
    for side in ('left','right'):
        free=trimesh.boolean.intersection([bent_arm(side,travel),region],engine='manifold')
        vals.append(intersects(free,base))
    stop[str(travel)]=[round(v,6) for v in vals]
require(max(stop['0.65'])<1e-3,'Inner roof stop prevents normal release travel')
require(min(stop['1.05'])>1e-3,'Inner roof fails to limit over-travel')
report['release']['inner_roof_stop_contacts_mm3']=stop
report['release']['method']='Prescribed small-deflection cantilever envelope; not structural FEA or force measurement.'
# Verify that fork changes do not leak into the case interior or the latches.
main_raw=json.loads((ROOT.parent/'tracker_case_v4_3_main/validation/assembly_meshes.json').read_text())
def raw_mesh(d):return trimesh.Trimesh(vertices=d['vertices'],faces=d['faces'],process=True)
zones=[]
for x,y in [(-3.7,-.9),(46,-.9),(-3.7,36.2),(46,36.2)]:
    q=trimesh.creation.cylinder(radius=4.2,height=22,sections=64);q.apply_translation((x,y,10));zones.append(manifold(q))
zone=zones[0]
for q in zones[1:]:zone=zone+q
old_body=manifold(mesh['Case_body']);new_body=manifold(body)
body_delta=(old_body-new_body)+(new_body-old_body)
body_outside=float((body_delta-zone).volume())
require(body_outside<1e-3,'Fork altered body outside fastener corners')
main_lid=manifold(raw_mesh(main_raw['Case_lid_V4_3_MAIN']));new_lid=manifold(lid)
mark=trimesh.creation.box(extents=[24,8,1]);mark.apply_translation((29,28,17.55))
lid_delta=(main_lid-new_lid)+(new_lid-main_lid)
lid_outside=float((lid_delta-(zone+manifold(mark))).volume())
require(lid_outside<1e-3,'Fork altered main lid outside corners/revision marking')
report['fork_scope']={'body_change_outside_fastener_corners_mm3':body_outside,'lid_change_outside_fastener_corners_and_mark_mm3':lid_outside,'paired_body_required':True}
report['fastener_geometry']={'through_AF_mm':2.8,'head_AF_mm':4.8,'male_locator_AF_mm':5.0,'female_locator_AF_mm':5.8,'flat_clearance_mm':.4,'head_seat_z_mm':17.5,'nut_pocket_top_z_mm':3.15,'hardware_shift_z_mm':1.2,'hardware':'Existing M2x16; both screw and nut shifted up1.2mm'}
report['scope']='Nominal geometry and layer sections only. No slicer toolpaths, extrusion quality, anisotropic material model, fatigue or physical fit testing.'
(ROOT/'validation/lid_validation_report.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2),flush=True)
raise SystemExit(bool(report['failures']))
