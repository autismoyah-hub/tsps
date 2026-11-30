"""craftgeo: per-face geometry measures shared by paint_study.py, osrs_paint.py and blender_preflight.py.

Pure numpy + mathutils (BVHTree). Runs inside Blender 5.2 (bundled numpy and mathutils); outside Blender the
cavity term falls back to a slow numpy ray test, fine for meshes of a few hundred faces only.

Coordinates are GAME UNITS, y UP (x, y_up, z), faces are index triples whose plain cross product
(b - a) x (c - a) points OUT of the object (the blender_kit / author.py convention). A raw cache model
(y down) is OUTWARD in its own y-down frame (the client's normal is exactly that cross product); `from_cache()`
flips y AND reverses each face's winding so the cross product stays outward (checked on the study corpus:
`outward_score` > 0 for every model; see PAINT-STUDY.md).

Every number is deterministic: ray directions are a fixed Fibonacci hemisphere, rotated per face by a fixed
golden-angle twist, so the same mesh always gives the same cavity values.
"""
import math
import numpy as np

try:
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
except ImportError:          # outside Blender
    Vector = BVHTree = None

# The client's model light (model_light.rs, world_actors.rs, item_icon.rs): brightness = ambient + n_raw . DIR / k,
# with n_raw = (b - a) x (c - a) in the cache's y-down coordinates.
CLIENT_LIGHT_RAW = np.array([-50.0, -10.0, -50.0])


def from_cache(m, recolors=(), keep_translucent=False):
    """Decoded osrscache model -> dict(V y-up float, F int, colors, textures, alpha, keep mask, lit).
    keep = faces that are drawn opaque (render type 2/3 hidden and alpha 255 removed; translucent removed
    unless keep_translucent)."""
    V = np.array(m['vertices'], float).reshape(-1, 3)
    F = np.array(m['faces'], int).reshape(-1, 3)
    col = np.array(m['colors'], int)
    for a, b in recolors:
        col[col == a] = b
    tex = np.array(m.get('face_textures') or [-1] * len(F), int)
    alpha = np.array(m.get('alpha') or [0] * len(F), int)
    rt = np.array(m.get('render_types') or [0] * len(F), int)
    keep = ((rt & 3) < 2) & (alpha < 255)
    if not keep_translucent:
        keep &= alpha == 0
    # the client's own brightness term, before ambient/contrast (sign and direction exactly as the client)
    t = V[F]
    nraw = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    nl = np.linalg.norm(nraw, axis=1); nl[nl == 0] = 1
    lit = (nraw / nl[:, None]) @ (CLIENT_LIGHT_RAW / np.linalg.norm(CLIENT_LIGHT_RAW))
    Vy = V.copy(); Vy[:, 1] *= -1
    return dict(V=Vy, F=F[:, ::-1].copy(), colors=col, textures=tex, alpha=alpha, keep=keep, lit=lit,
                flat=(rt & 3) == 1)


def hsl_split(c):
    c = np.asarray(c, int)
    return (c >> 10) & 63, (c >> 7) & 7, c & 127


def pack(h, s, l):
    return (int(h) << 10) | (int(s) << 7) | int(l)


def face_frame(V, F):
    t = V[F]
    cr = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    a2 = np.linalg.norm(cr, axis=1)
    n = cr / np.where(a2 == 0, 1, a2)[:, None]
    return n, t.mean(1), a2 / 2


def outward_score(V, F):
    """> 0 when the cross-product normals point away from the mesh centre on area average."""
    n, c, a = face_frame(V, F)
    return float((a * ((c - c.mean(0)) * n).sum(1)).sum() / max(a.sum(), 1e-9) /
                 max(np.linalg.norm(V.max(0) - V.min(0)), 1e-9))


def edges(V, F, weld=0.5):
    """Manifold-ish edge pairs between faces that share an edge position (positions welded to `weld` units).
    Returns arrays fa, fb, length, signed dihedral in degrees (+ convex, - concave)."""
    key = np.round(V / weld).astype(np.int64)
    _, vid = np.unique(key, axis=0, return_inverse=True)
    vid = vid.ravel()
    table = {}
    for fi, (a, b, c) in enumerate(F):
        for p, q in ((a, b), (b, c), (c, a)):
            k = (min(vid[p], vid[q]), max(vid[p], vid[q]))
            if k[0] == k[1]:
                continue
            table.setdefault(k, []).append((fi, p, q))
    n, cen, _ = face_frame(V, F)
    fa, fb, ln = [], [], []
    for k, lst in table.items():
        if len(lst) < 2:
            continue
        # pair every face on the edge with every other (non-manifold edges count each pair once)
        for i in range(len(lst)):
            for j in range(i + 1, len(lst)):
                fa.append(lst[i][0]); fb.append(lst[j][0])
                ln.append(np.linalg.norm(V[lst[i][1]] - V[lst[i][2]]))
    fa = np.array(fa, int); fb = np.array(fb, int); ln = np.array(ln, float)
    if not len(fa):
        return fa, fb, ln, np.zeros(0)
    cosang = np.clip((n[fa] * n[fb]).sum(1), -1, 1)
    ang = np.degrees(np.arccos(cosang))
    # convex when the neighbour's centroid lies behind this face's plane
    side = ((cen[fb] - cen[fa]) * n[fa]).sum(1)
    sign = np.where(side < 0, 1.0, -1.0)
    return fa, fb, ln, ang * sign


def per_face_edges(nf, fa, fb, ln, dih, firm=30.0):
    """convex: length-weighted mean signed dihedral of a face's edges (deg);
    concave_share / convex_share: share of the face's shared-edge length that folds >= `firm` degrees."""
    tot = np.zeros(nf); sdih = np.zeros(nf); cc = np.zeros(nf); cv = np.zeros(nf)
    for idx in (fa, fb):
        np.add.at(tot, idx, ln)
        np.add.at(sdih, idx, ln * dih)
        np.add.at(cc, idx, ln * (dih <= -firm))
        np.add.at(cv, idx, ln * (dih >= firm))
    t = np.where(tot == 0, 1, tot)
    return sdih / t, cc / t, cv / t


def _hemisphere(nr):
    """cosine-weighted Fibonacci hemisphere around +z (fixed)."""
    k = np.arange(nr) + 0.5
    u = k / nr
    phi = k * math.pi * (3 - math.sqrt(5))
    r = np.sqrt(u)
    return np.stack([r * np.cos(phi), r * np.sin(phi), np.sqrt(1 - u)], 1)


def cavity(V, F, mask=None, rays=48, reach=None, occluders=None):
    """Per-face openness in [0, 1]: share of a cosine-weighted hemisphere of `rays` rays from the face centre that
    escape within `reach` game units (default 0.22 x the bounding-box diagonal, at least 16). 1 = fully exposed,
    lower = in a cavity / crevice / under an overhang. `mask` limits which faces are evaluated (others get nan);
    `occluders` (bool per face) limits which faces block rays (default all)."""
    n, c, a = face_frame(V, F)
    diag = float(np.linalg.norm(V.max(0) - V.min(0)))
    reach = reach or max(16.0, 0.22 * diag)
    occ = np.ones(len(F), bool) if occluders is None else np.asarray(occluders, bool)
    mask = np.ones(len(F), bool) if mask is None else np.asarray(mask, bool)
    H = _hemisphere(rays)
    out = np.full(len(F), np.nan)
    # build a frame per face
    helper = np.where(np.abs(n[:, 0:1]) < 0.9, np.array([[1.0, 0, 0]]), np.array([[0, 1.0, 0]]))
    t1 = np.cross(n, helper); t1 /= np.maximum(np.linalg.norm(t1, axis=1), 1e-12)[:, None]
    t2 = np.cross(n, t1)
    golden = math.pi * (3 - math.sqrt(5))
    if BVHTree is not None:
        occF = F[occ]
        tree = BVHTree.FromPolygons([tuple(map(float, v)) for v in V], [tuple(map(int, f)) for f in occF],
                                    all_triangles=True, epsilon=0.0)
        occ_idx = np.nonzero(occ)[0]
        for i in np.nonzero(mask)[0]:
            if a[i] <= 0:
                continue
            tw = golden * i
            ct, st = math.cos(tw), math.sin(tw)
            hx = H[:, 0] * ct - H[:, 1] * st
            hy = H[:, 0] * st + H[:, 1] * ct
            dirs = hx[:, None] * t1[i] + hy[:, None] * t2[i] + H[:, 2:3] * n[i]
            eps = 0.02 + 0.002 * math.sqrt(a[i])
            o = Vector(tuple(c[i] + n[i] * eps))
            free = 0
            for d in dirs:
                hit = tree.ray_cast(o, Vector(tuple(d)), reach)
                if hit[0] is None or occ_idx[hit[2]] == i:
                    free += 1
            out[i] = free / rays
        return out
    # numpy fallback (Moller-Trumbore against every occluder)
    T = V[F[occ]]
    e1 = T[:, 1] - T[:, 0]; e2 = T[:, 2] - T[:, 0]
    for i in np.nonzero(mask)[0]:
        tw = golden * i
        ct, st = math.cos(tw), math.sin(tw)
        hx = H[:, 0] * ct - H[:, 1] * st; hy = H[:, 0] * st + H[:, 1] * ct
        dirs = hx[:, None] * t1[i] + hy[:, None] * t2[i] + H[:, 2:3] * n[i]
        o = c[i] + n[i] * 0.05
        p = np.cross(dirs[:, None, :], e2[None]); det = (e1[None] * p).sum(2)
        ok = np.abs(det) > 1e-9; inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
        s = o - T[:, 0]; u = (s[None] * p).sum(2) * inv
        q = np.cross(s[None], e1[None]); v = (dirs[:, None, :] * q).sum(2) * inv
        tt = (e2[None] * q).sum(2) * inv
        hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (tt > 1e-4) & (tt < reach)
        out[i] = 1 - hit.any(1).mean()
    return out


def shells(F, nv):
    """connected components by shared vertex index; returns label per face."""
    parent = np.arange(nv)

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    for a, b, c in F:
        ra, rb, rc = find(a), find(b), find(c)
        parent[rb] = ra; parent[find(rc)] = ra
    roots = np.array([find(f[0]) for f in F])
    _, lab = np.unique(roots, return_inverse=True)
    return lab.ravel()


def wcorr(x, y, w):
    w = np.asarray(w, float)
    if w.sum() <= 0 or len(x) < 3:
        return float('nan')
    mx = (w * x).sum() / w.sum(); my = (w * y).sum() / w.sum()
    vx = (w * (x - mx) ** 2).sum(); vy = (w * (y - my) ** 2).sum()
    if vx <= 0 or vy <= 0:
        return 0.0
    return float((w * (x - mx) * (y - my)).sum() / math.sqrt(vx * vy))


def wmean(x, w):
    w = np.asarray(w, float)
    return float((w * x).sum() / w.sum()) if w.sum() > 0 else float('nan')


def wquant(x, w, q):
    o = np.argsort(x); cw = np.cumsum(w[o]); cw /= cw[-1]
    return float(x[o][np.searchsorted(cw, q).clip(0, len(x) - 1)])


def hue_delta(a, b):
    """signed circular difference a - b on the 64-step hue wheel, in (-32, 32]."""
    d = (np.asarray(a, float) - np.asarray(b, float) + 32) % 64 - 32
    return d
