"""n2anat.py: region-level anatomical / topological measurements of a boss mesh.  STATUS: UNTESTED.

One code path for the real bosses (n2_measure.py) and for prototypes (blueprint_check.py), so a builder's numbers are
directly comparable with the blueprint ranges.  Every measure REPORTS; none is acceptance.

Input convention: V (nv, 3) float (x across, h UP, z), the creature FACING -z (OSRS models do); F (nf, 3) triangles of
the opaque form only; R (nf,) region name per face.  Lengths are normalised by H (height of the form) or L (its z
extent).  numpy + scipy + OpenCV; reuses research-w3a-npc-anatomy-sculpt/npc_form_audit (read only) for projection,
silhouettes, construction (skins, air slits) and head occlusion.

Measures (all keyed in the returned dict):
  budget      tris, per-region tri count / share / surface-area share / density (tri share / area share)
  frame       H, L, W, L/H, W/H
  limbs       per limb region and side: length/H, girth profile at 9 stations (proximal -> distal) / H, prox / mid /
              dist girth, taper (dist/prox), girth vs torso girth, girth jumps (adjacent stations differing > 35 %)
  loops       per region: 'loop stations' = distinct vertex rings along the region's main axis (vertices projected on the
              axis, clustered at 1.5 % of its length, >= 4 vertices), and median vertices per ring.  An estimate of edge
              loops, not a topological count.
  folds       per region: edge-length share at 8-25 / 25-75 / >75 degrees dihedral, median crease angle (edges > 8 deg)
  spikes      tip vertices (1-ring inside a 40 deg cone, length >= 2.5 % H): count per region, mean length / H
  head        head tris, head size / H, head_free_* / occlusion (npc_form_audit), teeth (down tips on the skull, up tips
              on the jaw, front 60 % of the head), gape angle (skull vs jaw main axes, side plane), mouth negative space
  wings       span / L, wing share of the front silhouette, wing top above the head top / H, head-wing clearance in
              front and 3/4 views (min gap / H, share of the head silhouette overlapped), scallop notches (convexity
              defects deeper than 2 % H on the wing outline in its broadest view), finger tips (spikes)
  neck        neck+head centreline in the side plane: arc length / H, rise angle, inflections (S-curve)
  torso       girth profile along the body axis: chest / pelvis girth ratio
  dorsal      side-view top contour over neck/torso/tail: ridge peaks (prominence >= 1.5 % H): count, mean spacing / L
  humanoid    head height / H, shoulder span / H, stance width / H, weapon-head clearance + overlap (front, 3/4),
              arm flow (girth jumps shoulder -> hand), cape area share and hem notches
  construction  skins, main skin share, air-slit share, floating share (npc_form_audit.construction)
"""
import math
import sys
from pathlib import Path

import numpy as np
import cv2

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'research-w3a-npc-anatomy-sculpt'))
import npc_form_audit as FA  # noqa: E402  read only

HEADS = ('skull', 'jaw', 'horns', 'head')
LIMBS = {'dragon': ('foreleg', 'hindleg'), 'monster': ('arm', 'leg'), 'humanoid': ('arm', 'leg')}


# ------------------------------------------------------------------------------------------------ helpers
def _samples(V, F, area, n=30000, seed=1):
    pts, idx = FA.sample_points(V, F, area, n=n, seed=seed)
    return pts, idx


def _pca(P):
    c = P.mean(0)
    u, s, vt = np.linalg.svd(P - c, full_matrices=False)
    return c, vt


def _girth_profile(P, axis, c, stations=9):
    """girth (sqrt of the two perpendicular p5-p95 spans) in slabs along axis; t from proximal to distal."""
    t = (P - c) @ axis
    lo, hi = np.percentile(t, 1), np.percentile(t, 99)
    L = max(hi - lo, 1e-9)
    tn = (t - lo) / L
    # perpendicular basis
    a = axis / np.linalg.norm(axis)
    tmp = np.array([1.0, 0, 0]) if abs(a[0]) < 0.9 else np.array([0, 1.0, 0])
    b1 = np.cross(a, tmp); b1 /= np.linalg.norm(b1); b2 = np.cross(a, b1)
    out = []
    for k in range(stations):
        s0, s1 = k / stations, (k + 1) / stations
        sel = (tn >= s0) & (tn < s1)
        if sel.sum() < 12:
            out.append(np.nan); continue
        Q = P[sel]
        w = np.percentile(Q @ b1, 95) - np.percentile(Q @ b1, 5)
        d = np.percentile(Q @ b2, 95) - np.percentile(Q @ b2, 5)
        out.append(float(math.sqrt(max(w, 0) * max(d, 0))))
    return np.array(out), float(L)


def _limb(P, anchor, H):
    """one limb's samples P; anchor = torso centroid (proximal end is the one nearer it)."""
    c, vt = _pca(P)
    ax = vt[0]
    t = (P - c) @ ax
    pa, pb = c + ax * np.percentile(t, 2), c + ax * np.percentile(t, 98)
    if np.linalg.norm(pb - anchor) < np.linalg.norm(pa - anchor):
        ax = -ax
    prof, L = _girth_profile(P, ax, c)
    g = prof / H
    gv = g[~np.isnan(g)]
    prox = float(np.nanmean(g[1:3])) if len(gv) else np.nan
    mid = float(np.nanmean(g[3:6])) if len(gv) else np.nan
    dist = float(np.nanmean(g[6:8])) if len(gv) else np.nan
    jumps = int(np.sum(np.abs(np.log(np.maximum(gv[1:], 1e-6) / np.maximum(gv[:-1], 1e-6))) > math.log(1.35))) if len(gv) > 1 else 0
    return dict(length_H=L / H, girth_profile_H=[None if np.isnan(x) else round(float(x), 4) for x in g],
                girth_prox_H=prox, girth_mid_H=mid, girth_dist_H=dist,
                taper=float(dist / prox) if prox and prox > 0 else np.nan, girth_jumps=jumps,
                axis_tilt_deg=float(math.degrees(math.acos(min(1, abs(ax[1]))))))


def weld_vertices(V, F):
    key = np.round(V, 1)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    return inv.ravel()[F], V[first]


def dihedrals(V, F):
    """(edges (m,2) welded ids, f1, f2, angle deg, length, sign (+1 valley, -1 ridge)) for interior 2-face edges."""
    Fw, P = weld_vertices(V, F)
    a, b, c = P[Fw[:, 0]], P[Fw[:, 1]], P[Fw[:, 2]]
    n = np.cross(b - a, c - a); nn = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    E = np.concatenate([Fw[:, [0, 1]], Fw[:, [1, 2]], Fw[:, [2, 0]]])
    fi = np.tile(np.arange(len(F)), 3)
    k = np.sort(E, 1)
    o = np.lexsort((k[:, 1], k[:, 0])); ks, fs = k[o], fi[o]
    same = np.nonzero((ks[1:] == ks[:-1]).all(1))[0]
    # drop edges shared by > 2 faces (non-manifold) by keeping only isolated pairs
    trip = np.zeros(len(ks), bool)
    if len(same) > 1:
        trip[same[1:][np.diff(same) == 1]] = True
    keep = ~trip[same]
    i0 = same[keep]
    e = ks[i0]; f1 = fs[i0]; f2 = fs[i0 + 1]
    ang = np.degrees(np.arccos(np.clip((nn[f1] * nn[f2]).sum(1), -1, 1)))
    L = np.linalg.norm(P[e[:, 0]] - P[e[:, 1]], axis=1)
    cen = (a + b + c) / 3
    sgn = np.sign(((cen[f2] - cen[f1]) * nn[f1]).sum(1))
    return e, f1, f2, ang, L, sgn, Fw, P


def spike_tips(V, F, H, cone=40.0, min_len=0.025):
    """tip vertices: every 1-ring neighbour within `cone` deg of the tip axis, tip length >= min_len * H."""
    Fw, P = weld_vertices(V, F)
    nb = [set() for _ in range(len(P))]
    for a, b, c in Fw:
        nb[a].update((b, c)); nb[b].update((a, c)); nb[c].update((a, b))
    tips = []
    cosc = math.cos(math.radians(cone))
    for i, s in enumerate(nb):
        if len(s) < 3: continue
        Q = P[list(s)]
        m = Q.mean(0)
        axis = P[i] - m; l = np.linalg.norm(axis)
        if l < min_len * H: continue
        axis /= l
        D = P[i] - Q; D /= np.maximum(np.linalg.norm(D, axis=1, keepdims=True), 1e-9)
        if (D @ axis).min() >= cosc:
            tips.append((i, axis, float(l)))
    # face of each tip (for its region): first face using the welded vertex
    vf = {}
    for fi, tri in enumerate(Fw):
        for v in tri: vf.setdefault(int(v), fi)
    return [(P[i], ax, l, vf[i]) for i, ax, l in tips], P


def _sil(V, F, view, cell, box):
    xy, _, s = FA.project(V, view, cell, box)
    m = np.zeros((cell, cell), np.uint8)
    for t in np.round(xy[F] * 4).astype(np.int32):
        cv2.fillConvexPoly(m, t, 1, lineType=cv2.LINE_8, shift=2)
    return m.astype(bool), s


def _box(V, view):
    yaw, pitch = FA.VIEWS[view] if isinstance(view, str) else view
    P = V @ FA.rot(yaw, pitch).T
    return (P[:, 0].min(), -P[:, 1].max(), P[:, 0].max(), -P[:, 1].min())


def clearance(V, F, A, Bm, view, H, cell=512, occluded=True):
    """head-vs-other: min 2D gap / H between the two silhouettes, and share of A's silhouette overlapped by B's."""
    used = np.unique(F)
    box = _box(V[used], view)
    sa, s = _sil(V, F[A], view, cell, box)
    sb, _ = _sil(V, F[Bm], view, cell, box)
    if sa.sum() == 0 or sb.sum() == 0:
        return dict(gap_H=None, overlap=None)
    ov = float((sa & sb).sum() / sa.sum())
    dt = cv2.distanceTransform((~sb).astype(np.uint8), cv2.DIST_L2, 5)
    gap = float(dt[sa].min()) / s / H
    occ = None
    if occluded:
        fid, _ = FA.zraster(V, F, view if not isinstance(view, str) else FA.VIEWS[view], 320, box=box)
        fa, _ = FA.zraster(V, F[A], view if not isinstance(view, str) else FA.VIEWS[view], 320, box=box)
        own = fa >= 0
        vis_b = (fid >= 0) & Bm[np.maximum(fid, 0)]
        occ = float((own & vis_b).sum() / max(own.sum(), 1))
    return dict(gap_H=gap, overlap=ov, occluded=occ)


def notches(mask, depth_px):
    m = mask.astype(np.uint8)
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    n = 0
    for c in cs:
        if len(c) < 8: continue
        hull = cv2.convexHull(c, returnPoints=False)
        try:
            d = cv2.convexityDefects(c, hull)
        except cv2.error:
            continue
        if d is None: continue
        d = np.asarray(d).reshape(-1, 4)
        n += int((d[:, 3] / 256.0 >= depth_px).sum())
    return n


def _inflections(y, thresh_deg=4.0):
    """turning-angle sign changes along a polyline y (k, 2)."""
    if len(y) < 4: return 0
    d = np.diff(y, axis=0); a = np.arctan2(d[:, 1], d[:, 0]); t = np.degrees(np.diff(np.unwrap(a)))
    t = t[np.abs(t) > thresh_deg]
    return int(np.sum(np.sign(t[1:]) != np.sign(t[:-1])))


# ------------------------------------------------------------------------------------------------ main
def measure(V, F, R, family, extra_tags=None):
    V = np.asarray(V, float); F = np.asarray(F, np.int64); R = np.asarray(R, dtype=object)
    _, _, _, _, area = FA.tri_geom(V, F)
    ok = area > 1e-9
    F, R, area = F[ok], R[ok], area[ok]
    used = np.unique(F); U = V[used]
    lo, hi = U.min(0), U.max(0)
    H = float(hi[1] - lo[1]); L = float(hi[2] - lo[2]); Wd = float(hi[0] - lo[0])
    bm_ = ~np.isin(R, ('wing', 'weapon', 'cape', 'other'))
    Ub = V[np.unique(F[bm_])] if bm_.any() else U
    Hb = float(np.ptp(Ub[:, 1])); Lb = float(np.ptp(Ub[:, 2]))
    out = dict(family=family, tris=int(len(F)), H=H, L=L, W=Wd, L_H=L / H, W_H=Wd / H, Hb=Hb, Lb_Hb=Lb / Hb, H_over_Hb=H / Hb)
    regs = sorted(set(R.tolist()))
    # ---- budget
    bud = {}
    for r in regs:
        m = R == r
        bud[r] = dict(tris=int(m.sum()), share=float(m.mean()), area_share=float(area[m].sum() / area.sum()),
                      density=float(m.mean() / max(area[m].sum() / area.sum(), 1e-9)))
    hm = np.isin(R, HEADS)
    bud['HEAD_TOTAL'] = dict(tris=int(hm.sum()), share=float(hm.mean()), area_share=float(area[hm].sum() / area.sum()),
                             density=float(hm.mean() / max(area[hm].sum() / area.sum(), 1e-9)))
    out['budget'] = bud
    # ---- samples
    P, idx = _samples(V, F, area)
    PR = R[idx]
    tor = P[PR == 'torso'] if (PR == 'torso').any() else P
    tc = tor.mean(0)
    cx = float(tc[0])
    # torso girth along body axis (quadrupeds: z; humanoids: h)
    if family == 'humanoid':
        tax = np.array([0, 1.0, 0])
    else:
        tax = np.array([0, 0, -1.0])
    tprof, tL = _girth_profile(tor, tax, tor.mean(0), stations=6)
    out['torso'] = dict(girth_profile_H=[None if np.isnan(x) else round(float(x / H), 4) for x in tprof],
                        girth_H=float(np.nanmedian(tprof) / H), length_H=tL / H,
                        front_back_ratio=float(np.nanmean(tprof[-2:]) / np.nanmean(tprof[:2])) if np.isfinite(tprof).sum() >= 4 else None)
    tg = np.nanmedian(tprof)
    # ---- limbs (split by side of the torso centre)
    limbs = {}
    for r in LIMBS[family]:
        m = PR == r
        if m.sum() < 60: continue
        for side, sm in (('L', P[:, 0] < cx), ('R', P[:, 0] >= cx)):
            Q = P[m & sm]
            if len(Q) < 60: continue
            d = _limb(Q, tc, H)
            d['girth_vs_torso'] = float(d['girth_prox_H'] * H / tg) if tg else None
            for kk in ('girth_prox', 'girth_mid', 'girth_dist', 'length'):
                d[kk + '_Hb'] = float(d[kk + '_H'] * H / Hb) if d.get(kk + '_H') is not None else None
            d['area_share'] = float(len(Q) / len(P))
            limbs[f'{r}_{side}'] = d
    out['limbs'] = limbs
    # ---- loops per region
    Fw, Pw = weld_vertices(V, F)
    loops = {}
    fcx = V[F].mean(1)[:, 0]
    groups_r = []
    for r in regs:
        if r in LIMBS[family] or r == 'wing':
            groups_r += [(f'{r}_L', (R == r) & (fcx < cx)), (f'{r}_R', (R == r) & (fcx >= cx))]
        else:
            groups_r.append((r, R == r))
    for r, m in groups_r:
        vids = np.unique(Fw[m])
        if len(vids) < 12: continue
        Q = Pw[vids]
        c, vt = _pca(Q)
        t = (Q - c) @ vt[0]
        span = max(np.ptp(t), 1e-9)
        ts = np.sort(t); tol = 0.008 * span
        groups, cur = [], [ts[0]]
        for x in ts[1:]:
            if x - cur[-1] <= tol: cur.append(x)
            else: groups.append(cur); cur = [x]
        groups.append(cur)
        sizes = [len(g) for g in groups if len(g) >= 4]
        loops[r] = dict(loop_stations=len(sizes), verts_per_ring=float(np.median(sizes)) if sizes else 0.0,
                        length_H=float(span / H), stations_per_H=float(len(sizes) / max(span / H, 1e-9)))
    out['loops'] = loops
    # ---- folds per region
    e, f1, f2, ang, el, sgn, _, _ = dihedrals(V, F)
    folds = {}
    for r in regs + ['ALL']:
        m = np.ones(len(e), bool) if r == 'ALL' else (R[f1] == r)
        if m.sum() < 10: continue
        a, l = ang[m], el[m]; tot = l.sum()
        cr = a >= 8
        folds[r] = dict(soft=float(l[(a >= 8) & (a < 25)].sum() / tot), crisp=float(l[(a >= 25) & (a < 75)].sum() / tot),
                        hard=float(l[a >= 75].sum() / tot), median_crease_deg=float(np.median(a[cr])) if cr.any() else 0.0,
                        ridge_share=float(l[(a >= 25) & (sgn[m] < 0)].sum() / max(l[a >= 25].sum(), 1e-9)))
    out['folds'] = folds
    # ---- spikes
    tips, _ = spike_tips(V, F, H)
    sp = {}
    for r in regs:
        ls = [l for p, ax, l, fi in tips if R[fi] == r]
        if ls: sp[r] = dict(count=len(ls), mean_len_H=float(np.mean(ls) / H), max_len_H=float(np.max(ls) / H))
    out['spikes'] = sp
    # ---- head
    hv = np.zeros(len(V), bool); hv[np.unique(F[hm])] = True
    head = {}
    if hm.sum() >= 8:
        HP = P[np.isin(PR, HEADS)]
        hlo, hhi = HP.min(0), HP.max(0)
        head = dict(tris=int(hm.sum()), size_H=float(np.ptp(HP[:, 1]) / H), size_Hb=float(np.ptp(HP[:, 1]) / Hb), length_L=float(np.ptp(HP[:, 2]) / L),
                    width_W=float(np.ptp(HP[:, 0]) / Wd), top_vs_body=float((hhi[1] - hi[1]) / H),
                    centre_h=float((HP[:, 1].mean() - lo[1]) / H))
        try:
            hmet = FA.head_metrics(V, F, hv, area, cell=320)
            head.update({k: v for k, v in hmet.items() if k.startswith(('head_free', 'head_occlusion', 'head_area', 'head_density', 'head_reach', 'head_lift'))})
        except Exception as ex:   # noqa: BLE001
            head['head_metrics_error'] = str(ex)[:120]
        # teeth: tips on skull pointing down, on jaw pointing up, in the front 60 % of the head (z small = front)
        zf = hlo[2] + 0.6 * (hhi[2] - hlo[2])
        hidx = np.nonzero(hm)[0]
        htips, _ = spike_tips(V, F[hm], H, cone=45.0, min_len=0.008)
        htips = [(p_, ax, l, hidx[fi]) for p_, ax, l, fi in htips]
        up_t = [l for p, ax, l, fi in htips if R[fi] in ('jaw',) and ax[1] > 0.5 and p[2] <= zf]
        dn_t = [l for p, ax, l, fi in htips if R[fi] in ('skull', 'head') and ax[1] < -0.5 and p[2] <= zf]
        hn_t = [l for p, ax, l, fi in htips if R[fi] in HEADS and l >= 0.025 * H and not (abs(ax[1]) > 0.5 and p[2] <= zf)]
        head.update(teeth_upper=len(dn_t), teeth_lower=len(up_t), teeth_mean_len_H=float(np.mean(up_t + dn_t) / H) if (up_t or dn_t) else 0.0,
                    head_spikes_other=len(hn_t))
        # gape angle at the hinge: hinge = rear-most jaw point; upper tip = lowest skull point in the front 12 % of the
        # head; lower tip = front-most jaw point.  Side plane (z, h).
        sk, jw = P[PR == ('skull' if (PR == 'skull').any() else 'head')], P[PR == 'jaw']
        if len(sk) > 40 and len(jw) > 40:
            hz0 = min(sk[:, 2].min(), jw[:, 2].min()); hz1 = max(sk[:, 2].max(), jw[:, 2].max())
            fr12 = hz0 + 0.12 * (hz1 - hz0)
            jr = jw[jw[:, 2] >= np.percentile(jw[:, 2], 97)]; hinge = np.median(jr, 0)
            jt = jw[jw[:, 2] <= np.percentile(jw[:, 2], 3)]; lower = np.median(jt, 0)
            st = sk[sk[:, 2] <= fr12]
            upper = np.median(st[st[:, 1] <= np.percentile(st[:, 1], 25)], 0) if len(st) > 8 else np.median(sk[sk[:, 2] <= np.percentile(sk[:, 2], 3)], 0)
            u2, l2 = (upper - hinge)[[2, 1]], (lower - hinge)[[2, 1]]
            head['gape_deg'] = float(math.degrees(math.acos(np.clip(u2 @ l2 / max(np.linalg.norm(u2) * np.linalg.norm(l2), 1e-9), -1, 1))))
            head['jaw_length_head'] = float(np.linalg.norm(l2) / max(hz1 - hz0, 1e-9))
            # mouth negative space: side-view hull of skull+jaw minus their silhouette, front half of the head only
            Fh = F[np.isin(R, ('skull', 'jaw', 'head'))]
            box = _box(V[np.unique(Fh)], 'side')
            sm, s = _sil(V, Fh, 'side', 384, box)
            cs, _ = cv2.findContours(sm.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
            if cs:
                hull = np.zeros_like(sm, np.uint8)
                cv2.fillPoly(hull, [cv2.convexHull(np.vstack(cs))], 1)
                gap = hull.astype(bool) & ~sm
                # keep the front half: side view, front (-z) is on the right or left -> take the half holding the jaw tip
                xs = np.nonzero(sm.any(0))[0]; mid = (xs.min() + xs.max()) // 2
                jx, _, _ = FA.project(V[np.unique(F[R == 'jaw'])], 'side', 384, box)
                front_right = jx[:, 0].mean() > mid
                half = np.zeros_like(gap); half[:, mid:] = True
                if not front_right: half = ~half
                head['mouth_negative_share'] = float((gap & half).sum() / max(sm.sum(), 1))
    out['head'] = head
    # ---- neck (dragons / monsters with a neck region): centreline over neck+head in the side plane
    if (PR == 'neck').any():
        Q = P[np.isin(PR, ('neck', 'skull', 'jaw', 'head'))]
        zz = Q[:, 2]; bins = np.linspace(zz.min(), zz.max(), 11)
        cl = []
        for b0, b1 in zip(bins[:-1], bins[1:]):
            s = (zz >= b0) & (zz < b1)
            if s.sum() > 10: cl.append((-(b0 + b1) / 2, float(np.median(Q[s, 1]))))
        cl = np.array(cl)
        N = P[PR == 'neck']
        c, vt = _pca(N); a = vt[0]
        arc = float(np.sum(np.linalg.norm(np.diff(cl, axis=0), axis=1))) if len(cl) > 1 else 0.0
        out['neck'] = dict(length_H=float(np.ptp((N - c) @ a) / H), length_Hb=float(np.ptp((N - c) @ a) / Hb), centreline_arc_H=arc / H,
                           rise_deg=float(math.degrees(math.atan2(abs(a[1]), math.hypot(a[0], a[2])))),
                           inflections=_inflections(cl, 10.0), share_of_L=float(np.ptp(N[:, 2]) / L))
    # ---- wings
    if (R == 'wing').any():
        Wm = R == 'wing'
        WP = P[PR == 'wing']
        wg = dict(span_L=float(np.ptp(WP[:, 0]) / L), span_H=float(np.ptp(WP[:, 0]) / H),
                  top_above_head_H=float((WP[:, 1].max() - (P[np.isin(PR, HEADS), 1].max() if hm.any() else hi[1])) / H),
                  top_above_head_Hb=float((WP[:, 1].max() - (P[np.isin(PR, HEADS), 1].max() if hm.any() else hi[1])) / Hb))
        box = _box(U, 'front')
        sw, s = _sil(V, F[Wm], 'front', 512, box); sall, _ = _sil(V, F, 'front', 512, box)
        wg['front_silhouette_share'] = float(sw.sum() / max(sall.sum(), 1))
        if hm.any():
            for v in ('front', 'q34'):
                c = clearance(V, F, hm, Wm, v, H); wg[f'head_gap_{v}_H'] = c['gap_H']; wg[f'head_overlap_{v}'] = c['overlap']; wg[f'head_occluded_{v}'] = c['occluded']
        best = None
        for v in ('front', 'top', 'side'):
            bx = _box(V[np.unique(F[Wm])], v)
            m, s2 = _sil(V, F[Wm], v, 512, bx)
            if best is None or m.sum() > best[0].sum(): best = (m, s2, v)
        wg['scallop_notches'] = notches(best[0], 0.02 * H * best[1]); wg['scallop_view'] = best[2]
        wg['finger_tips'] = sp.get('wing', {}).get('count', 0)
        out['wings'] = wg
    # ---- dorsal ridge (side-view top contour across the body without head / wing / weapon)
    bodym = np.isin(R, ('neck', 'torso', 'tail', 'carapace'))
    if bodym.sum() > 30 and family != 'humanoid':
        bx = _box(V[np.unique(F[bodym])], 'side')
        m, s = _sil(V, F[bodym], 'side', 640, bx)
        cols = np.nonzero(m.any(0))[0]
        top = np.array([np.nonzero(m[:, x])[0].min() for x in cols], float)
        prof = -top
        from scipy.signal import find_peaks
        pk, pr = find_peaks(prof, prominence=0.015 * H * s)
        spac = np.diff(cols[pk]) / s / L if len(pk) > 1 else np.array([])
        out['dorsal'] = dict(ridge_peaks=int(len(pk)), mean_spacing_L=float(spac.mean()) if len(spac) else None,
                             spacing_cv=float(spac.std() / spac.mean()) if len(spac) > 1 else None,
                             mean_prominence_H=float(pr['prominences'].mean() / s / H) if len(pk) else 0.0)
    # ---- monsters: shoulder vs head, fists
    if family in ('monster', 'humanoid') and hm.any() and (PR == 'arm').any():
        AP = P[PR == 'arm']
        out['shoulder_vs_head'] = dict(arm_top_minus_head_top_H=float((AP[:, 1].max() - P[np.isin(PR, HEADS), 1].max()) / Hb),
                                       head_top_vs_body_top_H=float((P[np.isin(PR, HEADS), 1].max() - hi[1]) / H))
    # ---- humanoids
    if family == 'humanoid':
        hu = {}
        if hm.any():
            HP = P[np.isin(PR, HEADS)]
            hu['head_height_H'] = float(np.ptp(HP[:, 1]) / H); hu['head_height_Hb'] = float(np.ptp(HP[:, 1]) / Hb)
        blo = Ub.min(0)
        AP = P[PR == 'arm']
        if len(AP):
            up = AP[AP[:, 1] > blo[1] + 0.55 * Hb]
            hu['shoulder_span_H'] = float(np.ptp(up[:, 0]) / H) if len(up) > 10 else None
            hu['shoulder_span_Hb'] = float(np.ptp(up[:, 0]) / Hb) if len(up) > 10 else None
        LP = P[PR == 'leg']
        if len(LP):
            gr = LP[LP[:, 1] < blo[1] + 0.12 * Hb]
            hu['stance_width_H'] = float(np.ptp(gr[:, 0]) / H) if len(gr) > 10 else None
            hu['stance_depth_H'] = float(np.ptp(gr[:, 2]) / H) if len(gr) > 10 else None
            hu['stance_width_Hb'] = float(np.ptp(gr[:, 0]) / Hb) if len(gr) > 10 else None
            hu['stance_depth_Hb'] = float(np.ptp(gr[:, 2]) / Hb) if len(gr) > 10 else None
        wm = R == 'weapon'
        if wm.any() and hm.any():
            for v in ('front', 'q34'):
                c = clearance(V, F, hm, wm, v, Hb); hu[f'weapon_head_gap_{v}_H'] = c['gap_H']; hu[f'weapon_head_overlap_{v}'] = c['overlap']; hu[f'weapon_head_occluded_{v}'] = c['occluded']
            WPn = P[PR == 'weapon']
            hu['weapon_reach_H'] = float(max(np.ptp(WPn[:, 0]), np.ptp(WPn[:, 1]), np.ptp(WPn[:, 2])) / Hb)
            hu['weapon_share'] = float(wm.mean())
        cm = R == 'cape'
        if cm.any():
            hu['cape_area_share'] = float(area[cm].sum() / area.sum())
            bx = _box(V[np.unique(F[cm])], (180.0, 0.0))
            mm, s = _sil(V, F[cm], (180.0, 0.0), 512, bx)
            hu['cape_hem_notches'] = notches(mm, 0.015 * H * s)
        out['humanoid'] = hu
    # ---- construction
    try:
        c, _, _ = FA.construction(V, F, area, H)
        out['construction'] = c
    except Exception as ex:   # noqa: BLE001
        out['construction'] = dict(error=str(ex)[:120])
    return out


# ------------------------------------------------------------------------------------------------ metric access
def get_metric(d, spec):
    """'a.b.c' path; 'limb:REGION:key' (mean over sides); 'ratio:PATH/PATH'; 'sum_spikes'."""
    if spec.startswith('limb:'):
        _, reg, key = spec.split(':')
        vals = [v[key] for k, v in d.get('limbs', {}).items() if k.rsplit('_', 1)[0] == reg and v.get(key) is not None]
        return float(np.mean(vals)) if vals else None
    if spec.startswith('ratio:'):
        a, b = spec[6:].split('/')
        x, y = get_metric(d, a), get_metric(d, b)
        return float(x / y) if x is not None and y not in (None, 0) else None
    if spec == 'sum_spikes':
        return int(sum(v['count'] for v in d.get('spikes', {}).values()))
    cur = d
    for p in spec.split('.'):
        if isinstance(cur, dict) and p in cur: cur = cur[p]
        else: return None
    return cur


def stations_along(P, PR, regions, axis, n, H, lo_hi=None):
    """cross-section table of the samples of `regions`: axis 'z' (body length, front = 0 -> 1 rear reversed to
    f 0 rear .. 1 front) or 'h' (height 0 ground .. 1 top).  Each station: t, centre_h/H (or centre_z), width/H,
    depth/H (height for 'z'), dominant region."""
    m = np.isin(PR, regions)
    Q, QR = P[m], PR[m]
    if axis == 'z':
        z0, z1 = lo_hi if lo_hi else (Q[:, 2].min(), Q[:, 2].max())
        t = 1 - (Q[:, 2] - z0) / max(z1 - z0, 1e-9)
    else:
        z0, z1 = lo_hi if lo_hi else (Q[:, 1].min(), Q[:, 1].max())
        t = (Q[:, 1] - z0) / max(z1 - z0, 1e-9)
    rows = []
    for k in range(n):
        s0, s1 = k / n, (k + 1) / n
        sel = (t >= s0) & (t < s1 + (1e-9 if k == n - 1 else 0))
        if sel.sum() < 10:
            rows.append(dict(t=round((s0 + s1) / 2, 3), n=int(sel.sum()))); continue
        S = Q[sel]
        w = np.percentile(S[:, 0], 97) - np.percentile(S[:, 0], 3)
        if axis == 'z':
            d2 = np.percentile(S[:, 1], 97) - np.percentile(S[:, 1], 3); c = np.median(S[:, 1])
            row = dict(t=round((s0 + s1) / 2, 3), centre_h_H=round(float(c / H), 4), width_H=round(float(w / H), 4),
                       height_H=round(float(d2 / H), 4))
        else:
            d2 = np.percentile(S[:, 2], 97) - np.percentile(S[:, 2], 3); c = np.median(S[:, 2])
            row = dict(t=round((s0 + s1) / 2, 3), centre_z_H=round(float(c / H), 4), width_H=round(float(w / H), 4),
                       depth_H=round(float(d2 / H), 4))
        vals, cnt = np.unique(QR[sel], return_counts=True)
        row['region'] = str(vals[np.argmax(cnt)]); row['n'] = int(sel.sum())
        rows.append(row)
    return rows
