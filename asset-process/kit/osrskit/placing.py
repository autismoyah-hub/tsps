"""How things are LAID in a place of ours, beside 200 pieces of the real map built since 2020 and real cities. What it can see: too few things, each alone, all turned one way, rings, bare floors, endless walls. What it cannot: whether the place is any good.

    osrs.py scenery placing FOLDER|ensemble.json|X,Y,PLANE[,WIDE,HIGH]|PLACE.json [--room]      a room or land of ours, a real place, or plain data {"size": [w, h], "tiles": {"x,y": {under, over, shape, turn, high}}, "things": [[id, x, y, shape, rot], ..]}
    osrskit.placing.report(P)                                                            a bigplace.Place

A thing is what stands on the ground (shapes 10, 11). Walls, what hangs on them and what lies flat are counted apart. "Touch": no tile between. Where from: archaeology/W11-construction/places (69 judges)."""
import json, math, random, re
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path
REF = Path(__file__).with_name('placing.json')
ROWS = [('things on 100 tiles', 'n100'), ('kinds of thing', 'kinds'), ('% that touch another', 'touch'), ('% in heaps of three or more', 'heap'), ('% within a tile of one of their kind', 'like1'), ('evenness (1 chance, more strewn, less clumped)', 'even'),
        ('% that touch a wall or fence', 'wall0'), ('% turned the commonest way (in pieces of 24)', 'turn'), ('% set at 45 degrees', 'slant'), ('largest empty square, tiles a side', 'hole'), ('longest straight wall, tiles', 'run'),
        ('% of sharp floor cut along the tile', 'cut'), ('soft ground paints', 'paints'), ('% of tiles with something lying', 'lying'),
        ('% of wall pieces that slant (cut corners)', 'diag'), ('% of tiles bare all round', 'bare')]          # these two: places that met all the others still lost to the real ones (trial places2)
SIDE = ((0, 0, 0, 1), (0, 1, 1, 1), (1, 0, 1, 1), (0, 0, 1, 0)); SKIP = ('sound', 'icon', 'invis', 'blockwalk', 'clickzone')
def standing(s): return s in (10, 11)


def _family(n): return re.sub(r'(_?\d+[a-z]?|_[lr]|_mirror|_offset|_small|_corner|_open|_large)+$', '', n) or n


def measure(size, tiles, things, name, foot, piece=24, region=None):
    """things: (id, x, y, shape, rot); name(id) -> its name, foot(id) -> its size unturned. region: count what stands on these tiles only (inside(..): the closed rooms); the last two rows always see the whole piece. None if fewer than four stand there."""
    w, h = size; A = set(region or ((x, y) for x in range(w) for y in range(h))); T = tiles; st = [q for q in things if standing(q[3]) and (q[1], q[2]) in A]; n = len(st); m = {}
    if n < 4: return None
    z = [foot(q[0])[::1 if q[4] % 2 == 0 else -1] for q in st]; box = [(q[1], q[2], q[1] + a, q[2] + b) for q, (a, b) in zip(st, z)]; gap = lambda a, b: max(0, a[0] - b[2], b[0] - a[2], a[1] - b[3], b[1] - a[3])
    near = defaultdict(list)          # by cells of 8 tiles: a whole city is measured in seconds
    for i, b in enumerate(box):
        for c in {(x // 8, y // 8) for x in (b[0] - 1, b[2] + 1) for y in (b[1] - 1, b[3] + 1)}: near[c].append(i)
    N = [set() for _ in box]
    for L in near.values():
        for i in L: N[i].update(j for j in L if j != i and gap(box[i], box[j]) <= 1)
    G = [[j for j in N[i] if gap(box[i], box[j]) == 0] for i in range(n)]; F = [_family(str(name(q[0]))) for q in st]
    m['n100'] = 100 * n / len(A); m['kinds'] = len({q[0] for q in st}); m['touch'] = 100 * sum(map(bool, G)) / n; m['like1'] = 100 * sum(any(F[i] == F[j] for j in N[i]) for i in range(n)) / n
    seen, H = set(), []
    for i in range(n):
        todo, c = [i], 0
        while todo:
            k = todo.pop()
            if k not in seen: seen.add(k); c += 1; todo += G[k]
        H.append(c)
    m['heap'] = 100 * sum(c for c in H if c >= 3) / n
    from scipy.spatial import cKDTree
    nn = lambda P: float(cKDTree(P).query(P, k=2)[0][:, 1].mean()); C = [((a + c) / 2, (b + d) / 2) for a, b, c, d in box]; r = random.Random(7); L = sorted(A); m['even'] = nn(C) / (sum(nn([(x + .5, y + .5) for x, y in r.sample(L, min(n, len(L)))]) for _ in range(12)) / 12)
    W = []
    for l, x, y, s, q in things:
        if s in (0, 2): W += [(x + SIDE[k][0], y + SIDE[k][1], x + SIDE[k][2], y + SIDE[k][3]) for k in ([q % 4] if s == 0 else [q % 4, (q + 1) % 4])]
        elif s == 9: W.append((x, y, x + 1, y + 1))
    m['wall0'] = 100 * sum(any(gap(b, e) == 0 for e in W) for b in box) / n if W else None
    full = {(x, y) for a, b, c, d in box for x in range(a, c) for y in range(b, d)}; S = {}
    for x, y in sorted(A - full): S[x, y] = 1 + min(S.get((x - 1, y), 0), S.get((x, y - 1), 0), S.get((x - 1, y - 1), 0))
    m['hole'] = max(S.values(), default=0); share = []          # a street may turn all its stalls to it: read the turning in pieces, and take the middle one
    for a in range(0, max(1, w - piece + 1), piece - 4):
        for b in range(0, max(1, h - piece + 1), piece - 4):
            R = Counter(q[4] % 4 for q in st if a <= q[1] < a + piece and b <= q[2] < b + piece)
            if sum(R.values()) >= min(12, n): share.append(100 * R.most_common(1)[0][1] / sum(R.values()))
    m['turn'] = sorted(share)[len(share) // 2] if share else None; m['slant'] = 100 * sum(q[3] == 11 for q in st) / n
    ov = [T[t] for t in A if t in T and T[t].get('over') is not None]; m['cut'] = 100 * sum(bool(t.get('shape')) for t in ov) / len(ov) if len(ov) >= 5 else None
    m['paints'] = sum(c > .02 * len(A) for i, c in Counter(T.get(t, {}).get('under') for t in A).items() if i is not None) if T else None; m['lying'] = 100 * len({(q[1], q[2]) for q in things if q[3] == 22} & A) / len(A)
    B = defaultdict(set); best = 0
    for l, x, y, s, q in things:
        if s == 0: B[l, q % 4, x if q % 2 == 0 else y].add(y if q % 2 == 0 else x)
    for v in B.values():
        for a in v:
            c = 1
            while a - 1 not in v and a + c in v: c += 1
            best = max(best, c)
    m['run'] = best; E = [q for q in things if standing(q[3])]; V = [q for q in things if q[3] in (0, 1, 2, 3, 9)]; m['diag'] = 100 * sum(q[3] == 9 for q in V) / len(V) if len(V) >= 12 else None
    use = {(q[1], q[2]) for q in V} | {(q[1] + i, q[2] + j) for q in E for a, b in [foot(q[0])[::1 if q[4] % 2 == 0 else -1]] for i in range(a) for j in range(b)}; full = {(x + i, y + j) for x, y in use for i in (-1, 0, 1) for j in (-1, 0, 1)}
    m['bare'] = 100 * sum((x, y) not in full for x in range(w) for y in range(h)) / w / h; return m


def inside(size, things):
    """the closed rooms: every tile that walls shut off from the edge of the piece (a doorway without a door, up to two tiles wide, counts as shut)"""
    w, h = size; W = {}; side = ((-1, 0), (0, 1), (1, 0), (0, -1)); shut = set()
    for l, x, y, s, r in things:
        if s in (0, 2): W.setdefault((x, y), set()).update({r % 4} if s == 0 else {r % 4, (r + 1) % 4})
        elif s in (1, 3, 9): shut.add((x, y))
    has = lambda x, y, k: k in W.get((x, y), ()) or (k + 2) % 4 in W.get((x + side[k][0], y + side[k][1]), ())
    gap = set()          # openings of one or two tiles in a straight wall
    for x in range(w):
        for y in range(h):
            for k in range(4):
                if has(x, y, k): continue
                a, b = side[(k + 1) % 4]
                for n in (1, 2):
                    for o in range(n):
                        if has(x - a * (o + 1), y - b * (o + 1), k) and has(x + a * (n - o), y + b * (n - o), k): gap.add((x, y, k))
    out = {(x, y) for x in range(w) for y in range(h) if (x in (0, w - 1) or y in (0, h - 1)) and (x, y) not in shut}
    edge = [t for t in out if any(not (0 <= t[0] + side[k][0] < w and 0 <= t[1] + side[k][1] < h) and k not in W.get(t, ()) for k in range(4))]; todo = list(edge); seen = set()
    while todo:
        t = todo.pop()
        if t in seen or t in shut or not (0 <= t[0] < w and 0 <= t[1] < h): continue
        seen.add(t)
        for k, (a, b) in enumerate(side):
            u = t[0] + a, t[1] + b
            if not has(*t, k) and (*t, k) not in gap and (*u, (k + 2) % 4) not in gap: todo.append(u)
    return {(x, y) for x in range(w) for y in range(h)} - seen


@lru_cache(4)
def _names():
    from .asset import game
    return game().names('obj')
def _foot(l):
    from .asset import game
    return game().obj(l)['size']


def real(x0, y0, plane=0, w=64, h=64):
    """The game's own ground there -> (size, tiles, things) for measure()."""
    from . import scenery, ground
    from .asset import game
    D = game().objs(); nm = _names(); Q = []; T = {}
    for rx in range(x0 >> 6, (x0 + w - 1 >> 6) + 1):
        for ry in range(y0 >> 6, (y0 + h - 1 >> 6) + 1):
            try: L = scenery.locations(rx, ry, game().c.files(5, rx << 8 | ry)[1]); S = ground.square(rx, ry)
            except (KeyError, IndexError): continue
            for l, X, Y, p, s, r in L:
                if x0 <= X < x0 + w and y0 <= Y < y0 + h and p == plane and l in D and (D[l].get('models') or D[l].get('transforms') or D[l].get('morphs')) and not any(q in (nm.get(l) or '').lower() for q in SKIP): Q.append((l, X - x0, Y - y0, s, r))
            for i in range(64):
                for j in range(64):
                    if 0 <= (a := (rx << 6) + i - x0) < w and 0 <= (b := (ry << 6) + j - y0) < h: T[a, b] = S.get((plane, i, j), {})
    return (w, h), T, Q


def ours(path):
    """An ensemble.json (room or land)."""
    import runpy
    from .scenery import Room
    R = Room(path); Q = []; size_, nm = {}, {}
    for l, x, y, s, r, z, n in R.rows():
        if isinstance(x, int) and isinstance(y, int): Q.append((l, x, y, s, r)); size_[l] = z; nm[l] = n
    w, h = R.d['room']; tile = runpy.run_path(str(R.dir / R.d['land']))['tile'] if R.d.get('land') else None; T = {(x, y): tile(x, y) or {} for x in range(w) for y in range(h)} if tile else {}
    return (w, h), T, Q, lambda l: _names().get(l) or nm.get(l) or l, lambda l: size_.get(l) or _foot(l)


def show(m, room=False, title='yours'):
    """Prints it beside the real ones; what lies past nine in ten of them is marked."""
    if not m: print('fewer than four things stand there: nothing to measure'); return []
    R = json.loads(REF.read_text(encoding='utf8')); K = ['room'] if room else ['village', 'ruin or cave']; f = lambda v: '-' if v is None else f'{v:.2f}' if abs(v) < 3 and v != int(v) else f'{v:.0f}'; odd = []
    print(f'{"":46}{title[:12]:>12}' + ''.join(f'{"real " + k + " (1/4, middle, 3/4)":>42}' for k in K) + ('' if room else f'{"cities since 2019":>20}{"older cities":>15}'))
    for t, c in ROWS:
        v = m.get(c); L = [R['kinds'][k][c] for k in K]; far = v is not None and c not in ('kinds',) and all(q[0] is not None and (v < q[0] or v > q[4]) for q in L); side = '' if not far else '  << less than nine real ones in ten' if v < L[0][0] else '  << more than nine real ones in ten'
        print(f'{t:46}{f(v):>12}' + ''.join(f'{" / ".join(f(x) for x in q[1:4]):>42}' for q in L) + ('' if room else f'{f(R["new"].get(c)):>20}{f(R["old"].get(c)):>15}') + side)
        if far: odd.append(c)
    print('A guide, not a judgement: real places lie outside too. Look at the picture; ask blind which of two places the game\'s artists laid out (craft/blind.md).'); return odd


def of_place(P):
    """A bigplace.Place, its ground floor."""
    from . import scenery
    from .asset import game
    Q = []; Z, nm = {}, {}
    for use, x, y, r, s, z, _ in P.rows:
        if z or not (0 <= x < P.w and 0 <= y < P.h): continue
        if isinstance(use, int): Q.append((use, x, y, scenery.spec_shape(game().obj(use)) if s is None else s, r))
        else: q = P.things[use]; Z[use] = tuple(q[2]); nm[use] = use; Q.append((use, x, y, (q[3] or [10])[0] if s is None else s, r))
    return (P.w, P.h), {(x, y): P.tile(x, y) for x in range(P.w) for y in range(P.h)}, Q, lambda l: nm.get(l) or _names().get(l) or l, lambda l: Z.get(l) or _foot(l)
def report(P): return show(measure(*of_place(P)))


def main(what, room=False):
    what = str(what)
    def go(S, room, title='yours'): I = inside(S[0], S[2]) if room else (); show(measure(*S, region=I if len(I) >= 12 else None), room=room, title=title)
    if re.fullmatch(r'\d+,\d+(,\d+)*', what): go((*real(*map(int, what.split(','))), lambda l: _names().get(l) or l, _foot), room, 'there'); return
    p = Path(what); p = p / 'ensemble.json' if p.is_dir() else p; d = json.loads(p.read_text(encoding='utf8'))
    if 'things' in d: go((d['size'], {tuple(map(int, k.split(','))): v for k, v in d.get('tiles', {}).items()}, [tuple(q) for q in d['things']], lambda l: _names().get(l) or l, _foot), room); return
    go(ours(p), bool(d.get('walls')))
