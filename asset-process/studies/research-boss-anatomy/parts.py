"""Working view for writing regions.json: every part (classic label, or heaviest bone when weighted) with its size and
centroid, and a picture of the mesh in paint and in parts with each part's number at its centroid.
usage: parts.py KEY [KEY..]     -> data/parts/KEY.txt, render/.../work/parts-KEY.png
"""
import sys, collections
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
from common import *

def table(key):
    m = load(key); drawn, trans, special = classes(m)
    vp = vertex_parts(m); fp = face_parts(m, vp)
    V = m['V']; area, unit, cen = face_geometry(V, m['F'])
    lines = [m['head'], f"weighted={m['weighted']} vertices={len(V)} faces={len(m['F'])} drawn={int(drawn.sum())} translucent={int(trans.sum())} special254={int(special.sum())}",
             f"bounds lo={V.min(0).astype(int).tolist()} hi={V.max(0).astype(int).tolist()}"]
    bn = bones(key) if m['weighted'] else None
    rows = []
    for p in sorted(set(vp.tolist())):
        sv = vp == p; sf = (fp == p) & drawn
        c = V[sv].mean(0); lo, hi = V[sv].min(0), V[sv].max(0)
        extra = ''
        if bn is not None and p >= 0:
            extra = f" parent={bn['parent'][p]} bonepos={bn['pos'][p].astype(int).tolist()}"
        rows.append((p, int(sv.sum()), int(sf.sum()), int((sf & trans).sum()), c, lo, hi, extra))
        lines.append(f"part {p:4d}: v={int(sv.sum()):4d} f={int(sf.sum()):4d} tr={int((sf & trans).sum()):4d} c={c.astype(int).tolist()} lo={lo.astype(int).tolist()} hi={hi.astype(int).tolist()}{extra}")
    if bn is not None:   # bones carrying no vertex, for the tree
        used = set(vp.tolist())
        for i in range(bn['n']):
            if i not in used: lines.append(f"bone {i:4d} (no vertex) parent={bn['parent'][i]} pos={bn['pos'][i].astype(int).tolist()}")
    (DATA / 'parts').mkdir(exist_ok=True)
    (DATA / 'parts' / f'{key}.txt').write_text('\n'.join(lines) + '\n')
    return m, vp, fp, drawn, rows

def picture(key, m, vp, fp, drawn, rows, out):
    drawn = drawn & (m['A'] == 0)
    F = m['F'][drawn]; V = m['V'][:]
    used = np.unique(F); Vb = V[used]
    paint = [rgb(c) for c in m['C'][drawn]]
    rng = np.random.default_rng(7)
    pal = {p: tuple(int(x) for x in rng.integers(60, 255, 3)) for p in set(vp.tolist())}
    pc = [pal[p] for p in fp[drawn]]
    ext = Vb.max(0) - Vb.min(0); px = 900.0 / max(ext.max(), 1)
    tiles = []
    for view in ('front', 'side', 'top'):
        a, (lo, hi, s) = ortho(V, F, paint, view, px, Vb.min(0), Vb.max(0))
        b, _ = ortho(V, F, pc, view, px, Vb.min(0), Vb.max(0))
        im = Image.fromarray(b); d = ImageDraw.Draw(im); f = font(13)
        (ax, ay), az = VIEWS[view]
        for p, nv, nf, ntr, c, l, h, extra in rows:
            if nf < 6: continue
            x = (c[ax] - lo[ax]) * s + 8; y = (c[ay] - lo[ay]) * s + 8
            d.text((x - 8, y - 7), str(p), fill=(255, 255, 255), font=f, stroke_width=2, stroke_fill=(0, 0, 0))
        tiles.append(np.concatenate([a, np.asarray(im)], 0))
    H = max(t.shape[0] for t in tiles)
    tiles = [np.pad(t, ((0, H - t.shape[0]), (0, 10), (0, 0)), constant_values=40) for t in tiles]
    Image.fromarray(np.concatenate(tiles, 1)).save(out)

if __name__ == '__main__':
    (RENDER / 'work').mkdir(parents=True, exist_ok=True)
    for key in sys.argv[1:]:
        m, vp, fp, drawn, rows = table(key)
        picture(key, m, vp, fp, drawn, rows, RENDER / 'work' / f'parts-{key}.png')
        print(key, 'parts', len(rows))
