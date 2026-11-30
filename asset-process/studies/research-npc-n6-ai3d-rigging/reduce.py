from pathlib import Path
import bpy,numpy as np,bmesh,json
D=Path(__file__).parent
targets=dict(body=2660,cape=245,buckler=165,glaive=355,leftarm=280,rightarm=275)
parts={}
for name,target in targets.items():
    src=np.load(D/('part-'+name+'.npz'));m=bpy.data.meshes.new(name);m.from_pydata((300*src['v']).tolist(),[],src['f'].tolist());m.update()
    o=bpy.data.objects.new(name,m);bpy.context.collection.objects.link(o)
    bpy.context.view_layer.objects.active=o
    o.data.remesh_voxel_size=1.35
    bpy.ops.object.voxel_remesh()
    m=o.data
    mod=o.modifiers.new('Collapse to native budget','DECIMATE');mod.ratio=target/(len(m.polygons)*2);mod.use_collapse_triangulate=True
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.triangulate(bm,faces=list(bm.faces));bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free()
    parts[name]=dict(v=[list(v.co/300) for v in o.data.vertices],f=[list(p.vertices) for p in o.data.polygons])
(D/'parts.json').write_text(json.dumps(parts))

