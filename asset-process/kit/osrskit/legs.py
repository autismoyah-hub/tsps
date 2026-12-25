"""Real legs by name, and a measure of legs. Read off 48 plain animals of one and two tiles (hoof 12, paw 13, claw 6, insect 10, bird 7; craft/creature.md "Legs: name the kind").
What they share, whatever the animal: FEW CORNERS from the foot to the belly, not only at the shank (4 to 7, the middle one 5.5; ours had 8); the two longest sides of a cut take four tenths
of its round (ours not three), so one plane runs down the leg unbroken from joint to joint; hardly ever a ring of points at one height (.08 of them; ours .46), because the knee's front
corner stands higher than its back one; nothing between two joints; a knee, a hock, a fetlock WIDER than the bone under it. Three or four tones on a leg; ours had six. The number of faces, and how unlike fore and hind are, were like ours already.

    s.leg('hoof', (24,112,-50), (22,0,-52), start=s.opening(1, cuts, 2, 2), col=GREY, foot=HORN, labels=('thigh','shank','hoof'))
    s.leg('hoof', (27,120,62), (22,0,70), hind=True, ...)          s.leg('insect', hip, knee, foot, ...)          s.leg('bird', (12,60,4), (12,0,0), skin=ORANGE)

A profile: rows from the foot up, (height as a share of the free leg, half width, half depth, how far back of the straight line, how much higher the front corner stands, form of the cut), all in shares of the free leg:
sole to belly for legs that stand under the body, hip to toe for those that stand out."""
import math
import numpy as np

# forms of a cut: (x outward, y forward), filling -1..1 both ways
FORM = dict(
    box=[(-.62, 1), (.8, .94), (1, -.86), (-1, -1)],                              # deer, antelope: a flat front, a flat outside
    edge=[(0, 1), (1, .08), (.06, -1), (-1, -.05)],                               # cow, alpaca, goat, fox: a corner in front, one outside
    kite=[(-.1, 1), (1, .22), (.72, -.7), (-.2, -1), (-.95, .1)],                 # a cat's or a dog's arm: five
    six=[(-.12, 1), (.93, .42), (1, -.42), (.05, -1), (-.86, -.5), (-.95, .38)],  # its root and wrist
    pad=[(-.25, 1), (.62, .9), (1, -.1), (.72, -1), (-.74, -.95), (-.96, .45)],   # the paw on the ground: three planes in front, square behind; its corners stand under those of `six`
    tri=[(.1, 1), (.95, -.8), (-1, -.72)],                                        # scarab, mantis, roach, crow: an edge on top, a flat under it
    five=[(-.3, 1), (.85, .7), (1, -.5), (-.1, -1), (-1, .1)])

LEG = {
    ('hoof', 0): [(0, .078, .088, -.022, 0, 'box'), (.075, .06, .06, 0, .012, 'box'), (.125, .074, .076, .008, .022, 'box'), (.19, .048, .05, .014, .0, 'box'), (.425, .047, .053, .012, .012, 'box'),
                  (.505, .066, .073, -.004, .03, 'box'), (.575, .055, .062, -.002, .0, 'box'), (.82, .078, .092, -.012, .03, 'box'), (1, .108, .14, -.02, .06, 'box')],
    ('hoof', 1): [(0, .07, .08, -.03, 0, 'box'), (.075, .054, .056, -.006, .012, 'box'), (.125, .064, .07, .016, .022, 'box'), (.19, .043, .046, .036, .0, 'box'), (.40, .046, .058, .098, -.015, 'box'),
                  (.475, .053, .088, .124, -.05, 'box'), (.56, .05, .078, .10, -.01, 'box'), (.75, .076, .135, .03, .03, 'box'), (1, .11, .21, -.045, .07, 'box')],
    ('paw', 0): [(0, .118, .15, -.078, 0, 'pad'), (.11, .106, .125, -.022, -.018, 'pad'), (.19, .108, .12, .0, .0, 'six'), (.235, .098, .112, .024, .028, 'kite'), (.56, .10, .132, .02, .02, 'kite'), (.80, .118, .165, .008, .03, 'kite'), (1, .138, .205, -.01, .05, 'six')],
    ('paw', 1): [(0, .10, .135, -.08, 0, 'pad'), (.095, .09, .112, -.024, -.018, 'pad'), (.165, .09, .10, .0, .0, 'kite'), (.19, .076, .08, .035, .015, 'kite'), (.34, .067, .092, .105, -.015, 'edge'),
                 (.415, .071, .115, .13, -.05, 'edge'), (.51, .068, .108, .10, .0, 'edge'), (.74, .092, .165, .01, .03, 'kite'), (1, .125, .235, -.055, .06, 'six')],
    # legs that stand out: share along hip, knee, foot from the tip; the knee lies where the way turns
    ('insect', 0): [(.03, .02, .012, 0, 0, 'tri'), (.12, .02, .019, 0, .01, 'tri'), (.5, .029, .034, 0, .0, 'tri'), (.565, .036, .038, 0, .02, 'tri'), (.62, .031, .032, 0, 0, 'tri'), (.8, .04, .046, 0, .01, 'tri'), (1, .052, .06, 0, .02, 'tri')],
    ('insect', 1): [(.03, .02, .012, 0, 0, 'tri'), (.11, .02, .02, 0, .01, 'tri'), (.52, .03, .036, 0, .0, 'tri'), (.58, .037, .041, 0, .02, 'tri'), (.64, .033, .036, 0, 0, 'tri'), (.84, .05, .058, 0, .01, 'tri'), (1, .055, .064, 0, .02, 'tri')],
    ('claw', 0): [(.05, .078, .036, 0, 0, 'five'), (.18, .062, .055, 0, .01, 'five'), (.44, .076, .082, 0, .0, 'five'), (.54, .09, .096, 0, .03, 'five'), (.64, .082, .088, 0, 0, 'five'), (.84, .115, .125, 0, .02, 'five'), (1, .15, .16, 0, .03, 'five')],
    ('claw', 1): [(.05, .078, .036, 0, 0, 'five'), (.19, .06, .055, 0, .01, 'five'), (.46, .078, .09, 0, .0, 'five'), (.55, .092, .104, 0, .03, 'five'), (.64, .09, .10, 0, 0, 'five'), (.82, .135, .15, 0, .02, 'five'), (1, .16, .19, 0, .03, 'five')],
    ('bird', 0): [(.03, .05, .06, .0, 0, 'edge'), (.09, .042, .05, .012, .01, 'edge'), (.16, .034, .042, .02, 0, 'edge'), (.44, .033, .042, .05, -.02, 'edge'), (.50, .05, .065, .055, -.03, 'edge'), (.60, .085, .11, .035, .02, 'kite'), (.82, .125, .17, .0, .03, 'kite'), (1, .15, .22, -.03, .05, 'kite')]}
JOINT = dict(hoof=(.505, .125), paw=(.415, .15), insect=(.565, .10), claw=(.54, .15), bird=(.5, .10))          # where the shank begins and where the foot does
SHOD = dict(hoof=.08, paw=.16, insect=.09, claw=.13, bird=.1)                                                # below this the foot's own paint
REAL = dict(corners=(4, 5.5, 7.5), flat=(.35, .39, .51), ringed=(0, .08, .47))                                # tenth, middle, ninetieth of the 48


def build(s, kind, *way, start=None, hind=False, thick=1., col=0, back=None, foot=None, sole=None, skin=None, labels=None, form=None, toes=None, end=True, bends=None):
    """See Skin.leg."""
    rows = LEG.get((kind, int(hind))) or LEG[kind, 0]; way = [np.array(p, float) for p in way]; q = 1 if np.mean([p[0] for p in way]) >= -.01 else -1; out = kind in ('insect', 'claw'); R = []; form = form or {}
    back = col if back is None else back; foot = col if foot is None else foot; sole = foot if sole is None else sole; knee, ankle = JOINT[kind]; skin = skin if skin is not None else col
    if labels is not None and not callable(labels) and not isinstance(labels, (list, tuple)): labels = [labels] * 3
    rows0 = rows
    if bends: rows = [(float(np.interp(r[0], (0, ankle, knee, 1), (0, bends[1], bends[0], 1))), *r[1:]) for r in rows]          # where the skeleton that carries it bends
    lab = labels if callable(labels) else lambda u: None if labels is None else labels[0] if u > knee + .02 else labels[1] if u > ankle + .02 else labels[2]
    if not out:
        top, low = way[0], way[-1]; T = abs(top[1] - low[1]); hang = [low + (top - low) * u + np.array([0, 0, b * T * (thick if u < ankle else 1)]) for u, _, _, b, _, _ in rows]          # straight from sole to belly, and the joints fore and aft of it
        for (u, w, d, b, t, f), c, r0 in zip(rows, hang, rows0):
            if f == 'box' and form == 'edge': f = 'edge'
            R.append([s.v(c[0] + q * x * w * T * thick, max(low[1], c[1] + (t * y * T if u else 0)), c[2] - y * d * T * thick, label=lab(r0[0])) for x, y in FORM[f]])
    else:
        assert len(way) > 2, f"{kind}: hip, knee, foot"; W = way[::-1]; seg = [np.linalg.norm(b - a) for a, b in zip(W, W[1:])]; T = sum(seg); kn = seg[0] / T; warp = lambda u: np.interp(u, (0, knee, 1), (0, kn, 1)) * T
        def at(d):
            for a, b, l in zip(W, W[1:], seg):
                if d <= l + 1e-6: return a + (b - a) * d / l
                d -= l
            return W[-1]
        g = np.array([q * .3, 1., 0])                                             # the edge starts on top and is carried along without a twist: on top of the thigh, outside on the shank
        for (u, w, d, b, t, f), r0 in list(zip(rows, rows0))[::-1]:
            x0 = warp(u); c = at(x0); a = at(min(T, x0 + .05 * T)) - at(max(0, x0 - .05 * T)); a /= np.linalg.norm(a); g = g - a * (g @ a); g /= np.linalg.norm(g); o = np.cross(g, a) * q
            R.insert(0, [s.v(*(c + o * x * w * T * thick + g * y * d * T * thick + a * t * y * T), label=lab(r0[0])) for x, y in FORM[f]])
    def paint(u, k, n):
        c = foot if u < SHOD[kind] else skin if kind == 'bird' and u < knee else col; return back if c == col and back != col and k == (n // 2 if n > 3 else 1) else c
    turn = lambda A, B: A if q > 0 else B
    for i in range(len(rows) - 1, 0, -1):                                          # from the belly down
        a, b = R[i], R[i - 1]; u = (rows0[i][0] + rows0[i - 1][0]) / 2; n = len(a)
        if len(b) == n:
            for k in range(n): j = (k + 1) % n; s.quad(*turn((a[k], a[j], b[j], b[k]), (a[j], a[k], b[k], b[j])), paint(u, k, n), (k + i) % 2)
        else: s.bridge(a, b, paint(u, 0, n))
    if start is not None: s.bridge(start, R[-1], col)
    if not out and kind != 'bird':
        if end: s.cap(turn(R[0], R[0][::-1]), sole)
        if kind == 'paw' and toes:                                                 # a bear's, a hippo's, a rodent's: nails or toes that stand out of the front of the paw (a cat shows none)
            r = np.array([s.P[v] for v in R[0]], float); fz = r[:, 2].min(); mx = (r[:, 0].min() + r[:, 0].max()) / 2; hw = (r[:, 0].max() - r[:, 0].min()) / 2; W_ = hw * .9 / len(toes); lb = lab(0)
            for i, a in enumerate(toes):
                m = math.radians(a); cx = mx + q * hw * .78 * (2 * i / max(1, len(toes) - 1) - 1) if len(toes) > 1 else mx; bz = fz + .035 * T * thick + abs(cx - mx) * .35; tip = (cx + q * math.sin(m) * .07 * T * thick, way[-1][1], bz - .085 * T * thick * math.cos(m))
                p = [s.v(cx, way[-1][1] + .085 * T, bz, label=lb, new=True), s.v(cx + W_, way[-1][1], bz, label=lb, new=True), s.v(cx - W_, way[-1][1], bz, label=lb, new=True), s.v(*tip, label=lb, new=True)]
                s.tri(p[1], p[0], p[3], sole); s.tri(p[0], p[2], p[3], sole); s.tri(p[2], p[1], p[3], sole); s.tri(p[0], p[1], p[2], sole)
    else:                                                                          # toes: flat wedges, each of three faces and a base
        r = np.array([s.P[v] for v in R[0]], float); c = r.mean(0); L = {'insect': .10, 'claw': .17, 'bird': .3}[kind] * T; fw = way[-1] - way[-2] if out else np.array([0, 0, -1.]); fw[1] = 0; l = np.linalg.norm(fw); fw = fw / l if l > 1e-6 else np.array([q * 1., 0, 0])
        if kind == 'claw': fw = fw * .5 + np.array([q * .25, 0, -.8]); fw /= np.linalg.norm(fw)
        A = toes if toes is not None else {'insect': (-16, 20), 'claw': (-38, -8, 24, 52), 'bird': (-34, 0, 34, 180)}[kind]; w = {'insect': .013, 'claw': .026, 'bird': .035}[kind] * T * thick; g0 = way[-1][1]; H = max(3., (c[1] - g0) * (1.15 if kind != 'insect' else 1))
        for a in A:
            m = math.radians(a) * q; d = np.array([fw[0] * math.cos(m) - fw[2] * math.sin(m), 0, fw[0] * math.sin(m) + fw[2] * math.cos(m)]); o = np.array([-d[2], 0, d[0]]); k = L * (.55 if abs(a) > 90 else 1 - .12 * (abs(a) > 25)); base = np.array([c[0], g0, c[2]]) - d * w * .6; lb = lab(0)
            p = [s.v(*(base + np.array([0, H, 0])), label=lb, new=True), s.v(*(base + o * w * 1.25), label=lb, new=True), s.v(*(base - o * w * 1.25), label=lb, new=True), s.v(*(base + d * k), label=lb, new=True)]
            s.tri(p[0], p[1], p[3], foot); s.tri(p[2], p[0], p[3], foot); s.tri(p[1], p[2], p[3], sole); s.tri(p[1], p[0], p[2], foot)
        if end: s.cap(turn(R[0], R[0][::-1]), sole)
    s.loops += R; return R[::-1]
