"""What comes behind: springs laid under a chain of joints, over keys that are already made (strike, onto, gait, strut, by hand). The clip keeps its name, length, holds and hit cycle; the feet are planted again.

    R.follow(['butt_warn', 'butt'], ['pelvis', 'loin', 'mid', 'chest', 'neck', 'head'], hit=128, feet=[l[0] for l in LEGS], hang={'locksC': 30, 'locksP': 34}, skin=s)      # after the clips, before R.write
    R.follow('walk', [...], feet=[...])                                                                                                                 # a loop stays closed

What real ones do, measured on fifteen heavy beasts (trials/2026-12-23-springs/table.md): in the BLOW chest, neck and head are no later than the hips (0, middle half 0 to 3 cycles), and nothing swings back; what shows is that
they go on: 25 cycles after the hips have stopped the chest has turned 42 degrees more against them and the head 59, and in all the chest turns 80 and the head 98. In half of the walks everything beats together, in the other half
the chest comes 1 to 8 and the head 4 to 12 cycles later. So late alone cures no block: `bend` is the half that counts."""
import math
import numpy as np
from .rig import _bent, _known, euler
from .follow import _vec, _mat, _part


def spring(x, lag, over=.05, loop=False, settle=10):
    """x (cycles, n), told: the same, as a weight on a spring does it, `lag` cycles late, going past by the share `over`."""
    x = np.asarray(x, float)
    if lag <= 0: return x.copy()
    o = min(max(over, 1e-3), .6); z = -math.log(o) / math.hypot(math.pi, math.log(o)); w = 2 * z / lag; n = len(x); y = np.vstack([x] * 5) if loop else x; out = np.empty_like(y); p, v = y[0].copy(), np.zeros(x.shape[1]); m = max(1, math.ceil(w * 4))
    for i, t in enumerate(y):
        for _ in range(m): v = v + (w * w * (t - p) - 2 * z * w * v) / m; p = p + v / m
        out[i] = p
    if loop: return out[-n:]
    f = np.clip((n - 1 - np.arange(n)) / max(1, settle), 0, 1)[:, None]; return x + (out - x) * f


def follow(rig, clips, chain, lag=6., soft=1., over=.05, bend=1., hit=None, feet=(), hang=None, stand=8., skin=None, after=None, settle=10, most=70., floor=None, clear=()):
    """clips: one name, or the names of a warning and its blow, which are one movement. chain: joints from the hips outward; the first is told and does not move from its keys, each next one comes later.
    lag: how many cycles the LAST one comes after the first (the others in between; or one number a joint: [0, 1, 2, 4]). over: the share by which each goes past where it was told and comes back (heavy flesh 0 to .1, what dangles .2 and
    more). soft: how much of the spring, 0 to 1. bend: how much more each piece turns against the one before it than in your keys: a number, or {joint: number}; 1.3 to 1.8 on the trunk, 1 on neck and head when the head aims at
    something. hit: the cycle of the blow, from the start of the first clip: there every part is where it was told, to a few degrees; what comes late comes after it.
    feet: joint names (upper, middle, end) of each leg: an end lower than `stand` over the floor in your key stays where it stands, one in the air goes along. hang: {joint: cycles of one swing, or (cycles, how much, most degrees)}: what
    hangs on the body and is swung by it: locks, turf, horns on a stalk, a tail, a load. A piece of ONE skin (a coat in four parts) no more than 10 to 14 degrees, or it tears open at the seams; free locks 25. floor: the chin goes no deeper than this (0, -20 for one that
    digs): shoulders and neck are bent up until it is so; clear: joints on the head that count, the jaw. after(pose, cycle): the last word on every key, for `share` and the like. Returns what was done, for a print."""
    names = [clips] if isinstance(clips, str) else list(clips); C = [rig.clips[n] for n in names]; begin = np.cumsum([0] + [c['length'] for c in C]); N = int(begin[-1]); loop = bool(C[0].get('loop')) and len(C) == 1; skin = skin or getattr(rig, 'skin', None)
    hang = dict(hang or {}); _known(rig, dict.fromkeys([*chain, *hang, *(j for l in feet for j in l)])); keys = [(int(b + t), c, t, p) for c, b in zip(C, begin) for t, p in sorted(c['keys'].items()) if not (loop and t >= N)]; ts = [k[0] for k in keys]
    n = len(chain); L = [float(lag) * i / max(1, n - 1) for i in range(n)] if np.ndim(lag) == 0 else [float(x) for x in lag]; B = bend if isinstance(bend, dict) else {j: bend for j in chain}
    F = {j: [rig.frame(k[3], j)[0] for k in keys] for j in chain}
    ref = {j: _mean(F[j]) if loop else F[j][0] for j in chain}; t_ = np.arange(N); told = {}
    for j in chain:                                                                     # every turn in the world against its stand, cycle by cycle, never a jump by a whole turn
        v = [np.zeros(3)]
        for M in F[j]:
            a = _vec(M @ ref[j].T); l = np.linalg.norm(a); a = min((a + a / l * 360 * q for q in (-1, 0, 1)), key=lambda b: np.linalg.norm(b - v[-1])) if l > 1e-6 else a; v.append(a)
        v = np.array(v[1:]); x = ts + [N] if loop else ts; v = np.vstack([v, v[:1]]) if loop else v; told[j] = np.array([np.interp(t_, x, v[:, i]) for i in range(3)]).T
    sprung = {}
    for j, l in zip(chain, L):
        x = told[j]
        if hit is not None and l:                                                       # told ahead of time until the blow, so that the late one is there when it lands
            w = np.clip(t_ / 12, 0, 1) * np.clip((hit + 4 - t_) / 6, 0, 1); u = np.clip(t_ + l * w, 0, N - 1); x = np.array([np.interp(u, t_, told[j][:, i]) for i in range(3)]).T
        sprung[j] = told[j] + (spring(x, l, over, loop, settle) - told[j]) * soft if l else told[j]
    out = []
    def lay(k, f):
        """the pose of key k with the share f of what the springs and the bend add"""
        T, _, _, p = keys[k]; q = dict(p); prev = None; prev0 = None
        for j in chain:
            W0 = _mat(told[j][T]); W = _mat(sprung[j][T])
            if prev is None: new = W
            else: r = _vec(W @ prev0.T); a = np.linalg.norm(r); g = B.get(j, 1.); r = r * (min(a * g, max(a, most)) / a if a > 1e-6 else 1.); new = _mat(r) @ prev
            prev0, prev = W, new; M = _part(W0, new, f) @ ref[j]; A = rig.frame(q, rig.J[j]['parent'])[0]; q[j] = tuple(float(x) for x in euler(A.T @ M))
        return q
    legs = []
    for T, _, _, p in keys:
        row = []
        for l in feet:
            lo = rig.low(p, skin, [l[2]]) if skin is not None else rig.world(p, l[2])[1] - rig.J[l[2]]['pivot'][1]; w = min(1., max(0., (lo - stand) / (3 * stand + 12))); row.append((l, rig.world(p, l[2]), rig.frame(p, l[2])[0], _bent(rig, p, l, (0, 0, -1)), w, _far(rig, p, l, rig.world(p, l[2]))))
        legs.append(row)
    share = np.ones(len(keys))
    for k in range(len(keys)):                                                          # a leg that stands must reach: where it cannot, there is less of it
        for f in (1., .8, .6, .4, .2, 0.):
            q = lay(k, f)
            if all(_far(rig, q, l, E) <= max(1.0, far) + .004 for l, E, _, _, w, far in legs[k] if w < .5): break
        share[k] = f
    x = np.array(ts, float); share = np.array([min(1., min(s + abs(a - b) / 40 for a, s in zip(x, share))) if not loop else min(1., min(s + min(abs(a - b), N - abs(a - b)) / 40 for a, s in zip(x, share))) for b in x])
    for k, (T, c, t, p) in enumerate(keys): out.append(lay(k, share[k]))
    def plant(k, q):
        for l, E, M, pole, w, _ in legs[k]:
            at, own = rig.world(q, l[2]), rig.frame(q, l[2])[0]; to = E * (1 - w) + at * w; rig.reach(q, l, to, pole); rig.put(q, l[2], to, _part(M, own, w))
    if floor is not None and skin is not None and n > 2:                                    # a head that would go into the ground
        for q in out:
            for _ in range(60):
                if rig.low(q, skin, [*chain[-2:], *clear]) >= floor: break
                for j, a in zip(chain[-3:], (1.1, 1.2, .3)): x, y, z = q.get(j, (0, 0, 0)); q[j] = (x + a, y, z)          # the shoulders and the neck come up, the face keeps looking where it looked
    for k, q in enumerate(out): plant(k, q)
    for j, how in hang.items():                                                          # what hangs on is swung by the body: one spring each through the whole movement
        per, much, top = (*how, 1., 38.)[:3] if isinstance(how, (tuple, list)) and len(how) == 1 else (*how, 38.)[:3] if isinstance(how, (tuple, list)) else (how, 1., 38.); up = rig.J[j]['parent']; size = _long(rig, skin, j); R0 = rig.frame(out[0], up)[0]; V = np.array([_vec(rig.frame(q, up)[0] @ R0.T) for q in out]); X = np.array([rig.world(q, j) for q in out]) / size * 57.3
        V = np.c_[V[:, 0] + .5 * X[:, 1] - .7 * X[:, 2], V[:, 1], V[:, 2] + .7 * X[:, 0]]; x = ts + [N] if loop else ts; V = np.vstack([V, V[:1]]) if loop else V; S = np.array([np.interp(t_, x, V[:, i]) for i in range(3)]).T
        S = np.array([S[(np.arange(i - 2, i + 3) % N) if loop else np.clip(np.arange(i - 2, i + 3), 0, N - 1)].mean(0) for i in range(N)]); r = (spring(S, per / 5., .30, loop, settle) - S) * much; r = top * np.tanh(r / top)
        for k, q in enumerate(out):
            was = q.get(j, (0, 0, 0)); lim = min(-8., rig.low(keys[k][3], skin, [j])) - 2 if skin is not None else -1e9
            for f in (1., .6, .3, 0.):                                                  # it swings no deeper into the ground than it hung
                q[j] = tuple(float(a + f * b) for a, b in zip(was, r[ts[k]]))
                if skin is None or rig.low(q, skin, [j]) >= lim: break
    for (T, c, t, p), q in zip(keys, out):
        if after: after(q, T)
        c['keys'][t] = {j: tuple(float(x) for x in v) if isinstance(v, (tuple, list, np.ndarray)) else v for j, v in q.items()}
    if loop and N in C[0]['keys']: C[0]['keys'][N] = dict(C[0]['keys'][min(C[0]['keys'])])
    own = lambda P, j: np.ptp(np.array([_vec(rig.frame(q, j)[0] @ rig.frame(q, chain[0])[0].T @ (rig.frame(P[0], j)[0] @ rig.frame(P[0], chain[0])[0].T).T) for q in P]), axis=0).max()
    return dict(clips=names, lag=[round(x, 1) for x in L], reached=round(float(share.min()), 2), turns_against_the_hips={j: f'{own([k[3] for k in keys], j):.0f} -> {own(out, j):.0f}' for j in chain[1:]})


def _mean(Ms):
    U, _, V = np.linalg.svd(np.sum(Ms, axis=0)); return U @ np.diag([1, 1, np.linalg.det(U @ V)]) @ V


def _far(rig, p, l, E):
    """how much of its length a leg needs to have its end at E"""
    J = rig.J; return float(np.linalg.norm(np.array(E) - rig.world(p, l[0]))) / (math.dist(J[l[0]]['pivot'], J[l[1]]['pivot']) + math.dist(J[l[1]]['pivot'], J[l[2]]['pivot']))


def _long(rig, skin, j):
    """how long a hanging piece is, from its joint to its end"""
    if skin is not None:
        own = set(rig.J[j]['own']); P = np.array([p for p, l in zip(skin.P, skin.L) if l in own], float)
        if len(P): return max(30., float(np.linalg.norm(P - rig.J[j]['pivot'], axis=1).max()))
    return 120.
