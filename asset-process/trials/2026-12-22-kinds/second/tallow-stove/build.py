"""The tallow stove, put together of the game's own pieces, as a townsperson is of the game's own body parts: the block of a stove, a cooking pot half as large again, a pail; only the choice, the sizes and the paint are ours."""
import copy, math, numpy as np
from osrskit.scenery import real_body
from osrskit.gear import _shells
from osrskit.model import Model
from osrskit.colour import hsl as h, split
def take(oid, want):
    """the closed pieces of a real object that `want(low, high)` chooses by their box (x, up, back)"""
    m, _ = real_body(oid); V = np.asarray(m.V, float); key = {}; w = np.array([key.setdefault(tuple(v), len(key)) for v in np.rint(V).astype(int).tolist()]); F = np.asarray(m.F); s = _shells(len(key), w[F])[w[F][:, 0]]; keep = np.zeros(len(F), bool)
    for q in set(s.tolist()):
        P = V[F[s == q].ravel()] * [1, -1, 1]
        if want(P.min(0), P.max(0)): keep |= s == q
    d = copy.deepcopy(m.d); idx = np.where(keep)[0]
    for k in ('faces', 'colors', 'render_types', 'alpha', 'face_skins', 'priorities', 'face_flags', 'face_textures', 'texture_coords'):
        if d.get(k) is not None: d[k] = [d[k][i] for i in idx]
    use = sorted({j for f in d['faces'] for j in f}); at = {j: i for i, j in enumerate(use)}; d['faces'] = [[at[j] for j in f] for f in d['faces']]
    for k in ('vertices', 'vertex_skins', 'bone_weights'):
        if d.get(k) is not None: d[k] = [d[k][j] for j in use]
    d['texture_types'] = []; d['texture_triangles'] = []; return Model(d)
def put(m, size=1., move=(0, 0, 0), turn=0., flat=1.):
    a = math.radians(turn); V = np.asarray(m.V, float) * [size, size * flat, size]; x, z = V[:, 0] * math.cos(a) - V[:, 2] * math.sin(a), V[:, 0] * math.sin(a) + V[:, 2] * math.cos(a); m.d['vertices'] = [[round(p + move[0]), round(q - move[1]), round(r + move[2])] for p, q, r in zip(x, V[:, 1], z)]; return m
def paint(m, f): m.d['colors'] = [int(f(*(int(np.asarray(v).ravel()[0]) for v in split(np.array([c]))), c)) for c in m.d['colors']]; return m
block = put(take(51540, lambda a, b: b[1] < 70), 1.12, (-26, 0, 12), 0)
pot = take(58647, lambda a, b: a[1] > 10 and b[1] < 70 and a[0] > -45); bow = take(58647, lambda a, b: b[1] > 100 and b[0] - a[0] < 12 and a[0] > -10)
iron = lambda hu, s, l, c: h(8, 2, max(48, l + 6)) if s > 0 else h(38, 1, max(8, l - 32)); pot, bow = (put(paint(m, iron), 1.62, (-26, 48, 18), 14) for m in (pot, bow))
pail = put(paint(take(58647, lambda a, b: b[0] < -55 and a[0] > -95 and b[1] < 30 and b[1] > 20), lambda hu, s, l, c: h(5, 2, l - 26)), 1.75, (212, 0, 96), 0)
m = Model.combine([block, pot, bow, pail]); m.save('model.bin'); print(len(m.F), np.asarray(m.V).min(0), np.asarray(m.V).max(0))
