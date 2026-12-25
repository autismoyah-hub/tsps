"""Human NPCs from the game's own body and clothing parts. parts(ids) lists what real people of a job are made of: one row per part,
its region, who else wears it, and a picture of the person losing nothing but that part (so you see what the part is)."""
from collections import Counter
from functools import lru_cache
from pathlib import Path
import numpy as np
from . import stage
from .asset import game
from .overlay import Overlay

REGION = {**{l: 'head' for l in (1, 3, 49)}, **{l: 'body' for l in (2, 8, 4, 5, 58, 59, 60)}, **{l: 'arms' for l in (17, 18, 19, 20, 21, 22, 23, 24, 25, 26)}, **{l: 'hands' for l in (27, 28)},
          **{l: 'legs' for l in (29, 30, 31, 32, 34, 35, 37, 38, 40, 41, 42, 43, 44)}, **{l: 'feet' for l in (0, 45, 46, 47, 48)}, 50: 'held right', 161: 'held left', **{l: 'cape' for l in (9, 10, 11, 12, 13, 14, 15, 16)}}


@lru_cache(maxsize=1)
def wearers():
    """{model id: [npc ids]} over people who stand with 808 (the ordinary human idle)."""
    w = {}
    for i, d in game().npcs().items():
        if d['animations'][0] == 808:
            for m in d['models']: w.setdefault(m, []).append(i)
    return w


def region(mid):
    m = game().model(mid); L = m.L[np.unique(m.F)]; c = Counter(REGION.get(int(l), f'label {l}') for l in L); return c.most_common(1)[0][0]


def parts(ids, out='parts.png'):
    g = game(); W = wearers(); s = stage.Scene(); rows = []
    for i in ids:
        d = g.npc(i); print(f'\n{i} {d["name"]}: scale {d["scale"]} recolour {d["recolor"]} idle {d["animations"][0]} walk {d["animations"][3]}')
        for n, mid in enumerate(d['models']):
            o = W.get(mid, []); m = g.model(mid); u = np.unique(m.F); h = -m.V[u, 1]
            print(f'   {n} model {mid:6d} {region(mid):11s} {len(m.F):4d} faces, {h.min():.0f} to {h.max():.0f} up, paints {len(set(m.C.tolist()))}; worn by {len(o)} others: ' + ', '.join(sorted({g.npc(x)["name"] for x in o[:40]} - {d["name"]})[:6]))
    o = Overlay(); keep = []
    for i in ids:
        d = g.npc(i); keep.append([(None, i)] + [(mid, o.npc(dict(d, name='part', models=[mid]))) for mid in d['models']])
    s = stage.Scene(o.build()); s.shoot('b', 'front34', [0], 1, 3, only=[], near=4)
    for r, row in enumerate(keep):
        for c, (mid, n) in enumerate(row): s.shoot((r, c), 'front34', [2], 1, 3, only=[s.npc(n, 1, 808)], near=4)
    p = s.run(); bl = p['b'][0]; box = stage.union([stage.subject_box(p[(r, 0)][2], bl) for r in range(len(keep))], 8, bl.size)
    n = max(len(r) for r in keep); stage.grid([[p[(r, c)][2].crop(box) for c in range(len(row))] for r, row in enumerate(keep)], out, [f'{i}\n{g.npc(i)["name"][:14]}' for i in ids], ['whole'] + list(range(n - 1)))
    print('\npictures:', out)
