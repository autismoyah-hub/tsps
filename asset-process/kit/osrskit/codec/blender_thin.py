# run by Blender: thin a labelled mesh quickly while holding its paint borders and its fine region
import bpy, sys, numpy as np
src, dst, target = sys.argv[sys.argv.index('--') + 1:]
d = np.load(src); V, F, L, W = d['V'], d['F'], d['L'], d['W']
bpy.ops.wm.read_factory_settings(use_empty=True)
m = bpy.data.meshes.new('m'); m.from_pydata(V.tolist(), [], F.tolist()); m.update()
for i in range(int(L.max()) + 1): m.materials.append(bpy.data.materials.new(str(i)))
m.polygons.foreach_set('material_index', L.astype(np.int32))
o = bpy.data.objects.new('o', m); bpy.context.collection.objects.link(o); bpy.context.view_layer.objects.active = o
g = o.vertex_groups.new(name='w')
for w in np.unique(W): g.add(np.flatnonzero(W == w).tolist(), float(w), 'REPLACE')
q = o.modifiers.new('d', 'DECIMATE'); q.decimate_type = 'COLLAPSE'; q.ratio = min(1, int(target) / len(F)); q.vertex_group = 'w'; q.invert_vertex_group = False; q.vertex_group_factor = 1.; q.use_collapse_triangulate = True
e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles()
v = np.empty(len(e.vertices) * 3); e.vertices.foreach_get('co', v); t = np.empty(len(e.loop_triangles) * 3, np.int32); e.loop_triangles.foreach_get('vertices', t); k = np.empty(len(e.loop_triangles), np.int32); e.loop_triangles.foreach_get('material_index', k)
np.savez(dst, V=v.reshape(-1, 3), F=t.reshape(-1, 3), L=k)
