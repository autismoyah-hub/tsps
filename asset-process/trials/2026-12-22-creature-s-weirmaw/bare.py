"""Real creatures brought to the bareness of a blockout: standing (first idle key), under FACES faces, three tones, one light, no ground disc.
bare(model) works on ours and on theirs alike. `python osrs.py run bare.py gallery` draws the pool."""
import sys, json, random, math, hashlib
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from osrskit import stage, lineup, config, colour
from osrskit.asset import game, Asset, read_clip
from osrskit.overlay import Overlay
from osrskit.model import Model
from osrskit.codec import seamqem
FACES = 520
HERE = Path(__file__).resolve().parent

def tones(m, C, area, k=3):
    """The k main paints: cluster by unlit screen colour, weighted by area; each cluster becomes its commonest real paint, not an average."""
    X = np.array([colour.rgb(int(c)) for c in C], float); u, inv = np.unique(C, return_inverse=True); Xu = np.array([colour.rgb(int(c)) for c in u], float); W = np.bincount(inv, area)
    cen = [Xu[W.argmax()]]
    while len(cen) < min(k, len(u)): d = np.min([((Xu - c) ** 2).sum(1) for c in cen], 0) * W; cen.append(Xu[d.argmax()])
    cen = np.array(cen)
    for _ in range(20):
        a = ((Xu[:, None] - cen[None]) ** 2).sum(2).argmin(1); cen = np.array([np.average(Xu[a == j], axis=0, weights=W[a == j] + 1e-6) if (a == j).any() else cen[j] for j in range(len(cen))])
    rep = np.array([u[a == j][W[a == j].argmax()] if (a == j).any() else u[0] for j in range(len(cen))]); return rep[a][inv], a[inv]

def bare(m, V, k=3, faces=FACES, paint=None):
    """m: Model; V: its standing vertices in game units (scaled)."""
    F = m.F[m.solid()]; C = m.C[m.solid()]; V = np.round(V).astype(float)
    q, i = np.unique(V, axis=0, return_inverse=True); F = i.reshape(-1)[F]; ok = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2]); F, C, V = F[ok], C[ok], q
    ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1); C, kk = tones(m, C, ar, k)
    if len(F) > faces * 1.05:
        r = seamqem.decimate(V, F, kk, faces); V2, F2, k2 = np.round(np.asarray(r[0])), np.asarray(r[1]), np.asarray(r[2]); rep = {int(a): int(c) for a, c in zip(kk, C)}; ok = np.linalg.norm(np.cross(V2[F2[:, 1]] - V2[F2[:, 0]], V2[F2[:, 2]] - V2[F2[:, 0]]), axis=1) > 1; V, F, C = V2, F2[ok], np.array([rep[int(x)] for x in k2[ok]])
    if paint is not None: C = np.full(len(F), paint)
    V = V.copy(); V[:, 1] -= V[:, 1].max() if V[:, 1].max() > -40 else 0; V = np.round(V * min(1, 250 / np.ptp(V[:, 1])));          # no taller than 250: the arena's pillar must not stand behind one of them
    return Model.new([[int(x) for x in v] for v in V], [[int(x) for x in f] for f in F], [int(c) for c in C], [1] * len(V))

def real(i, **k):
    d = game().npc(i); m = game().body(i); V = lineup.standing(m, d['animations'][0], d['scale']); return bare(m, V, **k)

def ours(folder, **k):
    a = Asset(HERE / folder if not Path(folder).is_absolute() else folder); m = a.body(); V = m.V
    if 'idle' in a.d['clips']: c = a.clip('idle'); V = m.posed(*c['frames'][0]).astype(float)
    s = a.d['scale']; return bare(m, V * np.array([s[0], s[1], s[0]]) / 128, **k)

def place(o, m, name='x', size=3): return o.npc(dict(name=name, size=size, scale=[128, 128], ambient=15, contrast=15, animations=[-1] * 15, models=[None]), {0: m.encode()})

def shots(models, views=('front34', 'side', 'rear34'), cell=(330, 270), black=False, spot='arena'):
    """Every model in every view, each as large as its cell allows (drawn that large by the client)."""
    o = Overlay(); ids = [place(o, m) for m in models]; s = stage.Scene(o.build(), spot); H = [s.npc(i, 3) for i in ids]; one = lambda x: list(x.values())[0]
    kw = dict(dist=1250)
    for v in views:
        s.shoot(('b', v), v, [0], 3, 1, only=[], **kw)
        for i, h in enumerate(H): s.shoot((i, v), v, [0], 3, 1, only=[h], **kw)
    r = s.run(); s.shots = []; B = {(i, v): stage.subject_box(one(r[i, v]), one(r['b', v])) for i in range(len(H)) for v in views}
    Z = {q: max(1, min(6, .92 * cell[0] / (b[2] - b[0]), .92 * cell[1] / (b[3] - b[1]))) for q, b in B.items()}
    for (i, v), z in Z.items(): s.shoot((i, v), v, [0], 3, z, only=[H[i]], **kw); s.shoot(('b', i, v), v, [0], 3, z, only=[], **kw) if black else 0
    q = s.run(); out = []
    for i in range(len(H)):
        row = []
        for v in views:
            im = one(q[i, v]); b = B[i, v]; k = im.width / 512; W, T = cell
            if black: M = stage.mask(im, one(q['b', i, v])); im = Image.fromarray(np.where(M[..., None], 18, 205).astype('uint8').repeat(3, 2))
            x, y = k * (b[0] + b[2]) / 2 - W / 2, k * (b[1] + b[3]) / 2 - T / 2; x, y = round(max(0, min(im.width - W, x))), round(max(0, min(im.height - T, y))); row.append(im.crop((x, y, x + W, y + T)))
        out.append(row)
    return out

if __name__ == '__main__' and sys.argv[1] == 'gallery':
    ids = [int(x) for x in sys.argv[3].split(',')]; M = []; ok = []
    for i in ids:
        try: M.append(real(i)); ok.append(i)
        except Exception as e: print(i, repr(e)[:200])
    R = shots(M, ('front34', 'side'), (190, 150)); rows = []; n = 4
    for k in range(0, len(R), n): rows.append([x for r in R[k:k + n] for x in r])
    stage.grid(rows, sys.argv[2]); im = Image.open(sys.argv[2]); d = ImageDraw.Draw(im)
    for k, i in enumerate(ok): d.text((k % n * 392 + 4, k // n * 156 + 4), f'{i} {game().npc(i)["name"]} {len(M[k].F)}', fill=(0, 0, 0))
    im.save(sys.argv[2])
