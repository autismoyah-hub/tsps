"""sheet.py NPZ OUT.png [--views side,front34] [--px 180]: flat-shaded orthographic contact sheet of dump_frames.py
output, one row per action and view, floor line at 0, cycle labels. A working picture for the author (not the client
renderer: judge in the client films)."""
import sys, numpy as np
from PIL import Image, ImageDraw
a = sys.argv; d = np.load(a[1]); out = a[2]
views = (a[a.index('--views') + 1] if '--views' in a else 'side,front34').split(','); px = int(a[a.index('--px') + 1]) if '--px' in a else 170
T = d['tris']; C = d['cols']; names = sorted({k.split('__')[0] for k in d.files if '__V' in k}, key=lambda n: ['stand', 'walk', 'melee', 'special', 'death'].index(n) if n in ['stand', 'walk', 'melee', 'special', 'death'] else 9)
def proj(V, view):
    x, y, z = V[:, 0], V[:, 1], V[:, 2]
    if view == 'side': return np.stack([-y, z], 1), x                     # facing left->? forward (-y) to the right
    if view == 'front': return np.stack([x, z], 1), y
    a = np.radians(35); u = x * np.cos(a) + y * np.sin(a); dep = -x * np.sin(a) + y * np.cos(a)
    return np.stack([u, z], 1), dep
L = np.array([0.4, -0.5, 0.75]); L /= np.linalg.norm(L)
rows = []
for n in names:
    Vs = d[f'{n}__V']; cs = d[f'{n}__c']
    for view in views:
        allp = np.concatenate([proj(V, view)[0] for V in Vs]); lo = allp.min(0); hi = allp.max(0)
        S = px / max(hi[1] - min(lo[1], 0), 1) * 0.9; w = int((hi[0] - lo[0]) * S) + 20
        cw = max(w, 120); row = Image.new('RGB', (cw * len(Vs), px + 22), (40, 38, 34)); dr = ImageDraw.Draw(row)
        for k, (V, c) in enumerate(zip(Vs, cs)):
            P, dep = proj(V, view); ox = k * cw + 10 - lo[0] * S + (cw - w) / 2; oy = px - 2
            dr.line([(k * cw, oy), (k * cw + cw - 4, oy)], fill=(90, 80, 60))
            tri = P[T]; dd = dep[T].mean(1); order = np.argsort(dd)[::-1] if view != 'side' else np.argsort(-V[T][:, :, 0].mean(1))
            nrm = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-9
            sh = 0.45 + 0.55 * np.abs(nrm @ L)
            for i in order:
                pts = [(ox + p[0] * S, oy - p[1] * S) for p in tri[i]]
                col = tuple(int(255 * min(1, c_ * sh[i])) for c_ in C[i]); dr.polygon(pts, fill=col)
            dr.text((k * cw + 4, px + 6), f'{n} {view} c{c}', fill=(230, 230, 230))
        rows.append(row)
W = max(r.size[0] for r in rows); im = Image.new('RGB', (W, sum(r.size[1] for r in rows)), (25, 25, 25)); y = 0
for r in rows: im.paste(r, (0, y)); y += r.size[1]
im.save(out); print(out, im.size)
