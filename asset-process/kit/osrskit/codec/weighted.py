"""Weighted skins and their clips (the newer system: frame base with bones, archive 22 curves), written from the same Rig poses as classic
clips, and read back for our checks. The client blends each vertex between up to four bones, so a bend stays smooth where a classic skin
needs rings.

  weights(faces, bone of each vertex, rounds)    soft weights: each vertex starts on its own bone and the borders are smoothed along the skin
  write(rig, folder, clips)                      Rig.write(..., weighted=True) calls this
  Clip(anim bytes, base bytes).at(t)             the skinning matrix of every bone at cycle t; skin(V, weights, matrices) moves the vertices

Game space is (x, down, back); the bones live in (x, up, -back)."""
import math, struct
from pathlib import Path
import numpy as np
from . import animlib as A, bonecodec as BC
from .curve import evaluate_curve


def weights(F, own, bones, rounds=3, keep=None, most=4):
    """-> [[(bone, 0..255), ...]] for each vertex, adding up to 255 exactly. own: the bone of each vertex. rounds: how far a border spreads, in
    edges. keep: vertices that stay whole on their bone (rigid pieces). Separate pieces never mix: only neighbours along the skin do."""
    from scipy.sparse import coo_matrix
    n = len(own); W = np.zeros((n, bones)); W[np.arange(n), own] = 1; F = np.asarray(F); e = np.unique(np.sort(np.vstack((F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]])), 1), axis=0)
    M = coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(n, n)).tocsr(); d = np.maximum(1, np.asarray(M.sum(1)).ravel())[:, None]; W0 = W.copy()
    for _ in range(rounds):
        W = .5 * W + .5 * (M @ W) / d
        if keep is not None: W[keep] = W0[keep]
    out = []
    for w in W:
        i = np.argsort(-w)[:most]; i = i[w[i] > .04]; v = w[i] / w[i].sum() * 255; q = np.floor(v).astype(int)
        for k in np.argsort(-(v - q))[:255 - q.sum()]: q[k] += 1
        out.append([(int(b), int(x)) for b, x in zip(i, q) if x > 0])
    return out


def _compose(r, t, s=(1, 1, 1)):
    """rotation (x, y, z radians), move, scale -> 4x4: the client's order, yaw after pitch after roll."""
    (a, b, c), (d, e, f) = np.cos(r), np.sin(r); X = np.array([[1, 0, 0], [0, a, -d], [0, d, a]]); Y = np.array([[b, 0, e], [0, 1, 0], [-e, 0, b]]); Z = np.array([[c, -f, 0], [f, c, 0], [0, 0, 1]])
    M = np.eye(4); M[:3, :3] = (Y @ X @ Z) * np.asarray(s, float)[:, None]; M[:3, 3] = t; return M


def _euler(R):
    x = math.asin(max(-1, min(1, -R[1, 2])))
    return (x, math.atan2(R[0, 2], R[2, 2]), math.atan2(R[1, 0], R[1, 1])) if abs(math.cos(x)) > 1e-6 else (x, math.atan2(-R[2, 0], R[0, 0]), 0.)


def _rest(M):
    """What the client takes as a bone's resting rotation, move and scale from its matrix."""
    i = np.linalg.inv(M); x = -math.asin(max(-1., min(1., i[2, 1])))
    if abs(math.cos(x)) > .005: r = [x, math.atan2(i[2, 0], i[2, 2]), math.atan2(i[0, 1], i[1, 1])]
    else: y = math.atan2(i[1, 0], i[0, 0]); r = [x, y if i[2, 1] < 0 else -y, 0.]
    return r + M[:3, 3].tolist() + [float(np.linalg.norm(M[:3, k])) for k in range(3)]


class Clip:
    def __init__(self, anim, base):
        self.a, self.b = BC.decode_anim(anim), BC.decode_base(base); p = self.a['pose']; B = self.b['bones']; self.parent = [b['parent'] for b in B]
        L = [np.array(b['matrices'][p], float).reshape(4, 4, order='F') for b in B]; self.rest = [_rest(m) for m in L]; self.bind = np.linalg.inv(self._world(L)); self.span = self.a['range'][1] - self.a['range'][0]

    def _world(self, L):
        W = [None] * len(L)
        def go(i):
            if W[i] is None: W[i] = go(self.parent[i]) @ L[i] if self.parent[i] >= 0 else L[i]
            return W[i]
        return np.stack([go(i) for i in range(len(L))])

    def at(self, t):
        v = [list(r) for r in self.rest]
        for c in self.a['channels']:
            if c['kind'] == 1 and 1 <= c['channel'] <= 9 and c['target'] < len(v): v[c['target']][c['channel'] - 1] = evaluate_curve(c['curve'], float(t))
        return self._world([_compose(x[:3], x[3:6], x[6:]) for x in v]) @ self.bind


def skin(V, W, S):
    """V: game-space vertices; W: weights as stored; S: matrices from Clip.at."""
    n = max((len(w) for w in W), default=0); V = np.asarray(V, float)
    if not n: return V.copy()
    i, x = np.zeros((len(V), n), int), np.zeros((len(V), n))
    for k, w in enumerate(W):
        for j, (b, q) in enumerate(w):
            if b < len(S): i[k, j], x[k, j] = b, q / 255
    M = np.einsum('nk,nkij->nij', x, S[i]); P = np.c_[V * [1, -1, -1], np.ones(len(V))]; o = np.einsum('nij,nj->ni', M, P)[:, :3] * [1, -1, -1]; o[x.sum(1) == 0] = V[x.sum(1) == 0]; return o


# ---------------------------------------------------------------- writing
FLOOR = 'floor'                                            # a bone nothing moves, for the ground shadow


def bones(rig): return list(rig.J) + [FLOOR]


def base(rig):
    N = bones(rig); P = [np.array(rig.J[n]['pivot'], float) * [1, 1, -1] if n != FLOOR else np.zeros(3) for n in N]; out = []
    for n, p in zip(N, P):
        q = rig.J[n]['parent'] if n != FLOOR else None; k = N.index(q) if q else -1; M = np.eye(4); M[:3, 3] = p - (P[k] if k >= 0 else 0); out.append(dict(parent=k, matrices=[M.reshape(16, order='F').tolist()], extra=[[0., 0., 0.]]))
    return dict(types=[], labels=[], bones=out, poses=1, _tail=b'')


def anim(rig, clip, base_id, smooth):
    """Every key of the clip as each bone's own turn and move. smooth: the client glides between keys at 50 frames a second; otherwise each key is
    held, which is what most real weighted bosses do."""
    N = bones(rig); par = [N.index(rig.J[n]['parent']) if n != FLOOR and rig.J[n]['parent'] else -1 for n in N]; f = np.diag([1., 1., -1.]); T = [sum(clip['holds'][:i]) for i in range(len(clip['holds']))]; V = np.zeros((len(T), len(N), 6))
    P = [np.array(rig.J[n]['pivot'], float) * [1, 1, -1] if n != FLOOR else np.zeros(3) for n in N]
    for k, t in enumerate(T):
        pose = clip['at'](t); W = []
        for n, p in zip(N, P):
            G = np.eye(4)
            if n != FLOOR: M, m = rig.frame(pose, n); G[:3, :3] = f @ M @ f; G[:3, 3] = f @ m + G[:3, :3] @ p
            W.append(G)
        for j, q in enumerate(par): L = np.linalg.inv(W[q]) @ W[j] if q >= 0 else W[j]; V[k, j, :3] = _euler(L[:3, :3]); V[k, j, 3:] = L[:3, 3]
    V[..., :3] = np.unwrap(V[..., :3], axis=0); ch = []; end = clip['length']
    for j, q in enumerate(par):
        rest = np.r_[0, 0, 0, P[j] - (P[q] if q >= 0 else 0)]
        for c in range(6):
            v = V[:, j, c]
            if abs(v - rest[c]).max() < (1e-5 if c < 3 else 1e-3): continue
            ts, vs = list(T), v.tolist()
            if smooth and clip['loop']: x = vs[0]; x += round((vs[-1] - x) / math.tau) * math.tau if c < 3 else 0; ts.append(end); vs.append(x)
            keys = []; n = len(ts)
            for i in range(n):
                if not smooth or n < 2: keys.append([ts[i], vs[i], 1., 0., 0., 0.]); continue
                a, b = max(0, i - 1), min(n - 1, i + 1); s = (vs[b] - vs[a]) / (ts[b] - ts[a])
                if clip['loop'] and n > 2 and i in (0, n - 1): s = (vs[1] - vs[0] + vs[-1] - vs[-2]) / (ts[1] - ts[0] + ts[-1] - ts[-2])
                p, q_ = float(ts[i] - ts[i - 1]) if i else 1., float(ts[i + 1] - ts[i]) if i + 1 < n else 1.; keys.append([ts[i], vs[i], p, s * p, q_, s * q_])
            ch.append(dict(kind=1, target=j, channel=c + 1, curve=dict(byte0=0 if c < 3 else 1, before=0, after=0, weighted=0, keys=[[k[0]] + [float(np.float32(z)) for z in k[1:]] for k in keys])))
    return dict(version=1, base=base_id, range=[0, end], pose=0, channels=ch)


def write(rig, out, base_id=9000, smooth=False):
    import json, shutil
    b = BC.encode_base(base(rig)); used = {k.split('.')[1] for c in rig.clips.values() for p in c['keys'].values() for k in p if '.' in k}
    if used - {'move'}: raise SystemExit(f'a weighted skin takes turns and moves only, not {sorted(used - {"move"})}')
    for n, c in rig.clips.items():
        d = Path(out) / n; shutil.rmtree(d, ignore_errors=True); d.mkdir(parents=True); c = dict(c, at=lambda t, c=c: sample(c, t)); s = dict(c['seq']); s.setdefault('priority', 5)
        if c['loop']: s.setdefault('loop_frames', c['length'])
        (d / f'base_{base_id}.dat').write_bytes(b); (d / 'anim.dat').write_bytes(BC.encode_anim(anim(rig, c, base_id, smooth)))
        (d / 'seq.dat').write_bytes(A.encode_sequence(dict(A.SEQ_DEFAULTS, frames=[], lengths=[], cached_animation=0, cached_range=(0, c['length']), **s))); (d / 'holds.json').write_text(json.dumps([c['length']] if smooth == 'x' else c['holds']))
    r = Path(out) / '_rig'; r.mkdir(parents=True, exist_ok=True); (r / 'labels.json').write_text(json.dumps(rig.numbers())); (r / 'weighted.json').write_text(json.dumps({n: dict(parent=j['parent'], pivot=list(j['pivot'])) for n, j in rig.J.items()}))


def sample(c, t):
    """The pose of a clip at cycle t, eased between its keys as the classic writer does."""
    K = sorted(c['keys']); a = max((k for k in K if k <= t), default=K[0]); later = [k for k in K if k > t]; b = later[0] if later else (c['length'] if c['loop'] else a); p = c['keys'][a]; q = c['keys'][b if b in c['keys'] else K[0]]
    if b == a or c['ease'] == 'hold' or t == a: return p
    e = (t - a) / (b - a); w = {'linear': e, 'in': e * e, 'out': 1 - (1 - e) ** 2, 'inout': e * e * (3 - 2 * e), 'sine': .5 - .5 * math.cos(math.pi * e)}[c['ease']]
    return {k: tuple(x + (y - x) * w for x, y in zip(p.get(k, (0, 0, 0)), q.get(k, (0, 0, 0)))) for k in set(p) | set(q)}
