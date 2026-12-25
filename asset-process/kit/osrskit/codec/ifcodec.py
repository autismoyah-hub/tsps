"""Interfaces, sprites and bitmap fonts as they lie in the cache, and Jagex's own names for them. Read only.

An interface is a list of components (archive 3, one group each). A component is a dict: kind 0 layer, 3 rectangle, 4 text, 5 sprite,
6 model, 9 line; its place and size (with modes: from the left, centred, from the right, a share of the parent), its parent, and the
fields of its kind. DEFAULTS lists every field. Ours are written in the same form, so one drawing function serves both."""
from functools import lru_cache
import numpy as np
from . import animlib as A

LISTENERS = ('onLoad', 'onMouseOver', 'onMouseLeave', 'onTargetLeave', 'onTargetEnter', 'onVarTransmit', 'onInvTransmit', 'onStatTransmit', 'onTimer', 'onOp',
             'onMouseRepeat', 'onClick', 'onClickRepeat', 'onRelease', 'onHold', 'onDrag', 'onDragComplete', 'onScrollWheel')
DEFAULTS = dict(if3=True, kind=0, content=0, raw_position=[0, 0], raw_size=[0, 0], size_mode=[0, 0], position_mode=[0, 0], parent=None, hidden=False, scroll_size=[0, 0],
                colors=[0, 0, 0, 0], filled=False, transparency=0, transparency_bottom=0, fill_mode=0, line_width=1, line_reversed=False, sprites=[-1, -1], sprite_angle=0,
                sprite_tiling=False, outline=0, sprite_shadow=0, flip_v=False, flip_h=False, models=[-1, -1], font=-1, text='', alternate_text='', text_alignment=[0, 0],
                line_height=0, text_shadow=False, pose=None, clip=-1, flags=0, actions=[], listeners={}, item=-1, count=0)


class Rd:
    def __init__(self, d, p=0): self.d, self.p = d, p

    def u(self, n):
        self.p += n; return int.from_bytes(self.d[self.p - n:self.p], 'big')

    def i(self, n):
        v = self.u(n); return v - (1 << 8 * n) if v >> (8 * n - 1) else v

    def id(self):
        v = self.u(2); return -1 if v == 65535 else v

    def s(self):
        e = self.d.index(0, self.p); t = self.d[self.p:e].decode('cp1252', 'replace'); self.p = e + 1; return t

    def take(self, n):
        self.p += n; return self.d[self.p - n:self.p]


def component(wid, data):
    """One component. Both formats: the scripted one (if3) and the old one."""
    r = Rd(data); new = data[0] == 255; r.p = int(new)
    w = {k: (list(v) if isinstance(v, list) else dict(v) if isinstance(v, dict) else v) for k, v in DEFAULTS.items()}
    w.update(id=wid, group=wid >> 16, file=wid & 0xffff, if3=new, kind=r.u(1)); button = 0 if new else r.u(1)
    w['content'] = r.u(2); w['raw_position'] = [r.i(2), r.i(2)]; w['raw_size'] = [r.u(2), r.i(2) if new and w['kind'] == 9 else r.u(2)]; k = w['kind']
    if new: w['size_mode'], w['position_mode'] = [r.i(1), r.i(1)], [r.i(1), r.i(1)]
    else: w['transparency'] = r.u(1)
    p = r.id(); w['parent'] = None if p == -1 else (wid & ~0xffff) | p
    if new:
        w['hidden'] = r.u(1) == 1
        if k == 0: w['scroll_size'] = [r.u(2), r.u(2)]; r.u(1)
        elif k == 5:
            w['sprites'][0] = r.i(4); w['sprite_angle'] = r.u(2); w['sprite_tiling'] = r.u(1) == 1; w['transparency'] = r.u(1); w['outline'] = r.u(1); w['sprite_shadow'] = r.u(4)
            w['flip_v'] = r.u(1) == 1; w['flip_h'] = r.u(1) == 1
        elif k == 6:
            w['models'][0] = r.i(4); w['pose'] = [r.i(2), r.i(2), r.u(2), r.u(2), r.u(2), r.u(2)]; w['clip'] = r.id(); r.take(3); [r.u(2) for m in w['size_mode'] if m]          # pose: offset x, y; turn x, z, y (2048 to a circle); zoom. clip: the animation it plays, -1 none
        elif k == 4:
            w['font'] = r.id(); w['text'] = r.s(); w['line_height'] = r.u(1); w['text_alignment'] = [r.u(1), r.u(1)]; w['text_shadow'] = r.u(1) == 1; w['colors'][0] = r.u(4)
        elif k == 3: w['colors'][0] = r.u(4); w['filled'] = r.u(1) == 1; w['transparency'] = r.u(1)
        elif k == 9: w['line_width'] = r.u(1); w['colors'][0] = r.u(4); w['line_reversed'] = r.u(1) == 1
        w['flags'] = r.u(3); r.s(); w['actions'] = [r.s() for _ in range(r.u(1))]; r.take(3); r.s()
        for name in LISTENERS:
            n = r.u(1)
            if n: w['listeners'][name] = [r.i(4) if r.u(1) == 0 else r.s() for _ in range(n)]
        return w
    r.id(); [r.take(3) for _ in range(r.u(1))]
    for _ in range(r.u(1)): r.take(2 * r.u(2))
    if k == 0: w['scroll_size'][1] = r.u(2); w['hidden'] = r.u(1) == 1
    if k == 1: r.take(3)
    if k == 3: w['filled'] = r.u(1) == 1
    if k in (1, 4): w['text_alignment'] = [r.u(1), r.u(1)]; w['line_height'] = r.u(1); w['font'] = r.id(); w['text_shadow'] = r.u(1) == 1
    if k == 4: w['text'], w['alternate_text'] = r.s(), r.s()
    if k in (1, 3, 4): w['colors'][0] = r.u(4)
    if k in (3, 4): w['colors'][1:] = [r.u(4) for _ in range(3)]
    if k == 5: w['sprites'] = [r.i(4), r.i(4)]
    if k == 6: w['models'] = [r.i(4), r.i(4)]
    return w


class Sheet:
    """A sprite: a canvas (width, height), a palette, and frames that lie somewhere on that canvas. Colour 0 is see-through."""

    def __init__(self, data):
        n = int.from_bytes(data[-2:], 'big'); at = len(data) - 7 - n * 8; r = Rd(data, at); self.width, self.height = r.u(2), r.u(2); size = r.u(1) + 1
        x, y, w, h = ([r.u(2) for _ in range(n)] for _ in range(4)); p = Rd(data, at - (size - 1) * 3)
        self.palette = np.array([0] + [max(p.u(3), 1) for _ in range(size - 1)], np.int64); q = Rd(data); self.frames = []
        for i in range(n):
            f = q.u(1); a = np.frombuffer(q.take(w[i] * h[i]), np.uint8); a = a.reshape(w[i], h[i]).T if f & 1 else a.reshape(h[i], w[i])
            if f & 2: q.take(w[i] * h[i])
            self.frames.append(dict(x=x[i], y=y[i], w=w[i], h=h[i], idx=a))

    def rgb(self, f=0): return self.palette[self.frames[f]['idx']]


class Font:
    def __init__(self, metrics, glyphs):
        r = Rd(metrics); self.advances = list(r.take(256)); self.kern = None; self.glyphs = glyphs.frames
        if len(metrics) == 257: self.ascent = r.u(1)
        else:
            n, at = list(r.take(256)), list(r.take(256)); prof = []
            for _ in range(2):
                side = []
                for c in n: side.append(np.cumsum([r.i(1) for _ in range(c)]).astype(np.int8).astype(int) if c else np.zeros(0, int))
                prof.append(side)
            self.kern = {}; self._edge = n, at, prof
            self.ascent = at[32] + n[32]
        self.up = self.ascent - min(g['y'] for g in self.glyphs if g['h']); self.down = max(g['y'] + g['h'] for g in self.glyphs) - self.ascent

    def pair(self, a, b):
        """How far two letters move together: as far as their edges allow."""
        if a is None or self.kern is None or 32 in (a, b) or 160 in (a, b): return 0
        if (a, b) not in self.kern:
            n, at, prof = self._edge; s, e = max(at[a], at[b]), min(at[a] + n[a], at[b] + n[b]); o = min(self.advances[a], self.advances[b])
            if e > s: o = min(o, int((prof[1][a][s - at[a]:e - at[a]] + prof[0][b][s - at[b]:e - at[b]]).min()))
            self.kern[a, b] = -o
        return self.kern[a, b]


class Cache:
    """One revision of the game: components, sprites, fonts and their names."""

    def __init__(self, root): self.root, self.c = root, A.Cache(root)

    @lru_cache(maxsize=None)
    def ids(self): return sorted(self.c.reference(3)['groups'])

    @lru_cache(maxsize=64)
    def interface(self, gid): return [component(gid << 16 | f, b) for f, b in sorted(self.c.files(3, gid).items())]

    @lru_cache(maxsize=None)
    def sprite(self, sid): return Sheet(self.c.file(8, sid, 0))

    @lru_cache(maxsize=None)
    def font(self, fid): return Font(self.c.file(13, fid, 0), self.sprite(fid))

    @lru_cache(maxsize=None)
    def names(self):
        """{interface id: (its name, {component: its name})}"""
        out = {}
        for g, b in self.c.files(24, 14).items():
            r = Rd(b); n = r.s(); k = {}
            while r.p + 2 < len(b): c = r.u(2); k[c] = r.s()
            out[g] = (n, k)
        return out

    @lru_cache(maxsize=None)
    def sprite_names(self): return {i: b.decode('cp1252', 'replace') for i, b in self.c.files(24, 12).items()}

    @lru_cache(maxsize=None)
    def text_icons(self):
        """The little pictures <img=N> puts in a line of text."""
        r = Rd(self.c.file(17, 3, 0)); ids = [None] * 11
        while (op := r.u(1)):
            if op == 1: r.u(3)
            elif op == 2:
                for i in range(11):
                    h = r.u(1); ids[i] = (h & 127) << 24 | r.u(3) if h & 128 else h << 8 | r.u(1)
                    if ids[i] == 32767: ids[i] = None
            elif op == 3: r.take(45)
            elif op == 5: r.take(8)
        if ids[10] is None: return []
        s = self.sprite(ids[10]); return [(s.width, s.height, f, s.rgb(i)) for i, f in enumerate(s.frames)]
