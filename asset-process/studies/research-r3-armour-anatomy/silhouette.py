"""silhouette.py: front & side silhouette profiles of helms (half-width |x| and depth z-span per height), from the
orthographic rasters (front view and side view, 4 px/u).  Describes the VOLUME ARCHETYPE (bucket vs dome).  UNTESTED."""
import json, pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import anatomy as A

def profile(key):
    m = A.load(key)
    V, F = m['V'], m['F']
    box = (-30, 30, 150, 216)
    fi, _ = A.raster_front(V, F, box)
    Vs = np.c_[-V[:, 2], V[:, 1], V[:, 0]]           # side view: image x = -z (front on the left... z front is -z)
    si, _ = A.raster_front(Vs, F, box)
    out = {}
    H = fi.shape[0]
    for y in range(160, 214, 2):
        r = int((box[3] - y) * A.S)
        row = fi[r] >= 0
        rs = si[r] >= 0
        if row.any():
            xs = np.nonzero(row)[0] / A.S + box[0]
            zs = np.nonzero(rs)[0] / A.S + box[0]
            out[y] = dict(hw=round(float(max(-xs.min(), xs.max())), 1), w=round(float(xs.max() - xs.min()), 1),
                          d=round(float(zs.max() - zs.min()), 1) if rs.any() else 0, fill=round(float(row.sum() / A.S / max(xs.max() - xs.min(), .1)), 2))
    return out

if __name__ == '__main__':
    res = {}
    for k in A.HELMS:
        p = profile(k)
        ys = sorted(p)
        wmax = max(v['w'] for v in p.values())
        dmax = max(v['d'] for v in p.values())
        # wall verticality: mean width over 170..190 / max width ; neck pinch: width at 166 / max
        band = [p[y]['w'] for y in range(170, 192, 2) if y in p]
        res[k] = dict(profile=p, w_max=wmax, d_max=dmax, band_w_min_over_max=round(min(band) / max(band), 2),
                      w166_over_max=round(p.get(166, {'w': 0})['w'] / wmax, 2), w194_over_max=round(p.get(194, {'w': 0})['w'] / wmax, 2),
                      top=max(ys))
        print(k, {kk: v for kk, v in res[k].items() if kk != 'profile'})
        print('   w:', ' '.join(f"{y}:{p[y]['w']:.0f}/{p[y]['d']:.0f}" for y in ys if y % 4 == 2))
    (A.DATA / 'silhouette.json').write_text(json.dumps(res, indent=1))
