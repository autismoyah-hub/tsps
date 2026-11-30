"""label_map.py: vertex label -> body region (height/x ranges) and priority use, on real helms, bodies and legs.
-> data/labels.json (printed). Private: cache-derived."""
import sys, pathlib, json
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np, armlib as A
out = {'helm': {}, 'body': {}, 'legs': {}}
regions = {}
for key, iid, label, grp, b, l in A.REAL_HELMS:
    for slot, i in (('helm', iid), ('body', b), ('legs', l)):
        m = A.worn_real(i)
        used = np.unique(m['F'])
        vs = m['vskin'][used]; V = m['V'][used]
        out[slot][str(i)] = dict(name=A.item(i)['name'], labels={int(k): int(v) for k, v in zip(*np.unique(vs, return_counts=True))},
                                 prio={int(k): int(v) for k, v in zip(*np.unique(m['prio'], return_counts=True))})
        for lab in np.unique(vs):
            P = V[vs == lab]
            r = regions.setdefault(int(lab), dict(n=0, hmin=999, hmax=-999, xmin=999, xmax=-999, slots=set()))
            r['n'] += len(P); r['hmin'] = min(r['hmin'], P[:, 1].min()); r['hmax'] = max(r['hmax'], P[:, 1].max())
            r['xmin'] = min(r['xmin'], P[:, 0].min()); r['xmax'] = max(r['xmax'], P[:, 0].max()); r['slots'].add(slot)
for k in regions:
    regions[k]['slots'] = sorted(regions[k]['slots'])
out['regions'] = {k: regions[k] for k in sorted(regions)}
union = {s: sorted({int(l) for d in out[s].values() for l in d['labels']}) for s in ('helm', 'body', 'legs')}
out['union'] = union
A.jdump(out, A.HERE / 'data' / 'labels.json')
for s in ('helm', 'body', 'legs'):
    print(s, 'labels used by real:', union[s])
    for i, d in out[s].items():
        print('  ', d['name'], 'prio', d['prio'])
print('label regions (height, x):')
for k, r in out['regions'].items():
    print(f"  {k:4d} n{r['n']:5d} h {r['hmin']:.0f}..{r['hmax']:.0f} x {r['xmin']:.0f}..{r['xmax']:.0f} {r['slots']}")
