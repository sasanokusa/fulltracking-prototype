"""Send via MCP after build_case.py; export evaluated assembly in world mm."""
import bpy,json
from pathlib import Path
root=Path(__file__).resolve().parent
meshes={}
for o in bpy.context.scene.objects:
    if o.type!='MESH':continue
    m=o.data;m.calc_loop_triangles()
    meshes[o.name]={'vertices':[list(o.matrix_world@v.co) for v in m.vertices],
        'faces':[list(t.vertices) for t in m.loop_triangles],
        'collection':[c.name for c in o.users_collection]}
(root/'validation/assembly_meshes.json').write_text(json.dumps(meshes))
print('Exported',len(meshes),'assembly meshes in millimetres')
