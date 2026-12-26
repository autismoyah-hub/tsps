"""Scenery: furniture, machines, walls, floors, and rooms made of them. Craft: craft/object.md, craft/room.md.

  look FOLDER [--versus FOLDER] [--peers ID,ID|none] [--views a,b] [--key N]   ours over its peers: every side x3; and at play size with a player, on a light and a dark floor
  film FOLDER [CLIP] [PEER] [--view play]                  an animated piece beside a real animated one, on one clock: strip and film
  check FOLDER                                             attachment, footprint, holes, moving parts, brightness on both floors, against the peers
  ensemble FILE [--views behind,high] [--big diagonal] [--film | --length CYCLES] [--near X,Y [--dist 650]]             a room or a corner of a map from ensemble.json, in the four play views, beside a real one, with its numbers
           --near: only a tile of the room (its own numbers), from four sides close by -> room-near.png
           --beside: a lair of ours over five real boss rooms, our boss and a player in all of them, same cameras -> beside.png
           --stand: a player at eight points of the edge, looking in and out, camera where the game has it -> edge.png;  --big none: no large picture
  placing FOLDER|X,Y,PLANE[,WIDE,HIGH]                    how things are laid: how many, touching, heaped, turned, how bare, beside 200 real pieces and real cities; what lies past nine real ones in ten is marked; --room: only what stands inside the walls of a X,Y or PLACE.json
  like WORD,WORD [OUTFOLDER] [--room] [--size 24] [--n 2]      two real places since 2020 where such things stand, drawn from six sides without roofs
  rings FOLDER [--out top.png]                             a lair from above, ring by ring outward: light, contrast and faces a tile, beside 22 real boss rooms
  grounds [OUT.png] [RRGGBB]                               the game's ground paints as the client lays them, with numbers and colours ("under" in land.py); RRGGBB: the ten nearest to a colour
  floors [OUT.png]                                         every floor texture of the game with an overlay id that draws it ("over" in land.py, "overlay" in ensemble.json)
  where WORDS|ID[,WORDS|ID ...] [--n 12]                   where on the real map such objects stand; with several, first the places that have most of them together
  walls [WORD]                                             walls and fences by the game's own names for them, those that stand oftenest first: walls fence, walls brick. They have no name a player sees; then `study ID --obj`
  real X,Y,PLANE [OUT.png] [--near] [--dist 650]           a real place in the four play views, with the ids of what stands there. --near: from four sides close by

asset.json (object): {"kind": "object", "name", "size": [2, 1], "shape": 10, "rotation": 0, "ambient": 10, "contrast": 10, "models": ["a.bin"], "peers": [ids],
  "clips": {"idle": "clips/idle"},                        plays for ever in the world
  "states": {"open": {"models": ["open.bin"]}}}           other forms of the same piece: any keys that differ
Shapes: 10 standing (rotation 0 faces south, 1 west, 2 north, 3 east); 0 wall, 2 wall corner (rotation 0 west edge, 1 north, 2 east, 3 south);
4 on a wall that stands on the NEXT tile, 5 on a wall of its OWN tile (inside a room: the wall's `decor`, 16, pushes it out); 22 on the floor.
The game looks up 4 for everything on a wall: a definition for a server says 4, the map says 5. The kit does that for you."""
import json, math
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree
from . import config, home, stage, check as C
from .asset import Asset, defined, game, read_clip
from .codec import animlib as A
from .model import Model
from .overlay import Overlay
from .sculpt import Skin

PLAY = {'behind': (0, 256), 'high': (0, 383), 'diagonal': (256, 256), 'side': (512, 256)}        # where the player's camera really is
LIGHT, DARK = 'b09a70', '3a3a40'
WIDE = {'wide': (0, 256, 2900), 'wide-diagonal': (256, 230, 2900)}                    # zoomed out: the whole of a lair
PLAYER = 190


# ================================================================ what things are made of
class Piece(Skin):
    """Furniture and architecture in the axes of Skin: x across, up from the floor, back (minus is the front, which faces the player).
    Each call makes ONE closed solid with its own vertices (two solids that touch do not melt into each other). Inside a solid the corners
    are shared, so it is smoothly shaded; a `chamfer` strip of 2 or more is what draws a crisp edge.

        p = Piece(); p.part('top'); p.board((0, 88, 0), (180, 8, 70), OAK, chamfer=2); p.beam((-80, 0, 20), (-70, 88, 16), 12, 12, OAK2)"""
    apart = False

    def v(self, x, up, back, label=None, new=None):
        return super().v(x, up, back, label, self.apart if new is None else new)

    def solid(self, loops, col, bottom=True, top=True, turn=0):
        """Rings of points (all the same count, bottom to top) joined into a closed solid. col: one colour, a list with one per band, or
        f(band, side). bottom, top: True, False (left open) or a colour."""
        self.apart = True; R = [self.pts(l) for l in loops]; self.apart = False
        pick = lambda b, k: col(b, k) if callable(col) else col[min(b, len(col) - 1)] if isinstance(col, (list, tuple)) else col
        for b, (x, y) in enumerate(zip(R, R[1:])): self.between(x, y, lambda k, b=b: pick(b, k), both=False, turn=turn)
        if bottom is not False: self.cap(R[0], pick(0, 0) if bottom is True else bottom)
        if top is not False: self.cap(R[-1], pick(len(R) - 2, 0) if top is True else top)
        return R

    def board(self, at, size, col, chamfer=0, top=None, turn=0., taper=1., lean=(0, 0), low=0):
        """A box standing on `at` (the middle of its underside). size (across, up, back). chamfer: strip round the upper edge; low: round the lower
        edge. top: colour of the upper face. turn: degrees about the upright. taper: the upper face's size against the lower. lean (x, back)."""
        x, u, b = at; w, h, d = (s / 2 for s in size); h = size[1]; t = math.radians(turn); c, s = math.cos(t), math.sin(t)
        def ring(y, k, inset=0):
            f = 1 + (taper - 1) * y / h; W, D = w * f - inset, d * f - inset; dx, dz = lean[0] * y / h, lean[1] * y / h
            return [(x + dx + px * c - pz * s, u + y, b + dz + px * s + pz * c) for px, pz in ((-W, -D), (W, -D), (W, D), (-W, D))]
        L = ([ring(0, 0, low), ring(low, 0)] if low else [ring(0, 0)]) + ([ring(h - chamfer, 1), ring(h, 1, chamfer)] if chamfer else [ring(h, 1)])
        return self.solid(L, col, top=top if top is not None else True)

    def beam(self, a, b, w, h, col, chamfer=0, taper=1., ends=None, up=None, roll=0., mid=None, level=False):
        """A squared timber from a to b, w across and h high (for an upright one: w along x, h along back). chamfer cuts its four long edges.
        taper: size at b against a. ends: colour of the cut ends. mid: (share along, size factor) rings between, for a waist or a sag.
        level: saw the lower end a off level, so a splayed leg stands flat on the floor."""
        a, b = np.array(a, float), np.array(b, float); z = b - a; z /= np.linalg.norm(z)
        g = np.array(up if up is not None else ((0, 1, 0) if abs(z[1]) < .8 else (0, 0, -1)), float); x = np.cross(g, z); x /= np.linalg.norm(x); y = np.cross(z, x)
        r = math.radians(roll); x, y = x * math.cos(r) + y * math.sin(r), y * math.cos(r) - x * math.sin(r)
        def ring(t, f, dy=0):
            W, H = w * f / 2, h * f / 2; k = min(chamfer, W - .5, H - .5); o = a + (b - a) * t
            q = [(-W, -H + k), (-W + k, -H), (W - k, -H), (W, -H + k), (W, H - k), (W - k, H), (-W + k, H), (-W, H - k)] if chamfer else [(-W, -H), (W, -H), (W, H), (-W, H)]
            return [tuple(o + x * p + y * (s + dy)) for p, s in q]
        foot = [tuple(np.array(q) + z * (a[1] - q[1]) / z[1]) for q in ring(0, 1)] if level else ring(0, 1)
        L = [foot] + [ring(t, f, *r) for t, f, *r in mid or ()] + [ring(1, taper)]
        return self.solid(L, col, bottom=True if ends is None else ends, top=True if ends is None else ends)

    def turned(self, at, rows, col, n=8, axis='up', turn=None, close=(True, True)):
        """Lathe work: rows (distance along the axis, radius) from the foot. col as in solid. A pot is a profile that goes up outside and down inside."""
        w = np.array({'up': (0, 1, 0), 'back': (0, 0, 1), 'x': (1, 0, 0)}.get(axis, axis) if isinstance(axis, str) else axis, float); w /= np.linalg.norm(w)
        u = np.array([1., 0, 0]) if abs(w[0]) < .9 else np.array([0, 0, 1.]); u -= w * (u @ w); u /= np.linalg.norm(u); q = np.cross(w, u); t0 = math.pi / n if turn is None else math.radians(turn)
        L = [[tuple(np.array(at, float) + w * s + r * (u * math.cos(t0 + math.tau * k / n) + q * math.sin(t0 + math.tau * k / n))) for k in range(n)] for s, r in rows]
        return self.solid(L, col, bottom=close[0], top=close[1])

    def panelled(self, at, size, frame, panel, stile=8, rail=8, sink=3, sides=(0, 1, 2, 3), top=None, chamfer=2, reveal=None, split=None):
        """A cabinet body whose sides (0 front, 1 +x, 2 back, 3 -x) carry a sunk panel in a frame, all one welded solid.
        reveal: colour of the panel's inner edge. split {side: n}: n panels side by side."""
        x, u, b = at; W, H, D = size[0] / 2, size[1], size[2] / 2; self.apart = True
        q = [(-W, -D), (W, -D), (W, D), (-W, D)]; lo = self.pts([(x + p, u, b + s) for p, s in q]); hi = self.pts([(x + p, u + H - chamfer, b + s) for p, s in q])
        tp = self.pts([(x + p - math.copysign(chamfer, p), u + H, b + s - math.copysign(chamfer, s)) for p, s in q]) if chamfer else hi
        self.cap(lo, frame); self.cap(tp, top if top is not None else frame)
        for k in range(4):
            j = (k + 1) % 4
            if chamfer: self.quad(hi[k], hi[j], tp[j], tp[k], top if top is not None else frame)
            if k not in sides: self.quad(lo[k], lo[j], hi[j], hi[k], frame); continue
            P = np.array(self.P, float); o, e, h0 = P[lo[k]], P[lo[j]], H - chamfer; run = np.linalg.norm(e - o); d = (e - o) / run; inn = np.array([-d[2], 0, d[0]])
            n = (split or {}).get(k, 1); wide = (run - stile * (n + 1)) / n; at_ = lambda s, y, i=0: self.v(*(o + d * s + inn * i + np.array([0, y, 0])))
            left, right = (lo[k], hi[k]), (lo[j], hi[j]); cols = []
            for m in range(n):
                s0 = stile + m * (wide + stile); f = [at_(s0, rail), at_(s0 + wide, rail), at_(s0 + wide, h0 - rail), at_(s0, h0 - rail)]
                g = [at_(s0 + 1, rail + 1, sink), at_(s0 + wide - 1, rail + 1, sink), at_(s0 + wide - 1, h0 - rail - 1, sink), at_(s0 + 1, h0 - rail - 1, sink)]
                for i in range(4): self.quad(f[i], f[(i + 1) % 4], g[(i + 1) % 4], g[i], reveal if reveal is not None else frame)
                self.quad(*g, panel); cols.append(f)
            self.quad(left[0], cols[0][0], cols[0][3], left[1], frame); self.quad(cols[-1][1], right[0], right[1], cols[-1][2], frame)
            for f, g in zip(cols, cols[1:]): self.quad(f[1], g[0], g[3], f[2], frame)
            for edge, a, z in ((0, 0, 1), (1, 3, 2)):                                    # the rails: a fan from the corners over the panel edges
                I = [v for f in cols for v in (f[a], f[z])]; l, r = left[edge], right[edge]
                for i in range(n): self.tri(l, I[i], I[i + 1], frame)
                self.tri(l, I[n], r, frame)
                for i in range(n, 2 * n - 1): self.tri(r, I[i], I[i + 1], frame)
        self.apart = False

    def cloth(self, rows, col, thick=2, edge=None):
        """A sheet with two sides. rows: lists of points (x, up, back), same count, e.g. from the rail down. col: one colour or f(row, column).
        Give it folds of 6 or more; the hem and the sides take `edge`."""
        G = np.array(rows, float); n, m = G.shape[:2]; du = np.gradient(G, axis=0); dv = np.gradient(G, axis=1); N = np.cross(du, dv); N /= np.maximum(1e-6, np.linalg.norm(N, axis=2))[..., None]
        self.apart = True; F, B = ([[self.v(*p) for p in r] for r in G + s * N * thick / 2] for s in (1, -1)); self.apart = False
        c = col if callable(col) else lambda i, j: col
        for i in range(n - 1):
            for j in range(m - 1):
                self.quad(F[i][j], F[i][j + 1], F[i + 1][j + 1], F[i + 1][j], c(i, j), (i + j) % 2); self.quad(B[i][j], B[i + 1][j], B[i + 1][j + 1], B[i][j + 1], c(i, j), (i + j) % 2)
        rim = [(i, 0) for i in range(n)] + [(n - 1, j) for j in range(1, m)] + [(i, m - 1) for i in range(n - 2, -1, -1)] + [(0, j) for j in range(m - 2, 0, -1)]
        for (i, j), (k, l) in zip(rim, rim[1:] + rim[:1]): self.quad(F[i][j], F[k][l], B[k][l], B[i][j], edge if edge is not None else c(min(i, n - 2), min(j, m - 2)))

    def rope(self, path, r, col, n=4):
        """A cord or an iron through a list of points, n-sided, closed at both ends."""
        P = [np.array(p, float) for p in path]; L = []; side = None
        for i, p in enumerate(P):
            t = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]; t /= np.linalg.norm(t)
            if side is None: side = np.cross(t, (0, 1, 0) if abs(t[1]) < .9 else (1, 0, 0))
            side = side - t * (side @ t); side /= np.linalg.norm(side); q = np.cross(t, side); L.append([tuple(p + r * (side * math.cos(math.tau * k / n + math.pi / n) + q * math.sin(math.tau * k / n + math.pi / n))) for k in range(n)])
        return self.solid(L, col)

    # ---- mounted pieces
    def wall(self, col, high=238, thick=16, courses=(), cap=None, relief=3):
        """A wall run for one tile, shape 0 (rotation 0 = the west edge; the same model serves the corner, shape 2). It ends flush at both sides.
        courses: [(from, to, colour, proud 0 or 1)] from the floor: bands that stand `relief` out of the wall on both faces, over the whole tile."""
        x0, x1 = -64, -64 + thick; y = 0
        for lo, hi, c, proud in list(courses) or [(0, high, col, 0)]:
            r = relief if proud else 0; self.board(((x0 + x1) / 2, lo, 0), (thick + 2 * r, hi - lo, 128), c, chamfer=2 if proud else 0)
        if cap is not None: self.board(((x0 + x1) / 2, high, 0), (thick + 2 * relief, 8, 128), cap, chamfer=2)


    def part(self, name, label=None, flat=False, priority=0):
        return super().part(name, label, flat, priority + getattr(self, '_base', 0))

    def coursed(self, low, high, rows, across, paints, joint, gap=2, proud=2, thick=16, seed=1, uneven=.18, mix=0., only=None, skip=()):
        """Masonry or boards on both faces of a wall tile, made as the game makes them (its walls are hardly ever textured): a dark core, and on it plates that
        stand `proud` out with `gap` between, so the core shows as the joint. rows: how many courses, or their heights. across: blocks in a tile (2 for big stone, 3 for
        brick, 1 for boards with a butt joint now and then). Every second course is shifted half a block and runs on into the next tile. paints: from the floor
        up, spread over the courses: the game gives a whole COURSE one paint (grey-green and damp at the foot, warm or dark at the top; or all one), never each block its
        own, which looks like a chessboard. mix: the share of blocks that take the paint of the next course; for boards .3. joint: 6 to 12 darker. 200 to 300 faces a tile is what
        newer real walls have. The core gets face priority 0 and all else 1 or more, as in the real ones, and is cut in
        small faces: seen from very near and at a slant the game paints a huge face over small ones 2 units in front of it (its own walls do it too)."""
        import random
        R = random.Random(seed); H = [(high - low) / rows * (1 + R.uniform(-uneven, uneven)) for _ in range(rows)] if isinstance(rows, int) else list(rows); k = (high - low) / sum(H); y = low
        self.pri = [q + 1 for q in self.pri]; self._base = getattr(self, '_base', 0) + 1; self._pri = 0; step = np.cumsum([low, *(h * k for h in H)]); ends = [[self.v(x, u, z, new=True) for u in step for x in (-64 + thick, -64)] for z in (-64, 0, 64)]
        for e, f in zip(ends, ends[1:]):
            for j in range(len(H)): self.quad(e[2 * j], f[2 * j], f[2 * j + 2], e[2 * j + 2], joint, j % 2); self.quad(e[2 * j + 1], e[2 * j + 3], f[2 * j + 3], f[2 * j + 1], joint, j % 2)
            self.quad(e[-2], e[-1], f[-1], f[-2], joint); self.quad(e[0], f[0], f[1], e[1], joint)
        for e in (ends[0], ends[-1]): [self.quad(e[2 * j], e[2 * j + 1], e[2 * j + 3], e[2 * j + 2], joint) for j in range(len(H))]
        self._pri = self._base
        for r, h in enumerate(H):
            h *= k; w = 128 / across; shift = (w / 2 if r % 2 else 0) + R.uniform(-.12, .12) * w; cut = sorted(((i * w + shift + R.uniform(-uneven, uneven) * w * .6) % 128) - 64 for i in range(across)); span = list(zip(cut, cut[1:])) + [(cut[-1], 64), (-64, cut[0])]; at = r * (len(paints) - 1) / max(1, len(H) - 1); own = paints[round(at)]; by = paints[(round(at) + (1 if r % 2 else -1)) % len(paints)]
            q = [by if R.random() < mix else own for _ in range(across)]; q.append(q[-1])                                                                       # the last block runs over the edge of the tile: both ends in one paint
            for (a, b), c in zip(span, q):
                a, b = (a + gap / 2 if a > -64 else a), (b - gap / 2 if b < 64 else b); u, v = y + (gap / 2 if r else 0), y + h - (gap / 2 if r < len(H) - 1 else 0)
                if b - a < 3 or any(u < s1 and v > s0 and a < s3 and b > s2 for s0, s1, s2, s3 in skip): continue
                for x0, x1 in [t for n, t in (('in', (-64 + thick, -64 + thick + proud)), ('out', (-64, -64 - proud))) if only in (None, n)]:
                    f = [self.v(x1, *t, new=True) for t in ((u, a), (u, b), (v, b), (v, a))]; o = [self.v(x0, *t, new=True) for t in ((u, a), (u, b), (v, b), (v, a))]; self.quad(*f, c, R.randrange(2)); [self.quad(o[j], o[(j + 1) % 4], f[(j + 1) % 4], f[j], c) for j in range(4) if not (j == 1 and b == 64 or j == 3 and a == -64)]
            y += h


FURNITURE_LIGHT = dict(ambient=10, contrast=10)       # what the newest real furniture stores


# ================================================================ our own ground
@lru_cache(maxsize=1)
def free_region():
    have = set(A.Cache(game().root).reference(5)['groups'])
    return next((x, y) for x in range(66, 95) for y in range(30, 95) if all(((x + i) << 8 | (y + j)) not in have for i in (-1, 0, 1) for j in (-1, 0, 1)))


class Ground:
    """A flat map square of our own, drawn by the client like any other. Half light, half dark: stations for single pieces. Or a plan for a room."""
    ROWS = (11, 21, 31, 41, 51); LIT, UNLIT = (10, 21), (42, 53)

    def __init__(self, o, base=None):
        self.o, (rx, ry) = o, free_region(); self.region, self.x, self.y = rx << 8 | ry, rx * 64, ry * 64; self.rows = []
        l, d = o.underlay(base or LIGHT), o.underlay(base or DARK)
        self.tiles = {(0, x, y): {'underlay': l if x < 32 else d, 'height': 0} for x in range(64) for y in range(64)}

    def station(self, k, dark=False):
        """The k-th of ten places on one floor."""
        return (self.UNLIT if dark else self.LIT)[k // 5], self.ROWS[k % 5]

    def put(self, lid, at, size=(1, 1), rot=0, shape=10):
        """at: the tile the middle of the piece stands on."""
        w, d = size if rot % 2 == 0 else size[::-1]; self.rows.append((lid, 0, at[0] - w // 2, at[1] - d // 2, shape, rot))

    def scene(self, at=(32, 32)):
        self.o.square(self.region, self.tiles, self.rows); s = stage.Scene(self.o.build(), (self.x + 32, self.y + 32, 0)); s.home = s.at; s.ground = self; return s

    def vanish(self, s, cycle):
        """Take every piece away at this cycle (its ground shadow stays): the picture after it is the exact background of the one before."""
        for lid, _, x, y, sh, r in self.rows: s.add(f'loc {lid} {self.x + x} {self.y + y} {sh} {r} 99999999 {cycle}')

    def aim(self, s, at): s.at = (self.x + at[0], self.y + at[1], 0)


@lru_cache(maxsize=1)
def _plain_overlays():
    out = {}
    for i, b in game().c.files(2, 4).items():
        if b[0] == 1 and b[4:5] == b'\0' and b[1:4] != b'\xff\0\xff': out[i] = tuple(b[1:4])
    return out


def overlay_like(rgb):
    """The game's own plain floor (sharp at its edges, unlike an underlay) nearest to a colour 'rrggbb'. -> its id"""
    c = np.array(list(bytes.fromhex(rgb)), float); D = _plain_overlays(); return min(D, key=lambda i: float((((np.array(D[i]) - c) * (.6, 1, .5)) ** 2).sum()))


class Upper(int):
    """An object's id that stands one floor up ("plane": 1 of a piece): the game's cliffs are two storeys high, the second one on plane 1, 240 above the first."""
    plane = 1


class Land:
    """Ground with a shape, up to 52 tiles round a room: hills, pits, water, distance. tile(x, y) in room tiles -> None or
    {'rgb': 'rrggbb' (blended over ten tiles) or 'under': id of the game's own (`scenery grounds`), 'over': floor id or 'rrggbb' (sharp; water is one: 5, 444), 'shape': 0..11, 'turn': 0..3 (how much of the
    tile the overlay covers: 0 all, 1 half along the diagonal, ..), 'high': height of its south-west corner in model units (steps of 8, 0 to 2040), 'flags': the map's own}. Every key may be missing: no 'high' is 0, no paint is black."""
    def __init__(self, o, tile, room, reach=44, upper=None):
        self.o, (rx, ry), (w, h) = o, free_region(), room; self.x, self.y = rx * 64 + 32 - w // 2, ry * 64 + 32 - h // 2; self.T = {}; self.rows = []
        for x in range(max(-reach, w // 2 - 52), min(w + reach, w // 2 + 52)):
            for y in range(max(-reach, h // 2 - 52), min(h + reach, h // 2 + 52)):
                t = tile(x, y)
                if t: self.T[self.x + x, self.y + y, 0] = t
                if upper and (t := upper(x, y)): self.T[self.x + x, self.y + y, 1] = t          # floors one storey up

    def scene(self, room):
        from .codec import fxpack
        squares = {}
        for (x, y, z), t in self.T.items(): squares.setdefault((x >> 6, y >> 6), {})[x & 63, y & 63, z] = t
        for (rx, ry), T in squares.items():
            b = bytearray(); put = lambda v: b.extend(int(v).to_bytes(2, 'big'))
            for plane in range(4):
                for x in range(64):
                    for y in range(64):
                        t = T.get((x, y, plane), {})
                        if t.get('over') is not None: put(2 + 4 * t.get('shape', 0) + t.get('turn', 0)); put(1 + (t['over'] if isinstance(t['over'], int) else overlay_like(t['over'])))
                        if t.get('flags'): put(49 + t['flags'])          # whole4: 2 on plane 1 = a bridge: the client shows that storey one down
                        if t.get('rgb') or 'under' in t: put(82 + (t['under'] if 'under' in t else self.o.underlay(t['rgb'])))
                        h = round(t.get('high', 0) / 8)
                        if plane and 'high' not in t: put(0)          # a storey is 240
                        else: put(1); b.append(0 if h < 1 else min(255, max(2, h)))
            self.o.maps[rx << 8 | ry] = {0: bytes(b), 1: fxpack.encode_locations([(int(lid), getattr(lid, 'plane', 0), x & 63, y & 63, sh, r) for lid, x, y, sh, r in self.rows if (x >> 6, y >> 6) == (rx, ry)])}
        s = stage.Scene(self.o.build(), (self.x + room[0] // 2, self.y + room[1] // 2, 0)); s.home = s.at; return s


def run(s):
    s.at = s.home; return s.run()


def variants(folder):
    """-> [(label, Asset)]: the piece and each other state of it."""
    a = Asset(folder); out = [(a.name, a)]
    for k, v in a.d.get('states', {}).items():
        b = Asset(folder); b.d = {**a.d, **v}; out.append((f'{a.name}: {k}', b))
    return out


def spec_shape(d): return d['shapes'][0] if d.get('shapes') else 10


def tag(o, a):
    """Put an asset into the overlay with everything an object definition can say. -> (id, clips)"""
    lid, clips = a.place(o); return lid, clips


# ================================================================ look
def look(folder, versus=None, views=('front34', 'side', 'rear34', 'front', 'top'), zoom=3, out=None, key=0, peers=None):
    o = Overlay(); cast = []; a = Asset(folder); g = game()
    for n, x in variants(folder) + ([('BEFORE ' + n, x) for n, x in variants(versus)] if versus else []): cast.append((n, tag(o, x)[0], x.d.get('size', [1, 1]), x.d.get('shape', 10)))
    for p in a.d['peers'] if peers is None else peers: d = g.obj(p); cast.append((f'{p}\n{d["name"][:15]}', p, d['size'], spec_shape(d)))
    cast = cast[:10]; G = Ground(o); rot = a.d.get('rotation', 0); mounted = a.d.get('shape', 10) not in (10, 11, 22)
    for i, (n, lid, sz, sh) in enumerate(cast):
        for dark in (False, True): G.put(lid, G.station(i, dark), sz, 1 if mounted else rot, sh)
    s = G.scene(); G.vanish(s, key + 1); who = {}; up = 130 if mounted else 80; ticks = [key, key + 2]
    for i, c in enumerate(cast):
        for dark in (False, True):
            G.aim(s, G.station(i, dark)); w, h = c[2]; near = 6; who[i, dark] = s.player(off=(w - w // 2, -(h // 2) - (h == 1)), angle=256)
            for v in views if not dark else (): s.shoot((i, v), v, ticks, (w, h), zoom, only=[], near=near, up=up)
            for v in PLAY: s.shoot((i, v, dark), PLAY[v], ticks, (w, h), 1, only=[who[i, dark]], near=near, up=up)
    r = run(s); cut = {k: v[key + 2] for k, v in r.items()}; r = {k: v[key] for k, v in r.items()}; out = Path(out or home.beside(a.dir, 'look.png'))
    def cells(vs, tail, pad):
        rows = [[None] * len(vs) for _ in cast]
        for j, v in enumerate(vs):
            B = stage.union([stage.subject_box(r[(i, v) + tail], cut[(i, v) + tail]) for i in range(len(cast))], pad, r[(0, v) + tail].size)
            for i in range(len(cast)): rows[i][j] = r[(i, v) + tail].crop(B)
        return rows
    lab = [('OURS ' if i < len(variants(folder)) else '') + c[0] for i, c in enumerate(cast)]
    stage.grid(cells(views, (), 8), out, lab, views)
    lit, dim = cells(PLAY, (False,), 24), cells(PLAY, (True,), 24); stage.grid([x + y for x, y in zip(lit, dim)], out.with_name(out.stem + '-play.png'), lab, [f'{v}, light' for v in PLAY] + [f'{v}, dark' for v in PLAY], scale=2)
    print(numbers(a)); print('\nbrightness beside the floor (0-255), light floor then dark:')
    for i, c in enumerate(cast):
        q = []
        for dark in (False, True):
            im, bl = np.asarray(r[i, 'diagonal', dark], float), cut[i, 'diagonal', dark]; m = stage.mask(r[i, 'diagonal', dark], bl); w = np.array([.299, .587, .114]); q.append((round(float((im @ w)[m].mean())), round(float((np.asarray(bl, float) @ w)[m].mean()))))
        print(f'  {lab[i]!r:34s} piece {q[0][0]} on {q[0][1]};  piece {q[1][0]} on {q[1][1]}')
    print('pictures:', out, out.with_name(out.stem + '-play.png')); return out


def real_body(lid):
    d = game().obj(lid); sh = spec_shape(d); m = Model.combine([game().model(x) for x, s in zip(d['models'], d['shapes'] or [10] * len(d['models'])) if s == sh]); return m.recolour(d['recolor']), d


KEYS = ['tris', 'height', 'width', 'length', 'lowest', 'shells_1pct', 'open_edges', 'colours', 'colours_90', 'light_p10_50_90', 'flat_shaded', 'fold_flat', 'fold_hard', 'median_edge']


def numbers(a):
    rows = {'OURS': dict(a.body().facts(), light=(a.d.get('ambient', 0), a.d.get('contrast', 0)))}
    for p in a.d['peers']: m, d = real_body(p); rows[f'{p} {d["name"]}'[:17]] = dict(m.facts(d['scale']), light=(d['ambient'], d['contrast']))
    out = ['measure'.ljust(17) + ''.join(n.ljust(19) for n in rows)]
    for k in KEYS + ['light']:
        v = [r[k] for r in list(rows.values())[1:]]; me = rows['OURS'][k]; far = not isinstance(me, (list, tuple)) and v and not min(v) * .8 - 1e-9 <= me <= max(v) * 1.2 + 1e-9
        out.append(k.ljust(17) + ''.join((str(r[k] if isinstance(r[k], (list, tuple, int)) else round(float(r[k]), 3)) + (' <' if far and n == 'OURS' else '')).ljust(19) for n, r in rows.items()))
    return '\n'.join(out)


# ================================================================ motion
def film(folder, clip='idle', peer=None, view='play', n=10, zoom=2, step=2, out=None):
    a = Asset(folder); a = a if clip in a.d['clips'] else next((v for _, v in variants(folder) if clip in v.d["clips"]), a)          # the state that moves
    g = game(); o = Overlay(); lid, _ = tag(o, a); peers = [peer] if peer else [p for p in a.d['peers'] if g.obj(p)['anim'] is not None][:1]
    mine = a.clip(clip)['lengths']; cast = [('OURS ' + a.name, lid, a.d['size'], sum(mine), len(mine))]
    for p in peers: d = g.obj(p); L = read_clip(d['anim'])['lengths']; cast.append((f'{p}\n{d["name"][:15]}', p, d['size'], sum(L) or 60, len(L)))
    G = Ground(o); [G.put(c[1], G.station(i), c[2], a.d.get('rotation', 0) if i == 0 else 0) for i, c in enumerate(cast)]; s = G.scene(); T = min(600, max(c[3] for c in cast)); ts = list(range(0, T, step))
    v = {**PLAY, **stage.VIEWS}[view]
    G.vanish(s, T + 1)
    for i, c in enumerate(cast): G.aim(s, G.station(i)); s.shoot(i, v, ts + [T + 2], tuple(c[2]), zoom, only=[], near=6, up=70)
    r = run(s); F = []
    for i in range(len(cast)): x = list(r[i].values()); b = stage.union([stage.subject_box(q, x[-1]) for q in x[:-1]], 6, x[-1].size); F.append([q.crop(b) for q in x[:-1]])
    out = Path(out or home.beside(a.dir, f'film-{clip}.png')); stage.grid([[f[min(len(f) - 1, round(k * min(c[3], T) / step / n))] for k in range(n)] for f, c in zip(F, cast)], out, [f'{c[0]}\n{c[3]} cycles\n{c[4]} keys' for c in cast])
    W = sum(f[0].width for f in F) + 6 * len(F); H = max(f[0].height for f in F); fr = []
    for k in range(len(ts)):
        im = Image.new('RGB', (W, H), (24, 25, 29)); x = 0
        for f in F: im.paste(f[k], (x, H - f[k].height)); x += f[k].width + 6
        fr.append(im)
    stage.film(fr, out.with_suffix('.webp'), step); print('pictures:', out, out.with_suffix('.webp')); return out


# ================================================================ check
def parts(m):
    """The closed pieces of a body: how many hold a hundredth of its surface or more, and the share of the largest and of the three largest. Real stations of 2021 and later: 5 (1 to 12), 55%, 91%."""
    from .gear import _shells
    s = m.drawn(); V = np.asarray(m.V, float); F = np.asarray(m.F)[s]; key = {}; w = np.array([key.setdefault(tuple(v), len(key)) for v in np.rint(V).astype(int).tolist()])
    q = _shells(len(key), w[F])[w[F][:, 0]]; a = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1); A = np.sort([a[q == k].sum() for k in np.unique(q)])[::-1] / a.sum(); return int((A >= .01).sum()), float(A[0]), float(A[:3].sum())


def check(folder):
    bad = []
    for name, a in variants(folder):
        m = a.body(); f = m.facts(); sh = a.d.get('shape', 10); size = a.d.get('size', [1, 1]); peers = [(p, *real_body(p)) for p in a.d['peers']]; pf = [q.facts(d['scale']) for _, q, d in peers]
        say = lambda t: bad.append(f'{name}: {t}'); d = m.drawn(); used = np.unique(m.F[d]); V = m.V[used] * [1, -1, 1]; P = [V] + ([p[used] * [1, -1, 1] for p in C.poses(m, a.clip('idle'))] if 'idle' in a.d['clips'] and not a.clip('idle')['weighted'] else [])
        lo, hi = np.min([p.min(0) for p in P], 0), np.max([p.max(0) for p in P], 0); x0 = C.crossings(m)[0]
        print(f'{name}: {f["tris"]} faces, x {lo[0]:.0f}..{hi[0]:.0f}  up {lo[1]:.0f}..{hi[1]:.0f}  back {lo[2]:.0f}..{hi[2]:.0f} over all poses; {hi[1] / PLAYER:.2f} players high; crossing faces {x0} (peers {[C.crossings(q)[0] for _, q, _ in peers]})')
        if sh in (10, 11): w = lambda q: '{} parts that count, the largest {:.0%}, three {:.0%} of the surface'.format(*parts(q)); print(f'   {w(m)}; peers: ' + '; '.join('{} {:.0%} {:.0%}'.format(*parts(q)) for _, q, _ in peers))
        W, D = size[0] * 64, size[1] * 64
        if sh in (10, 11):
            if abs(V[:, 1].min()) > 1: say(f'its base is at {V[:, 1].min():.0f}, not on the floor')
            over = max(-W - lo[0], hi[0] - W, -D - lo[2], hi[2] - D)
            if over > 0: say(f'reaches {over:.0f} past its {size[0]} x {size[1]} tiles (in some pose): it will cut into its neighbour')
        elif sh in (0, 1, 2, 3):
            if lo[0] < -72 or hi[0] > -36: say(f'a wall belongs on the west edge, x -64 to -48; this runs {lo[0]:.0f} to {hi[0]:.0f}')
            if hi[2] - lo[2] < 128: say('shorter than the tile: a gap to the next wall')
        elif sh in (4, 5):
            if not -66 <= lo[0] <= -60: say(f'its back is at x {lo[0]:.0f}; the wall is the plane -64')
            if lo[1] < 40: say(f'hangs from {lo[1]:.0f}: real ones start 56 to 128 above the floor')
        elif sh == 22:
            if hi[1] < 2: say('its surface is at floor height: it will not be drawn; 2 to 8 is usual')
            if max(-64 - lo[0], hi[0] - 64, -64 - lo[2], hi[2] - 64) > 0: say('overhangs its tile')
        if pf and f['open_edges'] > 1.2 * max(q['open_edges'] for q in pf) + 6: say(f'{f["open_edges"]} open edges, peers at most {max(q["open_edges"] for q in pf)}: holes, unless they are meant sheets')
        if pf and not min(q['tris'] for q in pf) * .5 <= f['tris'] <= max(q['tris'] for q in pf) * 1.6: say(f'{f["tris"]} faces against {sorted(q["tris"] for q in pf)}')
        if pf and f['flat_shaded'] > max(q['flat_shaded'] for q in pf) + .3: say(f'{f["flat_shaded"]:.0%} flat shaded: reads blocky')
        if f['bad_edges'] > 4: say(f'{f["bad_edges"]} edges shared by more than two faces')
        al = np.array(m.d['alpha'] or [0])
        if (al == 254).any(): say('alpha 254 smears a line of pixels: use 253 or 255')
        n = np.cross(m.V[m.F[:, 1]] - m.V[m.F[:, 0]], m.V[m.F[:, 2]] - m.V[m.F[:, 0]]); z = int((np.linalg.norm(n, axis=1)[d] < 1).sum())
        if z: say(f'{z} faces without area (rounding: too thin or too small)')
        for p, q, dd in peers:
            c = C.copied(m, [128] * 3, q, dd['scale'])
            if c > .35 and q.facts()['verts'] > 40: say(f'{c:.0%} of {p} {dd["name"]} is here too: a copy')
        if 'idle' in a.d['clips'] and not a.clip('idle')['weighted']:
            k = a.clip('idle'); x = C.crossings(m, k); r = C.motion(m, k); L = C.poses(m, k); jump = cKDTree(L[0][used]).query(L[-1][used])[0].max(); own = max(np.linalg.norm(p[used] - q[used], axis=1).max() for p, q in zip(L, L[1:]))
            print(f'   idle: {sum(k["lengths"])} cycles, {len(k["lengths"])} keys; widest opening {r["widest"]:.0%}; crossing faces {x[0]} at key {x[1]}; last key to first {jump:.0f} units, largest step inside {own:.0f}')
            if jump > own * 1.3 + 2: say(f'the loop jumps {jump:.0f} units where it closes')
            if x[0] > 1.15 * x0 + 10: say(f'{x[0]} faces pass through each other at key {x[1]} ({x0} at rest)')
            if r['widest'] > .1: say(f'a part tears open {r["widest"]:.0%} of the size at labels {r["worst"][0]["labels"]}')
    [print('BAD', b) for b in bad] or print('no fault found; this is not a judgement of how it looks'); return int(bool(bad))


# ================================================================ rooms
DENSITY = {'armoury': (1.13, 1.47, 2.10), 'library': (2.15, 2.83, 4.06), 'kitchen': (2.01, 2.34, 2.74), 'bedroom': (1.67, 1.97, 3.33), 'temple': (.59, .83, 1.18), 'workshop': (1.13, 2.0, 2.8)}


class Room:
    """ensemble.json:
    { "name": "..", "kind": "workshop", "room": [9, 7],            floor tiles, the room's south-west tile is 0,0
      "floor": {"rgb": "6a5a44", "overlay": 4 or null, "outside": "4a5a30"},   or "at": [x, y, plane] to stand on a real place instead
      "walls": {"use": "../wall" or id, "sides": "wne", "doors": [[4, 6, 1]], "door": id or folder or null,
                "swap": [{"use": "../wall", "state": "window", "at": [3, 6, 1]}]},                    rotation 0 w, 1 n, 2 e, 3 s
      "pieces": [{"use": "../wheel", "state": "open", "at": [2, 3], "rot": 0}, {"use": 362, "at": [0, 6]}, {"use": 1902, "at": [0, 3], "shape": 2, "rot": 1}, ...],  at = the piece's south-west tile
                    shape: how the client stands it, for one of the game's that has several (default its first): 0 a wall on one side of the tile, 2 a wall round its corner, 1 the post in a corner, 9 a slanting wall, 5 hung on the wall of its own tile, 4 on the outside of the next tile's, 10 standing
                    free, 22 on the floor. rot turns it: 0 the west side, 1 north, 2 east, 3 south (2: west and north, north and east ..). "NOT DRAWN" names the shapes it has a model for
      "players": [{"at": [4, 1], "angle": 1024, "wear": "../our-spear"}], "look_at": [4.5, 3.5],      wear: a piece of gear of ours, or several, over the plain clothes; "items": "1127,1079,1333" real ones instead; "gender": 1
      "land": "land.py",             in place of "floor": a file with tile(x, y), see Land: height, water, distance
      "actors": [{"use": "../pelagios" or npc id, "at": [2, 3], "angle": 0, "clip": "call" or sequence id, "start": 0}],       creatures, at = south-west tile
      "effects": [{"use": "../pelagios/effects", "part": "lamps", "at": [4, 1], "start": 0, "height": 0}],
      "when": {"special": [[0, "../lamp", "low"], [210, "../lamp", null]]},     what changes in a fight, and at which cycle: osrskit.lair.when; a film plays it with `turns`
      "real": [3208, 3212, 0], "real_name": "Lumbridge kitchen" }"""

    def __init__(self, path):
        self.path = Path(path).resolve(); self.path = self.path / 'ensemble.json' if self.path.is_dir() else self.path; self.d = json.loads(self.path.read_text(encoding='utf8')); self.dir = self.path.parent; self.o = Overlay(); self._ids = {}

    def id(self, use, state=None):
        """-> (object id, definition size, shape)"""
        k = (str(use), state)
        if k not in self._ids:
            if isinstance(use, int): d = game().obj(use); self._ids[k] = use, d['size'], spec_shape(d), d['name'] or str(use)
            else:
                n = {l.split(': ')[-1] if ': ' in l else None: x for l, x in variants(self.dir / use)}
                a = n[state]; self._ids[k] = a.place(self.o)[0], a.d.get('size', [1, 1]), a.d.get('shape', 10), a.name
        return self._ids[k]

    def turns(self, starts, mark=None):
        """The room's "when" for a film. starts: {moment: the cycle at which it begins, or several}; mark: the tile the blow falls on. Call it before `scene()` (the states must be in the cache),
        and what it returns after: `play = R.turns({'special': 200, 'death': 640}); s = R.scene(); play(s)`. Every state begins at the first frame of its clip."""
        from .lair import when
        T = []
        for moment, L in when(self).items():
            for t in (lambda v: v if isinstance(v, (list, tuple)) else [v])(starts.get(moment, [])):
                for r in L:
                    lid, (a, b), sh, _ = self.id(r['use'], r['state'])
                    if r['mark'] and mark is None: raise ValueError(f"when {moment}: {r['use']} lies where the blow fell: say mark=(x, y)")
                    T.append((t + r['cycle'], lid, (mark[0] - a // 2, mark[1] - b // 2) if r['mark'] else r['at'], sh, r['rot']))
        T.sort(key=lambda q: q[0])
        return lambda s: [s.add(f'loc {lid} {self.x + x} {self.y + y} {sh} {rot} {c} - sync') for c, lid, (x, y), sh, rot in T]

    def rows(self):
        """Everything as (id, x, y, shape, rotation, size, name) in room tiles."""
        d = self.d; w, h = d['room']; out = []; W = d.get('walls')
        if W:
            doors = {tuple(x) for x in W.get('doors', [])}; swap = {tuple(q['at']): self.id(q['use'], q.get('state'))[0] for q in W.get('swap', [])}; sides = W.get('sides', 'wne'); lid, _, _, n = self.id(W['use']); D = self.id(W['door']) if W.get('door') else None
            corner = {(0, h - 1): ('wn', 0), (w - 1, h - 1): ('ne', 1), (w - 1, 0): ('es', 2), (0, 0): ('sw', 3)}; done = set()
            for (x, y), (s, r) in corner.items():
                if all(c in sides for c in s): out.append((lid, x, y, 2, r, [1, 1], n)); done |= {(x, y, 'wnes'.index(c)) for c in s}
            for r, c in enumerate('wnes'):
                if c not in sides: continue
                for i in range(h if r % 2 == 0 else w):
                    x, y = [(0, i), (i, h - 1), (w - 1, i), (i, 0)][r]
                    if (x, y, r) in done: continue
                    if (x, y, r) in doors:
                        if D: out.append((D[0], x, y, 0, r, [1, 1], 'door'))
                        continue
                    out.append((swap.get((x, y, r), lid), x, y, 0, r, [1, 1], n))
        for p in d['pieces']:
            lid, sz, sh, n = self.id(p['use'], p.get('state')); self.fits(p, lid, n); out.append((Upper(lid) if p.get('plane') else lid, *p['at'], p.get('shape', sh), p.get('rot', 0), sz, n))
        return out

    def sunk(self, R):
        """What hangs INSIDE a wall: shape 4 is flat on the tile's edge, where a wall of the same tile and side has its own 16 units. A window or a net is then not seen, and nothing is missing from the numbers. Shape 5 hangs before the wall:
        1,014 of 1,024 such in the game have a wall of their own tile behind them, of shape 4 136 of 1,538, and those reach out beyond it."""
        W = {(x, y, k % 4) for _, x, y, sh, r, _, _ in R if sh in (0, 2) for k in ((r, r + 1) if sh == 2 else (r,))}; own = {v[0]: k[0] for k, v in self._ids.items()}
        def front(lid): u = own.get(lid, str(int(lid))); m = real_body(int(u))[0] if u.isdigit() else Asset(self.dir / u).body(); return m.V[np.unique(m.F), 0].max() if len(m.F) else 0
        return [q for q in R if q[3] == 4 and (q[1], q[2], q[4] % 4) in W and front(q[0]) <= -46]

    def fits(self, p, lid, n):
        """Say when the client would leave a piece out without a word."""
        has = [defined(s) for s in (game().obj(p['use'])['shapes'] or [10])] if isinstance(p['use'], int) else [defined(Asset(self.dir / p['use']).d.get('shape', 10))]
        if 'shape' in p and defined(p['shape']) not in has: print(f"NOT DRAWN: {n} at {p['at']} is placed with shape {p['shape']}, and has a model only for {sorted(set(has))}")

    def scene(self):
        """The whole room, its actors and players in the client: a stage.Scene; `add` film lines to it, `aim` a camera, `run`."""
        d = self.d; R = self.rows(); w, h = d['room']; slot = {}; clash = defaultdict(list)
        kind = lambda s: 'wall' if s < 4 else 'on wall' if s < 9 else 'floor' if s == 22 else 'standing'
        for lid, x, y, sh, r, sz, n in R:
            a, b = sz if r % 2 == 0 else sz[::-1]
            for i in range(a if kind(sh) == 'standing' else 1):
                for j in range(b if kind(sh) == 'standing' else 1):
                    k = (x + i, y + j, kind(sh)) if sh != 4 else (x, y, 'on wall')
                    if k in slot: clash[n, slot[k], k[2]].append((x + i, y + j))
                    slot[k] = n
        low = self.sunk(R)
        for n, k in Counter(q[6] for q in low).items(): t = next(q for q in low if q[6] == n); print(f'IN THE WALL: {n}, {k} time(s), the first at {t[1]},{t[2]} rot {t[4]}: shape 4 hangs it inside the wall of its own tile, where nobody sees it. "shape": 5')
        if 'land' in d:                                                               # a lair: big pieces may overlap. The client keeps up to five on a tile, and finds a piece by the tile it starts on
            deep = Counter((x + i, y + j, getattr(l, 'plane', 0)) for l, x, y, sh, r, sz, _ in R if kind(sh) == 'standing' for i in range(sz[r % 2]) for j in range(sz[1 - r % 2])); start = defaultdict(list); [start[x, y, kind(sh)].append(n) for l, x, y, sh, _, _, n in R if not getattr(l, 'plane', 0)]; clash = {}
            for t, k in deep.items():
                if k > 5: print(f'CLASH: {k} pieces on tile {t[0]},{t[1]}: the game keeps five')
            for (x, y, k), n in start.items():
                if len(n) > 1: print(f'CLASH: {" and ".join(n)} start on the same tile {x},{y}: the clip of one can go to the other, or one is lost')
        for (n, m, q), t in clash.items(): print(f'CLASH: {n} and {m} share the {q} slot of {len(t)} tile(s), the first {t[0]}: the game keeps one')
        if 'at' in d:
            self.cast(); s = stage.Scene(self.o.build(), tuple(d['at'])); s.home = s.at; X, Y = d['at'][:2]
            for lid, x, y, sh, r, sz, n in R: s.add(f'loc {int(lid)} {X + x} {Y + y} {sh} {r} 0 - sync')
        elif 'land' in d:
            import runpy
            self.cast(); Q = runpy.run_path(str(self.dir / d['land'])); G = Land(self.o, Q['tile'], (w, h), upper=Q.get('upper')); X, Y = G.x, G.y; G.rows = [(lid, X + x, Y + y, sh, r) for lid, x, y, sh, r, _, _ in R]; s = G.scene((w, h))
        else:
            self.cast(); G = Ground(self.o, d['floor'].get('outside', '3f4a2c')); X, Y = 32 - w // 2, 32 - h // 2; u = self.o.underlay(d['floor']['rgb']); ov = d['floor'].get('overlay')
            gone = {tuple(t) for t in d['floor'].get('without', [])}                       # tiles cut out of the rectangle: an L, a bay, a step in the wall
            for x in range(w):
                for y in (y for y in range(h) if (x, y) not in gone): G.tiles[0, X + x, Y + y] = dict({'underlay': u, 'height': 0}, **({'overlay': ov} if ov is not None else {}))
            G.rows = [(lid, 0, X + x, Y + y, sh, r) for lid, x, y, sh, r, _, _ in R]; s = G.scene(); X, Y = G.x + X, G.y + Y
        self.x, self.y = X, Y; self.placed = R
        for p in self.dressed: s.add(f'player {X + p["at"][0]} {Y + p["at"][1]} {p.get("gender", 0)} {p.get("angle", 1024)} {p.get("items", "1127,1079,1333")} stand={p.get("stand", 808)} walk={p.get("walk", 819)}')
        for nid, x, y, angle, seq, start in self.actors: s.add(f'npc {nid} {X + x} {Y + y} {angle}' + (f' seq={seq}@{start}' if seq is not None else ''))
        for gid, x, y, up, start in self.effects: s.add(f'spot {gid} {X + x} {Y + y} {up} {start}')
        return s

    def cast(self):
        """Creatures, effects and what our players wear into the overlay, before the scene is made of it."""
        self.dressed = []
        for p in self.d.get('players', []):
            if p.get('wear'):
                from .gear import Gear, slot_of
                G = [Gear(self.dir / q) for q in (p['wear'] if isinstance(p['wear'], list) else [p['wear']])]; on = {slot_of(i): i for i in (1127, 1079)}; own = {}
                for q in G: on.update(q.wear); own.update(q.place(self.o))
                n = lambda k: next((q.seqs.get(k, q.anims[k]) for q in G if 'weapon' in q.pieces), {'stand': 808, 'walk': 819}[k]); p = {**p, 'items': ','.join(str(v) for v in {**on, **own}.values()), 'stand': n('stand'), 'walk': n('walk')}
            self.dressed.append(p)
        from . import effects as E
        self.actors, self.effects = [], []; got = {}
        for a in self.d.get('actors', []):
            if isinstance(a['use'], int): nid, clips = a['use'], {}
            else: nid, clips = got[a['use']] = got.get(a['use']) or Asset(self.dir / a['use']).place(self.o)
            c = a.get('clip'); self.actors.append((nid, *a['at'], a.get('angle', 0), clips[c] if isinstance(c, str) else c, a.get('start', 0)))
        for e in self.d.get('effects', []): k = e['use'], e['part']; got[k] = got.get(k) or E.place(self.o, Asset(self.dir / e['use']), e['part'])[0]; self.effects.append((got[k], *e['at'], e.get('height', 0), e.get('start', 0)))

    def aim(self, s, name, view, ticks=(1,), zoom=1, dist=None, canvas=(512, 334), at=None):
        """view: a name of PLAY or WIDE, or (yaw, pitch[, distance]). at: the tile looked at; the game's camera looks at the player."""
        yaw, pitch, *far = {**PLAY, **WIDE}[view] if isinstance(view, str) else view; a = pitch * math.tau / 2048; r = dist or (far[0] if far else 600 + 3 * pitch); w, h = self.d['room']; lx, ly = at or self.d.get('look_at', [w / 2, h / 2])
        s.shots.append((name, sorted(set(ticks)), [f'cam={self.x + lx},{self.y + ly},{8 * yaw},{r * math.cos(a):.4f},{r * math.sin(a):.4f},60', f'focal={256 * zoom:g}', f'size={round(canvas[0] * zoom)},{round(canvas[1] * zoom)}']))

    def measures(self):
        """The bareness alarm: our plan against 2,074 real rooms. Two rooms the owner graded Strong miss half of these; none of it is a grade."""
        d = self.d; w, h = d['room']; n = w * h; low = self.sunk(self.placed); here = [r for r in self.placed if 0 <= r[1] < w and 0 <= r[2] < h]; st = [r for r in here if r[3] in (10, 11)]; on = [r for r in here if 4 <= r[3] <= 8 and r not in low]
        full = set(); solid = set()
        for lid, x, y, sh, r, sz, _ in st: a, b = sz if r % 2 == 0 else sz[::-1]; full |= {(x + i, y + j) for i in range(a) for j in range(b)}
        sides = (d.get('walls') or {}).get('sides', 'wnes'); edges = [(r, [((0, i), (i, h - 1), (w - 1, i), (i, 0))[r] for i in range(h if r % 2 == 0 else w)]) for r, c in enumerate('wnes') if c in sides]
        held = [t in full or any((q[1], q[2]) == t and q[4] == r for q in on) for r, E in edges for t in E]; bare = 0
        for r, E in edges:
            run_ = 0
            for t in E: run_ = 0 if t in full or any((q[1], q[2]) == t and q[4] == r for q in on) else run_ + 1; bare = max(bare, run_)
        p25, med, p90 = DENSITY.get(d.get('kind', 'workshop'), DENSITY['workshop']); dens = 10 * len(st) / n; free = {(x, y) for x in range(w) for y in range(h)} - full
        seen, todo = set(), [next(iter(sorted(free, key=lambda t: t[1])), None)] if free else []
        while todo:
            t = todo.pop()
            if t in seen or t not in free: continue
            seen.add(t); todo += [(t[0] + i, t[1] + j) for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))]
        rows = [('standing pieces per 10 tiles', f'{dens:.2f}', f'real {p25} / {med} / {p90}', p25 <= dens <= p90 * 1.1), ('floor under furniture', f'{len(full) / n:.2f}', 'real 0.20 or more, well furnished 0.35', len(full) / n >= .2),
                ('wall edges with something', f'{sum(held) / max(1, len(held)):.2f}', 'real 0.28 or more, middle 0.42', sum(held) / max(1, len(held)) >= .28), ('longest bare wall', bare, 'at most 4', bare <= 4),
                ('things on the wall per 10 edges', f'{10 * len(on) / max(1, len(held)):.1f}', 'real 1.0 or more', 10 * len(on) / max(1, len(held)) >= 1), ('free tiles cut off from the door', len(free - seen), '0', not free - seen),
                ('different standing things', len({r[0] for r in st}), 'real 6 / 7 / 10, one in ten 12: more is a showroom', len({r[0] for r in st}) <= 12),
                ('most repeated piece', '{} x{}'.format(*(Counter(r[6] for r in st).most_common(1) or [('none', 0)])[0]), 'a signature piece 4 to 6 times, or pairs', True)]
        return '\n'.join(f'  {"ok " if k else "SEE"} {a:34s}{str(b):24s}{c}' for a, b, c, k in rows)


def ensemble(path, views=tuple(PLAY), out=None, zoom=1, film_=False, big='behind', ticks=(1,)):
    R = Room(path); s = R.scene()
    for v in views: R.aim(s, v, v, ticks, 1)
    if big: R.aim(s, 'big', big, ticks, 2)
    if film_: R.aim(s, 'film', 'behind', range(0, film_ if film_ is not True else 200, 2), 1)
    r = run(s); out = Path(out or home.beside(R.dir, 'room.png')); rows = [[r[v][ticks[0]] for v in views]]; lab = ['OURS\n' + R.d['name']]
    if R.d.get('real'): rows.append(real_views(R.d['real'], views, R.d.get('real_dist'))); lab.append('REAL\n' + R.d.get('real_name', ''))
    stage.grid(rows, out, lab, views)
    if big: r['big'][ticks[0]].save(out.with_name(out.stem + '-x2.png'))
    if film_: stage.film(list(r['film'].values()), out.with_name(out.stem + '.webp'), 2)
    'land' in R.d or print(R.measures()); print('pictures:', out); return out          # the bareness of a house says nothing about a lair


NEAR = {'from the south': 0, 'from the east': 512, 'from the north': 1024, 'from the west': 1536}


def near(path, at, dist=650, out=None, pitch=300):
    """One tile of our room and what is round it, large, from four sides."""
    R = Room(path); s = R.scene(); [R.aim(s, n, (y, pitch), [1], 2, dist=dist, at=at) for n, y in NEAR.items()]; r = run(s); I = [r[n][1] for n in NEAR]
    out = Path(out or home.beside(R.dir, 'room-near.png')); stage.grid([I[:2], I[2:]], out, ['south, west', 'north, east'], ['', '']); print('pictures:', out); return out


def near_real(at, dist=650, out='real-near.png', pitch=300):
    s = stage.Scene(None, tuple(at)); s.home = s.at
    for n, y in NEAR.items(): s.shoot(n, (y, pitch), [1], 1, 2, up=60, dist=dist)
    r = run(s); I = [r[n][1] for n in NEAR]; stage.grid([I[:2], I[2:]], out, ['south, west', 'north, east'], ['', '']); print('pictures:', out); return out


def stand(path, out=None, reach=None, ticks=60):
    """A player at eight points of the floor's edge, each from two sides with the camera where the game has it: is the player ever hidden, and what do they see?"""
    R = Room(path); w, h = R.d['room']; r = reach or R.d.get('floor_tiles', min(w, h) / 2) - 2; P = [(n, math.floor(w / 2 + r * a), math.floor(h / 2 + r * b)) for n, a, b in (('south', 0, -1), ('south-west', -.71, -.71), ('west', -1, 0), ('north-west', -.71, .71), ('north', 0, 1), ('north-east', .71, .71), ('east', 1, 0), ('south-east', .71, -.71))]
    R.d['players'] = [{'at': [x, y], 'angle': 256 * i} for i, (_, x, y) in enumerate(P)]; s = R.scene(); [R.aim(s, (n, k), ((1024 * k - 256 * i) % 2048, 256), [ticks], 1, at=(x + .5, y + .5)) for i, (n, x, y) in enumerate(P) for k in (0, 1)]
    r = run(s); out = Path(out or home.beside(R.dir, 'edge.png')); stage.grid([[r[n, k][ticks] for k in (0, 1)] for n, _, _ in P], out, [n for n, _, _ in P], ['looking in, over the player', 'looking out']); print('pictures:', out); return out


ROOMS5 = {'Eclipse Moon': (1488, 9632, 0), 'Kephri': (3551, 5408, 0), 'Nightmare': (3872, 9951, 3), 'Sol Heredit': (1825, 3107, 0), 'Zebak': (3930, 5408, 0)}


def beside(path, out=None, views=('behind', 'diagonal', 'side', 'wide')):
    """Our lair over five real boss rooms, with OUR boss and a player in all of them and the same cameras: the picture that says what a lair still lacks."""
    R = Room(path); rows, lab = [], []; A = [a for a in R.d.get('actors', [])][:1]; w = 27; half = w // 2
    def shot(R): s = R.scene(); [R.aim(s, v, v, (1,), 1) for v in views]; r = run(s); return [r[v][1] for v in views]
    rows.append(shot(R)); lab.append('OURS\n' + R.d['name'][:16]); size = (game().npc(A[0]['use'])['size'] if isinstance(A[0]['use'], int) else Asset(R.dir / A[0]['use']).d.get('size', 1)) if A else 1
    for n, (x, y, z) in ROOMS5.items():
        f = config.path('scratch') / '_beside.json'; act = [dict(A[0], use=A[0]['use'] if isinstance(A[0]['use'], int) else str((R.dir / A[0]['use']).resolve()), at=[half - size // 2] * 2)] if A else []
        f.write_text(json.dumps(dict(name=n, room=[w, w], at=[x - half, y - half, z], pieces=[], look_at=[half + .5] * 2, actors=act, players=[dict(at=[half, half - size // 2 - 5], angle=1024)]))); rows.append(shot(Room(f))); lab.append('REAL\n' + n)
    out = Path(out or home.beside(R.dir, 'beside.png')); stage.grid(rows, out, lab, views); print('picture:', out); return out


def real_views(at, views=tuple(PLAY), dist=None, only=None):
    s = stage.Scene(None, tuple(at)); s.home = s.at
    for v in views: q = {**PLAY, **WIDE}[v]; s.shoot(v, q[:2], [1], 1, 1, up=60, dist=dist or (q[2] if len(q) > 2 else None))
    r = run(s); return [r[v][1] for v in views]


def standing_at(x, y, plane, reach=7):
    """What a real map has round a tile: [(id, name, dx, dy, shape, rotation)]."""
    c = game().c; out = []
    for rx in range((x - reach) >> 6, ((x + reach) >> 6) + 1):          # whole4: the squares between were left out, so past 32 tiles the middle was bare
        for ry in range((y - reach) >> 6, ((y + reach) >> 6) + 1):
            try: b = c.files(5, rx << 8 | ry)[1]
            except KeyError: continue
            for lid, X, Y, Z, sh, r in locations(rx, ry, b):
                if Z == plane and abs(X - x) <= reach and abs(Y - y) <= reach: out.append((lid, game().objs().get(lid, {}).get('name', '?'), X - x, Y - y, sh, r))
    return out


def locations(rx, ry, b):
    """Every object of a map square: (id, x, y, plane, shape, rotation)."""
    p = 0; lid = -1
    def smart():
        nonlocal p
        v = b[p]
        if v < 128: p += 1; return v
        p += 2; return int.from_bytes(b[p - 2:p], 'big') - 32768
    while True:
        t = 0
        while (d := smart()) == 32767: t += 32767
        if t + d == 0: return
        lid += t + d; pos = 0
        while d := smart(): pos += d - 1; at = b[p]; p += 1; yield lid, (rx << 6) + (pos >> 6 & 63), (ry << 6) + (pos & 63), pos >> 12, at >> 2, at & 3



def floors(out='floors.png', across=10):
    """The game's textured floors, 2 x 2 tiles each, with the overlay id under it."""
    from PIL import ImageDraw
    seen = {}
    for i, b in sorted(game().c.files(2, 4).items()):
        p = 0; t = None
        while p < len(b) and b[p]:
            k = b[p]; p += 1
            if k in (1, 7): p += 3
            elif k == 2: t = b[p]; p += 1
            elif k != 5: break
        if t is not None: seen.setdefault(t, i)
    ids = sorted(seen.values()); rows = -(-len(ids) // across); of = lambda i, j: (rows - 1 - j) * across + i
    def tile(x, y):
        k = of(x // 3, y // 3) if 0 <= x // 3 < across and 0 <= y // 3 < rows else -1; return {'over': ids[k]} if 0 <= k < len(ids) and x % 3 < 2 and y % 3 < 2 else {'rgb': '101010'}
    s = Land(Overlay(), tile, (across * 3, rows * 3)); X, Y = s.x, s.y; s = s.scene((across * 3, rows * 3)); im = {}
    for k in range(len(ids)):
        i, j = k % across, rows - 1 - k // across; a = 383 * math.tau / 2048; s.shots.append((k, [1], [f'cam={X + 3 * i + 1},{Y + 3 * j + 1},0,{700 * math.cos(a):.1f},{700 * math.sin(a):.1f},0', 'focal=360', 'size=150,130']))
    r = run(s); I = Image.new('RGB', (across * 154, rows * 150), (24, 25, 29)); d = ImageDraw.Draw(I)
    for k, i in enumerate(ids): I.paste(r[k][1], (k % across * 154, k // across * 150)); d.text((k % across * 154 + 4, k // across * 150 + 132), str(i), fill=(230, 230, 210))
    I.save(out); print(len(ids), 'textures; picture:', out); return ids


GROUNDS = [47, 62, 49, 57, 67, 60, 61, 48, 124, 63, 71, 51, 64, 91, 53, 92, 149, 93, 55, 102, 147, 56, 95, 96, 97, 65, 32, 25, 66, 34, 9, 146, 148, 54, 125, 144, 145, 114, 128, 177, 222, 99, 24, 58, 98, 175, 137, 11, 123, 16, 150, 28, 111, 174, 15, 7, 26, 59, 50, 101, 173, 140, 52, 18, 118, 1, 39, 217, 160, 2, 22, 110, 74, 172, 23, 69,
           131, 112, 121, 117, 37, 109, 20, 68, 6, 33, 158, 41, 108, 113, 122]          # the 91 ground paints that cover 99 of 100 tiles of the map, the commonest first (3,052,686 tiles counted)


def grounds(out='grounds.png', like=None, across=13):
    """The game's ground paints ("under"), each as the client lays it on 12 x 12 tiles, with its number and colour, from red over green to blue, the greys last. like: 'rrggbb': the ten nearest to it are printed first.
    They BLEND: the client takes the mean over five tiles to every side, so a patch of two or three tiles is gone; what must have an edge is an overlay ("over")."""
    from PIL import ImageDraw
    from . import colour, ground
    P = {i: ground.paint('under', i)[0] for i in GROUNDS}; rgb = lambda h: np.array([int(h[k:k + 2], 16) for k in (0, 2, 4)], float); hls = lambda h: __import__('colorsys').rgb_to_hls(*rgb(h) / 255)
    ids = sorted(GROUNDS, key=lambda i: ((lambda h, l, s: (s < .12, round(h * 12) if s >= .12 else 0, l))(*hls(P[i]))))
    if like: print('nearest to', like + ':', '  '.join(f'{i} {P[i]}' for i in sorted(GROUNDS, key=lambda i: np.linalg.norm(rgb(P[i]) - rgb(like)))[:10]))
    print('  '.join(f'{i} {P[i]}' for i in ids)); w = 7; pic = {}
    for part in (ids[k:k + w * w] for k in range(0, len(ids), w * w)):
        tile = lambda x, y: {'under': part[y // 12 * w + x // 12]} if 0 <= x < 12 * w and 0 <= y < 12 * w and y // 12 * w + x // 12 < len(part) else {'under': 71}
        s = Land(Overlay(), tile, (12 * w, 12 * w)); X, Y = s.x, s.y; s = s.scene((12 * w, 12 * w)); a = 383 * math.tau / 2048
        for k, i in enumerate(part): s.shots.append((i, [1], [f'cam={X + 12 * (k % w) + 6},{Y + 12 * (k // w) + 6},0,{700 * math.cos(a):.1f},{700 * math.sin(a):.1f},0', 'focal=700', 'size=110,80']))
        pic.update({i: v[1] for i, v in run(s).items()})
    rows = -(-len(ids) // across); I = Image.new('RGB', (across * 114, rows * 112), (24, 25, 29)); d = ImageDraw.Draw(I)
    for k, i in enumerate(ids): x, y = k % across * 114, k // across * 112; I.paste(pic[i], (x, y)); d.text((x + 4, y + 82), f'{i}  {P[i]}', fill=(230, 230, 210))
    I.save(out); print(len(ids), 'ground paints; picture:', out); return ids


def where(asks, n=12):
    """Where such objects stand on the real map. asks: ids or words (of the display or the internal name)."""
    g = game(); c = g.c; nm = g.names('obj'); D = g.objs(); want = defaultdict(set)
    for q in asks:
        for i in [int(q)] if q.isdigit() else [i for i, _, _ in g.find(q, 'obj')]: want[i].add(q)
    if not want: print('no object has such a name'); return []
    hits = []
    for gid in c.reference(5)['groups']:
        try: b = c.files(5, gid)[1]; hits += [h for h in locations(gid >> 8, gid & 255, b) if h[0] in want]
        except (KeyError, IndexError): continue                                  # a square without objects
    if len(asks) > 1:
        cell = defaultdict(list); [cell[h[3], h[1] // 8, h[2] // 8].append(h) for h in hits]; best = []
        for (z, X, Y), _ in cell.items():
            H = [h for i in (0, 1) for j in (0, 1) for h in cell.get((z, X + i, Y + j), [])]; q = set().union(*(want[h[0]] for h in H))
            if len(q) > 1: best.append((-len(q), -len(H), round(np.mean([h[1] for h in H])), round(np.mean([h[2] for h in H])), z, H, sorted(q)))
        best.sort(key=lambda t: t[:5]); seen = []
        print(f'together within 16 tiles ({len(best)} overlapping places; use them with: scenery real X,Y,PLANE)')
        for k, m, x, y, z, H, q in best:
            if any(z == s[2] and abs(x - s[0]) < 12 and abs(y - s[1]) < 12 for s in seen): continue
            seen.append((x, y, z)); print(f'  {x},{y},{z}   {", ".join(q)}   {-m} pieces: ' + ', '.join(f'{i} {D.get(i, {}).get("name") or nm.get(i, "?")}' for i in sorted({h[0] for h in H})[:6]))
            if len(seen) >= n: break
    by = defaultdict(list); [by[h[0]].append(h) for h in hits]; print(f'{len(by)} of {len(want)} such objects stand on the map')
    for i, H in sorted(by.items(), key=lambda k: -len(k[1]))[:max(n, 12) * 2]: print(f'  {i} {D.get(i, {}).get("name", "")} ({nm.get(i, "")}): {len(H)} times, shape {H[0][4]}: ' + '  '.join(f'{h[1]},{h[2]},{h[3]}' for h in H[:4]))
    return hits



def walls(word='', most=30):
    """Every piece of the real map that stands on the edge of a tile, counted once (a minute) and kept in the scratch folder."""
    f = config.path('scratch') / 'walls.json'; g = game(); N = g.names('obj')
    if not f.exists():
        n = defaultdict(Counter); at = {}
        for k in g.c.reference(5)['groups']:
            try: L = list(locations(k >> 8, k & 255, g.c.files(5, k)[1]))
            except Exception: continue
            for i, x, y, z, sh, _ in L:
                if sh in (0, 1, 2, 3, 9): n[i][sh] += 1; at.setdefault(i, (x, y, z))
        f.write_text(json.dumps([[i, sum(c.values()), sorted(c), at[i]] for i, c in n.items()]))
    L = [r for r in sorted(json.loads(f.read_text()), key=lambda r: -r[1]) if word.lower() in (N.get(r[0]) or '').lower() and 'invis' not in (N.get(r[0]) or '')]
    print('id', 'its name', 'how often', 'shapes it has', 'one stands at', sep='\t'); [print(i, N.get(i, '?'), n, ' '.join(map(str, s)), ','.join(map(str, at)), sep='\t') for i, n, s, at in L[:most]]; len(L) > most and print(f'{len(L) - most} more: a longer word')
    if not L: raise SystemExit(f'no wall is called {word}: fence, railing, brick, stone, wood, hut, castle, cave ..')


def main(argv):
    a = list(argv); opt = {}
    from .options import split
    a, opt = split(a, ('peers', 'views', 'big', 'key', 'out', 'versus', 'view', 'dist', 'n', 'length', 'size', 'not', *(['near'] if a and a[0] == 'ensemble' else [])), ('film', 'stand', 'beside', 'room', 'old', *([] if a and a[0] == 'ensemble' else ['near'])))
    if not a or a[0] in ('help', '-h'): print(__doc__); return
    c, a = a[0], a[1:]; views = tuple(opt['views'].split(',')) if 'views' in opt else None
    if c == 'look': look(a[0], opt.get('versus'), **({'views': views} if views else {}), key=int(opt.get('key', 0)), out=opt.get('out'), peers=[int(x) for x in opt['peers'].split(',') if x != 'none'] if 'peers' in opt else None)
    elif c == 'film': film(a[0], a[1] if len(a) > 1 else 'idle', int(a[2]) if len(a) > 2 else None, view=opt.get('view', 'behind'), out=opt.get('out'))
    elif c == 'check': raise SystemExit(check(a[0]))
    elif c == 'ensemble' and 'stand' in opt: stand(a[0], opt.get('out'))
    elif c == 'ensemble' and 'beside' in opt: beside(a[0], opt.get('out'))
    elif c == 'ensemble' and 'near' in opt: near(a[0], [float(v) for v in opt['near'].split(',')], int(opt.get('dist', 650)), opt.get('out'))
    elif c == 'placing': from .placing import main as go; go(a[0], room='room' in opt)
    elif c == 'like': from .like import main as go; go(a[0].split(','), a[1] if len(a) > 1 else None, int(opt.get('n', 2)), int(opt['size']) if 'size' in opt else None, 'room' in opt, 'old' in opt, [int(v) for v in opt['not'].split(',')[:2]] if 'not' in opt else None)
    elif c == 'rings': from .lair import rings; rings(a[0], opt.get('out'))
    elif c == 'grounds': grounds(a[0] if a and a[0].endswith('.png') else 'grounds.png', next((x for x in a if not x.endswith('.png')), None))
    elif c == 'floors': floors(a[0] if a else 'floors.png')
    elif c == 'walls': walls(a[0] if a else '')
    elif c == 'where': where(','.join(a).split(','), int(opt.get('n', 12)))
    elif c == 'ensemble': ensemble(a[0], **({'views': views} if views else {}), film_=int(opt['length']) if 'length' in opt else opt.get('film', False), out=opt.get('out'), big=None if opt.get('big') == 'none' else opt.get('big', 'behind'))
    elif c == 'real':
        at = [int(v) for v in a[0].split(',')]; out = a[1] if len(a) > 1 else 'real.png'; near_real(at, int(opt.get('dist', 650)), out) if 'near' in opt else (stage.grid([real_views(at, dist=int(opt['dist']) if 'dist' in opt else None)], out, [','.join(map(str, at))], list(PLAY)), print('pictures:', out))
        for k, n in Counter((r[0], r[1], r[4]) for r in standing_at(*at)).most_common(40): print(f'  {n:3d} x {k[0]} {k[1]} (shape {k[2]})')
    else: raise SystemExit(f'no command {c}\n{__doc__}')


if __name__ == '__main__':
    import sys
    main(sys.argv[1:])
