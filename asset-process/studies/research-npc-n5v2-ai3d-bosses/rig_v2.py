"""rig_v2.py: honest N7 rigging-clearance measurements (UNTESTED).  python -I -B trellis_to_osrs_v2.py rig BOSS
For pairs of parts that a Stage 4 rig must move independently it reports, on the RAW welded N7 master (high.npz), the
repaired master (prep.npz) and the shipped v2 mesh (res-v2.npz):
  gap       minimum Euclidean distance between the two parts' surface samples (game units; 0 = touching / interpenetrating)
  geo       shortest path over the surface (face graph) between the two closest faces, and geo / gap.  Parts that are
            fused share surface, so geo stays near gap; parts that only meet through the body (jaw through the hinge,
            talon through the shoulder) have geo many times the gap.
  fused     True when gap < 1.5 u, or geo < 2 x gap + 12 u.
Ignithrax also gets the jaw gape: vertical rays at x = -6, 0, +6 through the snout every 6 u of depth; a slice is OPEN
when the ray leaves the lower jaw, crosses air, and enters the upper jaw (2+ solid intervals).  gape = that air (u).
Parts are picked by the roles of prep.npz, carried to the other meshes by nearest surface samples."""
import json
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
import n5lib as N, roles_v2 as RO
HERE = Path(__file__).resolve().parent


def graph(V, F):
    c, _, _ = N.face_geom(V, F); fa, fb, _, _ = N.face_adjacency(F)
    w = np.linalg.norm(c[fa] - c[fb], axis=1) + 1e-6
    return coo_matrix((np.r_[w, w], (np.r_[fa, fb], np.r_[fb, fa])), shape=(len(F), len(F))).tocsr(), c


def pair(V, F, G, c, A, B):
    if not A.any() or not B.any():
        return dict(gap=None, note='part missing')
    pa, fa = N.surface_points(V, F[A]); pb, fb = N.surface_points(V, F[B])
    ia, ib = np.nonzero(A)[0][fa], np.nonzero(B)[0][fb]
    d, j = cKDTree(pb).query(pa); k = int(np.argmin(d)); gap = float(d[k])
    src, dst = ia[k], ib[j[k]]
    geo = float(dijkstra(G, directed=False, indices=[src], limit=4000)[0, dst])
    fused = bool(gap < 1.5 or (np.isfinite(geo) and geo < 2 * gap + 12))
    return dict(gap=round(gap, 1), geo=round(geo, 1) if np.isfinite(geo) else None,
                ratio=round(geo / max(gap, 0.1), 1) if np.isfinite(geo) else None, fused=fused,
                at=c[src].round().tolist())


def rays_z(V, F, x, y):
    a, b, cc = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    def area(p, q, r):
        return (q[:, 0] - p[:, 0]) * (r[:, 1] - p[:, 1]) - (q[:, 1] - p[:, 1]) * (r[:, 0] - p[:, 0])
    P = np.array([x, y, 0.0])[None].repeat(len(F), 0)
    w0, w1, w2 = area(b, cc, P), area(cc, a, P), area(a, b, P)
    s = w0 + w1 + w2
    inside = ((w0 >= 0) & (w1 >= 0) & (w2 >= 0) | (w0 <= 0) & (w1 <= 0) & (w2 <= 0)) & (np.abs(s) > 1e-12)
    z = (w0 * a[:, 2] + w1 * b[:, 2] + w2 * cc[:, 2])[inside] / s[inside]
    return np.sort(z)


def jaw(V, F, head):
    Fh = F[head]; ys = np.arange(-480, -340, 6.0); out = []
    for y in ys:
        best = None
        for x in (-6.0, 0.0, 6.0):
            z = rays_z(V, Fh, x, y)
            z = z[(z > 230) & (z < 400)]
            if len(z) < 2: continue
            iv = [(z[i], z[i + 1]) for i in range(0, len(z) - 1, 2)]
            if len(iv) >= 2:
                gaps = [iv[i + 1][0] - iv[i][1] for i in range(len(iv) - 1)]
                g = max(gaps)
                if best is None or g > best: best = g
        out.append(dict(y=float(y), open=best is not None and best > 2.0, gape=None if best is None else round(float(best), 1)))
    return out


def run(boss):
    W = N.WORK / boss
    p = np.load(W / 'prep.npz'); Vp, Fp, lab, reg = p['V'], p['F'], p['lab'], p['region']
    R = RO.ROLES[boss]; nl = len(R)
    meshes = {'raw_n7_master': np.load(W / 'high.npz'), 'repaired_master': p, 'shipped_v2': np.load(W / 'res-v2.npz')}
    res = {}
    for name, d in meshes.items():
        V, F = d['V'], d['F']
        L = lab if name == 'repaired_master' else N.transfer_label(Vp, Fp, lab, V, F, nl)[0]
        Rg = reg if name == 'repaired_master' else N.transfer_label(Vp, Fp, reg, V, F, 2)[0]
        G, c = graph(V, F); r = lambda k: L == R.index(k); out = {}
        if boss == 'ignithrax':
            head = Rg == 1; mouth = head & (r('mouth') | r('ember'))
            zm = np.median(c[mouth, 2]) if mouth.any() else 320
            snout = head & (c[:, 1] < -380)
            up = snout & r('ivory') & (c[:, 2] > zm); lo = snout & r('ivory') & (c[:, 2] <= zm)
            out['upper_vs_lower_fangs'] = pair(V, F, G, c, up, lo)
            upj = snout & (c[:, 2] > zm + 8) & ~r('ivory'); loj = snout & (c[:, 2] < zm - 8) & ~r('ivory')
            out['upper_vs_lower_jaw'] = pair(V, F, G, c, upj, loj)
            sl = jaw(V, F, head)
            op = [s for s in sl if s['open']]
            out['jaw_slices'] = dict(open=len(op), total=len(sl), max_gape=max([s['gape'] for s in op], default=0),
                                     open_from_y=min([s['y'] for s in op], default=None), open_to_y=max([s['y'] for s in op], default=None),
                                     slices=sl)
        else:
            head = Rg == 1; talon = r('talon') & (np.abs(c[:, 0]) > 50); chest = r('rib') | r('core') | r('ember')
            arms = ~head & (np.abs(c[:, 0]) > 165)
            for side, s in (('left', c[:, 0] < 0), ('right', c[:, 0] > 0)):
                out[f'{side}_talons_vs_ribcage'] = pair(V, F, G, c, talon & s, chest)
                out[f'{side}_talons_vs_siege_arm'] = pair(V, F, G, c, talon & s, arms & s)
            chin = head & (c[:, 2] < c[head, 2].min() + 30) & (np.abs(c[:, 0]) < 45)   # the jaw itself, not the horn ring
            out['jaw_chin_vs_ribcage'] = pair(V, F, G, c, chin, chest & (c[:, 2] > 230))
        res[name] = out
    (HERE / 'data').mkdir(exist_ok=True)
    (HERE / 'data' / f'rig-{boss}.json').write_text(json.dumps(res, indent=1, default=float))
    brief = {m: {k: (v if k != 'jaw_slices' else {kk: vv for kk, vv in v.items() if kk != 'slices'}) for k, v in o.items()} for m, o in res.items()}
    return brief
