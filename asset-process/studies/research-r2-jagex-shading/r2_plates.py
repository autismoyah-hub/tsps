"""r2_plates.py: 'tone by plate'. Plates = regions of one material bounded by folds |dihedral| >= T degrees.
plate purity = area share of each plate's modal colour (area-weighted over plates); boundary share = share of colour-
change edge length (inside a material) that lies ON a plate boundary; plate contrast = mean |dL| between modal tones
of adjacent plates of one material. P r2_plates.py -> data/plates.json"""
import json, sys
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import r2lib as R, r2_measure as RM

def plates(M, G, matf, T):
    m = len(M['F']); parent = np.arange(m)
    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]; i = parent[i]
        return i
    fa, fb, dih = G['fa'], G['fb'], G['dih']
    join = (matf[fa] == matf[fb]) & (matf[fa] >= 0) & (np.abs(dih) < T)
    for i, j in zip(fa[join], fb[join]):
        ri, rj = find(i), find(j)
        if ri != rj: parent[ri] = rj
    return np.array([find(i) for i in range(m)])

def run(key, T=30):
    s = R.subject(key); M = R.combined(s['parts']); G = RM.geometry(M)
    lit = R.light(M)
    h, sat, L = R.hsl_split(M['colors'])
    op = (lit['kind'] < 2) & (G['area'] > 0) & (M['alpha'] == 0) & (M['tex'] < 0)
    mat, _ = RM.materials(h[op], sat[op], G['area'][op]); matf = np.full(len(L), -1); matf[op] = mat
    pl = plates(M, G, matf, T); A = G['area']
    pur_num = 0; tot = 0; modal = {}
    for p in np.unique(pl[op]):
        sel = op & (pl == p)
        c = Counter(); [c.update({int(col): a}) for col, a in zip(M['colors'][sel], A[sel])]
        col, a = c.most_common(1)[0]; modal[p] = col
        pur_num += a; tot += A[sel].sum()
    fa, fb, ln, dih = G['fa'], G['fb'], G['ln'], G['dih']
    same = (matf[fa] == matf[fb]) & (matf[fa] >= 0)
    chg = same & (M['colors'][fa] != M['colors'][fb])
    onb = pl[fa] != pl[fb]
    bshare = ln[chg & onb].sum() / max(ln[chg].sum(), 1e-9)
    adj = same & onb
    dl = [abs((modal[pl[i]] & 127) - (modal[pl[j]] & 127)) for i, j in zip(fa[adj], fb[adj])]
    nplates = len(np.unique(pl[op]))
    sizes = np.bincount(np.unique(pl[op], return_inverse=True)[1], A[op])
    return dict(name=s['name'], T=T, purity=float(pur_num / tot), boundary_share=float(bshare),
                plate_contrast=float(np.average(dl, weights=ln[adj])) if dl else 0.0,
                plates=int(nplates), faces_per_plate=float(op.sum() / nplates),
                big_plate_area=float(sizes[sizes >= 0.02 * sizes.sum()].sum() / sizes.sum()))

if __name__ == '__main__':
    out = {}
    for k in sys.argv[1:] or list(R.REAL) + list(R.OURS):
        out[k] = {T: run(k, T) for T in (20, 35)}
        a, b = out[k][20], out[k][35]
        print(f"{a['name'][:32]:32s} T20 purity {a['purity']:.2f} bshare {a['boundary_share']:.2f} contrast {a['plate_contrast']:4.1f} f/plate {a['faces_per_plate']:5.1f} | "
              f"T35 purity {b['purity']:.2f} bshare {b['boundary_share']:.2f} contrast {b['plate_contrast']:4.1f} f/plate {b['faces_per_plate']:5.1f}")
    (R.DATA / 'plates.json').write_text(json.dumps(out, indent=1))
