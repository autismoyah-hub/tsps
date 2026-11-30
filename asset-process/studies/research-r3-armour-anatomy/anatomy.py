"""anatomy.py: structural dissection of real endgame helms / back gear / body+legs vs ours.  UNTESTED research.

Private: cache-derived measurements (work/, data/ never committed).  Pure numpy + PIL (no summary-metric bounds:
every number here DESCRIBES anatomy; none is a pass/fail threshold).

Frame: game units, y UP, front = -z, +x = wearer's left (extract.py / armlib).

Measures per model (all in game units u; at default zoom a head is ~1.7 px/u, at the 3x close-up ~5 px/u):
  sections     plane cuts y=174 / 182 / 188 and x=0 / x=5 -> polylines coloured by face colour
  relief       section perimeter / convex-hull perimeter at each cut (1.00 = a smooth egg; ledges & flutes raise it)
  crossings    front-sector (|angle| <= 45 deg) rays from the head axis: mean number of walls crossed (1 = one skin)
  frontdepth   orthographic depth map seen from the front (first hit z) in the face window x[-12,12] y[166,196]:
               relief p10..p90, visor recess (void faces vs ring 1..4 u around them), brow ledges (downward
               depth jumps > 1.5 u inside 0.5 u height), brow overhang (z of brow lip vs surface 4 u below)
  plates       welded connected components (separate overlapping parts) and their face counts
  thickness    per face: distance along -normal to the next surface of the same model (rim folds / bevels show
               as short distances); area share < 3 u
  horns        faces whose centroid is above y=197: horizontal slices every 1.5 u (wearer-left half):
               width x, depth z, segments (= facets around) at root / middle / tip
usage: P -I -B anatomy.py      -> data/anatomy.json, work/sec-*.png panels used by boards.py
"""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import json, math, pathlib, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = pathlib.Path(__file__).resolve().parent
WORK = HERE / 'work'
DATA = HERE / 'data'
DATA.mkdir(exist_ok=True)

HELMS = ['torva', 'oathplate', 'justiciar', 'inquisitor', 'masori', 'faceguard', 'serpentine', 'v5', 'warhelm', 'umbralC', 'proof']
BACK = ['dizana', 'ava', 'infernal', 'masoriasm', 'quiver4']
BODY = ['torva_body', 'torva_legs', 'just_body', 'just_legs', 'oath_body', 'oath_legs', 'v5body', 'v5legs']


def load(key):
    d = np.load(WORK / f'{key}.npz')
    m = {k: d[k] for k in d.files}
    sel = m['keep'].astype(bool)
    for k in ('F', 'rgb', 'raw', 'l', 'h', 's', 'prio', 'alpha', 'flat', 'wearer'):
        m[k] = m[k][sel]
    return m


def kits():
    d = np.load(WORK / 'kits.npz')
    return {k[:-2]: (d[k], d[k[:-2] + '_F']) for k in d.files if k.endswith('_V')}


# ------------------------------------------------------------------------------------------- geometry helpers
def normals(V, F):
    t = V[F]
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    a = np.linalg.norm(n, axis=1)
    return n / np.maximum(a, 1e-12)[:, None], a / 2, t.mean(1)


def cut(V, F, axis, value):
    """triangle/plane intersection segments: list of (p0, p1, face)."""
    d = V[:, axis] - value
    out = []
    for fi, f in enumerate(F):
        ds = d[f]
        pts = []
        for i in range(3):
            a, b = f[i], f[(i + 1) % 3]
            da, db = d[a], d[b]
            if (da < 0) != (db < 0):
                t = da / (da - db)
                pts.append(V[a] + t * (V[b] - V[a]))
        if len(pts) == 2:
            out.append((pts[0], pts[1], fi))
    return out


def ray_hits(o, dirs, V, F, tmin=1e-4):
    """Moller-Trumbore, all rays x all faces -> t (inf if miss). o (3,) or (R,3); dirs (R,3)."""
    t0, t1, t2 = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    e1, e2 = t1 - t0, t2 - t0
    o = np.broadcast_to(np.asarray(o, float), dirs.shape)
    P = np.cross(dirs[:, None, :], e2[None])
    det = (e1[None] * P).sum(-1)
    ok = np.abs(det) > 1e-9
    inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
    T = o[:, None, :] - t0[None]
    u = (T * P).sum(-1) * inv
    Q = np.cross(T, e1[None])
    v = (dirs[:, None, :] * Q).sum(-1) * inv
    t = (e2[None] * Q).sum(-1) * inv
    hit = ok & (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6) & (t > tmin)
    return np.where(hit, t, np.inf)


def weld_components(V, F, tol=0.5):
    key = np.round(V / tol).astype(np.int64)
    _, vid = np.unique(key, axis=0, return_inverse=True)
    vid = vid.ravel()
    parent = np.arange(vid.max() + 1)

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for a, b, c in F:
        ra = find(vid[a]); parent[find(vid[b])] = ra; parent[find(vid[c])] = ra
    lab = np.array([find(vid[f[0]]) for f in F])
    _, lab = np.unique(lab, return_inverse=True)
    return lab


def dihedral_edges(V, F, tol=0.5):
    """welded two-face edges -> (fa, fb, signed dihedral deg (+ convex), length)."""
    key = np.round(V / tol).astype(np.int64)
    _, vid = np.unique(key, axis=0, return_inverse=True)
    vid = vid.ravel()
    n, _, c = normals(V, F)
    ed = {}
    for fi, f in enumerate(F):
        for i in range(3):
            a, b = vid[f[i]], vid[f[(i + 1) % 3]]
            ed.setdefault((min(a, b), max(a, b)), []).append((fi, f[i], f[(i + 1) % 3]))
    fa, fb, dh, ln = [], [], [], []
    for k, lst in ed.items():
        if len(lst) != 2:
            continue
        (i, a, b), (j, _, _) = lst
        cosang = float(np.clip(n[i] @ n[j], -1, 1))
        ang = math.degrees(math.acos(cosang))
        sign = 1 if (c[j] - c[i]) @ n[i] < 1e-6 else -1        # neighbour below my plane -> convex
        fa.append(i); fb.append(j); dh.append(sign * ang); ln.append(float(np.linalg.norm(V[a] - V[b])))
    return np.array(fa), np.array(fb), np.array(dh), np.array(ln)


# ------------------------------------------------------------------------------------------- measures
def head_center(K, y):
    V, F = K['hair']
    segs = cut(V, F, 1, y)
    if not segs:
        return np.array([0.0, -6.0])
    P = np.array([p for s in segs for p in s[:2]])
    return np.array([0.0, (P[:, 2].min() + P[:, 2].max()) / 2])


def hsection(m, y, center):
    segs = cut(m['V'], m['F'], 1, y)
    if not segs:
        return dict(y=y, segments=0)
    P = np.array([[p[0], p[2]] for s in segs for p in s[:2]])
    per = sum(float(np.linalg.norm(s[0] - s[1])) for s in segs)
    try:
        from scipy.spatial import ConvexHull
        hull = ConvexHull(P).area             # 2-D: perimeter
    except Exception:
        hull = per
    # rays in the xz plane from the head axis
    cx, cz = center
    cr = []
    radii = []
    for ang in range(-180, 180, 5):
        a = math.radians(ang)
        dvec = np.array([math.sin(a), -math.cos(a)])      # angle 0 = straight to the front (-z)
        hits = []
        for p0, p1, _ in segs:
            q0 = np.array([p0[0] - cx, p0[2] - cz]); q1 = np.array([p1[0] - cx, p1[2] - cz])
            e = q1 - q0
            den = dvec[0] * (-e[1]) - dvec[1] * (-e[0])
            if abs(den) < 1e-9:
                continue
            t = (q0[0] * (-e[1]) - q0[1] * (-e[0])) / den
            s = (dvec[0] * q0[1] - dvec[1] * q0[0]) / den
            if t > 0 and -1e-6 <= s <= 1 + 1e-6:
                hits.append(t)
        cr.append((ang, len(hits), max(hits) if hits else 0, min(hits) if hits else 0))
    cr = np.array(cr, float)
    front = np.abs(cr[:, 0]) <= 45
    return dict(y=y, segments=len(segs), relief=round(per / hull, 3) if hull else None,
                front_crossings=round(float(cr[front, 1].mean()), 2), front_max_crossings=int(cr[front, 1].max()),
                front_outer_r=round(float(cr[front, 2].mean()), 1),
                front_wall_depth=round(float((cr[front, 2] - cr[front, 3]).mean()), 2),
                all_crossings=round(float(cr[:, 1].mean()), 2))


S = 4  # px per unit for the depth raster


def raster_front(V, F, box):
    """orthographic from the front: first-hit z (smaller = nearer the viewer) and face index."""
    u0, u1, h0, h1 = box
    W, H = int((u1 - u0) * S), int((h1 - h0) * S)
    idx = np.full((H, W), -1, int); dep = np.full((H, W), np.inf)
    U, Hh, D = V[:, 0], V[:, 1], V[:, 2]
    for fi, (a, b, c) in enumerate(F):
        xs = (np.array([U[a], U[b], U[c]]) - u0) * S
        ys = (h1 - np.array([Hh[a], Hh[b], Hh[c]])) * S
        ds = np.array([D[a], D[b], D[c]])
        x0, x1 = max(int(math.floor(xs.min())), 0), min(int(math.ceil(xs.max())), W - 1)
        y0, y1 = max(int(math.floor(ys.min())), 0), min(int(math.ceil(ys.max())), H - 1)
        if x1 < x0 or y1 < y0:
            continue
        den = (ys[1] - ys[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (ys[0] - ys[2])
        if abs(den) < 1e-9:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        w0 = ((ys[1] - ys[2]) * (gx - xs[2]) + (xs[2] - xs[1]) * (gy - ys[2])) / den
        w1 = ((ys[2] - ys[0]) * (gx - xs[2]) + (xs[0] - xs[2]) * (gy - ys[2])) / den
        w2 = 1 - w0 - w1
        ins = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
        z = w0 * ds[0] + w1 * ds[1] + w2 * ds[2]
        sd = dep[y0:y1 + 1, x0:x1 + 1]; si = idx[y0:y1 + 1, x0:x1 + 1]
        up = ins & (z < sd)
        sd[up] = z[up]; si[up] = fi
    return idx, dep


FACE_BOX = (-14, 14, 164, 198)


def frontdepth(m):
    idx, dep = raster_front(m['V'], m['F'], FACE_BOX)
    inside = idx >= 0
    win = np.zeros_like(inside)
    H = dep.shape[0]
    # face window x[-12,12] y[166,196]
    x0, x1 = int((-12 - FACE_BOX[0]) * S), int((12 - FACE_BOX[0]) * S)
    y0, y1 = int((FACE_BOX[3] - 196) * S), int((FACE_BOX[3] - 166) * S)
    win[y0:y1, x0:x1] = True
    v = dep[inside & win]
    rel = float(np.percentile(v, 90) - np.percentile(v, 10)) if len(v) else 0
    dark = np.zeros_like(inside)
    dark[inside] = m['l'][idx[inside]] <= 14
    from scipy import ndimage
    ring = ndimage.binary_dilation(dark, iterations=4 * S) & ~ndimage.binary_dilation(dark, iterations=1 * S) & inside & ~dark
    recess = float(np.median(dep[dark]) - np.median(dep[ring])) if dark.sum() > 8 and ring.sum() > 8 else 0.0
    # brow ledges: scanning each column top-down, depth increases (moves away) > 1.5 u within 2 px (0.5 u)
    ledges, ledge_depth = [], []
    for c in range(x0, x1):
        col = dep[y0:y1, c]
        prev = None
        n = 0
        for r in range(len(col) - 2):
            a, b = col[r], col[r + 2]
            if np.isfinite(a) and np.isfinite(b) and b - a > 1.5:
                n += 1
                ledge_depth.append(b - a)
        ledges.append(n)
    # brow overhang on the centre-ish columns x in [-6, 6]: max over rows of z(row+4u) - z(row), y 178..194
    oh = []
    for xc in range(int((-6 - FACE_BOX[0]) * S), int((6 - FACE_BOX[0]) * S)):
        col = dep[:, xc]
        best = 0
        for yy in np.arange(178, 194, 0.25):
            r = int((FACE_BOX[3] - yy) * S)
            r2 = r + 4 * S
            if r2 < H and np.isfinite(col[r]) and np.isfinite(col[r2]):
                best = max(best, col[r2] - col[r])
        oh.append(best)
    return dict(relief_p10_p90=round(rel, 2), visor_recess=round(recess, 2), dark_px=int(dark.sum()),
                ledge_rows_per_col=round(float(np.mean(ledges)), 2), ledge_depth_med=round(float(np.median(ledge_depth)), 2) if ledge_depth else 0,
                brow_overhang_4u=round(float(np.median(oh)), 2), brow_overhang_max=round(float(np.max(oh)), 2)), (idx, dep)


def thickness(m):
    V, F = m['V'], m['F']
    n, a, c = normals(V, F)
    o = c - n * 0.05
    T = ray_hits(o, -n, V, F)
    T[np.arange(len(F)), np.arange(len(F))] = np.inf
    t = T.min(1)
    fin = np.isfinite(t)
    w = a / a.sum()
    return dict(thin_lt3_share=round(float(w[fin & (t < 3)].sum()), 3), med=round(float(np.median(t[fin])), 1) if fin.any() else None,
                open_inside_share=round(float(w[~fin].sum()), 3)), t


def horns(m, y_from=197.0):
    V, F = m['V'], m['F']
    _, _, c = normals(V, F)
    sel = c[:, 1] > y_from
    if sel.sum() < 2:
        return dict(faces=int(sel.sum()))
    Fh = F[sel]
    top = V[Fh].reshape(-1, 3)[:, 1].max()
    rows = []
    for y in np.arange(y_from + 0.5, top, 1.5):
        segs = cut(V, Fh, 1, y)
        segs = [s for s in segs if (s[0][0] + s[1][0]) / 2 >= -0.5]       # wearer-left half (+ centre crest)
        if not segs:
            continue
        P = np.array([p for s in segs for p in s[:2]])
        # split into islands by x gap
        rows.append(dict(y=round(float(y), 1), seg=len(segs), wx=round(float(np.ptp(P[:, 0])), 1), wz=round(float(np.ptp(P[:, 2])), 1),
                         xmin=round(float(P[:, 0].min()), 1)))
    if not rows:
        return dict(faces=int(sel.sum()))
    k = len(rows)
    pick = lambda r: dict(y=r['y'], wx=r['wx'], wz=r['wz'], facets=r['seg'])
    root, mid, tip = rows[0], rows[k // 2], rows[-1]
    flare = (root['wx'] * root['wz']) / max(mid['wx'] * mid['wz'], 0.1)
    return dict(faces=int(sel.sum()), top=round(float(top), 1), rise=round(float(top - y_from), 1), root=pick(root), mid=pick(mid), tip=pick(tip),
                root_to_mid_area=round(float(flare), 2), rows=rows)


def colour_anatomy(m):
    n, a, c = normals(m['V'], m['F'])
    w = a / a.sum()
    L = m['l'].astype(float)
    return dict(colours=int(len(np.unique(m['raw']))), dark_l14_share=round(float(w[L <= 14].sum()), 3),
                l_p10=int(np.percentile(L, 10)), l_p90=int(np.percentile(L, 90)),
                prio=sorted(set(int(p) for p in m['prio'])))


def fold_bands(m):
    fa, fb, dh, ln = dihedral_edges(m['V'], m['F'])
    T = ln.sum() or 1
    a = np.abs(dh)
    return dict(edge_len=round(float(T), 1), soft_lt20=round(float(ln[a < 20].sum() / T), 3),
                crisp_20_60=round(float(ln[(a >= 20) & (a < 60)].sum() / T), 3), hard_ge60=round(float(ln[a >= 60].sum() / T), 3),
                concave_le_m20=round(float(ln[dh <= -20].sum() / T), 3))


def _ray2d(segs, center, ang):
    cx, cz = center
    a = math.radians(ang)
    dvec = np.array([math.sin(a), -math.cos(a)])
    hits = []
    for p0, p1, _ in segs:
        q0 = np.array([p0[0] - cx, p0[2] - cz]); q1 = np.array([p1[0] - cx, p1[2] - cz])
        e = q1 - q0
        den = dvec[0] * (-e[1]) - dvec[1] * (-e[0])
        if abs(den) < 1e-9:
            continue
        t = (q0[0] * (-e[1]) - q0[1] * (-e[0])) / den
        s = (dvec[0] * q0[1] - dvec[1] * q0[0]) / den
        if t > 0 and -1e-6 <= s <= 1 + 1e-6:
            hits.append(t)
    return max(hits) if hits else None


SECTORS = {'front': range(-25, 26, 5), 'cheek': list(range(40, 81, 10)) + list(range(-80, -39, 10)),
           'side': list(range(85, 106, 5)) + list(range(-105, -84, 5)), 'back': list(range(155, 181, 5)) + list(range(-175, -154, 5))}


def standoff(m, K, heights=(166, 170, 174, 178, 182, 186, 190, 194)):
    """outer shell radius minus bare-head (hair+jaw kit) radius, per height and sector (u)."""
    hv = np.vstack([K['hair'][0], K['jaw'][0]])
    hf = np.vstack([K['hair'][1], K['jaw'][1] + len(K['hair'][0])])
    out = {}
    for y in heights:
        c = head_center(K, y)
        hs = cut(hv, hf, 1, y)
        ms = cut(m['V'], m['F'], 1, y)
        row = {}
        for sec, angs in SECTORS.items():
            vals = []
            for a in angs:
                rh, rm = _ray2d(hs, c, a), _ray2d(ms, c, a)
                if rh is not None and rm is not None:
                    vals.append(rm - rh)
            row[sec] = round(float(np.mean(vals)), 1) if vals else None
        out[y] = row
    return out


def plate_stats(m, lim=10.0):
    """faces joined across welded edges folded < lim (near-planar facets): count, median & top-5 share of area."""
    fa, fb, dh, ln = dihedral_edges(m['V'], m['F'])
    nf = len(m['F'])
    parent = np.arange(nf)

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    for a, b, d in zip(fa, fb, dh):
        if abs(d) < lim:
            parent[find(b)] = find(a)
    lab = np.array([find(i) for i in range(nf)])
    _, lab = np.unique(lab, return_inverse=True)
    _, area, _ = normals(m['V'], m['F'])
    pa = np.bincount(lab, weights=area)
    pa = np.sort(pa)[::-1]
    return dict(facets=int(len(pa)), median_area=round(float(np.median(pa)), 1), mean_area=round(float(pa.mean()), 1),
                top5_share=round(float(pa[:5].sum() / pa.sum()), 3), total_area=round(float(pa.sum()), 0))


def section_segments(m, y):
    segs = cut(m['V'], m['F'], 1, y)
    L = [float(np.linalg.norm(s[0] - s[1])) for s in segs]
    return dict(n=len(L), mean_len=round(float(np.mean(L)), 2) if L else None)


def describe(key, K):
    m = load(key)
    out = dict(key=key, faces=int(len(m['F'])))
    out['plates'] = plate_stats(m)
    if key in HELMS:
        out['standoff'] = standoff(m, K)
        out['seglen'] = {y: section_segments(m, y) for y in (174, 182, 188)}
    lab = weld_components(m['V'], m['F'])
    sizes = np.bincount(lab)
    out['components'] = int(len(sizes))
    out['component_faces'] = sorted([int(s) for s in sizes], reverse=True)[:12]
    out['folds'] = fold_bands(m)
    out['colour'] = colour_anatomy(m)
    th, t = thickness(m)
    out['thickness'] = th
    if key in HELMS:
        out['sections'] = [hsection(m, y, head_center(K, y)) for y in (174, 182, 188)]
        fd, (idx, dep) = frontdepth(m)
        out['frontdepth'] = fd
        out['horns'] = horns(m)
        np.save(WORK / f'depth-{key}.npy', dep)
        np.save(WORK / f'didx-{key}.npy', idx)
    return out


# ------------------------------------------------------------------------------------------- section drawings
def font(sz):
    for f in (_AP.fix('<FONT_DIR>/consola.ttf'), _AP.fix('<FONT_DIR>/arial.ttf')):
        try:
            return ImageFont.truetype(f, sz)
        except OSError:
            pass
    return ImageFont.load_default()


def shade(rgb, k=1.0):
    return tuple(int(max(0, min(255, v * 255 * k))) for v in rgb)


def section_panel(key, K, plane, value, box, scale=7, size=None, kit=('hair', 'jaw')):
    """one cut drawn at `scale` px/u. plane 'y' -> view from above (x right, front DOWN... we draw front at bottom);
    plane 'x' -> side (front = left, up = up)."""
    m = load(key)
    u0, u1, v0, v1 = box
    W, H = int((u1 - u0) * scale), int((v1 - v0) * scale)
    im = Image.new('RGB', (W, H), (30, 29, 27))
    d = ImageDraw.Draw(im)
    axis = 1 if plane == 'y' else 0

    def P(p):
        if plane == 'y':     # top view: x right, front (-z) at the bottom
            return ((p[0] - u0) * scale, (v1 - (-p[2])) * scale) if False else ((p[0] - u0) * scale, (p[2] - v0) * scale)
        return ((-p[2] - u0) * scale if False else (p[2] - u0) * scale, (v1 - p[1]) * scale)
    # grid every 5 u
    for g in range(int(math.ceil(u0 / 5)) * 5, int(u1) + 1, 5):
        x = (g - u0) * scale
        d.line([(x, 0), (x, H)], fill=(44, 43, 40) if g % 10 else (58, 56, 52))
    for g in range(int(math.ceil(v0 / 5)) * 5, int(v1) + 1, 5):
        y = (g - v0) * scale if plane == 'y' else (v1 - g) * scale
        d.line([(0, y), (W, y)], fill=(44, 43, 40) if g % 10 else (58, 56, 52))
    for kname in kit:
        if kname in K:
            kv, kf = K[kname]
            for p0, p1, _ in cut(kv, kf, axis, value):
                d.line([P(p0), P(p1)], fill=(120, 96, 84), width=1)
    for p0, p1, fi in cut(m['V'], m['F'], axis, value):
        col = shade(m['rgb'][fi], 1.15)
        if m['l'][fi] <= 14:
            col = (180, 40, 200)       # voids drawn magenta so they are visible on the dark ground
        d.line([P(p0), P(p1)], fill=col, width=3)
    return im


if __name__ == '__main__':
    K = kits()
    res = {}
    for k in HELMS + BACK + BODY:
        res[k] = describe(k, K)
        r = res[k]
        print(k, r['faces'], 'comp', r['components'], 'thin', r['thickness'], 'folds', r['folds'])
        if 'sections' in r:
            print('   sec', [(s['y'], s.get('relief'), s.get('front_crossings'), s.get('front_wall_depth')) for s in r['sections']])
            print('   front', r['frontdepth'])
            h = r['horns']
            print('   horns', {k2: v for k2, v in h.items() if k2 != 'rows'})
    (DATA / 'anatomy.json').write_text(json.dumps(res, indent=1))
