"""Derive dummy geometry from the R2 fabrication exports and cross-check it."""
from pathlib import Path
import json,re,hashlib
ROOT=Path(__file__).resolve().parent
PCB=ROOT.parent
M=json.loads((PCB/'design/layout_manifest.json').read_text())
files=[PCB/'manufacturing/gerbers/tracker_bridge_r2-PTH.drl',PCB/'manufacturing/gerbers/tracker_bridge_r2-Edge_Cuts.gm1',PCB/'design/layout_manifest.json',PCB/'design/tracker_bridge_r2.kicad_pcb']
tools={};holes=[];tool=None
for line in files[0].read_text().splitlines():
    m=re.fullmatch(r'T(\d+)C([\d.]+)',line)
    if m:tools[int(m[1])]=float(m[2]);continue
    m=re.fullmatch(r'T(\d+)',line)
    if m:tool=int(m[1]);continue
    m=re.fullmatch(r'X([\d.-]+)Y([\d.-]+)',line)
    if m:
        d=tools[tool];holes.append(dict(x=round(float(m[1])-50,6),y=round(-float(m[2])-50,6),diameter=d,kind='component' if d==1 else 'via'))
assert len(holes)==33
assert {(h['x'],h['y']) for h in holes if h['kind']=='component'}=={(round(v[0],6),round(v[1],6)) for v in M['pads'].values()}
def edge(a,b):return tuple(sorted([tuple(a),tuple(b)]))
segments=set();last=None
for line in files[1].read_text().splitlines():
    m=re.fullmatch(r'X(-?\d+)Y(-?\d+)D(0[12])\*',line)
    if m:
        pt=(round(int(m[1])/1e6-50,6),round(-int(m[2])/1e6-50,6))
        if m[3]=='01':segments.add(edge(last,pt))
        last=pt
assert segments=={edge(a,b) for a,b in zip(M['outline'],M['outline'][1:]+M['outline'][:1])}
old=json.loads((PCB/'references/r1_fitted_layout.json').read_text())
assert old['outline']==M['outline']
assert {k:v for k,v in M['pads'].items() if k.startswith('U1.')}=={k:v for k,v in old['pads'].items() if k.startswith('U1.')}
imu=[dict(x=round(v[0]-23.58,6),y=round(v[1]-.96,6),diameter=1,kind='component') for k,v in M['pads'].items() if k.startswith(('J1.','J4.'))]
assert len(imu)==12 and sorted({h['x'] for h in imu})==[1.42,11.58]
g=dict(board_revision='Tracker Bridge R2 / physical-fit prototype',units='mm',outline=M['outline'],thickness=1.6,holes=holes,
 variants={'nominal':dict(component_hole_diameter=1.,include_via=True),
 'fdm_holes_1p3':dict(component_hole_diameter=1.3,include_via=False),
 'imu_10p16':dict(component_hole_diameter=1.3,include_via=False,outline=[[0,0],[13,0],[13,18],[0,18]],holes=imu,filename='imu_fit_10p16mm.stl')},
 source_sha256={str(f.relative_to(PCB)):hashlib.sha256(f.read_bytes()).hexdigest() for f in files},
 source_checks='PASS: manufacturing drill/outline agree with manifest. XIAO holes and PCB outline unchanged from physically fitted R1. IMU 10.16 mm is a photo/user-measurement candidate, not a certified drawing.')
(ROOT/'source_geometry.json').write_text(json.dumps(g,indent=2)+'\n')
print('Verified R2 geometry: 32 component holes + 1 via. IMU coupon: 7 + 5 holes.')
