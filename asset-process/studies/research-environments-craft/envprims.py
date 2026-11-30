"""envprims.py: shared geometry core for osrs_arch.py and osrs_organic.py.  Pure Python + numpy (no bpy).

Conventions are osrs_mesh's (imported read-only from tools-blender-craft): GAME UNITS, (x, y_up, z), the front view
looks from -z, a builder returns an `om.Shape` whose faces wind so that (b - a) x (c - a) points OUT, with a part tag
per face. Every helper here keeps shells CLOSED (each edge used by exactly two faces), so `om.orient` can fix the
winding per shell by signed volume and `validate()` can prove the export will be clean.

  hull(points)                      3-D convex hull (incremental; fine for <= 200 points) -> list of outward triangles
  subdivide(shape, levels, jitter)  1 -> 4 midpoint split, deterministic radial jitter (floor-contact points stay put)
  loft_caps(...)                    rings -> closed loft (fan caps); thin wrapper over osrs_mesh._loft
  extrude(poly2d, z0, z1, tags)     closed prism from a simple 2-D polygon (x, y) between two z planes
  validate(shape)                   the export-time faults, measured on whole-unit-rounded positions (the exporter's weld)
  rng(seed)                         numpy Generator: every builder is deterministic for a seed
"""
import collections
import hashlib
import math
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
CRAFT = HERE.parent / 'tools-blender-craft'
if str(CRAFT) not in sys.path:
    sys.path.insert(0, str(CRAFT))
import osrs_mesh as om          # read-only dependency

TAU = 2 * math.pi
Shape = om.Shape


def rng(seed):
    return np.random.default_rng(int(seed) & 0xffffffff)


def stable_noise(p, seed=0):
    """deterministic value in [-1, 1] from a position (rounded to 0.01) and a seed: shared vertices get the same
    jitter no matter which face computes them, so subdivided meshes stay welded."""
    key = ('%d|' % seed + '|'.join('%.2f' % x for x in p)).encode()
    return int.from_bytes(hashlib.blake2b(key, digest_size=4).digest(), 'big') / 0x7fffffff - 1.0


# ------------------------------------------------------------------ convex hull
def hull(points, eps=1e-7):
    """Convex hull of 3-D points -> list of index triples, each wound outward ((b-a) x (c-a) points out).
    Points strictly inside are dropped; coplanar extra points on a face are ignored (callers jitter their points)."""
    P = np.asarray(points, float)
    n = len(P)
    if n < 4:
        raise ValueError('hull needs 4 points')
    # initial tetrahedron: two far points, the farthest from their line, the farthest from that plane
    i0 = int(np.argmin(P[:, 0])); i1 = int(np.argmax(np.linalg.norm(P - P[i0], axis=1)))
    d = P[i1] - P[i0]
    i2 = int(np.argmax(np.linalg.norm(np.cross(P - P[i0], d), axis=1)))
    nrm = np.cross(P[i1] - P[i0], P[i2] - P[i0])
    i3 = int(np.argmax(np.abs((P - P[i0]) @ nrm)))
    if abs((P[i3] - P[i0]) @ nrm) < eps:
        raise ValueError('hull: points are coplanar')
    cen = P[[i0, i1, i2, i3]].mean(0)
    faces = []

    def add(a, b, c):
        nn = np.cross(P[b] - P[a], P[c] - P[a])
        if (P[a] - cen) @ nn < 0:
            b, c = c, b
        faces.append((a, b, c))
    for a, b, c in ((i0, i1, i2), (i0, i1, i3), (i0, i2, i3), (i1, i2, i3)):
        add(a, b, c)
    for p in range(n):
        if p in (i0, i1, i2, i3):
            continue
        vis = []
        for f in faces:
            a, b, c = f
            nn = np.cross(P[b] - P[a], P[c] - P[a])
            ln = np.linalg.norm(nn)
            if ln > 0 and (P[p] - P[a]) @ nn / ln > eps:
                vis.append(f)
        if not vis:
            continue
        edges = collections.Counter()
        for a, b, c in vis:
            for e in ((a, b), (b, c), (c, a)):
                edges[e] += 1
        horizon = [e for e in edges if (e[1], e[0]) not in edges]
        vs = set(vis)
        faces = [f for f in faces if f not in vs]
        for a, b in horizon:
            faces.append((a, b, p))
    return faces


def hull_shape(points, tag_of, s=None):
    """Add the hull of `points` to Shape `s` (new one if None); tag_of(normal, centroid) -> tag."""
    s = s or Shape()
    P = np.asarray(points, float)
    for a, b, c in hull(P):
        n = np.cross(P[b] - P[a], P[c] - P[a])
        n = n / (np.linalg.norm(n) or 1)
        s.face([P[a], P[b], P[c]], tag_of(n, (P[a] + P[b] + P[c]) / 3))
    return s


# ------------------------------------------------------------------ subdivision
def subdivide(shape, levels=1, jitter=0.0, centre=None, seed=0, floor=0.0, keep_floor=True):
    """Split every triangle (quads are first split along their shorter diagonal) into four at edge midpoints.
    jitter: each NEW midpoint moves along the direction from `centre` (default: the shape's centroid) by
    stable_noise x jitter x edge length (deterministic, welded). Midpoints of edges lying on the floor plane
    (both ends at y == floor) are not moved, so a ground-contact base stays flat at y = floor."""
    for _ in range(levels):
        V = np.array(shape.v, float)
        c = np.asarray(centre, float) if centre is not None else V.mean(0)
        out = Shape()
        mids = {}

        def mid(i, j):
            k = (min(i, j), max(i, j))
            if k not in mids:
                a, b = V[i], V[j]
                m = (a + b) / 2
                if jitter and not (keep_floor and abs(a[1] - floor) < 1e-6 and abs(b[1] - floor) < 1e-6):
                    d = m - c
                    nd = np.linalg.norm(d) or 1
                    m = m + d / nd * stable_noise(m, seed) * jitter * np.linalg.norm(a - b)
                    if keep_floor:
                        m[1] = max(m[1], floor)
                mids[k] = tuple(m)
            return mids[k]
        for f, t in zip(shape.f, shape.tag):
            tris = [f] if len(f) == 3 else _split_poly(V, f)
            for a, b, cc in tris:
                ab, bc, ca = mid(a, b), mid(b, cc), mid(cc, a)
                pa, pb, pc = (tuple(V[x]) for x in (a, b, cc))
                out.face([pa, ab, ca], t); out.face([ab, pb, bc], t)
                out.face([ca, bc, pc], t); out.face([ab, bc, ca], t)
        shape = out
    return shape


def _split_poly(V, f):
    if len(f) == 4:
        a, b, c, d = f
        if np.linalg.norm(V[a] - V[c]) <= np.linalg.norm(V[b] - V[d]):
            return [(a, b, c), (a, c, d)]
        return [(a, b, d), (b, c, d)]
    return [(f[0], f[k], f[k + 1]) for k in range(1, len(f) - 1)]


# ------------------------------------------------------------------ lofts and prisms
def loft_caps(s, rings, tags, cap0=None, cap1=None):
    """osrs_mesh._loft (rings of equal count; band i between ring i and i+1 gets tags[i]); cap0/cap1 = (point, tag)
    close the ends with a fan. The caller orients (om.orient) once the shape is complete."""
    return om._loft(s, rings, tags, cap0=cap0, cap1=cap1)


def ring_circle(c, r, n, y, phase=0.0, sx=1.0, sz=1.0, wob=None):
    pts = []
    for k in range(n):
        th = phase + TAU * k / n
        rr = r * (1 + (wob[k] if wob is not None else 0))
        pts.append((c[0] + rr * math.cos(th) * sx, y, c[2] + rr * math.sin(th) * sz))
    return pts


def extrude(poly, z0, z1, tag_front, tag_back, tag_side, s=None):
    """Closed prism: 2-D simple polygon `poly` [(x, y), ...] (any winding) in the plane z = z0 (front, toward the
    viewer when z0 < z1) and z = z1 (back). The front/back faces are fan-triangulated from the polygon centroid, so
    the polygon must be star-shaped about its centroid (arches: use extrude_strip)."""
    s = s or Shape()
    P = list(poly)
    cx = sum(p[0] for p in P) / len(P); cy = sum(p[1] for p in P) / len(P)
    n = len(P)
    for k in range(n):
        a, b = P[k], P[(k + 1) % n]
        s.face([(cx, cy, z0), (a[0], a[1], z0), (b[0], b[1], z0)], tag_front)
        s.face([(cx, cy, z1), (b[0], b[1], z1), (a[0], a[1], z1)], tag_back)
        s.face([(a[0], a[1], z0), (a[0], a[1], z1), (b[0], b[1], z1), (b[0], b[1], z0)], tag_side)
    return s


def extrude_strip(inner, outer, z0, z1, tags, s=None):
    """Closed band between two open 2-D polylines of equal count (inner, outer: e.g. an arch's intrados and
    extrados from springer to springer), extruded between z0 and z1. tags: dict front, back, inner, outer, end."""
    s = s or Shape()
    n = len(inner)
    I0 = [(x, y, z0) for x, y in inner]; I1 = [(x, y, z1) for x, y in inner]
    O0 = [(x, y, z0) for x, y in outer]; O1 = [(x, y, z1) for x, y in outer]
    for k in range(n - 1):
        s.face([I0[k], O0[k], O0[k + 1], I0[k + 1]], tags['front'])
        s.face([I1[k], I1[k + 1], O1[k + 1], O1[k]], tags['back'])
        s.face([I0[k], I0[k + 1], I1[k + 1], I1[k]], tags['inner'])
        s.face([O0[k], O1[k], O1[k + 1], O0[k + 1]], tags['outer'])
    for k in (0, n - 1):
        s.face([I0[k], I1[k], O1[k], O0[k]], tags['end'])
    return s


# ------------------------------------------------------------------ validation
def validate(shape, floor=0.0):
    """Export-time faults, measured after rounding every position to whole game units (the exporter's weld):
    open edges, same-direction shared edges (winding flips), collapsed triangles, inside-out shells, base height,
    unwelded duplicates (two Shape vertices at one position BEFORE rounding: must be 0 by construction)."""
    V = np.array(shape.v, float)
    keys = collections.Counter(tuple(np.round(v, 2)) for v in V)
    dup = sum(k - 1 for k in keys.values() if k > 1)
    Vi = np.round(V)
    uniq, inv = np.unique(Vi, axis=0, return_inverse=True)
    inv = inv.ravel()
    tris = []
    for f in shape.f:
        for k in range(1, len(f) - 1):
            tris.append((inv[f[0]], inv[f[k]], inv[f[k + 1]]))
    T = np.array(tris, int)
    cr = np.cross(uniq[T[:, 1]] - uniq[T[:, 0]], uniq[T[:, 2]] - uniq[T[:, 0]])
    collapsed = int((np.linalg.norm(cr, axis=1) == 0).sum())
    good = T[np.linalg.norm(cr, axis=1) > 0]
    und = collections.Counter(); dire = collections.Counter()
    for a, b, c in good:
        for e in ((a, b), (b, c), (c, a)):
            und[(min(e), max(e))] += 1; dire[e] += 1
    open_edges = sum(1 for v in und.values() if v == 1)
    nonman = sum(1 for v in und.values() if v > 2)
    flips = sum(1 for v in dire.values() if v > 1)
    # signed volume per shell
    lab = om._shells([tuple(t) for t in good], len(uniq))
    vol = collections.defaultdict(float)
    for t, l in zip(good, lab):
        a, b, c = uniq[t]
        vol[l] += float(np.dot(a, np.cross(b, c)))
    inside_out = sum(1 for v in vol.values() if v < 0)
    lo = uniq[np.unique(good)].min(0)
    return dict(vertices=len(uniq), triangles=len(good), collapsed=collapsed, open_edges=open_edges,
                non_manifold=nonman, winding_flips=flips, inside_out_shells=inside_out, shells=len(vol),
                unwelded_duplicates=dup, base=float(lo[1]),
                ok=collapsed == 0 and open_edges == 0 and flips == 0 and inside_out == 0 and dup == 0)


def make_consistent(shape):
    """Propagate one winding across every face of each connected shell (BFS over shared edges: a neighbour that runs
    a shared edge in the same direction is reversed), then om.orient turns each shell outward by signed volume.
    Use on shapes whose faces were emitted by hand."""
    F = [list(f) for f in shape.f]
    edge_faces = collections.defaultdict(list)
    for i, f in enumerate(F):
        for k in range(len(f)):
            a, b = f[k], f[(k + 1) % len(f)]
            edge_faces[(min(a, b), max(a, b))].append(i)

    def directed(f):
        return {(f[k], f[(k + 1) % len(f)]) for k in range(len(f))}
    seen = [False] * len(F)
    for s0 in range(len(F)):
        if seen[s0]:
            continue
        seen[s0] = True
        queue = [s0]
        while queue:
            i = queue.pop()
            for k in range(len(F[i])):
                a, b = F[i][k], F[i][(k + 1) % len(F[i])]
                for j in edge_faces[(min(a, b), max(a, b))]:
                    if j == i or seen[j]:
                        continue
                    if (a, b) in directed(F[j]):
                        F[j] = F[j][::-1]
                    seen[j] = True
                    queue.append(j)
    shape.f = [tuple(f) for f in F]
    return om.orient(shape)
