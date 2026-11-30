"""n2seg.py: automatic region template for prototypes that carry no region tags.  STATUS: UNTESTED.

The template works on face centroids in the normalised body frame (creature facing -z):
    f  = 0 rear .. 1 front (snout / face),  hn = 0 ground .. 1 top,  axn = |x - centre| / half width.
Its agreement with the hand-written regions of the real bosses is measured by n2_segcheck.py
(data/seg-agreement.json) and printed on board 04; use a region file (--regions) whenever the agreement for the
family is low.  Optional sculptkit tags refine it: 'membrane' -> wing, 'tooth' / 'mouth' -> jaw, 'weapon' -> weapon,
'cape' / 'cloth' -> cape.
"""
import numpy as np

COARSE = {'skull': 'head', 'jaw': 'head', 'horns': 'head', 'head': 'head', 'neck': 'neck', 'torso': 'torso',
          'foreleg': 'limb', 'hindleg': 'limb', 'arm': 'limb', 'leg': 'limb', 'wing': 'wing', 'tail': 'tail',
          'weapon': 'weapon', 'cape': 'cape', 'carapace': 'torso', 'other': 'other'}


def frame(V, F):
    used = np.unique(F); U = V[used]
    lo, hi = U.min(0), U.max(0)
    C = V[F].mean(1)
    f = 1 - (C[:, 2] - lo[2]) / max(hi[2] - lo[2], 1e-9)
    hn = (C[:, 1] - lo[1]) / max(hi[1] - lo[1], 1e-9)
    cx = np.median(C[:, 0])
    axn = np.abs(C[:, 0] - cx) / max((hi[0] - lo[0]) / 2, 1e-9)
    return f, hn, axn


def template(V, F, family, tags=None):
    V = np.asarray(V, float); F = np.asarray(F, np.int64)
    f, hn, axn = frame(V, F)
    R = np.full(len(F), 'torso', dtype=object)
    if family == 'dragon':
        R[f < 0.28] = 'tail'
        R[(f >= 0.70) & (f < 0.84)] = 'neck'
        R[(hn < 0.30) & (axn >= 0.12) & (f >= 0.28)] = np.where(f[(hn < 0.30) & (axn >= 0.12) & (f >= 0.28)] >= 0.5, 'foreleg', 'hindleg')
        R[(axn >= 0.42) & (hn >= 0.30)] = 'wing'
        R[(hn >= 0.75) & (f < 0.75) & (axn >= 0.15)] = 'wing'
        head = f >= 0.84
        R[head] = 'skull'
        if head.any():
            hh = hn[head]; h0, h1 = hh.min(), hh.max()
            jaw = head & (hn < h0 + 0.33 * (h1 - h0))
            R[jaw] = 'jaw'
    elif family == 'monster':
        R[(hn < 0.32) & (f < 0.55)] = 'leg'
        R[(f >= 0.45) & (axn >= 0.35) & (hn < 0.85)] = 'arm'
        R[(f < 0.15) & (hn < 0.6) & (axn < 0.3)] = 'tail'
        R[(f >= 0.78) & (hn >= 0.40) & (axn < 0.35)] = 'head'
    elif family == 'humanoid':
        R[hn < 0.47] = 'leg'
        R[(hn >= 0.45) & (hn < 0.86) & (axn >= 0.33)] = 'arm'
        R[(hn >= 0.84) & (axn < 0.30)] = 'head'
    if tags is not None:
        T = np.asarray(tags, dtype=object)
        R[np.isin(T, ('membrane',))] = 'wing'
        R[np.isin(T, ('tooth', 'mouth')) & np.isin(R, ('skull', 'head', 'jaw', 'neck'))] = 'jaw' if family == 'dragon' else 'head'
        R[np.isin(T, ('weapon',))] = 'weapon'
        R[np.isin(T, ('cape', 'cloth'))] = 'cape'
    return R


def agreement(R_true, R_auto):
    a = np.array([COARSE.get(x, x) for x in R_true]); b = np.array([COARSE.get(x, x) for x in R_auto])
    keep = a != 'other'
    return float((a[keep] == b[keep]).mean()), {r: float((b[keep][a[keep] == r] == r).mean()) for r in sorted(set(a[keep].tolist()))}
