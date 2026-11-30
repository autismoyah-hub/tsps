"""armour_kit.py: composable layered-armour geometry builders for Blender 5.2 (UNTESTED: no owner verdict yet).

Run INSIDE Blender (uses mathutils BVHTree / tessellate_polygon).  Coordinates are GAME UNITS in worn space:
(x, y_up, z), front = -z, the frame of tools/blender_kit.py (add_mesh mirrors into Blender and keeps winding outward).
Every builder appends to a Part (vertices, faces, per-face colour tuples (h, s, l[, flat, prio])).

What the kit is for (ARMOUR-ANATOMY-V2.md, research track R3): real endgame armour reads as SEPARATE LAYERS of
plate sitting on a simple, mostly vertical shell - a frame plate on the face, a brow plate whose lower wall shades
as a shadow line, cheek guards overlapping the wall, a flared collar lip, crests and horns planted with broad roots
in a boss plate.  The failed Eclipse Warhelm instead painted its frame onto one welded egg-shaped skin.

NOTE the exporter (tools/blender_export.py) rounds every position to a WHOLE game unit and welds.  So plate
thickness, bevels and lifts below 1 u collapse: keep thickness >= 2, bevel >= 1, lift >= 0.5 (rounds into contact).

Builders
  octa_ring(y, hw, f, b, cf, cb, keel_f, keel_b)   10-point chamfered-box ring (a prismatic 'bucket' wall section)
  loft(part, rings, col, closed=True)               quads between consecutive rings
  cap(part, ring_ids, centre, col)                  fan cap (lid) to a centre point
  flange(part, ring, out, drop, thick, col, col_under)   flared, bevelled collar / skirt lip off a wall ring
  trim_band(part, ring_lo, ring_hi, proud, bevel, col, col_wall)   embossed band standing proud of a wall
  conform_plate(part, bvh, outline, side, thick, bevel, lift, col_top, col_wall)   a raised bevelled plate whose
        back follows the shell (ray-cast), lofted up through a chamfer to an inset top.  side: 'front'|'left'|'right'
  profile_fin(part, profile_zy, x0, half, bevel, col, col_edge)   a crest/fin blade from a side profile: two inset
        flat faces at x0 +- half and a chamfered (diamond) perimeter at x0
  blade(part, path, widths, thicks, broad, col, col_edge)   a horn/spike lofted through elongated-hexagon sections
        (broadside width + thickness), last width 0 = point; root section meant to sink inside the wall
  conform_strip(part, bvh, path, width, thick, standoff, bevel, col)   a strap/belt hugging a surface (find_nearest)
  mirror(part)                                      x -> -x copy appended (winding kept outward)
  bvh_of(parts)                                     BVHTree over parts (to conform later layers onto earlier ones)
  check(part, closed)                               counts, NaNs, zero-area faces after whole-unit rounding,
                                                    non-manifold edges, signed volume (closed parts)
"""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import tessellate_polygon


# ----------------------------------------------------------------------------------------------- part
class Part:
    def __init__(self, name, colour=(0, 0, 40, False, 6)):
        self.name, self.colour = name, colour
        self.verts, self.faces, self.cols = [], [], []

    def v(self, p):
        self.verts.append(tuple(float(c) for c in p))
        return len(self.verts) - 1

    def f(self, ids, col=None):
        if len(set(ids)) >= 3:
            self.faces.append(tuple(ids))
            self.cols.append(col or self.colour)

    def poly(self, ids, col=None, flip=False):
        """fill a planar-ish polygon (vertex ids, ordered) with triangles, winding as given."""
        pts = [Vector(self.verts[i]) for i in ids]
        tris = tessellate_polygon([pts])
        # tessellate_polygon may return either winding: match the ordered polygon's normal
        n = Vector((0, 0, 0))
        for i in range(len(pts)):
            a, b = pts[i], pts[(i + 1) % len(pts)]
            n += Vector(((a.y - b.y) * (a.z + b.z), (a.z - b.z) * (a.x + b.x), (a.x - b.x) * (a.y + b.y)))
        for t in tris:
            a, b, c = (pts[k] for k in t)
            tri = [ids[k] for k in t]
            if (b - a).cross(c - a).dot(n) < 0:
                tri.reverse()
            if flip:
                tri.reverse()
            self.f(tri, col)

    def flip(self):
        self.faces = [tuple(reversed(f)) for f in self.faces]

    def extend(self, other):
        base = len(self.verts)
        self.verts += other.verts
        self.faces += [tuple(i + base for i in f) for f in other.faces]
        self.cols += other.cols

    def tris(self):
        for f, c in zip(self.faces, self.cols):
            for k in range(1, len(f) - 1):
                yield (f[0], f[k], f[k + 1]), c

    def signed_volume(self):
        V = [Vector(p) for p in self.verts]
        return sum(V[a].dot(V[b].cross(V[c])) for (a, b, c), _ in self.tris()) / 6.0

    def orient_closed(self):
        if self.signed_volume() < 0:
            self.flip()

    def orient_from(self, centre, sign=1):
        """open surfaces: flip all if most face area points toward `centre` (sign=1 wants outward)."""
        V = [Vector(p) for p in self.verts]
        s = 0.0
        for (a, b, c), _ in self.tris():
            n = (V[b] - V[a]).cross(V[c] - V[a])
            s += n.dot((V[a] + V[b] + V[c]) / 3 - Vector(centre))
        if s * sign < 0:
            self.flip()


# ----------------------------------------------------------------------------------------------- rings & lofts
def octa_ring(y, hw, f, b, cf=4.0, cb=5.0, keel_f=0.0, keel_b=0.0):
    return [(0, y, f - keel_f), (hw - cf, y, f), (hw, y, f + cf), (hw, y, b - cb), (hw - cb, y, b), (0, y, b + keel_b),
            (-(hw - cb), y, b), (-hw, y, b - cb), (-hw, y, f + cf), (-(hw - cf), y, f)]


def ring_offset(ring, d, centre=(0.0, -6.0), dy=0.0):
    """move every ring point d units outward (radially in xz from centre) and dy up."""
    out = []
    for x, y, z in ring:
        vx, vz = x - centre[0], z - centre[1]
        L = math.hypot(vx, vz) or 1.0
        out.append((x + vx / L * d, y + dy, z + vz / L * d))
    return out


def loft(part, rings, col=None, closed=True, cols=None):
    ids = [[part.v(p) for p in r] for r in rings]
    n = len(rings[0])
    for i in range(len(rings) - 1):
        for j in range(n if closed else n - 1):
            k = (j + 1) % n
            part.f((ids[i][j], ids[i][k], ids[i + 1][k], ids[i + 1][j]), (cols[i] if cols else col))
    return ids


def cap(part, ring_ids, centre, col=None):
    c = part.v(centre)
    n = len(ring_ids)
    for j in range(n):
        part.f((ring_ids[j], ring_ids[(j + 1) % n], c), col)


def flange(part, ring, out=3.0, drop=1.5, thick=2.0, col=None, col_under=None, centre=(0.0, -6.0)):
    """collar / skirt lip: wall ring -> out & down (underside) -> up by thick (rim) -> back to the wall above."""
    A = ring
    B = ring_offset(ring, out, centre, -drop)
    C = ring_offset(ring, out, centre, -drop + thick)
    D = ring_offset(ring, 0.0, centre, thick + 0.5)
    sub = Part('flange')
    loft(sub, [A, B, C, D], cols=[col_under or col, col, col])  # D hugs the wall: the lip's top reads as a step
    sub.orient_from((centre[0], ring[0][1] + thick, centre[1]))
    part.extend(sub)


def trim_band(part, ring_lo, ring_hi, proud=1.5, bevel=1.0, col=None, col_wall=None, centre=(0.0, -6.0)):
    a = ring_lo
    b = ring_offset(ring_lo, proud, centre, bevel)
    c = ring_offset(ring_hi, proud, centre, -bevel)
    d = ring_hi
    sub = Part('band')
    loft(sub, [a, b, c, d], cols=[col_wall or col, col, col_wall or col])
    sub.orient_from((centre[0], (ring_lo[0][1] + ring_hi[0][1]) / 2, centre[1]))
    part.extend(sub)


# ----------------------------------------------------------------------------------------------- conformed plates
def bvh_of(parts):
    V, F = [], []
    for p in parts:
        base = len(V)
        V += [Vector(v) for v in p.verts]
        F += [tuple(i + base for i in f) for f in p.faces]
    return BVHTree.FromPolygons(V, F)


SIDES = {  # outline (u, v) -> ray origin, ray direction (toward the shell)
    'front': (lambda u, v: Vector((u, v, -90.0)), Vector((0, 0, 1))),
    'left': (lambda u, v: Vector((90.0, v, u)), Vector((-1, 0, 0))),      # u = z
    'right': (lambda u, v: Vector((-90.0, v, u)), Vector((1, 0, 0))),
    'top': (lambda u, v: Vector((u, 260.0, v)), Vector((0, -1, 0))),       # u = x, v = z
}


def _resample(outline, step):
    out = []
    n = len(outline)
    for i in range(n):
        a, b = Vector(outline[i]), Vector(outline[(i + 1) % n])
        k = max(1, int(math.ceil((b - a).length / step)))
        for j in range(k):
            out.append(a.lerp(b, j / k))
    return out


def _area2(pts):
    return sum(pts[i].x * pts[(i + 1) % len(pts)].y - pts[(i + 1) % len(pts)].x * pts[i].y for i in range(len(pts))) / 2


def inset2d(pts, d):
    """miter inset of a simple polygon by d (positive = inward)."""
    pts = [Vector(p) for p in pts]
    ccw = _area2(pts) > 0
    n = len(pts)
    out = []
    for i in range(n):
        p0, p1, p2 = pts[i - 1], pts[i], pts[(i + 1) % n]
        e0, e1 = (p1 - p0).normalized(), (p2 - p1).normalized()
        n0 = Vector((-e0.y, e0.x)) if ccw else Vector((e0.y, -e0.x))
        n1 = Vector((-e1.y, e1.x)) if ccw else Vector((e1.y, -e1.x))
        m = (n0 + n1)
        if m.length < 1e-6:
            m = n0
        m.normalize()
        cosh = max(m.dot(n0), 0.35)          # clamp long miters on sharp corners
        out.append(p1 + m * (d / cosh))
    return out


def conform_plate(part, bvh, outline, side='front', thick=2.5, bevel=1.0, lift=0.5, col_top=None, col_wall=None,
                  step=40.0, col_back=None, back=False, walls=True):
    """Raised plate whose back follows the shell under it: side wall, chamfer (bevel > 0), top; back face only
    when back=True (it lies on the shell and is never seen; leaving it out saves faces).  walls=False: the top
    polygon alone, `lift + thick` off the shell (a painted inlay such as a void or an eye glow)."""
    org, d = SIDES[side]
    out = -d
    o2 = _resample(outline, step)
    i2 = inset2d(o2, bevel)

    cen = sum(o2, Vector((0, 0))) / len(o2)

    def hit(u, v):
        h = bvh.ray_cast(org(u, v), d)
        if h[0] is not None:
            return h[0]
        # off the shell's edge (a lip hanging below the wall): borrow the depth of the nearest covered point
        # toward the outline centre, keep this point's own (u, v)
        for k in range(1, 11):
            q = Vector((u, v)).lerp(cen, k / 10)
            h = bvh.ray_cast(org(q.x, q.y), d)
            if h[0] is not None:
                depth = (h[0] - org(q.x, q.y)).dot(d)
                return org(u, v) + d * depth
        raise ValueError(f'conform_plate: no surface under ({u:.1f}, {v:.1f}) on the {side}')
    base = [hit(p.x, p.y) for p in o2]
    top_on = [hit(p.x, p.y) for p in i2]
    sub = Part('plate')
    n = len(o2)
    if not walls:
        r2 = [sub.v(b + out * (lift + thick)) for b in base]
        sub.poly(r2, col_top)
        sub.orient_from(tuple(base[0] - out * 20))
        part.extend(sub)
        return sub
    r0 = [sub.v(b + out * lift) for b in base]
    if bevel > 0:
        r1 = [sub.v(b + out * (lift + thick - bevel)) for b in base]
        r2 = [sub.v(t + out * (lift + thick)) for t in top_on]
    else:
        r1 = r2 = [sub.v(b + out * (lift + thick)) for b in base]
    for j in range(n):
        k = (j + 1) % n
        sub.f((r0[j], r0[k], r1[k], r1[j]), col_wall or col_top)
        if bevel > 0:
            sub.f((r1[j], r1[k], r2[k], r2[j]), col_wall or col_top)
    sub.poly(r2, col_top)
    if back:
        sub.poly(r0[::-1], col_back or col_wall or col_top)
        sub.orient_closed()
    else:  # open: the top must face away from the shell (`out`)
        c = sum((Vector(sub.verts[i]) for i in r2), Vector()) / len(r2)
        sub.orient_from(tuple(c - out * 20))
    part.extend(sub)
    return sub


def profile_fin(part, profile_zy, x0=0.0, half=1.5, bevel=1.0, col=None, col_edge=None):
    """Crest/fin blade from a side-view outline [(z, y), ...]: flat sides at x0 +- half inset by bevel, chamfered
    perimeter at x0 (diamond edge).  Let the base of the outline run 1-2 u inside the shell so the root is buried."""
    o = [Vector(p) for p in profile_zy]
    i = inset2d(o, bevel)
    sub = Part('fin')
    rim = [sub.v((x0, p.y, p.x)) for p in o]
    L = [sub.v((x0 + half, p.y, p.x)) for p in i]
    R = [sub.v((x0 - half, p.y, p.x)) for p in i]
    n = len(o)
    for j in range(n):
        k = (j + 1) % n
        sub.f((rim[j], rim[k], L[k], L[j]), col_edge or col)
        sub.f((rim[k], rim[j], R[j], R[k]), col_edge or col)
    sub.poly(L, col)
    sub.poly(R[::-1], col)
    sub.orient_closed()
    part.extend(sub)
    return sub


def blade(part, path, widths, thicks, broad=(0, 0, -1), col=None, col_edge=None, edge_lift=0.0):
    """Horn / spike: elongated-hexagon sections (broadside `widths`, depth `thicks`) along `path`.
    The broadside faces `broad` (default the front).  Last width 0 -> point."""
    P = [Vector(p) for p in path]
    sub = Part('blade')
    rings = []
    for idx, (p, w, t) in enumerate(zip(P, widths, thicks)):
        tan = (P[min(idx + 1, len(P) - 1)] - P[max(idx - 1, 0)]).normalized()
        nb = Vector(broad).normalized()
        wd = tan.cross(nb).normalized()               # broadside direction (across the blade)
        nd = wd.cross(tan).normalized()               # thickness direction
        if w <= 1e-6:
            rings.append([sub.v(p)])
            continue
        pts = [p + wd * (w / 2), p + wd * (w / 4) + nd * (t / 2), p - wd * (w / 4) + nd * (t / 2),
               p - wd * (w / 2), p - wd * (w / 4) - nd * (t / 2), p + wd * (w / 4) - nd * (t / 2)]
        rings.append([sub.v(q) for q in pts])
    for a, b in zip(rings[:-1], rings[1:]):
        n = len(a)
        if len(b) == 1:
            for j in range(n):
                c = col_edge if j in (0, 3) else col
                sub.f((a[j], a[(j + 1) % n], b[0]), c)
        else:
            for j in range(n):
                k = (j + 1) % n
                sub.f((a[j], a[k], b[k], b[j]), col)
    sub.poly(rings[0][::-1], col)                      # root cap (buried)
    sub.orient_closed()
    part.extend(sub)
    return sub


def conform_strip(part, bvh, path, width=4.0, thick=1.5, standoff=0.5, bevel=0.0, col=None, cap_ends=True, step=2.0):
    """Strap hugging a surface: the path is resampled every `step` u, each sample pulled onto the nearest surface
    point; each strap EDGE is projected onto the surface too (a flat strap laid across a rounded torso otherwise
    cuts into it - the self-test caught -0.6 u), then everything is offset along the surface normal."""
    sub = Part('strip')
    secs = []
    P0 = [Vector(p) for p in path]
    P = []
    for a, b in zip(P0[:-1], P0[1:]):
        k = max(1, int(math.ceil((b - a).length / step)))
        P += [a.lerp(b, j / k) for j in range(k)]
    P.append(P0[-1])

    def lifted(q, h):
        loc, nrm, _, _ = bvh.find_nearest(q)
        return loc + nrm * h
    for i, p in enumerate(P):
        loc, nrm, _, _ = bvh.find_nearest(p)
        tan = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        side = tan.cross(nrm).normalized()
        e0 = loc + side * width / 2
        e1 = loc - side * width / 2
        secs.append([sub.v(lifted(e0, standoff)), sub.v(lifted(loc + side * (width / 2 - bevel), standoff + thick)),
                     sub.v(lifted(loc - side * (width / 2 - bevel), standoff + thick)), sub.v(lifted(e1, standoff))])
    for a, b in zip(secs[:-1], secs[1:]):
        for j in range(4):
            k = (j + 1) % 4
            sub.f((a[j], a[k], b[k], b[j]), col)
    if cap_ends:
        sub.f(tuple(secs[0][::-1]), col)
        sub.f(tuple(secs[-1]), col)
    sub.orient_closed()
    part.extend(sub)
    return sub


def mirror(part):
    m = Part(part.name + '_m', part.colour)
    m.verts = [(-x, y, z) for x, y, z in part.verts]
    m.faces = [tuple(reversed(f)) for f in part.faces]
    m.cols = list(part.cols)
    part.extend(m)


# ----------------------------------------------------------------------------------------------- checks
def check(part, closed=False, unit=1.0):
    """Facts about a part as the exporter will see it (whole-unit rounding).  Returns dict."""
    import collections
    V = [tuple(round(c / unit) * unit for c in v) for v in part.verts]
    nan = sum(1 for v in part.verts if any(c != c for c in v))
    zero = 0
    edges = collections.Counter()
    for (a, b, c), _ in part.tris():
        A, B, C = Vector(V[a]), Vector(V[b]), Vector(V[c])
        if (B - A).cross(C - A).length < 1e-6:
            zero += 1
        for e in ((a, b), (b, c), (c, a)):
            ka, kb = V[e[0]], V[e[1]]
            edges[(min(ka, kb), max(ka, kb))] += 1
    nonman = sum(1 for k, n in edges.items() if n != 2)
    tris = sum(1 for _ in part.tris())
    out = dict(name=part.name, verts=len(part.verts), tris=tris, nan=nan, zero_area_after_rounding=zero,
               non_manifold_edges=nonman)
    if closed:
        out['signed_volume'] = round(part.signed_volume(), 1)
    return out


def to_blender(part, name=None, collection=None):
    """Hand a Part to tools/blender_kit.add_mesh (materials hsl_H_S_L[_flat][_pN])."""
    import sys
    sys.path.insert(0, _AP.fix(r'<ROOT>\tools'))
    import blender_kit as kit
    faces, cols = [], []
    for f, c in zip(part.faces, part.cols):
        faces.append(f)
        cols.append(c)
    ob = kit.add_mesh(name or part.name, part.verts, faces, cols)
    if collection is not None:
        for c in ob.users_collection:
            c.objects.unlink(ob)
        collection.objects.link(ob)
    return ob
