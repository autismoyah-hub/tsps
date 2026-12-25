"""What the landing is made of, each thing drawn where it lies (osrskit.lair)."""
from world import *
from palette import *
O = outline(3); N = len(O); rad = math.radians
PO = np.array(O)
dist = lambda x, y: float(np.hypot(PO[:, 0] - x, PO[:, 1] - y).min())


FL = UP + 3                                                                          # where the hide lies: high enough that the ground under it never shows


def skin(p, G, col, away=None, look=None, loop=False):
    """Rows of points as ONE smooth skin (shared points, so the light runs over it). col(row, k). Seen from outside of the point `away`, or from where look(face middle) says."""
    p.apart = True; I = [p.pts(r) for r in G]; p.apart = False
    for i in range(len(I) - 1):
        n = len(I[i])
        for k in range(n if loop else n - 1):
            j = (k + 1) % n; k0 = len(p.F); p.quad(I[i][k], I[i][j], I[i + 1][j], I[i + 1][k], col(i, k), (i + k) % 2); m = np.mean([G[i][k], G[i + 1][j]], 0); p._look(k0, None, np.array(away, float) if away is not None else m - np.array(look(m), float) * 1e5)


def back(p, R):
    """The hide: one skin of stone, courses that follow the outline, a shade darker outward; hardly any relief, so that a warning can be read on it."""
    from scipy.spatial import Delaunay
    p.part('back'); wave = lambda x, y: math.sin(x * 1.1 + y * .6) + math.sin(y * 1.3 - x * .5 + 2) + .7 * math.sin(x * 2.3 + 1); E = [(x * .985, y * .985) for x, y in O]; Q = list(E)
    for d, st in ((-.55, 1), (-1.25, 2)): Q += [tuple(v) for v in offset(E, d)[::st] if inside(v[0], v[1], E) and dist(*v) > -d * .8]
    n0 = len(Q)
    for _ in range(9000):                                                 # no net and no spokes: points strewn a tile apart, and the skin drawn over them
        x, y = R.uniform(-13, 13), R.uniform(-11, 10.5)
        if inside(x, y, E) and dist(x, y) > 1.6 and min(math.hypot(x - a, y - b) for a, b in Q[n0:] + [(99, 99)]) > .98: Q.append((x, y))
    H = [FL + 5 + (1.2 * wave(x * 1.7, y * 1.7) if i >= n0 else .5) for i, (x, y) in enumerate(Q)]; p.apart = True; I = [p.v(round(x * T), h_, round(y * T)) for (x, y), h_ in zip(Q, H)]; p.apart = False
    for f in Delaunay(np.array(Q)).simplices:
        x, y = np.mean([Q[i] for i in f], 0)
        if not inside(x, y, E): continue
        w = wave(x, y); c = 7.6 * (1 - min(1, dist(x, y) / 5.6)) ** .9 + (.8 if w < -.9 else -.8 if w > 1.1 else 0); k0 = len(p.F); p.tri(*(I[i] for i in f), BACK[int(max(0, min(8, round(c))))]); p._look(k0, None, np.array((x * T, -1e5, y * T)))


def marks(p, R):
    """The figure on it: his own spots in his own rows, down both arms and beside the spine, worn pale by the feet of those who waited; the spine; the gills."""
    p.part('spot')
    for sx in (1, -1):
        for x, y, r in ((3.9, 4.9, .92), (6.7, 3.5, 1.02), (9.2, 1.7, .86), (11.2, .2, .6), (1.75, 3.2, .62), (1.8, .7, .72), (1.75, -1.8, .62), (1.6, -4.1, .52), (1.35, -6.2, .42)):
            n = 11; e = [r * R.uniform(.9, 1.1) for _ in range(n)]; ring = lambda f, u: [(sx * (x + e[k] * f * math.sin(math.tau * k / n)) * T, u, (y + e[k] * f * math.cos(math.tau * k / n)) * T) for k in range(n)]
            p.band(ring(1.0, FL + 10), ring(.84, FL + 11), SPOTD); p.pane(ring(.84, FL + 11), SPOT)
        p.part('gill')
        for k in range(4):
            y = 6.0 - k * .62; x0, x1 = 1.7 + .12 * k, 3.0 + .02 * k; p.pane([(sx * x0 * T, FL + 10, y * T), (sx * (x0 + x1) / 2 * T, FL + 10, (y + .20) * T), (sx * x1 * T, FL + 10, (y + .02) * T), (sx * (x0 + x1) / 2 * T, FL + 10, (y + .06) * T)], GROOVE)
        p.part('spot')
    p.part('spine'); ys = [7.9 - .8 * k for k in range(24)]; w = lambda y: (.30 if y < 5 else .30 * (7.9 - y) / 2.9 + .03) * (1 - (7.9 - y) / 48)
    for a, b in zip(ys, ys[1:]):                                          # a low keel, unbroken: one lit side and one in shade
        for s in (1, -1): p.pane([(0, FL + 11, a * T), (0, FL + 11, b * T), (s * w(b) * T, FL + 7, b * T), (s * w(a) * T, FL + 7, a * T)], BACK[0] if s > 0 else BACK[2]); p.pane([(s * w(a) * T, FL + 7, a * T), (s * w(b) * T, FL + 7, b * T), (s * (w(b) + .16) * T, FL + 8, b * T), (s * (w(a) + .16) * T, FL + 8, a * T)], BACK[4])


def rim(p, R):
    """The edge of the wings: rolled over, and folded down into the water like the hem of a cloak."""
    n = N; p.part('rim'); P = offset(O, -.22); fold = [.10 * math.sin(k * 2.2) + .06 * math.sin(k * 5.1) for k in range(n)]
    def line(d, u, f=1.): A = offset(O, d); B = offset(O, d + .3); return [((a[0] + (b[0] - a[0]) / .3 * fold[k] * f) * T, u + 6 * math.sin(k * 1.7) * f, (a[1] + (b[1] - a[1]) / .3 * fold[k] * f) * T) for k, (a, b) in enumerate(zip(A, B))]
    L = [[(x * .985 * T, UP + 8, y * .985 * T) for x, y in O], line(.02, UP + 15, .2), line(.22, UP + 4, .6), line(.40, UP - 26, 1), line(.36, UP - 66, 1.3), line(.46, UP - 104, 1.5), line(.40, -14, 1.2)]
    for i, (a, b) in enumerate(zip(L, L[1:])):
        for k in range(n):
            if O[k][1] < -11.3 and O[(k + 1) % n][1] < -11.3: continue
            j = (k + 1) % n; x, y = O[k]; o = offset(O, 1)[k]; c = [BACK[8], RIM[0], RIM[0] if k % 3 else RIM[1], RIM[1] if k % 2 else RIM[2], RIM[2], RIM[3]][i]; p.pane([a[k], a[j], b[j], b[k]], c, look=((o[0] - x), 1.2 if i < 3 else .25, (o[1] - y)))
    # wound to be seen from outside
    p.part('growth')
    for _ in range(430):                                                  # limpets and weed along the edge
        k = R.randrange(n); f = R.random(); a, b = offset(O, R.choice((R.uniform(-.6, .10), R.uniform(-.1, .28))))[k], None; x, y = a
        if y > 6 and 1.8 < abs(x) < 5.4 or y < -10.6: continue
        if f < .55: r = R.uniform(7, 17); p.solid([[(x * T + q * math.sin(i * 1.257), UP + 6 + u, y * T + q * math.cos(i * 1.257)) for i in range(5)] for u, q in ((-3, r), (r * .8, r * .45))], [RIM[0]], bottom=False, top=RIM[2])
        else: l = R.uniform(18, 52); s = R.uniform(0, 6); p.pane([(x * T + l * R.uniform(.6, 1.1) * math.sin(i * .9 + s), UP + 13, y * T + l * .6 * R.uniform(.6, 1.1) * math.cos(i * .9 + s)) for i in range(7)], MOSS[R.randrange(3)])


def tail(p, R):
    """The way in: its tail, ringed, rising out of the water; at the far end the planks they landed on."""
    FOOT = lambda y: RIM[3] if y > -13.5 else h(8, 3, 16) if y > -16 else h(15, 1, 12)
    p.part('tail'); w = lambda y: max(1.32, 2.28 + (y + 11.4) * .10); ys = [-10.7 - .55 * k for k in range(26)]
    for i, (a, b) in enumerate(zip(ys, ys[1:])):
        c = BACK[(5, 6, 7)[i % 3 if i % 2 else 1]]; prof = lambda y, d: [(-(w(y) + .42) * T, -14, y * T), (-(w(y) + .30) * T, 66, y * T), (-w(y) * .93 * T, UP - 2 + d, y * T), (-w(y) * .5 * T, UP + 6 + d, y * T), (0, UP + 8 + d, y * T), (w(y) * .5 * T, UP + 6 + d, y * T), (w(y) * .93 * T, UP - 2 + d, y * T), ((w(y) + .30) * T, 66, y * T), ((w(y) + .42) * T, -14, y * T)]
        A, B = prof(a, 2), prof(b, -3); C = prof(b, 2)
        for k in range(8): col = (FOOT(a), RIM[1], lighter(c, -2), c, c, lighter(c, -2), RIM[1], FOOT(a))[k]; p.pane([A[k], A[k + 1], B[k + 1], B[k]], col, look=((k - 3.5) * .5, 1, -.05)); 1 < k < 6 and i < len(ys) - 2 and p.pane([B[k], B[k + 1], C[k + 1], C[k]], RIM[1], look=(0, .3, 1))
    p.part('planks'); y = -24.2
    while y > -28.5: d = R.uniform(.26, .36); p.board((R.uniform(-8, 8), UP - 2, (y - d / 2) * T), (3.0 * T + R.uniform(-20, 24), 9, d * T - 5), WOOD[R.randrange(3)], chamfer=2, turn=R.uniform(-2, 2)); y -= d
    for x, y, u in ((-1.75, -24.5, 250), (1.75, -24.5, 230), (-1.75, -27, 220), (1.75, -27, 240)): p.beam((x * T, -20, y * T), (x * T + R.uniform(-8, 8), u, y * T), 24, 24, WOOD[1], chamfer=4, ends=WOOD[0]); p.beam((x * T, UP + 34, y * T), (x * T + 2, UP + 52, y * T), 30, 30, WOOD[3])


# ================================================================ the eyes of the island
KEEP = [tuple(v) for v in offset(O, -.12)]
EYE = (3.75, 7.95); ER, LR, MR = 158, 170, 214
def eye_frame(q):
    d = np.array((q * .20, .72, -.68)); d /= np.linalg.norm(d); a = np.cross((0, 1, 0), d); a = a / np.linalg.norm(a) * -1; b = np.cross(d, a); b = b if b[1] > 0 else -b; E = np.array((q * EYE[0] * T, UP + 186, EYE[1] * T)); return E, d, a, b          # centre, where it looks, across, up


def knob(p, R):
    for q in (1, -1):
        E, d, a, b = eye_frame(q); M = E - d * 74; n = 18; p.part('knob'); L = []
        for u, r in ((UP + 2, 356), (UP + 14, 316), (UP + 50, 262), (UP + 96, 226)): L.append((u, r, 0))
        for t in (6, 22, 38, 54, 68, 80): L.append((M[1] + MR * math.sin(rad(t)), MR * math.cos(rad(t)), t))
        ring = [[(M[0] + r * (1 + (.035 if i % 2 else -.03) * (j < 6)) * math.sin(math.tau * (i + .5 * (j % 2)) / n), u + (5 * math.sin(i * 2.3 + j) if j else 0), M[2] + r * (1 + (.035 if i % 2 else -.03) * (j < 6)) * math.cos(math.tau * (i + .5 * (j % 2)) / n)) for i in range(n)] for j, (u, r, _) in enumerate(L)]
        def keep(v, j):                                                   # where it stands over the edge its flank goes down into the water
            return (v[0], (-14, 30, UP - 14, UP + 60)[j], v[2]) if j < 4 and not inside(v[0] / T, v[2] / T, KEEP) else v
        ring = [[keep(v, j) for v in r] for j, r in enumerate(ring)]; c = [BACK[6], KNOB[0], KNOB[0], KNOB[1], KNOB[1], KNOB[2], KNOB[2], KNOB[3], KNOB[4]]
        skin(p, ring + [[tuple(np.mean(ring[-1], 0) + (0, 5, 0))] * n], lambda j, k: lighter(c[min(j, 8)], (0, -1, 0, 1)[(k // 2 + j) % 4]), away=M - (0, 60, 0), loop=True)
        p.part('fold')                                                    # two heavy folds of skin round the lids
        for ph, w, up in ((66, 26, 8), (-60, 22, 6)):
            for k in range(12):
                f = lambda l, e, rr: tuple(E + rr * (math.cos(rad(l)) * (math.cos(rad(e)) * d + math.sin(rad(e)) * b) + math.sin(rad(l)) * a)); l0, l1 = -72 + 12 * k, -60 + 12 * k; s = math.copysign(1, ph)
                A = [f(l, ph - 9 * s, 172) for l in (l0, l1)]; B = [f(l, ph, 172 + w) for l in (l0, l1)]; C = [f(l, ph + 16 * s, 178 + w * .4) for l in (l0, l1)]
                p.pane([A[0], A[1], B[1], B[0]], KNOB[0], look=tuple(d - b * s)); p.pane([B[0], B[1], C[1], C[0]], KNOB[3], look=tuple(d + b * s))


def eyes(p, g):
    g.joint('still', None, (0, 0, 0))
    for q, n in ((1, 'e'), (-1, 'w')):
        E, d, a, b = eye_frame(q); f = lambda l, e, r: tuple(E + r * (math.cos(rad(l)) * (math.cos(rad(e)) * d + math.sin(rad(e)) * b) + math.sin(rad(l)) * a)); look = lambda *v: tuple(np.mean(v, 0) - E)
        p.part('ball', 'still'); LS, ES = [-78, -62, -48, -35, -23, -13, -5, 5, 13, 23, 35, 48, 62, 78], [-66, -52, -40, -29, -18, -7, 7, 18, 29, 40, 52, 66]
        def iris(i, k):
            l, e = (LS[k] + LS[k + 1]) / 2, (ES[i] + ES[i + 1]) / 2; r = math.hypot(l, e); return PUPIL if abs(l) < (11 if abs(e) < 24 else 6 if abs(e) < 42 else 0) else IRIS[0] if r < 24 else IRIS[1] if r < 38 else IRIS[2] if r < 50 else IRIS[3] if r < 62 else IRIS[4]
        skin(p, [[f(l, e, ER) for l in LS] for e in ES], iris, away=E)
        for s, m in ((1, 'up'), (-1, 'lo')):
            j = f'{m}{n}'; g.joint(j, 'still', tuple(E)); p.part('lid', j); LS2 = list(range(-80, 81, 16)); ES2 = [0, 5, 20, 38, 56, 74]; sag = lambda l: -13 * math.cos(rad(l)) ** 1.5          # the line of the lids hangs down: asleep
            h_ = lambda l, e: f(l, sag(l) * (1 - e / 74) + s * e, LR + (6 if e == 5 else 0)); up_, lo_ = (LASH, LID, LIDD, LID, LIDD), (LASH, LIDD, LID, LIDD, LIDD)
            skin(p, [[h_(l, e) for l in LS2] for e in ES2], lambda i, k, c=up_ if s > 0 else lo_: c[i], away=E)
    from osrskit.rig import euler
    def turn(q, deg_):
        E, d, a, b = eye_frame(q); w = rad(deg_); C = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]]); return euler(np.eye(3) + math.sin(w) * C + (1 - math.cos(w)) * C @ C)
    E, d, a, b = eye_frame(1); sign = 1 if np.cross(a, d) @ b > 0 else -1                  # which way about `a` carries d toward b
    def pose(o, late=0.):
        r = {}
        for q, n in ((1, 'e'), (-1, 'w')): x = max(0., min(1., o + (late if q < 0 else 0))); E, d, a, b = eye_frame(q); sg = 1 if np.cross(a, d) @ b > 0 else -1; r['up' + n] = turn(q, sg * 66 * x); r['lo' + n] = turn(q, -sg * 46 * x)
        return r
    g.sampled('asleep', lambda t: pose(curve((0, 0), (700, 0), (706, .10), (716, .04), (724, .13), (744, 0))(t)), 800, 1, loop=True) if False else None
    K = {0: {}, 640: {}, 648: pose(.10), 656: pose(.04), 664: pose(.15), 684: pose(.02), 700: {}}; hold = [640, 8, 8, 8, 20, 16, 100]; g.clip('asleep', 800, K, True, hold, 'hold')          # the lids stir once in sixteen seconds
    op = curve((0, 0), (8, .16), (18, .12), (34, .80), (44, 1.0), (52, .95)); g.clip('open', 160, {**{t: pose(op(t), .0) for t in range(0, 56, 2)}, 56: pose(.95)}, False, [2] * 28 + [104], 'hold', loop_frames=1)
    cl = curve((0, .95), (40, .60), (70, .66), (150, .22), (175, .26), (240, 0)); g.clip('shut', 320, {**{t: pose(cl(t)) for t in range(0, 240, 5)}, 240: {}}, False, [5] * 48 + [80], 'hold', loop_frames=1)


# ================================================================ the water, and what floats on it
def black(p):
    p.part('black'); E = [offset(O, d) for d in (.2, 1.6, 3.2)]
    for a, b, c in zip(E, E[1:], BLACK): p.band(pts(a, 2), pts(b, 2), c)
    far = [(19.5 * math.sin(math.atan2(x, y)), 19.5 * math.cos(math.atan2(x, y))) for x, y in E[-1]]; mid = [((a + c) / 2, (b + d) / 2) for (a, b), (c, d) in zip(E[-1], far)]
    p.band(pts(E[-1], 2), pts(mid, 2), BLACK[1]); p.band(pts(mid, 2), pts(far, 2), BLACK[2])


def reach(p, R):
    """the river behind the landing: black water between two walls of the same stone, and the first two who waited"""
    p.part('black')
    for k in range(7): p.pane([(-7.4 * T, 1, (-18 - 2 * k) * T), (7.4 * T, 1, (-18 - 2 * k) * T), (7.4 * T, 1, (-20 - 2 * k) * T), (-7.4 * T, 1, (-20 - 2 * k) * T)], BLACK[1])
    p.part('cave'); xs = lambda k: 6.3 + .34 * math.sin(k * .9) + (.12 if k % 2 else -.12)
    for s in (-1, 1):
        for k0 in range(0, 24, 6):
            G = [[(s * (xs(k) + d + (.9 * max(0, 3 - k) if k < 3 else 0)) * T, u, (-17.4 - .56 * k) * T) for k in range(k0, k0 + 8)] for u, d in ((-12, -.35), (34, -.42), (60, -.05), (170, 0), (300, .12), (430, .22), (560, .42), (700, 1.3))]; skin(p, G, lambda j, k: WALL[min(5, max(0, j - 1 + (1 if (k + k0) % 2 else 0) + (1 if math.sin((k + k0) * 1.3) > .5 else 0)))], look=lambda v, s=s: (-s, .1, 0))
    p.part('spire')
    for _ in range(40):
        s = R.choice((-1, 1)); x, z = s * R.uniform(3.6, 6.0) * T, R.uniform(-30, -17) * T; hi = R.choice((40, 60, 90, 140)) * R.uniform(.7, 1.1); w = hi * R.uniform(.22, .34) + 8; a = R.uniform(0, 6); p.solid([[(x + w * f * math.sin(math.tau * i / 6 + a), hi * u, z + w * f * math.cos(math.tau * i / 6 + a)) for i in range(6)] for u, f in ((-.05, 1.2), (.25, .72), (.62, .42), (1, .1))], lambda b, i: (WALL[2], WALL[1], WALL[0])[b], bottom=False, top=WALL[0])
    for x, y, f, hi in ((-3.3, -22.2, 38, 270), (3.4, -23.4, -30, 250), (4.6, -20.4, -60, 290), (-4.5, -26.0, 70, 260)): waiter(p, x, y, f, hi, hi * .27, R)


def glow(p, g):
    g.joint('still', None, (0, 0, 0)); p.part('glow', 'still').glow('glow', 0); D = [.06, .58, .80, 1.04, 1.32, 1.64, 2.02, 2.44, 2.95]; w = [1 + .16 * math.sin(k * .55) + .10 * math.sin(k * 1.15 + 1) for k in range(N)]
    L = [[((o[0] + (e[0] - o[0]) * w[k]) * T, 5, (o[1] + (e[1] - o[1]) * w[k]) * T) for k, (o, e) in enumerate(zip(O, offset(O, d)))] for d in D]
    for a, b, c in zip(L, L[1:], GLOW):
        for k in range(N):
            j = (k + 1) % N
            if (O[k][1] + O[j][1]) / 2 < -11.2: continue
            p.pane([a[k], a[j], b[j], b[k]], c)
    g.clip('idle', 120, {0: {}}, True, [120], 'hold'); f = curve((0, 0), (14, .55), (30, .80)); g.clip('low', 200, {t: {'glow.fade': f(t)} for t in range(0, 34, 3)}, False, [3] * 11 + [167], 'hold', loop_frames=1)
    f2 = curve((0, 0), (60, .1), (420, .996)); g.clip('away', 480, {t: {'glow.fade': f2(t)} for t in range(0, 426, 6)}, False, [6] * 70 + [60], 'hold', loop_frames=1)


def lamp(p, x, y, r, R, tag):
    """a dish of bark, a stump of wax, a flame: what they set afloat for one who had died"""
    s = R.uniform(0, 6); ring = lambda u, q, n=6: [(x + q * math.sin(math.tau * k / n + s), u, y + q * math.cos(math.tau * k / n + s)) for k in range(n)]
    p.part('dish', tag); p.glow('wood', 0); p.solid([ring(4, r * .55), ring(13, r), ring(9, r * .8)], [DISHD, DISH], bottom=False, top=DISHD); p.solid([ring(8, r * .34, 5), ring(8 + r * .9, r * .28, 5)], [WAX], bottom=False, top=WAX)
    p.part('flame', tag + 'f'); p.glow('fire', 0); p.tongue((x, 8 + r * .9, y), (x, 8 + r * 2.5, y), r * .36, FLAME, n=4, belly=.3)


def lamps(R):
    """[(sector, x, y, r)]: hundreds came; they lie against its edge, thick in the hollows behind the wings, thinner outward"""
    o = []; near = lambda x, y, r: any(math.hypot(x - a, y - b) < (r + c) * 1.15 for _, a, b, c in o)
    for _ in range(9000):
        k = R.randrange(N); x, y = O[k]
        if y < -11 or len(o) > 300: continue
        d = .74 + abs(R.gauss(0, .55)); e = offset(O, d)[k]; r = R.choice((14, 17, 20, 24)); a, b = e[0] * T + R.uniform(-40, 40), e[1] * T + R.uniform(-40, 40)
        if inside(a / T, b / T, offset(O, .62)) or near(a, b, r): continue
        o.append((int(((math.degrees(math.atan2(a, b)) + 360 + 22.5) % 360) // 45), a, b, r))
    return o


def lamp_piece(p, g, L, sec, R):
    """the lamps of one eighth: they ride on the water, burn low when he stands up, and go when he is dead"""
    import collections
    G = 4; cx, cy = np.mean([q[1] for q in L]), np.mean([q[2] for q in L]); g.joint('all', None, (cx, 4, cy))
    for i in range(G): g.joint(f'r{i}', 'all', (cx, 4, cy)); g.joint(f'r{i}f', f'r{i}', (cx, 26, cy))
    for i, (_, x, y, r) in enumerate(L): lamp(p, x, y, r, R, f'r{i % G}')
    bob = lambda t, i: (0, 2.2 * math.sin(math.tau * (t / 128 + i / G)), 0); fl = lambda t, i: 1 + .16 * math.sin(math.tau * (t * 4 / 128 + i * .31)) + .1 * math.sin(math.tau * (t * 7 / 128 + i * .47))
    def pose(t, k=1., mv=None):
        q = {}
        for i in range(G): q[f'r{i}.move'] = tuple(a + b for a, b in zip(bob(t, i), mv(i) if mv else (0, 0, 0))); q[f'r{i}f.scale'] = (1, max(.05, k * fl(t, i)), 1)
        return q
    g.sampled('idle', pose, 128, 4); lo = curve((0, 1), (10, .45), (24, .12)); g.clip('low', 200, {t: pose(t, lo(t)) for t in range(0, 28, 2)}, False, [2] * 13 + [174], 'hold', loop_frames=1)
    n = math.hypot(cx, cy); ux, uy = cx / n, cy / n; go = curve((0, 0), (60, .02), (520, 1)); fa = curve((330, 0), (520, .996))
    def off(t): return {**pose(t, 1, lambda i: (ux * go(t) * (430 + 90 * i), 0, uy * go(t) * (430 + 90 * i))), 'wood.fade': fa(t), 'fire.fade': fa(t)}
    g.clip('away', 600, {t: off(t) for t in range(0, 525, 5)}, False, [5] * 104 + [80], 'hold', loop_frames=1)


# ================================================================ those who waited, and the cave
def waiter(p, x, y, face, high, wide, R, dark=0):
    """One who waited: the hood and cloak of dripstone. The same outline as his: cowl, sloping shoulders, a hem in folds; under the hood nothing."""
    s, c = math.sin(rad(face)), math.cos(rad(face)); W = lambda a, u, f: (x * T + a * c + f * s, u, y * T - a * s + f * c); n = 14; ph = R.uniform(0, 6); bow = R.uniform(.10, .19)
    rows = [(-.03, 1.18, 1.10, 0), (.03, 1.0, .95, 0), (.14, .84, .80, .01), (.30, .74, .68, .03), (.46, .72, .60, .06), (.58, .70, .53, .09), (.67, .56, .47, .13), (.735, .39, .40, .17), (.80, .40, .46, .21), (.87, .38, .46, .245), (.935, .27, .34, .26), (.985, .10, .13, .25)]; L = []
    for f, a, b, q in rows:
        k = .15 * max(0, 1 - f * 1.35); L.append([W(wide * a * math.sin(math.tau * i / n) * (1 + k * math.sin(i * 2.7 + ph)), high * f, wide * b * math.cos(math.tau * i / n) * (1 + k * math.sin(i * 2.7 + ph)) + high * q * bow * 7) for i in range(n)])
    H = [lighter(q, -dark) for q in HOOD]; lit = lambda i: math.sin(i * 2.7 + ph) > .1
    p.part('waiter'); p.solid(L, lambda b, i: H[3] if b < 1 else H[2] if b < 2 and not lit(i) else (H[1] if lit(i) else H[2]) if b < 6 else H[0] if b in (7, 8, 9) else H[1], bottom=False, top=H[1])
    z = lambda f, q, b: high * q * bow * 7 + wide * b; e = [(-.17, .75, .175, .33), (-.22, .815, .215, .36), (-.15, .89, .25, .335), (0, .94, .26, .29), (.15, .89, .25, .335), (.22, .815, .215, .36), (.17, .75, .175, .33), (0, .705, .155, .36)]
    v = [W(wide * a, high * f, z(f, q, b) + wide * .19) for a, f, q, b in e]; p.pane(v, HOLLOW, look=(s, .1, c))
    for i in range(7): a, b = np.array(v[i]), np.array(v[i + 1]); f = np.array((s, -.25, c)) * 8; m = np.mean(v, 0); a2, b2 = a + (a - m) * .13, b + (b - m) * .13; p.pane([tuple(a2 + f), tuple(b2 + f), tuple(b2 + (b - m) * .10 - f * 6), tuple(a2 + (a - m) * .10 - f * 6)], H[0], look=tuple(a + b - 2 * m))
    for sd in (-1, 1):                                                    # sleeves, the hands folded in them
        p.stone(W(sd * wide * .62, high * .55, high * .09 * bow * 7), W(sd * wide * .08, high * .44, high * .07 * bow * 7 + wide * .62), wide * .34, wide * .36, wide * .24, wide * .30, up=(0, 1, 0), cols=[H[0], H[1], H[2], H[3]], edge=4, rnd=R, rough=3)


def waiters(p, R):
    E = offset(O, 1.0); o = []
    for t, d, hi in ((0, 15.0, 400), (9, 15.6, 340), (-10, 15.7, 350), (24, 15.9, 430), (31, 16.6, 360), (-25, 16.0, 420), (-34, 16.7, 370), (47, 16.6, 400), (55, 17.0, 330), (-49, 16.7, 390), (-57, 17.1, 340), (72, 17.0, 420), (-73, 17.1, 410), (91, 17.2, 360), (-92, 17.2, 370), (108, 15.4, 330), (116, 14.6, 290), (-109, 15.4, 330), (-117, 14.5, 290), (130, 13.4, 310), (138, 14.0, 250), (-131, 13.4, 300), (-139, 14.1, 250), (152, 13.6, 250), (-153, 13.8, 250)):
        x, y = d * math.sin(rad(t)), d * math.cos(rad(t)); f = math.degrees(math.atan2(-x, -y)); waiter(p, x, y, f + R.uniform(-9, 9), hi, hi * .27, R, dark=2 if d > 16.4 else 0)
    for t, hi in ((16, 640), (-17.5, 660), (39.5, 690), (-42, 670), (63.5, 640), (-65, 690), (82, 660), (-83, 640), (100, 640), (-101, 660), (123, 560), (-124, 580)):          # the first who waited: the cave has all but taken them
        d = 18.35; x, y = d * math.sin(rad(t)), d * math.cos(rad(t)); waiter(p, x, y, math.degrees(math.atan2(-x, -y)), hi, hi * .25, R, dark=7)


def cave(p, R):
    """The wall: curtains of flowstone in folds, like cloaks hung side by side; a plinth, tongues of paint, the top lost in the dark."""
    m = 150; p.part('cave'); r_ = lambda k: 18.4 + .55 * math.sin(k * math.tau / m * 9 + 1) + .28 * math.sin(k * math.tau / m * 23) + (.24 if k % 2 else -.20); U = [(-12, -.35), (34, -.42), (60, -.05), (170, .0), (300, .12), (430, .22), (560, .42), (700, 1.6)]
    J = [[R.uniform(-22, 22) if 1 < j < 7 else 0 for j in range(8)] for _ in range(m)]; q = lambda k, j: at(360 * (k % m) / m, r_(k % m) + U[j][1] + .05 * math.sin(k * 3.1 + j), U[j][0] + J[k % m][j])
    for k0_ in range(0, m, 6):                                             # arcs of six folds, each one smooth skin
        t = 360 * (k0_ + 3) / m
        if abs(t - 180) < 19: continue
        G = [[q(k, j) for k in range(k0_, k0_ + 7)] for j in range(8)]; skin(p, G, lambda j, k: WALL[min(5, max(0, j - 1 + (1 if (k + k0_) % 2 else 0) + (1 if math.sin((k + k0_) * 1.3) > .5 else 0)))], look=lambda v: (-v[0], 60, -v[2]))
    p.part('spire')
    for _ in range(170):
        t = R.uniform(0, 360); r = R.uniform(16.6, 18.1)
        if abs(t - 180) < 17: continue
        x, _, z = at(t, r); hi = R.choice((40, 60, 90, 140)) * R.uniform(.7, 1.2); w = hi * R.uniform(.22, .34) + 8; s = R.uniform(0, 6); L = [[(x + w * f * math.sin(math.tau * i / 6 + s) * R.uniform(.9, 1.1), hi * u, z + w * f * math.cos(math.tau * i / 6 + s)) for i in range(6)] for u, f in ((-.05, 1.2), (.25, .72), (.62, .42), (1, .1))]; p.solid(L, lambda b, i: (WALL[2], WALL[1], WALL[0])[b], bottom=False, top=WALL[0])


def fares(p, R):
    """What they brought to pay him with: four heaps of coin where the tail begins, beside the way in; nobody ever took them. Not along the edge: small heaps read as fallen leaves."""
    p.part('coin')
    for x, y, cr in ((2.75, -7.9, 66), (-2.85, -7.3, 78), (-2.35, -9.1, 48), (2.3, -9.3, 40)):
        hi = cr * .62
        s0 = R.uniform(0, 6); p.solid([[(x * T + cr * f * math.sin(math.tau * j / 7 + s0) * R.uniform(.85, 1.1), FL + 6 + u * hi, y * T + cr * f * math.cos(math.tau * j / 7 + s0)) for j in range(7)] for u, f in ((0, 1), (.55, .62), (1, .12))], [COIN[2], COIN[0]], bottom=False, top=COIN[1])
        for i in range(int(cr * 1.3)):
            a, f = R.uniform(0, 6.3), R.random() ** .6 * 1.12; r = cr * f; cx, cy = x * T + r * math.sin(a), y * T + r * math.cos(a); u = FL + 8 + hi * max(0, 1 - f * 1.05); q = R.uniform(5.5, 7.5); s = R.uniform(0, 1); ta = max(0, 1 - f) * 0 + (hi / cr * .8 if f < .95 else .1); g = lambda f_, e: [(cx + q * f_ * math.sin(math.tau * j / 6 + s), u + e - q * ta * math.cos(math.tau * j / 6 + s - a), cy + q * f_ * math.cos(math.tau * j / 6 + s)) for j in range(6)]
            c = COIN[R.randrange(3)]; p.solid([g(1, 0), g(.94, 3)], [COIN[2]], bottom=False, top=c)
