"""Blender: deformed mesh of chosen actions at chosen cycles -> npz (vertices game units, faces, face colours) for
sheet.py.   blender -b BOSS.blend --python-exit-code 1 -P dump_frames.py -- OUT.npz ACTION:c,c,c [ACTION:...]"""
import sys, pathlib
sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / 'research-rig3'))
import bpy, numpy as np
import rig_blender as RB
a = sys.argv[sys.argv.index('--') + 1:]
rig = RB.find_rig(); U = RB.RM.UNIT
if rig.animation_data is None: rig.animation_data_create()
ob = RB.mesh_objects()[0]; me0 = ob.data
F = np.array([list(p.vertices) for p in me0.polygons], dtype=object)
tris = []; cols = []
for p in me0.polygons:
    m = me0.materials[p.material_index]; c = tuple(m.diffuse_color[:3])
    vs = list(p.vertices)
    for k in range(1, len(vs) - 1): tris.append((vs[0], vs[k], vs[k + 1])); cols.append(c)
out = dict(tris=np.array(tris), cols=np.array(cols))
for spec in a[1:]:
    name, _, cs = spec.partition(':'); act = bpy.data.actions[name]; RB.fcurve_bag(rig, act)
    cyc = [int(c) for c in cs.split(',')]
    V = []
    for c in cyc:
        bpy.context.scene.frame_set(c); dg = bpy.context.evaluated_depsgraph_get(); ev = ob.evaluated_get(dg); me = ev.to_mesh()
        V.append(np.array([(ob.matrix_world @ v.co)[:] for v in me.vertices]) * U); ev.to_mesh_clear()
    out[f'{name}__V'] = np.array(V); out[f'{name}__c'] = np.array(cyc)
np.savez_compressed(a[0], **out); print('dumped', a[0])
