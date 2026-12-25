"""A lair drawn in ONE space (units from the middle of the floor: x east, up, back north) and cut into pieces for the map by itself.

    from osrskit.lair import Lair, at
    L = Lair(21, ground)                       21 x 21 tiles of floor; ground(x, y): height in units of a point in tiles from the middle (the same as in land.py)
    p = L.piece(); p.part('wall'); p.plate(four corners, 12, STONE, joint=4) ...
    L.put(p, 'gate', 'The gate')               one piece, whole. rots=(0, 1, 2, 3): the same model turned about the middle of the floor
    L.scatter(p, 'wall', 'The wall', cell=3)   thousands of stones: cut into pieces of 3 x 3 tiles, every stone whole
    L.save('Name', actors=[..], ...)           ensemble.json;  the rest of its keys as they are

What it takes care of: a piece stands on the ground under the middle of its footprint (that height is taken out of the model); no two pieces start on one tile
(the client finds a piece by it and would swap their clips); a piece never covers more tiles than it must (five to a tile are kept)."""
import json, math, random
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
from .effects import Fx
from .scenery import Piece
from .colour import hsl, lighter, split

T = 128


def at(t, r, up=0):
    """A point at compass angle t (degrees, 0 north, 90 east), r tiles out."""
    a = math.radians(t); return r * T * math.sin(a), up, r * T * math.cos(a)


class Big(Piece):
    def plate(self, q, thick, col, joint=0., edge=3., out=None, side=None, tilt=0., rnd=None, chip=0.):
        """A stone lying on any plane: its four (or more) corners in order, drawn in by `joint` for the gap to its neighbours, `thick` out of the plane, the upper face
        drawn in by `edge` more (the lit strip). side: paint of the flanks. tilt: how unevenly it lies (units, with rnd). chip: share of stones that lost a corner.
        No underside: 10 faces for four corners."""
        P = np.array(q, float); c = P.mean(0); n = np.zeros(3)
        for a, b in zip(P, np.roll(P, -1, 0)): n += np.cross(a - c, b - c)
        n /= np.linalg.norm(n) or 1; o = np.array(out if out is not None else (0, 1, 0), float); n = n if n @ o >= 0 else -n; R = rnd or random
        if chip and R.random() < chip: k = R.randrange(len(P)); f = R.uniform(.25, .5); a, b, d = P[k - 1], P[k], P[(k + 1) % len(P)]; P = np.array([*P[:k], b + (a - b) * f, b + (d - b) * f, *P[k + 1:]])
        def inset(X, d):
            r = []
            for i in range(len(X)):
                a, b, e = X[i - 1], X[i], X[(i + 1) % len(X)]; u, v = b - a, e - b; u /= np.linalg.norm(u) or 1; v /= np.linalg.norm(v) or 1; s = max(.35, np.linalg.norm(np.cross(u, v))); r.append(b + (v - u) * d / s)
            return np.array(r)
        A = inset(P, joint); B = inset(A, edge) + n * thick
        if tilt: g = np.array([R.uniform(-1, 1), R.uniform(-1, 1), R.uniform(-1, 1)]); g -= n * (g @ n); w = (B - B.mean(0)) @ g; B = B + n * (w / (np.abs(w).max() or 1) * tilt)[:, None]
        self.apart = True; a, b = self.pts(A), self.pts(B); self.apart = False; k0 = len(self.F)
        for i in range(len(a)): j = (i + 1) % len(a); self.quad(a[i], a[j], b[j], b[i], side if side is not None else col)
        self.cap(b, col); self._look(k0, n, c - n * 40); return b

    def _look(self, k0, n, c):
        """Faces from k0 on are seen from outside: wound away from the point c, and left so."""
        P = self.P
        for i in range(k0, len(self.F)):
            f = self.F[i]; a, b, d = (np.array(P[j], float) for j in f); m = np.cross(b - a, d - a)
            if m @ ((a + b + d) / 3 - c) < 0: self.F[i] = (f[0], f[2], f[1])
        self.__dict__.setdefault('_up', set()).update(range(k0, len(self.F)))

    def pane(self, q, col, look=(0, 1, 0)):
        """An open face or fan of any corners in order, seen from the side `look` points to (default from above)."""
        self.apart = True; b = self.pts(q); self.apart = False; k0 = len(self.F); self.cap(b, col); P = np.array(q, float); self._look(k0, None, P.mean(0) - np.array(look, float) * 1e5)

    def band(self, A, B, col, look=(0, 1, 0), loop=True):
        """An open strip between two lines of points of the same count. col: a paint, or f(k)."""
        self.apart = True; a, b = self.pts(A), self.pts(B); self.apart = False; k0 = len(self.F); n = len(a)
        for k in range(n if loop else n - 1): j = (k + 1) % n; self.quad(a[k], a[j], b[j], b[k], col(k) if callable(col) else col, k % 2)
        self._look(k0, None, np.array([*A, *B], float).mean(0) - np.array(look, float) * 1e5); return a, b

    def skin(self, G, col, away=None, look=None, loop=False):
        """Rows of points as ONE smooth skin (shared points, so the light runs over it): hide, cave wall, flesh, water that heaves. col: a paint or f(row, k). Seen from outside of the
        point `away`, or from where look(middle of the face) says; else from above. `scatter` cannot cut it: put it whole, or cut it by faces with `only`."""
        self.apart = True; I = [self.pts(r) for r in G]; self.apart = False
        for i in range(len(I) - 1):
            n = len(I[i])
            for k in range(n if loop else n - 1):
                j = (k + 1) % n; k0 = len(self.F); self.quad(I[i][k], I[i][j], I[i + 1][j], I[i + 1][k], col(i, k) if callable(col) else col, (i + k) % 2); m = np.mean([G[i][k], G[i + 1][j]], 0)
                self._look(k0, None, m - np.array(look(m), float) * 1e5 if look else np.array(away, float) if away is not None else m - np.array((0, 1e5, 0))) 
        return I

    def stone(self, a, b, wa, ha, wb=None, hb=None, up=(0, 1, 0), cols=(0,), joint=2., edge=5., corner=.3, ends=True, rnd=None, rough=0.):
        """A hewn block from point a to point b: an eight-sided section wa x ha at a, wb x hb at b, both ends drawn in by `edge`, `joint` short of its neighbours.
        Rows of them make a stone finger, an arm, a column. up: where its back points. cols: back, upper corners, sides, under side (fewer are repeated).
        corner: how much of the section the cut corners take. rough: units each corner of the stone may stray (with rnd). 56 to 60 faces."""
        a, b, up = (np.array(q, float) for q in (a, b, up)); d = b - a; n = np.linalg.norm(d); d /= n; x = np.cross(up, d); x /= np.linalg.norm(x); y = np.cross(d, x); R = rnd or random
        wb, hb = wb if wb is not None else wa, hb if hb is not None else ha; c = 1 - corner; S = [(-c, 1), (c, 1), (1, c), (1, -c), (c, -1), (-c, -1), (-1, -c), (-1, c)]; stray = [np.array([R.uniform(-rough, rough) for _ in range(3)]) for _ in range(16)] if rough else [np.zeros(3)] * 16
        def ring(t, drawn, k): f = t / n; w, h = (wa + (wb - wa) * f) / 2 - drawn, (ha + (hb - ha) * f) / 2 - drawn; return [a + d * t + x * u * w + y * v * h + stray[k + i] for i, (u, v) in enumerate(S)]
        e = min(edge, n / 3); L = [ring(joint, edge, 0), ring(joint + e, 0, 0), ring(n - joint - e, 0, 8), ring(n - joint, edge, 8)]; C = list(cols) + [cols[-1]] * 4
        return self.solid(L, lambda q, k: (C[0], C[1], C[2], C[2], C[3], C[2], C[2], C[1])[k], bottom=C[2] if ends else False, top=C[2] if ends else False)

    def shells(self):
        """Lists of faces that hang together."""
        up = list(range(len(self.P)))
        def root(i):
            while up[i] != i: up[i] = up[up[i]]; i = up[i]
            return i
        for a, b, c in self.F: up[root(a)] = root(b); up[root(b)] = root(c)
        g = defaultdict(list); [g[root(f[0])].append(i) for i, f in enumerate(self.F)]; return list(g.values())

    def only(self, faces):
        """A copy with only these faces."""
        q = type(self)(); used = sorted({i for f in faces for i in self.F[f]}); new = {o: i for i, o in enumerate(used)}; q.P = [self.P[i] for i in used]; q.L = [self.L[i] for i in used]
        q.F = [tuple(new[i] for i in self.F[f]) for f in faces]
        for k in ('C', 'part_of', 'flat', 'alpha', 'pri'): setattr(q, k, [getattr(self, k)[f] for f in faces])
        u = getattr(self, '_up', set()); q._up = {i for i, f in enumerate(faces) if f in u}
        if hasattr(self, 'face'): q.face = [self.face[f] for f in faces]
        return q


class Flow(Fx, Big):
    """A piece that moves for ever, with parts that fade (Fx: glow, alpha) in the lair's own space. put(.., rig=Rig)."""


class Lair:
    def __init__(self, room, ground=None, out='pieces', light=(15, 15)):
        """room: tiles a side. TWO WAYS OF COUNTING: what you DRAW (`piece`, `at`) is in units from the MIDDLE of the room, 128 a tile; what you PLACE (`put(box=)`, `save(more=, actors=)`, ensemble.json) is in tiles from its SOUTH-WEST tile 0,0.
        ground(x, y) -> units: how high the land is at a point in TILES FROM THE MIDDLE (0, 0); without it flat. It is not the tile(x, y) of land.py, which counts from the south-west and goes in as `save(land='land.py')`."""
        self.room, self.mid, self.ground, self.out, self.light = room, room / 2, ground or (lambda x, y: 0), Path(out), light; self.used, self.rows, self.faces, self.moved = set(), [], Counter(), {}

    def piece(self):
        """An empty piece to draw stone, wood and ground on (a scenery.Piece that knows plate, stone, skin)."""
        return Big()
    def flow(self):
        """The same for what glows, fades and flows (an Fx besides)."""
        return Flow()

    def box(self, p):
        X = [q[0] / T + self.mid for q in p.P]; Y = [q[2] / T + self.mid for q in p.P]; e = 1e-3
        x0, y0 = math.floor(min(X) + e), math.floor(min(Y) + e); return x0, y0, max(1, math.ceil(max(X) - e) - x0), max(1, math.ceil(max(Y) - e) - y0)

    def turned(self, x, y, w, k, r):
        """Where a footprint lands when the lair is turned r quarters clockwise (seen from above)."""
        for _ in range(r): x, y, w, k = y, self.room - x - w, k, w
        return x, y, w, k

    def put(self, p, name, title=None, rots=(0,), rig=None, box=None, most=None, idle='idle', states=None, **spec):
        """Write one piece and its rows. most: at most so many tiles a side (the model may reach over its footprint). idle: the clip of the rig that plays for ever (None: it stands
        still until a state moves it). states: {'waking': 'waking'}: a state that plays another clip of the rig (give that clip loop_frames=1 and it stays in its last pose)."""
        x0, y0, w, k = box or self.box(p)
        if most:
            if w > most: x0, w = x0 + (w - most) // 2, most
            if k > most: y0, k = y0 + (k - most) // 2, most
        free = lambda q: not any(self.turned(*q, r)[:2] in self.used for r in rots); b = x0, y0, w, k
        if not free(b):
            for d in range(1, 9):                                                        # first smaller, then beside
                c = [(x0 + i, y0 + j, max(1, w - i), max(1, k - j)) for i in range(-d, d + 1) for j in range(-d, d + 1) if max(abs(i), abs(j)) == d]; c = [q for q in sorted(c, key=lambda q: abs(q[0] - x0) + abs(q[1] - y0) + (q[0] < x0) + (q[1] < y0)) if free(q)]
                if c: b = c[0]; break
        x0, y0, w, k = b; self.used.update(self.turned(*b, r)[:2] for r in rots); cx, cz = round((x0 + w / 2 - self.mid) * T), round((y0 + k / 2 - self.mid) * T)
        A, B = x0 + w // 2, y0 + k // 2; up = round(sum(8 * round(self.ground(i - self.mid, j - self.mid) / 8) for i in (A, x0 + (w + 1) // 2) for j in (B, y0 + (k + 1) // 2)) / 4)
        self.moved[name] = cx, up, cz; p.P = [(q[0] - cx, q[1] - up, q[2] - cz) for q in p.P]
        for j in rig.J.values() if rig else (): q = j['pivot']; j['pivot'] = (q[0] - cx, q[1] - up, q[2] - cz)
        f = self.out / name; f.mkdir(parents=True, exist_ok=True); m = p.done(rig) if rig else p.finish(quiet=True); m.save(str(f / 'model.bin')); self.faces[name] += len(m.F) * len(rots)
        d = dict(kind='object', name=title or name, size=[w, k], shape=10, ambient=self.light[0], contrast=self.light[1], models=['model.bin'], peers=[], solid=True); d.update(spec)
        if rig: rig.write(str(f / 'clips')); d['clips'] = {'idle': f'clips/{idle}'} if idle else {}
        if states: d['states'] = {k: {'clips': {'idle': f'clips/{c}'}} for k, c in states.items()}
        (f / 'asset.json').write_text(json.dumps(d)); self.rows += [{'use': f.as_posix(), 'at': list(self.turned(*b, r)[:2]), 'rot': r} for r in rots]; return len(m.F)

    def state(self, name, key, p):
        """Another form of a piece already put: the same place, another mesh (eyes open, a gate shut). A server swaps the object, the film calls it by its state."""
        f = self.out / name; d = json.loads((f / 'asset.json').read_text()); cx, up, cz = self.moved[name]; p.P = [(q[0] - cx, q[1] - up, q[2] - cz) for q in p.P]; p.finish(quiet=True).save(str(f / f'{key}.bin')); d.setdefault('states', {})[key] = {'models': [f'{key}.bin']}; (f / 'asset.json').write_text(json.dumps(d))

    def scatter(self, p, name, title=None, cell=3, most=2600, **spec):
        """Cut a mesh of many separate stones into pieces of about cell x cell tiles, every stone whole. A cell with more faces than `most` makes two or more pieces."""
        g = defaultdict(list); P = np.array(p.P, float)
        for s in p.shells(): c = P[[i for f in s for i in p.F[f]]].mean(0); g[math.floor((c[0] / T + self.mid) / cell), math.floor((c[2] / T + self.mid) / cell)].append(s)
        n = 0
        for (i, j), S in sorted(g.items()):
            part, k = [], 0
            for s in S + [None]:
                if part and (s is None or len(part) + len(s) > most): x, y = i * cell + cell // 2, j * cell + cell // 2; self.put(p.only(part), f'{name}-{i}_{j}' + (f'-{k}' if k else ''), title, box=(x, y, 1, 1), **spec); part, k, n = [], k + 1, n + 1
                part = part + (s or [])
        return n

    def save(self, name, **d):
        """ensemble.json: the pieces, and whatever else is given (actors, players, effects, look_at, land)."""
        d = dict({'name': name, 'room': [self.room, self.room], 'land': 'land.py', 'pieces': self.rows + d.pop('more', [])}, **d); Path('ensemble.json').write_text(json.dumps(d, indent=0)); print(f'{len(self.rows)} pieces placed, {len(self.faces)} models, {sum(self.faces.values())} faces'); return d


# ================================================================ our rings beside the real ones
BANDS = [('middle', 4, 99), ('in 3-4', 2, 4), ('last two', 0, 2), ('out 1', -1.5, 0), ('out 2-3', -3.5, -1.5), ('out 4-6', -6.5, -3.5), ('out 7-9', -9.5, -6.5)]
REAL = {'light': (61, 62, 57, 42, 35, 27, 20), 'spread': (24, 16, 22, 57, 56, 45, 33), 'faces': (10, 10, 22, 104, 93, 41, 29)}          # middle of 22 boss rooms, measured the same way
SPAN = {'light': ((37, 92), (37, 92), (38, 90), (34, 60), (28, 60), (15, 48), (10, 35)), 'spread': ((15, 36), (11, 24), (16, 38), (43, 75), (33, 92), (32, 65), (20, 66)), 'faces': ((4, 40), (0, 37), (10, 57), (43, 296), (37, 140), (29, 63), (23, 53))}       # their middle half


def rings(folder, out=None, floor=None):
    """Light, spread of light and faces a tile, ring by ring outward from the edge of the fighting floor, beside 22 real rooms. The floor is every tile within
    `floor` tiles of the middle (ensemble.json "floor_tiles", or half the room). A description, not a grade."""
    from . import scenery as S
    from .asset import Asset
    R = S.Room(folder); d = R.d; d['actors'], d['players'], d['effects'] = [], [], []; r0 = floor or d.get('floor_tiles') or d['room'][0] / 2; mid = d['room'][0] / 2; s = R.scene(); h = 3600.; px = 512 * T / h
    s.shots.append(('top', [1], [f'cam={R.x + mid},{R.y + mid},0,1,{h},0', 'focal=512', 'size=900,900'])); im = S.run(s)['top'][1]; L_ = np.asarray(im, float) @ [.299, .587, .114]; F = Counter(); memo = {}
    for p in d['pieces']:
        if isinstance(p['use'], int): continue
        if p['use'] not in memo: a = Asset(R.dir / p['use']); m = a.body(); memo[p['use']] = (m.V[m.F].mean(1), a.d['size'])
        c, z = memo[p['use']]; k = p.get('rot', 0); w, e = z if k % 2 == 0 else z[::-1]
        X, Y = c[:, 0], c[:, 2]
        for _ in range(k): X, Y = Y, -X
        for q in zip(np.floor(X / T + p['at'][0] + w / 2).astype(int), np.floor(Y / T + p['at'][1] + e / 2).astype(int)): F[q] += 1
    rows = defaultdict(list)
    for n, lo, hi in BANDS:
        t = [(x, y) for x in range(-12, d['room'][0] + 12) for y in range(-12, d['room'][1] + 12) if lo < r0 - math.hypot(x + .5 - mid, y + .5 - mid) <= hi]; v = []
        for x, y in t:
            a, b = int(450 - (y + .5 - mid) * px), int(450 + (x + .5 - mid) * px)
            if 8 < a < 892 and 8 < b < 892: v.append(L_[a - 8:a + 8, b - 8:b + 8].ravel())
        v = np.concatenate(v); rows['light'].append(float(np.median(v))); rows['spread'].append(float(np.percentile(v, 90) - np.percentile(v, 10))); rows['faces'].append(sum(F[q] for q in t) / len(t))
    print(' ' * 16 + ''.join(b[0].rjust(12) for b in BANDS))
    for k, v in rows.items():
        print(k.ljust(8) + 'ours'.ljust(8) + ''.join((f'{x:.0f}' + ('' if lo <= x <= hi else ' <' if x < lo else ' >')).rjust(12) for x, (lo, hi) in zip(v, SPAN[k]))); print(' ' * 8 + 'real'.ljust(8) + ''.join(str(x).rjust(12) for x in REAL[k]))
    print(f'faces in all: {sum(F.values())} (22 real rooms: 44,000 to 385,000 in 53 x 53 tiles, middle 92,000).  < > : outside the middle half of the real ones')
    if out: im.save(out); print('picture:', out)
    return dict(rows)


def when(room):
    """What the room does in a fight: "when" in ensemble.json, read once for the film (`Room.turns`), the export (`mapout`) and through it the server.

        "when": {"special": [[0, "pieces/lamps*", "low"], [30, "pieces/eyes", "open"], [210, "pieces/lamps*", null]],
                 "death":   [[120, "pieces/eyes", "shut"], [250, "pieces/print", null, "mark"]]}

    [cycle, piece, state]: cycle counted from the first clip of that moment (50 a second, 30 a server tick); a * at the end of a name takes several pieces; null is the piece as it stands in the room.
    A fourth word "mark": the piece is laid with its middle where the blow fell (it may be one of "spawn", which stand nowhere at first), over whatever was laid there before.
    -> {moment: [dict(cycle, use, state, at, rot, shape, mark)]} in order of time. Refuses what would go wrong without a word: a piece or state that is not there, a piece that shares its tile
    (a client that swaps one hides both), a moment that says two things of one piece at one cycle."""
    from collections import Counter
    from .asset import Asset
    from .scenery import Room
    R = room if hasattr(room, 'd') else Room(room); d = R.d; stand = [p for p in d['pieces'] if not isinstance(p['use'], int)]; more = d.get('spawn', []); out = {}
    form = lambda p: p.get('shape', 10 if isinstance(p['use'], int) else Asset(R.dir / p['use']).d.get('shape', 10)); spots = Counter((*p['at'], form(p)) for p in d['pieces'] if not p.get('plane'))
    for moment, L in d.get('when', {}).items():
        rows, said = [], set()
        for cycle, use, state, *where in L:
            mark = where == ['mark']
            if where and not mark: raise ValueError(f'when {moment}: {where[0]!r} is not a place; only "mark" is')
            hit = [p for p in (more + stand if mark else stand) if p['use'] == use or use.endswith('*') and p['use'].startswith(use[:-1])]
            if not hit: raise ValueError(f'when {moment}: no piece {use} in the room')
            for p in hit[:1] if mark else hit:
                a = Asset(R.dir / p['use']); k = 'mark' if mark else (p['use'], *p['at']), cycle
                if state is not None and state not in a.d.get('states', {}): raise ValueError(f"when {moment}: {p['use']} has no state {state}, only {sorted(a.d.get('states', {}))}")
                if not mark and spots[(*p['at'], form(p))] > 1: raise ValueError(f"when {moment}: {p['use']} shares its tile {p['at']} with another piece; swapping one hides both")
                if k in said: raise ValueError(f"when {moment}: two things at cycle {cycle} for {k[0]}")
                said.add(k); rows.append(dict(cycle=cycle, use=p['use'], state=state, at=None if mark else list(p['at']), rot=p.get('rot', 0), shape=form(p), mark=mark))
        out[moment] = sorted(rows, key=lambda r: r['cycle'])
    return out


def inside(stands, ground, size, radius):
    """"Get in to him": everything FARTHER from his middle than `radius` tiles is struck (fight.json {"beyond": radius}). {place he stands on: the most steps anybody needs from any tile of the floor to the safe ground, never through him; 99: cannot}.
    Two steps a tick running, and the sign to the blow less two ticks to notice it: at 7 ticks no more than 10. stands, ground, size as in `fair`."""
    from collections import deque
    ground = {tuple(q) for q in ground}; out = {}
    for P in map(tuple, stands):
        cx, cy = P[0] + size / 2, P[1] + size / 2; body = {(P[0] + a, P[1] + b) for a in range(size) for b in range(size)}; free = ground - body
        seen = {q: 0 for q in free if math.hypot(q[0] + .5 - cx, q[1] + .5 - cy) <= radius}; Q = deque(seen)
        while Q:
            q = Q.popleft()
            for a in (-1, 0, 1):
                for b in (-1, 0, 1):
                    n = q[0] + a, q[1] + b
                    if n in free and n not in seen and (n[0], q[1]) in free and (q[0], n[1]) in free: seen[n] = seen[q] + 1; Q.append(n)
        out[P] = 99 if len(seen) < len(free) else max(seen.values(), default=0)
    return out


def fair(stands, ground, size, mark, ahead):
    """Can the blow always be left? {place he stands on: the most steps anybody needs from inside his mark to open ground outside it, never through him; 99 where somebody cannot}.
    stands: the south-west tiles he may stand on; ground: the tiles a player may walk; size: his; mark: the outline of what is struck, [(x, y)] in tiles round its middle, counter-clockwise,
    drawn for a target to the south; ahead: how far before his middle it lies. A middling player reacts in 0.8 to 1.3 seconds and has one or two steps: let him stand only where 1 comes out."""
    from collections import deque
    ground = {tuple(q) for q in ground}; W = ((0, -1), (-1, 0), (0, 1), (1, 0)); k = size // 2; out = {}
    edge = [(a, b, e - a, h - b) for (a, b), (e, h) in zip(mark, mark[1:] + mark[:1])]; turn = lambda x, y, w: ((x, y), (-y, x), (-x, -y), (y, -x))[w]
    for P in map(tuple, stands):
        cx, cy = P[0] + k, P[1] + k; body = {(P[0] + a, P[1] + b) for a in range(size) for b in range(size)}; worst = 0
        def struck(q, w): x, y = turn(q[0] - cx - ahead * W[w][0], q[1] - cy - ahead * W[w][1], w); return all(u * (y - b) - v * (x - a) >= 0 for a, b, u, v in edge)
        for T in ground:
            dx, dy = T[0] - cx, T[1] - cy; w = (1 if dx < 0 else 3) if abs(dx) > abs(dy) else (0 if dy < 0 else 2)
            if T in body or max(abs(dx), abs(dy)) > 9 or not struck(T, w): continue
            seen = {T: 0}; Q = deque([T]); need = 99
            while Q:
                q = Q.popleft()
                if not struck(q, w): need = seen[q]; break
                for a in (-1, 0, 1):
                    for b in (-1, 0, 1):
                        n = q[0] + a, q[1] + b
                        if n in ground and n not in seen and n not in body and (n[0], q[1]) in ground and (q[0], n[1]) in ground: seen[n] = seen[q] + 1; Q.append(n)
            worst = max(worst, need)
        out[P] = worst
    return out
