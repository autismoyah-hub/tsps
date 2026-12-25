"""A real way laid ONTO keys of your own, for the big thing a boss does: a warning and the blow after it, which a server plays as two or three clips.

The idea stays yours (the wings that shut, the face that opens, the fall); what a hand-made one lacks is the body under it: it goes up once, stands in one pose through the wait, comes down in one piece and rests.
`onto` takes the clips you have keyed, played one after the other, and adds to every key what the hips, chest and head of a real creature do at that moment of the same act: the wind-up in the first
half second, a slow coming and going at the top for as long as the server waits, the blow on the cycle you name, a long way back. Hands and feet that stand on the floor in your key stay there (or take
the real one's step); the rest goes along with the body. Names, lengths and holds of the clips do not change.

    onto(R, s, ['warn', 'slam'], 'slam', hit=121, back=430, pelvis='pelvis', between=['loin'], chest='chest', neck=['neck'], head='head', limbs=[('thighL','shinL','footL'), ...], k=.5)      # last thing before R.write

hit: the cycle of the blow, counted from the start of the first clip. k: how much of the real one: .3 seasons, .6 leads. Look at it, and measure: osrs.py lineup --special --clip warn,slam."""
import json, math
from pathlib import Path
import numpy as np
from .follow import Follow, _vec, _mat, _part
from .rig import _bent, _known, euler, rot


def when(t, top, src_hit, src_end, hit, end, wait=None, rock=7., period=52.):
    """The cycle of the real one at cycle t of ours: to its highest gather at its own pace, there to and fro while the server waits, the blow on time, and back over what is left."""
    up = min(hit - 6., max(top, 24.)) if wait is None else wait; fall = max(2., min(src_hit - top, 12.)); go = hit - fall
    if up >= go - 4: return t * top / max(1., go) if t <= go else top + (t - go) / fall * (src_hit - top) if t <= hit else src_hit + (t - hit) * (src_end - src_hit) / max(1., end - hit)
    if t <= up: return top * t / up
    if t <= go: w = min(1., (t - up) / 12, (go - t) / 6); return top - rock * min(1., top / 24) * w * (.5 - .5 * math.cos(math.tau * (t - up) / period))
    if t <= hit: return top + (t - go) / fall * (src_hit - top)
    return src_hit + (t - hit) * (src_end - src_hit) / max(1., end - hit)


def dry(rig, skin, p, own, body, held=(), deep=8., most=60., rounds=14):
    """What hangs, trails or bends into the ground is laid on it: the piece is turned up at its root (a wing, a tail, a tooth in its socket), and a leg or arm that stands is swung out at knee or elbow while its end stays where
    it is. own: the pose before (what was in the ground there may stay as deep). body: joints that are never turned here. held: limbs (upper, middle, end) whose end stands. most: degrees one piece may be turned."""
    J = rig.J; parts = {}; idx = {}; legs_ = {j: l for l in held for j in l}; spent = {}
    for j in J:
        lab = set(J[j]['own']); P = np.array([q for q, l in zip(skin.P, skin.L) if l in lab], float)
        if len(P): parts[j] = P
    def deepest(q, j): M, t = rig.frame(q, j); y = parts[j] @ M.T + t; i = int(np.argmin(y[:, 1])); return y[i]
    lim = {j: min(-deep, float(deepest(own, j)[1])) for j in parts}
    for _ in range(rounds):
        low = [(deepest(p, j), j) for j in parts if j not in body and spent.get(j, 0) < 3]; low = sorted(((v[1] - lim[j], j, v) for v, j in low if v[1] < lim[j] - 1), key=lambda x: x[0])
        if not low: break
        miss, j, v = low[0]; spent[j] = spent.get(j, 0) + 1
        if j in legs_ and j == legs_[j][2]:                                             # the end itself: it steps up by what is missing
            l = legs_[j]; E = rig.world(p, j) + np.array((0., -miss, 0.)); M = rig.frame(p, j)[0]; b = _bent(rig, p, l, (0, 0, -1)); rig.reach(p, l, E, b); rig.put(p, j, E, M); continue
        if j in legs_:
            l = legs_[j]; E = rig.world(p, l[2]); M = rig.frame(p, l[2])[0]; A = rig.world(p, l[0]); n = (E - A) / max(1e-6, np.linalg.norm(E - A)); b = np.array(_bent(rig, p, l, (0, 0, -1)), float); best = None; was = {k: p.get(k) for k in (*l, *(x + '.move' for x in l))}
            for a in sorted(range(-90, 91, 15), key=abs):
                q = dict(p); c, s_ = math.cos(math.radians(a)), math.sin(math.radians(a)); rig.reach(q, l, E, b * c + np.cross(n, b) * s_ + n * (n @ b) * (1 - c)); rig.put(q, l[2], E, M); y = min(float(deepest(q, x)[1]) - lim[x] for x in l[:2] if x in parts)
                if best is None or y > best[0] + 1: best = (y, q)
                if y >= -1: break
            p.update(best[1]); continue
        a = j
        while J[a]['parent'] and J[a]['parent'] not in body and J[a]['parent'] not in legs_: a = J[a]['parent']
        X = rig.world(p, a); d = v - X; r = float(np.linalg.norm(d)); flat = np.array((d[0], 0., d[2])); h = float(np.linalg.norm(flat))
        if r < 1 or a in body: continue
        flat = flat / h if h > 1 else np.array((0., 0., 1.)); up = math.degrees(math.asin(max(-1., min(1., (d[1] - miss) / r))) - math.asin(max(-1., min(1., d[1] / r)))); up = min(up, most / 2); ax = np.cross(d / r, (0., 1., 0.)) if h > 1 else np.array((1., 0., 0.)); ax = ax / max(1e-6, np.linalg.norm(ax))
        M = rig.frame(p, a)[0]; K = _mat(ax * up); rig.put(p, a, X, K @ M)
    return p


def onto(rig, skin, clips, kind, hit, back, pelvis='pelvis', between=(), chest='chest', neck=(), head=None, limbs=(), k=.5, turn=1., flex=1.3, step=1., side=1, nod=1., wait=None, hang=None, late=0., stand=8., top=None, clear=(), rock=7., alive=1., keep=()):
    """limbs: joint names (upper, middle, end) of every leg and arm that may stand on something; two of them with 'L' and 'R' on the same end take the real one's steps. hang: {joint: cycles of a swing} for what
    dangles: a lamp, a beard, ears, a tail in links. late: cycles by which neck and head run behind. stand: an end lower than this over the floor in your key is held where it is. clear: more joints that must not
    go into the floor. keep: joints that ARE the idea and stay turned in the world as you keyed them, whatever the back does under them (wings that shut round you, a shield, a door). top: the real one's cycle that is held through the wait (default: its highest gather). Returns what was done, for a print."""
    C = [rig.clips[n] for n in clips]; begin = np.cumsum([0] + [c['length'] for c in C]); end = int(begin[-1]); F = Follow(rig, [], [], back, kind, side, k=k, turn=turn, flex=flex, nod=nod, pelvis=pelvis, between=between, chest=chest, neck=neck, head=head, skin=skin)
    _known(rig, dict.fromkeys([j for l in limbs for j in l] + list(hang or {}))); at = F.S['at']; top = at[1] if top is None else top; mids = [np.mean([rig.J[l[2]]['pivot'][2] for l in limbs])] if limbs else [0]; zs = [rig.J[l[2]]['pivot'][2] for l in limbs]; mid = (min(zs) + max(zs)) / 2 if zs else 0; four = F.S['legs'] == 4 and zs and max(zs) - min(zs) > .25 * back
    who = [(('F' if four and rig.J[l[2]]['pivot'][2] < mid else 'H') + ('L' if rig.J[l[2]]['pivot'][0] > 0 else 'R')) for l in limbs]; body = [pelvis, *between, *([chest] if chest else []), *neck, *([head] if head else []), *clear]; J = rig.J; long = lambda l: math.dist(J[l[0]]['pivot'], J[l[1]]['pivot']) + math.dist(J[l[1]]['pivot'], J[l[2]]['pivot'])
    u_of = lambda t: when(t, top, at[2], F.length, hit, end, wait, rock); m = -1 if F.mirror else 1; flip = {'L': 'R', 'R': 'L'}; worst = 0.; keys = []; stood = {}; rel = lambda p, j: rig.frame(p, j)[0]
    for c, b in zip(C, begin):
        for t, p in c['keys'].items():
            T = b + t; u = u_of(T); F.base = p; q = F.trunk(u)
            if late and F.neck:                                                         # neck and head a little behind
                F.base = p; z = F.trunk(u_of(max(0, T - late)))
                for j in F.neck: q[j] = z[j]
            if alive and T < hit:                                                       # nothing alive holds still while it waits
                w = alive * min(1., T / 20, (hit - T) / 8); s_ = lambda per, ph: math.sin(math.tau * (T / per + ph)); A = _mat(np.array((1.6 * s_(47, .1), 0, 0)) * w)
                for i, j in enumerate(F.neck): a, y, r = q.get(j, (0, 0, 0)); q[j] = (a + 2.2 * w * s_(43, .3 + .1 * i), y + 3.4 * w * s_(71, .2 + .1 * i), r + 1.6 * w * s_(59, .6))
            hold = []
            for l, n in zip(limbs, who):
                lo = rig.low(p, skin, [l[2]])
                if lo > stand and rig.world(p, l[2])[1] > stand + .12 * back: continue
                n0 = n[0] + (flip[n[1]] if F.mirror else n[1]); row = F._row(F.S['feet'][n0], u) if n0 in F.S['feet'] else np.zeros(7); E = rig.world(p, l[2]) + np.array((row[0] * m, max(0, row[1]), row[2])) * back * k * step; hold.append((l, E, rel(p, l[2]), _bent(rig, p, l, (0, 0, -1))))
            for _ in range(20):                                                         # what stands must reach: the body comes down to it, it does not hang
                far = max([float(np.linalg.norm(E - rig.world(q, l[0]))) - .985 * long(l) for l, E, *_ in hold] + [0.])
                if far <= .5: break
                x, y, z = q.get(pelvis + '.move', (0, 0, 0)); d = np.sum([(E - rig.world(q, l[0])) / max(1., np.linalg.norm(E - rig.world(q, l[0]))) * max(0., np.linalg.norm(E - rig.world(q, l[0])) - .985 * long(l)) for l, E, *_ in hold], axis=0); d = d / max(1e-6, np.linalg.norm(d)) * max(far, .5); q[pelvis + '.move'] = (x + .8 * d[0], y + d[1], z + .8 * d[2])
            lo, own = rig.low(q, skin, body), rig.low(p, skin, body)
            if lo < min(1., own): x, y, z = q.get(pelvis + '.move', (0, 0, 0)); q[pelvis + '.move'] = (x, y + min(1., own) - lo, z)
            for j in keep: at_, a_ = rig.world(q, j), rel(p, j); rig.put(q, j, at_, _part(rel(q, j), a_, .85))
            for l, E, M, pole in hold: r = rig.reach(q, l, E, pole); worst = max(worst, float(r)); rig.put(q, l[2], rig.world(q, l[2]) if r > 1 else E, M); q[l[2] + '.move'] = tuple(np.zeros(3)) if r <= 1.02 else q[l[2] + '.move']
            keys.append((T, c, t, q)); stood[T] = [h[0] for h in hold]
    if hang:                                                                            # what dangles is swung by the body: one spring each, over all the clips together
        ts = [k_[0] for k_ in keys]
        for j, per in hang.items():
            up = J[j]['parent']; V = np.array([_vec(rel(k_[3], up) @ rel(k_[2 + 1], up).T if False else rel(k_[3], up) @ rel(keys[0][3], up).T) for k_ in keys]); X = np.array([rig.world(k_[3], j) for k_ in keys]) / (.45 * back) * 57.3; V = np.c_[V[:, 0] + .35 * X[:, 1], V[:, 1] - .35 * X[:, 0], V[:, 2]]
            S = np.array([[np.interp(t, ts, V[:, i]) for i in range(3)] for t in range(end + 1)]); S = np.apply_along_axis(lambda a: np.convolve(np.pad(a, 2, 'edge'), np.ones(5) / 5, 'valid'), 0, S); G = np.gradient(S, axis=0); r = np.zeros((end + 1, 3)); v = np.zeros(3); w = math.tau / per
            for t in range(1, end + 1): v = v - w * w * r[t - 1] - .6 * w * v - (G[t] - G[t - 1]); r[t] = r[t - 1] + v
            r = 34 * np.tanh(r / 34)
            for T, c, t, q in keys: f = min(1., (end - T) / 10); q[j] = tuple(a + b * f for a, b in zip(q.get(j, (0, 0, 0)), r[T]))
    for T, c, t, q in keys: dry(rig, skin, q, c['keys'][t], [*body, *keep], stood[T])
    for T, c, t, q in keys: c['keys'][t] = {j: tuple(float(x) for x in v) if isinstance(v, (tuple, list, np.ndarray)) else v for j, v in q.items()}
    return dict(clips=clips, way=F.S['who'], top=round(float(top)), hit=hit, end=end, reach=round(worst, 2))


def strut(rig, skin, clip, kind, back, pelvis='pelvis', between=(), chest='chest', neck=(), head=None, limbs=(), k=1., flex=1.2, lift=1.5, hang=None, clear=(), nod=1.):
    """The same for a walk: what the hips, chest and head of a real walker do through its stride, laid onto yours in step with your own hind feet. Feet on the floor stay exactly where your gait has them
    (nothing slips); those in the air are lifted `lift` times as high. kind: a walk in walks.json: lynx, bear, drake, jaguar on four legs, giant, minotaur, demon, avatar on two. hang: as in `onto`, swung round and round so that the loop closes."""
    S = json.loads(Path(__file__).with_name('walks.json').read_text())[kind]; c = rig.clips[clip]; T = c['length']; ts = sorted(t for t in c['keys'] if t < T); own = {t: c['keys'][t] for t in ts}; J = rig.J; st = np.cumsum([0] + S['hold']); L = float(st[-1]); W = np.array(S['hold'], float) / L
    def loop(rows, u):
        rows = np.array(rows, float); x = (u % 1) * L; i = int(np.searchsorted(st, x, 'right')) - 1; w = (x - st[i]) / S['hold'][i]; b = rows[(i + 1) % len(rows)].copy(); n = min(6, rows.shape[1]); b[-3:] += 360 * np.round((rows[i][-3:] - b[-3:]) / 360) if rows.shape[1] in (3, 6) else 0; return rows[i] + (b - rows[i]) * w
    def first(z, t): z = np.array(z) - np.mean(z); a = np.angle(np.sum(z * np.exp(-2j * np.pi * np.array(t)))); return a / (2 * np.pi)          # where in the stride a foot is, by the first wave of its going back and forth
    zs = [J[l[2]]['pivot'][2] for l in limbs]; hind = [l for l, z in zip(limbs, zs) if z >= max(zs) - .3 * (max(zs) - min(zs) + 1e-6)]; left = max(hind, key=lambda l: J[l[0]]['pivot'][0]); mine = first([rig.world(own[t], left[2])[2] for t in ts], [t / T for t in ts]); his = first([r[2] for r in S['feet']['HL']], st[:-1] / L); shift = mine - his
    mean = {n: (np.array(S[n], float) * W[:, None]).sum(0) for n in ('pelvis', 'chest', 'head') if n in S}; body = [pelvis, *between, *([chest] if chest else []), *neck, *([head] if head else []), *clear]
    def turn(n, u, f): a, b = loop(S[n], u)[-3:], mean[n][-3:]; return _mat(_vec(rot(*a) @ rot(*b).T) * f)
    keys = []
    for t in ts:
        p = own[t]; q = dict(p); u = t / T + shift; at = (loop(S['pelvis'], u) - mean['pelvis'])[:3] * back * k; P, X = turn('pelvis', u, k), turn('chest', u, k); X = _mat(_vec(X @ P.T) * flex) @ P; D = turn('head', u, k * nod) if 'head' in S else X; M0 = {j: rig.frame(p, j)[0] for j in body}
        q[pelvis + '.move'] = tuple(np.array(p.get(pelvis + '.move', (0, 0, 0)), float) + at); F = [*between, *([chest] if chest else [])]; N = [*neck, *([head] if head else [])]
        def put(j, M): A = rig.frame(q, J[j]['parent'])[0]; q[j] = tuple(float(x) for x in euler(A.T @ M))
        put(pelvis, P @ M0[pelvis]); [put(j, _part(P, X, (i + 1) / len(F)) @ M0[j]) for i, j in enumerate(F)]; [put(j, _part(X, D, (i + 1) / len(N)) @ M0[j]) for i, j in enumerate(N)]
        lo, was = rig.low(q, skin, body), rig.low(p, skin, body)
        if lo < min(1., was): x, y, z = q[pelvis + '.move']; q[pelvis + '.move'] = (x, y + min(1., was) - lo, z)
        G = [(l, rig.world(p, l[2]), rig.frame(p, l[2])[0], _bent(rig, p, l, (0, 0, -1)), J[l[2]]['pivot'][1]) for l in limbs]; G = [(l, E + np.array((0., max(0., rig.low(p, skin, [l[2]]) - 2) * (lift - 1), 0.)), M, b) for l, E, M, b, y0 in G]; reach_ = lambda l: math.dist(J[l[0]]['pivot'], J[l[1]]['pivot']) + math.dist(J[l[1]]['pivot'], J[l[2]]['pivot'])
        for _ in range(12):
            far = max(float(np.linalg.norm(E - rig.world(q, l[0]))) - .99 * reach_(l) for l, E, *_ in G)
            if far <= .3: break
            x, y, z = q[pelvis + '.move']; q[pelvis + '.move'] = (x, y - max(far, .4), z)
        for l, E, M, b in G: rig.reach(q, l, E, b); rig.put(q, l[2], E, M)
        keys.append((t, q))
    if hang:
        tt = [t for t, _ in keys] + [T]
        for j, per in hang.items():
            up = J[j]['parent']; R0 = rig.frame(keys[0][1], up)[0]; V = np.array([_vec(rig.frame(q, up)[0] @ R0.T) for _, q in keys]); X = np.array([rig.world(q, j) for _, q in keys]) / (.45 * back) * 57.3; V = np.c_[V[:, 0] + .35 * X[:, 1], V[:, 1] - .35 * X[:, 0], V[:, 2]]; V = np.vstack((V, V[:1])); w = math.tau / per; r = np.zeros(3); v = np.zeros(3); out = {}
            S_ = np.array([[np.interp(t % T, tt, V[:, i]) for i in range(3)] for t in range(T)]); S_ = np.array([np.mean([S_[(t + d) % T] for d in range(-2, 3)], 0) for t in range(T)]); G_ = (np.roll(S_, -1, 0) - np.roll(S_, 1, 0)) / 2
            for t in range(6 * T): v = v - w * w * r - .6 * w * v - (G_[t % T] - G_[(t - 1) % T]); r = r + v; out[t % T] = r
            for t, q in keys: q[j] = tuple(a + b for a, b in zip(q.get(j, (0, 0, 0)), 30 * np.tanh(out[t] / 30)))
    for t, q in keys: dry(rig, skin, q, own[t], body, limbs)
    for t, q in keys: c['keys'][t] = {j: tuple(float(x) for x in v) if isinstance(v, (tuple, list, np.ndarray)) else v for j, v in q.items()}
    if T in c['keys']: c['keys'][T] = dict(c['keys'][0])
    return dict(clip=clip, way=S['who'], shift=round(shift, 2))
