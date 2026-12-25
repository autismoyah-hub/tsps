"""Clips of her own on the game's human skeleton (base 0). The process has no tool for this (PROCESS-NOTES 4).

A frame is {group: [x, y, z]}; a rotation unit is 360/256 degrees. `tf` is model.posed in floats, so the arms can be solved for."""
import math, shutil
from pathlib import Path
import numpy as np
from scipy.optimize import least_squares
from osrskit.asset import read_clip
from osrskit.codec import animlib as A

# groups of base 0: origins 0 root, 3 head, 5 waist, 20/23/25 her left shoulder/elbow/wrist, 28/31/33 her right
ROOT_MOVE, ROOT, HEAD, CHEST_MOVE, CHEST = 1, 2, 4, 6, 7
LSH, LEL, LWR = 22, 24, 27
RSH, REL, RWR = 30, 32, 35


def tf(V, L, base, groups):
    V = V.astype(float).copy(); idx = {l: np.flatnonzero(L == l) for l in set(L.tolist())}; none = np.zeros(0, int); piv = np.zeros(3)
    for g, val in A.transforms({'groups': {k: list(v) for k, v in groups.items()}, 'count': 57, 'base': 0, 'masks': {}}, base):
        kind = base['types'][g]; ii = np.concatenate([idx.get(l, none) for l in base['labels'][g]] or [none])
        if kind == 0:
            piv = np.array(val, float) + (V[ii].mean(0) if len(ii) else 0)
        elif kind == 1:
            V[ii] += np.array(val, float)
        elif kind == 2 and len(ii):
            P = V[ii] - piv
            for ax, (p, q) in ((2, (0, 1)), (0, (1, 2)), (1, (0, 2))):
                a = float(val[ax]) * math.tau / 256
                if not a: continue
                s, c = math.sin(a), math.cos(a); x, y = P[:, p].copy(), P[:, q].copy()
                if ax == 0: P[:, p], P[:, q] = c * x - s * y, s * x + c * y
                else: P[:, p], P[:, q] = s * y + c * x, c * y - s * x
            V[ii] = P + piv
    return V


def add(frame, extra):
    out = {k: list(v) for k, v in frame.items()}
    for g, v in extra.items():
        o = out.get(g, [0, 0, 0]); out[g] = [a + b for a, b in zip(o, v)]
    return out


def solve(V, L, base, frame, joints, residual, start=None, reg=.05):
    """Find turns for `joints` (groups) so that residual(posed) is nothing. Stays near `start`."""
    x0 = np.array([c for j in joints for c in (start or frame).get(j, [0, 0, 0])], float)
    def put(x):
        f = {k: list(v) for k, v in frame.items()}
        for i, j in enumerate(joints): f[j] = list(x[3 * i:3 * i + 3])
        return f
    r = least_squares(lambda x: np.r_[residual(tf(V, L, base, put(x))), reg * (x - x0)], x0, diff_step=1e-3)
    return put(np.rint(r.x).astype(int).tolist()), r


def write(out, frames, lengths, group, **seq):
    """A compiled clip folder the overlay takes: seq.dat and one frame file each, on the game's own base 0."""
    out = Path(out); shutil.rmtree(out, ignore_errors=True); out.mkdir(parents=True)
    base = read_clip(808)['frames'][0][1]; seen = {}; ids = []
    for f in frames:
        g = {k: [int(round(c)) for c in v] for k, v in f.items()}
        g = {k: v for k, v in g.items() if v != ([128] * 3 if base['types'][k] == 3 else [0] * 3) or base['types'][k] == 0}
        data = A.encode_frame({'base': 0, 'groups': g, 'count': 57}, base)
        if data not in seen:
            n = len(seen) + 1; seen[data] = group << 16 | n; (out / f'frame_{group}_{n}.dat').write_bytes(data)
        ids.append(seen[data])
    s = dict(frames=ids, lengths=list(lengths), priority=5, max_loops=99, restart=2)
    s.update(seq)
    (out / 'seq.dat').write_bytes(A.encode_sequence(s))
