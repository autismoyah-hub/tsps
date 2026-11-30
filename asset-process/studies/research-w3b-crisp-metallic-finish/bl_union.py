"""bl_union.py (Blender, headless): exact-boolean UNION of a model's shells, so no shell passes through another.

blender -b --factory-startup -P bl_union.py -- in.json out.json
in.json: V, F, color, prio, shell (per face). Face attributes ride through the Exact solver.
"""
import bpy, bmesh, json, sys

argv = sys.argv[sys.argv.index('--') + 1:]
d = json.loads(open(argv[0]).read())
objs = []
for s in sorted(set(d['shell'])):
    fs = [i for i, k in enumerate(d['shell']) if k == s]
    used = sorted({v for i in fs for v in d['F'][i]})
    remap = {v: j for j, v in enumerate(used)}
    me = bpy.data.meshes.new(f's{s}')
    me.from_pydata([d['V'][v] for v in used], [], [[remap[v] for v in d['F'][i]] for i in fs])
    for name in ('color', 'prio'):
        at = me.attributes.new(name, 'INT', 'FACE')
        at.data.foreach_set('value', [d[name][i] for i in fs])
    me.validate(); me.update()
    ob = bpy.data.objects.new(f's{s}', me)
    bpy.context.scene.collection.objects.link(ob)
    objs.append(ob)
base = objs[0]
bpy.context.view_layer.objects.active = base
for ob in objs[1:]:
    mod = base.modifiers.new('u', 'BOOLEAN')
    mod.operation = 'UNION'; mod.solver = 'EXACT'; mod.object = ob
    mod.use_self = True; mod.use_hole_tolerant = True
    bpy.ops.object.modifier_apply(modifier=mod.name)
    ob.hide_set(True)
me = base.data
bm = bmesh.new(); bm.from_mesh(me)
bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
bm.to_mesh(me); bm.free(); me.update()
col = [0] * len(me.polygons); me.attributes['color'].data.foreach_get('value', col)
pr = [0] * len(me.polygons); me.attributes['prio'].data.foreach_get('value', pr)
out = dict(V=[list(v.co) for v in me.vertices], F=[list(p.vertices) for p in me.polygons], color=col, prio=pr)
open(argv[1], 'w').write(json.dumps(out))
print('UNION', len(objs), 'shells ->', len(out['F']), 'faces')
