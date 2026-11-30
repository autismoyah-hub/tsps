"""w1_cues.py: which spatial cues do the tonal ramps INSIDE a material family follow? (bosses + armour + weapons)
-> data/cues.json.  Cues per face: radial distance from the model centre, graph hops to the nearest face of ANOTHER
family (plate border), local concavity (mean signed dihedral to neighbours, + = in a crease), part extremity
(distance from the centroid of the face's connected same-family component, normalised), up-facing.
Pearson r of painted L with each cue inside each family (>= 5% area, >= 3 tones), area-weighted mean over families.
usage: python -I -B w1_cues.py"""
import sys
from collections import defaultdict, deque
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import w1lib as W
import surface_audit as SA


def cues(key):
    s = W.load(key); M = W.combined(s)
    if not ((M['tex'] < 0) & (M['alpha'] == 0)).any():
        return {}
    V = M['V'].astype(float); F = M['F']; col = M['colors']
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    cr = np.cross(b - a, c - a); area = np.linalg.norm(cr, axis=1) / 2
    n = cr / np.maximum(np.linalg.norm(cr, axis=1, keepdims=True), 1e-12); cen = (a + b + c) / 3
    paint = (M['tex'] < 0) & (M['alpha'] == 0) & (col < 65534) & (area > 0)
    h, sat, L = SA.hsl_split(col)
    mat, seeds = SA.materials(h[paint], sat[paint], area[paint])
    fam = -np.ones(len(F), int); fam[paint] = mat
    kk = {}; pid = np.array([kk.setdefault(tuple(p), len(kk)) for p in M['V'].tolist()])
    ed = defaultdict(list)
    for i in np.nonzero(paint)[0]:
        for u, v in ((0, 1), (1, 2), (2, 0)):
            p, q = pid[F[i][u]], pid[F[i][v]]; ed[(min(p, q), max(p, q))].append(i)
    nb = defaultdict(list)
    for fs in ed.values():
        if len(fs) == 2:
            nb[fs[0]].append(fs[1]); nb[fs[1]].append(fs[0])
    conc = np.zeros(len(F))
    for i in np.nonzero(paint)[0]:
        js = nb[i]
        if js:
            conc[i] = np.mean([np.sign(((cen[j] - cen[i]) * n[i]).sum()) * np.degrees(np.arccos(np.clip((n[i] * n[j]).sum(), -1, 1))) for j in js])
    # hops to other family
    hop = np.full(len(F), 99.0)
    dq = deque()
    for i in np.nonzero(paint)[0]:
        if any(fam[j] != fam[i] for j in nb[i]):
            hop[i] = 0; dq.append(i)
    while dq:
        i = dq.popleft()
        for j in nb[i]:
            if fam[j] == fam[i] and hop[j] > hop[i] + 1:
                hop[j] = hop[i] + 1; dq.append(j)
    # component extremity
    comp = -np.ones(len(F), int); ncomp = 0
    for i in np.nonzero(paint)[0]:
        if comp[i] >= 0: continue
        comp[i] = ncomp; st = [i]
        while st:
            x = st.pop()
            for j in nb[x]:
                if comp[j] < 0 and fam[j] == fam[i]:
                    comp[j] = ncomp; st.append(j)
        ncomp += 1
    ext = np.zeros(len(F))
    for k in range(ncomp):
        sel = comp == k
        cc = np.average(cen[sel], axis=0, weights=area[sel] + 1e-9)
        d = np.linalg.norm(cen[sel] - cc, axis=1); ext[sel] = d / max(d.max(), 1e-9)
    rad = np.linalg.norm(cen - np.average(cen[paint], axis=0, weights=area[paint]), axis=1)
    cue = dict(radial=rad, border_hops=np.minimum(hop, 12), concavity=conc, extremity=ext, up=-n[:, 1])
    res = defaultdict(list); wts = []
    Ap = area[paint].sum()
    for k in range(len(seeds)):
        sel = fam == k
        if area[sel].sum() / Ap < 0.05 or len(np.unique(L[sel])) < 3: continue
        wts.append(area[sel].sum())
        for nm, x in cue.items():
            y = x[sel]
            res[nm].append(0.0 if y.std() == 0 else float(np.corrcoef(L[sel], y)[0, 1]))
    return {nm: float(np.average(v, weights=wts)) for nm, v in res.items()} if wts else {}


if __name__ == '__main__':
    out = {}
    for k, s in W.REG.items():
        if s['cls'] == 'scenery': continue
        out[k] = dict(cls=s['cls'], grp=s['grp'], **cues(k))
    W.jdump(W.DATA / 'cues.json', out)
    for c in ('boss', 'armour', 'weapon'):
        rs = [v for v in out.values() if v['cls'] == c and v['grp'] == 'real' and 'radial' in v]
        print(c, len(rs), ' '.join(f"{nm}: med {np.median([v[nm] for v in rs]):+.2f} pos {np.mean([v[nm] > 0.1 for v in rs]):.0%} neg {np.mean([v[nm] < -0.1 for v in rs]):.0%}" for nm in ('radial', 'border_hops', 'concavity', 'extremity', 'up')))
        for k, v in out.items():
            if v['cls'] == c and v['grp'] != 'real' and 'radial' in v:
                print('   ', k, ' '.join(f"{nm}={v[nm]:+.2f}" for nm in ('radial', 'border_hops', 'concavity', 'extremity', 'up')))
