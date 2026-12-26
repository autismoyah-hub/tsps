"""Real creatures spoilt on purpose: the CHECK that lies among the pairs of every round (pair.py, judge.py). Judges who do not find these see nothing, and what else they say means nothing.

A movement (of a real clip on its own body, as many cycles long as the real one):
    slide   the whole body glides over the ground, to and fro, by a fifth of its size
    block   the stand, carried as one stiff piece by the best single turn and shift of every real key
    back    the real keys in the order of a film run backwards
    even    the same way of the body at one speed from the first cycle to the last. NOT used as a check: Opus overlooked it on a lizard 2 times of 4
A standing body:
    flat    every face its own plane, no smooth light        thin     the front legs half as thick        low    knees and elbows lower on legs of the same length

STOCK: only what Opus found every time it was asked (26 December, W11: some 30 attacks, 4 walks, 4 deaths; standing 2 to 4 each). Deaths: run backwards is out, 98 sure at a glance proves only that somebody looked; the ocelot's as a stiff block too, overlooked 2 of 2.
A check found says: these judges look and see something GROSS. It does not say that they would see something small."""
import contextlib, copy, io, json
from pathlib import Path
import numpy as np
from .asset import game, read_clip

MOVES = dict(attack={13029: ('slide', 'block', 'back'), 14545: ('back', 'slide')}, walk={13029: ('slide', 'back'), 14545: ('slide',)}, death={13029: ('slide',), 14545: ('slide',)})          # npc: how
CLIPS = {13029: dict(attack=11045, death=11046, walk=11043), 14545: dict(attack=12496, death=12497, walk=9090)}
STILL = {13006: ('flat', 13133), 13133: ('low', None), 14550: ('thin', 12976)}          # npc: (how, the real one beside it when two different creatures are asked about; None: overlooked there, 2 of 4)
LEGS = {13133: dict(front=(6, 15), hind=(45, 54), front_mid=(70, 112), hind_mid=(66, 126), foot=8), 14550: dict(front=(11, 18))}          # joints the legs hang from; heights of the joints between hip and foot


# ---------------------------------------------------------------- movement
def points(R, pose):
    """Every point of the body in this pose."""
    P = np.array(R.skin.P, float); out = P.copy(); own = {l: j for j, d in R.J.items() for l in d['own']}; F = {}
    for i, l in enumerate(R.skin.L):
        j = own.get(l, l if l in R.J else None)
        if j is None: continue
        if j not in F: F[j] = R.frame(pose, j)
        out[i] = F[j][0] @ P[i] + F[j][1]
    return out


def rigid(A, P):
    """(Q, t): the turn and shift that bring the points A nearest to P."""
    a, b = A - A.mean(0), P - P.mean(0); U, _, Vt = np.linalg.svd(a.T @ b); d = np.sign(np.linalg.det(U @ Vt)); Q = (U @ np.diag([1, 1, d]) @ Vt).T; return Q, P.mean(0) - Q @ A.mean(0)


def between(a, b, u):
    o = {}
    for k in set(a) | set(b):
        z = (1, 1, 1) if k.endswith('.scale') else (0, 0, 0); x, y = np.array(a.get(k, z), float), np.array(b.get(k, z), float); d = y - x
        if '.' not in k: d = (d + 180) % 360 - 180          # an angle: the short way round
        o[k] = tuple(x + u * d)
    return o


def even(X, K, L):
    """The way the points go, walked at one speed in as many keys."""
    s = np.array([0] + [np.linalg.norm(a - b, axis=1).mean() for a, b in zip(X, X[1:])]).cumsum(); m = len(L); E = []
    for x in np.linspace(0, s[-1], m): i = min(int(np.searchsorted(s, x, 'right')) - 1, m - 2); E.append(between(K[i], K[i + 1], (x - s[i]) / max(1e-6, s[i + 1] - s[i])))
    return E, np.diff(np.round(np.linspace(0, sum(L), m + 1))).astype(int).tolist()


def slide(K, L, root, far):
    """In keys of three cycles at most, so that the gliding is smooth."""
    S, H, t = [], [], 0; T = sum(L)
    for p, l in zip(K, L):
        while l > 0: h = min(3, l) if l != 4 else 2; q = dict(p); x = q.get(root + '.move', (0, 0, 0)); q[root + '.move'] = (x[0], x[1], x[2] - far * np.sin(2 * np.pi * t / T)); S.append(q); H.append(h); t += h; l -= h
    return S, H


def block(R, X, K, u, root):
    M, _ = R.frame(K[0], root); p0 = R.world(K[0], root); O = []
    for x in X:
        Q, t = rigid(X[0][u], x[u]); p = dict(K[0]); R.put(p, root, Q @ p0 + t, Q @ M); v = p[root + '.move']; p[root + '.move'] = (v[0], v[1] + max(0, x[u][:, 1].min() - points(R, p)[u][:, 1].min()), v[2]); O.append(p)          # never under the ground
    return O


def movement(npc, seq, hows, folder):
    """A folder with an asset.json whose clips are "real" (the game's, written by the same hand as the others) and each of `hows`. Only bodies with classic joints."""
    from .skeleton import Real
    g = game(); c = g.npc(npc); d = Path(folder); d.mkdir(parents=True, exist_ok=True); k = read_clip(seq); L = [int(x) for x in k['lengths']]
    with contextlib.redirect_stdout(io.StringIO()): R = Real(g.body(npc), npc, {})
    K = [R.pose(seq, i) for i in range(len(L))]; X = [points(R, p) for p in K]; u = np.unique(np.array(R.skin.F)); roots = [j for j in R.J if not R.J[j]['parent']]; root = max(roots, key=lambda r: sum(r in R.chain(j) for j in R.J)); size = np.ptp(X[0][u], axis=0)
    made = dict(real=lambda: (K, L), even=lambda: even([x[u] for x in X], K, L), slide=lambda: slide(K, L, root, .22 * max(size[1], size[2])), block=lambda: (block(R, X, K, u, root), L), back=lambda: (K[::-1], L[::-1]))
    for h in ('real', *hows): keys, lens = made[h](); R.clip(h, sum(lens), dict(zip(np.cumsum([0] + lens[:-1]).tolist(), keys)), hold=lens, ease='hold', priority=6)
    with contextlib.redirect_stdout(io.StringIO()): R.write(d / 'clips')
    (d / 'asset.json').write_text(json.dumps(dict(name=f'{npc}', kind='creature', models=list(c['models']), recolor=c['recolor'], size=c['size'], scale=c['scale'], ambient=c['ambient'], contrast=c['contrast'], peers=[npc], clips={h: f'clips/{h}' for h in ('real', *hows)}))); return d


# ---------------------------------------------------------------- standing
def _legs(m, npc, which):
    """For each leg of the pair: how far every point belongs to it."""
    from .skeleton import tree
    J = {j['origin']: j for j in tree(read_clip(game().npc(npc)['animations'][0])['frames'][0][1])}; return [np.isin(m.L, list(J[k]['moved'])) for k in LEGS[npc][which]]


def flat(m, npc): m.d['render_types'] = [1] * len(m.F)


def thin(m, npc, f=.5):
    V = m.V * [1, -1, 1.]
    for w in _legs(m, npc, 'front'):
        q = np.flatnonzero(w); P = V[q]; top, low = P[:, 1].max(), P[:, 1].min(); h = (top - low) * .09; c = []
        for y in P[:, 1]: k = np.exp(-.5 * ((P[:, 1] - y) / h) ** 2); c.append((P[:, (0, 2)] * k[:, None]).sum(0) / k.sum())          # the middle of the leg at this height
        t = np.clip((top - P[:, 1]) / (.22 * (top - low)), 0, 1); c = np.array(c); V[np.ix_(q, (0, 2))] = c + (P[:, (0, 2)] - c) * (1 + (f - 1) * t)[:, None]
    m.d['vertices'] = np.rint(V * [1, -1, 1]).astype(int).tolist()


def low(m, npc, by=.33):
    V = m.V * [1, -1, 1.]; e = LEGS[npc]
    for which in ('front', 'hind'):
        for w in _legs(m, npc, which):
            q = np.flatnonzero(w); y = V[q, 1]; top, foot = y.max(), e['foot']; h = top - foot; mid = sorted(e[which + '_mid']); new = [max(x - by * h, foot + .08 * h) for x in mid]
            for a in range(1, len(new)): new[a] = max(new[a], new[a - 1] + .12 * h)
            V[q, 1] = np.interp(y, [-99, foot, *mid, top], [-99, foot, *new, top])
    m.d['vertices'] = np.rint(V * [1, -1, 1]).astype(int).tolist()


def standing(npc, how, folder):
    """A folder with that body, spoilt."""
    g = game(); c = g.npc(npc); d = Path(folder); d.mkdir(parents=True, exist_ok=True); m = g.body(npc); m.d = copy.deepcopy(m.d); dict(flat=flat, thin=thin, low=low)[how](m, npc); m.save(d / 'model.bin')
    (d / 'asset.json').write_text(json.dumps(dict(name=f'{npc}', kind='creature', models=['model.bin'], size=c['size'], scale=c['scale'], ambient=c['ambient'], contrast=c['contrast'], peers=[npc], clips=dict(idle=c['animations'][0])))); return d
