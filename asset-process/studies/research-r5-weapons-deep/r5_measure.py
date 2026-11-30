"""Part B: forensic structural + colour-economy teardown of revision-239 endgame weapons / off-hands (+ Caldera).
Read-only use of the cache via research-weapons-craft/wlib.py. Writes data/measure.json, data/*.npz (private).
Everything derived here is a measurement; every RULE made from it is UNTESTED until the owner judges an asset.

Coordinates: WORLD (x, y_up, z), front = -z, bind pose (wlib.arrays).  Python: adapter venv, -I -B.
"""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import sys, json, math
from pathlib import Path
from collections import Counter, defaultdict
import numpy as np

R5 = Path(__file__).resolve().parent
sys.path[:0] = [str(R5), _AP.fix(r'<ROOT>\tools'), str(R5.parent / 'research-weapons-craft')]
import wlib as W
import osrscache as O

DATA = R5 / 'data'; DATA.mkdir(exist_ok=True)
CAL = Path(_AP.fix(r'<ROOT>\render\weapon-caldera-bow-final\male-worn.bin'))
FIX = R5 / 'models/caldera-r5fix-male-worn.bin'

ITEMS = [  # key, label, class, source
    ('scythe', 'Scythe of vitur 22325', '2h', 22325), ('soulreaper', 'Soulreaper axe 28338', '2h', 28338),
    ('shadow', "Tumeken's shadow 27275", '2h', 27275), ('maul', 'Elder maul 21003', '2h', 21003),
    ('fang', "Osmumten's fang 26219", '1h', 26219), ('rapier', 'Ghrazi rapier 22324', '1h', 22324),
    ('saeldor', 'Blade of saeldor 23995', '1h', 23995), ('voidwaker', 'Voidwaker 27690', '1h', 27690),
    ('ely', 'Elysian spirit shield 12817', 'shield', 12817), ('dfw', 'Dragonfire ward 22002', 'shield', 22002),
    ('buckler', 'Twisted buckler 21000', 'shield', 21000), ('elidinis', "Elidinis' ward (f) 27251", 'shield', 27251),
    ('avernic', 'Avernic defender 22322', 'shield', 22322),
    ('tbow', 'Twisted bow 20997', 'bow', 20997), ('bowfa', 'Bow of faerdhinen 25865', 'bow', 25865),
    ('venator', 'Venator bow 27610', 'bow', 27610),
    ('caldera', 'Caldera Ash-Wing Bow (Sitting i)', 'bow', CAL),
]


def load(src):
    m = W.from_bin(src) if isinstance(src, Path) else W.worn(src)
    A = W.arrays(m)
    keep = A['alpha'] < 254
    return m, A, keep


def weld(V):
    _, vid = np.unique(np.round(V, 3), axis=0, return_inverse=True)
    return vid.ravel()


def face_normals(V, F):
    t = V[F]
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    a = np.linalg.norm(n, axis=1)
    return n / np.maximum(a, 1e-12)[:, None], a / 2


def edges(F, vid):
    ed = defaultdict(list)
    for fi, f in enumerate(F):
        for i in range(3):
            a, b = vid[f[i]], vid[f[(i + 1) % 3]]
            ed[(min(a, b), max(a, b))].append(fi)
    return ed


def union_find(n, pairs):
    p = list(range(n))

    def find(x):
        while p[x] != x:
            p[x] = p[p[x]]; x = p[x]
        return x
    for i, j in pairs:
        ri, rj = find(i), find(j)
        if ri != rj: p[ri] = rj
    lab = np.array([find(i) for i in range(n)])
    return np.unique(lab, return_inverse=True)[1]


def colour_economy(A, keep):
    """Colour economy & planar discipline."""
    V = A['V']; F = A['F'][keep]; col = A['col'][keep]; h, s, l = A['h'][keep], A['s'][keep], A['l'][keep]
    n, area = face_normals(V, F)
    vid = weld(V)
    ed = edges(F, vid)
    pairs_plane, pairs_colour = [], []
    fold_change = flat_change = fold_n = flat_n = 0
    elen_change_flat = elen_flat = 0.0
    for (a, b), lst in ed.items():
        if len(lst) != 2: continue
        i, j = lst
        ang = math.degrees(math.acos(max(-1.0, min(1.0, float(n[i] @ n[j])))))
        L = 1.0
        diff = col[i] != col[j]
        if ang < 3.0:
            pairs_plane.append((i, j)); flat_n += 1; flat_change += diff
        elif ang >= 15.0:
            fold_n += 1; fold_change += diff
        if not diff: pairs_colour.append((i, j))
    plane = union_find(len(F), pairs_plane)
    region = union_find(len(F), pairs_colour)
    # planes: area, colour purity
    P = []
    for g in range(plane.max() + 1):
        s_ = plane == g
        a = area[s_].sum()
        cc = Counter()
        for c, aa in zip(col[s_], area[s_]): cc[int(c)] += aa
        P.append((a, max(cc.values()) / max(a, 1e-9), len(cc), int(s_.sum())))
    P = np.array(P)
    tot = area.sum()
    big = P[P[:, 3] >= 2]                       # panels made of >= 2 triangles (real planes, not lone tris)
    ra = np.array([area[region == g].sum() for g in range(region.max() + 1)])
    # colour families: (h, s) merged; lightness levels per family
    fam = defaultdict(set)
    for hh, ss, ll in zip(h, s, l): fam[(int(hh), int(ss))].add(int(ll))
    mats, seeds = W.materials(h, s, area)
    per_mat = []
    for k, (sh, ss) in enumerate(seeds):
        sel = mats == k
        per_mat.append(dict(hs=[int(sh), int(ss)], area=float(area[sel].sum() / tot),
                            colours=int(len(set(col[sel].tolist()))), L=sorted(set(l[sel].tolist()))))
    return dict(
        faces=int(len(F)), colours=int(len(set(col.tolist()))), families=int(len(seeds)),
        colours_per_family=round(len(set(col.tolist())) / max(len(seeds), 1), 2),
        planes=int(plane.max() + 1), panels_2plus=int(len(big)),
        panel_mean_area=round(float(big[:, 0].mean()) if len(big) else 0.0, 1),
        panel_area_share=round(float(big[:, 0].sum() / tot), 3),
        top5_panel_share=round(float(np.sort(P[:, 0])[::-1][:5].sum() / tot), 3),
        panel_purity=round(float((P[:, 0] * P[:, 1]).sum() / tot), 3),
        multi_colour_panels=int(((big[:, 2] > 1)).sum()) if len(big) else 0,
        regions=int(region.max() + 1), region_mean_area=round(float(ra.mean()), 1),
        region_top5_share=round(float(np.sort(ra)[::-1][:5].sum() / tot), 3),
        change_on_flat=round(flat_change / max(flat_n, 1), 3), change_on_fold=round(fold_change / max(fold_n, 1), 3),
        flat_edges=int(flat_n), fold_edges=int(fold_n),
        boundary_on_fold_share=round(fold_change / max(fold_change + flat_change, 1), 3),
        surface=round(float(tot), 0), mean_tri_area=round(float(area.mean()), 1),
        materials=per_mat, plane_label=plane, region_label=region)


def long_frame(V):
    c, vec, lo, hi = W.pca(V)
    return c, vec, lo, hi


def sections(V, F, stations):
    """Section outlines across the long axis. Returns per station: frac, 2D segments in (axis2, axis3) frame."""
    c, vec, lo, hi = long_frame(V)
    ax = vec[:, 0]
    d = (V - c) @ ax
    out = []
    for frac in stations:
        t = lo[0] + (hi[0] - lo[0]) * frac
        segs = []
        dd = d - t
        for f in F:
            s = dd[f]
            pts = []
            for k in range(3):
                a, b = f[k], f[(k + 1) % 3]
                if (dd[a] < 0) != (dd[b] < 0):
                    u = dd[a] / (dd[a] - dd[b])
                    p = V[a] + (V[b] - V[a]) * u
                    pts.append([(p - c) @ vec[:, 1], (p - c) @ vec[:, 2]])
            if len(pts) == 2: segs.append(pts)
        segs = np.array(segs) if segs else np.zeros((0, 2, 2))
        row = dict(frac=frac, segs=segs.round(2).tolist())
        if len(segs):
            pts = segs.reshape(-1, 2)
            w = pts.max(0) - pts.min(0)
            row['broad'] = round(float(w[0]), 1); row['thin'] = round(float(w[1]), 1)
            # hull corners: convex hull vertex count after merging near points (profile class)
            try:
                from scipy.spatial import ConvexHull
                q = np.unique(np.round(pts, 0), axis=0)
                hv = ConvexHull(q).vertices if len(q) >= 3 else []
                hp = q[hv]
                # drop near-collinear corners
                keepc = 0
                for i in range(len(hp)):
                    a, b, cc = hp[i - 1], hp[i], hp[(i + 1) % len(hp)]
                    u, v = b - a, cc - b
                    ang = math.degrees(math.atan2(u[0] * v[1] - u[1] * v[0], u @ v))
                    if abs(ang) > 20: keepc += 1
                row['corners'] = int(keepc)
            except Exception as e:
                row['corners'] = None
        out.append(row)
    return out, dict(c=c.tolist(), axes=vec.T.tolist(), lo=lo.tolist(), hi=hi.tolist())


def width_profile(V, F, n=80):
    """broad extent (axis2) and thin extent (axis3) along the long axis, sampled from vertices + edge samples."""
    c, vec, lo, hi = long_frame(V)
    t = V[F]
    # dense samples on triangles
    r = np.random.default_rng(0).random((len(F), 12, 2))
    r = np.where(r.sum(2, keepdims=True) > 1, 1 - r, r)
    S = t[:, None, 0] + r[..., :1] * (t[:, None, 1] - t[:, None, 0]) + r[..., 1:] * (t[:, None, 2] - t[:, None, 0])
    S = np.concatenate([S.reshape(-1, 3), V])
    P = (S - c) @ vec
    bins = np.linspace(lo[0], hi[0], n + 1)
    k = np.clip(np.digitize(P[:, 0], bins) - 1, 0, n - 1)
    broad = np.zeros(n); thin = np.zeros(n)
    for i in range(n):
        q = P[k == i]
        if len(q):
            broad[i] = q[:, 1].max() - q[:, 1].min(); thin[i] = q[:, 2].max() - q[:, 2].min()
    return broad, thin, (hi[0] - lo[0])


def breaks(broad, length):
    """Silhouette breaks: places where the broad width jumps by >= 30 % of max width within 2 stations."""
    mx = broad.max()
    jumps = []
    i = 0
    while i < len(broad) - 2:
        d = broad[i + 2] - broad[i]
        if abs(d) >= 0.3 * mx:
            jumps.append(dict(at=round((i + 1) / len(broad), 3), dw=round(float(d), 1)))
            i += 3
        else:
            i += 1
    return jumps


def shells_info(A, keep):
    V = A['V']; F = A['F'][keep]
    vid = weld(V)
    lab = union_find(len(F), [(lst[0], lst[1]) for lst in edges(F, vid).values() if len(lst) >= 2])
    _, area = face_normals(V, F)
    sizes = sorted([(int((lab == g).sum()), float(area[lab == g].sum())) for g in range(lab.max() + 1)], key=lambda x: -x[1])
    # floating = shells whose bbox does not touch the main shell's bbox expanded by 1 u
    main = lab == np.argmax([area[lab == g].sum() for g in range(lab.max() + 1)])
    mv = V[np.unique(F[main])]
    lo, hi = mv.min(0) - 1, mv.max(0) + 1
    floating = 0
    for g in range(lab.max() + 1):
        gv = V[np.unique(F[lab == g])]
        if ((gv.max(0) < lo) | (gv.min(0) > hi)).any(): floating += 1
    alpha = A['alpha']
    return dict(shells=int(lab.max() + 1), floating=floating, top_shells=sizes[:6],
                alpha_faces=int(((alpha > 0) & (alpha < 254)).sum()),
                alpha_values=sorted(set(alpha[(alpha > 0) & (alpha < 254)].tolist())),
                priorities=dict(Counter(A['prio'].tolist())), shell_label=lab)


def shield_face(A, keep):
    """Plate faces +x. Height map of the outer (+x) surface over (z, y); dome, relief, rim thickness."""
    V = A['V']; F = A['F'][keep]
    res = 1.0
    zy = V[:, [2, 1]]
    lo = zy.min(0) - 1; hi = zy.max(0) + 1
    Wd, Hd = (np.ceil((hi - lo) / res).astype(int) + 1)
    top = np.full((Hd, Wd), -np.inf); bot = np.full((Hd, Wd), np.inf)
    for f in F:
        t = V[f]
        q = (t[:, [2, 1]] - lo) / res
        mn = np.floor(q.min(0)).astype(int); mx = np.ceil(q.max(0)).astype(int)
        for yy in range(mn[1], mx[1] + 1):
            for xx in range(mn[0], mx[0] + 1):
                p = np.array([xx, yy], float)
                a, b, c = q
                v0, v1, v2 = b - a, c - a, p - a
                den = v0[0] * v1[1] - v1[0] * v0[1]
                if abs(den) < 1e-9: continue
                u = (v2[0] * v1[1] - v1[0] * v2[1]) / den
                w = (v0[0] * v2[1] - v2[0] * v0[1]) / den
                if u < -0.02 or w < -0.02 or u + w > 1.02: continue
                x = t[0, 0] + u * (t[1, 0] - t[0, 0]) + w * (t[2, 0] - t[0, 0])
                if 0 <= yy < Hd and 0 <= xx < Wd:
                    top[yy, xx] = max(top[yy, xx], x); bot[yy, xx] = min(bot[yy, xx], x)
    m = np.isfinite(top)
    from scipy import ndimage
    inner = ndimage.binary_erosion(m, iterations=3)
    rim = m & ~inner
    core = ndimage.binary_erosion(m, iterations=max(4, int(0.25 * min(m.sum(0).max(), m.sum(1).max()))))
    thick = top - bot
    # relief: residual of the front surface after a quadratic fit
    yy, xx = np.nonzero(m)
    Z = top[m]
    Aq = np.c_[np.ones_like(xx), xx, yy, xx * xx, yy * yy, xx * yy].astype(float)
    coef = np.linalg.lstsq(Aq, Z, rcond=None)[0]
    resid = Z - Aq @ coef
    return dict(face_w=round(float(m.any(0).sum() * res), 1), face_h=round(float(m.any(1).sum() * res), 1),
                dome=round(float(np.median(top[core]) - np.median(top[rim])) if core.any() else float('nan'), 1),
                rim_thick=round(float(np.median(thick[rim])), 1), core_thick=round(float(np.median(thick[core])) if core.any() else float('nan'), 1),
                relief_p90=round(float(np.percentile(np.abs(resid), 90)), 1),
                front_x=[round(float(top[m].min()), 1), round(float(top[m].max()), 1)],
                height=np.where(m, top, np.nan), thick=np.where(m, thick, np.nan), origin=lo.tolist())


def main():
    out = {}
    for key, label, cls, src in ITEMS:
        m, A, keep = load(src)
        V = A['V']; F = A['F'][keep]
        ce = colour_economy(A, keep)
        sh = shells_info(A, keep)
        sec, frame = sections(V, F, [0.06, 0.15, 0.25, 0.4, 0.5, 0.6, 0.75, 0.85, 0.94])
        broad, thin, length = width_profile(V, F)
        rec = dict(key=key, label=label, cls=cls,
                   colour={k: v for k, v in ce.items() if not k.endswith('_label')},
                   shells={k: v for k, v in sh.items() if k != 'shell_label'},
                   sections=sec, frame=frame, broad=broad.round(1).tolist(), thin=thin.round(1).tolist(),
                   length=round(float(length), 1), breaks=breaks(broad, length),
                   bow_plane_thickness=None)
        c, vec, lo, hi = W.pca(V)
        rec['pca_extent'] = (hi - lo).round(1).tolist()
        if cls == 'shield':
            sf = shield_face(A, keep)
            rec['shield'] = {k: v for k, v in sf.items() if k not in ('height', 'thick')}
            np.save(DATA / f'{key}-height.npy', sf['height']); np.save(DATA / f'{key}-thick.npy', sf['thick'])
        np.savez(DATA / f'{key}.npz', V=V, F=A['F'], keep=keep, col=A['col'], h=A['h'], s=A['s'], l=A['l'],
                 alpha=A['alpha'], prio=A['prio'], plane=ce['plane_label'], region=ce['region_label'],
                 shell=sh['shell_label'], rgb=np.array([O.hsl_to_rgb(int(x)) for x in A['col']], float))
        out[key] = rec
        c_ = rec['colour']
        print(f"{key:10s} f{c_['faces']:4d} col {c_['colours']:3d} fam {c_['families']} c/fam {c_['colours_per_family']:5.2f} "
              f"panels {c_['panels_2plus']:3d} mean {c_['panel_mean_area']:6.1f}u2 share {c_['panel_area_share']:.2f} "
              f"top5 {c_['top5_panel_share']:.2f} purity {c_['panel_purity']:.3f} chg flat {c_['change_on_flat']:.2f} fold {c_['change_on_fold']:.2f} "
              f"bnd@fold {c_['boundary_on_fold_share']:.2f} regions {c_['regions']} shells {rec['shells']['shells']}/{rec['shells']['floating']} "
              f"pca {rec['pca_extent']} breaks {len(rec['breaks'])}")
    (DATA / 'measure.json').write_text(json.dumps(out, indent=1, default=float))


if __name__ == '__main__':
    main()
