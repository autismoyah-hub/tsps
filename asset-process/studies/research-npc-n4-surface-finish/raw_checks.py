"""raw_checks.py: two checks behind board-01 findings 1-2, written to data/raw-checks.json.  UNTESTED.
1. duplicate vertex positions inside each RAW cache model file of every real boss (does Jagex's exporter split normals?)
2. where Kragox [Strong] puts its flat-shaded faces (colour, bone label)."""
import collections, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import n4lib as N

out = dict(raw_dups={}, kragox_flat={})
for k in N.STUDY + N.EXTRA_REAL + N.OURS3:
    raws, ids = N.model_ids(k)
    dups, nv = 0, 0
    for r in raws:
        d = N.OC.decode_model(r)
        V = np.array(d['vertices'], np.int64); used = np.unique(np.array(d['faces'], np.int64)); P = V[used]
        dups += len(P) - len(np.unique(P, axis=0)); nv += len(P)
    out['raw_dups'][k] = dict(models=[str(i) for i in ids], within_part_duplicates=int(dups), used_vertices=int(nv))
    print(k, dups, nv)
m = N.client_mesh('kragox'); fl = (m['T'] == 1) & (m['A'] == 0)
h, s, l = N.hsl(m['C'])
out['kragox_flat'] = dict(
    opaque_flat_faces=int(fl.sum()), all_flat_faces=int((m['T'] == 1).sum()), faces=int(len(m['F'])),
    flat_colours=[[list(map(int, c)), n] for c, n in collections.Counter(zip(h[fl].tolist(), s[fl].tolist(), l[fl].tolist())).most_common(15)],
    flat_labels=[[int(a), n] for a, n in collections.Counter(m['L'][m['F'][fl, 0]].tolist()).most_common(10)],
    flat_mean_L=float(l[fl].mean()), smooth_mean_L=float(l[~fl & (m['A'] == 0)].mean()), flat_sat_ge6=int((fl & (s >= 6)).sum()))
print(out['kragox_flat'])
N.jdump(N.DATA / 'raw-checks.json', out)
