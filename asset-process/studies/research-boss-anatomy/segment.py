"""Anatomical regions per face from regions.json, and the region-map board that shows them.
    seg = segment(key)  -> dict(m, region (per face, str), home (anatomical region ignoring the translucency override),
                               drawn, trans, special, vp, fp)
usage: segment.py [KEY..]   -> render/.../board-02-region-maps.png (+ work/regions-KEY.png)
"""
import sys, os, json, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw
from common import *

RULES = json.loads((HERE / 'regions.json').read_text())

def _match(spec, p, info, sub_cache, key):
    if spec.startswith('subtree:'):
        r = int(spec.split(':')[1])
        if r not in sub_cache: sub_cache[r] = set(subtree(sub_cache['parent'], r))
        return p in sub_cache[r]
    if spec.startswith('near:'):
        _, lab, rad = spec.split(':'); c = info.get(int(lab))
        return c is not None and np.linalg.norm(info[p]['c'] - c['c']) <= float(rad)
    if spec.startswith('expr:'):
        c = info[p]['c']
        env = dict(x=c[0], h=-c[1], z=c[2], ax=abs(c[0]), nv=info[p]['nv'], p=p)
        return bool(eval(spec[5:], {}, env))
    for part in spec.split(','):
        a, _, b = part.partition('-')
        if int(a) <= p <= int(b or a): return True
    return False

def segment(key):
    m = load(key); drawn, trans, special = classes(m)
    vp = vertex_parts(m); fp = face_parts(m, vp)
    info = {}
    for p in set(vp.tolist()):
        s = vp == p; info[p] = dict(c=m['V'][s].mean(0), nv=int(s.sum()))
    sub_cache = {}
    if m['weighted']: sub_cache['parent'] = bones(key)['parent']
    part_region = {}
    for p in info:
        reg = 'torso'
        for r, spec in RULES.get(key, []):
            if spec.startswith('subtree:') and not m['weighted']: continue
            if _match(spec, p, info, sub_cache, key): reg = r; break
        part_region[p] = reg
    home = np.array([part_region.get(int(p), 'torso') for p in fp], dtype=object)
    region = home.copy()
    region[(trans & (m['A'] >= 30)) | special] = 'vfx'      # alpha 1..29 is near-opaque body (Araxxor's legs 10, Doom 17-18)
    return dict(m=m, region=region, home=home, drawn=drawn, trans=trans, special=special, vp=vp, fp=fp, part_region=part_region)

def region_picture(key, seg, px=None, height=330):
    m = seg['m']; d = seg['drawn']
    show = d & (seg['region'] != 'vfx') & (seg['region'] != 'ground')
    F = m['F'][show]; V = m['V']; Vb = V[np.unique(F)]
    ext = Vb.max(0) - Vb.min(0); px = px or height / max(ext[1], ext[0] * 0.6, 1)
    cols = [REGION_RGB[r] for r in seg['region'][show]]
    tiles = []
    for view in ('front', 'side', 'back'):
        im, _ = ortho(V, F, cols, view, px, Vb.min(0), Vb.max(0))
        tiles.append(im)
    H = max(t.shape[0] for t in tiles)
    tiles = [np.pad(t, ((0, H - t.shape[0]), (0, 6), (0, 0)), constant_values=40) for t in tiles]
    return np.concatenate(tiles, 1)

def board(keys, out):
    f = font(18); f2 = font(14)
    pics = []
    for k in keys:
        s = segment(k); a = region_picture(k, s)
        name = BOSSES[k]['name'] if k in BOSSES else OURS[k]['name']
        im = Image.fromarray(np.pad(a, ((30, 6), (0, 0), (0, 0)), constant_values=40)); dr = ImageDraw.Draw(im)
        dr.text((6, 4), f'{name}  (front | side | back, rest/bind mesh, opaque faces; vfx and ground not drawn)', fill=(235, 235, 235), font=f2)
        pics.append(np.asarray(im)); Image.fromarray(a).save(RENDER / 'work' / f'regions-{k}.png')
    # pack into 3 columns
    cols = 3; rows = [pics[i:i + cols] for i in range(0, len(pics), cols)]
    W = max(sum(p.shape[1] for p in r) for r in rows)
    out_rows = []
    for r in rows:
        H = max(p.shape[0] for p in r)
        row = np.concatenate([np.pad(p, ((0, H - p.shape[0]), (0, 10), (0, 0)), constant_values=40) for p in r], 1)
        out_rows.append(np.pad(row, ((0, 0), (0, W + 10 * cols - row.shape[1]), (0, 0)), constant_values=40))
    img = Image.fromarray(np.concatenate(out_rows, 0)); dr = ImageDraw.Draw(img)
    x = 10
    leg = Image.new('RGB', (img.width, 40), (40, 40, 40)); dl = ImageDraw.Draw(leg)
    for r in REGIONS:
        dl.rectangle((x, 10, x + 22, 30), fill=REGION_RGB[r]); dl.text((x + 28, 10), REGION_NAME[r], fill=(230, 230, 230), font=f2); x += 40 + 8 * len(REGION_NAME[r])
    full = Image.new('RGB', (img.width, img.height + 40)); full.paste(leg, (0, 0)); full.paste(img, (0, 40))
    full.save(out)

if __name__ == '__main__':
    keys = sys.argv[1:] or list(BOSSES)
    board(keys, RENDER / ('board-02-region-maps.png' if not sys.argv[1:] else 'work/regions-check.png'))
