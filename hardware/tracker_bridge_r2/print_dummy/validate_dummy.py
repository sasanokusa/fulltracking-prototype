"""Check the actual exported STL dimensions, topology and drill loops."""
from pathlib import Path
import json,math
import numpy as np,trimesh,networkx as nx
ROOT=Path(__file__).resolve().parent
G=json.loads((ROOT/'source_geometry.json').read_text())
report={}
for variant,spec in G['variants'].items():
    name=spec.get('filename','tracker_bridge_r2_dummy_'+variant+'.stl')
    m=trimesh.load_mesh(ROOT/name)
    assert m.is_watertight and m.is_winding_consistent and m.volume>0,name
    assert len(m.split(only_watertight=False))==1,name
    outline=np.array(spec.get('outline',G['outline']))
    expected_bounds=[[*outline.min(axis=0),0],[*outline.max(axis=0),G['thickness']]]
    assert np.allclose(m.bounds,expected_bounds,atol=1e-5),m.bounds
    # Vertical faces intersecting the bottom plane give independent hole loops.
    graph=nx.Graph()
    for face in m.faces[np.abs(m.face_normals[:,2])<1e-5]:
        bottom=[int(v) for v in face if abs(m.vertices[v,2])<1e-5]
        if len(bottom)==2:graph.add_edge(*bottom)
    loops=[m.vertices[list(ids),:2] for ids in nx.connected_components(graph)]
    holes=[p for p in loops if np.ptp(p,axis=0).max()<2]
    expected=[h for h in spec.get('holes',G['holes']) if h['kind']=='component' or spec['include_via']]
    assert len(loops)==len(expected)+1 and len(holes)==len(expected)
    errors=[];matched=set()
    for h in expected:
        c=np.array([h['x'],h['y']]);diam=spec['component_hole_diameter'] if h['kind']=='component' else h['diameter']
        index=min(range(len(holes)),key=lambda i:np.linalg.norm((holes[i].min(axis=0)+holes[i].max(axis=0))/2-c))
        assert index not in matched;matched.add(index)
        p=holes[index];err=float(np.linalg.norm((p.min(axis=0)+p.max(axis=0))/2-c))
        assert err<1e-4
        assert np.allclose(np.ptp(p,axis=0),diam,atol=1e-4)
        # Boolean triangulation can introduce points along a polygon chord.
        radial=np.linalg.norm(p-c,axis=1)
        assert np.all(radial<=diam/2+1e-4)
        assert np.all(radial>=diam/2*math.cos(math.pi/64)-1e-4)
        errors.append(err)
    assert m.euler_number==2-2*len(expected)
    report[name]={'size_mm':np.round(m.extents,6).tolist(),'watertight':True,'single_body':True,
        'correct_face_winding':True,'holes':len(holes),'max_hole_center_error_mm':max(errors),
        'component_hole_diameter_mm':spec['component_hole_diameter'],
        'volume_mm3':round(float(m.volume),3)}
(ROOT/'validation/stl_report.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
