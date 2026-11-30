"""w1_ramps.py: HOW the tonal ramps inside one material family are laid out on real models vs ours -> data/ramps.json
Venv Python. Read-only.

Per subject, per material family with >= 5% paint area and >= 3 tones (area-weighted summary over families):
  moran      Moran's I of painted L over face adjacency inside the family (1 = smooth gradient fields,
             0 = random speckle, < 0 = checkerboard alternation)
  r_up       correlation of L with the face normal's UP component (client y is down: up = -ny)
  r_height   correlation of L with face height (up = -y)
  r_front    correlation of L with the face normal's front component (-nz)
  micro_on_smooth  share of micro boundaries (|dL| 1..8) that lie on SMOOTH surface (fold < 20 deg): tonal
             gradient painted ACROSS a continuous surface, vs on a fold
  bold_on_fold     share of bold boundaries (|dL| >= 20) that lie on a fold >= 20 deg (plate edges in the geometry)
  run        mean number of distinct L levels met walking 6 adjacency steps from a face inside the family
             (how many tones a "ramp" passes through locally)
usage: python -I -B w1_ramps.py
"""
import json, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import w1lib as W
import surface_audit as SA


def analyse(key):
    s = W.load(key)
    M = W.combined(s)
    V = M['V'].astype(float); F = M['F']; col = M['colors']; al = M['alpha']; tex = M['tex']
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    cr = np.cross(b - a, c - a); area = np.linalg.norm(cr, axis=1) / 2
    n = cr / np.maximum(np.linalg.norm(cr, axis=1, keepdims=True), 1e-12)
    cen = (a + b + c) / 3
    paint = (tex < 0) & (al == 0) & (col < 65534) & (area > 0)
    h, sat, L = SA.hsl_split(col)
    mat, seeds = SA.materials(h[paint], sat[paint], area[paint])
    fam = -np.ones(len(F), int); fam[paint] = mat
    key_ = {}
    pid = np.array([key_.setdefault(tuple(p), len(key_)) for p in M['V'].tolist()])
    ed = defaultdict(list)
    for i in np.nonzero(paint)[0]:
        f = F[i]
        for u, v in ((0, 1), (1, 2), (2, 0)):
            p, q = pid[f[u]], pid[f[v]]
            ed[(min(p, q), max(p, q))].append(i)
    nb = defaultdict(set); pairs = []
    for fs in ed.values():
        if len(fs) == 2:
            i, j = fs
            nb[i].add(j); nb[j].add(i); pairs.append((i, j))
    pairs = np.array(pairs, int) if pairs else np.zeros((0, 2), int)
    ang = np.degrees(np.arccos(np.clip((n[pairs[:, 0]] * n[pairs[:, 1]]).sum(1), -1, 1))) if len(pairs) else np.zeros(0)
    dL = np.abs(L[pairs[:, 0]] - L[pairs[:, 1]]) if len(pairs) else np.zeros(0)
    micro = (dL >= 1) & (dL <= 8); bold = dL >= 20
    out = dict(key=key, cls=s['cls'], grp=s['grp'],
               micro_on_smooth=float((micro & (ang < 20)).sum() / max(micro.sum(), 1)),
               bold_on_fold=float((bold & (ang >= 20)).sum() / max(bold.sum(), 1)))
    Ap = area[paint].sum()
    fams = []
    for k in range(len(seeds)):
        sel = np.nonzero(fam == k)[0]
        fa = area[sel].sum() / Ap
        if fa < 0.05 or len(np.unique(L[sel])) < 3:
            continue
        x = L[sel].astype(float); w = area[sel]
        xm = np.average(x, weights=w); d = x - xm
        pin = np.isin(pairs[:, 0], sel) & np.isin(pairs[:, 1], sel) if len(pairs) else np.zeros(0, bool)
        P = pairs[pin]
        idx = {f: t for t, f in enumerate(sel)}
        if len(P) < 5 or np.sum(w * d * d) == 0:
            continue
        num = sum(d[idx[i]] * d[idx[j]] for i, j in P) / len(P)
        den = np.average(d * d, weights=w)
        moran = float(num / den)
        def corr(y):
            y = np.asarray(y, float)
            if y.std() == 0: return 0.0
            return float(np.corrcoef(x, y)[0, 1])
        # local run: tones met within 6 steps
        rng = np.random.default_rng(0)
        runs = []
        for i0 in rng.choice(sel, size=min(60, len(sel)), replace=False):
            seen = {i0}; frontier = {i0}
            for _ in range(6):
                frontier = {j for i in frontier for j in nb[i] if fam[j] == k} - seen
                seen |= frontier
            runs.append(len(set(L[list(seen)].tolist())))
        fams.append(dict(area=float(fa), tones=int(len(np.unique(x))), moran=moran, r_up=corr(-n[sel, 1]),
                         r_height=corr(-cen[sel, 1]), r_front=corr(-n[sel, 2]), run=float(np.mean(runs))))
    if fams:
        wt = np.array([f['area'] for f in fams])
        for k in ('moran', 'r_up', 'r_height', 'r_front', 'run'):
            out[k] = float(np.average([f[k] for f in fams], weights=wt))
        out['r_up_abs'] = float(np.average([abs(f['r_up']) for f in fams], weights=wt))
    out['families'] = fams
    return out


if __name__ == '__main__':
    res = {}
    for k in W.REG:
        try:
            res[k] = analyse(k)
            r = res[k]
            print(f"{k:14s} {r['cls']:8s} moran={r.get('moran', float('nan')):.2f} r_up={r.get('r_up', float('nan')):+.2f} "
                  f"r_h={r.get('r_height', float('nan')):+.2f} run={r.get('run', float('nan')):.1f} "
                  f"micro_on_smooth={r['micro_on_smooth']:.2f} bold_on_fold={r['bold_on_fold']:.2f}", flush=True)
        except Exception as e:
            print(k, 'ERR', repr(e)[:200])
    W.jdump(W.DATA / 'ramps.json', res)
