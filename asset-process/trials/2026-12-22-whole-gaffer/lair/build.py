"""The Mother Furnace. The Gaffer built it in his own shape, and it has burned on his breath since: a great mouth with a fire in it that has his face,
two arms of hewn stone round the floor that end in fists, two bellows behind it for his hump, and on the floor the outline of his bulb with its pipe
running out of the door. `python osrs.py run build.py` writes pieces/ and ensemble.json."""
import math, random, re, shutil, sys, pathlib
import numpy as np
from osrskit.lair import Lair, at, Big, Flow
from osrskit.colour import hsl as h
from osrskit.rig import Rig
from osrskit.effects import curve
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import land

sin, cos, tau, rad, T = math.sin, math.cos, math.tau, math.radians, 128
shutil.rmtree('pieces', ignore_errors=True)
L = Lair(land.ROOM, land.ground, light=(20, 40)); R = random.Random(9)

# ---------------------------------------------------------------- paints: a cold floor, warm dark stone, brass (his), molten glass, coloured ware
FLOOR = [h(8, 1, 35), h(8, 1, 32), h(8, 1, 29), h(8, 1, 26), h(8, 1, 23)]
JOINT, FIG, FIG2 = h(8, 1, 13), h(8, 2, 15), h(7, 4, 26)
STONE = [h(6, 2, 11), h(6, 2, 14), h(7, 2, 19), h(6, 2, 8)]
# the two arms and the dome stand out from the wall: lighter and warmer
HEWN = [h(5, 2, 26), h(5, 2, 32), h(5, 2, 20), h(5, 2, 14)]
ROCK = [h(40, 1, 4), h(40, 1, 6), h(41, 1, 8)]
SNOW = [h(36, 1, 28), h(36, 1, 20), h(36, 2, 14)]
BRASSD, BRASS, BRASS2 = h(6, 4, 24), h(7, 5, 36), h(8, 5, 52)
LAVA = [h(2, 7, 22), h(2, 7, 30), h(3, 7, 40), h(5, 7, 50), h(6, 7, 60), h(9, 7, 72)]
COLD = [h(2, 2, 10), h(3, 2, 14), h(4, 1, 18), h(5, 1, 22)]
FLAME = [h(1, 7, 28), h(2, 7, 36), h(3, 7, 44), h(5, 7, 50), h(7, 7, 56), h(9, 7, 68)]
DARK = h(1, 4, 6)
GLASS = [h(32, 5, 48), h(32, 4, 68), h(20, 4, 44), h(20, 4, 62), h(8, 6, 46), h(9, 6, 64), h(52, 3, 44), h(52, 3, 60)]
OX, OXD = h(1, 4, 24), h(1, 4, 16)
WOOD, WOOD2 = h(5, 3, 20), h(5, 3, 28)


def P(deg, r, up=0): return at(deg, r, up)                      # compass angle, tiles
def XZ(x, z, up=0): return (x * T, up, z * T)


# ================================================================ the floor: courses of great slabs, darker outward; on it the outline of his bulb
COURSES = [(0, 2.1, 1), (2.1, 4.1, 6), (4.1, 6.0, 10), (6.0, 7.9, 14), (7.9, 9.7, 18)]


def inpoly(x, z, P):
    c = False
    for i in range(len(P)):
        (a, b), (e, f) = P[i], P[i - 1]
        if (b > z) != (f > z) and x < (e - a) * (z - b) / (f - b) + a: c = not c
    return c


def floor_mesh(p):
    """the floor as one welded sheet: the courses of great slabs, and the figure let INTO it (nothing lies on anything, so nothing fights)"""
    from scipy.spatial import Delaunay
    pts = []
    def run(a, b, step=.3):
        n = max(1, int(math.dist(a, b) / step))
        pts.extend((a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n))
    joints = []
    off = [R.uniform(0, 360) for _ in COURSES]
    W = .035                                                               # half a joint, tiles
    for i, (r0, r1, n) in enumerate(COURSES):
        m = int(r1 * 16)
        for k in range(m):
            a = tau * k / m
            for rr in (r1 - W, r1 + W): pts.append((rr * sin(a), rr * cos(a)))
        if n > 1:
            for k in range(n):
                a = rad(off[i] + 360 * k / n); sx, sz = cos(a) * W, -sin(a) * W
                for sg in (1, -1): run((r0 * sin(a) + sg * sx, r0 * cos(a) + sg * sz), (r1 * sin(a) + sg * sx, r1 * cos(a) + sg * sz), .3)
    O, I = bulb_outline(n=0), bulb_outline(scale=.80)
    lines = [(O, True), (bulb_outline(scale=.95), True), (bulb_outline(scale=.85), True), (I, True),
             ([(-.75, -5.8), (-.75, -9.6)], False), ([(.75, -5.8), (.75, -9.6)], False), ([(-.45, -5.8), (-.45, -9.6)], False), ([(.45, -5.8), (.45, -9.6)], False)]
    keep = []
    for P, closed in lines:
        for a, b in zip(P, P[1:] + P[:1] if closed else P[1:]): run(a, b, .28)
    for _ in range(420):
        r = 9.6 * math.sqrt(R.random()); a = R.uniform(0, tau); pts.append((r * sin(a), r * cos(a)))
    U = []
    for q in pts:
        if math.hypot(*q) <= 9.72 and all((q[0] - u[0]) ** 2 + (q[1] - u[1]) ** 2 > .0036 for u in U[-300:]): U.append(q)
    U = np.array(U); tri = Delaunay(U).simplices
    shade = {}
    O95, O85 = bulb_outline(scale=.95), bulb_outline(scale=.85)
    p.part('floor', priority=1)
    V = [p.v(round(x * T), 3, round(z * T), new=True) for x, z in U]
    for t in tri:
        c = U[t].mean(0); x, z = c; r = math.hypot(x, z)
        if r > 9.72: continue
        i = next((i for i, (r0, r1, n) in enumerate(COURSES) if r <= r1), 4)
        r0, r1, n = COURSES[i]
        k = int(((math.degrees(math.atan2(x, z)) - off[i]) % 360) // (360 / n)) if n > 1 else 0
        if (i, k) not in shade: shade[i, k] = FLOOR[min(4, i + (1 if R.random() < .18 else 0))]
        col = shade[i, k]
        joint = any(abs(r - c_[1]) < W for c_ in COURSES[:4])
        if n > 1 and not joint:
            step = 360 / n; d = ((math.degrees(math.atan2(x, z)) - off[i]) % step); d = min(d, step - d)
            joint = r * sin(rad(d)) < W
        if joint: col = JOINT
        band = inpoly(x, z, O) and not inpoly(x, z, I)
        pipe = -9.6 < z < -5.7 and abs(x) < .75 and not inpoly(x, z, I)
        if band or pipe:
            edge = (band and (inpoly(x, z, O95) != True or inpoly(x, z, O85) != True)) if not pipe else abs(x) > .45
            col = FIG2 if edge else FIG
        a, b, d = V[t[0]], V[t[1]], V[t[2]]
        A, B, D = (np.array(p.P[j], float) for j in (a, b, d))
        if np.cross(B - A, D - A)[1] < 0: b, d = d, b
        p.tri(a, b, d, col)
    p.__dict__.setdefault('_up', set()).update(range(len(p.F)))


# the figure: the outline of the blown bulb (onion: wide above, narrowing to a neck at the south), and the pipe that runs out of it to the door
def bulb_outline(n=0, scale=1.0):
    prof = [(-6.2, .55), (-5.2, 1.0), (-3.6, 3.1), (-1.4, 5.3), (1.0, 5.9), (3.2, 5.3), (4.9, 3.7), (6.0, 1.9), (6.5, .0)]         # (north, half width) tiles
    right = [(w, z) for z, w in prof]
    return [(x * scale, z * scale) for x, z in right] + [(-x * scale, z * scale) for x, z in right[-2::-1]]


def line(p, pts, wide, col, y, closed=False, prio=2):
    p.part('figure', priority=prio)
    n = len(pts)
    for i in range(n if closed else n - 1):
        (x0, z0), (x1, z1) = pts[i], pts[(i + 1) % n]
        dx, dz = x1 - x0, z1 - z0; d = math.hypot(dx, dz) or 1; ux, uz = -dz / d * wide / 2, dx / d * wide / 2
        ex, ez = dx / d * wide * .3, dz / d * wide * .3
        p.pane([XZ(x0 - ex + ux, z0 - ez + uz, y), XZ(x1 + ex + ux, z1 + ez + uz, y), XZ(x1 + ex - ux, z1 + ez - uz, y), XZ(x0 - ex - ux, z0 - ez - uz, y)], col, look=(0, 1, 0))


def figure(p):
    O, I = bulb_outline(), bulb_outline(scale=.80)
    p.part('figure', priority=2)
    n = len(O)
    for i in range(n):
        j = (i + 1) % n
        p.pane([XZ(*O[i], 5), XZ(*O[j], 5), XZ(*I[j], 5), XZ(*I[i], 5)], FIG, look=(0, 1, 0))
    line(p, bulb_outline(scale=.99), .16, FIG2, 6, prio=3)
    line(p, bulb_outline(scale=.81), .14, FIG2, 6, prio=3)
    p.part('figure', priority=2)
    for z in range(5):
        z0, z1 = -5.4 - z * .84, -5.4 - (z + 1) * .84
        p.pane([XZ(-.7, z0, 5), XZ(.7, z0, 5), XZ(.7, z1, 5), XZ(-.7, z1, 5)], FIG, look=(0, 1, 0))
    for dx in (-.72, .72): line(p, [(dx, -5.9), (dx, -9.6)], .14, FIG2, 6, prio=3)


# ================================================================ broken glass, thicker toward the rim
def litter(p):
    p.part('litter', priority=3)
    for n, r0, r1 in ((30, 6.0, 7.9), (260, 7.9, 9.55)):
        for _ in range(n):
            a = R.uniform(0, 360); r = R.uniform(r0, r1); x, z = r * sin(rad(a)), r * cos(rad(a))
            col = R.choice([h(7, 4, 30), h(9, 4, 40), h(24, 3, 20), h(25, 3, 28), h(6, 2, 20), h(6, 2, 20), h(6, 2, 20)])
            t = R.uniform(0, tau); s = R.uniform(.05, .14)
            q = [(x + s * 1.5 * sin(t), z + s * 1.5 * cos(t)), (x + s * sin(t + 2.3), z + s * cos(t + 2.3)), (x + s * .7 * sin(t + 4), z + s * .7 * cos(t + 4))]
            tip = R.uniform(4, 16)
            p.pane([XZ(q[0][0], q[0][1], tip), XZ(q[1][0], q[1][1], 3), XZ(q[2][0], q[2][1], 3)], col, look=(0, 1, 0))


# ================================================================ the channel of molten glass round the floor, with a kerb each side
CH0, CH1 = 10.0, 10.78
def kerb(p):
    for r0, r1, high in ((9.62, 9.98, 26), (10.98, 11.36, 36)):
        n = 84
        for k in range(n):
            a0, a1 = 360 * k / n, 360 * (k + 1) / n
            if 172.5 < (a0 + a1) / 2 < 187.5: continue
            p.part('kerb')
            p.plate([P(a0, r0, 2), P(a0, r1, 2), P(a1, r1, 2), P(a1, r0, 2)], high + R.uniform(-6, 6), R.choice(STONE[:3]), joint=1, edge=4, rnd=R, chip=.1)


def channel(p, paints):
    p.part('lava', priority=1)
    n = 72
    bands = [(0, .12, 1), (.12, .26, 2), (.26, .4, 3), (.4, .6, 4), (.6, .74, 3), (.74, .88, 2), (.88, 1, 1)]
    for k in range(n):
        a0, a1 = 360 * k / n, 360 * (k + 1) / n
        if 173 < (a0 + a1) / 2 < 187: continue
        north = cos(rad((a0 + a1) / 2))                                    # hotter toward the furnace that feeds it
        for f0, f1, c in bands:
            c2 = max(0, min(5, c + (1 if north > .6 else -1 if north < -.6 else 0) + (1 if R.random() < .1 and c == 4 else 0)))
            r0, r1 = CH0 + (CH1 - CH0) * f0, CH0 + (CH1 - CH0) * f1
            p.pane([P(a0, r0, 4), P(a0, r1, 4), P(a1, r1, 4), P(a1, r0, 4)], paints[min(c2, len(paints) - 1)], look=(0, 1, 0))


def bridge(p):
    p.part('bridge')
    for i in range(5):
        z0, z1 = -11.55 + i * .42, -11.55 + i * .42 + .4
        p.plate([XZ(-1.35, z0, 30), XZ(-1.35, z1, 30), XZ(1.35, z1, 30), XZ(1.35, z0, 30)], 12, STONE[1 + i % 2], joint=1.5, edge=4, rnd=R)
    for sx in (-1.5, 1.5):
        p.stone(XZ(sx, -11.7, 46), XZ(sx, -9.55, 46), 34, 36, cols=(STONE[2], STONE[1], STONE[0], STONE[3]), rnd=R, rough=3)
        for z in (-11.7, -9.5):
            p.turned(XZ(sx, z, 0), [(0, 30), (96, 25), (104, 33), (118, 16)], [STONE[0], BRASS, BRASS2], n=6)


# ================================================================ the wall: upright stones, a brass band, niches of blown ware
def upright(p, a, r0, r1, high, wide, col, lean=8):
    """one standing stone at compass angle a, its faces from radius r0 to r1, `wide` degrees"""
    q0 = [P(a - wide / 2, r0, 0), P(a + wide / 2, r0, 0), P(a + wide / 2, r1, 0), P(a - wide / 2, r1, 0)]
    q1 = [P(a - wide / 2 * .92, r0 + lean / T, high), P(a + wide / 2 * .92, r0 + lean / T, high + R.uniform(-10, 10)), P(a + wide / 2 * .92, r1, high), P(a - wide / 2 * .92, r1, high)]
    p.solid([q0, q1], col, bottom=False, top=STONE[2])


NICHES = (132, 152, 208, 228)


def wall(p):
    a, k = 36.0, 0
    while a < 324:
        w = R.uniform(2.6, 4.4)
        am = a + w / 2; a += w; k += 1
        if 170 < am < 190 or am < 120 or am > 240: continue
        niche = any(abs(am - n) < 3.6 for n in NICHES)
        if niche:
            p.part('wall'); upright(p, am, 11.38, 12.25, 92, w - .3, R.choice(STONE[:3]))
            continue
        p.part('wall'); upright(p, am, 11.36, 12.25, 118, w - .25, R.choice(STONE[:3]))
        p.part('wall'); high = R.uniform(176, 236)
        p.solid([[P(am - w * .44, 11.46, 120), P(am + w * .44, 11.46, 120), P(am + w * .44, 12.2, 120), P(am - w * .44, 12.2, 120)],
                 [P(am - w * .4, 11.54, high), P(am + w * .4, 11.54, high + R.uniform(-14, 14)), P(am + w * .4, 12.2, high), P(am - w * .4, 12.2, high)]], R.choice(STONE[:3]), bottom=False, top=SNOW[2] if high > 232 else STONE[2])
        carve(p, am, 11.44, 178, w * .5)
        p.part('wall'); p.stone(P(am - w * .46, 11.34, 120), P(am + w * .46, 11.34, 120), 34, 30, cols=(STONE[2], STONE[1], STONE[0]), rnd=R, rough=2)
        if R.random() < .22:
            p.part('wall'); p.stone(P(am - 1.6, 11.9, high), P(am + 1.6, 11.9, high + R.uniform(-8, 20)), 90, 60, cols=(SNOW[2], STONE[1], STONE[0]), rnd=R, rough=8)


def carve(p, a, r, y, wide):
    """a small bulb in raised stone: his sign, on the wall all round"""
    p.part('carve')
    k = lambda da, dy, out: P(a + da * wide / 3.0, r - out / T, y + dy)
    ring = [(0, -34), (-.5, -22), (-.95, 4), (-.75, 28), (0, 40), (.75, 28), (.95, 4), (.5, -22)]
    outer = [k(da, dy, 0) for da, dy in ring]; inner = [k(da * .62, dy * .62 + 3, 12) for da, dy in ring]
    look = tuple(-np.array(P(a, 1)) / T)
    for i in range(8):
        j = (i + 1) % 8
        p.pane([outer[i], outer[j], inner[j], inner[i]], STONE[2] if i in (3, 4, 2) else STONE[1], look=look)
    p.pane(inner, HEWN[2], look=look)

    for k in range(28):                                                     # the brass band, broken in places
        a0, a1 = 120 + 120 * k / 28, 120 + 120 * (k + 1) / 28 - .5
        if 168 < a0 < 188 or R.random() < .12 or any(abs((a0 + a1) / 2 - n) < 5 for n in NICHES): continue
        p.part('band'); p.plate([P(a0, 11.33, 132), P(a1, 11.33, 132), P(a1, 11.34, 158), P(a0, 11.34, 158)], 10, BRASSD if k % 3 else BRASS, out=np.array(P(a0, -1)), edge=3)
    for i, n in enumerate(NICHES):                                          # a niche: two jambs, a lintel, a bulb on a foot
        for s in (-4.1, 4.1):
            p.part('jamb'); upright(p, n + s, 11.3, 12.2, 300, 2.6, STONE[2])
        p.part('lintel')
        p.stone(P(n - 5.6, 11.6, 300), P(n + 5.6, 11.6, 300), 96, 56, cols=(STONE[2], STONE[1], STONE[0]), rnd=R, rough=3)
        p.part('backing'); upright(p, n, 11.9, 12.25, 290, 6.4, STONE[3], lean=0)
        ware(p, P(n, 11.55, 92), i)


def ware(p, where, i, s=1.0):
    """a piece of blown glass on a foot, in one of four colours: bulb, long-necked flask or drop"""
    c1, c2 = GLASS[2 * (i % 4)], GLASS[2 * (i % 4) + 1]
    x, y, z = where
    p.part('ware')
    prof = [[(0, 20), (8, 9), (22, 34), (48, 46), (76, 34), (92, 12), (112, 16)], [(0, 18), (10, 34), (40, 38), (66, 18), (96, 10), (132, 10), (146, 18)],
            [(0, 26), (12, 40), (34, 36), (64, 22), (96, 9), (124, 2)]][i % 3]
    p.turned((x, y, z), [(a * s, b * s) for a, b in prof], [c1, c1, c2, c2, c1, c2], n=8)


def racks(p):
    """glass-blowers' racks by the wall: a beam on two posts, ware hung and stood on it"""
    for a in (124, 143, 217, 236):
        r = 11.85
        hh = 200
        p.part('post')
        for s in (-4.5, 4.5): p.stone(P(a + s, r, 0), P(a + s, r, hh), 26, 26, up=(1, 0, 0), cols=(WOOD2, WOOD, WOOD))
        p.part('beam'); p.stone(P(a - 6, r, hh - 12), P(a + 6, r, hh - 12), 24, 20, cols=(WOOD2, WOOD))
        for j, s in enumerate((-2.6, .2, 2.8)): ware(p, P(a + s, r, hh + 10), int(a) + j, .8)


# ================================================================ the arms of the furnace: hewn stone, from its shoulders round to two fists on the floor's edge
CRAG = [h(5, 2, 12), h(5, 2, 21), h(5, 2, 31)]          # under, side, top: three tones by form, as on him


def crag(p, path, seed, n=8, rough=.22):
    """one mass of rock: rings along path [(point, radius)], every corner knocked in or out, each face painted by where it looks. Returns its faces"""
    rnd = random.Random(seed); Q = [np.array(q, float) for q, r in path]; rings = []
    for i, (q, r) in enumerate(path):
        d = Q[min(i + 1, len(Q) - 1)] - Q[max(i - 1, 0)]; d /= np.linalg.norm(d)
        u = np.array((0, 1., 0)) - d * d[1]; u /= np.linalg.norm(u); v = np.cross(d, u)
        ring = []
        for j in range(n):
            t = tau * (j + .5 * (i % 2)) / n + rnd.uniform(-.16, .16); k = r * (1 + rnd.uniform(-rough, rough))
            ring.append(Q[i] + (u * cos(t) + v * sin(t)) * k + d * rnd.uniform(-r * .16, r * .16))
        rings.append(ring)
    k0 = len(p.F)
    R_ = p.solid(rings, CRAG[1], bottom=CRAG[1], top=CRAG[1])
    p._look(k0, None, np.mean([np.mean(r, 0) for r in rings], 0)) if False else None
    for i in range(k0, len(p.F)):
        f = p.F[i]; a_, b_, c_ = (np.array(p.P[j], float) for j in f); m = np.cross(b_ - a_, c_ - a_); mid = (a_ + b_ + c_) / 3
        near = min(range(len(Q) - 1), key=lambda k: np.linalg.norm(mid - (Q[k] + Q[k + 1]) / 2))
        axis = (Q[near] + Q[near + 1]) / 2
        if m @ (mid - axis) < 0: p.F[i] = (f[0], f[2], f[1]); m = -m
        up_ = m[1] / (np.linalg.norm(m) or 1)
        p.C[i] = CRAG[2] if up_ > .42 else CRAG[0] if up_ < -.12 else CRAG[1]
    p.__dict__.setdefault('_up', set()).update(range(k0, len(p.F)))


def arms(p):
    for q in (1, -1):
        # the upper arm: a mountain of a shoulder thickening to the elbow
        p.part('arm'); crag(p, [(P(q * 17, 14.2, 101), 140), (P(q * 29, 13.1, 159), 182), (P(q * 43, 12.9, 195), 140), (P(q * 55, 13.0, 212), 210), (P(q * 61, 13.0, 206), 140)], 11 + q)
        # the forearm comes out of the elbow and is heaviest at the wrist
        p.part('fore'); crag(p, [(P(q * 57, 12.9, 202), 110), (P(q * 68, 12.7, 176), 147), (P(q * 82, 12.2, 140), 208), (P(q * 93, 11.9, 116), 182), (P(q * 97, 11.85, 107), 108)], 23 + q)
        # the fist, over the edge of the channel
        p.part('fist'); crag(p, [(P(q * 94, 11.9, 101), 117), (P(q * 101, 11.8, 93), 199), (P(q * 111, 11.85, 75), 182), (P(q * 115, 11.95, 54), 102)], 37 + q, n=8, rough=.14)
        for j, a_ in enumerate((100.5, 108.0, 115.0)):
            p.part('finger'); crag(p, [(P(q * a_, 11.75, 170 - 20 * j), 80 - 8 * j), (P(q * (a_ + .6), 11.18, 138 - 16 * j), 86 - 8 * j), (P(q * (a_ + 1), 10.98, 34), 50 - 5 * j)], 41 + j + q, n=6, rough=.16)
        # fire in the fissures of the rock, the colour of his own
        for pts_, w_ in (([(q * 24, 12.55, 295), (q * 31, 12.2, 325), (q * 36, 12.35, 287), (q * 45, 12.15, 305)], 26),
                         ([(q * 50, 12.0, 344), (q * 56, 11.85, 385), (q * 60, 12.0, 339)], 24),
                         ([(q * 66, 11.95, 305), (q * 74, 11.5, 321), (q * 79, 11.55, 271), (q * 87, 11.25, 261), (q * 91, 11.3, 215)], 30),
                         ([(q * 98, 11.0, 248), (q * 103, 11.05, 279), (q * 107, 11.0, 221), (q * 111, 11.2, 189)], 22)):
            fissure(p, [P(*x) for x in pts_], w_)
        p.part('plinth')
        for a0_ in range(30, 90, 20):
            crag(p, [(P(q * (a0_ + 1), 12.6, 33), 140), (P(q * (a0_ + 10), 12.5, 54), 177), (P(q * (a0_ + 19), 12.6, 33), 140)], 53 + a0_ + q, n=6, rough=.18)


def fissure(p, pts, wide):
    """a burning split laid onto the rock: each corner is first drawn to the rock's own surface (the nearest face it can see from outside and above)"""
    faces = [i for i, part in enumerate(p.part_of) if part in ('arm', 'fore', 'fist') and p.C[i] in CRAG]
    A = np.array([[p.P[j] for j in p.F[i]] for i in faces], float)
    middle = np.array((0, 0, 0.))
    def onto(q):
        """along the line from a point high over the middle of the floor toward q: the first face hit"""
        eye = np.array((0., 1500., 0.)); d = np.array(q, float) - eye; d /= np.linalg.norm(d)
        e1 = A[:, 1] - A[:, 0]; e2 = A[:, 2] - A[:, 0]; pv = np.cross(d, e2); det = np.einsum('ij,ij->i', e1, pv); det = np.where(np.abs(det) < 1e-9, 1e-9, det)
        tv = eye - A[:, 0]; u = np.einsum('ij,ij->i', tv, pv) / det; qv = np.cross(tv, e1); v = (qv @ d) / det; t = np.einsum('ij,ij->i', e2, qv) / det
        hit = (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0)
        return None if not hit.any() else eye + d * (t[hit].min() - 7)
    path = []
    for a_, b_ in zip(pts, pts[1:]):
        for k in range(4):
            q = onto(np.array(a_) + (np.array(b_) - np.array(a_)) * k / 4)
            if q is not None: path.append(q)
    if len(path) < 3: return
    n = len(path); p.part('fire')
    side = []
    for i, q in enumerate(path):
        t_ = path[min(i + 1, n - 1)] - path[max(i - 1, 0)]; s_ = np.cross(t_, np.array((0, 1500., 0)) - q); s_ /= np.linalg.norm(s_) or 1
        w_ = wide * max(.12, math.sin(math.pi * (i + .6) / (n + .2)))
        side.append((q + s_ * w_ / 2, q - s_ * w_ / 2))
    for i in range(n - 1):
        k = abs(i - n * .4) / n
        p.pane([tuple(side[i][0]), tuple(side[i + 1][0]), tuple(side[i + 1][1]), tuple(side[i][1])], LAVA[5] if k < .14 else LAVA[4] if k < .34 else LAVA[2], look=tuple(np.array((0, 1500., 0)) - path[i]))


# ================================================================ the Mother Furnace: a dome like his chest, its mouth his bulb, a flue for a chimney
FZ = 15.0                                   # the middle of the dome, tiles north


def furnace(p):
    n = 18
    rows = [(0, 3.6), (70, 3.75), (190, 3.65), (320, 3.15), (420, 2.4), (495, 1.45), (520, .8)]
    cols = [HEWN[2], HEWN[3], HEWN[2], HEWN[3], HEWN[0], HEWN[2]]
    for i, ((y0, r0), (y1, r1)) in enumerate(zip(rows, rows[1:])):
        # every course of its own stones, so the dome is masonry and not a pudding
        for k in range(n):
            a0, a1 = 360 * (k + (i % 2) * .5) / n, 360 * (k + 1 + (i % 2) * .5) / n
            ring = lambda a, r, y: (r * T * sin(rad(a)), y, FZ * T + r * T * cos(rad(a)))
            q = [ring(a0, r0, y0), ring(a1, r0, y0), ring(a1, r1, y1), ring(a0, r1, y1)]
            p.part('dome')
            p.plate(q, 12, cols[i] if R.random() > .2 else HEWN[0], joint=2, edge=6, out=np.array((sin(rad((a0 + a1) / 2)), .3, cos(rad((a0 + a1) / 2)))), rnd=R, chip=.08)
    p.part('crown'); p.turned((0, 515, FZ * T), [(0, 118), (18, 130), (24, 84), (66, 66), (80, 92), (96, 90)], [BRASS, BRASS2, STONE[0], BRASSD, BRASS], n=10, close=(False, False))
    p.part('crowndark'); p.turned((0, 612, FZ * T), [(0, 84), (4, 2)], DARK, n=10)
    for a in (130, 180, 230):                                                 # brass hoops' rivets and buttresses behind
        p.part('buttress'); p.stone((3.9 * T * sin(rad(a)), 0, FZ * T + 3.9 * T * cos(rad(a))), (2.7 * T * sin(rad(a)), 320, FZ * T + 2.7 * T * cos(rad(a))), 150, 110, 90, 70, up=(sin(rad(a)), 0, cos(rad(a))), cols=(STONE[2], STONE[1], STONE[0]), rnd=R, rough=4)


# the mouth: his bulb, leaning back to meet the camera, with a brass collar round it and a neck under it
MZ, MY = FZ - 3.9, 250                  # plane of the mouth (tiles north), middle height
def mouth_pt(x, y, out=0.):
    lean = .42
    return (x, y, MZ * T + (y - MY) * lean - out)


ONION = [(-200, 58), (-150, 92), (-90, 150), (-10, 196), (80, 188), (150, 140), (200, 72), (226, 0)]
MOUTH = [(w, y) for y, w in ONION] + [(-w, y) for y, w in ONION[-2::-1]]


def mouth(p):
    n = len(MOUTH)
    inner = [mouth_pt(x * .98, MY + y * .98, 8) for x, y in MOUTH]
    p.part('hollow'); p.pane(inner, DARK, look=(0, .4, -1))
    for i in range(n):
        (x0, y0), (x1, y1) = MOUTH[i], MOUTH[(i + 1) % n]
        a = mouth_pt(x0, MY + y0, 30); b = mouth_pt(x1, MY + y1, 30)
        p.part('collar')
        p.stone(a, b, 56, 56, cols=(BRASS2, BRASS, BRASSD, BRASSD), joint=.5, edge=8, corner=.35, up=(0, .4, -1))
    p.part('sill'); p.stone(mouth_pt(-150, MY - 222, 40), mouth_pt(150, MY - 222, 40), 72, 54, cols=(BRASS, BRASSD, BRASSD), edge=12)
    for q in (1, -1):
        p.part('jamb'); p.stone((q * 330, 0, (MZ + .5) * T), (q * 270, 420, (MZ + 1.1) * T), 140, 130, 96, 96, up=(0, 0, -1), cols=(STONE[2], STONE[1], STONE[0]), rnd=R, rough=4)


def fire(p, g, scale=1.0):
    """the fire in the mouth: a drop of flame with his two slit eyes and his mouth, and tongues"""
    g.joint('base', None, (0, MY - 170, MZ * T))
    for j, (x, y) in enumerate(((0, 120), (-90, 40), (90, 40), (-50, 90), (55, 95))): g.joint(f't{j}', 'base', mouth_pt(x * .8, MY + y * .6 - 40, 52))
    prof = [(-172, 46), (-128, 104), (-62, 132), (4, 120), (60, 84), (96, 38), (110, 0)]
    body = [(w, y) for y, w in prof] + [(-w, y) for y, w in prof[-2::-1]]
    def layer(k, dy, col, out, joint='base', alpha=0):
        p.part('fire', joint); p.glow('fire', alpha)
        p.pane([mouth_pt(x * k, MY + dy + (y - (-172)) * k + (-172), out) for x, y in body], col, look=(0, .4, -1))
    layer(1.0 * scale, 0, FLAME[1], 30)
    layer(.82 * scale, 2, FLAME[2], 38)
    layer(.60 * scale, 4, FLAME[3], 46)
    for j, (x, y, hh, w, c) in enumerate(((0, 40, 210, 40, FLAME[2]), (-86, -30, 150, 32, FLAME[1]), (90, -30, 164, 32, FLAME[1]), (-44, 30, 130, 24, FLAME[3]), (50, 34, 120, 24, FLAME[3]))):
        p.part('tongue', f't{j}'); p.glow('fire', 0)
        p.pane([mouth_pt((x - w) * scale, MY + (y - 20) * scale, 34 + j), mouth_pt((x + w) * scale, MY + (y - 20) * scale, 34 + j), mouth_pt(x * 1.15 * scale, MY + (y + hh) * scale, 34 + j)], c, look=(0, .4, -1))
    p.part('eyes', 'base'); p.glow('fire', 0)
    for q in (1, -1):                                                  # the Gaffer's eyes
        p.pane([mouth_pt(q * x * scale, MY + (y - 40) * scale, 56) for x, y in ((14, 6), (56, 18), (92, 56), (50, 48))], DARK, look=(0, .4, -1))
        p.pane([mouth_pt(q * x * scale, MY + (y - 40) * scale, 62) for x, y in ((34, 18), (62, 26), (80, 46), (52, 38))], FLAME[5], look=(0, .4, -1))
    p.pane([mouth_pt(x * scale, MY + (y - 40) * scale, 56) for x, y in ((-66, -54), (-30, -34), (30, -34), (66, -54), (26, -82), (-26, -82))], DARK, look=(0, .4, -1))


def fire_clip(g, name, length, amp, speed, fade=None, sink=None):
    def pose(t):
        u = t / length
        s = 1 if sink is None else sink(t)
        p = {'base.scale': (max(.02, s * (1 + .02 * amp * sin(tau * u * speed * 2))), max(.02, s * (1 + .05 * amp * sin(tau * u * speed * 3 + 1))), 1)}
        for j in range(5):
            w = sin(tau * (u * speed * (2 + j % 3)) + j * 1.9)
            p[f't{j}.scale'] = (1 - .1 * w * amp, 1 + .34 * w * amp, 1)
            p[f't{j}'] = (0, 0, 8 * sin(tau * u * speed * 2 + j) * amp)
        if fade: p['fire.fade'] = fade(t)
        return p
    g.sampled(name, pose, length, 4, loop=name != 'dying', **({'loop_frames': 1} if name == 'dying' else {}))


# ================================================================ the two bellows behind it: his hump, pumping slowly
def bellows(p, g, q):
    """one bellows: a fixed board toward the furnace, a free board outward, six folds between"""
    base = np.array((q * 4.9 * T, 440, (FZ + .7) * T)); d = np.array((q * .84, .36, .40)); d /= np.linalg.norm(d)
    up = np.array((0, 1, 0.)) - d * d[1]; up /= np.linalg.norm(up); side = np.cross(d, up)
    g.joint('fix', None, tuple(base))
    steps = 7
    for i in range(1, steps + 1): g.joint(f'f{i}', 'fix', tuple(base + d * 36 * i))
    OUT = [(0, 230), (60, 200), (108, 130), (170, 40), (186, -60), (146, -132), (70, -170), (0, -180)]
    OUTL = OUT + [(-x, y) for x, y in OUT[-2:0:-1]]
    loop = lambda depth, k, lab: [p.v(*(base + d * depth + side * x * k + up * y * k), label=lab, new=True) for x, y in OUTL]
    def band(A, B, col):
        c = np.mean([p.P[i] for i in A + B], 0)
        for i in range(len(A)):
            j = (i + 1) % len(A); n0 = len(p.F)
            p.quad(A[i], A[j], B[j], B[i], col if not callable(col) else col(i), i % 2)
            p._look(n0, None, c)
    p.part('board'); a = loop(-40, .96, 'fix'); b = loop(0, 1.04, 'fix'); band(a, b, lambda i: WOOD2 if i % 2 else WOOD); p.cap(a, WOOD)
    prev = loop(0, 1.0, 'fix')
    for i in range(1, steps):
        cur = loop(36 * i, .76 if i % 2 else 1.08, f'f{i}'); band(prev, cur, OX if i % 2 else OXD); prev = cur
    cur = loop(36 * steps, 1.0, f'f{steps}'); band(prev, cur, OXD)
    a = loop(36 * steps + 6, 1.14, f'f{steps}'); b = loop(36 * steps + 44, 1.14, f'f{steps}'); c_ = loop(36 * steps + 60, .8, f'f{steps}')
    band(cur, a, BRASSD); band(a, b, lambda i: BRASS if i % 2 else BRASSD); band(b, c_, BRASS2)
    n0 = len(p.F); p.cap(c_, WOOD2); p._look(n0, None, base)
    p.part('pipe', 'fix'); p.stone(tuple(base - d * 40 + up * 60), tuple(np.array((q * 2.6 * T, 320, FZ * T))), 90, 90, 70, 70, cols=(BRASS, BRASSD, BRASSD), edge=10)
    p.part('stand', 'fix')
    for s in (-1, 1): p.stone(tuple(base * (1, 0, 1) + side * s * 130), tuple(base + side * s * 130 - up * 150), 96, 96, up=(0, 0, 1), cols=(STONE[1], STONE[0], STONE[0]))
    return d, steps


def bellows_clip(g, d, steps, name, length, amp, sag=None):
    def pose(t):
        u = (t / length) % 1
        b = curve((0, 0), (.62, 1.0), (.7, 1.0), (.86, -.55), (1.0, 0))(u) * amp
        if sag: b = sag(t)
        return {f'f{i}.move': tuple(d * 24 * b * i) for i in range(1, steps + 1)}
    g.sampled(name, pose, length, 4, loop=name != 'dying', **({'loop_frames': 1} if name == 'dying' else {}))


# ================================================================ outside: snow, black rock, the village whose chimneys are cold
def rock(p, x, z, r, hh, cap=True):
    """a crag: a ragged foot, a shoulder, and a peak off its middle; snow on the upper faces that look south"""
    n = 7; y0 = land.ground(x, z) - 30
    foot = [((x + r * R.uniform(.8, 1.35) * sin(tau * i / n)) * T, y0, (z + r * R.uniform(.8, 1.35) * cos(tau * i / n)) * T) for i in range(n)]
    mid = [((x + r * R.uniform(.55, .95) * sin(tau * (i + .3) / n)) * T, y0 + hh * R.uniform(.34, .66), (z + r * R.uniform(.55, .95) * cos(tau * (i + .3) / n)) * T) for i in range(n)]
    top = np.array(((x + R.uniform(-.4, .4) * r) * T, y0 + hh, (z + R.uniform(-.4, .4) * r) * T))
    p.part('rock')
    p.solid([foot, mid], lambda b, k: ROCK[(k * 2 + 1) % 3], bottom=False, top=False)
    c = np.array((x * T, y0 + hh * .3, z * T))
    for i in range(n):
        j = (i + 1) % n
        p.pane([mid[i], mid[j], tuple(top)], (SNOW[1] if i % 3 == 0 else SNOW[2] if i % 3 == 1 else ROCK[2]) if cap else ROCK[(i + 1) % 3], look=tuple((np.array(mid[i]) + np.array(mid[j]) + top) / 3 - c))


def mountains(p):
    for i in range(22):
        a = i * 360 / 22 + R.uniform(-3, 3); d = R.uniform(16.0, 19.5)
        x, z = d * sin(rad(a)), d * cos(rad(a))
        if abs(x) < 3.6 and z < 0: continue
        tall = R.uniform(190, 400) * (1.4 if z > 6 else .6 if z < -6 else 1.0)
        if z < -5 and abs(x) > 6: continue                                 # the village stands here
        rock(p, x, z, R.uniform(1.4, 2.6), tall)
    for i in range(20):
        a = i * 360 / 20 + R.uniform(-4, 4); d = R.uniform(20.5, 25)
        x, z = d * sin(rad(a)), d * cos(rad(a))
        if abs(x) < 3.6 and z < 0: continue
        if z < -8 and 5 < abs(x) < 20: continue
        rock(p, x, z, R.uniform(2.6, 4.6), R.uniform(330, 650) * (1.3 if z > 0 else .7))


def house(p, x, z, turn, s=1.0, wide=1.0, wing=False):
    """a stone cottage under a heavy sagging roof that overhangs it, a crooked chimney, ONE lit window in the gable it shows; `turn` turns it from the camera"""
    y = land.ground(x, z) - 6
    c, sn = cos(rad(turn)), sin(rad(turn))
    W = lambda a, u, b: (x * T + (a * wide * c + b * sn) * s, y + u * s, z * T + (-a * wide * sn + b * c) * s)
    p.part('house')
    base = [(-118, -92), (118, -92), (118, 92), (-118, 92)]; top = [(-108, -84), (108, -84), (108, 84), (-108, 84)]
    p.solid([[W(a, 0, b) for a, b in base], [W(a, 112, b) for a, b in top]], lambda bb, k: STONE[1] if k % 2 else STONE[0], bottom=False, top=False)
    p.part('gable')
    for side_ in (-1, 1):
        p.pane([W(side_ * 108, 112, -84), W(side_ * 108, 214, -6), W(side_ * 108, 112, 84)], STONE[2], look=(side_ * c, 0, -side_ * sn))
    p.part('roof')
    for face in (-1, 1):                                                  # two slopes, each in two pitches so that the eaves kick out
        eave = [W(-158, 82, face * 134), W(158, 90, face * 134)]; knee = [W(-148, 128, face * 86), W(148, 134, face * 86)]; ridge = [W(-132, 232, -4), W(132, 218, -4)]
        look_ = (face * sn, 1.2, face * c)
        p.pane([eave[0], eave[1], knee[1], knee[0]], SNOW[1] if face < 0 else SNOW[2], look=look_)
        p.pane([knee[0], knee[1], ridge[1], ridge[0]], SNOW[0] if face < 0 else SNOW[1], look=look_)
    p.part('chimney'); p.solid([[W(62 + a, 160, b) for a, b in ((-20, -20), (20, -20), (20, 20), (-20, 20))], [W(74 + a, 286, b) for a, b in ((-15, -15), (15, -15), (15, 15), (-15, 15))]], STONE[2], bottom=False, top=DARK)
    if wing:
        p.part('wing'); p.solid([[W(a, 0, b) for a, b in ((-60, 92), (40, 92), (40, 196), (-60, 196))], [W(a, 80, b) for a, b in ((-52, 92), (32, 92), (32, 188), (-52, 188))]], lambda bb, k: STONE[0], bottom=False, top=False)
        p.pane([W(-74, 74, 206), W(54, 74, 206), W(32, 140, 92), W(-52, 140, 92)], SNOW[2], look=(sn, 1.2, c))
    gable = 1 if x < 0 else -1                                            # the gable toward the furnace carries the one window
    p.part('window'); p.pane([W(gable * 118, 52, -24), W(gable * 118, 52, 22), W(gable * 116, 98, 22), W(gable * 116, 98, -24)], LAVA[4], look=(gable * c, 0, -gable * sn))
    p.pane([W(gable * 119, 52, -3), W(gable * 119, 52, 3), W(gable * 117, 98, 3), W(gable * 117, 98, -3)], DARK, look=(gable * c, 0, -gable * sn))


def village(p):
    house(p, -13.4, -8.4, 34, 1.2, wing=True)
    house(p, -11.0, -13.6, -18, .95, wide=1.25)
    house(p, 13.8, -9.6, -47, 1.05, wide=1.2)
    house(p, 9.6, -14.4, 22, 1.25, wing=True)
    house(p, -17.6, -3.0, 71, .85)


def glassheaps(p):
    """heaps of spoiled ware outside the kerb, where the blowers threw it"""
    for a in (76, 100, 152, 208, 260, 284):
        for k in range(8):
            aa = a + R.uniform(-4, 4); r = R.uniform(12.5, 13.3); hh = R.uniform(40, 110)
            c = GLASS[R.randrange(8)]
            p.part('heap')
            p.turned(P(aa, r, -6), [(0, R.uniform(22, 40)), (hh * .6, R.uniform(14, 26)), (hh, 4)], [c, GLASS[1]], n=5, axis=(R.uniform(-.5, .5), 1, R.uniform(-.5, .5)))


def lump(p, x, z, r, y0, hh, cols, n=5):
    t = R.uniform(0, tau)
    foot = [((x + r * R.uniform(.7, 1.3) * sin(tau * i / n + t)) * T, y0, (z + r * R.uniform(.7, 1.3) * cos(tau * i / n + t)) * T) for i in range(n)]
    top = [((x + r * R.uniform(.3, .7) * sin(tau * i / n + t + .5)) * T, y0 + hh * R.uniform(.7, 1.2), (z + r * R.uniform(.3, .7) * cos(tau * i / n + t + .5)) * T) for i in range(n)]
    p.part('lump')
    p.solid([foot, top], lambda b, k: cols[k % 2], bottom=False, top=cols[-1])


def rubble(p):
    for _ in range(190):                                       # crust floating on the molten glass
        a = R.uniform(0, 360); r = R.choice((R.uniform(10.02, 10.2), R.uniform(10.72, 10.94)))
        if 171 < a < 189: continue
        lump(p, r * sin(rad(a)), r * cos(rad(a)), R.uniform(.06, .14), 2, R.uniform(8, 20), (COLD[2], COLD[3], COLD[1]))
    for _ in range(900):
        a = R.uniform(0, 360); d = R.uniform(12.35, 19.5) if R.random() < .7 else R.uniform(12.35, 14)
        x, z = d * sin(rad(a)), d * cos(rad(a))
        if abs(x) < 2.2 and z < 0 or (z < -6 and 4 < abs(x) < 16 and d < 18 and R.random() < .7): continue
        big = R.random() < .15
        lump(p, x, z, R.uniform(.25, .55) if big else R.uniform(.08, .2), land.ground(x, z) - 6, R.uniform(30, 90) if big else R.uniform(8, 30),
             (STONE[3], STONE[0], SNOW[2] if R.random() < .5 else STONE[1]), 6 if big else 4)


# ================================================================ the mountain's own trees (the game's snowy pines and dead wood: real objects cost nothing), in stands
def woods():
    out, taken = [], set()
    def free(x, y, n):
        cells = {(x + i, y + j) for i in range(n) for j in range(n)}
        if cells & taken: return False
        taken.update(cells); return True
    def place(lid, a, b, n):
        x, y = int(round(a + land.MID - n / 2)), int(round(b + land.MID - n / 2))
        if x < -20 or y < -20 or x > land.ROOM + 17 or y > land.ROOM + 17: return
        if (x, y) not in L.used and free(x, y, n): out.append({'use': lid, 'at': [x, y], 'rot': R.randrange(4)})
    for k in range(16):
        ang = k * 360 / 16 + R.uniform(-6, 6); d = R.uniform(18.5, 23.0)
        cx, cz = d * sin(rad(ang)), d * cos(rad(ang))
        if abs(cx) < 5 and cz < 0: continue
        for i in range(R.randrange(2, 6)):
            a, b = cx + R.uniform(-4, 4), cz + R.uniform(-4, 4)
            if math.hypot(a, b) < 17.0 or (b < -5 and abs(a) < 17 and math.hypot(a, b) < 19): continue
            place(R.choice((1318, 1319, 1319)), a, b, 3)
    for _ in range(36):
        ang = R.uniform(0, 360); d = R.uniform(14.6, 20)
        a, b = d * sin(rad(ang)), d * cos(rad(ang))
        if abs(a) < 2.6 and b < 0 or (b < -5 and 4 < abs(a) < 16 and d < 18): continue
        place(1291, a, b, 1)
    return out


# ================================================================ somebody loads both versions of this room: the pieces keep the first version's names
KEEP = {'arm': ['arm-1_3', 'arm-1_4', 'arm-1_5', 'arm-1_6', 'arm-1_7', 'arm-2_8', 'arm-3_9', 'arm-7_8', 'arm-7_9', 'arm-8_3', 'arm-8_4', 'arm-8_6', 'arm-8_7', 'arm-8_8', 'arm-9_4', 'arm-9_5', 'arm-9_6', 'arm-9_7'], 'bridge': ['bridge-4_1', 'bridge-4_2', 'bridge-5_1', 'bridge-5_2'], 'furnace': ['furnace-2_7', 'furnace-3_6', 'furnace-3_7', 'furnace-3_8', 'furnace-4_6', 'furnace-4_7', 'furnace-4_8'], 'heap': ['heap-0_4', 'heap-0_6', 'heap-1_4', 'heap-1_6', 'heap-3_1', 'heap-6_1', 'heap-7_1', 'heap-9_4', 'heap-9_5', 'heap-9_6'], 'house': ['house--1_0', 'house-0_0', 'house-0_1', 'house-1_0', 'house-1_1', 'house-2_-1', 'house-2_0', 'house-4_-1', 'house-4_0', 'house-4_1', 'house-5_0', 'house-5_1', 'house-6_0'], 'kerb': ['kerb-1_1', 'kerb-1_2', 'kerb-1_3', 'kerb-1_4', 'kerb-1_5', 'kerb-2_1', 'kerb-2_2', 'kerb-2_5', 'kerb-2_6', 'kerb-3_1', 'kerb-3_6', 'kerb-4_1', 'kerb-4_6', 'kerb-5_1', 'kerb-5_2', 'kerb-5_5', 'kerb-5_6', 'kerb-6_2', 'kerb-6_3', 'kerb-6_4', 'kerb-6_5'], 'litter': ['litter-1_1', 'litter-1_2', 'litter-1_3', 'litter-1_4', 'litter-2_1', 'litter-2_2', 'litter-2_4', 'litter-2_5', 'litter-3_1', 'litter-3_4', 'litter-4_1', 'litter-4_2', 'litter-4_3', 'litter-4_4'], 'rack': ['rack-1_2', 'rack-1_3', 'rack-2_1', 'rack-2_2', 'rack-3_1', 'rack-7_1', 'rack-7_2', 'rack-8_2', 'rack-8_3'], 'rock': ['rock--1_1', 'rock--1_2', 'rock--1_3', 'rock--1_4', 'rock--1_5', 'rock--1_6', 'rock--2_1', 'rock--2_2', 'rock--2_3', 'rock--2_4', 'rock--2_5', 'rock--2_6', 'rock--3_2', 'rock--3_3', 'rock-0_3', 'rock-0_5', 'rock-0_6', 'rock-0_7', 'rock-1_-1', 'rock-1_0', 'rock-1_5', 'rock-1_6', 'rock-1_7', 'rock-2_-1', 'rock-2_0', 'rock-2_6', 'rock-2_7', 'rock-2_8', 'rock-3_6', 'rock-3_7', 'rock-3_8', 'rock-4_-1', 'rock-4_6', 'rock-4_7', 'rock-5_5', 'rock-5_6', 'rock-5_7', 'rock-6_2', 'rock-6_3', 'rock-6_4', 'rock-6_5', 'rock-6_6', 'rock-6_7', 'rock-7_1', 'rock-7_2', 'rock-7_3', 'rock-7_4', 'rock-7_6', 'rock-8_2', 'rock-8_3'], 'rubble': ['rubble--1_1', 'rubble--1_2', 'rubble--1_3', 'rubble--1_4', 'rubble--1_5', 'rubble--1_6', 'rubble-0_0', 'rubble-0_1', 'rubble-0_2', 'rubble-0_3', 'rubble-0_4', 'rubble-0_5', 'rubble-0_6', 'rubble-0_7', 'rubble-1_-1', 'rubble-1_0', 'rubble-1_1', 'rubble-1_2', 'rubble-1_3', 'rubble-1_4', 'rubble-1_5', 'rubble-1_6', 'rubble-1_7', 'rubble-1_8', 'rubble-2_-1', 'rubble-2_0', 'rubble-2_1', 'rubble-2_2', 'rubble-2_5', 'rubble-2_6', 'rubble-2_7', 'rubble-2_8', 'rubble-3_-1', 'rubble-3_0', 'rubble-3_1', 'rubble-3_6', 'rubble-3_7', 'rubble-3_8', 'rubble-4_-1', 'rubble-4_0', 'rubble-4_1', 'rubble-4_6', 'rubble-4_7', 'rubble-4_8', 'rubble-5_-1', 'rubble-5_0', 'rubble-5_1', 'rubble-5_2', 'rubble-5_5', 'rubble-5_6', 'rubble-5_7', 'rubble-5_8', 'rubble-6_-1', 'rubble-6_0', 'rubble-6_1', 'rubble-6_2', 'rubble-6_3', 'rubble-6_4', 'rubble-6_5', 'rubble-6_6', 'rubble-6_7', 'rubble-6_8', 'rubble-7_0', 'rubble-7_1', 'rubble-7_2', 'rubble-7_3', 'rubble-7_4', 'rubble-7_5', 'rubble-7_6', 'rubble-7_7', 'rubble-8_1', 'rubble-8_2', 'rubble-8_3', 'rubble-8_4', 'rubble-8_5', 'rubble-8_6'], 'wall': ['wall-1_3', 'wall-2_1', 'wall-2_2', 'wall-2_2-1', 'wall-3_1', 'wall-3_1-1', 'wall-3_2', 'wall-4_1', 'wall-5_1', 'wall-6_1', 'wall-6_1-1', 'wall-7_1', 'wall-7_2', 'wall-8_2', 'wall-8_2-1', 'wall-8_3']}


def scatter_as(p, kind, title, cell, **spec):
    """like Lair.scatter, but into pieces that already have names (every scattered kind of the first version's room). Each name takes the stone nearest its cell
    first, then every other stone goes to its nearest name; a name with no stone near its cell gets a small one of its own kind there"""
    names = KEEP[kind]
    cell_of = lambda n: tuple(int(v) for v in re.match(kind + r'-(-?\d+)_(-?\d+)', n).groups())
    at_ = {n: tuple(v * cell + cell / 2 - L.mid for v in cell_of(n)) for n in names}

    def centres():
        S = p.shells(); P_ = np.array(p.P, float)
        return S, [P_[[i for f in s for i in p.F[f]]].mean(0)[[0, 2]] / T for s in S]
    S, C_ = centres()
    for n in names:
        x, z = at_[n]
        if min(math.hypot(c[0] - x, c[1] - z) for c in C_) > cell * .72:
            cols = (ROCK[0], ROCK[1], ROCK[2]) if kind == 'rock' else (STONE[3], STONE[0], STONE[1])
            lump(p, x, z, .45 if kind == 'rock' else .18, land.ground(x, z) - 10, 60 if kind == 'rock' else 16, cols)
    S, C_ = centres()
    got = {n: [] for n in names}; free = set(range(len(S)))
    far = lambda i, n: math.hypot(C_[i][0] - at_[n][0], C_[i][1] - at_[n][1])
    for n in names:
        i = min(free, key=lambda i: far(i, n)); got[n] += S[i]; free.remove(i)
    for i in free:
        n = min(names, key=lambda n: far(i, n)); got[n] += S[i]
    for n, f in got.items():
        x, y = (v * cell + cell // 2 for v in cell_of(n))
        L.put(p.only(f), n, title, box=(x, y, 1, 1), **spec)


# ================================================================ assembly
def put_all():
    global p_fire
    p = L.piece(); floor_mesh(p); cells = {}
    for i, f in enumerate(p.F):
        c = np.mean([p.P[j] for j in f], 0); cells.setdefault((int((c[0] / T + L.mid) // 3), int((c[2] / T + L.mid) // 3)), []).append(i)
    for (i, j), f in sorted(cells.items()): L.put(p.only(f), f'floor{i}_{j}', 'Old flagstones', box=(i * 3 + 1, j * 3 + 1, 1, 1), ambient=30, contrast=60)
    p = L.piece(); litter(p); scatter_as(p, 'litter', 'Broken glass', 5, ambient=40, contrast=30)
    p = L.piece(); kerb(p); scatter_as(p, 'kerb', 'Kerb', 4, ambient=25, contrast=45)
    p = L.piece(); bridge(p); scatter_as(p, 'bridge', 'The way in', 3, ambient=25, contrast=45)
    p = L.piece(); wall(p); scatter_as(p, 'wall', 'Furnace wall', 3, ambient=22, contrast=50)
    p = L.piece(); racks(p); scatter_as(p, 'rack', "Glass-blower's rack", 3, ambient=36, contrast=40)
    p = L.piece(); glassheaps(p); scatter_as(p, 'heap', 'Spoiled ware', 3, ambient=30, contrast=40)
    p = L.piece(); arms(p); scatter_as(p, 'arm', 'The arms of the furnace', 3, ambient=24, contrast=55)
    p = L.piece(); furnace(p); scatter_as(p, 'furnace', 'The Mother Furnace', 4, ambient=26, contrast=55)
    p = L.piece(); mouth(p); L.put(p, 'mouth', 'The mouth of the furnace', most=3, ambient=34, contrast=40)
    # the channel: burning, and cold (a second form the server swaps in when he dies)
    for k, a0 in enumerate(range(0, 360, 45)):
        q = Big()
        def one(q, paints):
            save = q.pane
            q.pane = lambda pts, col, look=(0, 1, 0): (save(pts, col, look=look) if int((math.degrees(math.atan2(np.mean([v[0] for v in pts]), np.mean([v[2] for v in pts]))) % 360) // 45) == k else None)
            channel(q, paints); q.pane = save
        one(q, LAVA)
        L.put(q, f'lava{k}', 'Molten glass', box=(int(land.MID + 10.4 * sin(rad(a0 + 22.5))), int(land.MID + 10.4 * cos(rad(a0 + 22.5))), 1, 1), ambient=70, contrast=0)
        c = Big(); one(c, COLD); L.state(f'lava{k}', 'cold', c)
    # the fire with his face
    p_fire, g = Flow(), Rig('fire'); fire(p_fire, g)
    fire_clip(g, 'burn', 120, 1.0, 1)
    fire_clip(g, 'roar', 60, 1.7, 2, sink=lambda t: 1.22)
    fire_clip(g, 'dying', 180, 1.0, 2, fade=curve((0, 0), (110, 0), (176, 1)), sink=curve((0, 1), (20, 1.25), (50, .7), (70, .95), (110, .4), (150, .2), (180, .02)))
    fire_clip(g, 'out', 8, 0.0, 1, fade=lambda t: 1, sink=lambda t: .02)
    L.put(p_fire, 'fire', 'The fire that has his face', rig=g, idle='burn', box=(int(land.MID), int(land.MID + MZ - .8), 1, 1), random_start=False,
          states={'roar': 'roar', 'dying': 'dying', 'out': 'out'}, ambient=50, contrast=0)
    for q, n in ((1, 'e'), (-1, 'w')):
        p, g = Flow(), Rig('bellows' + n); d, steps = bellows(p, g, q)
        bellows_clip(g, d, steps, 'pump', 180, 1.0)
        bellows_clip(g, d, steps, 'roar', 60, 1.4)
        bellows_clip(g, d, steps, 'dying', 180, 1.0, sag=curve((0, 0), (30, 1.3), (60, -.4), (90, .5), (130, -.9), (180, -1.0)))
        L.put(p, 'bellows_' + n, 'The great bellows', rig=g, idle='pump', most=3, random_start=False, states={'roar': 'roar', 'dying': 'dying'}, ambient=26, contrast=45)
    p = L.piece(); rubble(p); scatter_as(p, 'rubble', 'Rubble', 4, ambient=8, contrast=40)
    p = L.piece(); mountains(p); scatter_as(p, 'rock', 'Mountain', 5, ambient=0, contrast=40)
    p = L.piece(); village(p); scatter_as(p, 'house', 'A cold house', 5, ambient=12, contrast=45)
    M = land.MID
    L.save('The Mother Furnace', more=woods(), floor_tiles=9.45, look_at=[M, M], actors=[{'use': '../boss', 'at': [int(M) - 2, int(M) - 2], 'angle': 0}], players=[{'at': [int(M), int(M) - 7], 'angle': 1024}])


put_all()
