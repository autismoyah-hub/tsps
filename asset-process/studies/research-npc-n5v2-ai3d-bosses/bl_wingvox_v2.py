"""bl_wingvox_v2.py (UNTESTED): close the handle knots of a thin, interpenetrating TRELLIS wing membrane.
blender -b --factory-startup -P bl_wingvox_v2.py -- IN.npz OUT.npz THICK VOXEL PRE_FACES
IN.npz: V, F (repaired master) and W (per-vertex 0..1 wing weight).  Solidify offsets ONLY the weighted (wing) vertices
by THICK game units (centred), so 1-2 u membranes become THICK+ u slabs that a voxel grid of VOXEL u cannot perforate;
the voxel remesh then fuses the interpenetrating sheets of the wing wrists (local Euler characteristic -197 on Ignithrax)
into one surface; COLLAPSE pre-decimates to PRE_FACES for the seam-locked QEM.  Departure from N5-R1 (no voxel remesh of a
thin-walled AI sculpt): the thin walls are thickened first, and only the wings are thickened."""
import bpy, sys, json, time
import numpy as np
a = sys.argv[sys.argv.index('--') + 1:]
src, dst, thick, vox, pre = a[0], a[1], float(a[2]), float(a[3]), int(a[4])
d = np.load(src); V, F, Wt = d['V'], d['F'], d['W']
bpy.ops.wm.read_factory_settings(use_empty=True)
m = bpy.data.meshes.new('m'); m.from_pydata(V.tolist(), [], F.tolist()); o = bpy.data.objects.new('m', m)
bpy.context.collection.objects.link(o); bpy.context.view_layer.objects.active = o; o.select_set(True)
vg = o.vertex_groups.new(name='wing')
for i, w in enumerate(Wt):
    if w > 0: vg.add([i], float(w), 'REPLACE')
log = {}; t = time.time()
s = o.modifiers.new('s', 'SOLIDIFY'); s.thickness = thick; s.offset = 0.0; s.vertex_group = 'wing'; s.thickness_vertex_group = 0.0
s.use_rim = True; s.use_even_offset = False
bpy.ops.object.modifier_apply(modifier='s')
r = o.modifiers.new('r', 'REMESH'); r.mode = 'VOXEL'; r.voxel_size = vox; r.adaptivity = 0.0
bpy.ops.object.modifier_apply(modifier='r'); log['voxel_faces'] = len(o.data.polygons)
dm = o.modifiers.new('d', 'DECIMATE'); dm.decimate_type = 'COLLAPSE'; dm.ratio = pre / max(len(o.data.polygons) * 2, 1)
dm.use_collapse_triangulate = True
bpy.ops.object.modifier_apply(modifier='d')
tr = o.modifiers.new('t', 'TRIANGULATE'); bpy.ops.object.modifier_apply(modifier='t')
me = o.data
Vo = np.array([v.co[:] for v in me.vertices]); Fo = np.array([p.vertices[:] for p in me.polygons])
np.savez(dst, V=Vo, F=Fo); log.update(faces=len(Fo), seconds=time.time() - t)
print('WINGVOX', json.dumps(log))
