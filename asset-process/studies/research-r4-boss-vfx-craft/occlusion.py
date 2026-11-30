"""occlusion.py : how much of the boss's BODY the held weapon / off-hand hides, and how big it is, per yaw (pitch 128),
stand frame 0 and each attack's apex (weapon_orient.json). Weapon = faces wholly on the weapon bone(s).
  hide  = body-only silhouette pixels covered by weapon faces / body-only silhouette pixels
  size  = weapon visible pixels / body visible pixels
  wL    = area-weighted raw-paint lightness (HSL16 L, 0..127) of the weapon's faces
Writes data/occlusion.json."""
import sys, pathlib, json
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np, r4lib as R
CELL = (500, 500); YAWS = list(range(0, 2048, 256))
SUBJ = [('kaelith3', [8], [('stand', 21250, 0), ('Eclipse Cleave', 21252, None), ('Solar Nova', 21253, None)]),
        ('sol', [100, 101], [('stand', 10874, 0), ('spear', 10883, None), ('shield bash', 10885, None)])]
wo = json.loads((R.DATA / 'weapon-orient.json').read_text())
apex = {(v['key'], s['sid']): s['apex'] for v in wo.values() for s in v['seqs'].values()}
out = {}
for key, bones, seqs in SUBJ:
    m = R.M.load(key); F = m['F']
    dom = np.array([max(w, key=lambda t: t[1])[0] if w else -1 for w in m['W']])
    wf = np.all(np.isin(dom[F], bones), axis=1)
    C = m['C'] & 0xffff; area0 = None
    for role, sid, cyc in seqs:
        r = R.M.track(key, sid); pc = R.M.per_cycle(r)
        c = cyc if cyc is not None else apex[(key, sid)]
        P = r['poses'][pc[c]]; al = np.asarray(r['alphas'][pc[c]])
        zoom, aim = R.fit(key, R.pose(key, seqs[0][1], 0)[0], CELL, 0.6)
        row = {}
        for y in YAWS:
            ids = R.raster(key, P, al, y, zoom, aim, CELL, 'id')
            alb = al.copy(); alb[wf] = 255
            body = R.raster(key, P, alb, y, zoom, aim, CELL, 'id') >= 0
            isw = (ids >= 0) & wf[np.maximum(ids, 0)]
            row[y] = dict(hide=round(float((body & isw).sum() / max(body.sum(), 1)), 3),
                          size=round(float(isw.sum() / max(((ids >= 0) & ~isw).sum(), 1)), 3))
        out.setdefault(key, {})[role] = dict(cycle=int(c), per_yaw=row)
        print(f'{key:9s} {role:15s} c{c:3d} hide ' + ' '.join(f"{y}:{row[y]['hide']:.2f}" for y in YAWS) + ' | size ' + ' '.join(f"{row[y]['size']:.2f}" for y in YAWS), flush=True)
    T = R.pose(key, seqs[0][1], 0)[0][F]
    a = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1)
    out[key]['weapon_L'] = round(float((a[wf] * (C[wf] & 127)).sum() / a[wf].sum()), 1)
    out[key]['weapon_dark_share'] = round(float(a[wf & ((C & 127) < 12)].sum() / a[wf].sum()), 3)
    print(key, 'weapon paint L', out[key]['weapon_L'], 'share L<12', out[key]['weapon_dark_share'])
R.jdump(R.DATA / 'occlusion.json', out)
