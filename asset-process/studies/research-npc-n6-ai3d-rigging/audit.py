from pathlib import Path
import bpy,bmesh,numpy as np,json
from mathutils.bvhtree import BVHTree
D=Path(__file__).parent
def groups(bm):
    unseen=set(bm.verts); groups=[]
    while unseen:
        group=[unseen.pop()]
        for v in group:
            for e in v.link_edges:
                w=e.other_vert(v)
                if w in unseen:
                    unseen.remove(w);group.append(w)
        groups.append(group)
    return sorted(groups,key=len,reverse=True)
def measure(bm):
    gs=groups(bm)
    return dict(vertices=len(bm.verts),triangles=len(bm.faces),components=len(gs),largest=[len(g) for g in gs[:12]],boundary=sum(e.is_boundary for e in bm.edges),nonmanifold=sum(not e.is_manifold for e in bm.edges))
out={}
for path in sorted((D.parent/'research-ai3d-hybrid-ab/raw').glob('*.glb')):
    name=path.stem.split('-')[0]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path))
    o=next(o for o in bpy.context.scene.objects if o.type=='MESH')
    bm=bmesh.new();bm.from_mesh(o.data)
    raw=measure(bm);bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-7)
    bm.normal_update();bm.verts.index_update();bm.faces.index_update()
    bm.faces.ensure_lookup_table()
    weld=measure(bm);tree=BVHTree.FromBMesh(bm)
    pairs=[(a,b) for a,b in tree.overlap(tree) if a<b and not(set(bm.faces[a].verts)&set(bm.faces[b].verts))]
    v=np.array([list(v.co) for v in bm.verts]);f=np.array([[v.index for v in p.verts] for p in bm.faces])
    ids=np.zeros(len(v),int)
    for i,g in enumerate(groups(bm)):ids[[x.index for x in g]]=i
    thick=np.full(len(f),np.nan)
    for face in bm.faces:
        start=face.calc_center_median();direction=-face.normal
        if direction.length_squared<.5:continue
        hit,n,i,dist=tree.ray_cast(start+direction*1e-5,direction)
        if hit is not None and n.dot(direction)>.25:thick[face.index]=dist+1e-5
    np.savez_compressed(D/(name+'.npz'),v=v,f=f,ids=ids,thickness=thick,pairs=np.array(pairs).reshape(-1,2),boundary=np.array([[v.index for v in e.verts] for e in bm.edges if e.is_boundary]))
    out[name]=dict(raw=raw,welded=weld,self_intersection_nonincident_pairs=len(pairs),blender=bpy.app.version_string)
    bm.free()
(D/'audit.json').write_text(json.dumps(out,indent=2))

