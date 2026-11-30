"""npc_form_audit.py - structural / silhouette / anatomical form audit for OSRS boss & NPC meshes.  STATUS: UNTESTED.
Every threshold here is provisional: it REPORTS, it never vetoes.  Nothing it says is acceptance; only the owner's
judgment of the render is.

Library (numpy + scipy + OpenCV; no Blender needed):
    audit(V, F, drawn=None, arch='beast', head=None, cell=512) -> dict of metrics
        V     (nv, 3) float, (x, h, z) game units, h UP (posed, after definition scale)
        F     (nf, 3) int triangles
        drawn (nf,) bool  faces the client draws (alpha != 255, render type < 2); default all
        arch  'drake' | 'beast' | 'humanoid' | 'abomination'  (which gesture line is primary)
        head  (nv,) bool  vertices of the head (optional: enables head metrics)
    load_bin(path, scale=(128,128)) -> (V, F, drawn) rest pose of a model file (for paradigm / pilot meshes)
CLI:
    python -I -B npc_form_audit.py MODEL.bin [--scale 128,128] [--arch drake] [--json OUT.json]

Metric families (all lengths normalised by H = height of the posed model, or by L = its longest horizontal extent):
  CONSTRUCTION
    shells               connected skins after welding by position (shells >= 0.2 % area counted)
    main_shell_share     area of the largest skin / drawn area
    float_share          area share of skins that touch nothing (min distance to other geometry > touch = max(1.5u,
                         0.004 H)): detached floating chunks
    slit_share           area share of surface lying within (touch, 0.025 H] of ANOTHER skin without touching it: plates
                         hovering over a body with a visible slot of air ("floating armour gaps")
    sliver_share         area share of triangles whose longest edge / height > 6 (shade as scratches; R4)
    flat_share           area share of flat-shaded faces
    tri_size_range       p95 / p5 triangle area (R1: real and Kragox 13-23x; uniform procedural meshes lower)
  PLANE CHANGES (welded interior edges, dihedral angle between face normals)
    fold_soft / fold_crisp / fold_hard   edge-length share at 8-25 / 25-75 / > 75 degrees
    fold_coherence       length-weighted mean length of connected crease runs (> 25 deg) / H: long, intentional plane
                         changes score high; scattered short spikes and bevel noise score low
    fold_reversal        share of crease length where a run flips ridge <-> valley at a vertex: zig-zag relief
                         (runs = crease edges chained through a vertex only when they continue within 40 degrees)
  GESTURE (orthographic side silhouette of the posed mesh)
    dorsal_energy, dorsal_inflections    top contour of the side view (creatures' line of action: neck-back-tail)
    spine_energy, spine_inflections      row mid-line of the side view (humanoids' spine / stance)
    gesture_energy, gesture_inflections  the one that matches arch
        energy = sum of squared turning angles (rad^2) along the line resampled at 2 % steps after smoothing at 3 %;
        inflections = sign changes of the turning angle (|angle| > 2 deg).  A rigid tube: energy ~0, 0 inflections.
  PROFILE (thickness along the main axis: z for creatures, h for humanoids; r = sqrt(side extent x top/front extent))
    taper                r p90 / r p10 over the middle 90 %
    tube_uniformity      1 - CV of r over the middle 60 %  (1 = a constant pipe)
    ripple, periodicity  RMS of r minus its 8 %-smoothed trend / mean r;  share of that residual's power in its single
                         strongest period between 4 and 15 % of the length
    accordion            ripple x periodicity (stacked rings / boxes at a regular interval)
  SILHOUETTE (orthographic front, side and 3/4 views of the posed mesh, cell px)
    solidity_*, holes_*  area / convex hull area; see-through holes area / silhouette area
    jagged_*             share of contour turning energy found at fine scale (2 px) but not at 6 % of the perimeter:
                         spiky, noisy outline vs smooth sweeping outline
    core_*               area with distance-to-edge >= 50 % of its maximum / silhouette area (one primary mass)
    thin_*               area with distance-to-edge < 12 % of max (appendages: horns, spikes, cloth, fingers)
    aspect_*             width / height
  HEAD (when head vertices given)
    head_area_*          head silhouette / whole silhouette (front, 3/4)
    head_density         head triangles per unit area / body triangles per unit area (R1: Vorkath 3.6, Kragox 2.0)
    head_occlusion_*     share of the head's own silhouette hidden behind other geometry (front, 3/4, side), depth-
                         tested with a per-pixel z-buffer of the posed mesh
    head_free_*          share of the head's silhouette NOT covered by the rest of the body's silhouette: does the head
                         break the outline (a readable focal point at 1x) or sit buried inside the mass
    head_reach, head_lift   horizontal / vertical offset of the head centroid from the rest of the surface (/ L, / H)
"""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import json, math, sys
from pathlib import Path

import numpy as np
import cv2
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter1d

VIEWS = {'front': (0.0, 0.0), 'side': (90.0, 0.0), 'q34': (-45.0, 20.0), 'top': (0.0, 90.0)}


# ----------------------------------------------------------------------------------------------- basics
def tri_geom(V, F):
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    n = np.cross(b - a, c - a)
    area = 0.5 * np.linalg.norm(n, axis=1)
    return a, b, c, n, area


def weld(V, F):
    key = np.round(V).astype(np.int64)
    _, inv = np.unique(key, axis=0, return_inverse=True)
    return inv.ravel()[F]


def shells_of(Fw, nv):
    par = np.arange(nv)

    def find(x):
        r = x
        while par[r] != r: r = par[r]
        while par[x] != r: par[x], x = r, par[x]
        return r
    for a, b, c in Fw:
        ra, rb, rc = find(a), find(b), find(c)
        par[rb] = ra; par[find(rc)] = ra
    roots = np.array([find(i) for i in range(nv)])
    lab = roots[Fw[:, 0]]
    _, lab = np.unique(lab, return_inverse=True)
    return lab


def sample_points(V, F, area, n=24000, seed=0):
    rng = np.random.default_rng(seed)
    p = area / area.sum()
    idx = rng.choice(len(F), size=n, p=p)
    u, v = rng.random(n), rng.random(n)
    m = u + v > 1; u[m], v[m] = 1 - u[m], 1 - v[m]
    a, b, c = V[F[idx, 0]], V[F[idx, 1]], V[F[idx, 2]]
    return a + u[:, None] * (b - a) + v[:, None] * (c - a), idx


# ----------------------------------------------------------------------------------------------- projection
def rot(yaw_deg, pitch_deg):
    y, p = math.radians(yaw_deg), math.radians(pitch_deg)
    Ry = np.array([[math.cos(y), 0, -math.sin(y)], [0, 1, 0], [math.sin(y), 0, math.cos(y)]])
    Rx = np.array([[1, 0, 0], [0, math.cos(p), -math.sin(p)], [0, math.sin(p), math.cos(p)]])
    return Rx @ Ry


def project(V, view, cell, box=None):
    """orthographic: screen x right, y down; depth = towards the viewer larger. front looks at the -z face."""
    yaw, pitch = VIEWS[view] if isinstance(view, str) else view
    P = V @ rot(yaw, pitch).T
    X, Y, Z = P[:, 0], -P[:, 1], -P[:, 2]
    if box is None:
        box = (X.min(), Y.min(), X.max(), Y.max())
    w, h = box[2] - box[0], box[3] - box[1]
    s = 0.9 * cell / max(w, h, 1e-6)
    ox = (cell - s * w) / 2 - s * box[0]; oy = (cell - s * h) / 2 - s * box[1]
    return np.stack([X * s + ox, Y * s + oy], 1), Z, s


def zraster(V, F, view, cell, face_tag=None, box=None):
    """per-pixel nearest face (z-buffer); returns (face index image, -1 = empty), scale."""
    xy, z, s = project(V, view, cell, box)
    zbuf = np.full((cell, cell), -np.inf); fid = np.full((cell, cell), -1, np.int64)
    T = xy[F]; Zf = z[F]
    x0 = np.clip(np.floor(T[:, :, 0].min(1)).astype(int), 0, cell - 1)
    x1 = np.clip(np.ceil(T[:, :, 0].max(1)).astype(int), 0, cell - 1)
    y0 = np.clip(np.floor(T[:, :, 1].min(1)).astype(int), 0, cell - 1)
    y1 = np.clip(np.ceil(T[:, :, 1].max(1)).astype(int), 0, cell - 1)
    for i in range(len(F)):
        if x1[i] < x0[i] or y1[i] < y0[i]: continue
        (ax, ay), (bx, by), (cx, cy) = T[i]
        d = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(d) < 1e-9: continue
        gx, gy = np.meshgrid(np.arange(x0[i], x1[i] + 1) + 0.5, np.arange(y0[i], y1[i] + 1) + 0.5)
        l1 = ((by - cy) * (gx - cx) + (cx - bx) * (gy - cy)) / d
        l2 = ((cy - ay) * (gx - cx) + (ax - cx) * (gy - cy)) / d
        l3 = 1 - l1 - l2
        ins = (l1 >= -1e-6) & (l2 >= -1e-6) & (l3 >= -1e-6)
        if not ins.any(): continue
        zz = l1 * Zf[i, 0] + l2 * Zf[i, 1] + l3 * Zf[i, 2]
        sub = zbuf[y0[i]:y1[i] + 1, x0[i]:x1[i] + 1]; sf = fid[y0[i]:y1[i] + 1, x0[i]:x1[i] + 1]
        upd = ins & (zz > sub)
        sub[upd] = zz[upd]; sf[upd] = i
    return fid, s


def silhouette(V, F, view, cell):
    xy, _, s = project(V, view, cell)
    m = np.zeros((cell, cell), np.uint8)
    pts = np.round(xy[F] * 4).astype(np.int32)
    for t in pts:                      # one convex fill per triangle: a union (fillPoly on a list is even-odd)
        cv2.fillConvexPoly(m, t, 1, lineType=cv2.LINE_8, shift=2)
    return m.astype(bool), s


# ----------------------------------------------------------------------------------------------- metric blocks
def construction(V, F, area, H):
    Fw = weld(V, F)
    lab = shells_of(Fw, Fw.max() + 1)
    tot = area.sum()
    sa = np.bincount(lab, weights=area)
    big = np.nonzero(sa >= 0.002 * tot)[0]
    pts, fidx = sample_points(V, F, area)
    plab = lab[fidx]
    tree = cKDTree(pts)
    touch = max(1.5, 0.004 * H); slit_hi = 0.025 * H
    d, j = tree.query(pts, k=48)
    other = plab[j] != plab[:, None]
    dn = np.where(other, d, np.inf).min(1)                       # distance to the nearest OTHER skin's sample
    # sample spacing makes 'touch' fuzzy: add the local mean spacing
    spacing = np.sqrt(tot / len(pts))
    t_eff = touch + 0.75 * spacing
    slit = (dn > t_eff) & (dn <= slit_hi + 0.75 * spacing)
    sh_min = {int(s): float(dn[plab == s].min()) if (plab == s).any() else np.inf for s in big}
    main = int(np.argmax(sa))
    floating = [s for s in big if s != main and sh_min[s] > t_eff]
    return dict(shells=int(len(big)), shells_all=int(len(sa)), main_shell_share=float(sa[main] / tot),
                float_share=float(sum(sa[s] for s in floating) / tot), float_shells=len(floating),
                slit_share=float(slit.mean()), touch_u=float(touch), slit_hi_u=float(slit_hi)), lab, Fw


def tri_quality(V, F, area, flat=None):
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    e = np.stack([np.linalg.norm(b - a, axis=1), np.linalg.norm(c - b, axis=1), np.linalg.norm(a - c, axis=1)], 1)
    L = e.max(1)
    h = 2 * area / np.maximum(L, 1e-9)
    sl = (L / np.maximum(h, 1e-9)) > 6
    ar = area[area > 0]
    out = dict(tris=int(len(F)), sliver_share=float(area[sl].sum() / area.sum()),
               tri_size_range=float(np.percentile(ar, 95) / max(np.percentile(ar, 5), 1e-9)))
    if flat is not None:
        out['flat_share'] = float(area[flat].sum() / area.sum())
    return out


def folds(V, Fw, F, area, H):
    _, _, _, n, _ = tri_geom(V, F)
    nn = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    E = np.concatenate([Fw[:, [0, 1]], Fw[:, [1, 2]], Fw[:, [2, 0]]])
    fi = np.tile(np.arange(len(F)), 3)
    k = np.sort(E, 1)
    order = np.lexsort((k[:, 1], k[:, 0]))
    ks, fs = k[order], fi[order]
    same = (ks[1:] == ks[:-1]).all(1)
    i0 = np.nonzero(same)[0]
    # keep edges shared by exactly two faces
    pairs_e = ks[i0]; f1 = fs[i0]; f2 = fs[i0 + 1]
    # weld position for lengths
    P = np.zeros((Fw.max() + 1, 3)); P[Fw.ravel()] = V[F.ravel()]
    elen = np.linalg.norm(P[pairs_e[:, 0]] - P[pairs_e[:, 1]], axis=1)
    cosang = np.clip((nn[f1] * nn[f2]).sum(1), -1, 1)
    ang = np.degrees(np.arccos(cosang))
    # convexity sign: ridge if the other face's centroid lies below this face's plane
    cen = (V[F[:, 0]] + V[F[:, 1]] + V[F[:, 2]]) / 3
    sgn = np.sign(((cen[f2] - cen[f1]) * nn[f1]).sum(1))   # > 0 valley, < 0 ridge
    tot = elen.sum()
    out = dict(fold_soft=float(elen[(ang >= 8) & (ang < 25)].sum() / tot),
               fold_crisp=float(elen[(ang >= 25) & (ang < 75)].sum() / tot),
               fold_hard=float(elen[ang >= 75].sum() / tot))
    cr = ang >= 25
    ce, cl, cs = pairs_e[cr], elen[cr], sgn[cr]
    if len(ce):
        nvw = P.shape[0]
        par = np.arange(len(ce))
        # union crease edges sharing a vertex
        byv = {}
        for idx, (a, b) in enumerate(ce):
            for v in (a, b): byv.setdefault(int(v), []).append(idx)

        def find(x):
            while par[x] != x: par[x] = par[par[x]]; x = par[x]
            return x
        rev = np.zeros(len(ce), bool)
        for v, lst in byv.items():
            if len(lst) < 2: continue
            # pair edges through v whose directions continue within 40 deg (a run, not a crossing network)
            dirs = []
            for q in lst:
                a, b = ce[q]; o = b if a == v else a
                d = P[o] - P[v]; dirs.append(d / max(np.linalg.norm(d), 1e-9))
            used = set()
            cand = sorted(((float(np.dot(dirs[i], dirs[j])), i, j) for i in range(len(lst)) for j in range(i + 1, len(lst))))
            for dot, i, j in cand:
                if dot > -math.cos(math.radians(40)): break
                if i in used or j in used: continue
                used.update((i, j))
                par[find(lst[j])] = find(lst[i])
                if cs[lst[i]] != cs[lst[j]]: rev[[lst[i], lst[j]]] = True
        root = np.array([find(i) for i in range(len(ce))])
        runlen = np.bincount(root, weights=cl)
        coh = float((runlen[root] * cl).sum() / cl.sum() / H)
        out.update(fold_coherence=coh, fold_reversal=float(cl[rev].sum() / cl.sum()), crease_runs=int(len(set(root.tolist()))),
                   crease_len_per_H=float(cl.sum() / H))
    else:
        out.update(fold_coherence=0.0, fold_reversal=0.0, crease_runs=0, crease_len_per_H=0.0)
    return out


def _line_stats(pts, step_frac=0.02, smooth_frac=0.03):
    """pts (n,2) ordered; resample at equal arc steps, smooth, turning angles."""
    pts = np.asarray(pts, float)
    if len(pts) < 5: return 0.0, 0, 0.0
    seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    s = np.concatenate([[0], np.cumsum(seg)]); Ltot = s[-1]
    if Ltot <= 0: return 0.0, 0, 0.0
    n = max(int(1 / step_frac), 8)
    t = np.linspace(0, Ltot, n + 1)
    q = np.stack([np.interp(t, s, pts[:, 0]), np.interp(t, s, pts[:, 1])], 1)
    sig = smooth_frac / step_frac
    q = np.stack([gaussian_filter1d(q[:, 0], sig, mode='nearest'), gaussian_filter1d(q[:, 1], sig, mode='nearest')], 1)
    d = np.diff(q, axis=0)
    a = np.arctan2(d[:, 1], d[:, 0])
    th = np.angle(np.exp(1j * np.diff(a)))
    th = th[2:-2] if len(th) > 6 else th
    big = th[np.abs(th) > math.radians(2)]
    infl = int((np.sign(big[1:]) != np.sign(big[:-1])).sum()) if len(big) > 1 else 0
    return float((th ** 2).sum()), infl, float(np.abs(th).sum())


def gesture(V, F, arch, cell=512):
    m, s = silhouette(V, F, 'side', cell)
    cols = np.nonzero(m.any(0))[0]
    out = {}
    if len(cols) > 10:
        top = np.array([np.nonzero(m[:, c])[0].min() for c in cols], float)
        e, i, tv = _line_stats(np.stack([cols, top], 1))
        out.update(dorsal_energy=e, dorsal_inflections=i, dorsal_turn=tv)
    rows = np.nonzero(m.any(1))[0]
    if len(rows) > 10:
        mid = []
        for r in rows:
            xs = np.nonzero(m[r])[0]
            # the widest run in this row (main mass, not a stray weapon)
            br = np.split(xs, np.nonzero(np.diff(xs) > 1)[0] + 1)
            run = max(br, key=len)
            mid.append((run[0] + run[-1]) / 2)
        e, i, tv = _line_stats(np.stack([mid, rows], 1))
        out.update(spine_energy=e, spine_inflections=i, spine_turn=tv)
    key = 'spine' if arch == 'humanoid' else 'dorsal'
    out['gesture_energy'] = out.get(key + '_energy', 0.0)
    out['gesture_inflections'] = out.get(key + '_inflections', 0)
    return out


def profile(V, F, arch, cell=512):
    if arch == 'humanoid':
        a, _ = silhouette(V, F, 'side', cell); b, _ = silhouette(V, F, 'front', cell)
        # rows = height axis in both (same vertical scale because both fit the same height? not guaranteed) -> resample
        ta = a.sum(1).astype(float); tb = b.sum(1).astype(float)
        ra = ta[np.nonzero(ta)[0][0]:np.nonzero(ta)[0][-1] + 1]; rb = tb[np.nonzero(tb)[0][0]:np.nonzero(tb)[0][-1] + 1]
    else:
        a, _ = silhouette(V, F, 'side', cell); b, _ = silhouette(V, F, 'top', cell)
        ta = a.sum(0).astype(float)
        tb = b.sum(1).astype(float)       # top view: rows run along z (screen y = -z after pitch 90)
        ra = ta[np.nonzero(ta)[0][0]:np.nonzero(ta)[0][-1] + 1]; rb = tb[np.nonzero(tb)[0][0]:np.nonzero(tb)[0][-1] + 1]
    n = 200
    ra = np.interp(np.linspace(0, len(ra) - 1, n), np.arange(len(ra)), ra)
    rb = np.interp(np.linspace(0, len(rb) - 1, n), np.arange(len(rb)), rb)
    r = np.sqrt(np.maximum(ra * rb, 0))
    mid = r[10:190]
    core = r[40:160]
    trend = gaussian_filter1d(r, 0.08 * n, mode='nearest')
    res = (r - trend)[10:190]
    P = np.abs(np.fft.rfft(res - res.mean())) ** 2
    freqs = np.fft.rfftfreq(len(res), d=1 / len(res))      # cycles per 180 samples = 0.9 length
    per = np.where(freqs > 0, 0.9 / np.maximum(freqs, 1e-9), np.inf)
    band = (per >= 0.04) & (per <= 0.15)
    periodicity = float(P[band].max() / max(P[1:].sum(), 1e-12)) if band.any() else 0.0
    ripple = float(np.sqrt((res ** 2).mean()) / max(mid.mean(), 1e-9))
    return dict(taper=float(np.percentile(mid, 90) / max(np.percentile(mid, 10), 1e-9)),
                tube_uniformity=float(1 - core.std() / max(core.mean(), 1e-9)),
                ripple=ripple, periodicity=periodicity, accordion=ripple * periodicity)


def contour_stats(m):
    m8 = m.astype(np.uint8)
    cs, hier = cv2.findContours(m8, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    if not cs: return {}
    outer = max(cs, key=cv2.contourArea)
    area = m.sum()
    hull = cv2.convexHull(outer)
    ha = cv2.contourArea(hull)
    # see-through holes: background pixels not connected to the border (each hole >= 0.05 % of the area)
    nlab, lab = cv2.connectedComponents((~m).astype(np.uint8), connectivity=4)
    border = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]])).tolist())
    cnt = np.bincount(lab.ravel(), minlength=nlab)
    holes = float(sum(cnt[i] for i in range(1, nlab) if i not in border and cnt[i] >= 0.0005 * area))
    pts = outer[:, 0, :].astype(float)
    per = len(pts)

    def turning(sig):
        x = gaussian_filter1d(pts[:, 0], sig, mode='wrap'); y = gaussian_filter1d(pts[:, 1], sig, mode='wrap')
        st = max(int(sig), 1)
        dx, dy = np.roll(x, -st) - x, np.roll(y, -st) - y
        a = np.arctan2(dy, dx)
        return np.abs(np.angle(np.exp(1j * (np.roll(a, -st) - a)))).sum() / st
    fine, coarse = turning(2.0), turning(max(0.06 * per / 6, 3))
    dt = cv2.distanceTransform(m8, cv2.DIST_L2, 5)
    mx = dt.max()
    x, y, w, h = cv2.boundingRect(outer)
    return dict(solidity=float(area / max(ha, 1)), holes=float(holes / area), jagged=float(max(fine - coarse, 0) / max(fine, 1e-9)),
                core=float((dt >= 0.5 * mx).sum() / area), thin=float(((dt > 0) & (dt < 0.12 * mx)).sum() / area),
                aspect=float(w / max(h, 1)))


def silhouettes(V, F, cell=512):
    out = {}
    for v in ('front', 'side', 'q34'):
        m, _ = silhouette(V, F, v, cell)
        for k, x in contour_stats(m).items():
            out[f'{k}_{v}'] = x
    return out


def head_metrics(V, F, head, area, cell=384):
    hf = head[F].sum(1) >= 2
    out = {}
    if hf.sum() < 4: return out
    # density: triangles per area (relative)
    tot_a, ha = area.sum(), area[hf].sum()
    out['head_density'] = float((hf.sum() / max(ha, 1e-9)) / ((len(F) - hf.sum()) / max(tot_a - ha, 1e-9)))
    out['head_tri_share'] = float(hf.mean())
    for v in ('front', 'q34', 'side'):
        fid, _ = zraster(V, F, v, cell)
        whole = fid >= 0
        vis = (fid >= 0) & hf[np.maximum(fid, 0)]
        fh, _ = zraster(V, F[hf], v, cell, box=_box(V, v, cell))
        own = fh >= 0
        out[f'head_area_{v}'] = float(own.sum() / max(whole.sum(), 1))
        out[f'head_occlusion_{v}'] = float(1 - (vis & own).sum() / max(own.sum(), 1))
        hm, _ = silhouette(V, F[hf], v, cell); bm, _ = silhouette(V, F[~hf], v, cell)
        out[f'head_free_{v}'] = float((hm & ~bm).sum() / max(hm.sum(), 1))
    # neck reach: horizontal distance of the head centroid from the centroid of the rest of the surface / longest extent
    a, b, c, n, ar = tri_geom(V, F)
    cen = (a + b + c) / 3
    hc = (cen[hf] * ar[hf, None]).sum(0) / max(ar[hf].sum(), 1e-9)
    bc = (cen[~hf] * ar[~hf, None]).sum(0) / max(ar[~hf].sum(), 1e-9)
    L = max(np.ptp(V[np.unique(F), 0]), np.ptp(V[np.unique(F), 2]))
    out['head_reach'] = float(np.linalg.norm((hc - bc)[[0, 2]]) / max(L, 1e-9))
    out['head_lift'] = float((hc[1] - bc[1]) / max(np.ptp(V[np.unique(F), 1]), 1e-9))
    return out


def _box(V, view, cell):
    yaw, pitch = VIEWS[view]
    P = V @ rot(yaw, pitch).T
    X, Y = P[:, 0], -P[:, 1]
    return (X.min(), Y.min(), X.max(), Y.max())


def audit(V, F, drawn=None, arch='beast', head=None, flat=None, cell=512):
    V = np.asarray(V, float); F = np.asarray(F, np.int64)
    if drawn is None: drawn = np.ones(len(F), bool)
    Fd = F[drawn]
    fl = None if flat is None else np.asarray(flat, bool)[drawn]
    _, _, _, _, area = tri_geom(V, Fd)
    ok = area > 1e-9
    Fd = Fd[ok]; area = area[ok]; fl = None if fl is None else fl[ok]
    used = np.unique(Fd)
    H = float(np.ptp(V[used, 1])); Lh = float(max(np.ptp(V[used, 0]), np.ptp(V[used, 2])))
    out = dict(H=H, L=Lh, aspect_LH=Lh / max(H, 1e-9))
    c, lab, Fw = construction(V, Fd, area, H)
    out.update(c)
    out.update(tri_quality(V, Fd, area, fl))
    out.update(folds(V, Fw, Fd, area, H))
    out.update(gesture(V, Fd, arch, cell))
    out.update(profile(V, Fd, arch, cell))
    out.update(silhouettes(V, Fd, cell))
    if head is not None:
        out.update(head_metrics(V, Fd, np.asarray(head, bool), area))
    return out


# ----------------------------------------------------------------------------------------------- model files
def load_bin(path, scale=(128, 128)):
    sys.path.insert(0, _AP.fix(r'<ROOT>/tools'))
    import osrscache as OC
    m = OC.decode_model(Path(path).read_bytes())
    V = np.array(m['vertices'], float)
    V[:, 0] *= scale[0] / 128; V[:, 2] *= scale[0] / 128; V[:, 1] *= -scale[1] / 128
    F = np.array(m['faces'], np.int64)
    rt = np.array(m['render_types'] or [0] * len(F))
    al = np.array(m['alpha'] or [0] * len(F))
    drawn = (rt < 2) & (al != 255)
    return V, F, drawn, rt == 1


if __name__ == '__main__':
    a = sys.argv[1:]
    path = a[0]
    sc = tuple(int(x) for x in a[a.index('--scale') + 1].split(',')) if '--scale' in a else (128, 128)
    arch = a[a.index('--arch') + 1] if '--arch' in a else 'beast'
    V, F, drawn, flat = load_bin(path, sc)
    r = audit(V, F, drawn, arch, flat=flat)
    txt = json.dumps(r, indent=1)
    if '--json' in a: Path(a[a.index('--json') + 1]).write_text(txt)
    print(txt)
