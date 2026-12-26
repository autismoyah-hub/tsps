"""The yeti hide, as one function so that the blockouts and the finished piece share it."""
import math
from palette import *


def tube(p, rows, col, n=6, bottom=True, top=True, turn=0.):
    """Rows from the foot: (x, up, back, half width, half depth)."""
    L = [[(x + rx * math.cos(turn + math.tau * k / n), y, z + rz * math.sin(turn + math.tau * k / n)) for k in range(n)] for x, y, z, rx, rz in rows]
    return p.solid(L, col, bottom=bottom, top=top)


def tuft(p, a, b, w, col):
    """A lock of long hair: a four-face spike, its root buried in the hide."""
    ax, ay, az = a; dx, dy, dz = (b[0] - ax, b[1] - ay, b[2] - az); L = math.sqrt(dx * dx + dy * dy + dz * dz)
    ux, uz = -dz, dx; u = math.hypot(ux, uz) or 1; ux, uz = ux / u * w / 2, uz / u * w / 2
    vx, vy, vz = (dy * uz - 0 * dz, dz * ux - dx * uz, dx * 0 - dy * ux); v = math.sqrt(vx * vx + vy * vy + vz * vz) or 1; vx, vy, vz = vx / v * w / 3, vy / v * w / 3, vz / v * w / 3
    p.apart = True
    i = [p.v(ax + ux, ay, az + uz), p.v(ax - ux, ay, az - uz), p.v(ax + vx, ay + vy, az + vz), p.v(*b)]
    p.apart = False
    for f in ((0, 1, 3), (1, 2, 3), (2, 0, 3), (0, 2, 1)): p.tri(i[f[0]], i[f[1]], i[f[2]], col)


def hand(p, x, y, z, s):
    """A limp bare paw hanging under a cuff."""
    tube(p, [(x, y - 24, z - 2, 12, 6), (x, y, z, 9, 8)], SKIN, n=5)
    for k, d in enumerate((-6, 6)):
        p.beam((x + d, y - 22, z - 3), (x + d * 1.6 + s, y - 42, z - 7), 8, 7, SKIN2 if k else SKIN, taper=.5)


def hide(p, y0=0., z0=0.):
    """The empty suit, hanging from its shoulders (shoulder top at 222)."""
    Y = lambda y: y + y0
    p.part('body')                                                       # hips to shoulders, flat and sagging: nobody is in it
    tube(p, [(3, Y(100), z0, 36, 15), (0, Y(132), z0, 29, 13), (-1, Y(176), z0, 45, 19), (0, Y(212), z0, 60, 20), (0, Y(227), z0, 32, 13)],
         [HIDE2, HIDE, HIDE, HIDE], n=8, top=LINING)
    for s in (-1, 1):
        p.part('leg%d' % s)                                              # flat, wide at the cuff, one hanging a little askew
        sk = 6 if s > 0 else 0
        tube(p, [(s * 28 + sk, Y(30), z0 - 2, 24, 12), (s * 21 + sk * .7, Y(56), z0, 15, 9), (s * 18, Y(108), z0, 21, 13)], [HIDE2, HIDE], bottom=LINING)
        for k in range(3):
            a = math.tau * (k + .75) / 3; c, d = math.cos(a), math.sin(a)
            tuft(p, (s * 28 + sk + c * 18, Y(38), z0 - 2 + d * 9), (s * 29 + sk + c * 30, Y(12), z0 - 2 + d * 15), 17, HIDE2 if k % 2 else HIDE)
        p.part('arm%d' % s)
        wx, wy = s * 72 + (6 if s > 0 else 0), Y(116)
        tube(p, [(wx, wy, z0 - 3, 18, 14), (s * 69, Y(166), z0, 12, 11), (s * 48, Y(212), z0, 18, 15)], [HIDE2, HIDE], bottom=LINING)
        for k in range(2):
            a = math.tau * k / 2 + (0 if s > 0 else math.pi) - .5; c, d = math.cos(a), math.sin(a)
            tuft(p, (wx + c * 14, wy + 8, z0 - 3 + d * 11), (wx + c * 24, wy - 14, z0 - 3 + d * 18), 14, HIDE2)
        hand(p, wx, wy + 1, z0 - 3, s * 2)
    p.part('ruff')                                                       # the collar of long hair round the empty neck
    for k in range(7):
        a = math.tau * k / 7 - math.pi / 2; c, d = math.cos(a), math.sin(a)
        tuft(p, (c * 24, Y(229), z0 + d * 11), (c * 52, Y(198 if d < -.5 else 208), z0 + d * 30 - 4), 27, HIDE if k % 2 else HIDE2)
    p.part('neck'); p.turned((0, Y(224), z0), [(0, 25), (10, 21), (6, 15)], [HIDE, LINING], n=6)
    p.part('slit')                                                       # the front left unlaced, down to the belly: this is what says it is put on
    p.solid([[(-3, Y(128), z0 - 14), (3, Y(128), z0 - 14), (2, Y(128), z0 - 8), (-2, Y(128), z0 - 8)],
             [(-9, Y(172), z0 - 21), (9, Y(172), z0 - 21), (6, Y(172), z0 - 12), (-6, Y(172), z0 - 12)],
             [(-18, Y(214), z0 - 21), (18, Y(214), z0 - 21), (11, Y(214), z0 - 14), (-11, Y(214), z0 - 14)]], [LINING])
    for s in (-1, 1):                                                    # the loose flaps, folded back
        p.beam((s * 3, Y(128), z0 - 16), (s * 20, Y(212), z0 - 23), 7, 5, HIDE2, taper=1.6)
    for y, w, z in ((138, 9, -20), (164, 13, -24)):                      # the lace, still crossed low down, hanging loose above
        for s in (-1, 1): p.beam((-s * w, Y(y - 8), z0 + z), (s * (w + 2), Y(y + 10), z0 + z - 1), 3, 3, LACE)


def frame(p, w=96, top=234):
    p.part('frame')
    for s in (-1, 1):
        p.beam((s * w, 0, 8), (s * w, top + 8, 8), 13, 13, WOOD2, level=True)
        p.board((s * w, 0, 8), (18, 10, 76), WOOD3)
    p.beam((-w - 12, top, 8), (w + 12, top, 8), 12, 12, WOOD)
