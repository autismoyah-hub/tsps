"""A clip as a STRIP to work from: its eight telling moments, from two sides, under each the cycle it comes at and how fast the way to the next one is. For a movement nobody has (craft/motion.md).

    osrs.py motion strip NPC SEQ [OUT.png] [--n 8]                a real clip; or FOLDER CLIP, one of ours
    osrs.py motion strip NPC SEQ OUT.png --under SHEET.png        the same cycles under YOUR painted sheet of eight panels, four above and four below

Which moments: the first, the last, and then always the pose farthest from all taken so far. So the extremes come out (deepest gather, highest lift, the blow, the rest), and no two look alike.
The bar: how far the body goes in a cycle on the way to the next moment; full is the fastest way of the clip."""
import json, tempfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from . import config, stage
from .asset import Asset, game
from .check import poses
from .overlay import Overlay
VIEWS = ('side', 'front34'); DARK, BAR, HOT, DIM = (24, 25, 29), (55, 57, 64), (255, 170, 70), (190, 195, 205)


def telling(a, clip, n=8):
    """-> [(cycle, pace to the next)], the whole length, the solid points of the body at those moments"""
    m = a.body(); u = np.unique(m.F[m.solid()]); P = [np.asarray(p, float)[u] for p in poses(m, clip)]; L = [int(x) for x in clip['lengths']]; t = np.cumsum([0] + L[:-1])
    size = np.sqrt(((P[0] - P[0].mean(0)) ** 2).sum(1).mean()); d = lambda i, j: np.linalg.norm(P[i] - P[j], axis=1).mean() / size; take = [0, len(P) - 1]
    while len(take) < min(n, len(P)):
        far = [min(d(i, j) for j in take) for i in range(len(P))]; k = int(np.argmax(far))
        if far[k] < .04: break
        take.append(k)
    take.sort(); pace = [sum(d(k, k + 1) for k in range(i, j)) / max(1, t[j] - t[i]) for i, j in zip(take, take[1:])] + [0.]
    return list(zip(t[take].tolist(), pace)), sum(L), [P[i] * [1, -1, 1] for i in take]


def _foot(d, T, long, i, x, y, w):
    """What stands under panel i."""
    f = lambda k: ImageFont.truetype('arialbd.ttf', k); t, k = T[i]; top = max(p for _, p in T) or 1; big = 20 if w < 320 else 24
    if i + 1 == len(T): d.text((x + 8, y + 5), f'{i + 1}: cycle {t}, end {long}', font=f(big), fill='white'); return
    d.text((x + 8, y + 5), f'{i + 1}: cycle {t}', font=f(big), fill='white'); s = f'{T[i + 1][0] - t} to the next'; d.text((x + w - 10 - d.textlength(s, font=f(big - 6)), y + 9), s, font=f(big - 6), fill=DIM)
    d.rectangle((x + 8, y + 36, x + w - 10, y + 48), fill=BAR); d.rectangle((x + 8, y + 36, x + 8 + (w - 18) * k / top, y + 48), fill=HOT)


def strip(who, clip, out='strip.png', n=8, under=None, W=250, H=250):
    own = Path(who) / 'asset.json'; tmp = None
    if own.exists(): a = Asset(who); name, title = clip, f'{a.d["name"]} {clip}'
    else:
        npc = int(who); c = game().npc(npc); tmp = tempfile.TemporaryDirectory(dir=config.path('scratch')); d = Path(tmp.name); name = 'it'; title = f'{c["name"]} {npc}, clip {clip}'
        (d / 'asset.json').write_text(json.dumps(dict(name=str(npc), kind='creature', body=str(npc), models=list(c['models']), recolor=c['recolor'], size=c['size'], scale=c['scale'], clips=dict(it=int(clip)), peers=[npc]))); a = Asset(d)
    T, long, P = telling(a, a.clip(name), n); say = f'{title}: {long} cycles; moments at {", ".join(str(t) for t, _ in T)}; pace to the next, fastest 100: {", ".join(f"{100 * k / max(p for _, p in T):.0f}" for _, k in T[:-1])}'
    if under:
        if len(T) != 8: raise SystemExit(f'the clip has only {len(T)} telling moments: take another one')
        im = Image.open(under).convert('RGB'); w, h = im.width // 4, im.height // 2; o = Image.new('RGB', (w * 4, (h + 60) * 2), DARK); e = ImageDraw.Draw(o)
        for i in range(8): x, y = i % 4 * w, i // 4 * (h + 60); o.paste(im.crop((x, i // 4 * h, x + w, i // 4 * h + h)), (x, y)); _foot(e, T, long, i, x, y + h, w)
    else:
        ov = Overlay(); p, cl = a.place(ov); s = stage.Scene(ov.build()); z = a.d['size']; h = s.npc(p, z, cl.get(name, int(clip) if tmp else None)); A = np.concatenate(P) * np.array(a.d['scale'])[[0, 1, 0]] / 128; mid = (A.min(0) + A.max(0)) / 2; zoom = 1150 / np.linalg.norm(np.ptp(A, axis=0)); can = (1300 / zoom, 1100 / zoom); t = [x for x, _ in T]; at = (float(mid[0]), float(mid[1]), float(mid[2]))
        for v in VIEWS: s.shoot(v, v, t, z, zoom, only=[h], canvas=can, near=z + 3, at=at); s.shoot('0' + v, v, [0], z, zoom, only=[], canvas=can, near=z + 3, at=at)
        r = s.run(); o = Image.new('RGB', (W * len(T), 2 * H + 56), DARK); light = [round(255 * (i / 255) ** .75) for i in range(256)] * 3
        for row, v in enumerate(VIEWS):          # the same cut for all moments of a view: what travels is seen to travel
            e0 = np.asarray(r['0' + v][0].convert('RGB'), int); m = np.zeros(e0.shape[:2], bool)
            for x in t: m |= np.abs(np.asarray(r[v][x].convert('RGB'), int) - e0).max(2) > 12
            yy, xx = np.nonzero(m); c = ((xx.min() + xx.max()) / 2, (yy.min() + yy.max()) / 2); g = max(np.ptp(xx), np.ptp(yy)) / 2 + 14
            for i, x in enumerate(t): o.paste(r[v][x].convert('RGB').crop([round(q) for q in (c[0] - g, c[1] - g, c[0] + g, c[1] + g)]).point(light).resize((W - 4, H - 4), Image.LANCZOS), (i * W, row * H))
        e = ImageDraw.Draw(o); [_foot(e, T, long, i, i * W, 2 * H, W) for i in range(len(T))]
    o.save(out); print(say); print(Path(out).resolve())
