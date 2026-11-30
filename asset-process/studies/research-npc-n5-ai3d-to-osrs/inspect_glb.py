import bpy,sys,json,bmesh
from pathlib import Path
from mathutils import Vector
B=Path(__file__).resolve().parent
RAW=B.parent/'research-ai3d-hybrid-ab/raw'
out={}
for k in ('ignithrax','valkyrion','charybdon'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(RAW/f'{k}-trellis2.glb'))
    obs=[o for o in bpy.data.objects if o.type=='MESH']
    d=dict(objects=[])
    for o in obs:
        m=o.data
        bm=bmesh.new();bm.from_mesh(m)
        bm.verts.ensure_lookup_table()
        ws=[o.matrix_world@v.co for v in bm.verts]
        lo=[min(p[i] for p in ws) for i in range(3)];hi=[max(p[i] for p in ws) for i in range(3)]
        nm=sum(1 for e in bm.edges if not e.is_manifold);bd=sum(1 for e in bm.edges if e.is_boundary)
        # loose parts
        seen=set();parts=[]
        for v in bm.verts:
            if v.index in seen:continue
            st=[v];seen.add(v.index);n=0
            while st:
                x=st.pop();n+=1
                for e in x.link_edges:
                    y=e.other_vert(x)
                    if y.index not in seen:seen.add(y.index);st.append(y)
            parts.append(n)
        parts.sort(reverse=True)
        mats=[]
        for mat in m.materials:
            info=dict(name=mat.name if mat else None,images=[])
            if mat and mat.use_nodes:
                for n in mat.node_tree.nodes:
                    if n.type=='TEX_IMAGE' and n.image:info['images'].append([n.image.name,list(n.image.size),[l.to_socket.name for l in n.outputs[0].links]])
            mats.append(info)
        d['objects'].append(dict(name=o.name,verts=len(m.vertices),faces=len(m.polygons),tris=sum(len(p.vertices)-2 for p in m.polygons),
            uv=[u.name for u in m.uv_layers],colattr=[a.name for a in m.color_attributes],lo=lo,hi=hi,nonmanifold=nm,boundary=bd,parts=len(parts),biggest=parts[:8],
            matrix=[list(r) for r in o.matrix_world],mats=mats,parent=o.parent.name if o.parent else None))
        bm.free()
    out[k]=d
(B/'glb-inspect.json').write_text(json.dumps(out,indent=1))
