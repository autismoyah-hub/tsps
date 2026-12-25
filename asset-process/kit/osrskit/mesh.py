"""How a model is CUT: its triangles with their edges, large, from three sides; ours over real ones at the same size of part. The game's picture shows
what a form looks like; this shows how it is made: where the edges run, how many sides a limb has, where one plane ends and the next begins.

    python osrs.py mesh 2909,5816 out.png                     real creatures by id, whole
    python osrs.py mesh FOLDER,2909 out.png --part arm        ours and a real one: arm | leg | head | body, or --at x,up,back --span 120"""
import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from . import colour, stage
from .asset import Asset, game


def _load(x):
    if Path(str(x)).exists(): a = Asset(x); return 'OURS ' + a.name, a.body(), a.d['scale'], a
    d = game().npc(int(x)); return f'{x} {d["name"]}', game().body(int(x)), d['scale'], None


def spot(V, F, part):
    """A box (centre, half size) round a part, from the outline alone: a guess, good for four-legged and two-legged bodies."""
    lo, hi = V.min(0), V.max(0); s = hi - lo; tall = s[1] > 1.1 * s[2]; c = (lo + hi) / 2
    if part == 'head': g = V[V[:, 1] > hi[1] - .22 * s[1]] if tall else V[(V[:, 2] < lo[2] + .24 * s[2]) & (V[:, 1] > lo[1] + .3 * s[1])]; return g.mean(0), max(.62 * np.ptp(g, axis=0).max(), .14 * s.max())
    if part == 'arm': g = V[(V[:, 0] > .5 * hi[0]) & (V[:, 1] > lo[1] + .25 * s[1])] if tall else V[(V[:, 0] > .3 * hi[0]) & (V[:, 2] < c[2]) & (V[:, 1] < lo[1] + .62 * s[1])]; return g.mean(0), .56 * np.ptp(g, axis=0).max()
    if part == 'leg': g = V[(V[:, 0] > .1 * hi[0]) & (V[:, 1] < lo[1] + .5 * s[1]) & ((V[:, 2] > c[2]) | tall) & (V[:, 0] < .75 * hi[0])]; return g.mean(0), .56 * np.ptp(g, axis=0).max()
    return c, .55 * s.max()


def draw(m, scale=(128, 128), at=None, half=None, views=((35, 12), (90, 8), (145, 14)), px=460):
    """Three pictures of the mesh: every face lit flat by where it looks, in its own colour, with its edges."""
    V = m.V * [1, -1, 1] * [scale[0] / 128, scale[1] / 128, scale[0] / 128]; F = m.F[m.solid()]; C = np.array([colour.rgb(int(c)) for c in m.C[m.solid()]], float); at = np.array(at if at is not None else (V[np.unique(F)].min(0) + V[np.unique(F)].max(0)) / 2, float)
    half = half or .55 * np.ptp(V[np.unique(F)], axis=0).max(); out = []; q = 2
    for yaw, pitch in views:
        a, p = math.radians(yaw), math.radians(pitch); R = np.array([[1, 0, 0], [0, math.cos(p), math.sin(p)], [0, -math.sin(p), math.cos(p)]]) @ np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
        T = (V - at) @ R.T; s = px * q / (2 * half); X = T[:, 0] * s + px * q / 2; Y = px * q / 2 - T[:, 1] * s; t = T[F]; n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); n = n / np.maximum(1e-9, np.linalg.norm(n, axis=1))[:, None]; n = np.where(n[:, 2:] > 0, -n, n)
        L = np.clip(.42 + .62 * (n @ np.array([-.45, .62, -.64])), .16, 1.12); base = .55 * C + .45 * np.array([170, 165, 155]); im = Image.new('RGB', (px * q, px * q), (34, 35, 39)); d = ImageDraw.Draw(im)
        near = (np.abs(t[:, :, :2]).min(1) < half * 1.05).all(1)
        for i in np.argsort(-t[:, :, 2].mean(1)):
            if near[i]: v = [(X[k], Y[k]) for k in F[i]]; d.polygon(v, fill=tuple(int(min(255, c)) for c in base[i] * L[i])); d.line(v + v[:1], fill=(16, 16, 18), width=2)
        out.append(im.resize((px, px), Image.LANCZOS))
    return out


def limb(m, at, half):
    """How decided the planes are there: sides and creases. Sharp joins are what makes a form read; a tube has none."""
    from collections import defaultdict
    V = m.V * [1, -1, 1]; F = m.F[m.solid()]; c = V[F].mean(1); F = F[(np.abs(c - at) < half).all(1)]; E = defaultdict(list); n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); ar = np.linalg.norm(n, axis=1); n = n / np.maximum(ar, 1e-9)[:, None]
    for i, f in enumerate(F):
        for a, b in ((0, 1), (1, 2), (2, 0)): E[frozenset((tuple(V[f[a]]), tuple(V[f[b]])))].append(i)
    g = [(np.degrees(np.arccos(np.clip(n[v[0]] @ n[v[1]], -1, 1))), np.linalg.norm(np.subtract(*map(np.array, e)))) for e, v in E.items() if len(v) == 2 and len(e) == 2]; w = sum(l for _, l in g) or 1
    return dict(faces=len(F), flat=round(sum(l for a, l in g if a < 8) / w, 2), soft=round(sum(l for a, l in g if 8 <= a < 30) / w, 2), crease=round(sum(l for a, l in g if 30 <= a < 60) / w, 2), edge=round(sum(l for a, l in g if a >= 60) / w, 2))


def main(ids, out='mesh.png', part=None, at=None, span=None):
    rows, lab = [], []
    print('share of edge length by angle:'.ljust(34), 'faces   flat<8   soft 8-30   crease 30-60   edge>60')
    for x in ids:
        n, m, sc, a = _load(x); V = (m.V * [1, -1, 1])[np.unique(m.F[m.solid()])]; c, h = (np.array(at, float), span / 2) if at is not None and (a or len(ids) == 1) else spot(V, m.F, part or 'all'); k = sc[0] / 128
        rows.append(draw(m, sc, c * [sc[0] / 128, sc[1] / 128, sc[0] / 128], h * k)); lab.append(n.replace(' ', '\n', 1)); f = limb(m, c, h); print(n[:32].ljust(34), f"{f['faces']:5d}   {f['flat']:.2f}     {f['soft']:.2f}        {f['crease']:.2f}           {f['edge']:.2f}")
    stage.grid(rows, out, lab, ['front quarter', 'side', 'rear quarter']); print('picture:', out)
