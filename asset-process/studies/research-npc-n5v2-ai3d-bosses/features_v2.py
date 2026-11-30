"""features_v2.py: per-face anatomical features on the repaired master for roles_v2 (UNTESTED).
concave     groove depth: (Laplacian-smoothed position - position) . vertex normal, game units, + = inside a crevice
tip         0 at the base of a spike / horn component, 1 at its far end (Euclidean from the component's base ring)
plate_phase position inside a belly plate (0..1), from graph distance down the belly from the throat, period PLATE u
in_gape / gape_depth   Ignithrax mouth cavern: head faces whose normal ray meets the opposite jaw within 70 u
near_eye    head faces within 7 u of an eye face"""
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components, dijkstra
from scipy.spatial import cKDTree
import n5lib as N

PLATE = 26.0


def vertex_normals(V, F):
    c, n, ar = N.face_geom(V, F); vn = np.zeros_like(V)
    for k in range(3): np.add.at(vn, F[:, k], n * ar[:, None])
    return vn / np.maximum(np.linalg.norm(vn, axis=1), 1e-12)[:, None]


def concavity(V, F, iters=10):
    E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); E = np.concatenate([E, E[:, ::-1]])
    A = coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), shape=(len(V), len(V))).tocsr(); A.data[:] = 1
    deg = np.asarray(A.sum(1)).ravel(); S = V.copy()
    for _ in range(iters):
        S = 0.5 * S + 0.5 * (A @ S) / np.maximum(deg, 1)[:, None]
    d = ((S - V) * vertex_normals(V, F)).sum(1)
    return d[F].mean(1)


def face_graph(F, mask, c):
    fa, fb, _, _ = N.face_adjacency(F)
    k = mask[fa] & mask[fb]
    w = np.linalg.norm(c[fa[k]] - c[fb[k]], axis=1) + 1e-6
    return coo_matrix((np.r_[w, w], (np.r_[fa[k], fb[k]], np.r_[fb[k], fa[k]])), shape=(len(F), len(F))).tocsr(), fa, fb


def tipness(F, mask, c):
    """per connected component of `mask`: distance from the component's base (faces bordering outside) / max."""
    out = np.zeros(len(F)); G, fa, fb = face_graph(F, mask, c)
    nc, comp = connected_components(G, directed=False)
    border = np.zeros(len(F), bool); b = mask[fa] != mask[fb]; border[fa[b]] = True; border[fb[b]] = True
    border &= mask
    for s in np.unique(comp[mask]):
        m = mask & (comp == s); bm = m & border
        if not bm.any(): continue
        base = c[bm].mean(0); d = np.linalg.norm(c[m] - base, axis=1)
        out[m] = d / max(d.max(), 1e-6)
    return out


def plate_phase(F, c, mask, start):
    G, _, _ = face_graph(F, mask, c)
    src = np.nonzero(mask & start)[0]
    ph = np.full(len(F), 0.5)
    if len(src) == 0: return ph, np.zeros(len(F))
    d = dijkstra(G, directed=False, indices=src, min_only=True)
    ok = np.isfinite(d) & mask
    ph[ok] = (d[ok] % PLATE) / PLATE
    dist = np.where(ok, d, 0)
    return ph, dist


def gape(V, F, c, n, head, reach=70.0, step=2.0):
    """march each head face's normal ray; inside the gape it meets the opposite jaw's surface (within `reach`) with an
    opposing normal.  Outer skin rays leave into open air.  Uses surface samples + a KD tree (no ray library)."""
    hidx = np.nonzero(head)[0]
    pts, fid = N.surface_points(V, F[hidx]); fid = hidx[fid]
    tree = cKDTree(pts)
    hit = np.zeros(len(F), bool); dist = np.full(len(F), np.inf)
    o = c[hidx] + n[hidx] * 1.5
    alive = np.ones(len(hidx), bool)
    for t in np.arange(step, reach, step):
        q = o + n[hidx] * t
        dd, j = tree.query(q, distance_upper_bound=step)
        ok = alive & np.isfinite(dd)
        if ok.any():
            g = fid[j[ok]]
            opp = (n[g] * n[hidx[ok]]).sum(1) < -0.2
            idx = np.nonzero(ok)[0][opp]
            hit[hidx[idx]] = True; dist[hidx[idx]] = t; alive[idx] = False
    return hit, dist


def compute(boss, V, F, alb, head):
    c, n, ar = N.face_geom(V, F); L, C, H = N.lab_feats(alb)
    f = dict(x=c[:, 0], y=c[:, 1], z=c[:, 2], nx=n[:, 0], ny=n[:, 1], nz=n[:, 2], L=L, C=C, H=H, head=head)
    f['concave'] = concavity(V, F)
    if boss == 'ignithrax':
        pale = (L > 42) & (C < 16)
        bel = ~head & (np.abs(c[:, 0]) <= 105) & (c[:, 1] < 120) & (c[:, 2] > 95) & (L > 22) & (C < 16) & (n[:, 2] < 0.35)
        throat = bel & (c[:, 2] > np.percentile(c[bel, 2], 92))
        f['plate_phase'], f['belly_dist'] = plate_phase(F, c, bel, throat)
        snout = head & (c[:, 1] < -365) & (c[:, 2] < 372) & ~pale
        pink = ((H < 45) | (H > 330)) & (C > 7)           # the TRELLIS mouth interior is the only pink in the head
        hit, dist = gape(V, F, c, n, head)
        f['in_gape'] = snout & (pink | (hit & (C > 5)))
        g = f['in_gape']
        d = np.zeros(len(F))
        if g.any():
            yy = c[:, 1]; d[g] = (yy[g] - yy[g].min()) / max(np.ptp(yy[g]), 1e-6)
        f['gape_depth'] = d
        # wing arm (dark bone of the wing) and the membrane faces that border it (molten inner leading-edge seam)
        wing = (np.abs(c[:, 0]) > 105) & (c[:, 2] > 230) & ~head
        arm = wing & (L < 14) & (C < 6.5)
        f['near_arm'] = np.zeros(len(F), bool)
        if arm.any():
            dd, _ = cKDTree(c[arm]).query(c, distance_upper_bound=8.0); f['near_arm'] = np.isfinite(dd) & ~arm
    else:
        tan = (L > 18) & (C > 5) & (H > 55) & (H < 105)
        x, z = np.abs(c[:, 0]), c[:, 2]
        spike = tan & ~head & (((x > 140) & (z > 335)) | ((x > 212) & (z > 140) & (z < 300)))
        horn = head & (z > 395)
        f['tip'] = np.maximum(tipness(F, spike, c), tipness(F, horn, c))
        warm = (C >= 18) & (L > 20) & (H > 40) & (H < 100)
        eye = head & warm & (z > 330) & (z < 395)
        f['near_eye'] = np.zeros(len(F), bool)
        if eye.any():
            dd, _ = cKDTree(c[eye]).query(c, distance_upper_bound=7.0); f['near_eye'] = np.isfinite(dd) & ~eye
        # back carapace grooves: faces darker than their 18 u neighbourhood by > 5 L* (the TRELLIS stripes = crevices)
        back = (c[:, 1] > 10) & (c[:, 2] > 185) & (x < 125) & ~head
        car = back & (L > 12) & (C > 5)
        rel = np.zeros(len(F))
        if car.any():
            idx = cKDTree(c[car]).query_ball_point(c[car], 18.0); Lc = L[car]
            rel[car] = Lc - np.array([Lc[i].mean() for i in idx])
        f['groove_rel'] = rel
    return f
