"""Check actual exported assembly geometry for clearance, capture and insertion."""
from pathlib import Path
import json,math,numpy as np,trimesh
ROOT=Path(__file__).resolve().parent
raw=json.loads((ROOT/'validation/assembly_meshes.json').read_text())
def mesh(name):return trimesh.Trimesh(vertices=raw[name]['vertices'],faces=raw[name]['faces'],process=True)
deck=mesh('Insulating_deck');pcb=mesh('REF_PCB_40x29x1.6')
def volume(a,b):
    if np.any(np.minimum(a.bounds[1],b.bounds[1])-np.maximum(a.bounds[0],b.bounds[0])<=1e-6):return 0.
    return abs(float(trimesh.boolean.intersection([a,b],engine='manifold').volume))
results={'clearance_probes':{},'insertion_path':{},'failures':[]}
for axis in [0,1,2]:
    probes=[(-.19,False),(.19,False),(-.25,True),(.25,True)] if axis<2 else [(.14,False),(.20,True)]
    for delta,should_hit in probes:
        q=pcb.copy();shift=np.zeros(3);shift[axis]=delta;q.apply_translation(shift)
        v=volume(deck,q);key='XYZ'[axis]+f'{delta:+.2f}';results['clearance_probes'][key]=round(v,6)
        if (v>.001)!=should_hit:results['failures'].append(f'Clearance/capture {key}: {v}')
# Include populated-module envelopes and solder tails, not just bare FR4.
moving=[mesh(n) for n in raw if n.startswith('REF_') and not n.startswith(('REF_Battery','REF_Switch','REF_M2'))]
assembly=trimesh.boolean.union(moving,engine='manifold')
# Contact is allowed only at the two cammed snap noses during insertion.
allowed=[]
for x0,x1 in [(29.19,31.21),(32.19,34.21)]:
    b=trimesh.creation.box(extents=[x1-x0,.68,1.04]);b.apply_translation([(x0+x1)/2,28.97,11.05]);allowed.append(b)
mask=trimesh.boolean.union(allowed,engine='manifold')
for deg in [8,6,4,2,1,.5,0]:
    q=assembly.copy();a=math.radians(deg);c,s=math.cos(a),math.sin(a)
    T=np.eye(4);T[:3,:3]=[[1,0,0],[0,c,-s],[0,s,c]]
    T[:3,3]=[0,.10+8.8*s,8.8-8.8*c];q.apply_transform(T)
    hit=trimesh.boolean.intersection([deck,q],engine='manifold');v=abs(float(hit.volume))
    outside=0 if v<1e-6 else abs(float(trimesh.boolean.difference([hit,mask],engine='manifold').volume))
    results['insertion_path'][str(deg)]={'contact_volume_mm3':round(v,6),'outside_snap_noses_mm3':round(outside,6)}
    if outside>.001:results['failures'].append(f'Insertion contact outside noses at {deg} deg: {outside}')
# Small latch test pieces must agree with each other in assembled coordinates.
results['coupon_intersection_mm3']=volume(mesh('Coupon_PCB_rear_lock'),mesh('Coupon_PCB_tab_1p6'))
if results['coupon_intersection_mm3']>.001:results['failures'].append('PCB latch coupon collision')
results['scope']='Rigid geometry only. At insertion angles the rear noses must flex. Forces, strain, fatigue and physical print fit are not validated.'
(ROOT/'validation/retention_report.json').write_text(json.dumps(results,indent=2)+'\n')
print(json.dumps(results,indent=2));raise SystemExit(bool(results['failures']))
