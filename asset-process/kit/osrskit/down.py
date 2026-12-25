"""Bodies on the floor: `lay` finds how anything lies (a sheet, a torso on arms, a wing, a dead beast), `fall4` is the death of a four-legged one (rig.fall calls it).
45 real deaths on four legs, measured by region and sorted by how they go down: craft/motion.md."""
import math
import numpy as np


class Body:
    """The skin as the search needs it: points, seams between joints, and enough points and faces to tell when a part goes into another one."""
    def __init__(s, rig, skin, joints=None, points=420, faces=640):
        from .rig import rot; s.R, s.rot = rig, rot; s.J = list(rig.J); s.n = {j: i for i, j in enumerate(s.J)}; own = {str(l): s.n[j] for j, d in rig.J.items() for l in d['own']}; L = np.array([own.get(str(l), -1) for l in skin.L])
        keep = L >= 0
        if joints is not None: keep &= np.isin(L, [s.n[j] for j in joints])
        P = np.array(skin.P, float); used = np.zeros(len(P), bool); F = np.array([f[:3] for f in getattr(skin, 'F', ())], int).reshape(-1, 3); used[F.ravel()] = True; keep &= used if len(F) else True; new = np.cumsum(keep) - 1; s.P, s.L = P[keep], L[keep]; F = new[F[keep[F].all(1)]] if len(F) else F
        s.O = np.array([rig.J[j]['pivot'] for j in s.J], float); s.par = [s.n.get(rig.J[j]['parent'], -1) for j in s.J]; s.size = float(max(np.ptp(s.P, axis=0))); s.tall = float(np.ptp(s.P[:, 1])); s.F = F
        E = np.unique(np.sort(np.vstack((F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]])), 1), axis=0) if len(F) else np.zeros((0, 2), int); s.E = E[s.L[E[:, 0]] != s.L[E[:, 1]]]; s.E0 = np.linalg.norm(s.P[s.E[:, 0]] - s.P[s.E[:, 1]], axis=1)
        rng = np.random.default_rng(5); some = lambda n, k: np.arange(n) if n <= k else np.sort(rng.choice(n, k, False)); one = np.flatnonzero((s.L[F] == s.L[F[:, :1]]).all(1)) if len(F) else np.zeros(0, int); s.A = some(len(s.P), points); s.B = F[one[some(len(one), faces)]] if len(one) else F
        s.AL, s.BL = s.L[s.A], s.L[s.B[:, 0]] if len(s.B) else np.zeros(0, int); T = s.P[s.B]; s.far = np.linalg.norm(T - T.mean(1)[:, None], axis=2).max(1) if len(s.B) else np.zeros(0)
        kin = lambda a, b: a == b or s.par[a] == b or s.par[b] == a; s.ok = np.ones((len(s.A), len(s.B)), bool)
        for a in set(s.AL.tolist()):
            for b in set(s.BL.tolist()):
                if a == b: s.ok[np.ix_(s.AL == a, s.BL == b)] = False
                elif kin(a, b): h = s.O[a if s.par[a] == b else b]; i = np.flatnonzero(s.AL == a); s.ok[np.ix_(i[np.linalg.norm(s.P[s.A[i]] - h, axis=1) < .16 * s.size], s.BL == b)] = False
        s.deep0 = np.zeros(len(s.A)); s.deep0 = s.deep(s.P)

    def frames(s, pose):
        """(turns, places) of every joint."""
        M, t = np.zeros((len(s.J), 3, 3)), np.zeros((len(s.J), 3))
        for i, j in enumerate(s.J):
            A = s.rot(*pose[j]) if j in pose else np.eye(3); o = s.O[i]; v = o - A @ o; m = pose.get(j + '.move')
            if m is not None: v = v + np.asarray(m, float)
            p = s.par[i]
            if p < 0: M[i], t[i] = A, v
            else: M[i], t[i] = M[p] @ A, M[p] @ v + t[p]
        return M, t

    def points(s, pose): M, t = s.frames(pose); return np.einsum('nij,nj->ni', M[s.L], s.P) + t[s.L]

    def deep(s, Q):
        """How far each sample point is inside another part, beyond what it is at rest."""
        if not len(s.B): return np.zeros(len(s.A))
        T = Q[s.B]; C = T.mean(1); N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); N /= np.maximum(1e-9, np.linalg.norm(N, axis=1))[:, None]; X = Q[s.A]; D2 = (X * X).sum(1)[:, None] + (C * C).sum(1)[None] - 2 * X @ C.T; D2[~s.ok] = 1e12; k = D2.argmin(1); r = np.arange(len(X)); d = np.sqrt(np.maximum(0, D2[r, k])); v = ((X - C[k]) * N[k]).sum(1) * s.out()
        return np.maximum(0, np.where((v < 0) & (d < 1.6 * s.far[k] + .02 * s.size), -v, 0) - s.deep0 - .008 * s.size)

    def out(s):
        """+1 when the faces of this skin are wound outward."""
        if not hasattr(s, '_out'): T = s.P[s.F]; s._out = 1. if ((T.mean(1) - s.P.mean(0)) * np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])).sum() > 0 else -1.
        return s._out

    def stretch(s, Q): return np.abs(np.linalg.norm(Q[s.E[:, 0]] - Q[s.E[:, 1]], axis=1) - s.E0) / np.maximum(s.E0, .06 * s.size) if len(s.E) else np.zeros(1)


def mirrored(j):
    """The joint on the other side: a name that ends in L, or L before a number."""
    import re; m = re.fullmatch(r'(.*)L(\d*)', j); return m and f'{m[1]}R{m[2]}'


def lay(rig, pose, skin, turn, down=None, root=None, pair=False, keep=.25, stretch=1., cross=1., flat=1., gap=0., rounds=3000, seed=3, body=None, then=None):
    """Lay a body, or a part of one, on the floor. Everything counts at once: how high it lies, how far the skin between two joints is stretched, how deep parts go into each other, what goes under the floor.
    turn: {joint: (pitch, yaw, roll) it may turn by, either way} and, if you like, 'joint.move': (x, up, back); start from a guess: `pose` with the big turns already made (on its side, folded). A joint not named stays.
    down: joints whose surface must come to lie, {joint: weight} or a list; default all in `turn`. A limb that may rest where it likes is in `turn` and not in `down`.
    root: the joint that carries everything: it is raised or lowered until the lowest point just touches the floor, so that nothing is ever under it, and what props the body up is turned away. None: the root stays where it is
    (a wing of a standing body, a neck), and the floor is a price like the others.
    then: a function that finishes a pose (p -> p): a helper joint that takes a share, a limb that is reached. body: a `Body` made once, for several searches, or of some joints only: one half of a thing that breaks in two.
    pair: name the left ones only (armL, wing2L): the right ones follow, mirrored. keep: how dear it is to leave the guess; stretch, cross, flat: weights, 0 to leave one out. A sheet (ray, cloak): stretch=3. Hard plates: stretch=0.
    Changes the pose; returns dict(high= its highest point, mean, stretch= mean of the seams, torn= the worst tenth, cross= share of points inside another part, deep= the deepest), lengths in units. 5 to 25 s: solve the end pose once, ease to it."""
    B = body or Body(rig, skin); keys = list(turn); lim = np.array([turn[k] for k in keys], float); S = B.tall; un = lambda k: S / 60 if k.endswith('.move') else 1.; U = np.array([un(k) for k in keys])[:, None]
    other = {k: mirrored(k.split('.')[0]) + k[len(k.split('.')[0]):] for k in keys if pair and mirrored(k.split('.')[0]) in rig.J}; assert not pair or other, 'pair: no joint named ...L has a ...R'
    X0 = np.array([pose.get(k, (0, 0, 0)) for k in keys], float); down = down if down is not None else [k for k in keys if not k.endswith('.move')] + [o for o in other.values() if not o.endswith('.move')]
    down = {j: 1. for j in down} if not isinstance(down, dict) else down; w = np.array([down.get(j, 0.) for j in B.J])[B.L]; tot = max(1e-9, w.sum()); lost = {k.split('.')[0] for k in keys} | set(down); assert lost <= set(rig.J), f'no joint called {sorted(lost - set(rig.J))}'
    rng = np.random.default_rng(seed); base = pose.get(root + '.move', (0, 0, 0)) if root else None

    def at(X):
        p = dict(pose)
        for k, x in zip(keys, X):
            p[k] = tuple(x)
            if k in other: p[other[k]] = (-x[0], x[1], x[2]) if k.endswith('.move') else (x[0], -x[1], -x[2])
        if then: then(p)
        Q = B.points(p)
        if root: lo = Q[:, 1].min() - gap; m = p.get(root + '.move', base); p[root + '.move'] = (m[0], m[1] - lo, m[2]); Q[:, 1] -= lo
        return p, Q

    def cost(X):
        p, Q = at(X); y = Q[:, 1]; c = 100 / S * flat * (((y * w).sum() / tot) + .25 * (y * (w > 0)).max() + .06 * y.mean()); under = np.maximum(0, gap - y)
        c += 0 if root else 100 / S * (3 * under.max() + 8 * under.mean())
        if stretch: e = B.stretch(Q); c += stretch * 100 * (.5 * np.maximum(0, e - .12).mean() + .06 * np.sort(e)[-max(1, len(e) // 10):].mean())
        if cross: d = B.deep(Q); c += cross * 100 * (3 * d.mean() / S * 4 + .5 * (d > 0).mean() + .3 * d.max() / S)
        return c + keep * .06 * float((np.abs(X - X0) / U).mean(1).sum())
    up = lambda j: next((a for a in rig.chain(j)[1:] if a in keys), None); bend = [(keys.index(up(k)), n) for n, k in enumerate(keys) if not k.endswith('.move') and up(k)]          # joints that can bend against each other: the one turns, the next turns back, and a tail comes down without tipping over
    tries = 2; each = rounds * 2 // 5; X, best = X0.copy(), cost(X0)
    for go in range(tries + 1):                                                # twice from the guess, once greedy and once ready to take a worse pose for a while; then the better one is worked out
        now, c0 = (X0.copy(), cost(X0)) if go < tries else (X, best); step = np.ones(len(keys)); count = each if go < tries else rounds - tries * each
        for r in range(count):
            g = (.5 if r < count * .4 else .2 if r < count * .75 else .07) if go < tries else (.12 if r < count * .5 else .04)
            if bend and rng.random() < .35: a, b = bend[rng.integers(len(bend))]; i = np.zeros(len(keys), bool); i[[a, b]] = True; d = rng.normal(size=3) * np.minimum(lim[a], lim[b]) * g; Y = now.copy(); Y[a] += d; Y[b] -= d
            else: i = rng.random(len(keys)) < max(.12, 1.5 / len(keys)); i[rng.integers(len(keys))] = True; Y = now + rng.normal(size=lim.shape) * lim * (i * step)[:, None] * g
            Y = np.clip(Y, X0 - lim, X0 + lim); c = cost(Y)
            if c < c0 or go == 1 and r < count * .5 and rng.random() < math.exp((c0 - c) / max(.05, .03 * best * (1 - 2 * r / count))):
                now, c0 = Y, c; step[i] = np.minimum(1.6, step[i] * 1.15)
                if c < best: X, best = Y, c
            else: step[i] = np.maximum(.3, step[i] * .985)
    p, Q = at(X); pose.update({k: tuple(round(float(x), 2) for x in v) if isinstance(v, (tuple, list)) else v for k, v in p.items()}); e, d = B.stretch(Q), B.deep(Q); y = Q[:, 1]
    return dict(high=round(float(y.max())), mean=round(float((y * w).sum() / tot)), low=round(float(y.min()), 1), stretch=round(float(e.mean()), 2), torn=round(float(np.sort(e)[-max(1, len(e) // 10):].mean()), 2), cross=round(float((d > 0).mean()), 3), deep=round(float(d.max()), 1), cost=round(float(best), 1))


def grounded(rig, skin, pose, root, body=None, gap=0.):
    """Raise or lower the whole body until its lowest point is on the floor."""
    lo = float((body or Body(rig, skin)).points(pose)[:, 1].min()) - gap; m = pose.get(root + '.move', (0., 0., 0.)); pose[root + '.move'] = (m[0], m[1] - lo, m[2]); return pose


def course(rig, skin, stops, root, late=None, body=None, then=None):
    """From one solved pose to the next, for a body no helper knows: a fish, a torso, half a tree. stops: [(cycle, pose, how), ...], how: 'fall' speeds up and stops dead, 'ease' (default) does neither. Every joint turns the short way.
    late: {joint: cycles} for what trails (tail, jaw, a flap). root: raised when something would go under the floor; between two poses that both lie it is lowered too, so that a body that rolls stays on the ground.
      f = course(R, s, [(0, idle(0)), (8, hit), (26, reared), (36, belly, 'fall'), (40, hop), (44, belly), (70, side, 'fall'), (150, side)], 'hips', late={'tail2': 3, 'tail3': 6})"""
    from .rig import between, ease
    B = body or Body(rig, skin); late = late or {}; stops = [(*q, 'ease')[:3] for q in stops]; low = [float(B.points(q[1])[:, 1].min()) for q in stops]; easy = min(0., low[0])
    def at(t):
        for i, ((a, p, _), (b, q, how)) in enumerate(zip(stops, stops[1:])):
            if t <= b: e = max(0., (t - a) / max(1, b - a)); return p, q, e ** 1.9 if how == 'fall' else ease(e), i
        return stops[-1][1], stops[-1][1], 1., len(stops) - 1
    def f(t):
        a, b, w, i = at(t); p = between(a, b, w)
        for j, lag in late.items(): a2, b2, w2, _ = at(max(0, t - lag)); of = lambda q: {k: v for k, v in q.items() if k.split('.')[0] == j}; p.update(between(of(a2), of(b2), w2))
        if then: then(p)
        lo = float(B.points(p)[:, 1].min()) - easy; lies = abs(low[i]) < 4 and abs(low[min(i + 1, len(low) - 1)]) < 4
        if lo < 0 or lies: m = p.get(root + '.move', (0., 0., 0.)); p[root + '.move'] = (m[0], m[1] - lo, m[2])
        return p
    return f


def _leg(rig, l, base):
    """(joints, where its foot stands in the stance, ankle over it, where the knee points, lengths)"""
    from .rig import _bent
    J = l[0]; P = [np.array(rig.J[j]['pivot'], float) for j in J]; return J, rig.world(base, J[2], l[1]), P[2] - np.array(l[1], float), _bent(rig, base, J, l[3] if isinstance(l[3], (tuple, list)) else (0, 0, l[3])), (float(np.linalg.norm(P[1] - P[0])), float(np.linalg.norm(P[2] - P[1])))


def planted(rig, p, l, base, tip=0.):
    """The foot of leg l = (joints, foot at rest, phase, bend) stays where it is in `base` while the body can reach it; past that the leg hangs straight toward it, up on its toes."""
    from .rig import rot
    J, to, C, knee, (a, b) = _leg(rig, l, base); A = rig.world(p, J[0])
    for _ in range(4):
        at = to + rot(tip, 0, 0) @ C
        if np.linalg.norm(at - A) <= .99 * (a + b): break
        tip -= 8
    rig.reach(p, J, at, knee); rig.put(p, J[2], rig.world(p, J[2]), (tip, 0, 0)); return p


def carried(rig, p, legs, base, pelvis, most):
    """Lower the hips until the feet of these legs reach the floor, by `most` at the most."""
    need = 0.
    for l in legs:
        J, to, C, _, (a, b) = _leg(rig, l, base); A, at = rig.world(p, J[0]), to + C; L = .99 * (a + b); need = max(need, A[1] - at[1] - math.sqrt(max(0., L * L - (at[0] - A[0]) ** 2 - (at[2] - A[2]) ** 2)))
    x, y, z = p.get(pelvis + '.move', (0., 0., 0.)); p[pelvis + '.move'] = (x, y - min(most, need), z); return p


def hanging(rig, p, l, base, back, w=1.):
    """A fore leg in the air: folded in front of the chest. w: how much, 0 = as it is now."""
    J, _, _, knee, (a, b) = _leg(rig, l, base); A = rig.world(p, J[0]); now = rig.world(p, J[2]); to = A + (0, -.62 * (a + b) - .1 * back, -.41 * back if l[1][0] > 0 else -.35 * back); rig.reach(p, J, now * (1 - w) + to * w, knee); rig.put(p, J[2], rig.world(p, J[2]), (-30 * w, 0, 0)); return p


# How a four-legged body goes down. up: (pitch of the hips, of the spine, of neck and head together), degrees, + lifts the front; sink: how far the hips give in it, share of the back's height.
# runs: the lengths of the keys (cycles) of each part of the clip, in the order of `steps`; roll: how far it turns over; aside: how far the trunk goes to that side, share of the back's height.
DOWNS = dict(
    side=dict(up=(7, 9, 38), give=.05, roll=86, aside=.42, steps=('up', 'hang', 'end', 'back', 'rest'), runs=((3, 3, 4, 4, 4), (3, 4), (4, 3, 3, 2, 2), (2, 2), (3, 3))),
    sink=dict(up=(5, 9, 42), give=.03, roll=3, aside=0, steps=('up', 'hang', 'end', 'back', 'rest'), runs=((3, 3, 4, 4, 4), (3, 4), (3, 3, 3, 2, 2), (2, 2), (3, 3))),
    fore=dict(up=(6, 8, 40), give=.04, roll=4, aside=0, steps=('up', 'hang', 'kneel', 'wait', 'end', 'back', 'rest'), runs=((3, 3, 4, 4, 4), (3,), (3, 3, 2, 2), (4, 5, 5), (4, 3, 3, 2), (2, 2), (3, 3))),
    hind=dict(up=(4, 8, 36), give=.04, roll=4, aside=0, steps=('up', 'hang', 'sit', 'wait', 'end', 'back', 'rest'), runs=((3, 3, 4, 4, 4), (3,), (4, 3, 3), (4, 5, 5), (4, 3, 3, 2), (2, 2), (3, 3))),
    back=dict(up=(34, 16, 30), give=.12, roll=158, aside=.55, steps=('up', 'hang', 'end', 'back', 'rest'), runs=((3, 3, 3, 3, 3), (4, 5), (4, 3, 3, 3, 2, 2), (2, 2), (3, 3))))


def fall4(rig, skin, legs, back, kind='side', side=1, length=150, pace=1., pelvis='pelvis', between=(), chest='chest', neck=(), head=None, tail=(), stand=None, k=1., feet='out', stay=False, also=(), end=None, rounds=2400, **own):
    """The death of a four-legged body; call it as `fall(R, s, LEGS, [], back, kind, ...)`. Nearly every real one throws its head up first; then it goes down in one of these ways (45 of them, two tiles and up):
      side   half of them: chest and rump fall together, it lies on its flank with the legs straight out (bull, unicorn, deer, boar, hellhound, lion)
      sink   a quarter: straight down over its feet, the legs give way before and behind (yak, dark beast, ket-zek, gryphon)
      fore   onto its fore knees first, the rump follows, or stays up with stay=True (bear, mole, panther)      hind   the rump first, then the chest (dark beast, manticore)
      back   rears and goes over (dragon, giant rat)
    side: which flank it lies on, +1 = the one at +x. feet: 'out' the legs slide out before and behind (paws), 'fold' they fold under it (hooves, cattle). pace 1.3 to 1.8 for a big one. k: how far it rears first.
    also: joints that count as body (jaw, horns, plates); a load that falls off, ears, cloth do not: place them after it. end: the lying pose, when you have one; else `lay` finds it (10 to 20 s), d.end to look at or to print and give back.
      d = fall(R, s, LEGS, [], 249, 'side', stand=idle(0), between=['loin'], neck=['neck'], head='head', tail=['tail'], also=['jaw'])
      R.clip('death', d.length, {t: more(d(t), {'body.fade': key(t, (d.rest + 12, 0), (d.length - 4, 1))}, jaw=...) for t in d.times}, hold=d.hold, ease='hold', priority=10, loop_frames=1)
    d.up, d.down, d.rest: its moments; d.found: what `lay` says of the end."""
    from .rig import between as mid, more, ease, _bent, _known
    S = {**DOWNS[kind], **own}; s = 1 if side > 0 else -1; base = dict(stand or {}); trunk = [pelvis, *between, chest]; up = [*neck, *([head] if head else [])]; LJ = [j for l in legs for j in l[0]]; tail = list(tail); core = [*trunk, *up, *LJ, *also]; assert len(legs) == 4, 'four legs'
    _known(rig, base); _known(rig, dict.fromkeys([*core, *tail])); B = Body(rig, skin, [*core, *tail]); P = {j: np.array(rig.J[j]['pivot'], float) for j in rig.J}; core_i = np.isin(B.L, [B.n[j] for j in core]); zs = [l[1][2] for l in legs]; front = [z < (min(zs) + max(zs)) / 2 for z in zs]; O = (0., 0., 0.)
    at0 = [rig.world(base, l[0][2], l[1]) for l in legs]; dirs = [l[3] if isinstance(l[3], (tuple, list)) else (0, 0, l[3]) for l in legs]; knee0 = [_bent(rig, base, l[0], d) for l, d in zip(legs, dirs)]; lens = [(np.linalg.norm(P[l[0][1]] - P[l[0][0]]), np.linalg.norm(P[l[0][2]] - P[l[0][1]])) for l in legs]; sole0 = float(B.points(base)[core_i, 1].min())
    spread = lambda total, js: {j: total / len(js) for j in js} if js else {}

    def floor(p, which=core_i):
        """Raise or lower the whole body until it touches."""
        lo = float(B.points(p)[which, 1].min()) - min(0., sole0); m = p.get(pelvis + '.move', O); p[pelvis + '.move'] = (m[0], m[1] - lo, m[2]); return p

    plant = lambda p, i: planted(rig, p, legs[i], base)

    def folded(p, i, way):
        """A leg of a body whose belly is on the floor: folded under it, or slid out."""
        leg, F0, _, _ = legs[i]; A = rig.world(p, leg[0]); a, b = lens[i]; r = max(3., float(P[leg[2]][1]) * .55); h = max(1., A[1] - r); q = 1 if F0[0] > 0 else -1; bend = np.sign(knee0[i][2]) or (-1 if front[i] else 1); x = A[0] + q * .10 * back
        if way == 'out': f = -1 if front[i] else 1; far = math.sqrt(max(0., (.93 * (a + b)) ** 2 - h * h)); at = np.array((x + q * .06 * back, r, A[2] + f * far)); pole = np.array((q * .5, .5, bend * .6))
        else: z = math.sqrt(max(0., a * a - h * h)); at = np.array((x, r, A[2] + bend * (z - b))); pole = np.array((q * .45, .1, bend))
        d = at - A; l = np.linalg.norm(d); d = d if l > abs(a - b) * 1.02 + 1 else d * (abs(a - b) * 1.02 + 1) / l; rig.reach(p, leg, A + d, pole); u = rig.world(p, leg[2]) - rig.world(p, leg[1]); turn = math.degrees(math.atan2(-u[2], -u[1])); flat = (-8. if front[i] else max(-82., min(0., turn - 12.))) if way == 'out' else turn * .92 if turn < 0 else min(30., turn * .35); rig.put(p, leg[2], rig.world(p, leg[2]), (flat, 0, 0)); return p

    def raised():
        """The head thrown up, the front lifted, the hips giving a little: the first thing nearly all of them do."""
        a, b, c = S['up']; p = more(dict(base), {pelvis: (a * k, 0, 0), pelvis + '.move': (0, -S['give'] * back * k, .05 * back * k), **{j: (v * k, 0, 0) for j, v in spread(b, trunk[1:]).items()}, **{j: (v, 4 * s, 0) for j, v in spread(c, up).items()}, **{j: (8, 0, 0) for j in tail}})
        if k * a <= 20: carried(rig, p, [l for l, f_ in zip(legs, front) if f_], base, pelvis, .2 * back)
        for i in range(4):
            lift = front[i] and k * a > 20
            hanging(rig, p, legs[i], base, back) if lift else plant(p, i)
        return p

    def lying():
        p = dict(base); m = base.get(pelvis + '.move', O); p[pelvis + '.move'] = (m[0], m[1], m[2]); loose = {}
        for j in LJ: p.pop(j, None); p.pop(j + '.move', None)
        if kind in ('side', 'back'):
            p[pelvis] = (0, 5 * s, s * S['roll']); more(p, {j: (-5., 0, 0) for j in trunk[1:]}); more(p, {j: (-4., 0, 0) for j in up})
            for i, (leg, *_) in enumerate(legs):                                # nearly as they stood, a little drawn up; the upper ones a bit ahead of the lower
                upper = (legs[i][1][0] > 0) != (s > 0); b = np.sign(knee0[i][2]) or (-1 if front[i] else 1); fold = (16 if kind == 'side' else 58) + 8 * upper; p[leg[0]] = ((8 if front[i] else -6) + (7 if upper else -3) - b * fold * .5, 0, 0); p[leg[1]] = (b * fold, 0, 0); p[leg[2]] = (-14 if kind == 'side' else -24, 0, 0)
                loose.update({leg[0]: (24, 10, 34), leg[1]: (22, 0, 4), leg[2]: (24, 0, 6)})
            loose.update({pelvis: (6, 0, 14), **{j: (9, 12, 9) for j in trunk[1:]}})
        else:
            p[pelvis] = (0, 0, s * S['roll']); floor(p, np.isin(B.L, [B.n[j] for j in trunk])); [folded(p, i, feet) for i in range(4)]
            loose.update({pelvis: (11, 0, 6), **{j: (9, 5, 6) for j in trunk[1:]}}); [loose.update({l[0][0]: (16, 22, 26), l[0][1]: (18, 8, 8), l[0][2]: (30, 10, 10)}) for l in legs]
        loose.update({**{j: (34, 32, 24) for j in up}, **{j: (46, 40, 10) for j in tail}}); n = {**{j: 1. for j in trunk}, **{j: .8 for j in up}, **{j: .5 for j in [*LJ, *tail]}, **{j: .4 for j in also}}
        f.found = lay(rig, p, skin, loose, n, root=pelvis, rounds=rounds, body=B, keep=.5); p[pelvis + '.move'] = (m[0] + s * S['aside'] * back, p[pelvis + '.move'][1], m[2]); return p

    def half(E):
        """Between: on its knees with the rump up, or sitting with the front still up."""
        m = base.get(pelvis + '.move', O); best = None
        if kind == 'fore':                                                      # turn about the hips until the chest is down; `lay` finds where the head and the fore legs go
            for a in np.arange(4., 46., 2.):
                q = dict(E); q[pelvis] = (-a, 0, 0); q[pelvis + '.move'] = (m[0], m[1] - .07 * back, m[2] - .04 * back); y = float(B.points(q)[np.isin(B.L, [B.n[chest]]), 1].min()); best = q
                if y < .04 * back: break
            FJ = [j for i in range(4) if front[i] for j in legs[i][0]]; [folded(best, i, feet) if front[i] else plant(best, i) for i in range(4)]; Bf = Body(rig, skin, [*trunk, *up, *also, *FJ])
            lay(rig, best, skin, {pelvis: (10, 0, 0), **{j: (30, 14, 8) for j in up}, **{l[0][0]: (18, 16, 22) for i, l in enumerate(legs) if front[i]}, **{l[0][1]: (18, 6, 6) for i, l in enumerate(legs) if front[i]}}, {chest: 1., **{j: .5 for j in up}, **{j: .6 for j in FJ}}, rounds=rounds // 2, body=Bf, keep=.6)
            [plant(best, i) for i in range(4) if not front[i]]; return best
        for a in np.arange(40., 0., -2.):                                       # sits: hips as low as they lie, the front as high as the fore legs carry it
            q = dict(E); q[pelvis] = (a, 0, 0); q[pelvis + '.move'] = (m[0], E[pelvis + '.move'][1] + .04 * back, m[2] + .08 * back); best = q
            if all(np.linalg.norm(at0[i] + P[legs[i][0][2]] - np.array(legs[i][1], float) - rig.world(q, legs[i][0][0])) < .97 * sum(lens[i]) for i in range(4) if front[i]): break
        [plant(best, i) if front[i] else folded(best, i, feet) for i in range(4)]; more(best, {j: (14., 0, 0) for j in up}); return floor(best)

    hold, tm = [], [0]
    for r in S['runs']: q = [max(2, round(x * pace)) for x in r]; hold += q; tm.append(sum(hold))
    names = S['steps']; T = dict(zip(names, tm[1:])); left = length - tm[-1]; assert left >= 12, f'this fall takes {tm[-1]} cycles; give it a length of {tm[-1] + 12} or more'; n = max(1, round(left / 5)); hold += [left // n + (i >= n - left % n) for i in range(n)]

    def f(t):
        if t <= 0: return dict(base)
        def pose(t, only):
            """The joints in `only` at time t, on their way from one pose to the next: into the fall they speed up, elsewhere they ease."""
            for nm, (x, X), (y, Y) in zip(names, way, way[1:]):
                if t <= y: e = (t - x) / max(1, y - x); w = e ** 1.9 if nm in ('end', 'kneel', 'sit') else ease(e); return mid({j: v for j, v in X.items() if j.split('.')[0] in only}, {j: v for j, v in Y.items() if j.split('.')[0] in only}, w)
            return {j: v for j, v in way[-1][1].items() if j.split('.')[0] in only}
        rest = [j for j in {**base, **E} if j.split('.')[0] not in {*core, *tail}]; p = {j: base[j] for j in rest if j in base}; p.update(pose(t, set(trunk) | set(also))); t_ = lambda lag: max(0, t - lag * pace)
        for i, j in enumerate(up): p.update(pose(t_(1 + 1.5 * i), {j}))
        for i, j in enumerate(tail): p.update(pose(t_(3 + 2 * i), {j}))
        for i, (leg, F0, _, _) in enumerate(legs):
            upper = (F0[0] > 0) != (s > 0) and kind in ('side', 'back'); go = {'fore': 'kneel' if front[i] else 'end', 'hind': 'end' if front[i] else 'sit'}.get(kind, 'end'); a, b = (tm[names.index(go)], T[go]); w = ease(min(1., max(0., (t - a) / (b - a) * 1.25))) if not upper else ease(min(1., max(0., (t - a - 2 * pace) / (b - a) * 1.1)))
            if stay and go == 'end': w = 0.
            if w <= 0 and not (kind == 'back' and front[i]): plant(p, i); continue
            free = pose(t_(2) if upper else t, set(leg)); q = dict(p)
            if w < 1 and not (kind == 'back' and front[i]): plant(q, i); free = mid({j: q[j] for j in q if j.split('.')[0] in leg}, free, w)
            p.update(free)
        floor(p)
        for j in tail[::-1] + tail:                                            # the tail trails on the floor, not in it
            for _ in range(24):
                if B.points(p)[B.L == B.n[j], 1].min(initial=9.) >= -.5: break
                x = p.get(j, O); a, b = ({**p, j: (x[0] + d, x[1], x[2])} for d in (2.5, -2.5)); p[j] = max((a, b), key=lambda z: B.points(z)[np.isin(B.L, [B.n[c] for c in tail]), 1].min())[j]
        return p
    f.found = None; asked = dict(rig.far); E = dict(end) if end else lying(); U = raised(); mids = {}
    if kind in ('fore', 'hind'): H = half(E); mids = {'kneel': H, 'sit': H, 'wait': more(dict(H), {j: (4., 5 * s, 0) for j in up})}; E = H if stay else E
    lift = mid(E, U, .06); poses = dict(up=U, hang=more(dict(U), {pelvis: (-2 * k, 0, s * 5 * (kind in ('side', 'back'))), **{j: (-6., 6 * s, 0) for j in up}}), end=E, back=lift, rest=E, **mids); way = [(0, base), *((T[x], poses[x]) for x in names)]
    f.end, f.poses, f.length, f.hold, f.times = E, poses, length, hold, [sum(hold[:i]) for i in range(len(hold))]; f.up, f.down, f.rest = T['up'], T['end'], T['rest']; f.body = B; rig.far = asked; return f
