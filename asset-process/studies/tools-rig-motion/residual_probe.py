"""Blender: where an action's decompose residual (rig_export's 'decompose_residual') comes from: the worst bones
and cycles.   blender -b BOSS.blend -P residual_probe.py -- ACTION [ACTION ...]"""
import sys, pathlib
sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / 'research-rig3'))
import bpy, numpy as np
import rig_blender as RB
RM = RB.RM
rig = RB.find_rig(); base, sk, A, names, verb = RB.export_base(rig)
for name in sys.argv[sys.argv.index('--') + 1:]:
    act = bpy.data.actions[name]; RB.fcurve_bag(rig, act); n = int(act['osrs_length'])
    P = RB.read_poses(rig, names, range(n + 1)); K = RM.from_blender_pose(P, np.linalg.inv(A))
    Lc = sk.locals_from_globals(K @ sk.rest); rot, tr, scl, res, det = RM.decompose(Lc)
    res = np.asarray(res); idx = np.dstack(np.unravel_index(np.argsort(-res.ravel())[:8], res.shape))[0]
    print(name, 'max', float(res.max()), 'worst (cycle, bone, residual, scale):', [(int(t), names[b], float(res[t, b]), np.round(scl[t, b], 5).tolist()) for t, b in idx])
