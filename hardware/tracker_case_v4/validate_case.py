"""Independent STL topology and nominal assembly interference checks."""
from pathlib import Path
import json,itertools,numpy as np,trimesh
ROOT=Path(__file__).resolve().parent
result={'stl':{},'interference_mm3':{},'failures':[]}
for p in sorted((ROOT/'stl').glob('*.stl')):
    m=trimesh.load_mesh(p)
    row={'watertight':bool(m.is_watertight),'consistent_winding':bool(m.is_winding_consistent),
         'connected_bodies':len(m.split(only_watertight=False)),
         'volume_mm3':round(float(m.volume),3),'size_mm':np.round(m.extents,3).tolist()}
    result['stl'][p.name]=row
    if not (row['watertight'] and row['consistent_winding'] and row['connected_bodies']==1 and m.volume>0):
        result['failures'].append('Topology: '+p.name)
raw=json.loads((ROOT/'validation/assembly_meshes.json').read_text())
mesh={k:trimesh.Trimesh(vertices=v['vertices'],faces=v['faces'],process=True) for k,v in raw.items()}
parts=[k for k,v in raw.items() if '01_PRINT_PARTS' in v['collection']]
refs=[k for k in mesh if k.startswith('REF_') or k.startswith('CHECK_USB')]
pairs=list(itertools.combinations(parts,2))+list(itertools.product(parts,refs))
pairs += [('CHECK_Antenna_keepout',k) for k in mesh if k.startswith(('REF_Battery','REF_Switch','REF_M2'))]
checked=0
for a,b in pairs:
    x,y=mesh[a],mesh[b]
    if np.any(np.minimum(x.bounds[1],y.bounds[1])-np.maximum(x.bounds[0],y.bounds[0])<=1e-5):continue
    checked+=1
    try:
        inter=trimesh.boolean.intersection([x,y],engine='manifold')
        vol=abs(float(inter.volume))
    except Exception as e:
        result['failures'].append(f'Could not check {a}/{b}: {e}');continue
    if vol>0.001:
        result['interference_mm3'][a+' / '+b]=round(vol,5)
        result['failures'].append('Interference: '+a+' / '+b)
result['assembly_pairs_considered']=len(pairs)
result['boolean_intersections_checked']=checked
result['scope']='Nominal rigid envelopes; excludes flexible wire routing, manufacturing variation, strength and RF performance.'
(ROOT/'validation/geometry_report.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2))
raise SystemExit(bool(result['failures']))
