"""Build two plastic fit-check boards from verified R2 manufacturing geometry.

Send through Blender MCP to an empty scene. STL coordinates are millimetres.
"""
import bpy,bmesh,json,math,struct
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parent
G=json.loads((ROOT/'source_geometry.json').read_text())
for o in list(bpy.context.scene.objects):bpy.data.objects.remove(o,do_unlink=True)
scene=bpy.context.scene
scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=.001
scene.unit_settings.length_unit='MILLIMETERS'

def prism(name,points,z0,z1):
    n=len(points);verts=[(x,y,z) for z in [z0,z1] for x,y in points]
    faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]
    faces += [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update()
    o=bpy.data.objects.new(name,me);scene.collection.objects.link(o)
    return o

def export_stl(o,path):
    me=o.data;me.calc_loop_triangles()
    with path.open('wb') as f:
        f.write(b'Tracker Bridge R2 mechanical dummy | mm'.ljust(80,b' '))
        f.write(struct.pack('<I',len(me.loop_triangles)))
        for tri in me.loop_triangles:
            a,b,c=[me.vertices[i].co for i in tri.vertices]
            normal=(b-a).cross(c-a).normalized()
            f.write(struct.pack('<12fH',*normal,*a,*b,*c,0))

material=bpy.data.materials.new('Plastic dummy - teal');material.diffuse_color=(.035,.25,.21,1)
material.use_nodes=True
bsdf=material.node_tree.nodes.get('Principled BSDF')
bsdf.inputs['Base Color'].default_value=material.diffuse_color
bsdf.inputs['Roughness'].default_value=.5
objects={}
for variant,spec in G['variants'].items():
    board=prism('Dummy_'+variant,spec.get('outline',G['outline']),0,G['thickness'])
    for h in spec.get('holes',G['holes']):
        if h['kind']=='via' and not spec['include_via']:continue
        d=spec['component_hole_diameter'] if h['kind']=='component' else h['diameter']
        points=[(h['x']+d/2*math.cos(i*math.tau/64),h['y']+d/2*math.sin(i*math.tau/64)) for i in range(64)]
        cutter=prism('Hole',points,-.1,G['thickness']+.1)
        bpy.context.view_layer.objects.active=board
        mod=board.modifiers.new('Drill','BOOLEAN');mod.operation='DIFFERENCE';mod.solver='EXACT';mod.object=cutter
        bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.data.objects.remove(cutter,do_unlink=True)
    bm=bmesh.new();bm.from_mesh(board.data)
    bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=.00001)
    bmesh.ops.dissolve_degenerate(bm,edges=bm.edges,dist=.00001)
    bmesh.ops.triangulate(bm,faces=list(bm.faces))
    bmesh.ops.dissolve_degenerate(bm,edges=bm.edges,dist=.00001)
    # Exact Boolean triangulation can leave a zero-width T-junction on a
    # circular hole chord. Split its long edge, preserving the contour.
    boundary=[e for e in bm.edges if e.is_boundary]
    remaining=set(boundary)
    while remaining:
        seed=remaining.pop();group={seed};todo=[seed]
        while todo:
            for v in todo.pop().verts:
                for e in v.link_edges:
                    if e in remaining:remaining.remove(e);group.add(e);todo.append(e)
        vv=set(v for e in group for v in e.verts)
        if len(group)!=3 or len(vv)!=3:raise RuntimeError('Unexpected open boundary')
        long=max(group,key=lambda e:(e.verts[0].co-e.verts[1].co).length)
        a,b=long.verts;c=next(v for v in vv if v not in long.verts)
        ab=b.co-a.co;t=(c.co-a.co).dot(ab)/ab.length_squared
        if not 0<t<1 or (a.co+t*ab-c.co).length>.00001:
            raise RuntimeError('Non-collinear boundary; explicit repair required')
        _,v=bmesh.utils.edge_split(long,a,t);v.co=c.co.copy()
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.00001)
    bmesh.ops.triangulate(bm,faces=list(bm.faces))
    assert all(e.is_manifold for e in bm.edges),'Open edges remain'
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(board.data);bm.free()
    board.data.materials.append(material)
    for polygon in board.data.polygons:polygon.material_index=0
    board['purpose']='Plastic fit dummy; no electrical function'
    board['variant']=variant
    export_stl(board,ROOT/spec.get('filename','tracker_bridge_r2_dummy_'+variant+'.stl'))
    objects[variant]=board

# Save one visible variant; the alternative is a separate hidden mesh.
for variant in ['nominal','imu_10p16']:
    objects[variant].hide_set(True);objects[variant].hide_render=True
bpy.ops.object.select_all(action='DESELECT')
active=objects['fdm_holes_1p3'];active.select_set(True);bpy.context.view_layer.objects.active=active
bpy.ops.object.camera_add(location=(60,-52,69))
cam=bpy.context.object;cam.name='Preview camera'
cam.rotation_euler=(Vector((20,13.5,.8))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.type='ORTHO';cam.data.ortho_scale=54;scene.camera=cam
for name,pos,energy,size in [('Key',(-25,-40,75),75000,60),('Fill',(60,25,60),35000,45)]:
    bpy.ops.object.light_add(type='AREA',location=pos);light=bpy.context.object;light.name=name
    light.data.energy=energy;light.data.size=size
    light.rotation_euler=(Vector((20,13,.8))-light.location).to_track_quat('-Z','Y').to_euler()
scene.render.engine='CYCLES';scene.cycles.samples=32;scene.cycles.use_denoising=True
scene.render.resolution_x=1100;scene.render.resolution_y=800;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG';scene.render.film_transparent=True
scene.world.color=(.15,.15,.15)
for area in bpy.context.screen.areas if bpy.context.screen else []:
    if area.type=='VIEW_3D':
        space=area.spaces.active;space.shading.type='MATERIAL'
        space.region_3d.view_distance=60;space.region_3d.view_location=(20,13.5,.8)
        space.region_3d.view_rotation=cam.rotation_euler.to_quaternion();space.region_3d.view_perspective='ORTHO'
scene['stl_units']='mm; print at 100%; thickness 1.6 mm'
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'tracker_bridge_r2_dummy.blend'))
scene.render.filepath=str(ROOT/'preview/dummy_board.png')
bpy.ops.render.render(write_still=True)
print('Saved 40 x 29 x 1.6 mm dummy board: nominal and FDM 1.3 mm hole variants.')
