"""Interfaces: panels, boss HUDs, encounter screens. Look at real ones, build ours from the same parts, show every state in play, check, export.

    python osrs.py ui find hud                                 real interfaces by Jagex's internal name (--text WORDS: by what is written in them)
    python osrs.py ui study 303,596,437 study.png              real ones drawn exactly, at x1 and enlarged, with size, fonts, colours and parts
    python osrs.py ui sprites orb,arrow,1058-1072 out.png      the game's own small pictures by name or number, to build with
    python osrs.py ui build FOLDER                             run build.py: writes interface.json (every state)
    python osrs.py ui draw FOLDER [--only a,b] [--zoom 3]      all states side by side, at play size and enlarged: states.png
    python osrs.py ui board FOLDER [--state s] [--versus F,F]  over a real game picture beside real ones of the same job: board-play.png, board.png
    python osrs.py ui film FOLDER                              the fight as the player sees it, state after state: film.webp, film.png
    python osrs.py ui check FOLDER                             faults that show, faults a server cannot drive
    python osrs.py ui export FOLDER [OUT]                      the TSPS component file, and the calls that turn one state into the next

asset.json: {"name": "...", "kind": "interface", "build": "build.py",
  "peers": [596, {"id": 437}, {"bar": ["Cerberus", 412, 600]}],      real ones with the same job; "bar" is the live boss health bar (303) with these values
  "over": {"asset": "../pelagios", "clip": "call", "key": 3, "spot": "dungeon"},      the game behind it: one of our creatures, or {"npc": 5862}
  "draw": ["idle", "mid", "low"], "show": "mid",                      the states `draw` shows (default all) and the one on the board (default the last)
  "film": {"call": 5, "answer": 2},                                   ticks (0.6 s) each state is held; default 2 each
  "film_over": {"clips": [["call", 0], ["attack", 150]]}}             what the creature plays meanwhile, and from which cycle (30 to a tick)
build.py makes a tree of parts and saves one tree per state:

    from osrskit.ui import *
    def hud(hp, meter): return Hud(150, Col([Title('Pelagios'), Bar(hp, 600, name='hp'), Meter(meter, 10, name='reef')]))
    save(30960, full=hud(600, 0), low=hud(80, 9))

Parts: Label Title Bar Meter Drawing Orb Rect Well Box Icon Swap Pips Button IconButton Tabs Items Table | Col Row Grid Place Spacer | Hud Window. Each asks for
the room it needs and refuses less, so nothing overlaps or is cut. name= makes a part a server can drive: only text, place, colour and hidden can change."""
import hashlib, json, re, shutil, subprocess, tempfile
from functools import lru_cache
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from . import config, home
from .codec import ifcodec, ifdraw, ifparts as P
from .codec.ifparts import UIError, colour, COLOURS, FONTS, WELLS

VIEW = ifdraw.VIEW
BACK = 0x29251f


@lru_cache(maxsize=1)
def cache(): return ifcodec.Cache(config.maybe('cache242') or config.path('cache239'))


# ---------------------------------------------------------------- real interfaces
INK = {}


class Scene:
    """Components with the place each came to lie in the 512x334 game view."""

    def __init__(self, comps, lay=None, size=VIEW, source='ours'):
        self.comps, self.size, self.source = comps, size, source; self.lay = lay or ifdraw.layout(comps, size); self.by = {w['id']: w for w in comps}; self._ink = {}

    def draw(self, back=BACK, only=None):
        r = ifdraw.Raster(self.size if np.ndim(back) < 3 else back.shape[1::-1], back); self.missing = ifdraw.paint(cache(), self.comps, self.lay, r, only); return r.px

    def ink(self, i=None):
        """Which pixels a component (or the whole) puts down."""
        if i in self._ink: return self._ink[i]
        k = None if i is None else (repr(self.by[i]), repr(self.lay[i]))                    # most parts are the same in every state of a window: draw each once
        if k not in INK or k is None: o = None if i is None else [i]; INK[k] = (self.draw(0, o) != 0).any(2) | (self.draw(0xffffff, o) != 255).any(2)
        self._ink[i] = INK[k].copy()
        return self._ink[i]

    def box(self, i=None): return box_of(self.ink(i))

    def shown(self): return [i for i, p in self.lay.items() if not p['hidden'] and self.by[i]['kind'] in (3, 4, 5, 6, 9) and self.by[i].get('item', -1) == -1 and self.box(i)]


def box_of(m):
    y, x = np.nonzero(m); return (int(x.min()), int(y.min()), int(np.ptp(x)) + 1, int(np.ptp(y)) + 1) if len(x) else None


FRAME_SCRIPTS = {227: 'steel', 392: 'steel', 2413: 'steel', 2635: 'steel', 3737: 'steel', 703: 'stone', 991: 'thin', 92: 'dark bevel', 93: 'dark bevel', 3746: 'dark bevel', 5861: 'dark bevel', 97: 'light bevel', 714: 'lines'}


def _framed(comps, gid):
    """What the game's own frame scripts would add when the interface opens: they are known, so they can be drawn without running them."""
    lay = ifdraw.layout(comps); k = P.Parts(gid); k.comps = [None] * (max(w['file'] for w in comps) + 1)
    for w in comps:
        a = w['listeners'].get('onLoad') or [None]; f = FRAME_SCRIPTS.get(a[0]); W, H = lay[w['id']]['size']
        if not f or w['kind'] or a[1:2] != [-2147483645] or W < 12 or H < 12: continue
        if f == 'lines': k.two_tone(w['file'], 0, 0, W, H); continue
        t = next((x for x in a[2:] if isinstance(x, str)), None); top = a[0] in (227, 703)
        if a[0] != 991: k.well(w['file'], 'light' if f == 'light bevel' else 'plain', 1, 1, W - 2, H - 2)
        if top: k.text(w['file'], 6, 6, W - 12, 24, t or '', 'b12')
        k.frame(w['file'], f, W, H, **(dict(title=True, close=True) if top else {}))
        if t and a[0] == 3746: k.text(w['file'], 0, 0, W, H, t, 'p12', 0xffffff)
    return comps + [{**ifcodec.DEFAULTS, **c} for c in k.comps if c]


@lru_cache(maxsize=32)
def real(gid):
    """A real interface as the player sees it, where a saved state exists; else from the cache with its frames added."""
    d = config.maybe('ui_states'); f = next((p for p in ([*sorted((d / 'state242').glob(f'tsps-{gid}-hud5.jsonl')), d / f'state_modal/{gid}.jsonl', d / f'state/{gid}.jsonl'] if d else []) if p.exists()), None)
    if f is None and gid == 303: return live_bar('Moss giant', 34, 60)
    if f is None:
        try: comps = cache().interface(gid)
        except KeyError: raise SystemExit(f'no interface {gid}. `ui find WORDS` lists them.')
        return Scene(_framed([dict(w) for w in comps], gid), source='the cache, frames added, its other scripts not run')
    rows = [{**ifcodec.DEFAULTS, **json.loads(l)} for l in f.read_text().splitlines() if l.strip()]; by = {r['id']: r for r in rows}; keep = set()
    if rows and all(r['transparency'] > 239 for r in rows if r['kind'] in (3, 5)):
        for r in rows: r['transparency'] = 0                              # saved before it had faded in
    for r in rows:                                                       # the interface's own tree, out of the whole screen it was saved in
        if r['id'] == gid << 16 or r['parent'] in keep or (r['id'] >> 16 == gid and r['parent'] < 0): keep.add(r['id'])
    up = by.get(by[gid << 16]['parent']) if gid << 16 in by else None; dx, dy = up['abs'] if up else (0, 0); size = tuple(up['size']) if up else tuple(max(r['abs'][a] + r['size'][a] for r in rows if r['id'] in keep and r['parent'] < 0) for a in (0, 1))
    lay = {r['id']: dict(at=[r['abs'][0] - dx, r['abs'][1] - dy], size=r['size'], clip=[r['clip'][0] - dx, r['clip'][1] - dy, r['clip'][2] - dx, r['clip'][3] - dy], hidden=r['hidden'], parent=r['parent'] if r['parent'] in keep else None) for r in rows if r['id'] in keep}
    return Scene([r for r in rows if r['id'] in keep], lay, tuple(max(1, v) for v in size), 'saved from the running game' if 'state242' in str(f) or 'modal' in str(f) else "saved after the game's opening scripts")


def live_bar(title, now, top):
    """The real boss health display (303) with a name and values of your choice. The same pixels as the live game's."""
    k = P.Parts(303); r = k.layer(None, 0, 0, 0, 0, size_mode=[1, 1]); k.hp_hud(r, 2, 25, title, now, top); return Scene([{**ifcodec.DEFAULTS, **c} for c in k.comps], source='the live game, by its recipe')


def plain(t): return ' '.join(re.sub(r'<[^>]*>', ' ', t).split())


def name_of(gid): return cache().names().get(gid, ('?', {}))[0]


def find(words, text=False):
    n = cache().names(); out = []; t = words.lower().split()
    for g in cache().ids():
        c = cache().interface(g); s = ' '.join(plain(w['text']) + ' ' + ' '.join(str(x) for x in w['listeners'].get('onLoad', ()) if isinstance(x, str)) for w in c) if text else name_of(g) + ' ' + ' '.join(n.get(g, ('', {}))[1].values()) * (len(t) > 1)
        if all(x in s.lower() for x in t): out.append((g, name_of(g), len(c), next((x[:60] for x in (plain(w['text']) for w in c) if len(x) > 2), '')))
    return out


def facts(s):
    """What a picture is made of, in words: size, place, letters, colours, parts."""
    from .codec.ifcheck import boxes
    b = s.box(); by, L = s.by, [f'draws nothing in this state ({s.source})'] if not b else [f'{b[2]}x{b[3]} at ({b[0]}, {b[1]}) of {s.size[0]}x{s.size[1]}; {s.source}']
    if not b: return L
    fonts, cols, bars, spr = {}, {}, {}, {}; fr = boxes(s); inside = {i for f in fr for i in f['parts']}
    for i in s.shown():
        w = by[i]; k = w['kind']; c = w['colors'][0] & 0xffffff; n = P.NAME.get(c, f'{c:06x}')
        if k == 4: f = next((a for a, v in FONTS.items() if v == w['font']), w['font']); fonts[f'{f} {n}'] = fonts.get(f'{f} {n}', 0) + 1
        elif k == 3: x = s.box(i); t = f'{n} {x[2]}x{x[3]}' + ('' if w['filled'] else ' line') + (f' see-through {w["transparency"]}' if w['transparency'] else ''); bars[t] = bars.get(t, 0) + 1
        elif k == 5 and i not in inside: q = w['sprites'][0]; t = f'{q} {cache().sprite_names().get(q, "").split(",")[0]}' + (f' {w["size"][0]}x{w["size"][1]}' if 'size' in w else ''); spr[t] = spr.get(t, 0) + 1
    top = lambda d, n: ', '.join(f'{k}' + (f' ({v})' if v > 1 else '') for k, v in sorted(d.items(), key=lambda q: -q[1])[:n]) + (f', {len(d) - n} more' if len(d) > n else '')
    for t, d, n in (('text', fonts, 8), ('rectangles', bars, 9), ('sprites', spr, 9)): L += [f'{t}: {top(d, n)}'] if d else []
    if fr: L.append('frames: ' + ', '.join(f'{f["family"]} {f["box"][2]}x{f["box"][3]}' for f in fr[:8]))
    if s.missing: L.append('not drawn: ' + ', '.join(sorted({w for _, w in s.missing})[:6]) + f' ({len(s.missing)})')
    return L


def crop(px, b, pad=4): return Image.fromarray(px[max(b[1] - pad, 0):b[1] + b[3] + pad, max(b[0] - pad, 0):b[0] + b[2] + pad])


def big(im, z): return im.resize((im.width * z, im.height * z), 0)


def study(ids, out, zoom=3):
    from . import stage
    rows, lab = [], []
    for g in ids:
        s = real(g); px = s.draw(); b = s.box(); print(f'\n{g} {name_of(g)}\n  ' + '\n  '.join(facts(s)))
        if b: im = crop(px, b); rows.append([im, big(im, zoom if im.width < 330 else 2)]); lab.append(f'{g}\n{name_of(g)[:18]}')
    if rows: stage.grid(rows, out, lab, ['x1', 'enlarged']); print('\npicture:', out)


def sprites(words, out):
    """The game's own small pictures by name (or number, or FROM-TO), to choose parts from."""
    n = cache().sprite_names(); have = cache().c.reference(8)['groups']; ids = []
    for w in words: ids += list(range(int(w.split('-')[0]), int(w.split('-')[-1]) + 1)) if w.replace('-', '').isdigit() else [i for i, x in n.items() if w in x.lower() and i in have]
    cells = []
    for i in list(dict.fromkeys(ids))[:140]:
        try: q = cache().sprite(i)
        except KeyError: continue
        if q.width > 100 or not q.width * q.height: continue
        r = ifdraw.Raster((q.width, q.height), 0x3e3529); ifdraw.draw_sprite(r, q, ifcodec.DEFAULTS, 0, 0, q.width, q.height, 255); cells.append((i, n.get(i, '?'), q, Image.fromarray(r.px)))
    if not cells: raise SystemExit('no such sprite')
    W = 12; o = Image.new('RGB', (W * 104, -(-len(cells) // W) * 104), (24, 25, 29)); d = ImageDraw.Draw(o)
    for k, (i, t, q, im) in enumerate(cells):
        x, y = k % W * 104, k // W * 104; o.paste(big(im, 2 if q.width <= 50 and q.height <= 40 else 1), (x + 2, y + 24)); d.text((x + 2, y), f'{i} {q.width}x{q.height}\n{t[:16]}', fill=(235, 235, 180))
    o.save(out); print(f'{len(cells)} sprites: {out}')


# ---------------------------------------------------------------- the tree of parts
class Node:
    """A part that knows how much room it needs (size) and puts its components down (put). grow: its share of the room left over."""
    grow = 0

    def size(self): return 0, 0

    def fit(self, w, h):
        n = self.size()
        if n[0] > w or n[1] > h: raise UIError(f'{self!r} needs {n[0]}x{n[1]}, has {w}x{h}')

    def __repr__(self): return type(self).__name__ + (f' {self.name!r}' if getattr(self, 'name', None) else '')


def letters(text, font='p12', line=0):
    """(w, h) of a text with its shadow; lines at <br>."""
    f = cache().font(FONTS[font]); L = text.split('<br>'); return max(ifdraw.width(f, t) for t in L) + 1, f.up + f.down + (len(L) - 1) * (line or f.ascent)


class Spacer(Node):
    def __init__(self, w=0, h=0, grow=0): self.w, self.h, self.grow = w, h, grow

    def size(self): return self.w, self.h

    def put(self, k, up, x, y, w, h): pass


class Label(Node):
    """Text. font p11 p12 b12 q8. align left centre right, valign top centre bottom. room: the longest text it will ever hold, so no state is cut.
    One part in another colour: 'Points: <col=ffffff>12</col>'."""

    def __init__(self, text, font='p12', color='orange', align='centre', valign='centre', room=None, line=0, name=None, grow=0, hidden=False):
        if font not in FONTS: raise UIError(f'font {font!r}: p11, p12, b12 or q8')
        self.text, self.font, self.c, self.room, self.line, self.name, self.grow, self.hidden = text, font, colour(color), room, line, name, grow, hidden
        self.al = dict(left=0, centre=1, right=2)[align], dict(top=0, centre=1, bottom=2)[valign]

    def __repr__(self): return f'Label {plain(self.text)!r}'

    def size(self): a, b = letters(self.text, self.font, self.line), letters(self.room or self.text, self.font, self.line); return max(a[0], b[0]), max(a[1], b[1])

    def put(self, k, up, x, y, w, h): self.fit(w, h); k.text(up, x, y, w, h, self.text, self.font, self.c, self.al, self.line, self.name, hidden=self.hidden)


class Title(Label):
    """A boss's name as the live bar writes it."""

    def __init__(self, text, name=None, **k): super().__init__(text, 'p11', 'orange', name=name, **k)

    def size(self): return letters(self.text, 'p11')[0], 14


class Rect(Node):
    """A plain rectangle or its outline. For bars, marks and lines, never for a surface: those are wells."""

    def __init__(self, w, h, color, filled=True, name=None, hidden=False, see=0): self.w, self.h, self.c, self.filled, self.name, self.hidden, self.see = w, h, colour(color), filled, name, hidden, see

    def size(self): return self.w, self.h

    def put(self, k, up, x, y, w, h): k.rect(up, x, y, self.w or w, self.h or h, self.c, self.filled, self.name, hidden=self.hidden, transparency=self.see)


class Icon(Node):
    """One of the game's own sprites at its own size, or stretched to w, h. angle: 65536 to a circle. flip: mirrored."""

    def __init__(self, sid, w=None, h=None, name=None, hidden=False, flip=False, angle=0, see=0):
        if not isinstance(sid, int): raise UIError(f'Icon takes the number of a sprite, not {sid!r}: ui sprites WORD finds them; a thing of ours is a Slot(folder)')
        s = cache().sprite(sid); self.sid, self.w, self.h, self.name, self.hidden, self.kw = sid, w or s.width, h or s.height, name, hidden, dict(flip_h=flip, sprite_angle=angle, transparency=see)

    def __repr__(self): return f'Icon {self.sid}'

    def size(self): return self.w, self.h

    def put(self, k, up, x, y, w, h): k.sprite(up, self.sid, x + (w - self.w) // 2, y + (h - self.h) // 2, self.w, self.h, False, self.name, hidden=self.hidden, **self.kw)


class Drawing(Node):
    """A low-poly model lying in the interface, as the game's chests, maps, notes, clocks and machines do. what: a .bin of ours beside build.py, or a model of the game by number. It is centred in w x h and not cut by them,
    only by the layer round it. pose: offset x, y; turn x, z, y (2048 to a circle); zoom. A picture drawn flat (x across, y down, front toward -z) at 4 units to a pixel wants zoom 2048 (512 / zoom pixels to a unit). A server can hide it, move it, not redraw it."""

    def __init__(self, what, w, h, pose=(0, 0, 0, 0, 0, 2048), name=None, hidden=False): self.what, self.w, self.h, self.pose, self.name, self.hidden = what, w, h, list(pose), name, hidden

    def __repr__(self): return f'Drawing {self.what}'

    def size(self): return self.w, self.h

    def put(self, k, up, x, y, w, h):
        own = k.__dict__.setdefault('own', {}); i = self.what if isinstance(self.what, int) else own.setdefault(self.what, 1013000 + (k.group - 30000) * 100 + len(own)); k.add(6, up, x + (w - self.w) // 2, y + (h - self.h) // 2, self.w, self.h, self.name, models=[i, -1], pose=self.pose, hidden=self.hidden)


class Bar(Node):
    """The game's boss health bar, 21 high. label=False: without its numbers. Named, a server can move it."""

    def __init__(self, now, top, w=0, name='hp', base='hud_red', fill='hud_green', label=True, grow=0): self.v, self.w, self.name, self.c, self.label, self.grow = (now, top), w, name, (colour(base), colour(fill)), label, grow

    def size(self): return max(self.w, letters(f'{self.v[1]} / {self.v[1]}', 'p11')[0] + 8 if self.label else 20), 21

    def put(self, k, up, x, y, w, h): self.fit(w, h); k.hp_bar(up, x, y, w, *self.v, *self.c, self.label, self.name)


class Meter(Node):
    """A thin meter, 11 high, as the Nightmare's totems have it: black rim, dark yellow, lit yellow."""

    def __init__(self, now, top, w=30, name=None, base='meter_dark', fill='meter', h=11, grow=0): self.v, self.w, self.name, self.c, self.h, self.grow = (now, top), w, name, (colour(base), colour(fill)), h, grow

    def size(self): return self.w, self.h

    def put(self, k, up, x, y, w, h):
        self.fit(w, h); y += (h - self.h) // 2; W = w - 2; k.rect(up, x, y, w, self.h, COLOURS['frame'], False); i = k.layer(up, x + 1, y + 1, W, self.h - 2)
        k.rect(i, 0, 0, W, self.h - 2, self.c[0]); k.rect(i, W * self.v[0] // self.v[1] - W, 0, W, self.h - 2, self.c[1], name=self.name and f'{self.name}.fill')


class Swap(Node):
    """Several parts in one place, one of them shown: how a picture changes, since a server can show and hide but not exchange a sprite."""

    def __init__(self, name, parts, on=None): self.name, self.parts, self.on = name, parts, on

    def size(self): s = [p.size() for p in self.parts.values()]; return max(a for a, _ in s), max(b for _, b in s)

    def put(self, k, up, x, y, w, h):
        for n, p in self.parts.items(): p.put(k, k.layer(up, x, y, w, h, f'{self.name}.{n}', hidden=n != self.on), 0, 0, w, h)


class Orb(Node):
    """A round glass that fills from below, as the health and prayer orbs do. full, empty: orb sprites; ring: the rim of the raid party orbs."""

    def __init__(self, level, name=None, full=1065, empty=1059, ring=2138): self.level, self.name, self.s = level, name, (full, empty, ring)

    def size(self): return (34, 34) if self.s[2] else (26, 26)

    def put(self, k, up, x, y, w, h):
        W, H = self.size(); x += (w - W) // 2; y += (h - H) // 2; o = (W - 26) // 2; d = round(26 * self.level); n = self.name
        if self.s[2]: k.sprite(up, self.s[2], x, y, 34, 34, False)
        i = k.layer(up, x + o, y + o, 26, 26); k.sprite(i, self.s[0], 0, 0, 26, 26, False); c = k.layer(i, 0, -d, 26, 26, n and f'{n}.cover'); k.sprite(c, self.s[1], 0, d, 26, 26, False, n and f'{n}.dark')


class Pips(Node):
    """A row (or column) of small lights, each on or off: the game's own 12x12 pips. lit: how many, or a list of 0 and 1."""

    def __init__(self, lit, n=None, name='pip', gap=1, down=False, off=6787, on=6788):
        self.lit = [i < lit for i in range(n)] if isinstance(lit, int) else list(lit); self.name, self.gap, self.down, self.s = name, gap, down, (off, on)

    def size(self): s = cache().sprite(self.s[0]); n = len(self.lit); a = n * (s.height if self.down else s.width) + (n - 1) * self.gap; return (s.width, a) if self.down else (a, s.height)

    def put(self, k, up, x, y, w, h):
        self.fit(w, h); s = cache().sprite(self.s[0]); W, H = self.size(); x += (w - W) // 2; y += (h - H) // 2
        for i, on in enumerate(self.lit):
            X, Y = (x, y + i * (s.height + self.gap)) if self.down else (x + i * (s.width + self.gap), y)
            k.sprite(up, self.s[0], X, Y, s.width, s.height, False); k.sprite(up, self.s[1], X, Y, s.width, s.height, False, f'{self.name}{i}' if len(self.lit) > 1 else self.name, hidden=not on)


# ---------------------------------------------------------------- putting parts together
class Col(Node):
    """Parts one under the other. gap between them, pad (left, top, right, bottom), align stretch start centre end. A part with grow takes the room left."""
    ax = 1

    def __init__(self, parts, gap=2, pad=(0, 0, 0, 0), align='stretch', grow=0, name=None, hidden=False):
        self.parts, self.gap, self.pad, self.align, self.grow, self.name, self.hidden = [p for p in parts if p], gap, pad, align, grow, name, hidden

    def size(self):
        s = [p.size() for p in self.parts]; a = self.ax; l, t, r, b = self.pad; m, c = sum(q[a] for q in s) + self.gap * max(len(s) - 1, 0), max((q[1 - a] for q in s), default=0)
        return (c + l + r, m + t + b) if a else (m + l + r, c + t + b)

    def put(self, k, up, x, y, w, h):
        self.fit(w, h)
        if self.name or self.hidden: up = k.layer(up, x, y, w, h, self.name, hidden=self.hidden); x = y = 0
        l, t, r, b = self.pad; a = self.ax; o, room = [x + l, y + t], [w - l - r, h - t - b]; s = [p.size() for p in self.parts]
        left = room[a] - sum(q[a] for q in s) - self.gap * max(len(s) - 1, 0); g = sum(p.grow for p in self.parts)
        for p, q in zip(self.parts, s):
            n = q[a]
            if p.grow: e = left * p.grow // g; left -= e; g -= p.grow; n += e
            c = room[1 - a] if self.align == 'stretch' else q[1 - a]; d = {'centre': (room[1 - a] - c) // 2, 'end': room[1 - a] - c}.get(self.align, 0)
            at, sz = list(o), [0, 0]; at[1 - a] += d; sz[a], sz[1 - a] = n, c; p.put(k, up, *at, *sz); o[a] += n + self.gap


class Row(Col):
    """Parts side by side."""
    ax = 0


class Grid(Node):
    """Parts in rows of `cols`, all cells as large as the largest."""

    def __init__(self, parts, cols, gap=(4, 4), grow=0): self.parts, self.cols, self.gap, self.grow = list(parts), cols, gap, grow

    def cell(self): s = [p.size() for p in self.parts]; return max(a for a, _ in s), max(b for _, b in s)

    def size(self): w, h = self.cell(); n = -(-len(self.parts) // self.cols); return self.cols * (w + self.gap[0]) - self.gap[0], n * (h + self.gap[1]) - self.gap[1]

    def put(self, k, up, x, y, w, h):
        self.fit(w, h); W, H = self.cell()
        for i, p in enumerate(self.parts): p.put(k, up, x + i % self.cols * (W + self.gap[0]), y + i // self.cols * (H + self.gap[1]), W, H)


class Place(Node):
    """Parts at places of your own: [(x, y, part)] or [(x, y, w, h, part)], later ones over earlier ones. Its corner cuts what hangs out."""

    def __init__(self, w, h, parts, name=None, hidden=False, grow=0): self.w, self.h, self.parts, self.name, self.hidden, self.grow = w, h, parts, name, hidden, grow

    def size(self): return self.w, self.h

    def put(self, k, up, x, y, w, h):
        self.fit(w, h); up = k.layer(up, x, y, w, h, self.name, hidden=self.hidden)
        for q in self.parts: p = q[-1]; p.put(k, up, q[0], q[1], *(q[2:4] if len(q) == 5 else p.size()))


class Well(Node):
    """A tiled lining: plain, dark, light, beige. see: 0, or 100 to 150 to let the fight through."""

    def __init__(self, kind='dark', inner=None, pad=(0, 0, 0, 0), w=0, h=0, see=0, grow=0): self.kind, self.inner, self.pad, self.w, self.h, self.see, self.grow = kind, inner, pad, w, h, see, grow

    def size(self): w, h = self.inner.size() if self.inner else (0, 0); p = self.pad; return max(self.w, w + p[0] + p[2]), max(self.h, h + p[1] + p[3])

    def fill(self, k, up, w, h):
        if self.inner: p = self.pad; self.inner.put(k, up, p[0], p[1], w - p[0] - p[2], h - p[1] - p[3])

    def put(self, k, up, x, y, w, h): self.fit(w, h); up = k.layer(up, x, y, w, h); k.well(up, self.kind, 0, 0, w, h, transparency=self.see); self.fill(k, up, w, h)


class Box(Well):
    """A framed box: steel, stone, thin (band: row of the heading line), dark bevel, medium bevel, light bevel, beige bevel, grey tile, red tile, two-tone, hud (the live boss bar's
    black line round a dark well).
    well: True for the family's own lining, a kind, or False. action: what a click on it is called."""

    def __init__(self, family, inner=None, pad=(6, 6, 6, 6), w=0, h=0, well=True, band=None, action=None, name=None, grow=0):
        super().__init__(None, inner, pad, w, h, grow=grow); self.f, self.well, self.band, self.action, self.name = family, well, band, action, name

    def put(self, k, up, x, y, w, h):
        self.fit(w, h); f = self.f; up = k.layer(up, x, y, w, h, self.name, **(dict(actions=[self.action], flags=2) if self.action else {})); late = f in ('steel', 'thin')
        if self.well and f not in P.TILES and f != 'hud': o = int(f != 'thin'); k.well(up, P.BEVELS[f][2] if self.well is True and f in P.BEVELS else 'plain' if self.well is True else self.well, o, o, w - 2 * o, h - 2 * o)
        if late: self.fill(k, up, w, h)
        if f == 'two-tone': k.two_tone(up, 0, 0, w, h)
        elif f == 'hud': k.rect(up, 0, 0, w, h, COLOURS['frame'], False); k.well(up, 'dark', 1, 1, w - 2, h - 2)
        else: k.frame(up, f, w, h, **(dict(band=self.band) if self.band is not None else {}))
        if not late: self.fill(k, up, w, h)


class Button(Box):
    """Words on a small box. action: what the menu calls the click."""

    def __init__(self, text, family='dark bevel', font='p12', color='orange', w=0, h=25, action='Select', name=None, grow=0):
        super().__init__(family, Label(text, font, color, name=name and f'{name}.text'), (0, 0, 0, 0), w, h, action=action, name=name, grow=grow)

    def size(self): a, b = self.inner.size(); return max(self.w, a + 16), max(self.h, b + 4)


class IconButton(Node):
    """A sprite on the 36x36 slot, as reward chests have them: 'bin', 'coins', 'sack' or a sprite id."""

    def __init__(self, icon, action='Select', name=None): self.sid, self.off = dict(bin=(1235, (3, 7)), coins=(1227, (4, 7)), sack=(1226, (2, 7))).get(icon, (icon, None)); self.action, self.name = action, name

    def size(self): return 36, 36

    def put(self, k, up, x, y, w, h):
        s = cache().sprite(self.sid); o = self.off or ((36 - s.width) // 2, (36 - s.height) // 2); i = k.layer(up, x, y, 36, 36, self.name, actions=[self.action], flags=2)
        k.sprite(i, 170, 0, 0, 36, 36, False); k.sprite(i, self.sid, *o, s.width, s.height, False)


class Tabs(Row):
    """Grey tile tabs in a row; the open one has white letters."""

    def __init__(self, words, on=0, h=20, w=0): super().__init__([Button(t, 'grey tile', 'p11', 'white' if i == on else 'orange', w, h, 'Open') for i, t in enumerate(words)], 2)


class Items(Node):
    """An item grid: slots 36x32, 42x36 apart as in the inventory. items: ids or (id, how many); the server fills them, the pictures show them."""

    def __init__(self, cols, rows, items=(), pitch=(42, 36), backs=False, name=None):
        if pitch[0] < 36 or pitch[1] < 32 or len(items) > cols * rows: raise UIError('item slots are 36x32 and hold one item each')
        self.cols, self.rows, self.items, self.pitch, self.backs, self.name = cols, rows, [i if isinstance(i, (tuple, list)) else (i, 1) for i in items], pitch, backs, name

    def size(self): return 36 + self.pitch[0] * (self.cols - 1), 32 + self.pitch[1] * (self.rows - 1)

    def put(self, k, up, x, y, w, h):
        self.fit(w, h); W, H = self.size(); g = k.layer(up, x + (w - W) // 2, y, W, H, self.name); k.grids.append(dict(layer=g, cols=self.cols, rows=self.rows))
        for i in range(self.cols * self.rows):
            X, Y = i % self.cols * self.pitch[0], i // self.cols * self.pitch[1]
            if self.backs: k.sprite(g, 170, X, Y - 2, 36, 36, False)
            if i < len(self.items): k.items.append(dict(layer=g, at=[X, Y], item=self.items[i][0], count=self.items[i][1]))



class Slot(Node):
    """One item slot (36x32) at a place of its own, that the server fills. item None: empty; a number of the game's; or a folder of ours, from where the build runs (its own folder) or whole."""
    def __init__(self, item=None, count=1, name=None): self.item, self.count, self.name = str(Path(item).resolve()) if isinstance(item, (str, Path)) else item, count, name

    def size(self): return 36, 32

    def put(self, k, up, x, y, w, h):
        g = k.layer(up, x, y, 36, 32, self.name); k.grids.append(dict(layer=g, cols=1, rows=1))
        if self.item: k.items.append(dict(layer=g, at=[0, 0], item=self.item, count=self.count))


class Zone(Node):
    """A part of the window that can be clicked, with several choices: ops are the words of its right-click menu, the first is the left click. inner: what is drawn there."""
    def __init__(self, w, h, inner, ops, name=None, hidden=False): self.w, self.h, self.inner, self.ops, self.name, self.hidden = w, h, inner, ops, name, hidden

    def size(self): return self.w, self.h

    def put(self, k, up, x, y, w, h):
        i = k.layer(up, x, y, w, h, self.name, hidden=self.hidden, actions=list(self.ops), flags=sum(2 << n for n in range(len(self.ops))))
        if self.inner: self.inner.put(k, i, 0, 0, w, h)


class Table(Node):
    """A thin box with a heading line: equal columns, headings b12 orange, rows of p12."""

    def __init__(self, heads, rows, w, row_h=18, colors=None): self.heads, self.rows, self.w, self.rh, self.colors = heads, rows, w, row_h, colors or ['white'] * len(heads)

    def size(self): return self.w, 34 + self.rh * len(self.rows)

    def put(self, k, up, x, y, w, h):
        self.fit(w, h); up = k.layer(up, x, y, w, h); k.well(up, 'plain', 0, 0, w, h); c = w // len(self.heads)
        for i, t in enumerate(self.heads): k.text(up, i * c, 0, c, 30, t, 'b12')
        for j, r in enumerate(self.rows):
            for i, t in enumerate(r): Label(str(t), 'p12', self.colors[i]).put(k, up, i * c, 31 + j * self.rh, c, self.rh)
        k.frame(up, 'thin', w, h, band=27)


# ---------------------------------------------------------------- the two kinds of interface
class Hud(Node):
    """Lies over the fight. The live boss bar's box: a black line round a dark well; box=False leaves both out. at: its corner in the game view; the
    boss bar's own is (2, 25). w=None: as wide as its contents."""
    kind = 'hud'

    def __init__(self, w, inner, at=(2, 25), pad=(4, 4, 4, 4), box=True): self.w, self.inner, self.at, self.pad, self.box = w, inner, at, pad, box

    def size(self): w, h = self.inner.size(); p = self.pad; return max(self.w or 0, w + p[0] + p[2]), h + p[1] + p[3]

    def lay(self, k):
        w, h = self.size(); p = self.pad
        if self.w and w > self.w: raise UIError(f'{self.w} wide is too narrow: the contents need {w}')
        r = k.layer(k.layer(None, 0, 0, 0, 0, size_mode=[1, 1]), *self.at, w, h, 'hud')
        if self.box: k.rect(r, 1, 1, w - 2, h - 2, COLOURS['frame'], False); k.well(r, 'dark', 2, 2, w - 4, h - 4)
        self.inner.put(k, r, p[0], p[1], w - p[0] - p[2], h - p[1] - p[3])


class Window(Node):
    """Stops the fight or stands outside it: a titled steel (or stone) frame in the middle of the view, contents from (10, 40)."""
    kind = 'window'

    def __init__(self, title, w, h, inner, close=True, frame='steel', pad=(10, 40, 10, 10)): self.title, self.w, self.h, self.inner, self.close, self.f, self.pad = title, w, h, inner, close, frame, pad

    def lay(self, k):
        w, h, p = self.w, self.h, self.pad
        if w > VIEW[0] or h > VIEW[1]: raise UIError(f'{w}x{h} does not fit the {VIEW[0]}x{VIEW[1]} view')
        if letters(self.title, 'b12')[0] > w - 62: raise UIError(f'the title {self.title!r} runs into the close button')
        r = k.layer(None, 0, 0, w, h, 'window', position_mode=[1, 1]); k.well(r, 'plain', 1, 1, w - 2, h - 2); k.text(r, 6, 6, w - 12, 24 - (self.f == 'stone'), self.title, 'b12', name='title')
        k.frame(r, self.f, w, h, title=True, close=self.close); self.inner.put(k, r, p[0], p[1], w - p[0] - p[2], h - p[1] - p[3])


def save(group, _file='interface.json', **states):
    """Write interface.json: one tree of parts per state; the first whole, the others as what they change. group: an id the game does not use, 30900 and up."""
    out, first = {}, None; lean = lambda c: {k: v for k, v in c.items() if k in ('id', 'file', 'kind', 'parent') or v != ifcodec.DEFAULTS.get(k)}
    for n, tree in states.items():
        k = P.Parts(group); k.grids, k.items = [], []; tree.lay(k); c = [lean(q) for q in k.comps]; first = first or k
        odd = sorted({t for t, _ in set(k.names.items()) ^ set(first.names.items())})
        if odd: raise UIError(f'state {n} has not the same named parts as the first: {", ".join(odd[:6])}. Keep every part in every state and hide what is not needed')
        if k is first: base = c; out[n] = dict(parts=c, items=k.items)
        elif len(c) != len(base): out[n] = dict(parts=c, items=k.items)
        else: out[n] = dict(changes={i: {f: v.get(f, ifcodec.DEFAULTS.get(f)) for f in {*u, *v} if u.get(f) != v.get(f)} for i, (u, v) in enumerate(zip(base, c)) if u != v}, items=k.items)
    Path(_file).write_text(json.dumps(dict(group=group, kind=tree.kind, names=first.names, grids=first.grids, models=first.__dict__.get('own', {}), states=out), separators=(',', ':')), encoding='utf8'); print(f'{_file}: {len(out)} states of {len(base)} parts, group {group}')


# ---------------------------------------------------------------- one interface folder
class Interface:
    def __init__(self, folder):
        self.dir = Path(folder).resolve(); self.d = json.loads((self.dir / 'asset.json').read_text(encoding='utf8')); self.name = self.d.get('name', self.dir.name); f = self.dir / 'interface.json'
        if self.d.get('kind') != 'interface': raise SystemExit(f'{self.dir / "asset.json"}: "kind" must be "interface"')
        if not f.exists(): raise SystemExit(f'{f} is not there yet: run `ui build {folder}`')
        self.ui = json.loads(f.read_text(encoding='utf8')); self.kind, self.group = self.ui['kind'], self.ui['group']; self.own(); self._s = {}; st = self.ui['states']; base = next(iter(st.values()))['parts']
        self.states = {n: s.get('parts') or [{**c, **s['changes'].get(str(i), {})} for i, c in enumerate(base)] for n, s in st.items()}
        self.show = self.d.get('show') or list(self.states)[-1]

    def own(self): ifdraw.OWN.update({i: self.dir / f for f, i in self.ui.get('models', {}).items()})          # two interfaces of one group number have the same model numbers: whose turn it is says so

    def scene(self, state):
        self.own()
        if state not in self.states: raise SystemExit(f'no state {state!r}: {", ".join(self.states)}')
        if state not in self._s: self._s[state] = Scene([{**ifcodec.DEFAULTS, **c} for c in self.states[state]])
        return self._s[state]

    def draw(self, state, back=BACK):
        s = self.scene(state); px = s.draw(back); items = self.ui['states'][state]['items']; pics = item_pictures(tuple(i['item'] for i in items)) if items else {}
        for i in items:
            x, y = (a + b for a, b in zip(s.lay[self.group << 16 | i['layer']]['at'], i['at'])); im = Image.fromarray(px); im.paste(pics[i['item']], (x, y), pics[i['item']]); px = np.asarray(im).copy(); n = i['count']
            if n > 1:
                t, c = (str(n), 0xffff00) if n < 100000 else (f'{n // 1000}K', 0xffffff) if n < 10 ** 7 else (f'{n // 10 ** 6}M', 0x00ff80); r = ifdraw.Raster(VIEW, px); f = cache().font(494)
                ifdraw.draw_text(r, f, {**ifcodec.DEFAULTS, 'text': t, 'text_shadow': True, 'colors': [c]}, x, y + 9 - f.up, 60, 16); px = r.px
        return px


@lru_cache(maxsize=16)
def item_pictures(ids):
    """Item icons by the client's own icon code, on see-through ground. An id may be a folder of ours (a weapon, a worn piece, a pet)."""
    own = [i for i in ids if isinstance(i, str)]
    if own:
        from . import gear, pets; from .overlay import Overlay
        out = dict(item_pictures(tuple(i for i in ids if i not in own))) if len(own) < len(ids) else {}
        for f in own:
            o = Overlay(); i = o.item(pets.spec(f, o)) if json.loads((Path(f) / 'asset.json').read_text(encoding='utf8')).get('item') else next(iter(gear.Gear(f).place(o).values())); c = o.build(); a, b = (np.asarray(gear._icon_cells([i], c, g)[i]).astype(int) for g in ((255, 0, 255), (0, 255, 0))); out[f] = Image.fromarray(np.dstack([a, 255 * (a == b).all(2)]).astype(np.uint8))
        return out
    tmp = Path(tempfile.mkdtemp(prefix='icon_', dir=config.path('scratch')))
    try:
        a = []
        for bg in ('ff00ff', '00ff00'):
            p = subprocess.run([str(config.path('items')), str(config.path('cache239')), 'icons', f'{bg}.bmp', 'outline=1', 'shadow=302020', f'bg={bg}', *(f'item:{i}' for i in ids)], cwd=tmp, capture_output=True, text=True, timeout=300)
            if p.returncode: raise RuntimeError('icons: ' + (p.stdout + p.stderr)[-500:])
            a.append(np.asarray(Image.open(tmp / f'{bg}.bmp').convert('RGB')).astype(int))
        im = np.dstack([a[0], 255 * (a[0] == a[1]).all(2)]).astype(np.uint8); return {i: Image.fromarray(im[:32, n * 36:n * 36 + 36]) for n, i in enumerate(ids)}
    finally: shutil.rmtree(tmp, ignore_errors=True)


# ---------------------------------------------------------------- the game behind it
def game_view(a, over=None, ticks=(0,)):
    """The 512x334 game view with a player and the creature it is for; kept in the scratch folder. {tick: picture}. Plain ground without the client."""
    o = {**a.d.get('over', {}), **(over or {})}; from . import stage
    if not o or not config.maybe('client'): return {t: np.full((VIEW[1], VIEW[0], 3), (0x4a, 0x50, 0x3c), np.uint8) for t in ticks}
    src = (a.dir / o['asset']).resolve() if 'asset' in o else None; h = hashlib.sha256(json.dumps([o, list(ticks), 1]).encode())
    if src:
        for f in sorted(p for p in src.rglob('*') if p.suffix in ('.json', '.bin', '.dat')): h.update(f.read_bytes())
    d = config.path('scratch') / 'ui-views' / h.hexdigest()[:20]
    if not (d / 'done').exists():
        from .asset import Asset, game, read_clip
        from .overlay import Overlay
        if src:
            A = Asset(src); ov = Overlay(); nid, clips = A.place(ov); c = ov.build(); size = A.d.get('size', 1)
            plays = [(clips[k], t) for k, t in o.get('clips') or [(o.get('clip', 'idle'), 0)]]; at = 0 if 'clips' in o else sum(A.clip(o.get('clip', 'idle'))['lengths'][:o.get('key', 0)])
        else: r = game().npc(o['npc']); nid = o['npc']; c = None; size = r['size']; plays = [(o.get('seq', r['animations'][0]), 0)]; at = o.get('at', 0)
        s = stage.Scene(c, o.get('spot', 'arena')); s.npc(nid, size, plays, angle=o.get('angle', 0)); s.player(o.get('wears', '26382,26384,26386,22325,7462,11836'), off=tuple(o.get('player', (1, -(size // 2 + 2)))), angle=1024)
        s.shoot('v', tuple(o['view']) if 'view' in o else 'play', [at + t for t in ticks], size, dist=o.get('dist'), up=o.get('up'), at=o.get('look')); pics = list(s.run()['v'].values()); d.mkdir(parents=True, exist_ok=True)
        for i, im in enumerate(pics): im.save(d / f'{i}.png')
        (d / 'done').write_text('')
    return {t: np.asarray(Image.open(d / f'{i}.png').convert('RGB')) for i, t in enumerate(ticks)}


# ---------------------------------------------------------------- pictures
def _label(im, t): o = Image.new('RGB', (max(im.width, 6 * len(t) + 4), im.height + 14), (24, 25, 29)); o.paste(im, (0, 14)); ImageDraw.Draw(o).text((2, 1), t, fill=(235, 235, 180)); return o


def flow(cells, width=1560, gap=6):
    """Pictures of any size in rows no wider than width."""
    rows, x = [[]], 0
    for im in cells:
        if rows[-1] and x + im.width > width: rows.append([]); x = 0
        rows[-1].append(im); x += im.width + gap
    o = Image.new('RGB', (max(sum(i.width + gap for i in r) for r in rows), sum(max(i.height for i in r) + gap for r in rows)), (24, 25, 29)); y = 0
    for r in rows:
        x = 0
        for i in r: o.paste(i, (x, y)); x += i.width + gap
        y += max(i.height for i in r) + gap
    return o


def draw(folder, only=None, zoom=None, out=None):
    a = Interface(folder); names = only or a.d.get('draw') or list(a.states); bg = game_view(a)[0]; bx = [a.scene(n).box() for n in names]
    if None in bx: raise SystemExit(f'state {names[bx.index(None)]} draws nothing')
    b = (min(q[0] for q in bx), min(q[1] for q in bx)); b = (*b, max(q[0] + q[2] for q in bx) - b[0], max(q[1] + q[3] for q in bx) - b[1]); z = zoom or (3 if b[2] < 330 else 2); im = [crop(a.draw(n, bg), b, 8) for n in names]
    out = Path(out or home.beside(a.dir, 'states.png')); flow([_label(flow(im), 'play size'), *(_label(big(i, z), n) for i, n in zip(im, names))]).save(out)
    print(f'{a.name}: {b[2]}x{b[3]} at ({b[0]}, {b[1]}), {100 * b[2] * b[3] / VIEW[0] / VIEW[1]:.1f}% of the view; states {", ".join(names)}\npicture: {out}')


def peer(p):
    p = {'id': p} if isinstance(p, int) else p
    return ('303 the live boss bar', live_bar(*p['bar'])) if 'bar' in p else (f'{p["id"]} {p.get("label", name_of(p["id"]))}', real(p['id']))


def likeness(a, b):
    """How much of a the player has already seen in b: pixels equal with the corners laid together, in 100 of a's."""
    p, q = a.box(), b.box(); w, h = min(p[2], q[2]), min(p[3], q[3]); return 100 * float((a.draw()[p[1]:p[1] + h, p[0]:p[0] + w] == b.draw()[q[1]:q[1] + h, q[0]:q[0] + w]).all(2).sum()) / (p[2] * p[3])


def board(folder, state=None, versus=(), zoom=3, out=None):
    """Ours and the real ones, each over the same picture of the game at play size; then all enlarged alike."""
    a = Interface(folder); st = state or a.show; bg = game_view(a)[0]; cells = [('OURS ' + st, a.draw(st, bg), a.scene(st).box())]
    for v in versus: v = Interface(v); cells.append((f'{v.dir.name} {v.show}', v.draw(v.show, bg), v.scene(v.show).box()))
    for p in a.d.get('peers', []):
        n, s = peer(p); b = s.box()
        if b is None: print(f'{n}: draws nothing in the state it was saved in; left out'); continue
        same = likeness(a.scene(st), s); print(f'{n}: {b[2]}x{b[3]}; {same:.0f}% of ours is the same picture' + ('. A COPY? Say what ours does that this one does not' if same > 55 else ''))
        dx, dy = (0, 0) if b[0] + b[2] < VIEW[0] and b[1] + b[3] < VIEW[1] else (4 - b[0], 4 - b[1])
        s = Scene(s.comps, {i: dict(q, at=[q['at'][0] + dx, q['at'][1] + dy], clip=[q['clip'][0] + dx, q['clip'][1] + dy, q['clip'][2] + dx, q['clip'][3] + dy]) for i, q in s.lay.items()}); cells.append(('REAL ' + n, s.draw(bg), (b[0] + dx, b[1] + dy, b[2], b[3])))
    out = Path(out or home.beside(a.dir, 'board.png')); play = out.with_name(out.stem + '-play.png'); flow([_label(Image.fromarray(px), t) for t, px, _ in cells], 1560 if len(cells) > 4 else 1100).save(play)
    flow([_label(big(crop(px, b, 6), zoom if b[2] < 330 else 2), t) for t, px, b in cells]).save(out); print('pictures:', play, out)


def film(folder, out=None, step=5):
    """The states one after another over the moving game, each held as long as "film" says ("state": ticks, or a list of [state, ticks])."""
    from . import stage
    a = Interface(folder); f = a.d.get('film') or {n: 2 for n in a.states}; seq = [n for n, t in (f.items() if isinstance(f, dict) else f) for _ in range(t)]; T = range(0, 30 * len(seq), step); v = game_view(a, a.d.get('film_over'), T)
    im = [Image.fromarray(a.draw(seq[t // 30], v[t])) for t in T]; out = Path(out or home.beside(a.dir, 'film.webp')); stage.film(im, out, step); new = [k for k in range(len(seq)) if not k or seq[k] != seq[k - 1]]; new = [new[i * (len(new) - 1) // 11] for i in range(12)] if len(new) > 12 else new
    flow([_label(im[30 * k // step], f'{k * .6:.1f} s  {seq[k]}') for k in new]).save(out.with_suffix('.png')); print(f'{len(seq) * .6:.1f} s: {out} {out.with_suffix(".png")}')


# ---------------------------------------------------------------- check and hand over
def check(folder):
    from .codec import ifcheck
    a = Interface(folder); bad = 0; said = set()
    for n in a.states:
        s = a.scene(n); s.draw()
        for lv, t in ifcheck.check(s, a.kind, cache(), [dict(id=a.group << 16 | g['layer'], cols=g['cols'], rows=g['rows']) for g in a.ui['grids']]):
            if (lv, t) not in said: said.add((lv, t)); bad += lv == 'BAD'; print(f'{lv:5s}{n}: {t}')
    for lv, t in ifcheck.drivable(a.states): bad += lv == 'BAD'; print(f'{lv:5s}{t}')
    for step, n in replay(a): bad += n > 0; n and print(f'BAD  {step}: the calls a server can send leave {n} pixels different from the picture')
    f = a.dir / 'tsps' / f'{a.group}.json'
    if f.exists() and f.stat().st_mtime < (a.dir / 'interface.json').stat().st_mtime - 1: print('LOOK tsps/ is older than the build, and part numbers move with every build: ui export again')
    if len(a.states) < 3 and a.kind == 'hud': print(f'LOOK {len(a.states)} states: draw at least full, half and nearly dead')
    print(f'{len(a.states)} states, {bad} BAD. ' + ('Fix them.' if bad else 'No fault that shows. That says nothing about whether it is good: look at the board.')); return 1 if bad else 0


def calls(a, n, m):
    """What a server sends to turn state n into m: [text | place | hide | colour, component, value]."""
    out = []; full = lambda c: {**ifcodec.DEFAULTS, **c}
    for u, v in zip(map(full, a.states[n]), map(full, a.states[m])):
        i = u['id']
        if u['text'] != v['text']: out.append(['text', i, v['text']])
        if u['raw_position'] != v['raw_position']: out.append(['place', i, *v['raw_position']])
        if u['hidden'] != v['hidden']: out.append(['hide', i, v['hidden']])
        if u['colors'] != v['colors']: c = v['colors'][0]; out.append(['colour', i, c >> 9 & 0x7c00 | c >> 6 & 0x3e0 | c >> 3 & 31])
    return out



def looks(a):
    """{state: calls}: what a server sends to have this state, whichever stood there before: every part that differs in any state, as it is in this one."""
    n = list(a.states); full = lambda s: [{**ifcodec.DEFAULTS, **c} for c in a.states[s]]; S = {s: full(s) for s in n}; same = {k: {i for i in range(len(S[n[0]])) if all(S[s][i][k] == S[n[0]][i][k] for s in n)} for k in ('text', 'raw_position', 'hidden', 'colors')}; out = {}
    for s in n:
        L = out[s] = []
        for i, c in enumerate(S[s]):
            if i not in same['text']: L.append(['text', c['id'], c['text']])
            if i not in same['raw_position']: L.append(['place', c['id'], *c['raw_position']])
            if i not in same['hidden']: L.append(['hide', c['id'], c['hidden']])
            if i not in same['colors']: q = c['colors'][0]; L.append(['colour', c['id'], q >> 9 & 0x7c00 | q >> 6 & 0x3e0 | q >> 3 & 31])
    return out


def replay(a):
    """Play the exported calls from the first state on and compare each result with the state as built (items left out): [(step, pixels that differ)]."""
    import copy
    n = list(a.states); now = {c['id']: copy.deepcopy({**ifcodec.DEFAULTS, **c}) for c in a.states[n[0]]}; out = []
    for p, q in zip(n, n[1:]):
        for c in calls(a, p, q):
            if c[0] == 'text': now[c[1]]['text'] = c[2]
            elif c[0] == 'place': now[c[1]]['raw_position'] = c[2:]
            elif c[0] == 'hide': now[c[1]]['hidden'] = c[2]
            else: r, g, b = (c[2] >> k & 31 for k in (10, 5, 0)); now[c[1]]['colors'] = [r << 19 | g << 11 | b << 3, 0, 0, 0]
        d = np.abs(Scene(list(now.values())).draw().astype(int) - a.scene(q).draw().astype(int)).max(2); out.append((f'{p} > {q}', int((d > 8).sum())))          # a sent colour loses its last three bits
    return out


def widgets(comps, group):
    """Components in the field names of TSPS's own interface files (registerCustomInterface)."""
    out = []
    for c in ({**ifcodec.DEFAULTS, **c} for c in comps):
        k = c['kind']; (x, y), (w, h) = c['raw_position'], c['raw_size']; col = c['colors'][0]
        d = dict(uid=c['id'], id=c['id'], childIndex=-1, parentUid=-1 if c['parent'] is None else c['parent'], groupId=group, fileId=c['file'], isIf3=True, type=k, contentType=0, rawX=x, rawY=y, rawWidth=w, rawHeight=h,
                 widthMode=c['size_mode'][0], heightMode=c['size_mode'][1], xPositionMode=c['position_mode'][0], yPositionMode=c['position_mode'][1], x=0, y=0, width=0, height=0, scrollX=0, scrollY=0, scrollWidth=c['scroll_size'][0],
                 scrollHeight=c['scroll_size'][1], isHidden=c['hidden'], hidden=c['hidden'], cachedHidden=c['hidden'], rootIndex=-1, cycle=-1, modelFrame=0, modelFrameCycle=0, aspectWidth=1, aspectHeight=1, itemId=-1, itemQuantity=0,
                 flags=c['flags'], actions=list(c['actions']))
        if k == 5: d.update(spriteId=c['sprites'][0], spriteAngle=c['sprite_angle'], spriteTiling=c['sprite_tiling'], opacity=c['transparency'], borderType=c['outline'], graphicShadow=c['sprite_shadow'], shadowColor=c['sprite_shadow'], flippedV=c['flip_v'], flippedH=c['flip_h'])
        elif k == 4: d.update(fontId=c['font'], text=c['text'], lineHeight=c['line_height'], xTextAlignment=c['text_alignment'][0], yTextAlignment=c['text_alignment'][1], textShadowed=c['text_shadow'], textColor=col, color=col)
        elif k == 3: d.update(textColor=col, color=col, filled=c['filled'], opacity=c['transparency'])
        elif k == 6: q = c['pose']; d.update(modelType=1, modelId=c['models'][0], modelOffsetX=q[0], modelOffsetY=q[1], rotationX=q[2], rotationZ=q[3], rotationY=q[4], modelZoom=q[5], sequenceId=-1)
        elif k == 9: d.update(lineWidth=c['line_width'], textColor=col, color=col, lineDirection=c['line_reversed'])
        out.append(d)
    return out


CROSS = 535


def places(L, a):
    """A single item place is sent as a picture (type 5) with nothing in it: this client then draws the item as in a pack, with its number and its note. Sent as a layer it becomes a bare model."""
    one = {a.group << 16 | q['layer'] for q in a.ui['grids'] if q['cols'] * q['rows'] == 1}
    for w in L:
        if w.get('spriteId') == CROSS and not w['actions']: w.update(actions=['Close'], flags=2)          # the cross of the game's frame is worked by its own script; of ours by the server: part "close" in GROUP-states.json
        if w['uid'] in one: w.update(type=5, spriteId=-1, spriteAngle=0, spriteTiling=False, opacity=0, borderType=1, graphicShadow=3153952, shadowColor=0, flippedV=False, flippedH=False, itemQuantityMode=2)
    return L


def export(folder, out=None):
    a = Interface(folder); out = Path(out or a.dir / 'tsps'); out.mkdir(parents=True, exist_ok=True); n = list(a.states); f, g = out / f'{a.group}.json', out / f'{a.group}-states.json'
    f.write_text(json.dumps(dict(groupId=a.group, overlay=a.kind == 'hud', widgets=places(widgets(a.states[n[0]], a.group), a)), indent=0), encoding='utf8')
    cross = next((c['id'] for c in a.states[n[0]] if (c.get('sprites') or [None])[0] == CROSS), None); names = {**a.ui['names'], **({'close': cross & 0xffff} if cross is not None and 'close' not in a.ui['names'] else {})}
    g.write_text(json.dumps(dict(opens_as=n[0], parts={k: a.group << 16 | v for k, v in names.items()}, grids=[dict(uid=a.group << 16 | q['layer'], cols=q['cols'], rows=q['rows']) for q in a.ui['grids']],
                                 steps={f'{p} > {q}': calls(a, p, q) for p, q in zip(n, n[1:])}, looks=looks(a))), encoding='utf8')
    from .export import _dump, _from, source; _dump(out / 'made_from.json', dict(folder=_from(a.dir, out), hash=source(a.dir)))
    if a.ui.get('models'):                                                    # drawings of ours go into the server's own asset store, as every other model of ours does
        from . import export as E
        rows, said = [], []
        for name, i in a.ui['models'].items():
            b = (a.dir / name).read_bytes(); h = hashlib.sha256(b).hexdigest()[:32]; q = out / 'server/data/assets/model' / f'{h}.dat'; q.parent.mkdir(parents=True, exist_ok=True); q.write_bytes(b); rows.append(dict(kind='model', id=i, name=f'{E.slug(a.name)}_{E.slug(Path(name).stem)}', file=f'model/{h}.dat', hash=h, size=len(b))); said.append(f'{i} {name}')
        E._dump(out / 'merge/custom-definitions.json', dict(assets=rows)); (out / 'install.cjs').write_text(E.INSTALL, encoding='utf8', newline=chr(10)); print(f'{len(rows)} drawings as models {", ".join(said)}: `node {out / "install.cjs"} SERVER` puts them in')
    print(f'{f}: {len(a.states[n[0]])} components, group {a.group}, for registerCustomInterface' + (' with overlay: true' if a.kind == 'hud' else '') + f'\n{g}: named parts, and the calls from each state to the next (text sendString, place sendInterfacePosition, hide sendInterfaceDisplayState, colour sendInterfaceColour)')


__all__ = ['Label', 'Title', 'Bar', 'Meter', 'Drawing', 'Orb', 'Rect', 'Well', 'Box', 'Icon', 'Swap', 'Pips', 'Button', 'IconButton', 'Tabs', 'Items', 'Slot', 'Zone', 'Table', 'Col', 'Row', 'Grid', 'Place', 'Spacer', 'Hud', 'Window', 'Node', 'save', 'letters', 'UIError', 'COLOURS']


def main(argv):
    a = list(argv); opt = {}
    from .options import split
    a, opt = split(a, ('only', 'versus', 'state', 'out', 'zoom'), ('text',))
    if not a or a[0] == 'help': print(__doc__); return 0
    c, a = a[0], a[1:]; z = int(opt.get('zoom', 3)); out = opt.get('out'); lst = lambda k: opt[k].split(',') if k in opt else []
    if c == 'find':
        r = find(' '.join(a), 'text' in opt); [print(*q, sep='\t') for q in r[:80]]
        if len(r) > 80: print(f'... {len(r) - 80} more')
    elif c == 'study': study([int(x) for x in a[0].split(',')], a[1] if len(a) > 1 else 'study.png', z)
    elif c == 'sprites': sprites(a[0].split(','), a[1] if len(a) > 1 else 'sprites.png')
    elif c == 'build':
        from .asset import Asset; Path(a[0], 'interface.json').unlink(missing_ok=True); Asset(a[0]).build()
    elif c == 'draw': draw(a[0], lst('only'), z if 'zoom' in opt else None, out)
    elif c == 'board': board(a[0], opt.get('state'), lst('versus'), z, out)
    elif c == 'film': film(a[0], out)
    elif c == 'check': return check(a[0])
    elif c == 'export': export(a[0], a[1] if len(a) > 1 else out)
    else: raise SystemExit(f'no ui command {c}\n{__doc__}')
    return 0


if __name__ == '__main__':
    import sys
    raise SystemExit(main(sys.argv[1:]))
