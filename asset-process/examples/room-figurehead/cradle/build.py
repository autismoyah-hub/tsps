"""The hero: a mock ship's bow on two great rockers, the new figurehead under its bowsprit. It pitches slowly, as at sea,
while her lantern hangs level. Built bow-forward, then turned HEADING degrees so that the door sees her three-quarter.
States: '' (she is painted) and 'bare' (fresh from the gouge, not yet painted)."""
import math, sys
sys.path.insert(0, '..')
import numpy as np
from palette import *
from parts import lady, join, swept, arc, clean
SHIFT = 3
from osrskit.scenery import Piece
from osrskit.rig import Rig, rot, euler
from osrskit.model import Model

HEADING, R, THICK = -55, 372, 11
from osrskit.colour import hsl as _h0
DECK, DECK2 = _h0(7, 2, 56), _h0(7, 2, 50)          # scrubbed deal, two steps lighter than the floor                      # bow toward the door's left; rocker radius; half depth of a rocker
C = R + THICK                                          # the circle the rockers roll on
LAMP = (0, 258, 158)
#        along, half width, deck, keel
SEC = [(-92, 12, 190, 132), (-62, 46, 178, 90), (-16, 70, 162, 62), (48, 78, 154, 52), (112, 70, 168, 64)]
LIP = [(0, 0.0), (.50, .15), (.60, .17), (.80, .42), (.89, .45), (.96, .76), (1.0, 1.0)]   # the lapped strakes: (width, height) shares


def half(z, w, top, k):
    return [(w * a, k + (top - k) * b) for a, b in LIP]


def loop(z, w, top, k):
    h = half(z, w, top, k)
    return [(x, u, z) for x, u in h] + [(0, top + 3, z)] + [(-x, u, z) for x, u in reversed(h[1:])]


def profile(z):
    """the section at z, between the built ones"""
    zs = [s[0] for s in SEC]; w, t, k = (float(np.interp(z, zs, [s[i] for s in SEC])) for i in (1, 2, 3)); return w, t, k


def side_x(z, u):
    w, t, k = profile(z); b = (u - k) / max(1, t - k); return w * float(np.interp(b, [q[1] for q in LIP], [q[0] for q in LIP]))


def build(painted=True):
    p = Piece()
    hull_col = (TAR, OAKD, TAR2, OAKD, SEA, RED) if painted else (BARK, OAKD, OAKD, OAK, OAK, OAKL)
    trim = GOLD if painted else PALE2
    rail = OAK if painted else PALE2
    stripe = GOLDD if painted else PALED
    # ---- the hull: lapped strakes, a planked deck, the stern sawn off
    p.part('hull', 'rock')
    n = 2 * len(LIP)
    def col(band, k):
        k = k if k < len(LIP) - 1 else (len(LIP) - 1 if k in (len(LIP) - 1, len(LIP)) else n - 1 - k)
        return (DECK if k % 2 else DECK2) if k >= len(LIP) - 1 else hull_col[k]
    loops = [loop(*s) for s in SEC]
    p.solid(loops, col, bottom=BARKD, top=BARKD)
    # deck planks
    p.part('planks', 'rock')
    for x in (-44, -14, 16, 46):
        pts = [(x * min(1, profile(z)[0] / 70), profile(z)[1] + 4, z) for z in (-40, 20, 70, 108)]
        swept(p, pts, (2.5, 2), OAKD)
    # gunwale rails
    p.part('rail', 'rock')
    for s in (-1, 1):
        swept(p, [(s * (w + 1), top + 4, z) for z, w, top, k in SEC], [(6, 7)] * 5, rail)
        swept(p, [(s * (side_x(z, k + (t - k) * .76) + 2), k + (t - k) * .76, z) for z, w, t, k in SEC], [(3.5, 4)] * 5, stripe)
    p.part('coil', 'rock')                                  # a coil of line left on the deck
    for r, u in ((17, 0), (13, 5), (9, 9)):
        t = profile(40)[1]; p.rope([(-24 + r * math.sin(math.tau * i / 9), t + 7 + u, 44 + r * math.cos(math.tau * i / 9)) for i in range(10)], 4, ROPE if u != 5 else ROPE2)
    # the sawn end shows it is a mock: frame timbers on the cut face
    p.part('ribs', 'rock')
    z, w, top, k = SEC[-1]
    for s in (-1, 1):
        swept(p, [(0, k + 6, z + 3), (s * w * .46, k + (top - k) * .2, z + 3), (s * w * .76, k + (top - k) * .46, z + 3), (s * w * .9, top - 6, z + 3)], (5, 4), PALE)
    p.board((0, top - 14, z + 3), (w * 1.86, 10, 8), PALE, chamfer=2)
    p.board((0, k + 4, z + 3), (10, (top - k) - 16, 6), PALE2)
    # ---- the ship's eye, one each bow
    p.part('eye', 'rock')
    for s in (-1, 1):
        cz, cu = -14, 132
        for r, c, lift in ((17, BONE if painted else PALE, 2.0), (10, SEAD if painted else PALED, 3.6), (4.5, BLACK if painted else BARKD, 5.0)):
            ring = [(cz + r * 1.35 * math.cos(math.tau * i / 8), cu + r * math.sin(math.tau * i / 8)) for i in range(8)]
            look = np.array((s * 1.0, -.15, -.45))
            p.decal([(s * (side_x(z_, u_) + lift), u_, z_) for z_, u_ in ring], c, tuple(look), lift=.6)
    # ---- the stem post, curling over at the head
    p.part('stem', 'rock')
    path = [(0, 118, -62), (0, 122, -96), (0, 160, -108), (0, 228, -108), (0, 282, -98), (0, 312, -76), (0, 314, -50), (0, 296, -38), (0, 278, -48), (0, 284, -62)]
    swept(p, path, [(9, 12), (10, 13), (10, 13), (10, 12), (9, 11), (8, 10), (8, 9), (7, 8), (6, 6), (4, 4)],
          [OAKD, OAKD, OAKD, OAK, OAK, trim, trim, trim, trim])
    # ---- bowsprit
    p.part('sprit', 'rock')
    swept(p, [(0, 190, -30), (0, 262, -106), (0, 352, -200)], [(8, 8), (7, 7), (5, 5)], [OAK, OAKL])
    for t in (.36, .72):
        a, b = np.array((0, 262, -106)), np.array((0, 352, -200)); q = a + (b - a) * t
        p.turned(tuple(q - (b - a) / np.linalg.norm(b - a) * 4), [(0, 8.5), (8, 8.5)], trim, n=6, axis=tuple((b - a)))
    p.rope([(0, 348, -196), (0, 308, -100)], 2.2, ROPE)                    # the stay back to the stem head
    p.turned((0, 344, -192), [(0, 4), (6, 9), (12, 8), (18, 3)], trim, n=6, axis=(0, .69, -.72))
    # ---- her flowing train: from the waist down into the stem, ending in a carved curl
    p.part('train', 'rock')
    body, hem = (BONE, GOLD) if painted else (PALE, PALE2)
    def ring(c, rx, rz, tilt):
        return [(c[0] + rx * math.cos(math.tau * i / 8), c[1] + rz * math.sin(math.tau * i / 8) * math.sin(tilt), c[2] + rz * math.sin(math.tau * i / 8) * math.cos(tilt)) for i in range(8)]
    seq = [((0, 140, -119), 30, 24, .58), ((0, 116, -106), 34, 27, .75), ((0, 92, -92), 27, 20, .9), ((0, 74, -74), 17, 12, 1.1), ((0, 66, -54), 8, 6, 1.35)]
    p.solid([ring(*q) for q in reversed(seq)], lambda b, i: (hem if b == 3 else body) if i % 2 else (hem if b == 3 else (BONE2 if painted else PALE2)))
    swept(p, [(0, 68, -58), (0, 62, -34), (0, 74, -16), (0, 90, -24), (0, 84, -36)], [(7, 7), (7, 6), (6, 5), (4.5, 4), (3, 3)], hem)
    # sash
    p.part('sash', 'rock')
    p.solid([ring((0, 137, -117), 33, 27, .58), ring((0, 148, -123), 31, 24, .58)], RED if painted else PALED)
    # ---- the cradle: rockers, cross beams, chocks
    p.part('rockers', 'rock')
    for s in (-1, 1):
        pts = arc((s * 66, C, 0), R, -21, 21, 8)
        swept(p, pts, (9, THICK), [OAKD, OAK, OAK, OAKL, OAKL, OAK, OAK, OAKD])
        for end in (pts[0], pts[-1]):
            sg = 1 if end[2] > 0 else -1
            curl = [(end[0], end[1], end[2] - sg * 2), (end[0], end[1] + 12, end[2] + sg * 14), (end[0], end[1] + 28, end[2] + sg * 10), (end[0], end[1] + 28, end[2] - sg * 2), (end[0], end[1] + 19, end[2] - sg * 2)]
            swept(p, curl, [(9, 10), (8, 8), (7, 7), (6, 5), (4, 4)], [OAKD, OAK, OAKL, trim])
    for z in (-58, 68):
        p.board((0, 22, z), (160, 18, 22), OAK, chamfer=3, top=OAKL)
        k = profile(z)[2]
        p.board((0, 40, z), (38, max(8, k - 38), 18), OAKD, chamfer=2, taper=.8)
        for s in (-1, 1): p.beam((s * 56, 38, z), (s * (side_x(z, k + 34) - 6), k + 30, z), 11, 11, OAKD)
    # ---- the pennant on the stem head
    p.part('flag', 'flag')
    c1, c2 = (RED, GOLD) if painted else (ROPE, ROPE2)
    p.sheet([(0, 326, -68), (0, 364, -68), (0, 352, -30), (0, 326, -40)], c1)
    p.sheet([(0, 352, -30), (0, 346, 2), (0, 326, -40)], c2)
    p.part('staff', 'rock'); p.beam((0, 300, -70), (0, 368, -68), 6, 6, OAKL)
    # ---- the lantern off the bowsprit
    p.part('lampost', 'rock')
    swept(p, [(0, 160, 114), (0, 232, 122), (0, 262, 140), (0, 260, 158)], [(6, 6), (5, 5), (4.5, 4.5), (3.5, 3.5)], OAKD)
    p.part('lantern', 'lamp')
    top = LAMP[1]; z = LAMP[2]
    p.rope([(0, top, z), (0, top - 16, z)], 2.2, IRON)
    p.turned((0, top - 52, z), [(0, 8), (5, 17), (9, 17)], IRON, n=6)
    p.turned((0, top - 43, z), [(0, 13), (21, 15)], h_lamp, n=6)
    p.turned((0, top - 22, z), [(0, 18), (6, 15), (14, 4)], [IRONL, IRON], n=6)
    return p


from osrskit.colour import hsl as _h
h_lamp = _h(9, 7, 82)

PIVOTS = dict(rock=(0, C, 0), flag=(0, 345, -68), lamp=LAMP)


def turn_model(m):
    """every point HEADING degrees about the upright (game axes: x and back as in author space)"""
    a = rot(0, HEADING, 0); V = np.array(m.d['vertices'], float)
    A = V * [1, -1, 1]; A = A @ a.T; m.d['vertices'] = [[int(round(x + SHIFT)), int(round(-u)), int(round(z))] for x, u, z in A]; return clean(m)


Y = rot(0, HEADING, 0)
g = Rig('cradle')
S = np.array((SHIFT, 0, 0.))
g.joint('base', None, (SHIFT, 0, 0))
g.joint('rock', 'base', tuple(Y @ np.array(PIVOTS['rock'], float) + S))
g.joint('flag', 'rock', tuple(Y @ np.array(PIVOTS['flag'], float) + S))
g.joint('lamp', 'rock', tuple(Y @ np.array(PIVOTS['lamp'], float) + S))

models = {}
for name, painted in (('model', True), ('bare', False)):
    p = build(painted)
    num = g.numbers()
    for j, d in g.J.items():                             # pins stand where the joints are after turning, so turn them back first
        q = Y.T @ (np.array(d['pivot'], float) - S); p.pin('@' + j, *q)
    m = p.finish(num, quiet=True)
    paint = None if painted else {k: {4550: PALE, 6798: PALE2, 8741: PALE, 8078: PALE2, 43072: PALE2} for k in ('head', 'brows', 'body', 'arms', 'hands')}
    if painted: paint = {'body': {8741: RED}, 'arms': {8741: BONE, 8078: GOLD2}}
    her = lady(num['rock'], at=(0, 136, -116), lean=24, scale=2.0, sweep=36, paint=paint, nod=26)
    m = join(m, *her)
    print(name, 'faults', [f for f in p.faults() if 'open edges' not in f][:4], 'faces', len(m.d['faces']))
    models[name] = turn_model(m)

L, AMP, ROLL = 200, 8.5, .45                            # cycles for one pitch and back, degrees each way, share of the true roll (footprint)


def pose(t):
    s = math.sin(math.tau * t / L); th = AMP * s
    Pm = rot(th, 0, 0); M = Y @ Pm @ Y.T
    out = {'rock': euler(M), 'rock.move': tuple(Y @ np.array((0, 0, ROLL * C * math.radians(th)), float))}
    lag = 4.5 * math.sin(math.tau * t / L - 1.3)
    out['lamp'] = euler(M.T @ Y @ rot(lag, 0, 0) @ Y.T)           # the lantern stays near level and swings behind the bow
    out['flag'] = (0, 9 * math.sin(math.tau * 3 * t / L), 0)
    return out


g.sampled('idle', pose, L, 4)
for name, m in models.items():
    g.soften(m, rounds=0)
    m.save(name + '.bin')
g.write('clips', weighted=True, smooth=True)
