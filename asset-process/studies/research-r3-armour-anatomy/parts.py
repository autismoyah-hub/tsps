"""parts.py: component (welded separate part) inventory and height-band profiles for back gear and body/legs.
Describes anatomy only (UNTESTED).  -> data/parts.json"""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import json, pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import anatomy as A
sys.path.insert(0, _AP.fix('<ROOT>/tools'))
import osrscache

def comps(key):
    m = A.load(key)
    lab = A.weld_components(m['V'], m['F'])
    n, area, c = A.normals(m['V'], m['F'])
    out = []
    for g in range(lab.max() + 1):
        s = lab == g
        P = m['V'][np.unique(m['F'][s])]
        raws, cnt = np.unique(m['raw'][s], return_counts=True)
        top = raws[np.argsort(-cnt)][:3]
        out.append(dict(id=int(g), faces=int(s.sum()), area=round(float(area[s].sum()), 1),
                        lo=[round(float(v), 1) for v in P.min(0)], hi=[round(float(v), 1) for v in P.max(0)],
                        size=[round(float(v), 1) for v in np.ptp(P, 0)],
                        colours=[dict(raw=int(r), hsl=list(map(int, osrscache.hsl_split(int(r))))) for r in top]))
    return sorted(out, key=lambda r: -r['faces'])

def bands(key, ys):
    m = A.load(key)
    V, F = m['V'], m['F']
    box = (-50, 50, 0, 220)
    fi, fd = A.raster_front(V, F, box)
    Vs = np.c_[-V[:, 2], V[:, 1], V[:, 0]]
    si, sd = A.raster_front(Vs, F, box)
    out = {}
    for y in ys:
        r = int((box[3] - y) * A.S)
        a, b = fi[r] >= 0, si[r] >= 0
        if a.any():
            xs = np.nonzero(a)[0] / A.S + box[0]
            zs = np.nonzero(b)[0] / A.S + box[0]       # side image x = -z  -> front is at max(-z)... store both
            out[y] = dict(w=round(float(xs.max() - xs.min()), 1), d=round(float(zs.max() - zs.min()), 1) if b.any() else 0,
                          front_z=round(float(-zs.max()), 1) if b.any() else None, back_z=round(float(-zs.min()), 1) if b.any() else None)
    return out

if __name__ == '__main__':
    res = {}
    for k in A.BACK + A.BODY + ['v5body', 'v5legs']:
        if not (A.WORK / f'{k}.npz').exists():
            continue
        res[k] = dict(components=comps(k))
        if k in A.BODY or k.startswith('v5'):
            ys = range(100, 172, 2) if 'body' in k else range(16, 118, 2)
            res[k]['bands'] = bands(k, ys)
        print(k, len(res[k]['components']), [ (c['faces'], c['size']) for c in res[k]['components'][:8]])
    (A.DATA / 'parts.json').write_text(json.dumps(res, indent=1))
