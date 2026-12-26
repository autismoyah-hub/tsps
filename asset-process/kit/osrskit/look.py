"""See the asset the way it will be judged: in the game, at play scale, beside real peers in the same camera and pose.

look(folder)          board.png: each row one animal (ours first), columns the views, x3; under it the same at play size
motion(folder, clip)  a strip of the clip beside a peer's, and films at real speed
walk(folder)          the creature really walks and turns in the client: foot slip, turning, stride"""
import json
from pathlib import Path
import numpy as np
from PIL import Image
from . import home, stage
from .asset import Asset, game, plays, read_clip
from .overlay import Overlay

KEYS = ['tris', 'verts', 'inward', 'shells_1pct', 'largest_share', 'open_edges', 'height', 'width', 'length', 'lowest', 'colours', 'colours_90', 'light_p10_50_90',
        'fold_flat', 'fold_soft', 'fold_mid', 'fold_hard', 'same_colour_edges', 'median_edge']


def _tick(lengths, key):
    key = max(0, min(len(lengths) - 1, key)); return sum(lengths[:key]) + (lengths[key] - 1) // 2


def table(a, extra=()):
    """Our numbers beside each peer's, with a mark where ours lies outside all of them (a question, not a fault)."""
    g = game(); rows = {}
    if a.d['kind'] == 'object':
        from .model import Model
        for p in a.d['peers']:
            d = g.obj(p); rows[f'{p} {d["name"]}'] = Model.combine([g.model(m) for m in d['models']]).facts(d['scale'])
        ours = a.body().facts([128] * 3)
    else:
        for p in a.d['peers']:
            d = g.npc(p); rows[f'{p} {d["name"]}'] = g.body(p).facts(d['scale'])
        ours = a.body().facts(a.d['scale'])
    from .check import inward
    ours['inward'] = inward(a.body())
    for p, r in zip(a.d['peers'], rows.values()): r['inward'] = inward(g.body(p)) if a.d['kind'] != 'object' else 0
    w = 18; out = ['measure'.ljust(18) + 'OURS'.ljust(16) + ''.join(n[:w - 2].ljust(w) for n in rows)]
    for k in KEYS:
        v = [r[k] for r in rows.values()]
        far = not isinstance(ours[k], list) and v and not (min(v) * .85 - 1e-9 <= ours[k] <= max(v) * 1.15 + 1e-9)
        out.append(k.ljust(18) + (str(ours[k]) + (' <' if far else '')).ljust(16) + ''.join(str(x).ljust(w) for x in v))
    return '\n'.join(out), ours, rows




MAIN = ('front34', 'side', 'rear34', 'front', 'top')
OTHER = ('front34b', 'sideb', 'rear34b', 'rear', 'play')          # the -x side, for anything not the same on both sides


def board(folder, clip='idle', key=0, views=MAIN, zoom=None, out=None, versus=(), spot=None, peers=None):
    """versus: other asset folders (earlier versions, other blockouts) and numbers of real ones to show under ours. zoom: 3, or 2 from four tiles up."""
    a = Asset(folder); spot = spot or a.d.get('spot', 'arena'); g = game(); o = Overlay(); cast = []; versus = [versus] if isinstance(versus, (str, Path)) else list(versus or ()); real = [int(v) for v in versus if str(v).isdigit()]; versus = [v for v in versus if not str(v).isdigit()]          # a number is a real one
    if real: peers = a.d['peers'] = [*(a.d['peers'] if peers is None else peers), *real]
    big = a.d.get('size', 1); zoom = zoom or (2 if max([big] if isinstance(big, int) else big) > 3 else 3)
    for x in [a] + [Asset(v) for v in versus]:
        nid, clips = x.place(o); w = x.dir.name if x is not a else ''
        cast.append((('OURS ' + x.name if x is a else f'{w}\n{x.name[:16]}'), nid, x.d.get('size', 1), clips.get(clip) if a.d['kind'] != 'object' else None))
    for p in (a.d['peers'] if peers is None else peers):
        d = g.obj(p) if a.d['kind'] == 'object' else g.npc(p)
        seq = None if a.d['kind'] == 'object' else d['animations'][{'idle': 0, 'walk': 3}.get(clip, 0)]
        cast.append((f'{p}\n{d["name"][:16]}', p, d['size'], None if seq in (-1, None) else seq))
    cache = o.build(); size = a.d.get('size', 1); shots = {}; full = dict(canvas=(640, 600)) if a.d['kind'] != 'object' and max([size] if isinstance(size, int) else size) > 2 else {}          # a tall one keeps its head
    if a.d['kind'] == 'object':
        scenes = []
        for i, (n, lid, sz, _) in enumerate(cast):
            s = stage.Scene(cache, spot); s.thing(lid, sz, a.d.get('rotation', 0), a.d.get('shape', 10), 1); scenes.append((i, s))
            for v in views:
                for z in (1, zoom): s.shoot(('b', v, z), v, [0], tuple(size), z, up=80); s.shoot((i, v, z), v, [1], tuple(size), z, up=80)
        for (i, s), r in zip(scenes, stage.many([s for _, s in scenes])): shots.update({k: v[0 if k[0] == 'b' else 1] for k, v in r.items()})
    else:
        s = stage.Scene(cache, spot); who = []
        for n, nid, sz, seq in cast:
            t = 0
            if seq is not None:
                L = read_clip(seq)['lengths'] if seq < 28000 else read_clip(a.dir / a.d['clips'][clip])['lengths'] if not isinstance(a.d['clips'].get(clip), int) else [1]
                t = _tick(L, key) if L else 0
            who.append((s.npc(nid, sz, seq), t))
        for v in views:
            for z in (1, zoom):
                s.shoot(('b', v, z), v, [t for _, t in who], size, z, only=[], **full)
                for i, (h, t) in enumerate(who): s.shoot((i, v, z), v, [t], size, z, only=[h], **full)
        r = s.run(); shots = {k: list(v.values())[0] for k, v in r.items()}
        for i, (_, t) in enumerate(who): shots.update({('b', v, z, i): r[('b', v, z)][t] for v in views for z in (1, zoom)})          # moving scenery: its own empty picture for each time
    blank = lambda i, v, z: shots.get(('b', v, z, i), shots[('b', v, z)])
    for i, c in enumerate(cast):
        for v in views:
            if not stage.subject_box(shots[(i, v, zoom)], blank(i, v, zoom)): raise RuntimeError(f'{c[0]!r} draws nothing in view {v}: an empty model, a wrong id or a clip that hides it')
    rows, small = [], []
    for z, dst in ((zoom, rows), (1, small)):
        for i in range(len(cast)): dst.append([None] * len(views))
        for j, v in enumerate(views):
            box = stage.union([stage.subject_box(shots[(i, v, z)], blank(i, v, z)) for i in range(len(cast))], 6 * z, shots[('b', v, z)].size)
            for i in range(len(cast)): dst[i][j] = shots[(i, v, z)].crop(box)
    out = Path(out or home.beside(a.dir, 'board.png')); lab = [c[0] for c in cast]
    stage.grid(rows, out, lab, views); play = out.with_name(out.stem + '-play.png'); stage.grid(small, play, lab, views)
    t, ours, _ = table(a); print(t); print('pictures:', out, play)
    return out



def close(folder, at='head', views=('front34', 'front', 'side', 'front34b', 'rear34'), zoom=6, clip='idle', key=0, peers=None, out=None, spot=None, span=None, versus=()):
    """One part, near: at = 'head' or (x, up, back) in the model's own units. Ours over the peers' heads. span: how many play-size pixels to show. Where
    the guess misses the face (a crest, a raised weapon), say where it is in asset.json: "head": [x, up, back], "heads": {"14176": [0, 430, -150]}."""
    a = Asset(folder); spot = spot or a.d.get('spot', 'arena'); g = game(); o = Overlay(); nid, clips = a.place(o); size = a.d.get('size', 1); own = np.ptp(a.body().V, axis=0).max() * a.d['scale'][1] / 128; span = span or (90 if size > 2 else 60 if at != 'head' else min(60, max(20, .18 * own))); zoom = min(8, zoom if span > 40 else 8); w = span / 512          # a small animal's head fills less of the picture: come nearer
    def head(m, sc, c, k):
        """A guess: the top of an upright body, the front of a lying one, in the pose shown."""
        c = read_clip(c) if isinstance(c, int) else c; m = m if not c or not c['frames'] else type('P', (), dict(V=m.posed(*c['frames'][min(k, len(c['frames']) - 1)]), F=m.F, solid=m.solid))
        from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
        F = m.F[m.solid()]; n, z = connected_components(coo_matrix((np.ones(2 * len(F)), (np.r_[F[:, 0], F[:, 1]], np.r_[F[:, 1], F[:, 2]])), shape=(len(m.V),) * 2)); u = np.unique(F); big = np.bincount(z[u], minlength=n)
        V = m.V[u[big[z[u]] >= .15 * big.max()]] * [1, -1, 1]; h, l = np.ptp(V[:, 1]), np.ptp(V[:, 2]); w = np.ptp(V[:, 0])
        if h > 1.1 * l: f = V[V[:, 1] > V[:, 1].max() - .2 * h]; f = f[abs(f[:, 0] - np.median(f[:, 0])) < .2 * w]
        else: f = V[V[:, 2] < V[:, 2].min() + .16 * l]; f = f[f[:, 1] > f[:, 1].max() - .45 * h]
        if not len(f): f = V[V[:, 1] > V[:, 1].max() - .25 * h]          # no head found by either rule: the top of the body
        return f.mean(0) * [sc[0] / 128, sc[1] / 128, sc[0] / 128]
    cast = []
    for x in [a] + [Asset(v) for v in versus]:
        if x is not a: nid, clips = x.place(o)
        cast.append((('OURS\n' if x is a else x.dir.name + '\n') + x.name[:16], nid, x.d.get('size', 1), clips.get(clip), np.array(at if not isinstance(at, str) else x.d['head'], float) if not isinstance(at, str) or 'head' in x.d else head(x.body(), x.d['scale'], x.clip(clip) if clip in clips else None, key), _tick(x.clip(clip)['lengths'], key) if clip in clips else 0))
    for p in (a.d['peers'] if peers is None else peers):
        d = g.npc(p); q = d['animations'][0]; cast.append((f'{p}\n{d["name"][:16]}', p, d['size'], q if q != -1 else None, np.array(a.d['heads'][str(p)], float) if str(p) in a.d.get('heads', {}) else head(g.body(p), d['scale'], q if q != -1 else None, 0), 0))
    s = stage.Scene(o.build(), spot); c = (512 * w, 512 * w * .8)
    for i, (n, i_, sz, seq, P, t) in enumerate(cast):
        h = s.npc(i_, sz, seq)
        for v in views: s.shoot((i, v), v, [t], sz, zoom, only=[h], canvas=c, at=P)
    r = s.run(); out = Path(out or home.beside(a.dir, 'close.png')); stage.grid([[list(r[(i, v)].values())[0] for v in views] for i in range(len(cast))], out, [x[0] for x in cast], views); print('picture:', out); return out


def first_peer(a):
    if not a.d['peers']: raise SystemExit('asset.json names no "peers": two or more real ones with the same job, size and build, "peers": [ID, ID]')
    return a.d['peers'][0]


def motion(folder, clip, peer=None, peer_seq=None, view='side', n=10, zoom=None, step=2, film='.webp', out=None, ticks=None):
    """clip against a peer's (its idle/walk by default; give peer_seq for an attack or death). Strip samples both on their own clock."""
    a = Asset(folder); g = game(); o = Overlay(); nid, clips = a.place(o); cache = o.build(); size = a.d.get('size', 1)
    zoom = zoom or (1 if size > 3 else 2)
    peer = peer if peer is not None else first_peer(a); pd = g.npc(peer)
    pseq = peer_seq if peer_seq is not None else pd['animations'][3 if clip == 'walk' else 0]
    mine, his = a.clip(clip), read_clip(pseq); s = stage.Scene(cache)
    n1, n2 = s.npc(nid, size, plays(clips, clip, a)), s.npc(peer, pd['size'], pseq)
    Tm, Tp = sum(mine['lengths']) or 60, sum(his['lengths']) or 60
    tm = list(range(0, Tm, step)); tp = list(range(0, Tp, step))
    kw = dict(near=size + 3, **(dict(canvas=(640, 600)) if size > 2 else {})); s.shoot('m', view, tm, size, zoom, only=[n1], **kw); s.shoot('p', view, tp, size, zoom, only=[n2], **kw); s.shoot('b', view, [0], size, zoom, only=[], **kw)
    r = s.run(); bl = r['b'][0]
    box = stage.union([stage.subject_box(x, bl) for k in 'mp' for x in r[k].values()], 8, bl.size)
    M, P = [r['m'][t].crop(box) for t in tm], [r['p'][t].crop(box) for t in tp]
    pick = lambda X: [X[round(i * (len(X) - 1) / (n - 1))] for i in range(n)] if len(X) >= n else X
    out = Path(out or home.beside(a.dir, f'motion-{clip.replace("+", "-").replace(":", "-")}-{view if isinstance(view, str) else "x"}.png'))
    lab = [f'OURS\n{clip}\n{Tm} cycles\n{len(mine["lengths"])} keys', f'{pd["name"][:14]}\n{str(g.names("seq").get(pseq, pseq))[:16]}\n{Tp} cycles\n{len(his["lengths"])} keys']; W = max(3, min(n, 2000 // (box[2] - box[0] + 6)))
    M1, P1 = pick(M), pick(P); at = range(0, max(len(M1), len(P1)), W); stage.grid([x for i in at for x in (M1[i:i + W], P1[i:i + W])], out, [x for i in at for x in (lab if i == 0 else ('OURS', pd['name'][:14]))])
    # films side by side on one clock, two loops of the longer
    T = max(len(M), len(P)) * (2 if max(Tm, Tp) < 120 else 1); fr = []
    for i in range(T):
        m, p = (M[i % len(M)] if clip in ('idle', 'walk') else M[min(i, len(M) - 1)]), (P[i % len(P)] if clip in ('idle', 'walk') else P[min(i, len(P) - 1)])
        f = Image.new('RGB', (m.width * 2 + 6, m.height)); f.paste(m, (0, 0)); f.paste(p, (m.width + 6, 0)); fr.append(f)
    stage.film(fr, out.with_suffix(film), step); print('pictures:', out, out.with_suffix(film))
    from . import pace, share
    [print(l) for l in pace.lines(a, clip, True) + share.lines(a, clip, True)]
    return out


def reel(folder, clips=None, views=('front34', 'side'), n=12, out=None, step=2, zoom=None):
    """Ours alone, each clip as a strip of n moments from each view (the cycle written over each), and one film of all of them after another.
    Moments are spread over the KEYS, so a quick strike gets as many pictures as the slow return."""
    a = Asset(folder); o = Overlay(); nid, cl = a.place(o); size = a.d.get('size', 1); names = clips or list(a.d['clips']); s = stage.Scene(o.build()); zoom = zoom or (1 if size > 2 else 2); kw = dict(near=max(size + 3, np.ptp(a.body().V[:, 1]) * a.d['scale'][1] / 128 / 128 + 2), **(dict(canvas=(640, 600)) if size > 2 else {})); H, at = {}, {}          # a tall one is not cut off
    for c in names:
        L = a.clip(c)['lengths'] or [60]; T = sum(L); st = [sum(L[:i]) + (L[i] - 1) // 2 for i in range(len(L))]; at[c] = [st[round(i * (len(st) - 1) / (n - 1))] for i in range(n)] if len(st) >= n else st; H[c] = h = s.npc(nid, size, cl[c])
        for v in views: s.shoot((c, v), v, sorted(set(at[c]) | set(range(0, T, step))), size, zoom, only=[h], **kw)
    for v in views: s.shoot(('b', v), v, [0], size, zoom, only=[], **kw)
    r = s.run(); rows, lab, film = [], [], []
    box = {v: stage.union([stage.subject_box(x, r[('b', v)][0]) for c in names for x in r[(c, v)].values()], 6, r[('b', v)][0].size) for v in views}
    from PIL import ImageDraw
    for c in names:
        T = sum(a.clip(c)['lengths'] or [60])
        for v in views:
            row = []
            for t in at[c]: x = r[(c, v)][t].crop(box[v]); ImageDraw.Draw(x).text((3, 2), str(t), fill=(255, 255, 160)); row.append(x)
            w = max(3, min(len(row), 2100 // (row[0].width + 6)))
            for i in range(0, len(row), w): rows.append(row[i:i + w]); lab.append(f'{c}\n{T} cycles' if not i else '')
        ts = list(range(0, T, step)); ts = ts * 2 if c in ('idle', 'walk') else ts + [ts[-1]] * 12
        for t in ts:
            f = Image.new('RGB', (sum(box[v][2] - box[v][0] + 6 for v in views), max(box[v][3] - box[v][1] for v in views)), (24, 25, 29)); X = 0
            for v in views: f.paste(r[(c, v)][t].crop(box[v]), (X, 0)); X += box[v][2] - box[v][0] + 6
            ImageDraw.Draw(f).text((4, 3), c, fill=(255, 255, 160)); film.append(f)
    one = not out and clips and len(clips) == 1; out = Path(out or home.beside(a.dir, 'reel.png')); film_ = out.with_name(f'reel-{clips[0]}.webp') if one else out.with_suffix('.webp'); stage.film(film, film_, step); made = []          # one clip alone does not write over the film of all
    cut = [i for i, l in enumerate(lab) if l] + [len(rows)]; k = len(views)                    # one sheet a clip, always under its own name
    for i, c in enumerate(names): p = out.with_name(f'{out.stem}-{c}.png'); stage.grid(rows[cut[k * i]:cut[k * (i + 1)]], p, lab[cut[k * i]:cut[k * (i + 1)]]); made.append(p)
    if len(names) > 3:          # and all of them on one sheet: a row a clip, eight moments, from the first view
        L = [[r[(c, views[0])][at[c][round(i * (len(at[c]) - 1) / 7)]].crop(box[views[0]]) for i in range(8)] for c in names]; z = min(1, 1500 / (8 * L[0][0].width)); p = out.with_name(f'{out.stem}-all.png')
        stage.grid([[x.resize((round(x.width * z), round(x.height * z)), 1) for x in q] for q in L], p, [f'{c}\n{sum(a.clip(c)["lengths"] or [60])} cycles' for c in names]); made.insert(0, p)
    print('pictures:', *made, film_); return out


def big(folder, clips=None, peer=None, view='front34', spot=None, out=None, wide=640, step=3, zoom=None):
    """A film large enough to judge a movement by eye: each clip after another, on real ground, `wide` pixels a creature (the client draws at most 8 times play size, so a small one stays smaller).
    peer: (npc, sequence) beside it on the same clock, for one clip."""
    import math
    from PIL import ImageDraw
    a = Asset(folder); g = game(); o = Overlay(); nid, cl = a.place(o); cache = o.build(); size = a.d.get('size', 1); names = clips or list(a.d['clips']); spot = place(spot or a.d.get('spot', 'arena')); cast = [(c, a.name, nid, size, cl[c], sum(a.clip(c)['lengths']) or 60) for c in names]
    if peer: d = g.npc(peer[0]); cast.append((names[0], d['name'], peer[0], d['size'], peer[1], sum(read_clip(peer[1])['lengths']) or 60))
    def draw(z, canvas, ticks, spot):
        s = stage.Scene(cache, spot); H = [s.npc(i, sz, q) for _, _, i, sz, q, _ in cast]
        for k, (h, x) in enumerate(zip(H, cast)): s.shoot(k, view, ticks(x[5]), max(size, x[3]), z, only=[h], near=max(size, x[3]) + 6, canvas=canvas)
        s.shoot('b', view, [0], max(size, cast[-1][3]), z, only=[], near=max(size, cast[-1][3]) + 6, canvas=canvas); return s.run()
    C = (900, 800); r = draw(1, C, lambda T: range(0, T, 9), 'arena'); B = [stage.subject_box(im, r['b'][0]) for k in range(len(cast)) for im in r[k].values()]          # measured on bare sand: elsewhere grass and water move; B = [b for b in B if b]
    b = [min(x[i] for x in B) - 14 for i in (0, 1)] + [max(x[i] for x in B) + 14 for i in (2, 3)]; z = zoom or max(1, min(8, int(2 * min(wide / (b[2] - b[0]), .9 * wide / (b[3] - b[1]))) / 2)); w, h = (2 * math.ceil(max(C[i] / 2 - b[i], b[i + 2] - C[i] / 2)) for i in (0, 1)); cut = [round(z * (b[i] - C[i % 2] / 2 + (w, h)[i % 2] / 2)) for i in range(4)]
    r = draw(z, (w, h), lambda T: range(0, T, step), spot); film = []; n = 2 if peer else 1; r = {k: {c: im.crop(cut) for c, im in v.items()} for k, v in r.items()}; W, H = r['b'][0].size
    for k in range(0, len(cast), n):
        T = max(x[5] for x in cast[k:k + n]); loop = names[k // n] in ('idle', 'walk', 'run'); ts = list(range(0, T, step)) * (2 if loop else 1) + ([] if loop else [T] * 10)
        for t in ts:
            f = Image.new('RGB', (n * W + 6 * (n - 1), H))
            for i in range(n): q = r[k + i]; x = cast[k + i]; u = t % x[5] if loop else min(t, x[5] - 1); f.paste(q[min(q, key=lambda c: abs(c - u))], (i * (W + 6), 0)); ImageDraw.Draw(f).text((i * (W + 6) + 6, 5), f'{x[0]}: {x[1]}', fill=(255, 255, 160))
            film.append(f)
    out = Path(out or home.beside(a.dir, ('film.webp' if not clips else f'film-{"-".join(names)}.webp'))); stage.film(film, out, step); k = [round(i * (len(film) - 1) / 11) for i in range(12)]; s = min(1, 480 / film[0].width); q = [film[i].resize((round(film[i].width * s), round(film[i].height * s))) for i in k]; stage.grid([q[i:i + 4] for i in (0, 4, 8)], out.with_suffix('.png')); print(f'film: {out} ({film[0].width} x {film[0].height}, {z:g} times play size); twelve moments of it: {out.with_suffix(".png")}'); return out


def walk(folder, peer=None, view='front34', path=None, step=3, zoom=None, every=30, out=None, speed=1):
    """Straight, diagonal, sideways and back. The camera goes with it from three tiles up (watch the floor pass under the feet); below that it stands still."""
    a = Asset(folder); g = game(); o = Overlay(); nid, clips = a.place(o); size = a.d.get('size', 1)
    peer = peer if peer is not None else first_peer(a); pd = g.npc(peer)
    go = max(size, pd['size']) > 2; zoom = zoom or 2; s = stage.Scene(o.build()); off = (-1, 2) if go else (-1, 3)
    if path is None: path = ((0, -1),) * (3 if go else 5) + ((1, -1), (1, 0), (1, 0), (1, 1), (0, 1), (0, 1)); T = every * (len(path) + 1); ts = list(range(0, T, step))
    n1, n2 = s.npc(nid, size, off=off), s.npc(peer, pd['size'], off=off)
    for h, sz in ((n1, size), (n2, pd['size'])): s.walk(h, path, size=sz, off=off, every=every, speed=speed)
    kw = lambda h, z: dict(follow=h, near=z / 2 + 2, canvas=(270, 220), dist=None if z < 5 else 1300) if go else dict(up=60, near=9)
    s.shoot('m', view, ts, size, zoom, only=[n1], **kw(n1, size)); s.shoot('p', view, ts, size, zoom, only=[n2], **kw(n2, pd['size'])); r = s.run()
    fr = []
    for t in ts:
        f = Image.new('RGB', (r['m'][t].width * 2 + 6, r['m'][t].height)); f.paste(r['m'][t], (0, 0)); f.paste(r['p'][t], (r['m'][t].width + 6, 0)); fr.append(f)
    out = Path(out or home.beside(a.dir, 'walking.webp')); stage.film(fr, out, step)
    k = [round(i * (len(ts) - 1) / 7) for i in range(8)]; stage.grid([[r[w][ts[i]].resize((270, 220) if go else (384, 250)) for i in k] for w in 'mp'], out.with_suffix('.png'), ['OURS', pd['name'][:14]])
    print('pictures:', out, out.with_suffix('.png')); return out


def joints(folder, deg=25, zoom=2, out=None, only=None):
    """Every joint turned alone, pitch then yaw: a wrong label, a missing pin or a bad hinge shows at once."""
    from .codec import animlib as A
    from .codec.animlib import encode_frame, encode_sequence, SEQ_DEFAULTS
    import tempfile, shutil
    a = folder if isinstance(folder, Asset) else Asset(folder)
    if not a.d['clips']: raise SystemExit('joints needs one clip, to know the skeleton: write a still one first, R.sampled("idle", lambda t: {}, 20, 10) and R.write("clips"), and name it in asset.json')
    clip = a.clip(next(iter(a.d['clips']))); base = clip['frames'][0][1]; c = a.d['clips'][next(iter(a.d['clips']))]
    if base is None:                                                    # a weighted rig of ours: the same sheet from its own joints
        from .rig import Rig
        f = (a.dir / c).parent / '_rig' / 'weighted.json'; R = Rig('joints'); tmp = Path(tempfile.mkdtemp()); [R.joint(n, j['parent'], j['pivot']) for n, j in json.loads(f.read_text()).items()]; turns = list(range(len(R.J))); names = dict(enumerate(R.J))
        R.clip('joints', 2 * (1 + 2 * len(turns)), {0: {}, **{2 + 4 * i + 2 * k: {n: ((deg, 0, 0), (0, deg, 0))[k]} for i, n in enumerate(R.J) for k in (0, 1)}}, False, 2, 'hold'); R.write(tmp, weighted=True); fr = [0] * (1 + 2 * len(turns)); clipdir = tmp / 'joints'
    else: clipdir = None
    if clipdir is None:
        tmp = Path(tempfile.mkdtemp()); rigf = None if isinstance(c, int) else (a.dir / c).parent / '_rig' / 'rig.json'
        names = {e['channels']['turn']['group']: j for j, e in json.loads(rigf.read_text())['joints'].items() if 'turn' in e['channels']} if rigf and rigf.exists() else {}
        turns = only or [i for i, t in enumerate(base['types']) if t == 2]; v = round(deg / 360 * 256); fr = [{}] + [{g: x} for g in turns for x in ([-v, 0, 0], [0, -v, 0])]
        src = a.dir / c if not isinstance(c, int) else None; bid = clip['frames'][0][0]['base']
        for i, f in enumerate(fr): (tmp / f'frame_1_{i + 1}.dat').write_bytes(encode_frame(dict(base=bid, groups=f), base))
        if src: shutil.copy(src / f'base_{bid}.dat', tmp)
        (tmp / 'seq.dat').write_bytes(encode_sequence(dict(SEQ_DEFAULTS, frames=[1 << 16 | i + 1 for i in range(len(fr))], lengths=[2] * len(fr))))
    a.d['clips'] = {'joints': str(clipdir or tmp)}; o = Overlay(); nid, cl = a.place(o); size = a.d.get('size', 1); s = stage.Scene(o.build()); h = s.npc(nid, size, cl['joints'])
    for w in ('side', 'front34'): s.shoot(w, w, [2 * i for i in range(len(fr))], size, zoom, only=[h], near=size + 3); s.shoot('b' + w, w, [0], size, zoom, only=[], near=size + 3)
    r = s.run(); shutil.rmtree(tmp, ignore_errors=True); rows, lab = [], []
    cut = {w: stage.union([stage.subject_box(x, r['b' + w][0]) for x in r[w].values()], 4, r['b' + w][0].size) for w in ('side', 'front34')}
    cells = [(names.get(g, f'group {g}'), [r[w][2 * (1 + 2 * i + k)].crop(cut[w]) for k, w in ((0, 'side'), (1, 'front34'))]) for i, g in enumerate(turns)]
    for i in range(0, len(cells), 4): rows.append([x for _, c2 in cells[i:i + 4] for x in c2]); lab.append('\n'.join(n for n, _ in cells[i:i + 4]))
    out = Path(out or home.beside(a.dir, 'joints.png')); stage.grid(rows, out, lab, ['pitch +', 'yaw +'] * 4); print('pictures:', out); return out


PLACES = {'quay': (3028, 3217, 0), 'cellar': (3237, 9867, 0), 'beach': (2852, 3428, 0)}          # busy real places, with things standing about; stage.SPOTS are the empty ones
def place(at):
    """A name of stage.SPOTS (open ground) or PLACES (with things standing about), or X,Y,PLANE of the game's map"""
    if not isinstance(at, str): return at
    p = PLACES.get(at) or stage.SPOTS.get(at) or (tuple(int(x) for x in at.split(',')) if at.replace(',', '').isdigit() and at.count(',') == 2 else None)
    if not p: raise SystemExit(f'no place "{at}". Open ground: {", ".join(stage.SPOTS)}. With things standing about: {", ".join(PLACES)}. Or X,Y,PLANE of the map (look at it first: scenery real X,Y,PLANE)')
    return p


ROUND = ((-1, 0), (0, -2), (-2, -1), (-1, 1), (-2, -3), (1, -3), (2, 1), (0, 3), (-3, 1), (3, -1))


def group(folders, at='quay', out=None, tick=14, player=(1, 0), zoom=2):
    """Some of them round a player on real ground, `zoom` times play size and at play size (512 x 334, what a player's window shows). folders: ['a', 'a', 'b'], also npc ids;
    each stands on the next tile of ROUND (times its size), facing the player, some idle, some walking, one striking; from three tiles up they stand in a row behind the player and the first picture grows with it. Who is left out all the same is named."""
    import math
    o = Overlay(); C = {}; S = {}; g = game()
    for f in folders:
        if f in C: continue
        if str(f).isdigit(): d = g.npc(int(f)); C[f] = int(f), dict(idle=d['animations'][0], walk=d['animations'][3]); S[f] = d['size']
        else: a = Asset(f); C[f] = a.place(o); S[f] = a.d.get('size', 1)
    s = stage.Scene(o.build(), place(at)); k = max(S.values()); do = [('idle', 0), ('walk', 6), ('attack', 0), ('idle', 47), ('idle', 80)]
    folders = sorted(folders, key=lambda f: S[f])
    turn = lambda a, b: int(round(math.atan2(a[0] - b[0], a[1] - b[1]) / math.tau * 2048)) % 2048
    row, x = {}, 0          # three tiles and more: side by side behind the player, a tile between them; round him the nearest hid the rest
    for i, f in enumerate(folders): row[i] = (x + S[f] // 2, k // 2 + 3); x += S[f] + 1
    for i, f in enumerate(folders):
        off = tuple(x * S[f] for x in ROUND[i % len(ROUND)]) if k < 3 else (row[i][0] - x // 2, row[i][1]); i_, clips = C[f]; c, start = do[i % 5]; c = clips.get(c, clips.get('idle')); s.npc(i_, S[f], [(c, start)] if c not in (None, -1) else None, off=off, angle=turn(off, player))
    s.player(off=player, angle=turn(player, ROUND[0])); c = 1 if k < 3 else max(1, (x + 5) / 15); wide = dict(canvas=(512 * c, 334 * c)); s.shoot('a', 'play', [tick], k, max(1, zoom / c) if k < 3 else 2, up=40, **wide); s.shoot('b', 'play', [tick], k, 1, up=40)          # large ones stand far apart: the first picture shows more of the ground, the second is what a player sees
    s.shoot('0', 'play', [tick], k, 1, up=40, only=[], **wide); [s.shoot(f'n{i + 1}', 'play', [tick], k, 1, up=40, only=[f'n{i + 1}'], **wide) for i in range(len(folders))]; r = s.run(); a, b = r['a'][tick], r['b'][tick]
    none = r['0'][tick]; edge = lambda q: q and (q[0] <= 1 or q[1] <= 1 or q[2] >= none.width - 1 or q[3] >= none.height - 1); B = [stage.subject_box(r[f'n{i + 1}'][tick], none) for i in range(len(folders))]; out_ = [str(f) for f, q in zip(folders, B) if not q or edge(q)]; x0, y0 = (none.width - 512) / 2, (none.height - 334) / 2
    small = [str(f) for f, q in zip(folders, B) if str(f) not in out_ and (q[2] <= x0 or q[0] >= x0 + 512 or q[3] <= y0 or q[1] >= y0 + 334)]
    if k > 2: u = stage.union([q for q in B if q], 45, none.size); z = a.width / none.width; a = a.crop(tuple(round(v * z) for v in (u[0], u[1], u[2], min(none.height, u[3] + 25))))
    if out_: print('NOT or not wholly in the picture: ' + ', '.join(out_) + ': fewer at once')
    if small: print('outside what a player sees from here (second picture): ' + ', '.join(small))
    im = Image.new('RGB', (a.width + 8 + b.width, max(a.height, b.height)), (24, 25, 29)); im.paste(a, (0, 0)); im.paste(b, (a.width + 8, 0)); out = out or 'group.png'; im.save(out); print('picture:', out); return out
