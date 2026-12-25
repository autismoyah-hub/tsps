"""Tests of an idea, before the work is spent on it (craft/blind.md).

    osrs.py lineup FOLDER OUT --bare [--seed 1] [--swap ID]    `lineup`'s company in `lineup`'s places, everybody as bare as a blockout: first idle key, at most about
                                                               520 faces, three main paints, one light, no ground disc, one height. Needs no clips
    osrs.py lineup --memory A,B,C OUT [--seed 1] [--bare]      twelve creatures at play size, all as large, ours among real ones, numbered:
                                                               "which four could you still describe in a week, five words each?"
Loose thin pieces do not survive the reducer (lanterns hang in the air): for a model made of those, --bare is not a fair test."""
import random
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy.spatial import cKDTree
from . import colour, lineup, stage
from .asset import Asset, game
from .codec import seamqem
from .model import Model
from .overlay import Overlay

FACES, TALL, WIDE = 520, 220, 600          # faces; the one height of the bare sheet; lower for everybody when somebody would be longer than WIDE


def real(i):
    """-> model, its standing vertices, ambient, contrast"""
    d = game().npc(i); m = game().body(i); return m, lineup.standing(m, d['animations'][0], d['scale']), d['ambient'], d['contrast']


def ours(a):
    m = a.body(); c = a.clip('idle') if 'idle' in a.d['clips'] else None; s = a.d['scale']
    V = m.posed(*c['frames'][0]) if c and c['frames'] else m.V; return m, V * np.array([s[0], s[1], s[0]]) / 128, a.d.get('ambient', 0), a.d.get('contrast', 0)


def paints(m):
    """Face colours; a textured face counts as the game's own mean colour of its texture."""
    x = m.d.get('face_textures') or [-1] * len(m.F); tex = game().c.files(9, 0) if max(x, default=-1) >= 0 else {}
    return np.array([int.from_bytes(tex[q][2:4], 'big') if q in tex else c for q, c in zip(x, m.C)])


def tones(C, area, k=3):
    """The k main paints: screen colours clustered by area; each cluster becomes its largest real paint, not an average. -> paint of each face, its cluster"""
    u, inv = np.unique(C, return_inverse=True); X = np.array([colour.rgb(int(c)) for c in u], float); W = np.bincount(inv, area); mid = [X[W.argmax()]]
    while len(mid) < min(k, len(u)): mid.append(X[(np.min([((X - c) ** 2).sum(1) for c in mid], 0) * W).argmax()])
    mid = np.array(mid)
    for _ in range(20):
        g = ((X[:, None] - mid[None]) ** 2).sum(2).argmin(1); mid = np.array([np.average(X[g == j], axis=0, weights=W[g == j] + 1e-6) if (g == j).any() else c for j, c in enumerate(mid)])
    main = np.array([u[g == j][W[g == j].argmax()] if (g == j).any() else u[0] for j in range(len(mid))]); return main[g][inv], g[inv]


def bare(m, V, C=None):
    """A Model of the body alone as a blockout would have it: welded, three paints, about FACES faces, smooth, its feet on the floor. V: standing vertices, scaled."""
    d = m.solid(); C = (paints(m) if C is None else C)[d]; V, i = np.unique(np.round(V).astype(float), axis=0, return_inverse=True); F = i.reshape(-1)[m.F[d]]
    ok = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2]); F, C = F[ok], C[ok]; area = lambda V, F: np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
    C, group = tones(C, area(V, F))
    if len(F) > FACES * 1.05:
        was, paint = V[F].mean(1), C
        def reduced(V, F, group):
            V, F, group = (np.asarray(x) for x in seamqem.decimate(V, F, group, FACES)[:3]); V = np.round(V); ok = area(V, F) > 1; return V, F[ok], group[ok]
        of = dict(zip(group.tolist(), C.tolist())); W, G, g = reduced(V, F, group)
        if len(G) > FACES * 1.1:          # speckled paint: its borders, which the reducer never moves, hold the faces up. Reduce without them and repaint from the nearest face before
            W, G, g = reduced(V, F, np.zeros(len(F), int)); C = paint[cKDTree(was).query(W[G].mean(1))[1]]
        else: C = np.array([of[int(x)] for x in g])
        V, F = W, G
    used, F = np.unique(F, return_inverse=True); V, F = V[used], F.reshape(-1, 3)
    if V[:, 1].max() > -40: V[:, 1] -= V[:, 1].max()          # game axes: down is +. What floats higher than that is meant to float
    return Model.new(V.astype(int).tolist(), F.tolist(), C.tolist(), [1] * len(V))


def resized(m, V, k):
    n = m.copy(); n.d['vertices'] = np.round(np.asarray(V, float) * k).astype(int).tolist(); return n


def stand(models, spot):
    """Each (model, ambient, contrast) as a creature of three tiles of its own. -> scene, actors"""
    o = Overlay(); ids = [o.npc(dict(name='x', size=3, scale=[128, 128], ambient=am, contrast=co, animations=[-1] * 15, models=[None]), {0: m.encode()}) for m, am, co in models]
    s = stage.Scene(o.build(), spot); return s, [s.npc(i, 3) for i in ids]


def sheet(a, out, n=4, seed=1, real_=0, spot='arena', swap=None, views=('front34', 'side', 'rear34'), cell=(330, 260)):
    """The bare blind sheet: who and where as in `lineup` with the same seed. -> cast, what the answer file says of the choice"""
    cast, more = lineup.troupe(a, n, seed, real_, swap, lambda: ('OURS', None), shields=False); M = [bare(*(ours(a) if c[0] == 'OURS' else real(c[1]))[:2]) for c in cast]
    size = [np.ptp(m.V, 0) for m in M]; tall = min([TALL] + [WIDE * y / max(x, z) for x, y, z in size])
    s, H = stand([(resized(m, m.V, tall / y), 15, 15) for m, (_, y, _) in zip(M, size)], spot); one = lambda x: list(x.values())[0]; kw = dict(dist=1250)
    for v in views:          # first at play scale to find everybody, then each drawn by the client as large as its cell
        s.shoot(('b', v), v, [0], 3, 1, only=[], **kw)
        for i, h in enumerate(H): s.shoot((i, v), v, [0], 3, 1, only=[h], **kw)
    r = s.run(); s.shots = []; box = {(i, v): stage.subject_box(one(r[i, v]), one(r['b', v])) for i in range(len(H)) for v in views}
    for (i, v), b in box.items(): s.shoot((i, v), v, [0], 3, max(.3, min(6, .92 * cell[0] / (b[2] - b[0]), .92 * cell[1] / (b[3] - b[1]))), only=[H[i]], **kw)
    q = s.run(); lineup.sheet([[lineup.window(one(q[i, v]), box[i, v], *cell) for v in views] for i in range(len(H))], f'{out}.png'); return cast, more


def memory(folders, out, seed=1, plain=False, spot='arena', n=12):
    """Ours among real ones of like outline, size and years, everybody at play scale, shown twice as large, all as large as each other. plain: bare."""
    A = [Asset(f) for f in folders]; names = [Path(f).resolve().name for f in folders]; R = random.Random(f'memory {names} {seed}'); out = lineup.target(out); near = {}
    for a in A: near.update({r['id']: r for r in lineup.nearest(a, seed, 1, wide=16, shields=False)[1]})
    near = list(near.values()); R.shuffle(near); others = lineup.apart(near, n - len(A))
    if len(others) < n - len(A) or not others: raise SystemExit(f'{len(A)} of ours and {len(others)} real ones do not make a sheet of {n}')
    cast = [('OURS', x, a) for x, a in zip(names, A)] + [(f"{r['id']} {r['name']}", None, r['id']) for r in others]; R.shuffle(cast); M = []
    for who, _, x in cast:
        m, V, am, co = ours(x) if who == 'OURS' else real(x)
        if plain: m = bare(m, V); V, am, co = m.V, 15, 15
        span = np.ptp(np.asarray(V, float)[np.unique(m.F[m.solid()])], axis=0); M.append((resized(m, V, 330 / np.linalg.norm(span * [.8, 1, .8])), am, co))
    s, H = stand(M, spot); s.shoot('b', 'play', [0], 3, 1, only=[])
    for i, h in enumerate(H): s.shoot(i, 'play', [0], 3, 1, only=[h])
    r = s.run(); pics = [lineup.window(r[i][0], stage.subject_box(r[i][0], r['b'][0]), 140, 124).resize((280, 248), 0) for i in range(len(H))]
    stage.grid([pics[j:j + 4] for j in range(0, len(pics), 4)], f'{out}.png'); im = Image.open(f'{out}.png'); d = ImageDraw.Draw(im)
    for i in range(len(pics)): lineup.number(d, i % 4 * 286 + 6, i // 4 * 254 + 4, i + 1)
    im.save(f'{out}.png'); lineup.answer(out, names, seed, [i + 1 for i, c in enumerate(cast) if c[0] == 'OURS'], [f'OURS {c[1]}' if c[0] == 'OURS' else c[0] for c in cast])
