"""osrs_arch.py: monumental architecture and animated set-piece primitives in GAME UNITS.  Authoring rules: UNTESTED.

Measured basis: ENV-CRAFT.md (20 real revision-239 scenery models, data/study.json). The defaults below cite it.
Nothing built with this module has been judged by the owner: a clean build is READY TO SHOW, not good.

Conventions (osrs_mesh's): (x, y_up, z), 128 units a tile, the model's origin at the footprint CENTRE (the client
centres a size-N loc on its footprint), floor y = 0, the front view looks from -z. Each builder returns an
`osrs_mesh.Shape` (welded, closed, outward) with a part tag per face; animated builders also return a `rig` dict.

  stepped_masonry_plinth(width, depth, courses, ...)  staggered chamfered stone courses, mortar reveals, running-bond
                                                       joints and deterministic per-block protrusion (never a box)
  pointed_arch_pillar(height, width, ...)             plinth die with recessed emblem panels, fluted shaft with torus
                                                       and astragal, flared capital morphing round -> square abacus;
                                                       arch=dict(...) adds a second pillar and a pointed (two-centred)
                                                       arch band between the capitals (separate shells: om.fuse them)
  animated_fire_core(radius, height, ...)             skelc-ready flame tongues (body + '_foot' root ring tags) and
                                                       ember diamonds, + rig: skeleton.json-style joints, alpha bands
  floating_crystal_cluster(n, ...)                    faceted bipyramid crystals hovering over a centre, optional
                                                       translucent outer shell band, + rig (orbit/bob joints)

Measured defaults (ENV-CRAFT.md section 3):
  * welded Gouraud is the norm: 0 of 13 checked real scenery models split a vertex; architecture flat share median
    0.12 (max 0.64). Crisp stone edges come from CHAMFER geometry (a 2-6 unit bevel band), not from flat shading.
    Builders tag faces; to_blender(smooth_tags=...) decides; the defaults here keep stone smooth, crystal flat.
  * architecture concave folds 0.10-0.15 (median 0.117), planar edges 0.44-0.57, broad planes 0.50-0.76,
    tris/tile 104-192 (median 174), footprint fill 0.60-0.94, height/tile 1.44-2.46.
  * animated set-pieces: moving faces 0.33-0.41 of the model (fountainhead 0.11, portal 0.78); the static part sits
    on 1-2 labels, the moving part on many (braziers 35); transforms: rotate + scale dominate, alpha (type 5) used by
    all six; alpha values 40-245; randomstart on 5 of 6.
"""
import math

import numpy as np

import envprims as EP
from envprims import Shape, om, TAU


# ------------------------------------------------------------------ outline helper
def _rect_outline(w, d, corner, blocks, parity, groove_w=4.0):
    """Points round a w x d rectangle with chamfered corners (corner units cut), in perimeter order, with kinds
    'corner' / 'lip' / 'groove' and a STONE id per point (a groove bottom belongs to no stone: -1).
    Each side holds blocks - 1 joints whatever the parity (lip, groove bottom, lip; `groove_w` units wide), so every
    course has the same point count and the courses loft into ONE shell; parity 0 puts the joints at j/blocks,
    parity 1 half a stone earlier (running bond). Between two lips a stone face is ONE planar quad per course (paint
    then changes at joints and folds, not across a stone: real masonry changes paint on only 0.003-0.086 of its
    flat-area edges, ENV-CRAFT.md 4)."""
    hw, hd = w / 2, d / 2
    c = min(corner, hw * 0.45, hd * 0.45)
    corners = [((hw - c, -hd), (hw, -hd + c)), ((hw, hd - c), (hw - c, hd)),
               ((-hw + c, hd), (-hw, hd - c)), ((-hw, -hd + c), (-hw + c, -hd))]
    joints = [j / blocks - (0.5 / blocks if parity % 2 else 0.0) for j in range(1, blocks)]
    pts, kinds, stone = [], [], []
    sid = 0
    for i in range(4):
        a = corners[i - 1][1]; b = corners[i][0]
        L = math.dist(a, b)
        pts.append(a); kinds.append('corner'); stone.append(sid)
        for g in joints:
            g = 0.06 + 0.88 * g
            for f, k in ((g - groove_w / 2 / L, 'lip'), (g, 'groove'), (g + groove_w / 2 / L, 'lip')):
                pts.append((a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)); kinds.append(k)
                if k == 'groove':
                    stone.append(-1); sid += 1
                else:
                    stone.append(sid)
        pts.append(b); kinds.append('corner'); stone.append(sid)
    nstones = sid + 1
    stone = [s_ % (nstones - 1) if s_ >= 0 else -1 for s_ in stone]   # the last corner stone wraps to the first
    return pts, kinds, stone


def _normals2d(pts):
    n = len(pts)
    out = []
    for k in range(n):
        a, b = np.array(pts[k - 1]), np.array(pts[(k + 1) % n])
        t = b - a
        nn = np.array([t[1], -t[0]]); nn /= np.linalg.norm(nn) or 1
        out.append(nn)
    c = np.mean(pts, axis=0)
    if np.dot(out[0], np.array(pts[0]) - c) < 0:
        out = [-v for v in out]
    return out


def _offset(pts, nrm, d):
    return [(p[0] + n[0] * d, p[1] + n[1] * d) for p, n in zip(pts, nrm)]


# ------------------------------------------------------------------ 1. stepped masonry plinth
def stepped_masonry_plinth(width=224, depth=224, courses=((26, 0), (22, 12), (18, 12)), chamfer=3.0, corner=6.0,
                           blocks=3, mortar=2.0, protrude=2.0, cap=None, seed=7):
    """Stacked stone courses on the floor (y = 0 up), centred on the origin, ONE closed welded loft.

    courses: (height, inset) per course, bottom first; inset = how far this course steps IN from the one below
      (the first course's inset is ignored). Real stepped bases (Wardens pillar 45582, Colosseum pillar 52490): two to
      four courses, steps 8-16 units, course height 16-30.
    chamfer: the 45-degree bevel on each course's top edge (units; >= 2 survives the whole-unit weld). This band is
      what makes a welded Gouraud block read crisp (ENV-CRAFT.md 3.1).
    blocks: stones per side per course; joints are V-grooves `mortar` deep; alternate courses shift their joints half
      a stone (running bond). protrude: every stone face and corner is pushed out by a deterministic 0..protrude
      units (irregular, never a uniform box). mortar: also the reveal (inset) at the foot of every upper course.
    cap: optional (height, overhang): a cornice slab on top that overhangs the last course.
    Tags (band roles): stone, chamfer, mortar, tread (step tops), top, cap, base (underside)."""
    R = EP.rng(seed)
    rings, tags = [], []
    y = 0.0
    w, d = float(width), float(depth)
    allc = list(courses) + ([(cap[0], -cap[1])] if cap else [])
    for i, (h, inset) in enumerate(allc):
        if i:
            w -= 2 * inset; d -= 2 * inset
        pts, kinds, stone = _rect_outline(w, d, corner, blocks, parity=i, groove_w=max(2 * mortar, 3.0))
        nrm = _normals2d(pts)
        push = R.uniform(0, protrude, max(stone) + 1)
        prot = [-mortar if k == 'groove' else float(push[sid]) for k, sid in zip(kinds, stone)]
        face = [(p[0] + n[0] * o, p[1] + n[1] * o) for p, n, o in zip(pts, nrm, prot)]
        is_cap = cap is not None and i == len(allc) - 1
        body = 'cap' if is_cap else 'stone'
        if i:
            foot = _offset(pts, nrm, -mortar)
            rings.append([(x, y, z) for x, z in foot]); tags.append('mortar')
            rings.append([(x, y + mortar, z) for x, z in face]); tags.append(body)
        else:
            rings.append([(x, 0.0, z) for x, z in face]); tags.append(body)
        top = y + h
        rings.append([(x, top - chamfer, z) for x, z in face]); tags.append('chamfer')
        inner = _offset(pts, nrm, -chamfer)
        rings.append([(x, top, z) for x, z in inner]); tags.append('tread')
        y = top
    s = Shape()
    # band k (ring k -> ring k + 1) takes tags[k]; the top ring closes with a fan
    EP.loft_caps(s, rings, tags[:-1], cap0=((0.0, 0.0, 0.0), 'base'), cap1=((0.0, y, 0.0), 'cap' if cap else 'top'))
    return EP.make_consistent(s)


# ------------------------------------------------------------------ 2. pointed arch pillar
def _panel_box(w, d, h, y0=0.0, chamfer=3.0, panel=0.55, recess=3.0, tag='die'):
    """Closed die block w x d x h with a recessed emblem panel (share `panel` of each side face; panel=0 for none)
    on all four sides and a chamfered top edge. Faces emitted explicitly; position welding closes the shell and
    make_consistent fixes the winding."""
    s = Shape()
    hw, hd = w / 2, d / 2
    y1 = y0 + h - chamfer
    yt = y0 + h
    sides = [((0, 0, -1), (-hw, -hd), (hw, -hd)), ((1, 0, 0), (hw, -hd), (hw, hd)),
             ((0, 0, 1), (hw, hd), (-hw, hd)), ((-1, 0, 0), (-hw, hd), (-hw, -hd))]
    pm = (1 - panel) / 2 if panel > 0.01 else None
    us = [0, pm, 1 - pm, 1] if pm else [0, 1]
    top_ring, bot_ring = [], []
    for nrm, a, b in sides:
        A = np.array([a[0], 0, a[1]], float); B = np.array([b[0], 0, b[1]], float); N = np.array(nrm, float)
        L = np.linalg.norm(B - A); T = (B - A) / L

        def P(u, v, inset=0.0):
            q = A + (B - A) * u
            return (q[0] - N[0] * inset, y0 + (y1 - y0) * v, q[2] - N[2] * inset)
        if pm:
            vs = [0, pm * 0.8, 1 - pm * 0.8, 1]
            for iu in range(3):
                for iv in range(3):
                    if iu == 1 and iv == 1:
                        continue
                    s.face([P(us[iu], vs[iv]), P(us[iu + 1], vs[iv]), P(us[iu + 1], vs[iv + 1]), P(us[iu], vs[iv + 1])], tag)
            o = [P(us[1], vs[1]), P(us[2], vs[1]), P(us[2], vs[2]), P(us[1], vs[2])]
            bu = recess * 0.6 / L; bv = recess * 0.6 / (y1 - y0)
            i_ = [P(us[1] + bu, vs[1] + bv, recess), P(us[2] - bu, vs[1] + bv, recess),
                  P(us[2] - bu, vs[2] - bv, recess), P(us[1] + bu, vs[2] - bv, recess)]
            for k in range(4):
                s.face([o[k], o[(k + 1) % 4], i_[(k + 1) % 4], i_[k]], 'panel_reveal')
            s.face(i_, 'emblem')
        else:
            s.face([P(0, 0), P(1, 0), P(1, 1), P(0, 1)], tag)
        Ai = A - N * chamfer + T * chamfer; Bi = B - N * chamfer - T * chamfer
        outer = [P(u, 1) for u in us]
        inner = [tuple(Ai + (Bi - Ai) * u + np.array([0, yt, 0])) for u in us]
        for k in range(len(us) - 1):
            s.face([outer[k], outer[k + 1], inner[k + 1], inner[k]], 'chamfer')
        top_ring += inner[:-1]
        bot_ring += [P(u, 0) for u in us[:-1]]
    ct = (0.0, yt, 0.0); cb = (0.0, y0, 0.0)
    n = len(top_ring)
    for k in range(n):
        s.face([ct, top_ring[k], top_ring[(k + 1) % n]], 'tread')
        s.face([cb, bot_ring[k], bot_ring[(k + 1) % n]], 'base')
    return EP.make_consistent(s)



def _superellipse_ring(rx, rz, n, y, expo, phase=0.0):
    pts = []
    for k in range(n):
        th = phase + TAU * k / n
        c, sn = math.cos(th), math.sin(th)
        x = rx * math.copysign(abs(c) ** (2 / expo), c)
        z = rz * math.copysign(abs(sn) ** (2 / expo), sn)
        pts.append((x, y, z))
    return pts


def pillar_shaft(height, radius, y0, sides=8, flutes=True, flute_depth=3.0, entasis=0.04, capital=None):
    """Fluted column shaft from y0 to y0 + height with torus foot, astragal and a flared capital morphing round ->
    chamfered-square abacus. capital: dict(height, half_width) (default: 28 units, 1.45 radius)."""
    n = sides * 2 if flutes else sides
    cap = {'height': 28.0, 'half_width': radius * 1.45}; cap.update(capital or {})

    def ring(r, y, expo=2.0, flute=flutes, rr=None):
        pts = _superellipse_ring(r, r, n, y, expo, phase=math.pi / n)
        if flute:
            pts = [(x * (1 - (flute_depth / max(r, 1)) * (k % 2)), yy, z * (1 - (flute_depth / max(r, 1)) * (k % 2)))
                   for k, (x, yy, z) in enumerate(pts)]
        return pts
    top = y0 + height
    shaft_top = top - cap['height']
    sta = [(ring(radius * 1.32, y0 - 2, flute=False), 'torus'), (ring(radius * 1.28, y0 + 5, flute=False), 'torus'),
           (ring(radius * 1.12, y0 + 10, flute=False), 'torus'), (ring(radius, y0 + 14), 'shaft'),
           (ring(radius * (1 + entasis), y0 + 14 + (shaft_top - y0 - 14) * 0.35), 'shaft'),
           (ring(radius * 0.94, shaft_top - 10), 'shaft'), (ring(radius * 0.94, shaft_top - 8, flute=False), 'astragal'),
           (ring(radius * 1.06, shaft_top - 5, flute=False), 'astragal'), (ring(radius * 1.0, shaft_top, flute=False), 'capital')]
    hwid = cap['half_width']
    ch = cap['height']
    for f, e, rr in ((0.35, 3.0, 0.62), (0.62, 5.0, 0.86), (0.72, 8.0, 1.0), (0.86, 8.0, 1.0)):
        sta.append((_superellipse_ring(radius + (hwid - radius) * rr, radius + (hwid - radius) * rr, n,
                                       shaft_top + ch * f, e, phase=math.pi / n), 'capital' if f < 0.7 else 'abacus'))
    sta.append((_superellipse_ring(hwid - 3, hwid - 3, n, top, 8.0, phase=math.pi / n), 'abacus'))
    rings = [r for r, _ in sta]
    tags = [t for _, t in sta[1:]]
    s = Shape()
    EP.loft_caps(s, rings, tags, cap0=((0.0, y0 - 2, 0.0), 'torus'), cap1=((0.0, top, 0.0), 'abacus_top'))
    return om.orient(s)


def pointed_arch(span, rise_ratio, band, thickness, y0, segs=8):
    """Two-centred (pointed) arch band: intrados springers at x = +-span/2 on the line y = y0. rise_ratio = arc
    radius / span (0.5 round, 1.0 equilateral Gothic). The extrados uses the same two centres, radius + band.
    Returns a closed Shape (tags arch_face, intrados, extrados, springer)."""
    s_ = span / 2
    R = max(rise_ratio, 0.5) * span
    cxl = -s_ + R                     # the left half's centre lies right of its springer

    def curve(r):
        ta = math.acos(max(-1.0, min(1.0, -cxl / r)))
        left = [(cxl + r * math.cos(math.pi + (ta - math.pi) * k / segs), y0 + r * math.sin(math.pi + (ta - math.pi) * k / segs))
                for k in range(segs + 1)]
        left[-1] = (0.0, left[-1][1])
        return left + [(-x, y) for x, y in reversed(left[:-1])]
    s = EP.extrude_strip(curve(R), curve(R + band), -thickness / 2, thickness / 2,
                         dict(front='arch_face', back='arch_face', inner='intrados', outer='extrados', end='springer'))
    return EP.make_consistent(s)



def pointed_arch_pillar(height=300, width=96, sides=8, flutes=True, die_height=40, emblem=True, capital_height=28,
                        arch=None):
    """A carved column on a panelled die, or (arch=dict(span, rise_ratio=0.9, band=22, thickness=None)) an open arch
    bay: two such columns `span` apart (centre to centre) and a two-centred pointed arch band springing from the
    abacus tops. Real references: Civitas temple pillar 52401 (h/tile 2.98, 164 tris/tile), Colosseum pillar 52490
    (stepped base, 195 tris/tile), Wardens pillar 45582 (84 tris/tile, gold capital band).
    Shells: die, shaft (+ arch). They intersect (never float): om.fuse them in Blender for one skin.
    Tags: die, panel_reveal, emblem, chamfer, tread, base, torus, shaft, astragal, capital, abacus, abacus_top,
    (arch_face, intrados, extrados, springer)."""
    r = width * 0.30
    shaft_h = height - die_height

    def one(dx):
        s = _panel_box(width, width, die_height, panel=0.55 if emblem else 0.0, recess=3.0)
        s.merge(pillar_shaft(shaft_h, r, die_height, sides=sides, flutes=flutes,
                             capital=dict(height=capital_height, half_width=width * 0.47)))
        return s.moved(dx, 0, 0) if dx else s
    if not arch:
        return om.orient(one(0))
    span = arch['span']
    s = one(-span / 2).merge(one(span / 2))
    band = arch.get('band', width * 0.5)
    inner = span - 2 * width * 0.30                      # springers on the inner half of each abacus
    s.merge(pointed_arch(inner, arch.get('rise_ratio', 0.9), band, arch.get('thickness') or width * 0.7, height - 2))
    return om.orient(s)


# ------------------------------------------------------------------ 3. animated fire core
def _tongue(base, height, r0, sides, bend, twist, seed, tag, stations=5):
    R = EP.rng(seed)
    rings = []
    radii = [r0, r0 * 0.92, r0 * 0.66, r0 * 0.36]
    ys = [0.0, 0.28, 0.58, 0.84]
    for k, (f, rr) in enumerate(zip(ys, radii)):
        dx = bend[0] * math.sin(f * math.pi * 0.9) + R.uniform(-1, 1) * r0 * 0.08
        dz = bend[1] * math.sin(f * math.pi * 0.9)
        c = (base[0] + dx, base[1] + f * height, base[2] + dz)
        rings.append(EP.ring_circle(c, rr, sides, c[1], phase=twist * f + k * 0.0))
    tip = (base[0] + bend[0] * 0.2, base[1] + height, base[2] + bend[1] * 0.2)
    s = Shape()
    tags = [f'{tag}_foot', tag, tag]
    EP.loft_caps(s, rings, tags, cap0=((base[0], base[1] - r0 * 0.2, base[2]), f'{tag}_foot'), cap1=(tip, tag))
    return om.orient(s)


def _diamond(c, r, tag, stretch=1.6):
    s = Shape()
    x, y, z = c
    top, bot = (x, y + r * stretch, z), (x, y - r * stretch, z)
    eq = [(x + r, y, z), (x, y, z + r), (x - r, y, z), (x, y, z - r)]
    for k in range(4):
        a, b = eq[k], eq[(k + 1) % 4]
        s.face([top, b, a], tag); s.face([bot, a, b], tag)
    return om.orient(s)


def animated_fire_core(radius=40, height=120, tongues=3, sides=4, embers=3, ember_size=4.0, y0=0.0, core=True, seed=3,
                       flame_alpha=0, outer_alpha=80, ember_alpha=64):
    """Flame tongues (separate closed shells, so each can turn and stretch about its own root) and ember diamonds.
    Tongue k: tag f'tongue{k}' with its root ring tagged f'tongue{k}_foot' (the pivot group, as the Solar Brazier's
    skeleton.json: own [name, name_foot], pivot [name_foot]). Real braziers (56976, 56710): 33-37% of faces move,
    rotate + scale dominate, alpha on a few labels; Stage 4 brazier: tongues at 0/120/240 deg, embers taper to zero
    size at their hidden reset. `sides` 3-5 (crystalline tongues read at 1x; 4 default). Sizes >= 4 units survive
    the whole-unit weld. Returns (shape, rig): rig = dict(skeleton=skeleton.json-style joints, alpha={tag: byte},
    pivots={tag: point}, static_label_note). Place the core so its feet sink into the bowl (no floating shell)."""
    s = Shape()
    joints, alpha, pivots = [], {}, {}
    for k in range(tongues):
        ang = TAU * k / tongues + 0.3
        base = (radius * 0.35 * math.cos(ang), y0, radius * 0.35 * math.sin(ang))
        h = height * (0.78 + 0.18 * ((k * 7 + seed) % 3) / 2)
        bend = (radius * 0.30 * math.cos(ang + 0.9), radius * 0.30 * math.sin(ang + 0.9))
        tag = f'tongue{k}'
        s.merge(_tongue(base, h, radius * 0.42, sides, bend, twist=0.9, seed=seed + k, tag=tag))
        joints.append(dict(name=tag, parent=None, own=[tag, f'{tag}_foot'], pivot=[f'{tag}_foot'],
                           channels=['scale', 'turn', dict(kind='alpha', faces=[tag])]))
        alpha[tag] = outer_alpha; alpha[f'{tag}_foot'] = flame_alpha; pivots[tag] = base
    if core:
        s.merge(_tongue((0.0, y0, 0.0), height * 1.05, radius * 0.30, sides, (0.0, 0.0), twist=1.4, seed=seed + 9, tag='core'))
        joints.append(dict(name='core', parent=None, own=['core', 'core_foot'], pivot=['core_foot'],
                           channels=['scale', dict(kind='alpha', faces=['core'])]))
        alpha['core'] = flame_alpha; alpha['core_foot'] = flame_alpha; pivots['core'] = (0.0, y0, 0.0)
    for k in range(embers):
        ang = TAU * (k + 0.5) / max(embers, 1)
        c = (radius * 0.55 * math.cos(ang), y0 + height * (0.55 + 0.15 * k), radius * 0.55 * math.sin(ang))
        tag = f'ember{k}'
        s.merge(_diamond(c, ember_size, tag))
        joints.append(dict(name=tag, parent=None, own=[tag], pivot=[tag], channels=['scale', 'move', dict(kind='alpha', faces=[tag])]))
        alpha[tag] = ember_alpha; pivots[tag] = c
    rig = dict(skeleton=dict(order='as-written', joints=joints), alpha=alpha, pivots=pivots,
               static_label_note='architecture keeps reserved static label 0 (Solar Brazier skel/rig.json); every '
                                 'tag above becomes its own vertex group; embers are floating by design (preflight '
                                 'reports them as floating shells: expected for an animated piece, not for a static one)')
    return s, rig


# ------------------------------------------------------------------ 4. floating crystal cluster
def crystal_spire(base, length, radius, sides=6, direction=(0, 1, 0), shoulder=0.72, tip=0.28, bipyramid=False,
                  tag='crystal', seed=0, twist=0.0):
    """One faceted crystal along `direction` from `base`: hex (sides) prism tapering to a point; bipyramid=True
    also points the bottom (a floating gem). Flat-shade crystals (real crystal 36217: 100% flat; Akkha 28%)."""
    d = np.asarray(direction, float); d /= np.linalg.norm(d)
    ref = np.array([1.0, 0, 0]) if abs(d[0]) < 0.9 else np.array([0, 0, 1.0])
    u = np.cross(d, ref); u /= np.linalg.norm(u); v = np.cross(d, u)
    B = np.asarray(base, float)

    def ring(f, r):
        c = B + d * length * f
        return [tuple(c + r * (math.cos(TAU * k / sides + twist) * u + math.sin(TAU * k / sides + twist) * v))
                for k in range(sides)]
    rings = [ring(0.0, radius * (0.82 if bipyramid else 0.92)), ring(shoulder * (0.85 if bipyramid else 1), radius),
             ring(1 - tip, radius * 0.78)]
    s = Shape()
    apex = tuple(B + d * length)
    if bipyramid:
        foot = tuple(B - d * length * 0.32)
        EP.loft_caps(s, rings, [tag, tag], cap0=(foot, tag), cap1=(apex, tag))
    else:
        EP.loft_caps(s, rings, [tag, tag], cap0=(tuple(B - d * radius * 0.3), f'{tag}_root'), cap1=(apex, tag))
    return om.orient(s)


def floating_crystal_cluster(n=3, centre=(0.0, 120.0, 0.0), orbit=34.0, length=46.0, radius=9.0, sides=6, shell=True,
                             shell_gap=2.5, seed=5, crystal_alpha=0, shell_alpha=150, core=True):
    """`n` bipyramid crystals hovering round `centre` (each its own shell and joint for orbit + bob), an optional
    central core crystal, and per crystal an optional translucent outer shell band (`shell_gap` units larger, alpha
    `shell_alpha`: Akkha teleport crystal 45866 uses alpha 40-200 on 26% of its area; keep the gap >= 2 units or the
    two layers fight at whole-unit rounding). Returns (shape, rig) like animated_fire_core. Floating by design."""
    R = EP.rng(seed)
    s = Shape()
    joints, alpha, pivots = [], {}, {}
    cx, cy, cz = centre
    items = [('core', (cx, cy - length * 0.4, cz), (0, 1, 0), length * 1.25, radius * 1.3)] if core else []
    for k in range(n):
        ang = TAU * k / n + R.uniform(-0.2, 0.2)
        p = (cx + orbit * math.cos(ang), cy + R.uniform(-12, 12) - length * 0.3, cz + orbit * math.sin(ang))
        tilt = (0.25 * math.cos(ang), 1.0, 0.25 * math.sin(ang))
        items.append((f'crystal{k}', p, tilt, length * R.uniform(0.75, 1.0), radius * R.uniform(0.8, 1.0)))
    for tag, p, dirv, L, r in items:
        s.merge(crystal_spire(p, L, r, sides=sides, direction=dirv, bipyramid=True, tag=tag, twist=0.3))
        alpha[tag] = crystal_alpha; pivots[tag] = p
        own = [tag]
        if shell:
            st = f'{tag}_shell'
            d = np.asarray(dirv, float); d /= np.linalg.norm(d)
            s.merge(crystal_spire(tuple(np.asarray(p) - d * shell_gap * 0.5), L + shell_gap * 1.6, r + shell_gap,
                                  sides=sides, direction=dirv, bipyramid=True, tag=st, twist=0.3))
            alpha[st] = shell_alpha; own.append(st)
        joints.append(dict(name=tag, parent=None, own=own, pivot=[tag],
                           channels=['move', 'turn', dict(kind='alpha', faces=own)]))
    rig = dict(skeleton=dict(order='as-written', joints=joints), alpha=alpha, pivots=pivots,
               static_label_note='hovering crystals are floating shells by design')
    return s, rig


# ------------------------------------------------------------------ Blender helpers
def set_tag_alpha(ob, alpha_by_tag, grey=(0, 0, 62)):
    """Inside Blender, after om.to_blender: give every face whose part tag has a non-zero alpha a grey material
    carrying that transparency byte (blender_kit's _aN suffix), keeping _flat. osrs_paint.paint_objects keeps the
    _aN suffix when it repaints, so set alpha BEFORE painting."""
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools'))
    import blender_kit as kit
    import osrs_paint as op
    me = ob.data
    for poly in me.polygons:
        t = om.part_tag(ob, poly.index)
        a = int(alpha_by_tag.get(t, 0))
        if not a:
            continue
        old = me.materials[poly.material_index].name
        mt = op.MAT.fullmatch(old)
        flat = bool(mt and mt[4])
        m = kit.mat(*grey, flat=flat, alpha=a)
        if me.materials.find(m.name) < 0:
            me.materials.append(m)
        poly.material_index = me.materials.find(m.name)
    return ob
