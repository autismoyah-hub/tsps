"""osrs_mesh.py: composable OSRS-style modelling primitives in GAME UNITS.  Authoring rules: UNTESTED.

Coordinates (x, y_up, z) in game units (128 to a tile, a man ~200 tall); the FRONT view looks from -z, so a
plate's display face points to -z. Every builder returns a `Shape`: welded vertices (one vertex per position, to
0.01 units), faces (tri or quad) whose plain cross product (b - a) x (c - a) points OUT (checked per closed shell by
`orient()`), and a PART TAG per face (material island). Nothing is ever a detached floating panel: plates carry their
own thickness, sockets and collars are cut INTO the host's rings, seams are rings of the same loft.

Pure Python + numpy (testable outside Blender). Blender layer:
    import sys; sys.path.insert(0, r'<ROOT>\\studies\\tools-blender-craft')
    import osrs_mesh as om
    s = om.beveled_plate(44, 52, 6, curve=5, keel=3, socket=dict(radius=7, depth=3, collar=3))
    s.merge(om.faceted_blade(30, 9, 4).moved(0, 30, 2))
    ob = om.to_blender(s, 'Pauldron')            # face attribute 'part' (int), vertex groups per tag, grey materials
    om.part_tag(ob, poly_index) -> tag name      # use as osrs_paint's tag function

Builders: beveled_plate, recessed_socket, tapered_limb, carved_chitin_segment, faceted_blade, slumped_ground_drop.
Every number default here is a starting point, not a measured rule unless the docstring cites the measurement.
"""
import math
import numpy as np

TAU = 2 * math.pi


class Shape:
    def __init__(self):
        self.v, self.f, self.tag = [], [], []
        self._w = {}

    def vert(self, p):
        p = tuple(float(x) for x in p)
        k = tuple(round(x, 2) for x in p)
        if k not in self._w:
            self._w[k] = len(self.v); self.v.append(p)
        return self._w[k]

    def face(self, pts, tag):
        idx = []
        for p in pts:
            i = self.vert(p) if not isinstance(p, (int, np.integer)) else int(p)
            if i not in idx:
                idx.append(i)
        if len(idx) >= 3:
            self.f.append(tuple(idx)); self.tag.append(tag)

    def merge(self, other):
        for f, t in zip(other.f, other.tag):
            self.face([other.v[i] for i in f], t)
        return self

    def moved(self, dx=0, dy=0, dz=0, rot_y_deg=0.0, rot_x_deg=0.0, rot_z_deg=0.0, scale=1.0):
        out = Shape()
        R = _rot(rot_x_deg, rot_y_deg, rot_z_deg)
        for f, t in zip(self.f, self.tag):
            out.face([tuple(R @ (np.array(self.v[i]) * scale) + (dx, dy, dz)) for i in f], t)
        return out

    def arrays(self):
        """V (n,3), triangles F (m,3), tag per triangle, polygon index per triangle."""
        V = np.array(self.v, float)
        F, T, P = [], [], []
        for pi, (f, t) in enumerate(zip(self.f, self.tag)):
            for k in range(1, len(f) - 1):
                F.append((f[0], f[k], f[k + 1])); T.append(t); P.append(pi)
        return V, np.array(F, int), T, np.array(P)


def _rot(rx, ry, rz):
    a, b, c = map(math.radians, (rx, ry, rz))
    Rx = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    Ry = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    Rz = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    return Rz @ Ry @ Rx


def _shells(F, nv):
    parent = list(range(nv))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    for f in F:
        for i in f[1:]:
            ra, rb = find(f[0]), find(i)
            if ra != rb:
                parent[rb] = ra
    return [find(f[0]) for f in F]


def orient(s):
    """Make each connected shell's faces point outward (signed-volume test per shell; shells are built with
    consistent winding, so a negative volume means the whole shell is reversed)."""
    V = np.array(s.v, float)
    lab = _shells(s.f, len(s.v))
    vol = {}
    for f, l in zip(s.f, lab):
        for k in range(1, len(f) - 1):
            a, b, c = V[f[0]], V[f[k]], V[f[k + 1]]
            vol[l] = vol.get(l, 0.0) + float(np.dot(a, np.cross(b, c)))
    s.f = [tuple(reversed(f)) if vol[l] < 0 else f for f, l in zip(s.f, lab)]
    return s


def _loft(s, rings, tags, cap0=None, cap1=None):
    """rings: list of closed loops (same count); tags[i] = tag of the band between ring i and i+1.
    cap0/cap1: (point, tag) to close the ends with a fan, or None to leave open."""
    n = len(rings[0])
    for i in range(len(rings) - 1):
        A, B = rings[i], rings[i + 1]
        for k in range(n):
            s.face([A[k], A[(k + 1) % n], B[(k + 1) % n], B[k]], tags[i])
    if cap0 is not None:
        p, t = cap0
        for k in range(n):
            s.face([p, rings[0][(k + 1) % n], rings[0][k]], t)
    if cap1 is not None:
        p, t = cap1
        R = rings[-1]
        for k in range(n):
            s.face([p, R[k], R[(k + 1) % n]], t)
    return s


# ------------------------------------------------------------------ plate (+ socket cut into it)
def _outline(w, h, sides, corner, taper):
    pts = []
    for k in range(sides):
        th = TAU * k / sides
        c, sn = math.cos(th), math.sin(th)
        x = w / 2 * math.copysign(abs(c) ** (2 / corner), c)
        y = h / 2 * math.copysign(abs(sn) ** (2 / corner), sn)
        x *= 1 - taper * (y / h + 0.5)
        pts.append((x, y))
    return pts


def beveled_plate(width, height, thickness, sides=16, rings=2, taper=0.15, curve=5.0, keel=0.0, keel_width=0.35,
                  bevel=2.0, corner=4.0, socket=None):
    """A faceted armour plate, face toward -z, centred on the origin, with welded thickness (front, a crisp 45-degree
    outer bevel strip, side wall and back are one closed shell: never a sticker panel).
    taper: top narrower by this share. curve: the left/right edges sweep back by this many units (a pauldron wrap).
    keel: a central vertical ridge standing proud by this many units (crease runs along the outline's top/bottom
    vertices). corner: superellipse exponent (2 = oval, 4 = rounded box, 8 = boxy). socket: dict for
    recessed_socket's rings cut into the plate centre (radius, depth, collar, collar_height, gem, brow, sides).
    Tags: plate, bevel, edge, back, collar, socket, gem."""
    if sides % 4:
        raise ValueError('sides must be a multiple of 4 (keel and seams run through vertices)')
    out = _outline(width, height, sides, corner, taper)

    def deform(x, y, front=True):
        z = curve * (2 * x / width) ** 2
        if front and keel:
            z -= keel * max(0.0, 1 - abs(x) / (keel_width * width / 2))
        return z
    s = Shape()
    front_rings, tags = [], []
    if socket:
        inner, itags, centre = _socket_rings(sides, **socket)
        last = inner[-1]                       # collar outer ring (radius, z) samples
        rr = [math.hypot(*p[:2]) for p in last]
        for j in range(1, rings + 1):
            f = j / rings
            ring = []
            for k, (ox, oy) in enumerate(out):
                cx, cy, cz = last[k]
                x = cx + (ox - cx) * f; y = cy + (oy - cy) * f
                ring.append((x, y, cz * (1 - f) + deform(x, y) * f))
            front_rings.append(ring)
        front = inner + front_rings
        ftags = itags + ['plate'] * rings
        cap = centre
    else:
        front = []
        for j in range(1, rings + 1):
            f = j / rings
            front.append([(ox * f, oy * f, deform(ox * f, oy * f)) for ox, oy in out])
        ftags = ['plate'] * (rings - 1)
        cap = ((0.0, 0.0, deform(0, 0)), 'plate')
    rim = front[-1]
    grow = [(1 + bevel / max(math.hypot(x, y), 1e-6)) for x, y, _ in rim]
    bev = [(x * g, y * g, z + bevel) for (x, y, z), g in zip(rim, grow)]
    back = [(x, y, deform(x, y, False) + thickness) for x, y, _ in bev]
    # the back closes in concentric rings (a single fan from one centre vertex shades as a 'pie' when flat-shaded)
    inner_back = []
    for f in (0.66, 0.33):
        inner_back.append([(x * f, y * f, deform(x * f, y * f, False) + thickness) for x, y, _ in bev])
    allr = front + [bev, back] + inner_back
    alltags = ftags + ['bevel', 'edge', 'back', 'back']
    _loft(s, allr, alltags, cap0=cap if not socket else None, cap1=((0.0, 0.0, deform(0, 0, False) + thickness), 'back'))
    if socket:
        _loft(s, [front[0]], [], cap0=cap)
    if socket and socket.get('depth', 3) >= thickness + bevel:
        raise ValueError('socket deeper than the plate: it would break through the back')
    return orient(s)


def _socket_rings(sides, radius=6.0, depth=3.0, collar=3.0, collar_height=1.5, gem=True, gem_height=2.5, brow=0.0,
                  **_):
    """Rings from the socket centre outward: gem apex, gem shoulder, cavity floor, cavity wall top (rim), raised
    collar crest, collar foot. z: -toward the viewer. The gem is part of the cavity floor (welded, never a plug)."""
    def circ(r, z, lift=0.0):
        pts = []
        for k in range(sides):
            th = TAU * k / sides
            zz = z - lift * max(0.0, math.sin(th))
            pts.append((r * math.cos(th), r * math.sin(th), zz))
        return pts
    rings, tags = [], []
    if gem:
        rings.append(circ(radius * 0.45, depth - gem_height * 0.75)); tags.append('gem')
    rings.append(circ(radius * 0.72, depth)); tags.append('socket')
    rings.append(circ(radius, -collar_height * 0.2)); tags.append('collar')
    rings.append(circ(radius + collar * 0.5, -collar_height, lift=brow)); tags.append('collar')
    rings.append(circ(radius + collar, -collar_height * 0.15, lift=brow * 0.3)); tags.append('plate')
    centre = ((0.0, 0.0, depth - gem_height), 'gem') if gem else ((0.0, 0.0, depth), 'socket')
    # band i lies between ring i and ring i + 1
    band = ['gem', 'socket', 'collar', 'collar'] if gem else ['socket', 'collar', 'collar']
    return rings, band, centre


def recessed_socket(radius=6.0, depth=3.0, collar=3.0, collar_height=1.5, gem=True, brow=0.0, sides=8, boss=4.0):
    """A stand-alone round boss carrying a welded inset cavity (eye, keystone, gem) with a raised bevel collar and an
    optional brow shelf (brow = extra lift on the upper half of the collar). Use beveled_plate(socket=...) to cut the
    same rings into a plate instead (preferred: no separate shell)."""
    r = radius + collar + boss
    return beveled_plate(2 * r, 2 * r, depth + 2, sides=max(8, sides - sides % 4), rings=1, taper=0, curve=0,
                         corner=2.0, bevel=1.0, socket=dict(radius=radius, depth=depth, collar=collar,
                                                            collar_height=collar_height, gem=gem, brow=brow))


# ------------------------------------------------------------------ limb
def tapered_limb(points, radii, ring=10, swell=(), folds=(), caps=('round', 'round'), flat=1.0, tag='limb'):
    """Loft a limb along a centreline. points: centreline stations (game units); radii: radius per station (narrow
    the joints yourself: DESIGN-RULES.md wants the knee/elbow ring visibly smaller than the muscle on either side).
    ring: 8-13 vertices per ring (DESIGN-RULES.md cadence). swell: (station, amount, angle_deg) one-sided bulge
    (forearm / calf belly: amount 0.15-0.35 at angle toward the muscle). folds: (station, depth, angle_deg, width_deg)
    carved concave crease. flat: ring y/x ratio (1 round, <1 flattened). Tags: limb (or `tag`), cap."""
    if not 8 <= ring <= 13:
        raise ValueError('ring cadence 8-13 (DESIGN-RULES.md)')
    P = np.array(points, float)
    n = len(P)
    rings = []
    up = np.array([0.0, 0.0, 1.0])
    for i in range(n):
        T = P[min(i + 1, n - 1)] - P[max(i - 1, 0)]
        T /= np.linalg.norm(T)
        ref = up if abs(np.dot(T, up)) < 0.9 else np.array([1.0, 0, 0])
        N = np.cross(T, ref); N /= np.linalg.norm(N)
        B = np.cross(T, N)
        rr = []
        for k in range(ring):
            phi = TAU * k / ring
            r = radii[i]
            for st, amt, ang in swell:
                if st == i:
                    r *= 1 + amt * max(0.0, math.cos(phi - math.radians(ang))) ** 2
            for st, dep, ang, wid in folds:
                if st == i:
                    d = (phi - math.radians(ang) + math.pi) % TAU - math.pi
                    r *= 1 - dep * math.exp(-(d / math.radians(wid)) ** 2)
            rr.append(tuple(P[i] + r * math.cos(phi) * N + r * flat * math.sin(phi) * B))
        rings.append(rr)
    s = Shape()

    def capp(i, sign):
        T = P[i] - P[i - sign] if 0 <= i - sign < n else np.zeros(3)
        T = T / (np.linalg.norm(T) or 1)
        k = 0.45 if caps[0 if sign < 0 else 1] == 'round' else 0.0
        return (tuple(P[i] + T * radii[i] * k), 'cap')
    _loft(s, rings, [tag] * (n - 1), cap0=capp(0, -1), cap1=capp(n - 1, 1))
    return orient(s)


# ------------------------------------------------------------------ chitin / lames
def carved_chitin_segment(length, width, height, plates=3, crest=2.5, seam_depth=0.16, lip=0.07, arch=9):
    """Layered overlapping armour plates (lames, carapace segments) along +z as ONE welded loft: each plate rises to a
    crisp lip (crest ridge on the spine), runs back slightly narrowing, then drops into a recessed seam collar before
    the next lip. Arch cross-section over a shallow keeled belly. Tags: crest (lip band), plate, seam, cap."""
    if arch % 2 == 0:
        arch += 1

    def section(scale, ridge):
        pts = []
        for k in range(arch):
            phi = math.pi * k / (arch - 1)                 # 0 .. pi over the top
            x = width / 2 * math.cos(phi) * scale
            y = height * math.sin(phi) * scale
            if k == arch // 2:
                y += ridge
            pts.append((x, y))
        pts.append((0.0, -height * 0.12 * scale))           # belly keel
        return pts
    p = length / plates
    stations = []
    for i in range(plates):
        z0 = i * p
        stations += [(z0, 1 + lip, crest, 'crest'), (z0 + 0.18 * p, 1.0, crest * 0.6, 'plate'),
                     (z0 + 0.82 * p, 0.97, crest * 0.45, 'seam'), (z0 + 0.94 * p, 1 - seam_depth, 0.0, 'seam')]
    stations.append((length, 1 + lip * 0.5, crest * 0.5, None))
    rings = [[(x, y, z) for x, y in section(sc, rd)] for z, sc, rd, _ in stations]
    tags = [t for *_, t in stations[:-1]]
    s = Shape()
    _loft(s, rings, tags, cap0=((0.0, height * 0.35, -1.5), 'cap'), cap1=((0.0, height * 0.35, length + 1.5), 'cap'))
    return orient(s)


# ------------------------------------------------------------------ blade
def faceted_blade(length, width, thickness, base=0.55, widest=0.32, tip=0.22, bevel=0.0, tag='blade'):
    """Bold low-poly blade / spearhead / bolt fletching along +y from the origin: diamond cross-section (bevel > 0:
    six-sided, a flat cutting-edge bevel of that many units), widest at `widest` of the length, a long tip.
    Folds are either the spine (hard) or the edge bevel (hard), so firm 30-50 degree folds stay rare; check with
    blender_preflight. Tags: blade, edge (bevel strips), base."""
    st = [(0.0, base), (widest * length, 1.0), ((1 - tip) * length, 0.78)]

    def section(y, wf):
        hw, ht = width / 2 * wf, thickness / 2 * wf ** 0.5
        if bevel <= 0:
            return [(hw, y, 0), (0, y, ht), (-hw, y, 0), (0, y, -ht)]
        b = min(bevel * wf, hw * 0.5)
        return [(hw, y, 0), (hw - b, y, ht * 0.55), (0, y, ht), (-hw + b, y, ht * 0.55), (-hw, y, 0),
                (-hw + b, y, -ht * 0.55), (0, y, -ht), (hw - b, y, -ht * 0.55)]
    rings = [section(y, wf) for y, wf in st]
    s = Shape()
    _loft(s, rings, [tag, tag], cap0=((0.0, -thickness * 0.15, 0.0), 'base'), cap1=((0.0, length, 0.0), tag))
    if bevel > 0:      # faces between an edge vertex and its bevel vertices (none on the spine) become 'edge'
        V = np.array(s.v)
        for i, f in enumerate(s.f):
            if s.tag[i] != tag:
                continue
            pts = V[list(f)]
            on_edge = (np.abs(pts[:, 2]) < 1e-6) & (np.abs(pts[:, 0]) > 1e-6)
            if on_edge.any() and (np.abs(pts[:, 0]) > 1e-6).all():
                s.tag[i] = 'edge'
    return orient(s)


# ------------------------------------------------------------------ ground drop
def form_numbers(V, F):
    """axis_share / up_share / tilt exactly as research-jagex-craft/form_study.numbers (V y-up)."""
    V = np.asarray(V, float); F = np.asarray(F, int)
    t = V[F]
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    area = np.linalg.norm(n, axis=1) / 2
    ok = area > 0
    n = n[ok] / np.linalg.norm(n[ok], axis=1)[:, None]; area = area[ok]
    A = area.sum()
    axis = np.abs(n).max(1) >= math.cos(math.radians(10))
    up = np.abs(n[:, 1]) >= math.cos(math.radians(15))
    used = V[np.unique(F)]
    c = used - used.mean(0)
    w, vec = np.linalg.eigh(np.cov(c.T))
    tilt = math.degrees(math.asin(min(1.0, abs(vec[1, -1]))))
    ext = used.max(0) - used.min(0)
    return dict(axis_share=float(area[axis].sum() / A), up_share=float(area[up].sum() / A), tilt_deg=tilt,
                lift=float(ext[1] / max(ext[0], ext[2])), extent=[round(float(x), 1) for x in ext])


def slumped_ground_drop(V, F, slump=0.22, spread=0.10, sag=0.06, rolls=(5, 9, 13, 17, 21, 25), yaws=(13, 19, 25, 31, 37),
                        axis_max=0.12, up_max=0.15, show=(0.0, 0.0, -1.0)):
    """Worn shell -> gravity-settled ground mesh (same faces, new positions). Lays the object on its broad side
    (principal axes: longest -> x, shortest -> y), searches a small roll about the long axis and a yaw on the tile for
    the lowest axis_share + up_share (form_study's measures; real ground items keep the long axis level, tilt
    <= 4 degrees, JAGEX-CRAFT.md 2.2), then slumps: upper body compressed (y' = h (y/h)^(1+slump)), base spread
    outward by `spread`, long ends sag toward the floor by `sag` x height. Floor contact y = 0.
    Returns (V2, info) with the chosen roll/yaw and form numbers; info['ok'] says whether both shares are under their
    limits (axis_share <= 0.12, up_share <= 0.15: real back pieces 0.01-0.08 / 0.01-0.14).
    show: the direction (in the input's frame) of the face that must end up facing the sky: default -z, the front
    (real chest pieces on the ground show their front: Justiciar 22327, Torva 26384). None = let PCA decide."""
    V = np.asarray(V, float); F = np.asarray(F, int)
    c = V - V.mean(0)
    w, vec = np.linalg.eigh(np.cov(c.T))
    R = np.stack([vec[:, 2], vec[:, 0], vec[:, 1]])          # rows: long -> x, short -> y, middle -> z
    if np.linalg.det(R) < 0:
        R[2] *= -1
    if show is not None and (R @ np.asarray(show, float))[1] < 0:
        R = np.diag([1.0, -1.0, -1.0]) @ R            # turn over about the long axis: the shown face goes up
    base = c @ R.T
    best = None
    for roll in rolls:
        for yaw in yaws:
            X = base @ _rot(roll, 0, 0).T @ _rot(0, yaw, 0).T
            X = _settle(X, slump, spread, sag)
            fn = form_numbers(X, F)
            score = fn['axis_share'] + fn['up_share'] + 0.01 * fn['tilt_deg']
            if best is None or score < best[0]:
                best = (score, roll, yaw, X, fn)
    _, roll, yaw, X, fn = best
    return X, dict(roll_deg=roll, yaw_deg=yaw, **fn, ok=fn['axis_share'] <= axis_max and fn['up_share'] <= up_max)


def _settle(X, slump, spread, sag):
    X = X.copy()
    y0 = X[:, 1].min(); h = max(X[:, 1].max() - y0, 1e-6)
    yr = (X[:, 1] - y0) / h
    L = max(np.abs(X[:, 0]).max(), 1e-6)
    X[:, 1] = y0 + h * yr ** (1 + slump)
    k = 1 + spread * (1 - yr) ** 2
    cx, cz = X[:, 0].mean(), X[:, 2].mean()
    X[:, 0] = cx + (X[:, 0] - cx) * k
    X[:, 2] = cz + (X[:, 2] - cz) * k
    X[:, 1] -= sag * h * (X[:, 0] / L) ** 2 * yr
    X[:, 1] -= X[:, 1].min()
    return X


# ------------------------------------------------------------------ Blender layer
def to_blender(shape, name, collection=None, grey=(0, 0, 62), smooth_tags=('limb',), tag_list=None, origin=None):
    """Build a mesh object from a Shape (game units -> Blender via blender_kit's mapping: (x, z, y) / 128, winding
    reversed for the mirror). Adds an int face attribute 'part' (index into ob['part_tags']), one vertex group per
    tag, and a grey hsl material so it exports before painting. Faces are FLAT-shaded (hsl_..._flat: crisp facets,
    as Quiver v3's hard parts, 92% flat) except tags in smooth_tags (Gouraud across welded vertices: limbs)."""
    import bpy
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools'))
    import blender_kit as kit
    tags = list(tag_list) if tag_list else sorted(set(shape.tag))
    me = bpy.data.meshes.new(name)
    me.from_pydata([(x / 128, z / 128, y / 128) for x, y, z in shape.v], [], [tuple(reversed(f)) for f in shape.f])
    me.update()
    flat, smooth = kit.mat(*grey, flat=True), kit.mat(*grey)
    me.materials.append(flat); me.materials.append(smooth)
    me.polygons.foreach_set('material_index', [1 if t in smooth_tags else 0 for t in shape.tag])
    attr = me.attributes.new('part', 'INT', 'FACE')
    attr.data.foreach_set('value', [tags.index(t) for t in shape.tag])
    if origin is not None:          # which primitive a face came from (an int per face, kept through fuse())
        o = me.attributes.new('origin', 'INT', 'FACE')
        o.data.foreach_set('value', [int(origin)] * len(shape.f) if isinstance(origin, int) else list(origin))
    ob = bpy.data.objects.new(name, me)
    (collection or bpy.context.scene.collection).objects.link(ob)
    ob['part_tags'] = tags
    for t in tags:
        g = ob.vertex_groups.new(name=t)
        vs = sorted({v for f, tt in zip(shape.f, shape.tag) if tt == t for v in f})
        g.add(vs, 1.0, 'REPLACE')
    return ob


def fuse(objs, name=None):
    """Union intersecting closed primitives into ONE welded skin (Blender's exact boolean), so a fin or a lame set is
    not a separate shell pushed into the host (cleancheck line 4 'one skin'; line 5 'stuck-on'). Every object must
    have been made by to_blender with the SAME tag_list; face attributes 'part' and 'origin' and materials survive.
    Returns the fused object (the first one); the others are removed. Check the result with blender_preflight:
    intersection cuts can leave slivers that collapse at whole-unit rounding."""
    import bpy
    base = objs[0]
    for other in objs[1:]:
        mod = base.modifiers.new('fuse', 'BOOLEAN')
        mod.operation = 'UNION'; mod.solver = 'EXACT'; mod.object = other
        bpy.context.view_layer.objects.active = base
        with bpy.context.temp_override(object=base, active_object=base):
            bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.data.objects.remove(other, do_unlink=True)
    snap_integer(base)
    if name:
        base.name = name
    return base


def snap_integer(ob, passes=6):
    """Snap an object's vertices to whole GAME units (the export rounds there anyway), merge what lands together,
    dissolve the triangles that collapse, make normals consistent and outward. Repeats until stable."""
    import bmesh
    me = ob.data
    for _ in range(passes):
        bm = bmesh.new(); bm.from_mesh(me)
        mw = ob.matrix_world; inv = mw.inverted()
        for v in bm.verts:
            w = mw @ v.co
            w.x, w.y, w.z = (round(c * 128) / 128 for c in w)
            v.co = inv @ w
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-5)
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bad = [f for f in bm.faces if f.calc_area() < 1e-10]
        if bad:
            bmesh.ops.delete(bm, geom=bad, context='FACES')
        # edges shared by more than two faces: drop the smallest faces there, then close the holes left
        extra = set()
        for e in bm.edges:
            if len(e.link_faces) > 2:
                fs = sorted(e.link_faces, key=lambda f: f.calc_area())
                extra.update(fs[:len(fs) - 2])
        if extra:
            bmesh.ops.delete(bm, geom=list(extra), context='FACES')
            bad = bad or list(extra)
        loose = [v for v in bm.verts if not v.link_faces]
        if loose:
            bmesh.ops.delete(bm, geom=loose, context='VERTS')
        holes = [e for e in bm.edges if len(e.link_faces) == 1]
        if holes:
            res = bmesh.ops.holes_fill(bm, edges=holes, sides=0)
            bmesh.ops.triangulate(bm, faces=[f for f in res['faces'] if f.is_valid])
            bad = bad or holes
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        n = len(bm.faces)
        bm.to_mesh(me); bm.free(); me.update()
        if not bad:
            break
    return ob


def part_tag(ob, poly_index):
    """The tag string of a polygon built by to_blender (for osrs_paint's tag function)."""
    return ob['part_tags'][ob.data.attributes['part'].data[poly_index].value]
