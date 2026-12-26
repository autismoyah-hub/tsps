"""An attack that goes the way a real one goes: the whole body of a real attack, key by key (hips, chest, head, every foot, both hands), carried over to a body of your own.
`strike` (four legs) and `blow` (two) call it; the tables are in moves.json, each measured from one real clip against its own first key (craft/motion.md)."""
import json, math
from pathlib import Path
import numpy as np
from .rig import rot, euler, ease, key, corners, _known, _Two, _slerp

MOVES = json.loads(Path(__file__).with_name('moves.json').read_text())


def _vec(M):
    """A turn as one vector (degrees about an axis), so that it can be scaled and mixed."""
    c = max(-1., min(1., (np.trace(M) - 1) / 2)); a = math.acos(c); v = np.array((M[2, 1] - M[1, 2], M[0, 2] - M[2, 0], M[1, 0] - M[0, 1])); l = np.linalg.norm(v)
    return np.zeros(3) if l < 1e-9 else v / l * math.degrees(a)


def _mat(v):
    a = float(np.linalg.norm(v)); K = np.zeros((3, 3))
    if a < 1e-9: return np.eye(3)
    x, y, z = np.array(v) / a; K = np.array(((0, -z, y), (z, 0, -x), (-y, x, 0))); a = math.radians(a); return np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K


def _part(A, B, w): return _mat(_vec(B @ A.T) * w) @ A


class Follow:
    """What `strike` and `blow` return: f(t) is the pose at cycle t. f.length, f.hold, f.times for Rig.clip; f.gather, f.top, f.hit, f.held; f.reach, f.worst; f.drag for whatever hangs on."""
    def __init__(s, rig, legs, arms, back, kind, side=1, length=None, hit=None, k=1., step=1., turn=1., arm=1., pelvis='pelvis', between=(), chest='chest', neck=(), head=None, tail=(), stand=None, stance=None, skin=None, floor=0., loose=1., nod=1., both=False, reach=1., names=None, flex=1., fold=.5, drive=0., pegs=None, hands=1., tails=1.):
        S = MOVES[kind] if isinstance(kind, str) else kind; k *= S.get('k', 1); s.R, s.S, s.B, s.k, s.step, s.turn, s.arm = rig, S, back, k, step, turn, arm; s.base = dict(stand or {}); s.pelvis, s.chest, s.head, s.tail = pelvis, chest, head, list(tail); s.root = 'pelvis' if chest else 'chest'; s.spine, s.neck = [*between, *([chest] if chest else [])], [*neck, *([head] if head else [])]
        _known(rig, dict.fromkeys([pelvis, *s.spine, *s.neck, *tail])); s.legs = legs; s.away = stance or [(0, 0, 0)] * len(legs); s.names = names or (corners(legs) if legs else []); s.nod, s.loose, s.both, s.far, s.flex, s.fold, s.drive, s.pegs = nod, loose, both, reach, flex, fold, drive, pegs; s.hands, s.tails = hands, tails
        # time: the real keys, stretched before and after the hit so that hit and end fall where they are wanted; a key that got longer than 6 cycles is cut in two
        T0 = sum(S['hold']); h0 = S['at'][2]; T = length or T0; H = round(hit * T) if hit and hit < 1 else hit or round(h0 * T / T0); s.warp = ((0, 0), (H, h0), (T, T0)); e0 = np.cumsum([0] + S['hold']); s.at0 = [float(x) for x in e0]
        to = lambda u: u * H / h0 if u <= h0 else H + (u - h0) * (T - H) / (T0 - h0); E = sorted({round(to(u)) for u in e0}); hold = []
        for a, b in zip(E, E[1:]): n = max(1, math.ceil((b - a) / 6)); hold += [(b - a) // n + (i < (b - a) % n) for i in range(n)]
        while min(hold) < 2 and len(hold) > 1: i = hold.index(min(hold)); j = i - 1 if i and (i == len(hold) - 1 or hold[i - 1] <= hold[i + 1]) else i + 1; hold[j] += hold[i]; del hold[i]
        s.length, s.hold, s.times = T, hold, [sum(hold[:i]) for i in range(len(hold))]; s.gather, s.top, s.hit, s.held = (min(s.times, key=lambda x: abs(x - to(u))) for u in S['at']); s.reach, s.worst = 0, None
        s.side = 1 if side > 0 else -1; s.mirror = s.side != S.get('side', 1); s.long = lambda leg: sum(math.dist(rig.J[a]['pivot'], rig.J[b]['pivot']) for a, b in zip(leg, leg[1:])) + rig.J[leg[2]]['pivot'][1]
        s.skin = skin or getattr(rig, 'skin', None); s.body = {}; s.hung = {}; s.slid = 0.
        if s.skin is not None:                                                          # the points of trunk, neck and head, to keep them out of the floor
            P = np.array(s.skin.P, float); of = {}; [of.setdefault(str(l), []).append(i) for i, l in enumerate(s.skin.L)]
            for j in [pelvis, *s.spine, *s.neck, *tail]:
                I = sum((of.get(str(l), []) for l in rig.J[j]['own']), [])
                if I: (s.hung if j in tail else s.body)[j] = P[I]
        s.crease = max(float(np.linalg.norm(_vec(rot(*c[-3:]) @ rot(*q[-3:]).T))) for c, q in zip(S['chest'], S['pelvis'])) * k * turn * flex / max(1, len(s.spine)) if 'pelvis' in S and 'chest' in S else 0.          # degrees each joint of the trunk has to turn, at the most
        s.W = _Two(rig, skin, legs, arms, s.base) if S['legs'] == 2 and legs else None; s.sling = {}; s.floor = floor
        if s.W: s.legs = s.W.legs; s.names = ['HL', 'HR']

    # ---- the real one's numbers at cycle t of ours
    def _row(s, rows, t):
        a, b = next((p, q) for p, q in zip(s.warp, s.warp[1:]) if t <= q[0] or q is s.warp[-1]); u = a[1] + (min(t, b[0]) - a[0]) * (b[1] - a[1]) / (b[0] - a[0]); n = len(rows); i = max(0, min(n - 1, int(np.searchsorted(s.at0, u, 'right')) - 1)); j = min(n - 1, i + 1)
        w = (u - s.at0[i]) / (s.at0[i + 1] - s.at0[i]); x = np.array(rows[i], float); y = np.array(rows[j], float) if i < n - 1 else np.array(rows[0], float) + 360 * np.round((x - np.array(rows[0], float)) / 360); return x + (y - x) * w

    def _spin(s, rows, t, mirror=None):
        """The turn (pitch, yaw, roll in the last three of a row) at cycle t as a matrix; between two keys the short way round, not angle by angle: three angles mixed one by one go astray."""
        m = -1 if (s.mirror if mirror is None else mirror) else 1; M = lambda v: rot(v[-3], v[-2] * m, v[-1] * m); a, b = next((x, y) for x, y in zip(s.warp, s.warp[1:]) if t <= y[0] or y is s.warp[-1]); u = a[1] + (min(t, b[0]) - a[0]) * (b[1] - a[1]) / (b[0] - a[0]); n = len(rows)
        i = max(0, min(n - 1, int(np.searchsorted(s.at0, u, 'right')) - 1)); w = (u - s.at0[i]) / (s.at0[i + 1] - s.at0[i]); A = M(rows[i]); return A if w <= 0 else _part(A, M(rows[i + 1] if i < n - 1 else rows[0]), w)

    def _turn(s, part, t, k):
        """The turn of a part in the world against the stance, as a matrix."""
        return _mat(_vec(s._spin(s.S[part], t)) * k)

    def _set(s, p, j, M): A = s.R.frame(p, s.R.J[j]['parent'])[0]; p[j] = euler(A.T @ M)

    def trunk(s, t):
        """Hips, back, neck and head alone, before the limbs."""
        p = {j: tuple(x) if isinstance(x, (tuple, list)) else x for j, x in s.base.items()}; m = -1 if s.mirror else 1; at = s._row(s.S[s.root], t)[:3] * s.B * s.k * (m, 1, 1); W = {j: s.R.frame(s.base, j)[0] for j in [s.pelvis, *s.spine, *s.neck]}
        P, C = s._turn(s.root, t, s.k * s.turn), s._turn('chest', t, s.k * s.turn); D = s._turn('head', t, s.k * s.turn * s.nod) if 'head' in s.S else C; x0 = np.array(p.get(s.pelvis + '.move', (0, 0, 0)), float)
        rel = lambda A, B, w: _mat(_vec(B @ A.T) * w) @ A                              # a body of two or three stiff pieces must bend more at each than one of six
        D = rel(C, D, s.flex); C1 = rel(P, C, s.flex); D = D @ C.T @ C1; C = C1
        if s.both:
            keep = lambda M: rot(euler(M)[0], euler(M)[1] * .25, euler(M)[2] * .25); P, C, D = keep(P), keep(C), keep(D); at[0] *= .2
        p[s.pelvis + '.move'] = tuple(x0 + at); s._set(p, s.pelvis, P @ W[s.pelvis])
        for i, j in enumerate(s.spine): s._set(p, j, _part(P, C, (i + 1) / len(s.spine)) @ W[j])
        for i, j in enumerate(s.neck): s._set(p, j, _part(C, D, (i + 1) / len(s.neck)) @ W[j])
        return p

    def _low(s, p, joints):
        lo = 1e9
        for j in joints:
            if j in s.hung: M, x = s.R.frame(p, j); lo = min(lo, float((s.hung[j] @ M[1] + x[1]).min()))
        return lo

    def _clear(s, p, least=.02):
        """The belly and the chin stay above the floor: the hips come up by what is missing."""
        lo = 1e9
        for j, Q in s.body.items(): M, x = s.R.frame(p, j); lo = min(lo, float((Q @ M[1] + x[1]).min()))
        if lo < least * s.B < 1e8 and s.body: x, y, z = p[s.pelvis + '.move']; p[s.pelvis + '.move'] = (x, y + least * s.B - lo, z)

    def drag(s, t, joint=None, link=0, period=24, damp=.32, much=1., long=None, most=48):
        """How far a thing that hangs on `joint` (default the hips) lags behind it at cycle t: (pitch, yaw, roll) to add to it, a spring swung by the body itself. link 1, 2 ...: further out along a chain.
        For tails, ears, plates, horns on a stalk, cloth, a rider: more(p, ear=a.drag(t, 'head', period=14)). period: cycles of one swing; much: how loose; long: its length in units (for the jerk of up and down)."""
        joint = joint or s.pelvis; key = (joint, link, period, damp, much, long, most)
        if key not in s.sling:
            T = s.length; F = [s.R.frame(s.trunk(u), joint) for u in range(T + 1)]; X = np.array([s.R.world(s.trunk(u), joint) for u in range(T + 1)]); A = np.array([_vec(f[0] @ F[0][0].T) for f in F]); X = X / (long or .45 * s.B) * 57.3
            A = np.c_[A[:, 0] + .35 * X[:, 1], A[:, 1] - .35 * X[:, 0], A[:, 2]]; w = math.tau / period
            for _ in range(link + 1):
                r = np.zeros((T + 1, 3)); v = np.zeros(3); G = np.gradient(np.apply_along_axis(lambda q: np.convolve(np.pad(q, 2, 'edge'), np.ones(5) / 5, 'valid'), 0, A), axis=0)
                for u in range(1, T + 1): v = v - w * w * r[u - 1] - 2 * damp * w * v - (G[u] - G[u - 1]); r[u] = r[u - 1] + v
                A = A + r; out = r
            fade = np.array([min(1., (T - u) / 10) for u in range(T + 1)])[:, None]; s.sling[key] = most * np.tanh(out * much * s.loose / most) * fade
        R = s.sling[key]; return tuple(float(x) for x in R[max(0, min(len(R) - 1, int(round(t))))])

    def _ahead(s, t):
        """How far the whole beast has thrown itself forward: it goes with the blow and walks back after it."""
        a, b = (s.top + s.hit) / 2, s.hit + .35 * (s.length - s.hit); return s.drive * s.B * key(t, (0, 0.), (a, 0.), (s.hit, 1.), (b, 1.), (s.length - 3, 0.), (s.length, 0.))

    def __call__(s, t):
        R, S, B, k = s.R, s.S, s.B, s.k; p = s.trunk(t); m = -1 if s.mirror else 1; flip = {'L': 'R', 'R': 'L'}
        rows = {n: s._row(S['feet'][n[0] + (flip[n[1]] if s.mirror else n[1])] if n[0] + (flip[n[1]] if s.mirror else n[1]) in S['feet'] else [[0] * 7], t) if True else 0 for n in s.names}; q = B * k * s.step
        if s.W:
            ways = [(-rows[n][2] * q, max(0, rows[n][1]) * q, max(-60., min(30., rows[n][-2])) if rows[n][1] > .03 else max(-45., min(0., rows[n][-2])) if rows[n][-2] < -6 else 0., rows[n][0] * m * q) for n in s.names]; s.W.stand(p, s.pelvis, ways)
            for i, w in enumerate(ways): s.W.foot(p, i, w, t)
            s.reach, s.worst = s.W.reach, s.W.worst
        else:
            if s.drive:                                                              # the feet go with it: a hop there, a step each on the way back
                x, y, z = p[s.pelvis + '.move']; p[s.pelvis + '.move'] = (x, y, z - s._ahead(t)); b = s.hit + .35 * (s.length - s.hit); w = (s.length - 3 - b) / 2
                for i, n in enumerate(s.names):
                    late = (.7 if n[1] == 'L' else 0) * w * .6; go = key(t, (0, 0.), ((s.top + s.hit) / 2, 0.), (s.hit, 1.), (b + late, 1.), (b + late + w, 0.), (s.length, 0.)); r = rows[n] = np.array(rows[n], float); r[2] -= go * s.drive * s.B / q; r[1] += .28 * go * (1 - go)
            up = {n: ease(rows[n][1] / .16) for n in s.names}; to = {n: np.array(l[1], float) + o + (rows[n][0] * m * q, max(0, rows[n][1]) * q, rows[n][2] * q) for l, n, o in zip(s.legs, s.names, s.away)}; tip = {n: rows[n][-1] if abs(rows[n][-1]) > 7 or rows[n][1] > .03 else 0. for n in s.names}
            stiff = {}
            if s.pegs:                                                               # forelegs that cannot bend (pegs.py): the body goes where they let it, then the hind legs are planted, then each is aimed again
                w_, names = s.pegs; swing = {}
                for n, j in names.items():
                    n0 = n[0] + (flip[n[1]] if s.mirror else n[1]); r = np.array(s._row(S['feet'][n0], t), float); v, v0 = r[3:6] * (m, 1, 1), np.array(S['feet'][n0][0][3:6]) * (m, 1, 1); go = s._ahead(t) if s.drive else 0.
                    stiff[j] = (tuple(w_.rest[j] + (r[0] * m * q, max(0, r[1]) * q, r[2] * q - go)), 1 - ease(r[1] / .16)); swing[j] = tuple(k * a for a in (math.degrees(math.atan2(-v[2], -v[1]) - math.atan2(-v0[2], -v0[1])) % 360, 0, 0)); swing[j] = tuple((a + 180) % 360 - 180 for a in swing[j]); swing[j] = (max(-70., min(110., swing[j][0])), 0, 26 * (1 if w_.sock[j][0] > 0 else -1) * ease(r[1] / .5))
                w_.settle(p, stiff)
            for _ in range(16):                                                      # a hind foot that stands must reach the floor: a leg too short for the climb lowers the rump, it does not hang
                far = 0.
                for leg, n in zip(s.legs, s.names):
                    if up[n] < .1 and (n[0] == 'H' or rows.get('HL', (0, 0))[1] > .05): J = R.J; a = to[n] + rot(tip[n], 0, 0) @ (np.array(J[leg[0][2]]['pivot'], float) - np.array(leg[1], float)); far = max(far, float(np.linalg.norm(a - R.world(p, leg[0][0]))) - .995 * (math.dist(J[leg[0][0]]['pivot'], J[leg[0][1]]['pivot']) + math.dist(J[leg[0][1]]['pivot'], J[leg[0][2]]['pivot'])))
                if far <= 0 or not any(n[0] == 'H' for n in s.names): break
                x, y, z = p[s.pelvis + '.move']; p[s.pelvis + '.move'] = (x, y - max(far, .5), z)
            s._clear(p)
            up_ = max((s.fold * (math.dist(J[l[0][0]]['pivot'], J[l[0][1]]['pivot']) + math.dist(J[l[0][1]]['pivot'], J[l[0][2]]['pivot'])) - float(np.linalg.norm(to[n] + np.array(J[l[0][2]]['pivot'], float) - np.array(l[1], float) - R.world(p, l[0][0]))) for l, n in zip(s.legs, s.names) if up[n] < .1), default=0.) if (J := R.J) else 0.
            if up_ > 0: x, y, z = p[s.pelvis + '.move']; p[s.pelvis + '.move'] = (x, y + up_, z)          # no lower than its legs can fold: past that the foot goes into the thigh
            for (leg, f0, _, bend), n, o in zip(s.legs, s.names, s.away):
                a, tp, w = to[n], tip[n], up[n]
                if w < .1:                                                             # still too far for a short leg: the foot comes nearer to under its shoulder
                    sh = R.world(p, leg[0]); an = rot(tp, 0, 0) @ (np.array(R.J[leg[2]]['pivot'], float) - np.array(f0, float)); L = .99 * (math.dist(R.J[leg[0]]['pivot'], R.J[leg[1]]['pivot']) + math.dist(R.J[leg[1]]['pivot'], R.J[leg[2]]['pivot'])); d = a + an - sh
                    if d[1] < -L: a = a.copy(); a[1] -= d[1] + L; d[1] = -L                      # the shoulder went up out of its reach: the foot comes off the floor
                    flat = math.hypot(d[0], d[2]); room = math.sqrt(max(0., L * L - d[1] ** 2))
                    if flat > room: g = room / flat; a = a.copy(); a[0] -= d[0] * (1 - g); a[2] -= d[2] * (1 - g); s.slid = max(s.slid, (flat - room) / B)
                if w > 0:                                                              # in the air a foot belongs to its shoulder, not to the floor
                    sh, L, v = R.world(p, leg[0]), s.long(leg), rows[n][3:6] * (m, 1, 1); a0 = np.array(f0, float) + o - R.world(s.base, leg[0]); v0 = np.array(S['feet'][n[0] + (flip[n[1]] if s.mirror else n[1])][0][3:6]) * (m, 1, 1); a = a * (1 - w) + (sh + L * s.far * v + (a0 - L * v0) * (1 - w)) * w; a[1] = max(a[1], f0[1] + min(w, .5) * .05 * B)
                if isinstance(bend, (tuple, list)): wrist = tuple(a + rot(tp, 0, 0) @ (np.array(R.J[leg[2]]['pivot'], float) - np.array(f0, float))); r = R.reach(p, leg, wrist, bend); R.put(p, leg[2], wrist, (tp, 0, 0)); p[leg[2] + '.move'] = (0, 0, 0)
                else:
                    r = R.plant(p, leg, f0, tuple(a), bend, tip=tp)
                    while r > 1. and w < .1 and tp > -50: tp -= 8; r = R.plant(p, leg, f0, tuple(a), bend, tip=tp)      # a foot left behind goes up on its toes
                if w > 0 and s.hands and 'paws' in S:                                    # a paw in the air turns in the wrist as his does
                    n0 = n[0] + (flip[n[1]] if s.mirror else n[1]); now = R.frame(p, leg[2])[0]; want = _mat(_vec(s._spin(S['paws'][n0], t)) * s.hands) @ R.frame(s.base, leg[2])[0]; s._set(p, leg[2], _part(now, want, w))
                if r > s.reach and w < .1: s.reach, s.worst = float(r), (leg[0], t)
        if s.pegs and not s.W:
            for j, (at_, w) in stiff.items(): w_.point(p, j, at_, w, swing[j]); w_.dry(p, j)
        if s.W and s.W.arms:
            me = {0: 'L', 1: 'R'}
            for i in range(2):
                n = me[i] if not s.mirror else flip[me[i]]
                if s.both and i == (0 if s.side < 0 else 1): n = flip[n]                # both together: the free hand does what the striking one does
                A = S['arms'].get(n) or S['arms'].get(flip[n]); mm = np.array((m if not s.both else (1 if (n == 'L') == (i == 0) else -1), 1, 1.))
                if n not in S['arms']: mm[0] *= -1
                v, v0 = s._row(A['v'], t) * mm, np.array(A['v'][0]) * mm; w = ease(np.linalg.norm(v - v0) / .4) if t < s.hit else ease(min(np.linalg.norm(v - v0) / .4, (s.length - t) / 8)); v = v + s._row(A['s'], t) * mm if 's' in A and s.hands else v; h = v + (s.W.hand0[i] - v0) * (1 - w);          # s: how far his shoulder itself went ahead of the chest; ours stands still in its socket, so the hand goes that much further
                h = s.W.hand0[i] + (h - s.W.hand0[i]) * s.arm
                l = np.linalg.norm(h); h = h * min(1, .98 / l); e = _slerp(s.W.elbow0[i], s._row(A['e'], t) * mm, w) if 'e' in A else s.W.elbow0[i]; s.W.hand(p, i, h, e, s.floor)
                if 'h' in A and s.hands and not s.both:                                # the hand turns in the wrist as his does, not stiff on the forearm
                    j = s.W.arms[i][2]; M = _mat(_vec(s._spin(A['h'], t, mm[0] < 0)) * s.hands) @ R.frame(s.base, j)[0]; now = R.frame(p, j)[0]; off = _vec(M @ now.T); n_ = float(np.linalg.norm(off)); s._set(p, j, _mat(off * min(1., 75. / max(n_, 1e-6)) * w) @ now)
        real = S.get('tails') if s.tails else None
        if real and s.tail:                                                          # the tail goes HIS way: the turn of his at the same share of its length
            tt = [_vec(s._spin(x, t)) * k * s.tails for x in real]; n_ = len(s.tail)
            for i, j in enumerate(s.tail): u = (i + .5) / n_ * len(tt) - .5; a = int(max(0, min(len(tt) - 1, math.floor(u)))); b = min(len(tt) - 1, a + 1); g = max(0., min(1., u - a)); s._set(p, j, _mat(tt[a] * (1 - g) + tt[b] * g) @ R.frame(s.base, j)[0])
        for i, j in enumerate(s.tail if not real else ()):
            d = s.drag(t, s.pelvis, i, 22 + 3 * i, much=.8); x = p.get(j, (0, 0, 0)); p[j] = tuple(a + b for a, b in zip(x, d))
        for i, j in enumerate(s.tail):                                                # a tail that would go into the floor lies on it instead
            rest = s.tail[i:]
            for _ in range(40):
                if s._low(p, rest) >= 0: break
                a, b, c = p[j]; p[j] = (a - 3., b, c)
        return p
