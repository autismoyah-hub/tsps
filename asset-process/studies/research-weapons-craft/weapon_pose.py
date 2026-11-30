"""weapon_pose.py: put an authored weapon / off-hand into the REAL bind pose and ground pose of a chosen reference.  UNTESTED.

Coordinates: game units, WORLD = (x, y_up, z), front = -z: the osrs_mesh convention (Shape.arrays() gives V in it).
Blender holds the same model as (x, z, y) / 128 (osrs_mesh.to_blender); blender_export.py maps it back.

  bind_like(V, ref_id, grip)   -> V2: our principal axes turned onto the reference's WORN axes (long, width, thin; signs
                                  chosen so the heavy end, the width skew and the handedness match), then moved so our
                                  `grip` point lands on the reference's grip point (data/weapons.json `worn.grip_point`,
                                  the foot of the hand centroid on its long axis). flip_long / flip_mid turn it end for
                                  end / over when the automatic sign is wrong: LOOK at the posed render beside the ref.
  ground_like(V, ref_id)       -> V2: the same onto the reference's INVENTORY model axes, centred where it is, lowest
                                  point at the reference's lowest point.
Both return (V2, info) with the rotation, the reference and the axis signs used. Pure numpy; no bpy.
"""
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent


def _frame(V):
    c = V.mean(0)
    X = V - c
    ev, vec = np.linalg.eigh(np.cov(X.T))
    vec = vec[:, ::-1].copy()
    P = X @ vec
    # long axis -> heavy end (wider half), mid axis -> the side with the longer reach (skew), thin = long x mid
    r = np.linalg.norm(P[:, 1:], axis=1)
    if (r[P[:, 0] > 0].mean() if (P[:, 0] > 0).any() else 0) < (r[P[:, 0] < 0].mean() if (P[:, 0] < 0).any() else 0):
        vec[:, 0] *= -1
    if np.mean(P[:, 1] ** 3) < 0:
        vec[:, 1] *= -1
    vec[:, 2] = np.cross(vec[:, 0], vec[:, 1])
    return c, vec


def _ref(ref_id, kind):
    import wlib as W
    A = W.arrays(W.worn(ref_id) if kind == 'worn' else W.ground(ref_id))
    rec = next(r for r in json.loads((W.DATA / 'weapons.json').read_text()) if r['id'] == ref_id)
    return A['V'], rec


def _turn(V, Vr, flip_long, flip_mid):
    c, f = _frame(V)
    cr, fr = _frame(Vr)
    if flip_long:
        f[:, 0] *= -1; f[:, 2] *= -1
    if flip_mid:
        f[:, 1] *= -1; f[:, 2] *= -1
    R = fr @ f.T                    # our axis k -> reference axis k
    return R, c, cr


def bind_like(V, ref_id, grip, flip_long=False, flip_mid=False):
    V = np.asarray(V, float)
    Vr, rec = _ref(ref_id, 'worn')
    R, c, cr = _turn(V, Vr, flip_long, flip_mid)
    g = (np.asarray(grip, float) - c) @ R.T
    target = np.array(rec['worn']['grip_point'], float)
    V2 = (V - c) @ R.T + (target - g)
    return V2, dict(ref=ref_id, ref_grip=target.tolist(), rotation=R.round(4).tolist(), flips=(flip_long, flip_mid))


def ground_like(V, ref_id, flip_long=False, flip_mid=False):
    V = np.asarray(V, float)
    Vr, rec = _ref(ref_id, 'ground')
    R, c, cr = _turn(V, Vr, flip_long, flip_mid)
    V2 = (V - c) @ R.T + cr
    V2[:, 1] += Vr[:, 1].min() - V2[:, 1].min()
    return V2, dict(ref=ref_id, rotation=R.round(4).tolist(), flips=(flip_long, flip_mid))


def apply(shape, V2):
    """A new osrs_mesh.Shape with the same polygons and part tags as `shape`, at the posed vertices V2
    (V2 row i = shape.v[i], as Shape.arrays() returns them)."""
    import osrs_mesh as om
    out = om.Shape()
    for f, t in zip(shape.f, shape.tag):
        out.face([tuple(float(c) for c in V2[i]) for i in f], t)
    return out
