"""The colour ladder and the two forms salt takes on this set: a crust that has crept over the plate, and square crystals grown out of it.
All coordinates are author space (x, up, back); the wearer's right hand is at negative x, the front is negative back."""
import numpy as np
from osrskit.colour import hsl
from osrskit.gear import ladder

# one ladder of colours for helm, body and legs
IRON = ladder(38, 1, (10, 16, 22, 30, 40, 50))            # the value family that owns the figure: brine-blackened iron
SALT = [hsl(61, 2, 36), hsl(62, 2, 50), hsl(63, 2, 66), hsl(0, 3, 80), hsl(1, 3, 92), hsl(2, 3, 104), hsl(3, 2, 116)]     # rose rock salt, root to tip
CRUST = [hsl(63, 1, 52), hsl(0, 1, 70), hsl(1, 1, 90), hsl(3, 1, 106)]                                                     # the dried crust, pinkish white
EYE, GLINT, PIT = hsl(31, 6, 62), hsl(31, 5, 96), hsl(38, 1, 3)                                                           # the one saturated accent: brine in the eyes

LIGHT = np.array([-.35, .75, -.55]); LIGHT /= np.linalg.norm(LIGHT)


def unit(v): v = np.array(v, float); return v / np.linalg.norm(v)


def face(s, a, b, c, col, outward):
    """A triangle wound so that it is seen from `outward`."""
    P = [np.array(s.P[i], float) for i in (a, b, c)]; n = np.cross(P[1] - P[0], P[2] - P[0])
    if n @ np.asarray(outward, float) > 0: b, c = c, b
    s.tri(a, b, c, col)


def shade(s, ids, inside, ramp, base, gain=1.8):
    """A step of the ramp by how much the face looks at the light: the facets are what make it read as a crystal at play size."""
    P = np.array([s.P[i] for i in ids], float); n = np.cross(P[1] - P[0], P[2] - P[0]); n /= max(1e-9, np.linalg.norm(n))
    if n @ (P.mean(0) - inside) < 0: n = -n
    return ramp[int(np.clip(round(base + gain * (n @ LIGHT)), 0, len(ramp) - 1))]


def crystal(s, root, tip, r, turn=45, point=.9, lean=.5, ramp=SALT, base=2.6):
    """A square salt crystal: dark at the root, pale at the tip, ended by a slanted four-sided point. r is the half diagonal."""
    root, tip = np.array(root, float), np.array(tip, float); d = unit(tip - root); L = np.linalg.norm(tip - root)
    u = unit(np.cross(d, (0, 0, 1) if abs(d[2]) < .9 else (1, 0, 0))); q = np.cross(d, u)
    ang = [np.radians(turn + 90 * k) for k in range(4)]
    ring = lambda c, k: [s.v(*(c + u * k * np.cos(a) + q * k * np.sin(a)), new=True) for a in ang]
    sh = tip - d * min(L * .45, r * point)                   # where the point starts
    R = [ring(root, r * .82), ring(root + (sh - root) * .5, r * .98), ring(sh, r)]
    end = s.v(*(tip + u * r * lean * .5), new=True); mid = (root + tip) / 2
    A = R[0]; face(s, A[0], A[1], A[2], ramp[1], -d); face(s, A[0], A[2], A[3], ramp[1], -d)
    for seg, (A, B) in enumerate(zip(R, R[1:])):
        for i in range(4):
            j = (i + 1) % 4; ids = [A[i], A[j], B[j], B[i]]; o = np.array([s.P[k] for k in ids], float).mean(0) - mid
            col = shade(s, [A[i], A[j], B[j]], mid, ramp, base - 1.1 + 1.3 * seg)
            face(s, A[i], A[j], B[j], col, o); face(s, A[i], B[j], B[i], col, o)
    for i in range(4):
        j = (i + 1) % 4; T = R[-1]; o = np.array([s.P[k] for k in (T[i], T[j], end)], float).mean(0) - mid
        face(s, T[i], T[j], end, shade(s, [T[i], T[j], end], mid, ramp, base + 1.7), o)


def crust(s, c, rx, rz, h, n=9, drip=4., seed=1, ramp=CRUST, root=SALT):
    """A lumpy cap of salt over a part: a ragged lower edge that drips unevenly, one ring of facets, a broken top."""
    g = np.random.default_rng(seed); c = np.array(c, float); ang = [2 * np.pi * (k + g.uniform(-.2, .2)) / n for k in range(n)]
    low = [s.v(*(c + (rx * np.cos(a), -drip * (k % 2) - g.uniform(0, 1.5), rz * np.sin(a))), new=True) for k, a in enumerate(ang)]
    mid = [s.v(*(c + (rx * .78 * np.cos(a + .25) * g.uniform(.9, 1.15), h * .62 * g.uniform(.75, 1.25), rz * .78 * np.sin(a + .25) * g.uniform(.9, 1.15))), new=True) for a in ang]
    top = s.v(*(c + (rx * .08, h, rz * .05)), new=True); inside = c - (0, h, 0)
    for i in range(1, n - 1): face(s, low[0], low[i], low[i + 1], root[1], (0, -1, 0))        # closed below
    for i in range(n):
        j = (i + 1) % n
        for tri, b in (((low[i], low[j], mid[i]), 1.3), ((low[j], mid[j], mid[i]), 1.8), ((mid[i], mid[j], top), 1.9)):
            o = np.array([s.P[k] for k in tri], float).mean(0) - inside; face(s, *tri, shade(s, list(tri), inside, ramp, b, 1.3), o)


def druse(s, centre, rx, rz, h, n=9, size=4., seed=2, ramp=SALT):
    """Small square points crowding over a crust: the cheap grain that makes the crust read as salt and not as cloth."""
    g = np.random.default_rng(seed); c = np.array(centre, float)
    for k in range(n):
        a = 2 * np.pi * (k + g.uniform(-.2, .2)) / n; t = g.uniform(.45, .9)
        base = c + (rx * t * np.cos(a), h * (1 - t * t) * .85 + .5, rz * t * np.sin(a))
        d = unit(((base[0] - c[0]) / rx, .8, (base[2] - c[2]) / rz)); u = unit(np.cross(d, (0, 0, 1))); q = np.cross(d, u); r = size * g.uniform(.7, 1.15)
        yaw = g.uniform(0, 1.5); B = [s.v(*(base - d * 1.5 + (u * np.cos(yaw + 1.5708 * i) + q * np.sin(yaw + 1.5708 * i)) * r * .8), new=True) for i in range(4)]
        tip = s.v(*(base + d * r * 1.25), new=True); inside = base - d * r
        for i in range(4):
            tri = [B[i], B[(i + 1) % 4], tip]; o = np.array([s.P[v] for v in tri], float).mean(0) - inside
            face(s, *tri, shade(s, tri, inside, ramp, 3.6, 2.0), o)
