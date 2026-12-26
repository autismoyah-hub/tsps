"""A LARGE place (up to 104 x 104 tiles, four storeys) out of the game's own ground, wall kits, roof kits and things, with ours among them.
What the kit's `ensemble.json` cannot: storeys above the first, houses with roofs from a rectangle, terraces, roads that blend, a kit in other colours, a camera that stands anywhere and looks at any height, a map drawn of it.

    from osrskit.bigplace import Place            # start your script with `osrs.py run SCRIPT.py`
    from osrskit.bigplace import Place, KITS
    P = Place(64, 64)                                    tile 0,0 is the south-west one; you may lay ground and things from -20 to 83
    P.ground(lambda x, y: (48, 49, 47))                  the paint under everything: an id, or several of which one is taken in patches (`osrs.py scenery grounds`)
    P.lay(136, lambda x, y: 29 <= x < 35 and y < 30)     a floor over it (136: Falador's grey), its edge cut along the tile as the game does; hard=True: whole tiles (house floors, flags). Later ones lie on earlier ones
    P.road([(10, 3), (14, 20), (30, 31)], 2.2, 118)      a path along points, so wide, a little uneven
    P.high(lambda x, y: ...)                             height in units (8 to a step, at most 2040) of the tile's south-west CORNER
    P.put(1276, 5, 9, rot=0, shape=10, plane=0, tag='')  one thing: an id of the game, or a name given by dye() or own()
    P.dye('roof', 24125, {10330: BLUE, 10316: DARK}, offset=-96)     the game's object, all its shapes, in other paints and higher (minus is up); the paints are those it SHOWS (after its own recolour)
    P.own('bell', piece, size=(2, 2), solid=True)        a Piece / Mass / Model of ours as a thing. shape=0 a wall, 4 on a wall, 22 on the floor; clip=folder of a compiled clip
    P.house('inn', (8, 12, 16, 19), 'falador', storeys=1, doors=[(12, 12, 's')], floor=4, roof='slate', windows=2)     x0, y0, x1, y1 are its first and last tiles, walls stand on them; tag = its name
    P.wall('falcastle', [(3, 6), (28, 6)], side='s', storeys=1)      a run of wall along tiles on one side of them
    P.scatter([1276, 1278], lambda x, y: .., one_in=9, seed=1, size=2)        things strewn where nothing stands; P.dress('green') tufts on the grass and worn earth on the stone
    P.npc(id_or_figure_folder, x, y, angle=0, clip=None) P.player(x, y, items, angle)       0 looks south, 512 west, 1024 north, 1536 east
    P.shot('gate', eye=(32.5, -9, 420), look=(32.5, 12, 260), open=['inn'], hide=[], canvas=(608, 334), zoom=1)     heights are absolute (0 is height 0 of the map), focal 256 as a player's window
    pics = P.stills(['gate'])  ->  {name: image}         open: houses whose roof and upper storeys are taken off, as when one is inside.  P.map('plan.png') draws the plan with every camera
    P.scene(open=[]) -> stage.Scene                      for films: add walk / seq lines; P.X, P.Y is the world tile of 0,0; P.cam(eye, look) gives the words `cam=.. focal=..` of a render line
    P.write(DEST)                                        map squares for a server (osrskit.mapout.Map); the numbers of our own things are the scene's

Checks itself: two standing things on one tile, a thing in a wall's slot twice, a shape a thing has no model for. All said once, at `scene`."""
import math, random, runpy
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from osrskit import scenery, stage, ground, config
from osrskit.asset import Asset, defined, game
from osrskit.overlay import Overlay

SIDES = {'w': (0, (-1, 0)), 'n': (1, (0, 1)), 'e': (2, (1, 0)), 's': (3, (0, -1))}
WALLKITS = {          # wall: an object with shapes 0 (straight), 2 (corner), and maybe 1, 3, 9. window, door: shape 0. top: what stands on the highest storey when there is no roof
    'falador': dict(wall=23994, window=23995, door=24051, top=None),
    'falcastle': dict(wall=24175, window=None, door=24058, top=24191),
}
ROOFKITS = {'slate': (24125, {}, 96), 'blueslate': (31604, {}, 128), 'thatch': (23760, {}, 96), 'greyslate': (15552, {}, 96)}          # kit id with shapes 12, 16, 17, 18, 21; paints; how much higher the next ring stands. slate is Falador's red one: a TEXTURE, no paint changes it. blueslate is the Myths' Guild's, plain paints
KITS = WALLKITS


def one(u, *at):
    """A kit may name several pieces for a wall: one is taken by the place, always the same."""
    return u if not isinstance(u, (list, tuple)) else u[random.Random(repr(at)).randrange(len(u))]


def overhead(im, at, text, zoom=2.):
    """Words over a head, yellow with a black shadow, as the game has them."""
    from osrskit import ui; from osrskit.codec import ifdraw
    if at is None: return
    if '\n' in text:
        L = text.split('\n'); [overhead(im, (at[0], at[1] - (len(L) - 1 - i) * 14 * max(1, round(zoom))), q, zoom) for i, q in enumerate(L)]; return
    k = max(1, round(zoom)); f = ui.cache().font(ui.FONTS['b12']); full = 9 * len(text) + 8; h = f.ascent + 8; key = 0x010203
    def draw(c): r = ifdraw.Raster((full, h), key); ifdraw.draw_text(r, f, dict(colors=[c], transparency=0, text_shadow=False, line_height=h, text_alignment=(1, 1), text=text, if3=True), 0, 0, full, h); a = np.asarray(r.px).copy(); return Image.fromarray(a), Image.fromarray(((a != np.array([1, 2, 3])).any(2) * 255).astype(np.uint8))
    a, m = draw(0xffff00); b = m.getbbox() or (0, 0, full, h); cut = (max(0, b[0] - 1), 0, min(full, b[2] + 1), h); w = cut[2] - cut[0]          # the letters' own width: the longest line must stay inside the picture
    if w * k > im.width - 6: k = max(1, (im.width - 6) // w)
    x, y = round(at[0] - w * k / 2), round(at[1] - h * k)
    x = max(2, min(im.width - w * k - 2, x)); y = max(2, y)
    for c, o in ((0x000001, k), (0xffff00, 0)): a, m = (q.crop(cut) for q in draw(c)); im.paste(a.resize((w * k, h * k), 0), (x + o, y + o), m.resize((w * k, h * k), 0))


class Row(int):
    plane = 0


# what each overlay shape of the game fills of its tile, four by four from the north-west (the client's own small map draws it so); turned clockwise by `turn`
FILL = ['1111111111111111', '1000110011101111', '1100110010001000', '0011001100010001', '0111011111111111', '1110111011111111', '1100110011001100', '0000000010001100', '1111111101110011', '1111110010001000', '0000001101110111', '0000000001101111']
def _turned():
    out = []
    for k, w in enumerate(FILL):
        a = np.array([int(c) for c in w]).reshape(4, 4)
        for r in range(4 if k else 1): out.append((k, r, np.rot90(a, -r)))
    return out
FILLS = _turned()
def cut(f, span):
    """{tile: (shape, turn)} for an outline f(px, py): on every tile of the edge the game's overlay shape that comes nearest to it AND meets its neighbours, so straight ways at any angle and round places have no steps and no teeth."""
    A, C = {}, {}; n = 3
    for x, y in span:
        q = [f(x + i, y + j) for i in (.02, .34, .66, .98) for j in (.02, .34, .66, .98)]
        if not any(q): continue
        if all(q): A[x, y] = np.ones((4, 4)); C[x, y] = [(0., 0, 0, FILLS[0][2])]; continue
        a = np.array([[sum(f(x + (i + (p + .5) / n) / 4, y + 1 - (j + (r + .5) / n) / 4) for p in range(n) for r in range(n)) / n / n for i in range(4)] for j in range(4)], float); A[x, y] = a
        C[x, y] = sorted([(float(np.abs(m - a).sum()), k, r, m) for k, r, m in FILLS] + [(float(a.sum()), None, 0, np.zeros((4, 4), int))], key=lambda q: q[0])[:12]
    S = {q: c[0] for q, c in C.items()}; none = np.zeros((4, 4), int); side = (((-1, 0), lambda m: m[:, 0], lambda m: m[:, 3]), ((1, 0), lambda m: m[:, 3], lambda m: m[:, 0]), ((0, 1), lambda m: m[0], lambda m: m[3]), ((0, -1), lambda m: m[3], lambda m: m[0]))
    for _ in range(8):
        for q, c in C.items():
            if len(c) > 1: S[q] = min(c, key=lambda k: k[0] + .9 * sum(np.abs(mine(k[3]) - its(S[q[0] + d[0], q[1] + d[1]][3] if (q[0] + d[0], q[1] + d[1]) in S else none)).sum() for d, mine, its in side))
    return {q: (k[1], k[2]) for q, k in S.items() if k[1] is not None}


class Place:
    def __init__(s, w=64, h=64, light=None):
        s.w, s.h = w, h; s.under, s.floors, s._high, s.rows, s.actors, s.players, s.shots, s.things, s.houses, s.o = (lambda x, y: 48), [], (lambda x, y: 0), [], [], [], {}, {}, {}, None; s.extra = {}; s.taken = {}; s._told = set(); s.lines = []; s.up = {}; s.walks, s.turns, s.dyed = [], [], {}
        s.span = lambda: ((x, y) for x in range(w // 2 - 52, w // 2 + 52) for y in range(h // 2 - 52, h // 2 + 52))

    # ---- ground
    def ground(s, f): s.under = f if callable(f) else (lambda x, y: f)
    def high(s, f): s._high = f
    def lay(s, paint, f, hard=False, tag=None): s.floors.append((paint, f, hard, tag))
    def cut(s, paint, f):
        """A floor by its OUTLINE: f(x, y) at any point, not tile by tile; every tile on the edge gets the game's overlay shape that fits it best (`cut`). Lay it before the floors that lie on it."""
        L = cut(f, list(s.span())); g = lambda x, y: L.get((x, y)); h = lambda x, y: g(x, y) is not None and g(x, y)[0] == 0; h.shape = g; s.floors.append((paint, h, False, None)); return f
    def road(s, path, wide, paint, uneven=.35, seed=1, hard=False, soft=False):
        """A trodden or paved way through points, `wide` tiles; its edge strays by `uneven`. soft: over another floor its edge is cut along the tile too, and the GROUND paint shows in the cut: give the ground there nearly the colour of that floor."""
        N = random.Random(seed); a = [N.uniform(0, 6.28) for _ in range(3)]
        def f(x, y, P=[tuple(map(float, p)) for p in path]):
            x, y = x + .5, y + .5; d = 1e9
            for (p, q), (u, v) in zip(P, P[1:]):
                l = (u - p) ** 2 + (v - q) ** 2; t = max(0, min(1, ((x - p) * (u - p) + (y - q) * (v - q)) / l)) if l else 0; d = min(d, math.hypot(x - p - t * (u - p), y - q - t * (v - q)))
            return d < wide / 2 + uneven * (math.sin(x * .9 + a[0]) + math.sin(y * 1.1 + a[1])) / 2
        if hard or soft: s.lay(paint, f, hard, 'soft' if soft else None); return f
        s.cut(paint, lambda x, y: f(x - .5, y - .5)); return f          # by its outline: no steps along the tiles
    def at(s, x, y):
        """Height of the ground at a point, in units."""
        i, j = math.floor(x), math.floor(y); a, b = x - i, y - j; h = lambda p, q: 8 * round(s._high(p, q) / 8); return h(i, j) * (1 - a) * (1 - b) + h(i + 1, j) * a * (1 - b) + h(i, j + 1) * (1 - a) * b + h(i + 1, j + 1) * a * b
    def paved(s, x, y):
        """The floor over the ground at a tile, or None."""
        for paint, f, hard, tag in reversed(s.floors):
            if f(x, y): return paint
    def tile(s, x, y):
        u = s.under(x, y); u = u if isinstance(u, int) else u[min(len(u) - 1, int((math.sin(x * .31 + 1) + math.sin(y * .27 + x * .11) + .5 * math.sin(x * .13 - y * .41) + 2.5) / 5 * len(u)))]
        t = dict(under=u, high=max(0, s._high(x, y)))
        for paint, f, hard, tag in s.floors:
            if getattr(f, 'shape', None):
                if (c := f.shape(x, y)) and (c[0] == 0 or t.get('over') is None): t.update(over=paint, shape=c[0], turn=c[1])
            elif f(x, y): t.update(over=paint, shape=0, turn=0) if paint is not None else [t.pop(k, None) for k in ('over', 'shape', 'turn')]
            elif not hard and paint is not None and (c := ground.coast(lambda i, j: f(x + i, y + j), random.Random(f'{x} {y}').random())) and not (t.get('over') is not None and t.get('shape') == 0 and tag != 'soft'): t.update(over=paint, shape=c[0], turn=c[1])
        return t

    # ---- things
    def put(s, use, x, y, rot=0, shape=None, plane=0, tag=''): s.rows.append((use, x, y, rot, shape, plane, tag)); return s
    def dye(s, name, i, paints=None, offset=None, ambient=None):
        raw = game().configs(6)[i]; d = game().obj(i); assert raw[-1] == 0; b = bytearray(raw[:-1]); shown = [list(p) for p in d['recolor']]; paints = dict(paints or {}); seen = {p[1] for p in shown}
        pairs = [[a, paints.get(c, c)] for a, c in shown] + [[a, c] for a, c in paints.items()]          # both ways: the client may read a second list as more or as instead
        if pairs: b += bytes([40, len(pairs)]) + b''.join(int(v).to_bytes(2, 'big') for p in pairs for v in p)
        if offset is not None: b += bytes([71]) + (int(offset) & 65535).to_bytes(2, 'big')
        if ambient is not None: b += bytes([29, ambient & 255])
        s.things[name] = ('raw', bytes(b) + b'\0', d['size'], d['shapes'] or [10], name); s.dyed[name] = (i, pairs, offset, ambient); return name
    def own(s, name, m, size=(1, 1), shape=10, solid=True, clip=None, ambient=15, contrast=15, **spec):
        m = m.finish(quiet=True) if hasattr(m, 'finish') else m; s.things[name] = ('own', m.encode(), list(size), [0, 2] if shape == 0 else [shape], dict(ambient=ambient, contrast=contrast, solid=solid, clip=clip, **spec)); return name
    def folder(s, name, folder):
        """A finished piece: a folder with its asset.json."""
        a = Asset(folder); s.things[name] = ('asset', a, a.d.get('size', [1, 1]), [a.d.get('shape', 10)], None); return name

    def wall(s, kit, path, side, storeys=1, windows=0, gaps=(), tag='', battlement=True, base=0, window=None):
        """A run of wall on one side ('w' 'n' 'e' 's') of the tiles from path[0] to path[-1]. gaps: tiles left out. windows: every so many tiles one."""
        K = kit if isinstance(kit, dict) else WALLKITS[kit]; r = SIDES[side][0]; (a, b), (c, d) = path[0], path[-1]; n = max(abs(c - a), abs(d - b)); L = [(a + (c - a) * i // max(1, n), b + (d - b) * i // max(1, n)) for i in range(n + 1)]
        for z in range(base, base + storeys):
            for i, q in enumerate(L):
                if q in gaps and z == 0: continue
                s.put(one(K['window'] if windows and K.get('window') and i % windows == windows // 2 else K['wall'], *q, z), *q, r, 0, z, tag)
        if battlement and K.get('top'): [s.put(K['top'], *q, r, 0, base + storeys, tag) for q in L]
    def house(s, name, box, kit='falador', storeys=1, doors=(), floor=4, roof='slate', windows=3, rings=3, tag=None, flat=None, walls='wnes', upper=None):
        """doors: [(x, y, side)] a door there; (x, y, side, None) an open gap. roof: a kit of ROOFKITS, None: battlements if the kit has a top, else nothing. flat: paint of a flat roof walk or of the upper floors.
        rings: how many times the roof steps up before it goes flat. walls: the sides that stand (others open or belong to a neighbour)."""
        K = kit if isinstance(kit, dict) else WALLKITS[kit]; x0, y0, x1, y1 = box; tag = tag or name; s.houses[name] = dict(box=box, storeys=storeys); D = {(d[0], d[1], d[2]): (d[3] if len(d) > 3 else K['door']) for d in doors}; inside = lambda x, y: x0 <= x <= x1 and y0 <= y <= y1
        if floor is not None: s.lay(floor, inside, True, tag)
        corner = {(x0, y1): ('wn', 0), (x1, y1): ('ne', 1), (x1, y0): ('es', 2), (x0, y0): ('sw', 3)}
        K0 = K
        for z in range(storeys):
            done = set(); K = {**K0, **K0.get('upper', {})} if z else K0
            for (x, y), (c, r) in corner.items():
                if all(k in walls for k in c) and not any((x, y, k) in D and z == 0 for k in c): s.put(one(K['wall'], x, y, z), x, y, r, 2, z, tag if z else name); done |= {(x, y, k) for k in c}
            for k in walls:
                r = SIDES[k][0]; L = [(x0 if k == 'w' else x1, y) for y in range(y0, y1 + 1)] if k in 'we' else [(x, y0 if k == 's' else y1) for x in range(x0, x1 + 1)]
                for i, (x, y) in enumerate(L):
                    if (x, y, k) in done: continue
                    if z == 0 and (x, y, k) in D:
                        if D[x, y, k] is not None: s.put(D[x, y, k], x, y, r, 0, 0, name)
                        continue
                    w = windows and K.get('window') and i % windows == windows // 2; s.put(one(K['window'] if w else K['wall'], x, y, z, k), x, y, r, 0, z, name)
            if z and upper is not None: s.up.setdefault(name, []).append((z, inside, upper))
        K = K0
        if roof: s.roof(name, box, roof, storeys, rings)
        elif K.get('top'):
            for (x, y), (c, r) in corner.items(): s.put(K['top'], x, y, r, 2, storeys, name)
            for k in 'wnes':
                r = SIDES[k][0]; L = [(x0 if k == 'w' else x1, y) for y in range(y0 + 1, y1)] if k in 'we' else [(x, y0 if k == 's' else y1) for x in range(x0 + 1, x1)]; [s.put(K['top'], x, y, r, 0, storeys, name) for x, y in L]
            s.up.setdefault(name, []).append((storeys, inside, flat if flat is not None else floor))
    def roof(s, name, box, kit, z, rings=3, rise=None, eaves=True):
        """A hipped roof on a rectangle, as the game's own are put together: 12 a slope, 16 its corner, 17 the flat top, 18 the eave outside the wall and 21 its corner; each ring inward the same kit 96 higher."""
        i, paints, up = (*ROOFKITS[kit], 96)[:3]; rise = rise or up; x0, y0, x1, y1 = box; ids = []
        for k in range(rings + 1):
            n = f'{kit}+{k}'; s.things.get(n) or s.dye(n, i, paints, offset=-rise * k if k else None); ids.append(n)
        turn = {'e': 0, 's': 1, 'w': 2, 'n': 3}; cor = lambda a, b, c, d: [((c, b), 0), ((a, b), 1), ((a, d), 2), ((c, d), 3)]          # south-east 0, south-west 1, north-west 2, north-east 3
        if eaves:
            [s.put(ids[0], *q, r, 21, z, name) for q, r in cor(x0 - 1, y0 - 1, x1 + 1, y1 + 1)]
            for x in range(x0, x1 + 1): s.put(ids[0], x, y0 - 1, turn['s'], 18, z, name); s.put(ids[0], x, y1 + 1, turn['n'], 18, z, name)
            for y in range(y0, y1 + 1): s.put(ids[0], x0 - 1, y, turn['w'], 18, z, name); s.put(ids[0], x1 + 1, y, turn['e'], 18, z, name)
        k = 0
        while x0 <= x1 and y0 <= y1:
            if k >= rings or x0 == x1 or y0 == y1: [s.put(ids[max(0, k - 1)], x, y, 0, 17, z, name) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)]; break
            [s.put(ids[k], *q, r, 16, z, name) for q, r in cor(x0, y0, x1, y1)]
            for x in range(x0 + 1, x1): s.put(ids[k], x, y0, turn['s'], 12, z, name); s.put(ids[k], x, y1, turn['n'], 12, z, name)
            for y in range(y0 + 1, y1): s.put(ids[k], x0, y, turn['w'], 12, z, name); s.put(ids[k], x1, y, turn['e'], 12, z, name)
            x0, y0, x1, y1, k = x0 + 1, y0 + 1, x1 - 1, y1 - 1, k + 1

    def hang(s, use, box, sides='wnes', every=2, first=1, z=0, outside=True, inside=False, skip=(), tag=''):
        """Windows, banners, pictures on the walls of a box: a piece made for shape 4 or 5 (its back in the plane x = -64, its front to +x). outside: on the outer face (shape 4 on the next tile); inside: shape 5 on the wall's own tile. skip: (x, y, side) left out."""
        x0, y0, x1, y1 = box; back = {'w': 'e', 'e': 'w', 'n': 's', 's': 'n'}; n = 0
        for k in sides:
            r, (dx, dy) = SIDES[k]; L = [(x0 if k == 'w' else x1, y) for y in range(y0, y1 + 1)] if k in 'we' else [(x, y0 if k == 's' else y1) for x in range(x0, x1 + 1)]
            for i, (x, y) in enumerate(L):
                if i % every != first or (x, y, k) in skip: continue
                u = use(n) if callable(use) else use; n += 1
                if outside: s.put(u, x + dx, y + dy, SIDES[back[k]][0], 4, z, tag)
                if inside: s.put(u, x, y, r, 5, z, tag)
        return n

    def _size(s, use): return s.things[use][2] if isinstance(use, str) else game().obj(use)['size']
    def _shapes(s, use): return s.things[use][3] if isinstance(use, str) else (game().obj(use)['shapes'] or [10])
    def full(s):
        """Tiles on which something stands (plane 0) or a house lies."""
        out = set()
        for use, x, y, r, sh, z, _ in s.rows:
            sh = sh if sh is not None else s._shapes(use)[0]
            if z == 0 and sh in (10, 11): a, b = s._size(use); a, b = (a, b) if r % 2 == 0 else (b, a); out |= {(x + i, y + j) for i in range(a) for j in range(b)}
        return out | {(x, y) for h in s.houses.values() for x in range(h['box'][0], h['box'][2] + 1) for y in range(h['box'][1], h['box'][3] + 1)}
    def scatter(s, uses, where, one_in=9, seed=1, size=1, shape=None, bare=True, tag=''):
        """Strew things over tiles where(x, y); size: tiles kept free round each. bare: only where no floor lies."""
        N = random.Random(seed); F = s.full(); W = {(x, y) for u, x, y, r, sh, z, _ in s.rows if sh in (0, 1, 2, 3, 9) and z == 0}; T = [q for q in s.span() if where(*q)]; N.shuffle(T); n = 0; most = len(T) / one_in
        for x, y in T:
            if n >= most: break
            q = [(x + i, y + j) for i in range(size) for j in range(size)]
            if any(p in F or p in W or (bare and s.paved(*p) is not None) for p in q): continue
            s.put(N.choice(uses), x, y, N.randrange(4), shape, 0, tag); n += 1
            if shape != 22: F |= set(q)
        return n
    def dress(s, grass='green', stone='grey', tufted=.4, worn=.12, fringe=.25, seed=2, keep=lambda x, y: True, soils=None):
        """What makes a green a meadow and a pavement old (craft/room.md, "A paved yard"): tufts on the grass, worn earth on the stone, more along its edge."""
        N = random.Random(seed); F = s.full(); tufts, soil = ground.GRASS[grass][1], ground.STONE[stone][1]; used = {(x, y) for u, x, y, r, sh, z, _ in s.rows if sh == 22 and z == 0}; heaps = [(N.uniform(-20, s.w + 20), N.uniform(-20, s.h + 20)) for _ in range(260)]
        for x, y in s.span():
            if (x, y) in F or (x, y) in used or not keep(x, y): continue
            p = s.paved(x, y); r = N.random()
            if p is None:
                if tufts and r < tufted: s.put(tufts[0] if N.random() < .6 else N.choice(tufts), x, y, N.randrange(4), 22)
            elif soils is None or p in soils:
                edge = any(s.paved(x + i, y + j) is None for i, j in ground.SIDE.values()); near = min(math.hypot(x - a, y - b) for a, b in heaps) < 2.2
                if r < (fringe if edge else worn * (2.4 if near else .4)): s.put(soil[0] if N.random() < .6 else N.choice(soil), x, y, N.randrange(4), 22)

    # ---- people
    def npc(s, use, x, y, angle=0, clip=None, start=0, tag=''): s.actors.append((use, x, y, angle, clip, start, tag)); return f'n{len(s.actors)}'
    def walk(s, who, path, start=0, every=30, speed=1):
        """who: what npc() gave; path: the tiles one after another, each a NEIGHBOUR of the last (corners are filled in); every: cycles a tile, 30 is a walk."""
        x, y = s.actors[int(who[1:]) - 1][1:3]; L = []
        for u, v in path:
            while (x, y) != (u, v): x += (u > x) - (u < x); y += (v > y) - (v < y); L.append((x, y))
        s.walks.append((int(who[1:]) - 1, L, start, every, speed)); return start + len(L) * every
    def face(s, who, angle, cycle): s.turns.append((int(who[1:]) - 1, angle, cycle))
    def player(s, x, y, items='1127,1079,1333', angle=1024, gender=0): s.players.append((x, y, items, angle, gender)); return f'p{len(s.players)}'

    # ---- into the client
    def _build(s, open=(), hide=()):
        from osrskit import overlay
        o = Overlay(); ids = {}; clips = {}
        for n, (kind, b, size, shapes, spec) in s.things.items():
            if not any(r[0] == n for r in s.rows): continue
            if kind == 'raw': i = o._id('object'); o.objects[i] = b
            elif kind == 'asset': i, clips[n] = b.place(o)
            else:
                d = dict(name=n, models=[0], size=size, interactive=0, **{k: v for k, v in spec.items() if k not in ('clip', 'through')}); sh = shapes[0]
                if spec.get('clip'): o._n['seq'] += 1; d['anim'] = o.sequence(o._n['seq'] - 1, spec['clip']) if not isinstance(spec['clip'], int) else spec['clip']
                m = o.model(b); d['models'], d['shapes'] = ([m, m], [0, 2]) if sh == 0 else ([m], [defined(sh)] if defined(sh) != 10 else None); i = o.object(d)
            ids[n] = i
        s.ids = ids; who = {}; s.cast = []
        for use, x, y, a, clip, start, tag in s.actors:
            if not isinstance(use, int) and use not in who:          # (folder, clip): somebody whose stand is another clip: he sits, kneels, stoops for good (a clip played once ends, and he stands up)
                A = Asset(use[0] if isinstance(use, tuple) else use)
                if isinstance(use, tuple): stance = use[1]; A.d['clips'] = {**A.d['clips'], 'idle': A.d['clips'].get(stance, stance)}
                who[use] = A.place(o)
            nid, c = (use, {}) if isinstance(use, int) else who[use]; get = lambda q: c.get(q) if isinstance(q, str) else q
            s.cast.append((nid, x, y, a, [(get(q), k) for q, k in clip] if isinstance(clip, (list, tuple)) else [(get(clip), start)] if clip is not None else [], start, tag))
        return o
    def _check(s):
        say = lambda t: t in s._told or (s._told.add(t), print(t)); slot = defaultdict(list)
        for use, x, y, r, sh, z, tag in s.rows:
            has = s._shapes(use); sh = sh if sh is not None else has[0]
            if defined(sh) not in has and sh not in has: say(f'NOT DRAWN: {use} has no shape {sh}, only {sorted(set(has))}')
            if sh in (10, 11): a, b = s._size(use); a, b = (a, b) if r % 2 == 0 else (b, a); [slot[x + i, y + j, z, 'standing'].append(use) for i in range(a) for j in range(b)]
            elif sh in (0, 1, 2, 3, 9): slot[x, y, z, 'wall'].append(use)
            elif sh == 22: slot[x, y, z, 'floor'].append(use)
        n = Counter(); first = {}
        for (x, y, z, k), L in slot.items():
            if len(L) > (1 if k != 'standing' else 1): c = (k, *sorted(set(map(str, L)))[:2]); n[c] += 1; first.setdefault(c, (x, y, z))
        for c, k in n.most_common(14): say(f'CLASH ({c[0]}) {" and ".join(c[1:])}: {k} tile(s), first {first[c]}')
    def scene(s, open=(), hide=(), cast=None):
        """open: houses seen from inside (their upper storeys and roofs away). hide: tags left out altogether, people too. cast: only people with these tags."""
        s._check(); o = s._build(open, hide); rows = []
        def tile(x, y): return s.tile(x, y)
        L = scenery.Land(o, tile, (s.w, s.h)); s.X, s.Y = L.x, L.y
        for use, x, y, r, sh, z, tag in s.rows:
            if tag in hide or z and tag in open: continue
            i = Row(s.ids[use] if isinstance(use, str) else use); i.plane = z; rows.append((i, L.x + x, L.y + y, sh if sh is not None else s._shapes(use)[0], r))
        for z in (1, 2, 3):
            for x, y in s.span(): L.T[L.x + x, L.y + y, z] = dict(flags=8)          # 8: this storey is seen from the ground, whatever storey one stands on
        for n, F in s.up.items():
            if n in open or n in hide: continue
            for z, f, paint in F: [L.T[L.x + x, L.y + y, z].update(over=paint) for x, y in s.span() if f(x, y) and z < 4]
        L.rows = rows; g = L.scene((s.w, s.h)); s.seen = {}
        for k, (nid, x, y, a, q, st, tag) in enumerate(s.cast):
            if tag and tag in hide or cast is not None and tag not in cast: continue
            g.add(f'npc {nid} {L.x + x} {L.y + y} {a}' + ''.join(f' seq={u}@{v}' for u, v in q if u is not None)); s.seen[k] = f'n{len(s.seen) + 1}'
        for k, W, start, every, speed in s.walks:
            if k in s.seen: [g.add(f'walk {s.seen[k]} {L.x + x} {L.y + y} {start + i * every} {speed}') for i, (x, y) in enumerate(W)]
        for k, a, c in s.turns:
            if k in s.seen: g.add(f'face {s.seen[k]} {a} {c}')
        for x, y, it, a, ge in s.players: g.add(f'player {L.x + x} {L.y + y} {ge} {a} {it} stand=808 walk=819')
        for l in s.lines: g.add(l)
        return g
    def cam(s, eye, look, zoom=1., canvas=(608, 334)):
        """The words of a render line for an eye and a point looked at, (x, y in tiles, absolute height in units)."""
        lx = min(max(look[0], s.w // 2 - 50), s.w // 2 + 50); ly = min(max(look[1], s.h // 2 - 50), s.h // 2 + 50); f = 1. if (lx, ly) == (look[0], look[1]) else 1.
        dx, dy = (eye[0] - lx) * 128, (eye[1] - ly) * 128; yaw = math.atan2(dx, -dy); d = max(1., math.hypot(dx, dy)); up = look[2] - s.at(lx, ly)
        return [f'cam={s.X + lx:.4f},{s.Y + ly:.4f},{yaw * 16384 / math.tau:.3f},{d:.3f},{eye[2] - look[2]:.3f},{up:.3f}', f'focal={256 * zoom:g}', f'size={round(canvas[0] * zoom)},{round(canvas[1] * zoom)}']
    def shot(s, name, eye, look, open=(), hide=(), canvas=(608, 334), zoom=1., at=1, cast=None, **film):
        """film: eye2, look2 (where the camera is at the end), secs, line (the narration), ease, run (the part of the time after which the camera has arrived), say=[(who, text, from, to)] words over a head."""
        s.shots[name] = dict(eye=eye, look=look, open=tuple(open), hide=tuple(hide), canvas=canvas, zoom=zoom, at=at, cast=cast and tuple(cast), **film)
    def stills(s, names=None, zoom=None):
        """One loading for all shots that have the same houses open."""
        groups = defaultdict(list); out = {}
        for n in names or s.shots: q = s.shots[n]; groups[q['open'], q['hide'], q['cast']].append(n)
        for (op, hd, ca), L in groups.items():
            g = s.scene(op, hd, ca)
            for n in L: q = s.shots[n]; e, l = s.view(q, q['at'] / 50 / q['secs'] if q.get('secs') else 0); g.shots.append((n, [q['at']], s.cam(e, l, zoom or q['zoom'], q['canvas'])))
            r = g.run(); out.update({n: r[n][s.shots[n]['at']] for n in L})
        return out

    # ---- the film
    def view(s, q, f):
        f = max(0, min(1, f / q.get('run', 1))); f = f * f * (3 - 2 * f) if q.get('ease', True) else f; mix = lambda a, b: tuple(u + (v - u) * f for u, v in zip(a, b)); return mix(q['eye'], q.get('eye2', q['eye'])), mix(q['look'], q.get('look2', q['look']))
    def spot(s, q, f, at, zoom, canvas):
        """Where a point (x, y in tiles, height) falls in the picture: (px, py) or None behind the camera."""
        e, l = s.view(q, f); E, L_, A = (np.array((v[0] * 128, v[2], v[1] * 128), float) for v in (e, l, at)); d = L_ - E; d /= np.linalg.norm(d); r = np.cross((0, 1, 0), d); r /= np.linalg.norm(r); u = np.cross(d, r); v = A - E; z = v @ d
        return None if z < 20 else (canvas[0] * zoom / 2 + 256 * zoom * (v @ r) / z, canvas[1] * zoom / 2 - 256 * zoom * (v @ u) / z)
    def film(s, name, folder, zoom=2., step=4, chunk=60, fade=.7):
        """One shot with its camera run, its people and its line in the game's letters (shots.caption of shared/shots.py), a picture every `step` cycles as FOLDER/NAME/00000.jpg. What is there already is not drawn again. -> the pictures"""
        import sys; from osrskit.shots import caption
        q = s.shots[name]; n = round(q['secs'] * 50 / step); d = Path(folder) / name; d.mkdir(parents=True, exist_ok=True); files = [d / f'{i:05d}.jpg' for i in range(n)]; todo = [i for i in range(n) if not files[i].exists()]
        for a in range(0, len(todo), chunk):
            I = todo[a:a + chunk]; g = s.scene(q['open'], q['hide'], q['cast'])
            for i in I: e, l = s.view(q, i / max(1, n - 1)); g.shots.append((i, [i * step + 1], s.cam(e, l, zoom, q['canvas'])))
            r = g.run()
            for i in I:
                im = r[i][i * step + 1]; t = i * step / 50
                for at, text, t0, t1 in q.get('say', ()):
                    if t0 <= t < t1: overhead(im, s.spot(q, i / max(1, n - 1), at, zoom, q['canvas']), text, zoom)
                k = min(1., t / fade if fade else 1., (q['secs'] - t) / fade if fade else 1.); im = im if k >= 1 else Image.eval(im, lambda v, k=k: int(v * k)); caption(im, q.get('line', ''), bar=52).save(files[i], quality=93)
            print(name, I[-1] + 1, 'of', n, flush=True)
        return files

    # ---- walking
    def reach(s, start, doors=()):
        """Every tile one can walk to from `start` (plane 0): no wall between, nothing solid on it. doors: pairs of tiles joined by a stair. -> {tile: steps}"""
        from collections import deque
        F, W = set(), set()
        for use, x, y, r, sh, z, tag in s.rows:
            if z: continue
            sh = sh if sh is not None else s._shapes(use)[0]
            if sh in (10, 11):
                solid = s.things[use][4].get('solid', True) if isinstance(use, str) and s.things[use][0] == 'own' else game().obj(use)['interact'] != 0 if not isinstance(use, str) else True
                if solid: a, b = s._size(use); a, b = (a, b) if r % 2 == 0 else (b, a); F |= {(x + i, y + j) for i in range(a) for j in range(b)} - ({(x + i, y + j) for i, j in s.things[use][4].get('through', ())} if isinstance(use, str) and s.things[use][0] == 'own' else set())          # through: tiles of its footprint one walks under or through (rot 0)
            elif sh in (0, 2):
                for k in (r,) if sh == 0 else (r, (r + 1) % 4): dx, dy = ((-1, 0), (0, 1), (1, 0), (0, -1))[k]; W |= {((x, y), (x + dx, y + dy)), ((x + dx, y + dy), (x, y))}
        J = defaultdict(list); [(J[a].append(b), J[b].append(a)) for a, b in doors]; seen = {start: 0}; Q = deque([start]); span = set(s.span())
        while Q:
            q = Q.popleft()
            for n in [(q[0] + i, q[1] + j) for i, j in ((-1, 0), (0, 1), (1, 0), (0, -1)) if (q, (q[0] + i, q[1] + j)) not in W] + J[q]:
                if n in span and n not in F and n not in seen: seen[n] = seen[q] + 1; Q.append(n)
        return seen

    # ---- the plan
    def map(s, out, px=12, reach=20, names=None, colours=None):
        """The plan from above: floors, walls, houses by name, things, people, and every camera as an arrow."""
        W, H = (s.w + 2 * reach) * px, (s.h + 2 * reach) * px; im = Image.new('RGB', (W, H), (20, 20, 20)); d = ImageDraw.Draw(im); at = lambda x, y: ((x + reach) * px, H - (y + reach) * px)
        def col(kind, i):
            c, t = ground.paint(kind, i); return tuple(bytes.fromhex(c)) if c and t is None else (120, 96, 66) if kind == 'over' and i in (4, 51) else (96, 104, 120)
        for x, y in s.span():
            t = s.tile(x, y); a, b = at(x, y + 1); c = col('over', t['over']) if t.get('over') is not None and t.get('shape', 0) == 0 else col('under', t['under']); k = .75 + .5 * min(1, t['high'] / 640); d.rectangle((a, b, a + px - 1, b + px - 1), tuple(min(255, int(v * k)) for v in c))
        for use, x, y, r, sh, z, tag in s.rows:
            if z: continue
            sh = sh if sh is not None else s._shapes(use)[0]; a, b = at(x, y); L = [((a, b), (a, b - px)), ((a, b - px), (a + px, b - px)), ((a + px, b - px), (a + px, b)), ((a + px, b), (a, b))]
            if sh == 0: d.line(L[r], (250, 240, 200), 3)
            elif sh == 2: d.line(L[r], (250, 240, 200), 3); d.line(L[(r + 1) % 4], (250, 240, 200), 3)
            elif sh in (10, 11): p, q = s._size(use); p, q = (p, q) if r % 2 == 0 else (q, p); d.rectangle((a + 2, b - q * px + 2, a + p * px - 3, b - 3), outline=(255, 180, 60) if isinstance(use, str) else (150, 190, 110))
        for use, x, y, a, *_ in s.actors: q = at(x + .5, y + .5); d.ellipse((q[0] - 3, q[1] - 3, q[0] + 3, q[1] + 3), (255, 90, 90))
        for n, h in s.houses.items(): x0, y0, x1, y1 = h['box']; q = at(x0 + .5, (y0 + y1) / 2 + .8); d.text(q, n, (255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0))
        for n, q in s.shots.items(): e, l = q['eye'], q['look']; v = np.array((l[0] - e[0], l[1] - e[1]), float); v *= 3.5 / (np.linalg.norm(v) or 1); a, b = at(*e[:2]), at(e[0] + v[0], e[1] + v[1]); d.line((a, b), (255, 60, 255), 2); d.ellipse((a[0] - 5, a[1] - 5, a[0] + 5, a[1] + 5), (255, 60, 255)); d.text((a[0] + 7, a[1] - 6), str(n), (255, 200, 255), stroke_width=2, stroke_fill=(0, 0, 0))
        for x in range(0, s.w + 1, 8): d.text(at(x, -.2), str(x), (230, 230, 230)); d.text(at(-1.8, x + .5), str(x), (230, 230, 230))
        im.save(out); return out

    def write(s, dest, square=None):
        """Map squares for a server. NOT TRIED; a whole place with its things and people: bigserver.py."""
        from osrskit.mapout import Map
        s._build(); m = Map(); X, Y = (q * 64 for q in square) if square else scenery.free_region()
        for x, y in s.span(): m.tile(X + x, Y + y, **s.tile(x, y))
        for use, x, y, r, sh, z, tag in s.rows: m.put(s.ids[use] if isinstance(use, str) else use, X + x, Y + y, sh if sh is not None else s._shapes(use)[0], r, z)
        return m.write(dest)
