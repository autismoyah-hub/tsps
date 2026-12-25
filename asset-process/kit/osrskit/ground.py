"""The game's own ground, read back from its map: what paint, what texture, how high, tile by tile. The way its artists build a place is this and stock pieces.

    real(1825, 3107, 0, reach=20)           {(dx, dy): {'under': id, 'over': id, 'shape': 0..11, 'turn': 0..3, 'high': units, 'flags': ..}}, the words land.py and mapout.Map use
    show((x, y, plane), reach)              the same as letters, with what each letter is
`under` and `over` are ids of the game's own floors: no colour of ours, so a server can show exactly the same."""
from collections import Counter
from functools import lru_cache
from .asset import game


@lru_cache(maxsize=64)
def square(rx, ry):
    """A map square: {(plane, x, y): tile}. high only where the map says it (None: the client invents a rolling height)."""
    b = game().c.files(5, rx << 8 | ry)[0]; p = 0; out = {}
    for z in range(4):
        for x in range(64):
            for y in range(64):
                t = {}
                while True:
                    k = b[p] << 8 | b[p + 1]; p += 2
                    if k == 0: break
                    if k == 1: t['high'] = (0 if b[p] == 1 else b[p]) * 8; p += 1; break
                    if k <= 49: o = b[p] << 8 | b[p + 1]; p += 2; t.update(over=o - 1, shape=(k - 2) >> 2, turn=(k - 2) & 3) if o else None
                    elif k <= 81: t['flags'] = k - 49
                    else: t['under'] = k - 82
                if t: out[z, x, y] = t
    return out


def real(x, y, plane=0, reach=16):
    """The game's own ground round a tile: {(dx, dy): dict(under, over, shape, turn, high)}."""
    out = {}
    for i in range(-reach, reach + 1):
        for j in range(-reach, reach + 1):
            try: t = square((x + i) >> 6, (y + j) >> 6).get((plane, x + i & 63, y + j & 63))
            except KeyError: continue
            if t: out[i, j] = dict(t)
    return out


@lru_cache(maxsize=None)
def paint(kind, i):
    """'under' or 'over', id -> (rrggbb or None, texture or None)"""
    b = game().c.files(2, dict(under=1, over=4)[kind])[i]; c = t = None; p = 0
    while p < len(b) and b[p]:
        k = b[p]; p += 1
        if k == 1: c = b[p:p + 3].hex(); p += 3
        elif k == 7: p += 3
        elif k == 2: t = b[p]; p += 1
        elif k != 5: break
    return c, t


def show(at, reach=16):
    """That ground as letters: paints under and over, and the heights, with their numbers and colours."""
    T = real(*at, reach); L = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'; out = []
    for kind in ('under', 'over'):
        n = Counter(t.get(kind) for t in T.values()); n.pop(None, None); name = {i: L[k % 52] for k, (i, _) in enumerate(n.most_common())}
        out.append(kind + ': ' + '  '.join(f'{name[i]}={i} {paint(kind, i)[0]}' + (f' texture {paint(kind, i)[1]}' if paint(kind, i)[1] is not None else '') + f' x{k}' for i, k in n.most_common()))
        out += [''.join((name.get(T.get((i, j), {}).get(kind), '.') if not (kind == 'over' and T.get((i, j), {}).get('shape')) else name[T[i, j]['over']].lower()) for i in range(-reach, reach + 1)) for j in range(reach, -reach - 1, -1)]
    out.append('high / 64: '); out += [''.join('?' if T.get((i, j), {}).get('high') is None else L[min(51, T[i, j]['high'] // 64)] for i in range(-reach, reach + 1)) for j in range(reach, -reach - 1, -1)]; return '\n'.join(out)


def place(at, reach=26, without=('sound', 'icon', 'inviswall')):
    """A real place as a donor, the way armour begins on a real set's meshes: its ground and everything that stands on it. -> ({(dx, dy): tile}, the same one storey up, [(id, dx, dy, shape, turn, storey)]).
    What its artists knew (where an edge breaks, what stands beside what) comes with it; what is to be OURS must then be put in and the middle cleared. Say in the notes which place it was."""
    from . import scenery
    x, y, z = at; nm = game().names('obj'); T = {k: {a: v for a, v in t.items() if a != 'flags'} for k, t in real(x, y, z, reach).items()}
    U = {k: {a: v for a, v in t.items() if a in ('under', 'over', 'shape', 'turn')} for k, t in real(x, y, z + 1, reach).items()}; U = {k: t for k, t in U.items() if t}
    return T, U, [(i, dx, dy, sh, r, k) for k in (0, 1) for i, _, dx, dy, sh, r in scenery.standing_at(x, y, z + k, reach) if not any(w in (nm.get(i) or '') for w in without)]



def bank(T, water, step=104, slope=1.45, humps=14, seed=5):
    """Set the land a step above its water: the water stays level, the ground rises `step` units within `slope` tiles of it and is not flat behind (low humps), so the client's own light draws the
    bank and planks hang between two shores. T: {(x, y): tile} as `place` gives it, changed where it stands; water: id of the floor that is water. The one change that made a lair of ours pass
    (found 4 of 8 times before it, 1 of 8 after, in one trial): eleven flat ones had been faulted for "a hard-cut shore, no bank"."""
    import math, random
    N = random.Random(seed); wet = {(x + i, y + j) for (x, y), t in T.items() if t.get('over') == water for i in (0, 1) for j in (0, 1)}; r = max((max(abs(x), abs(y)) for x, y in T), default=9) / 3
    hump = [(N.uniform(-r, r), N.uniform(-r, r), N.uniform(3, 6), N.uniform(-14, 16)) for _ in range(humps)]
    for (x, y), t in T.items():
        d = min((math.hypot(x - a, y - b) for a, b in wet if abs(x - a) < 4 and abs(y - b) < 4), default=4)
        if d: t['high'] = t.get('high', 0) + int(step * min(1, d / slope) ** .8 + min(1, d / 3) * sum(h * math.exp(-((x - a) ** 2 + (y - b) ** 2) / q ** 2) for a, b, q, h in hump))
    return T


STONE = dict(grey=(9, (336, 335, 337)), falador=(136, (24023, 24024, 24022)), pale=(122, (24023, 24024, 24022)), varrock=(170, (7103, 7104, 7057)), sand=(25, (319, 320, 319)), brown=(118, (4340, 4341, 4339)))          # one plain paint each, and the worn earth that goes with it
GRASS = dict(green=((48, 49, 47), (4736, 4737, 4735)), dark=((92, 63), (6817, 6819, 6818)), light=((47, 49), (1258, 1259, 1257)), none=((61,), ()))


def yard(paved, stone='grey', grass='green', reach=(-14, 41), worn=.15, fringe=.25, tufted=.5, seed=1, high=lambda x, y: 0, keep=lambda x, y: True):
    """A paved yard or road as the game's own artists lay one: ONE plain paint without a texture, no second tone, no flags of ours; its edge cut along the tile; what makes it stone and old are pieces of worn earth lying on it, and what
    makes the green a meadow are tufts on every other tile (fifteen real ones counted, craft/room.md, "A paved yard"). -> (tile, rows): tile(x, y) for land.py, rows for the "pieces" of ensemble.json (`Lair.save(more=rows)`).
    paved(x, y): is this tile stone. worn, fringe, tufted: the share of tiles with earth inside, with earth along the edge, with a tuft on the grass. keep(x, y): may a piece lie here (not under your own things). high: the ground's height."""
    import math, random
    (paint, soil), (under, tufts) = STONE[stone], GRASS[grass]; a, b = reach; P = {(x, y) for x in range(a - 1, b + 1) for y in range(a - 1, b + 1) if paved(x, y)}; full = lambda x, y: (x, y) in P; N = random.Random(seed)
    soft = lambda x, y: math.sin(x * .31 + seed) + math.sin(y * .27 + x * .11) + .5 * math.sin(x * .13 - y * .41)          # underlays lie in patches of six to ten tiles; the client blends them into one another
    def tile(x, y):
        if not (a <= x < b and a <= y < b): return None
        t = dict(under=under[min(len(under) - 1, int((soft(x, y) + 2.5) / 5 * len(under)))], high=high(x, y)); near = random.Random(f'{seed} {x} {y}').random()
        if full(x, y): t.update(over=paint, shape=0, turn=0)
        elif (c := coast(lambda i, j: full(x + i, y + j), near)): t.update(over=paint, shape=c[0], turn=c[1])
        return t
    rows, heaps = [], [(N.uniform(a, b), N.uniform(a, b)) for _ in range((b - a) ** 2 // 40)]; close = lambda x, y: min(math.hypot(x - p, y - q) for p, q in heaps) < 2.4
    for x in range(a, b):
        for y in range(a, b):
            if not keep(x, y): continue
            edge = any(full(x + i, y + j) != full(x, y) for i, j in SIDE.values()); r = N.random(); use = None
            if full(x, y): use = soil if r < (fringe if edge else worn * (2.4 if close(x, y) else .3)) else None          # inside it lies in patches, not strewn evenly
            elif r < tufted: use = tufts
            if use: rows.append(dict(use=use[0] if N.random() < .6 else N.choice(use), at=[x, y], rot=N.randrange(4), shape=22))
    return tile, rows


# ================================================================ a place of ours in the game's own ground
SIDE = {'W': (-1, 0), 'N': (0, 1), 'E': (1, 0), 'S': (0, -1)}; CORNER = {'SW': (-1, -1), 'NW': (-1, 1), 'NE': (1, 1), 'SE': (1, -1)}
PAIR = {frozenset('WS'): 0, frozenset('WN'): 1, frozenset('NE'): 2, frozenset('ES'): 3}
KITS = dict(          # wall kits of the game whose pieces follow one rule: faces (one is taken at random for every straight tile, the first twice as often), and what lies on the rock behind: plain, along a wall, in an inner and an outer corner of it, odd
    rock01=dict(face=[42251, 42251, 50906, 50907], turn=42251, top=dict(plain=42260, side=42257, inner=42258, outer=42259, odd=42256)))


def coast(full, near):
    """How far a floor paint reaches into a tile that it does not fill, as the game's own shores do it (counted on 400 map squares). full(dx, dy): does the paint fill that neighbour. -> (shape, turn) or None"""
    s = frozenset(k for k, d in SIDE.items() if full(*d))
    if len(s) > 2 or s in (frozenset('WE'), frozenset('NS')): return 0, 0
    if len(s) == 2: return 1, PAIR[s]
    if len(s) == 1:
        k, = s; t = 'WNES'.index(k); a, b = [(('NW', 'SW'), ('NE', 'NW'), ('SE', 'NE'), ('SW', 'SE'))[t][i] for i in (0, 1)]; A, B = full(*CORNER[a]), full(*CORNER[b])
        return (6, t) if A == B or near < .35 else ((2, t) if near < .7 else (5, t)) if A else ((3, (t + 2) % 4) if near < .7 else (4, (t + 1) % 4))
    c = [k for k, d in CORNER.items() if full(*d)]
    if len(c) != 1: return None
    (x, y), sides = CORNER[c[0]], lambda a, b: sum(full(a + i, b + j) for i, j in SIDE.values()); return None if 2 in (sides(x, 0), sides(0, y)) else (7, ['SW', 'NW', 'NE', 'SE'].index(c[0]))          # beside a tile cut in half along its diagonal nothing is needed: a tooth would stand on the line


class Plan:
    """A place drawn tile by tile with letters, laid out as the game's artists lay theirs: ground paint, coasts cut along the tile, a stock wall kit round it, rock behind it.

        P = Plan(rock=lambda x, y: .., paint={'silt': dict(under=(96, 134))}, over={'deep': 200, 'shoal': 290})
        P.wet = [(5, f), (337, g, 'hard')]          f(x, y) is True where that floor fills the tile; later ones lie on the earlier. A tile holds ONE floor over ONE underlay: where a floor is cut along a tile the
                                                    underlay shows, never the floor it borders on. So laid stones are `hard` (whole tiles), and `under` there has their colour
        P.tile(x, y)                                for land.py;  P.walls() -> [(id, x, y, shape, turn)] for the pieces

    ragged: shores that zigzag a little inside the tile, as some of the game's do; even ones are safer ("a raw saw-toothed edge" was said of ours by eight judges of twelve).
    rock(x, y): is this tile rock. Tiles that no wall piece fits (one tile thick, a lone tooth) are taken away until all fit."""
    def __init__(self, rock, under, reach=(-16, 43), kit='rock01', high=lambda x, y: 0, seed=1, ragged=False):
        import random; self.ragged = ragged
        self.R, self.kit, self.high, self.under, self.wet, self.seed = random.Random(seed), KITS[kit], high, under, [], seed; a, b = reach; self.span = range(a, b); S = {(x, y) for x in self.span for y in self.span if rock(x, y)}; edge = lambda q: q[0] in (a, b - 1) or q[1] in (a, b - 1)
        while True:
            bad = {q for q in S if not edge(q) and self._face(S, q) == 'no'}
            if not bad: break
            S -= bad
        self.rock = S; self.wall = {q: f for q in S if not edge(q) and (f := self._face(S, q))}

    def _face(self, S, q):
        o = lambda d: (q[0] + d[0], q[1] + d[1]) not in S; s = frozenset(k for k, d in SIDE.items() if o(d)); c = [k for k, d in CORNER.items() if o(d)]
        if not s: return None if not c else (1, ['NW', 'NE', 'SE', 'SW'].index(c[0])) if len(c) == 1 else 'no'
        if len(s) == 1: return 0, 'WNES'.index(*s)
        return (9, (PAIR[s] - 1) % 4) if s in PAIR else 'no'

    def walls(self, keep=lambda x, y: True):
        out = []; top = self.kit['top']; T = self.rock - set(self.wall)
        for q, (sh, r) in sorted(self.wall.items()): out.append((self.R.choice(self.kit['face']) if sh == 0 else self.kit['turn'], *q, sh, r))
        for q in sorted(T):
            o = lambda d: (q[0] + d[0], q[1] + d[1]) in self.wall; s = frozenset(k for k, d in SIDE.items() if o(d)); c = [k for k, d in CORNER.items() if o(d)]
            k, r = (('plain', 1) if not c else ('inner', ['SW', 'NW', 'NE', 'SE'].index(c[0]))) if not s else ('side', 'WNES'.index(*s)) if len(s) == 1 else ('outer', PAIR[s]) if s in PAIR else ('odd', 1); out.append((top[k], *q, 10, r))
        return [w for w in out if keep(w[1], w[2])]

    def tile(self, x, y):
        import random
        if x not in self.span or y not in self.span: return None
        q = (x, y); R = random.Random(f'{self.seed} {x} {y}'); t = dict(high=self.high(x, y)); u = self.under(x, y); t['under'] = R.choice(u) if isinstance(u, (list, tuple)) else u
        if q in self.rock and q not in self.wall: return dict(high=t['high'], under=t['under'], over=36)          # black under the rock
        for paint, f, *hard in self.wet:          # 'hard': laid stones, whole tiles, no coast; 'inlay': only cut along the diagonal, so a sign stays sharp
            if f(x, y): t.update(over=paint, shape=0, turn=0)
            elif 'hard' not in hard and (c := coast(lambda a, b: f(x + a, y + b), R.random() if self.ragged else 0)) and ('inlay' not in hard or c[0] == 1): t.update(over=paint, shape=c[0], turn=c[1])
        return t
