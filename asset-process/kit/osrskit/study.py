"""Look at the real thing first. study(ids) writes one picture of real creatures (or objects) in the game from every side, enlarged and at
play size, their numbers, their paint strips and the motions they use."""
from collections import Counter
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from . import stage, colour
from .asset import game, read_clip
from .model import Model


def paints(m, top=16):
    """[(colour, share of the drawn surface)] largest first."""
    d = m.drawn(); V = m.V; F = m.F[d]; a = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
    c = Counter()
    for k, x in zip(m.C[d], a): c[int(k)] += x
    s = sum(c.values()); return [(k, x / s) for k, x in c.most_common(top)]


def strip(m, w=26, h=30, top=16):
    p = paints(m, top); im = Image.new('RGB', (w * len(p), h + 24), (24, 25, 29)); d = ImageDraw.Draw(im)
    for i, (c, s) in enumerate(p):
        d.rectangle((i * w, 0, i * w + w - 2, h), fill=colour.rgb(c)); a, b, l = (int(x) for x in colour.split(c))
        d.text((i * w + 1, h), f'{a},{b}\n{l}', fill=(220, 220, 220))
    return im


def creatures(ids, out, views=('front34', 'side', 'rear34', 'front', 'top'), zoom=3, clip='idle', key=0, spot='arena'):
    g = game(); s = stage.Scene(None, spot); defs = [g.npc(i) for i in ids]; size = max(d['size'] for d in defs); cast = []
    for i, d in zip(ids, defs):
        q = d['animations'][3 if clip == 'walk' else 0]; L = read_clip(q)['lengths'] if q not in (-1, 65535) else []
        cast.append((s.npc(i, d['size'], q if L or q != -1 else None), sum(L[:key]) + (L[key] - 1) // 2 if L else 0))
    for v in views:
        s.shoot(('b', v), v, [0], size, zoom, only=[])
        for k, (h, t) in enumerate(cast): s.shoot((k, v), v, [t], size, zoom, only=[h])
    r = {k: list(v.values())[0] for k, v in s.run().items()}; rows, lab = [], []
    for k, (i, d) in enumerate(zip(ids, defs)):
        row = []
        for v in views:
            b = stage.subject_box(r[(k, v)], r[('b', v)]); row.append(r[(k, v)].crop(stage.union([b], 5 * zoom, r[(k, v)].size)) if b else None)
        rows.append(row); lab.append(f'{i}\n{d["name"][:16]}\nsize {d["size"]}\nscale {d["scale"]}')
    out = Path(out); stage.grid(rows, out, lab, views)
    st = [strip(g.body(i)) for i in ids]; stage.grid([[x] for x in st], out.with_name(out.stem + '-paint.png'), [f'{i} {d["name"][:14]}' for i, d in zip(ids, defs)])
    for i, d in zip(ids, defs):
        f = g.body(i).facts(d['scale']); print(f'\n{i} {d["name"]}: size {d["size"]} scale {d["scale"]} ambient {d["ambient"]} contrast {d["contrast"]} models {d["models"]}')
        print('  ', {k: v for k, v in f.items()})
        print('   paints (hue,sat,light share):', ' '.join(f'{colour.split(c)[0]},{colour.split(c)[1]},{colour.split(c)[2]} {x:.0%}' for c, x in paints(g.body(i), 10)))
        q = d['animations'][0]
        if q != -1:
            b = g.skeleton_id(q); print(f'   skeleton {b}{"" if g.seq_base(q) is not None else " (weighted)"}; idle {q}, walk {d["animations"][3]}')
            if b is not None: print('   on this skeleton:', '; '.join(f'{k} {n}' for k, n in list(g.same_skeleton(b).items())[:24]))
    print('\npictures:', out, out.with_name(out.stem + '-paint.png'))


def objects(ids, out, views=('front34', 'side', 'rear34', 'top'), zoom=3, spot='arena'):
    g = game(); rows, lab, sc = [], [], []
    for i in ids:
        d = g.obj(i); s = stage.Scene(None, spot); shape = d['shapes'][0] if d['shapes'] else 10; s.thing(i, d['size'], 0, shape, 1)
        for v in views: s.shoot(v, v, [0, 1], tuple(d['size']), zoom, up=80)
        sc.append(s)
    for i, r in zip(ids, stage.many(sc)):
        d = g.obj(i); row = []
        for v in views:
            b = stage.subject_box(r[v][1], r[v][0]); row.append(r[v][1].crop(stage.union([b], 5 * zoom, r[v][1].size)) if b else None)
        rows.append(row); lab.append(f'{i}\n{d["name"][:16]}\nsize {d["size"]}')
        m = Model.combine([g.model(x) for x, s in zip(d['models'], d['shapes'] or [10] * len(d['models'])) if s == (d['shapes'] or [10])[0]]); print(f'\n{i} {d["name"]}: size {d["size"]} scale {d["scale"]} ambient {d["ambient"]} contrast {d["contrast"]} merge {d["merge_normals"]} shapes {d["shapes"]} models {d["models"]}')
        print('  ', m.facts(d['scale'])); print('   paints:', ' '.join(f'{colour.split(c)[0]},{colour.split(c)[1]},{colour.split(c)[2]} {x:.0%}' for c, x in paints(m, 10)))
    stage.grid(rows, out, lab, views); print('\npictures:', out)


def moves(npc, out, seqs=None, view='side', n=9, zoom=2):
    """Strips of a real creature's sequences (default: everything on its skeleton, up to 12)."""
    g = game(); d = g.npc(npc); b = g.skeleton_id(d['animations'][0]); seqs = seqs or list(g.same_skeleton(b))[:12]; s = stage.Scene(); T = {}
    s.shoot('b', view, [0], d['size'], zoom, only=[], near=d['size'] + 3)
    for q in seqs:
        L = read_clip(q)['lengths']; T[q] = sum(L); h = s.npc(npc, d['size'], q); s.shoot(q, view, [round(i * (T[q] - 1) / (n - 1)) for i in range(n)], d['size'], zoom, only=[h], near=d['size'] + 3)
    r = s.run(); bl = r['b'][0]; box = stage.union([stage.subject_box(x, bl) for q in seqs for x in r[q].values()], 6, bl.size); nm = g.names('seq')
    stage.grid([[x.crop(box) for x in r[q].values()] for q in seqs], out, [f'{q}\n{nm.get(q, "")[-18:]}\n{T[q]} cyc\n{len(read_clip(q)["lengths"])} keys' for q in seqs]); print('pictures:', out)
