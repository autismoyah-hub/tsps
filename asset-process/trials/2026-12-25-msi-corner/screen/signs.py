"""The sign at the end of Snig's health bar: a slot with what he
is about to do to you: the hook, the lead, the trap over your head, the net. At half health the frame cracks red and stays so.
Pixels from the middle of the picture; x right, y down."""
import math
from osrskit.drawn import Plate
from osrskit.colour import hsl as h

tau = math.tau
BLACK = h(0, 0, 5); DARK = h(30, 2, 14); DARK2 = h(30, 2, 20)
WICK = [h(7, 4, 30), h(8, 4, 44), h(9, 4, 58)]
IRON = [h(40, 1, 62), h(40, 1, 88)]; RUST = h(5, 4, 40)
EEL, EELB = h(10, 4, 48), h(9, 4, 78)
NET = h(9, 3, 76)
S = 52


def rim(p, broken):
    """A plain square slot, as the client draws one; at half health its frame goes red and cracks."""
    def box(r, c, z): p.face([(-r, -r), (r, -r), (r, r), (-r, r)], c, z=z)
    box(21, BLACK, 0); box(19.5, h(3, 6, 34) if broken else h(5, 2, 34), 1); box(17, h(6, 2, 16), 2)
    if broken:
        for a, b, c in (((17, -19), (9, -11), (13, -4)), ((-19, 15), (-11, 11), (-12, 18))): seg(p, a, b, 2, h(3, 6, 34), 6); seg(p, b, c, 1.6, h(3, 6, 34), 6)


def poly(p, pts, col, z, edge=1.4): p.block(pts, col, edge=edge, up=3, z=z, tip=1)


def seg(p, a, b, w, col, z):
    dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy) or 1; nx, ny = -dy / L * w / 2, dx / L * w / 2
    p.face([(a[0] + nx, a[1] + ny), (b[0] + nx, b[1] + ny), (b[0] - nx, b[1] - ny), (a[0] - nx, a[1] - ny)], col, z=z)


def eel(p):
    pts = [(9 * math.cos(t) * (1 - t / 14), 8 * math.sin(t) * (1 - t / 14)) for t in [i * .55 for i in range(13)]]
    for i, (a, b) in enumerate(zip(pts, pts[1:])): seg(p, a, b, 5.4 - i * .34, EEL, 8 + i * .1)
    p.disc(pts[0][0], pts[0][1], 3.6, EEL, z=10, n=8); p.disc(pts[0][0] + 1, pts[0][1] - 1, 1.1, EELB, z=11, n=6)


def hook(p):
    pts = [(3, -13), (3, 2), (2, 7), (-2, 9), (-6, 7), (-8, 2)]
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        seg(p, a, b, 6, BLACK, 7)
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        seg(p, a, b, 3.4, IRON[i % 2], 9)
    poly(p, [(-9, 3), (-8, -5), (-4, 2)], IRON[1], 10); p.disc(3, -13, 3.4, RUST, z=10, n=8)


def lead(p):
    seg(p, (-9, -12), (-2, -5), 2, NET, 7)
    p.disc(2, 3, 10, BLACK, z=7, n=14); poly(p, [(-6, -10), (7, -3), (-4, 3)], IRON[0], 8)
    p.dome(2, 3, 8.5, [h(40, 1, 40), h(40, 1, 56), h(40, 1, 74)], .8, z=9, n=14, rings=4)


def trap(p):                                                          # his wicker trap on its side: open withies, a wide mouth with the funnel in it, a tied tail
    ca, sa = math.cos(-.5), math.sin(-.5)
    R = lambda x, y: (x * ca - y * sa, x * sa + y * ca)               # mouth down and to the left, tail up
    H = lambda x: 11 - (x + 11) * .2 if x < 1 else (8.6 - (x - 1) * .55 if x < 14 else 1.6)     # half the height at x
    xs = (-11, -5, 1, 8, 15)
    for f in (-1, -.36, .36, 1):                                      # the long withies
        for a, b in zip(xs, xs[1:]):
            seg(p, R(a, H(a) * f), R(b, H(b) * f), 3.4, BLACK, 7); seg(p, R(a, H(a) * f), R(b, H(b) * f), 1.8, WICK[2], 10)
    for x in (-4, 3, 9):                                              # hoops round them
        h_ = H(x); pts = [R(x - 1.6 * math.cos(t), h_ * math.sin(t)) for t in [-math.pi / 2 + math.pi * i / 6 for i in range(7)]]
        for a, b in zip(pts, pts[1:]): seg(p, a, b, 2.2, WICK[1], 11)
    ring = [R(-11 + 4.4 * math.cos(tau * k / 16), 11.6 * math.sin(tau * k / 16)) for k in range(17)]
    for a, b in zip(ring, ring[1:]): seg(p, a, b, 4.4, BLACK, 12)
    for k in range(6): seg(p, ring[int(k * 16 / 6) + 1], R(-4.5, 0), 1.2, WICK[0], 13)          # the funnel going in
    for a, b in zip(ring, ring[1:]): seg(p, a, b, 2.6, WICK[2], 14)
    seg(p, R(15, 0), R(19, -3), 1.6, RUST, 15); seg(p, R(15, 0), R(19, 2), 1.6, RUST, 15); p.disc(*R(15, 0), 2.4, RUST, z=16, n=8)


def net(p):
    for o in (-10, -3.5, 3.5, 10):
        w = math.sqrt(max(0, 15 * 15 - o * o))
        seg(p, (o - 3, -w), (o + 3, w), 1.7, NET, 8); seg(p, (-w, o + 3), (w, o - 3), 1.7, NET, 9)
    for k in range(8):
        a = tau * (k + .5) / 8; p.disc(14 * math.cos(a), 14 * math.sin(a), 2.2, IRON[0], z=11, n=6)


GLYPH = {'eel': eel, 'hook': hook, 'lead': lead, 'trap': trap, 'net': net, 'none': lambda p: None}
NAMES = [f'{g}{b}' for g in GLYPH for b in ('', '_split')]


def make():
    for g, f in GLYPH.items():
        for b in ('', '_split'):
            p = Plate(); rim(p, bool(b)); f(p); p.save(f'{g}{b}.bin')
