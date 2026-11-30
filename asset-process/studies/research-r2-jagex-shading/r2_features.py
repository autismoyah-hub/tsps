"""r2_features.py: per-face geometric cues and which of them predict where Jagex puts light and dark paint.

    P r2_features.py prep              -> work/cav/KEY.npz for every subject (then run r2_blender_cavity.py in Blender)
    P r2_features.py fit               -> data/cues.json: univariate r per cue per real model, and LEAVE-ONE-MODEL-OUT
                                          ridge fits (the weights that osrs_paint_v2 uses come from these fits)

Target: a face's painted lightness as a z-score INSIDE its material (so the base colour is not predicted, only the
pattern of light and dark across the form). Cues (all per face, y up, outward normals):
  up        normal's up component                   height     normalised height in the model
  open      cavity openness (BVH rays)              crease     share of the face's edge length on folds <= -30 deg
  ridge     share on folds >= +30 deg               fold       mean signed dihedral of its edges
  thin      shortest altitude / longest edge        size       log face area (z inside material)
  edge      graph hops to the nearest OTHER material (capped 6): trims and borders
  plate     log area of the face's plate (same material, folds < 30 deg)
  plate_up  plate-mean up component                 plate_open plate-mean openness
  light     the client's own brightness for the face (model_light.rs port, worn/NPC light)
"""
import json, math, sys
from collections import deque
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import r2lib as R
import r2_measure as RM
import r2_plates as RP

CAV = R.WORK / 'cav'
CUES = ['up', 'height', 'open', 'crease', 'ridge', 'fold', 'thin', 'size', 'edge', 'plate', 'plate_up', 'plate_open',
        'light']


def yup(M):
    V = M['V'].astype(float).copy(); V[:, 1] *= -1
    return V, M['F'][:, ::-1].copy()


def prep(key, M=None, name=None):
    if M is None:
        M = R.combined(R.subject(key)['parts'])
    V, F = yup(M)
    lit = R.light(M)
    drawn = lit['kind'] < 2
    np.savez(CAV / f'{name or key}.npz', V=V, F=F, mask=drawn, occ=drawn & (M['alpha'] < 200))


def openness(name):
    return np.nan_to_num(np.load(CAV / f'{name}.open.npy'), nan=1.0)


def hops_to_other(m, fa, fb, mat, cap=6):
    nb = [[] for _ in range(m)]
    for i, j in zip(fa, fb):
        nb[i].append(j); nb[j].append(i)
    d = np.full(m, cap, int); q = deque()
    for i in range(m):
        if mat[i] < 0: continue
        if any(mat[j] != mat[i] and mat[j] >= 0 for j in nb[i]):
            d[i] = 0; q.append(i)
    while q:
        i = q.popleft()
        for j in nb[i]:
            if mat[j] == mat[i] and d[j] > d[i] + 1:
                d[j] = d[i] + 1; q.append(j)
    return np.minimum(d, cap)


def table(key, M=None, keys=None, name=None, light_args=None):
    """per-face cue table. keys = material label per face (default: hue/sat merge of the real colours)."""
    if M is None:
        s = R.subject(key); M = R.combined(s['parts'])
        light_args = (64 + s['ambient'], 850 + 5 * s['contrast'])
    G = RM.geometry(M)
    lit = R.light(M, *(light_args or (64, 850)))
    h, sat, L = R.hsl_split(M['colors'])
    op = (lit['kind'] < 2) & (G['area'] > 0) & (M['alpha'] == 0) & (M['tex'] < 0)
    if keys is None:
        mat, seeds = RM.materials(h[op], sat[op], G['area'][op])
        matf = np.full(len(L), -1); matf[op] = mat
    else:
        u = {k: i for i, k in enumerate(sorted(set(k for k in keys if k)))}
        matf = np.array([u[k] if k else -1 for k in keys]); matf[~op] = -1
    V, F = yup(M)
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    c = V[F].mean(1)
    yv = V[np.unique(F[op])][:, 1]
    fa, fb, ln, dih = G['fa'], G['fb'], G['ln'], G['dih']
    m = len(F)
    tot = np.zeros(m); cc = np.zeros(m); cv = np.zeros(m); sd = np.zeros(m)
    for idx in (fa, fb):
        np.add.at(tot, idx, ln); np.add.at(cc, idx, ln * (dih <= -30)); np.add.at(cv, idx, ln * (dih >= 30))
        np.add.at(sd, idx, ln * dih)
    t = np.where(tot == 0, 1, tot)
    pl = RP.plates(M, G, matf, 30)
    opn = openness(name or key)
    A = G['area']
    _, inv = np.unique(pl, return_inverse=True)
    parea = np.bincount(inv, A)[inv]
    pup = (np.bincount(inv, A * n[:, 1]) / np.maximum(np.bincount(inv, A), 1e-9))[inv]
    popen = (np.bincount(inv, A * opn) / np.maximum(np.bincount(inv, A), 1e-9))[inv]
    cues = dict(up=n[:, 1], height=(c[:, 1] - yv.min()) / max(np.ptp(yv), 1e-9), open=opn, crease=cc / t, ridge=cv / t,
                fold=sd / t, thin=G['thin'], size=np.log(np.maximum(A, 1e-6)),
                edge=hops_to_other(m, fa, fb, matf).astype(float), plate=np.log(np.maximum(parea, 1e-6)),
                plate_up=pup, plate_open=popen, light=np.nanmean(np.where(np.isnan(lit['bright']), np.nan, lit['bright']), 1))
    cues['light'] = np.nan_to_num(cues['light'], nan=64.0)
    return dict(M=M, G=G, op=op, mat=matf, L=L.astype(float), h=h, s=sat, A=A, cues=cues, plate=pl, fa=fa, fb=fb,
                ln=ln, dih=dih)


def zin(x, mat, w, sel):
    z = np.zeros(len(x))
    for k in np.unique(mat[sel]):
        s = sel & (mat == k)
        mu = np.average(x[s], weights=w[s]); sd = math.sqrt(np.average((x[s] - mu) ** 2, weights=w[s]))
        z[s] = (x[s] - mu) / sd if sd > 1e-9 else 0
    return z


def design(T):
    """z-scored cue matrix and target over the main materials (>= 5% area, >= 12 faces, >= 2 tones)."""
    sel = T['op'].copy()
    Aop = T['A'][T['op']].sum()
    for k in np.unique(T['mat'][T['op']]):
        s = T['op'] & (T['mat'] == k)
        if T['A'][s].sum() < 0.05 * Aop or s.sum() < 12 or len(set(T['L'][s])) < 2:
            sel &= ~(T['mat'] == k)
    w = T['A'] + 1e-9
    X = np.column_stack([zin(T['cues'][c], T['mat'], w, sel) for c in CUES])
    y = zin(T['L'], T['mat'], w, sel)
    return X[sel], y[sel], w[sel], sel


def ridge(X, y, w, lam=0.05):
    W = w / w.mean()
    A = (X * W[:, None]).T @ X / len(y) + lam * np.eye(X.shape[1])
    return np.linalg.solve(A, (X * W[:, None]).T @ y / len(y))


def wr(a, b, w):
    a = a - np.average(a, weights=w); b = b - np.average(b, weights=w)
    d = math.sqrt(np.average(a * a, weights=w) * np.average(b * b, weights=w))
    return float(np.average(a * b, weights=w) / d) if d > 0 else 0.0


REAL_FIT = ['torva', 'oathplate', 'justiciar', 'dizana', 'tbow', 'sol', 'vorkath', 'araxxor', 'pillar']


def fit():
    tabs = {k: design(table(k)) for k in REAL_FIT}
    out = dict(cues=CUES, univariate={}, lomo={}, weights_all=None)
    for k, (X, y, w, _) in tabs.items():
        out['univariate'][k] = {c: wr(X[:, i], y, w) for i, c in enumerate(CUES)}
    # leave-one-model-out: every model's area gets equal total weight in the fit
    def pooled(excl):
        Xs, ys, ws = [], [], []
        for k, (X, y, w, _) in tabs.items():
            if k in excl: continue
            Xs.append(X); ys.append(y); ws.append(w / w.sum())
        return ridge(np.vstack(Xs), np.concatenate(ys), np.concatenate(ws))
    for k, (X, y, w, _) in tabs.items():
        beta = pooled({k})
        out['lomo'][k] = dict(r=wr(X @ beta, y, w), weights=dict(zip(CUES, map(float, beta))))
    out['weights_all'] = dict(zip(CUES, map(float, pooled(set()))))
    (R.DATA / 'cues.json').write_text(json.dumps(out, indent=1))
    print('cue        ' + ' '.join(f'{k[:6]:>7s}' for k in tabs) + '   median')
    for i, c in enumerate(CUES):
        v = [out['univariate'][k][c] for k in tabs]
        print(f'{c:10s} ' + ' '.join(f'{x:+7.2f}' for x in v) + f'   {np.median(v):+.2f}')
    print('LOMO r     ' + ' '.join(f"{out['lomo'][k]['r']:+7.2f}" for k in tabs))
    print('weights(all)', {c: round(v, 2) for c, v in out['weights_all'].items()})


if __name__ == '__main__':
    if sys.argv[1] == 'prep':
        for k in sys.argv[2:] or list(R.REAL) + list(R.OURS):
            prep(k); print('prep', k)
    elif sys.argv[1] == 'fit':
        fit()
