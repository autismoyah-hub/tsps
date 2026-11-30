"""osrs_organic.py: organic scenery primitives (rocks, crystals, trees, foliage) in GAME UNITS.  Authoring rules: UNTESTED.

Measured basis: ENV-CRAFT.md (data/study.json: Varlamore cypress 52449, Prifddinas tree 36672, Auburnvale pine 55122,
Custodia roots 57221, Stranglewood rock 48569, desert outcrop 44109, Prifddinas crystal support 36370 and outcrop
36217). Nothing built with this module has been judged by the owner: a clean build is READY TO SHOW, not good.

Conventions (osrs_mesh's): (x, y_up, z), origin at the footprint centre, floor y = 0. Every builder returns an
`osrs_mesh.Shape`: welded, closed shells, outward, a part tag per face. Pieces are separate CLOSED shells that
intersect each other (a rock sunk into another, a root into the trunk), never a floating panel; om.fuse in Blender
if one skin is wanted (real organic scenery does not need it: the Stranglewood rock is five separate boulders).

  faceted_rock_cluster(...)   convex-hull boulders (few hull points = big triangles and firm 30-50 deg folds, the
                              measured organic signature), one welded midpoint subdivision with radial jitter, flat
                              floor contact; style 'boulder' | 'shard' (tall angular basalt / obsidian)
  crystal_outcrop(...)        clustered tapered hex/pent shards fanning out of a common root; optional translucent
                              outer shell band
  gnarled_trunk(...)          twisting lobed trunk (lobes rotate up the trunk), flared base, roots that run down to the
                              floor, branches toward the canopy; `.tips` = branch ends (canopy anchors)
  canopy_tier(...) / faceted_canopy_cluster(...)   stepped umbrella tufts with jagged drooping rims, a lighter top and
                              a darker underside tag, stacked in tiers (modern Prifddinas / Varlamore tree grammar)

Measured organic band (ENV-CRAFT.md 3.3): firm folds 0.14-0.22 (architecture 0.08-0.12), planar edges 0.19-0.30,
broad planes 0.02-0.14 (rocks and trees are NOT big coplanar slabs: they are big TRIANGLES at firm folds), concave
0.05-0.18 (rocks 0.03-0.16, trees 0.21-0.24), tris/tile 121-291, smooth (Gouraud) shading on all but crystals,
painted ramp 2-5 tones (the engine light makes 60-90% of the lit variation on trees and rocks).
"""
import math

import numpy as np

import envprims as EP
from envprims import Shape, om, TAU
import osrs_arch as A


# ------------------------------------------------------------------ rocks
def _rock_points(c, rx, ry, rz, n, R, style):
    pts = []
    # base ring on the floor (flat contact) and a few points over a squashed ellipsoid
    nb = 6 if style == 'boulder' else 5
    ph = R.uniform(0, TAU)
    for k in range(nb):
        th = ph + TAU * k / nb + R.uniform(-0.2, 0.2)
        f = R.uniform(0.80, 0.95)
        pts.append((c[0] + rx * f * math.cos(th), 0.0, c[2] + rz * f * math.sin(th)))
    for k in range(n):
        th = R.uniform(0, TAU)
        if style == 'shard':
            u = R.uniform(0.25, 0.95)
        else:
            u = R.uniform(0.15, 0.95)
        el = math.asin(u)                                   # elevation above the floor plane
        rad = R.uniform(0.70, 1.0)
        x = c[0] + rx * rad * math.cos(el) * math.cos(th)
        z = c[2] + rz * rad * math.cos(el) * math.sin(th)
        y = ry * rad * math.sin(el)
        pts.append((x, y, z))
    top = (c[0] + R.uniform(-0.25, 0.25) * rx, ry * (1.0 if style == 'shard' else R.uniform(0.85, 1.0)),
           c[2] + R.uniform(-0.25, 0.25) * rz)
    pts.append(top)
    if style == 'boulder':                                  # a flattish top plane: two more points near the top
        for k in range(2):
            th = R.uniform(0, TAU)
            pts.append((top[0] + rx * 0.35 * math.cos(th), top[1] * R.uniform(0.9, 0.97), top[2] + rz * 0.35 * math.sin(th)))
    return pts


def faceted_rock_cluster(footprint=(200, 200), height=110, rocks=4, points=9, subdiv=1, jitter=0.10, style='boulder',
                         seed=11, main_share=0.62, tag='rock', top_tag='rock_top', top_ny=0.55, centre=(0.0, 0.0)):
    """A cluster of faceted boulders standing on the floor inside `footprint` (x, z units), the largest `height` tall.
    Each boulder: convex hull of `points` random points on a squashed ellipsoid + a floor ring (flat contact at y = 0),
    so a few big triangles meet at firm folds (real organic firm-fold share 0.14-0.22, broad planes 0.02-0.14), then
    `subdiv` welded midpoint splits with radial jitter (fraction of edge length) so the facets are not glassy.
    style 'shard': fewer, taller points (angular basalt / obsidian spikes). Boulders are separate closed shells that
    intersect (concave folds where they meet: real rocks 0.03-0.16). Faces whose normal points up more than `top_ny`
    get `top_tag` (paint them lighter, or not: the engine light already lifts them), the floor face 'base'."""
    R = EP.rng(seed)
    fx, fz = footprint
    s = Shape()
    placed = []
    for k in range(rocks):
        share = main_share if k == 0 else main_share * R.uniform(0.38, 0.62)
        rx = fx / 2 * share * R.uniform(0.85, 1.05)
        rz = fz / 2 * share * R.uniform(0.85, 1.05)
        ry = height * (1.0 if k == 0 else share / main_share * R.uniform(0.55, 0.85))
        if style == 'shard':
            rx *= 0.65; rz *= 0.65
        rx, rz, ry = max(rx, 14.0), max(rz, 14.0), max(ry, 14.0)
        if k == 0:
            c = (centre[0], 0.0, centre[1])
        else:
            ang = TAU * k / max(rocks - 1, 1) + R.uniform(-0.4, 0.4)
            dist = fx / 2 * main_share * R.uniform(0.75, 1.0)
            c = (centre[0] + dist * math.cos(ang), 0.0, centre[1] + dist * math.sin(ang))
            # keep inside the footprint
            c = (max(-fx / 2 + rx, min(fx / 2 - rx, c[0])), 0.0, max(-fz / 2 + rz, min(fz / 2 - rz, c[2])))
        # a hull can hold slivers that collapse at the exporter's whole-unit weld: redraw this boulder's points
        # (deterministically, from the same generator) until it validates clean (attempts recorded in .attempts)
        for attempt in range(40):
            pts = _rock_points(c, rx, ry, rz, points if style == 'boulder' else max(6, points - 3), R, style)
            rock = Shape()
            P = np.round(np.array(pts))
            for a, b, cc in EP.hull(P):
                rock.face([P[a], P[b], P[cc]], tag)
            # small boulders (any radius under 24 units) are not subdivided: their split triangles would be slivers
            # at the whole-unit weld; a minimum size keeps every satellite readable at 1x
            sub = subdiv if min(rx, ry, rz) >= 24 else 0
            rock = EP.subdivide(rock, sub, jitter=jitter, centre=(c[0], ry * 0.4, c[2]), seed=seed * 31 + k)
            rock.v = [tuple(float(round(x)) for x in v) for v in rock.v]
            rock = om.orient(rock)
            v = EP.validate(rock)
            if v['ok'] and not v['non_manifold'] and min(_min_heights(rock)) >= 1.5:
                break
        else:
            raise RuntimeError('faceted_rock_cluster: no clean boulder in 40 draws; change seed or size')
        s.merge(rock)
        placed.append(attempt)
    s = om.orient(s)
    V = np.array(s.v)
    for i, f in enumerate(s.f):
        p = V[list(f)]
        n = np.cross(p[1] - p[0], p[2] - p[0]); n /= np.linalg.norm(n) or 1
        if (np.abs(p[:, 1]) < 1e-6).all():
            s.tag[i] = 'base'
        elif n[1] > top_ny:
            s.tag[i] = top_tag
    s.attempts = placed
    return s


def _min_heights(shape):
    """per triangle: smallest altitude (2 x area / longest edge), game units: below ~1.5 a triangle is a sliver."""
    V = np.array(shape.v, float)
    out = []
    for f in shape.f:
        for k in range(1, len(f) - 1):
            a, b, c = V[f[0]], V[f[k]], V[f[k + 1]]
            area2 = np.linalg.norm(np.cross(b - a, c - a))
            longest = max(np.linalg.norm(b - a), np.linalg.norm(c - b), np.linalg.norm(a - c))
            out.append(area2 / max(longest, 1e-9))
    return out


# ------------------------------------------------------------------ crystals
def crystal_outcrop(base=(0.0, 0.0, 0.0), count=6, height=110, radius=11, spread=0.55, sides=6, seed=21, shell=False,
                    shell_gap=2.5, sink=14, tag='crystal'):
    """`count` tapered shards fanning out of a common root at `base` (sunk `sink` units into whatever they grow from):
    the tallest stands nearly upright, the others lean out by up to `spread` (radians-ish) at golden-angle azimuths and
    are 45-85% as long. sides 6 (hex) or 5 (pentagonal). Real ore crystal 36217: 304 tris, 100% flat, one colour L 99
    at alpha 75 (fully translucent); Akkha's crystal: 28% flat, alpha 40-200 on 26% of its area. shell=True adds a
    translucent outer band (tag f'{tag}_shell', `shell_gap` units out) on the two largest shards."""
    R = EP.rng(seed)
    s = Shape()
    b = np.asarray(base, float)
    order = []
    for k in range(count):
        if k == 0:
            d = np.array([R.uniform(-0.08, 0.08), 1.0, R.uniform(-0.08, 0.08)])
            L, r = height, radius
        else:
            az = k * 2.39996 + R.uniform(-0.3, 0.3)
            lean = spread * R.uniform(0.55, 1.0)
            d = np.array([math.sin(lean) * math.cos(az), math.cos(lean), math.sin(lean) * math.sin(az)])
            L = height * R.uniform(0.45, 0.85); r = radius * R.uniform(0.6, 0.9)
        d /= np.linalg.norm(d)
        root = b - d * sink + np.array([R.uniform(-1, 1) * radius * 0.4, 0, R.uniform(-1, 1) * radius * 0.4])
        s.merge(A.crystal_spire(tuple(root), L + sink, r, sides=sides, direction=tuple(d), tag=tag,
                                twist=R.uniform(0, 1), shoulder=0.70, tip=0.24))
        order.append((L, root, d, r))
        if shell and k < 2:
            s.merge(A.crystal_spire(tuple(root - d * 1), L + sink + shell_gap * 2, r + shell_gap, sides=sides,
                                    direction=tuple(d), tag=f'{tag}_shell', twist=0.0, shoulder=0.70, tip=0.24))
    return s


# ------------------------------------------------------------------ trees
def gnarled_trunk(height=230, base_radius=20, top_radius=10, ring=8, stations=8, twist=1.6, lobes=3, lobe_depth=0.16,
                  lean=(14, -6), wiggle=7, flare=0.7, roots=4, root_len=70, root_radius=8, branches=3,
                  branch_len=70, branch_radius=6, seed=31):
    """A low-poly twisted trunk standing on the floor: horizontal rings of `ring` vertices along a leaning, wiggling
    centreline; each ring is lobed (`lobes` bulges, `lobe_depth` of the radius) and the lobes rotate `twist` radians
    from root to crown, so the bark reads twisted at 1x; the foot flares (`flare` x radius at y = 0). Roots
    (osrs_mesh.tapered_limb, ring 8) leave the flare and run down to touch the floor; branches leave the upper third
    and climb outward; both are closed shells sunk into the trunk. `.tips` lists the branch ends (canopy anchors) and
    the crown top. Tags: bark, bark_top (crown cap), root, branch, cap (limb ends).
    Real: Prifddinas tree 36672 trunk is a pale curved column under tiered canopy; cypress 52449 hides its trunk;
    roots 57221: 340 tris over 3 tiles, concave 0.10."""
    R = EP.rng(seed)
    cl = []
    for i in range(stations):
        t = i / (stations - 1)
        x = lean[0] * t * t + wiggle * math.sin(t * 5.1 + seed) * t
        z = lean[1] * t * t + wiggle * math.cos(t * 4.3 + seed * 0.7) * t
        cl.append((x, height * t, z))
    rings = []
    for i, (x, y, z) in enumerate(cl):
        t = i / (stations - 1)
        r = base_radius + (top_radius - base_radius) * t
        r *= 1 + flare * (1 - t) ** 6
        ph = twist * t + R.uniform(-0.1, 0.1)
        pts = []
        for k in range(ring):
            th = TAU * k / ring
            rr = r * (1 + lobe_depth * math.cos(lobes * th + ph * lobes))
            pts.append((x + rr * math.cos(th + ph * 0.5), y, z + rr * math.sin(th + ph * 0.5)))
        rings.append(pts)
    s = Shape()
    EP.loft_caps(s, rings, ['bark'] * (stations - 1), cap0=((cl[0][0], 0.0, cl[0][2]), 'base'),
                 cap1=((cl[-1][0], height + top_radius * 0.6, cl[-1][2]), 'bark_top'))
    s = om.orient(s)
    for k in range(roots):
        az = TAU * k / roots + R.uniform(-0.35, 0.35)
        L = root_len * R.uniform(0.75, 1.1)
        r0 = root_radius * R.uniform(0.85, 1.15)
        p0 = (base_radius * 0.3 * math.cos(az), r0 + 16, base_radius * 0.3 * math.sin(az))
        mid = (L * 0.5 * math.cos(az + 0.15), r0 * 0.75 + 4, L * 0.5 * math.sin(az + 0.15))
        end = (L * math.cos(az + 0.25), r0 * 0.45 + 0.6, L * math.sin(az + 0.25))
        limb = om.tapered_limb([p0, mid, end], [r0, r0 * 0.75, r0 * 0.45], ring=8, flat=0.8, tag='root')
        s.merge(_floor_clamp(limb))
    tips = []
    for k in range(branches):
        az = TAU * k / max(branches, 1) + R.uniform(-0.4, 0.4)
        t0 = 0.62 + 0.25 * k / max(branches - 1, 1)
        i0 = int(round(t0 * (stations - 1)))
        x0, y0, z0 = cl[min(i0, stations - 1)]
        L = branch_len * R.uniform(0.75, 1.05)
        p1 = (x0 + L * 0.5 * math.cos(az), y0 + L * 0.35, z0 + L * 0.5 * math.sin(az))
        p2 = (x0 + L * math.cos(az + 0.2), y0 + L * 0.75, z0 + L * math.sin(az + 0.2))
        s.merge(om.tapered_limb([(x0, y0 - 4, z0), p1, p2], [branch_radius, branch_radius * 0.75, branch_radius * 0.5],
                                ring=8, tag='branch'))
        tips.append(p2)
    tips.append((cl[-1][0], height, cl[-1][2]))
    s.tips = tips
    return s


def _floor_clamp(shape, floor=0.0):
    """Raise any vertex below the floor to it (a root end grazing the ground stays a closed shell)."""
    V = [list(v) for v in shape.v]
    out = Shape()
    for f, t in zip(shape.f, shape.tag):
        out.face([(v[0], max(v[1], floor), v[2]) for v in (V[i] for i in f)], t)
    return out


def canopy_tier(c, radius, height, lobes=6, droop=0.35, jag=0.22, seed=41, tag='leaf', under_tag='leaf_under'):
    """One stepped umbrella tuft centred at c: a low apex, a shoulder ring, a jagged rim of 2*lobes points (lobe tips
    at `radius`, notches at (1 - jag) x radius, tips drooping `droop` x height below the rim line), an underside ring and
    a shallow bottom apex. Upper bands tag `tag`, the rim underside and bottom `under_tag` (darker). Closed, welded."""
    R = EP.rng(seed)
    cx, cy, cz = c
    n = 2 * lobes
    ph = R.uniform(0, TAU)

    def ring(f_r, y, droop_tips=0.0, jagged=False):
        pts = []
        for k in range(n):
            th = ph + TAU * k / n + R.uniform(-0.06, 0.06)
            tip = k % 2 == 0
            rr = radius * f_r * ((1.0 if tip else 1 - jag) if jagged else 1.0) * R.uniform(0.93, 1.05)
            yy = y - (droop_tips * height if (jagged and tip) else 0.0)
            pts.append((cx + rr * math.cos(th), yy, cz + rr * math.sin(th)))
        return pts
    rings = [ring(0.45, cy + height * 0.30), ring(0.80, cy + height * 0.08), ring(1.0, cy - height * 0.05, droop, True),
             ring(0.55, cy - height * 0.22)]
    s = Shape()
    EP.loft_caps(s, rings, [tag, tag, under_tag], cap0=((cx, cy + height * 0.5, cz), tag),
                 cap1=((cx, cy - height * 0.30, cz), under_tag))
    return om.orient(s)


def faceted_canopy_cluster(centre=(0.0, 200.0, 0.0), radius=110, height=130, tiers=3, tufts=3, lobes=6, droop=0.35,
                           anchors=(), seed=51, tag='leaf', under_tag='leaf_under'):
    """Stacked canopy tiers: tier k (bottom first) is a big central tuft plus `tufts` satellite tufts round it; each
    tier smaller and higher (a stepped silhouette, never one sphere). `anchors` (e.g. gnarled_trunk(...).tips) add a
    tuft over each branch tip so branches end inside foliage. Real Prifddinas tree 36672: tiered flat umbrellas,
    painted L 10-28 (green, dark share 0.74, concave 0.24); cypress 52449: one tall column of tufts, L 18-20."""
    R = EP.rng(seed)
    s = Shape()
    cx, cy, cz = centre
    th = height / tiers
    for t in range(tiers):
        f = 1 - 0.28 * t
        y = cy + t * th * 0.78
        s.merge(canopy_tier((cx + R.uniform(-6, 6), y, cz + R.uniform(-6, 6)), radius * f, th * 1.1, lobes=lobes,
                            droop=droop, seed=seed + t * 7, tag=tag, under_tag=under_tag))
        for k in range(tufts if t < tiers - 1 else max(tufts - 1, 0)):
            az = TAU * k / max(tufts, 1) + t * 0.9 + R.uniform(-0.3, 0.3)
            d = radius * f * 0.62
            s.merge(canopy_tier((cx + d * math.cos(az), y - th * 0.18, cz + d * math.sin(az)), radius * f * 0.55,
                                th * 0.8, lobes=max(4, lobes - 1), droop=droop, seed=seed + t * 7 + k + 1, tag=tag,
                                under_tag=under_tag))
    for k, (ax, ay, az_) in enumerate(anchors):
        s.merge(canopy_tier((ax, ay + 6, az_), radius * 0.45, th * 0.75, lobes=max(4, lobes - 1), droop=droop,
                            seed=seed + 100 + k, tag=tag, under_tag=under_tag))
    return s
