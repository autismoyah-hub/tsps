"""Two (or more) real places of the kind you are about to lay, found by words and drawn from six sides without roofs: what a maker looks at before laying a place of ours.

    osrs.py scenery like tavern,barrel,bar [OUTFOLDER] [--n 2] [--size 24] [--room] [--old] [--not X,Y]
        words: of the display name or the game's own name of objects, comma between; the first MUST stand there and counts most. A hint, no search engine: name what STANDS in such a place (bar, barrel, stool), not what it is called
        --room: a closed room and what is round it, not a piece of land      --old: also what was built before 2020      --not X,Y: nothing within 100 tiles of that spot
    writes OUTFOLDER/1-sw.png se ne nw top near, 2-.. and 1.json, 2.json (the piece as plain data: `scenery placing 1.json` measures it), and prints where they are and what stands there"""
import json, math, re
from collections import Counter, defaultdict
from pathlib import Path
from . import scenery, ground
from .asset import game
from .overlay import Overlay
NEW = 41000          # objects from about 2020 on have higher ids
SKIP = ('sound', 'icon', 'invis', 'blockwalk', 'clickzone')
VIEWS = dict(sw=(1792, 300), se=(256, 300), ne=(768, 300), nw=(1280, 300), top=(0, 500))


def _all():
    """{(square x, square y): [(id, x, y, plane, shape, rot)]} of the whole map: some ten seconds."""
    g = game(); D = g.objs(); N = g.names('obj'); bad = {i for i in D if not (D[i].get('models') or D[i].get('transforms') or D[i].get('morphs')) or any(q in (N.get(i) or '').lower() for q in SKIP)}; out = {}
    for k in g.c.reference(5)['groups']:
        try: L = [q for q in scenery.locations(k >> 8, k & 255, g.c.files(5, k)[1]) if q[0] in D and q[0] not in bad]
        except (KeyError, IndexError): continue
        if L: out[k >> 8, k & 255] = L
    return out


def cut(M, x0, y0, z, w, h):
    """The piece as plain data, the storeys above left out."""
    Q = [[l, x - x0, y - y0, s, r] for a in range(x0 >> 6, (x0 + w >> 6) + 1) for b in range(y0 >> 6, (y0 + h >> 6) + 1) for l, x, y, p, s, r in M.get((a, b), ()) if p == z and x0 <= x < x0 + w and y0 <= y < y0 + h]; T = {}
    for i in range(w + 1):
        for j in range(h + 1):
            X, Y = x0 + i, y0 + j
            try: S = ground.square(X >> 6, Y >> 6)
            except KeyError: continue
            t = S.get((z, X & 63, Y & 63), {}); high = 0
            for k in range(z + 1): v = S.get((k, X & 63, Y & 63), {}).get('high'); high += (240 if k else 0) if v is None else v          # where the map gives no height the client invents one: taken as level
            T[i, j] = {**{k: v for k, v in t.items() if k in ('under', 'over', 'shape', 'turn')}, 'high': high}
    m = min((t['high'] for t in T.values()), default=0); [t.update(high=t['high'] - m) for t in T.values()]
    return dict(size=[w, h], tiles={f'{i},{j}': t for (i, j), t in T.items()}, things=Q, at=[x0, y0, z])


def draw(d, out, name, zoom=1.5, reach=16):
    """Six pictures: four corners, from above, and near to where most stands. Round the piece plain ground of its commonest edge paint."""
    w, h = d['size']; T = {tuple(map(int, k.split(','))): v for k, v in d['tiles'].items()}; edge = [T.get((x, y), {}) for x in range(w) for y in range(h) if x in (0, w - 1) or y in (0, h - 1)]
    plain = (Counter(t['under'] for t in edge if 'under' in t).most_common(1) or [(71, 0)])[0][0]; level = sum(t.get('high', 0) for t in edge) / max(1, len(edge))
    def tile(x, y):
        far = max(x - w + 1, y - h + 1, -x, -y)
        if far <= 0: return dict(T.get((x, y), {}))
        if far > reach: return None
        H = T.get((min(max(x, 0), w), min(max(y, 0), h)), {}).get('high', 0); return dict(under=plain, high=round(H + (level - H) * min(1, max(0, far - 1) / 6)))
    G = scenery.Land(Overlay(), tile, (w, h), reach=reach + 2); G.rows = [(l, G.x + x, G.y + y, s, r) for l, x, y, s, r in d['things']]; s = G.scene((w, h)); dist = 330 + 62 * max(w, h)
    H = Counter((q[1] // 4, q[2] // 4) for q in d['things'] if q[3] in (10, 11)); a, b = max(H, key=H.get) if H else (w // 8, h // 8); V = {n: (y, p, dist, (w / 2, h / 2)) for n, (y, p) in VIEWS.items()}; V['near'] = (128, 260, 1000, (a * 4 + 2, b * 4 + 2))
    for n, (yaw, pitch, dd, (lx, ly)) in V.items(): t = pitch * math.tau / 2048; s.shots.append((n, [1], [f'cam={G.x + lx},{G.y + ly},{8 * yaw},{dd * math.cos(t):.4f},{dd * math.sin(t):.4f},60', f'focal={256 * zoom:g}', f'size={round(512 * zoom)},{round(334 * zoom)}']))
    q = scenery.run(s); Path(out).mkdir(parents=True, exist_ok=True)
    for n in V: q[n][1].save(Path(out) / f'{name}-{n}.png')


def find(words, n=2, size=24, room=False, old=False, avoid=None, M=None):
    """The n best windows for these words, far from each other: [(score, x, y, plane, w, h, {word: how many})]."""
    M = M or _all(); g = game(); D = g.objs(); N = g.names('obj'); W = [w.strip().lower() for w in words if w.strip()]
    text = {i: f"{D[i].get('name') or ''} {N.get(i) or ''}".lower() for i in {q[0] for L in M.values() for q in L}}; hit = {i: [k for k, w in enumerate(W) if re.search(rf'(?<![a-z]){re.escape(w)}(?:s|es)?(?![a-z])', t)] for i, t in text.items()}; near = defaultdict(list)
    lost = [w for k, w in enumerate(W) if not any(k in v for v in hit.values())]; lost and print('no object on the map has the word:', *lost)
    cell = defaultdict(list)          # by eighths of a square, so that a window is a few cells
    for L in M.values():
        for q in L: cell[q[3], q[1] // 8, q[2] // 8].append(q)
    k = max(1, round(size / 8)); start = {(z, a - i, b - j) for (z, a, b), L in cell.items() if any(hit[q[0]] for q in L) for i in range(k) for j in range(k)}; best = []
    for z, a, b in start:
        if z and not room: continue
        L = [q for i in range(k) for j in range(k) for q in cell.get((z, a + i, b + j), ())]; st = [q for q in L if q[4] in (10, 11)]; walls = sum(q[4] in (0, 1, 2, 3, 9) for q in L)
        if len(st) < (12 if room else 25) or (room and walls < 16): continue
        new = sum(q[0] >= NEW for q in st) / len(st)
        if new < .5 and not old: continue
        c = Counter(k_ for q in L for k_ in hit[q[0]]); kinds = len({q[0] for q in st})
        if not c[0]: continue
        score = sum((2 * min(8, c[i]) ** .5 if i == 0 else min(3, c[i]) ** .5) for i in range(len(W))) + .5 * len(c) + min(1, kinds / 30) + min(1, len(st) / (size * size * .12)) * .5
        if avoid and abs(a * 8 - avoid[0]) < 100 and abs(b * 8 - avoid[1]) < 100: continue
        best.append((round(score, 2), a * 8, b * 8, z, size, size, {W[i]: v for i, v in c.items()}, tuple(sorted(Counter(q[0] for q in st).items()))))
    best.sort(key=lambda t: (-t[0], t[1], t[2])); out = []
    for t in best:          # another corner of the same town, or a copy of the same place elsewhere, is no second example
        if any(abs(t[1] - o[1]) < 64 and abs(t[2] - o[2]) < 64 or len(set(t[7]) & set(o[7])) > .5 * min(len(t[7]), len(o[7])) for o in out): continue
        out.append(t)
        if len(out) == n: break
    return M, [t[:7] for t in out]


def main(words, out=None, n=2, size=None, room=False, old=False, avoid=None):
    out = Path(out or 'like'); M, L = find(words, n, size or (16 if room else 24), room, old, avoid); g = game(); D = g.objs(); N = g.names('obj')
    if not L: raise SystemExit('nothing on the map has these together. Name things that stand there, fewer words, or --old')
    for k, (score, x, y, z, w, h, c) in enumerate(L, 1):
        d = cut(M, x, y, z, w, h); draw(d, out, k); (out / f'{k}.json').write_text(json.dumps(d), encoding='utf8'); T = Counter((D[q[0]].get('name') if (D[q[0]].get('name') or 'null') != 'null' else N.get(q[0])) for q in d['things'] if q[3] in (10, 11))
        print(f'{k}: {x},{y},{z}  has ' + ', '.join(f'{a} {b}' for a, b in c.items()) + '  | stands there: ' + ', '.join(f'{b} {a}' for a, b in T.most_common(10)))
    print(f'drawn: {out}/1-sw se ne nw top near.png ..  Look at all of them before you lay a tile, and again while you work. Learn how it is laid; yours is another place.'); return L
