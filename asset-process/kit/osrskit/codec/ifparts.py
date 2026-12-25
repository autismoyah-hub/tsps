"""The parts Jagex builds interfaces from: frames, wells, fonts and colours, as numbers that were checked against the real ones.

frame(family, W, H) lists the pieces of a box in drawing order: (sprite, x, y, w, h, tiled). Holds with no pixel off for: steel 245 real
boxes, stone 29, dark bevel 239, medium 52, light 119, beige 36, thin 92, grey tile 72, red tile 9. Parts builds component lists from them."""
FONTS = {'p11': 494, 'p12': 495, 'b12': 496, 'q8': 497}                # 98.7% of all text in the game
WELLS = {'plain': 297, 'light': 1040, 'dark': 897, 'beige': 1545}      # tiled from their own top left corner
CLOSE = {'steel': 535, 'stone': 831}
BEVELS = {'dark bevel': (913, 917, 297), 'medium bevel': (921, 925, 897), 'light bevel': (929, 933, 1040), 'beige bevel': (1554, 1558, 1545)}   # first corner, first edge, its own well
TILES = {'grey tile': 1141, 'red tile': 1150}
FAMILIES = ('steel', 'stone', 'thin', *BEVELS, *TILES)

# every colour that text, bars or lines use in at least two real interfaces; the common ones by name
COLOURS = dict(orange=0xff981f, black=0, white=0xffffff, bevel_dark=0x0e0e0c, bevel_light=0x474745, red=0xff0000, grey=0x9f9f9f, yellow=0xffff00, brown_dark=0x383023, mid_grey=0x808080,
               brown_light=0x5a5245, deep_orange=0xff7d1f, light_orange=0xffb83f, light_grey=0xbfbfbf, green=0x0dc10d, olive=0x5d5848, silver=0xaaaaaa, parchment=0xebd5b2, umber=0x30201c,
               dim=0x7f7f7f, gold=0xffcc33, pale=0xcccccc, near_black=0x170801, dark_brown=0x403020, maroon=0x800000, khaki=0x726451, bright_green=0x00ff00, rule=0x2e2b23, brown=0x46320a,
               amber=0xffa82f, dark_rule=0x28251e, dark_red=0xbb0000, lavender=0xccccff, off_white=0xeaeaea, health_red=0xcc0000, health_green=0x00cc00, frame=0x191511, blue=0x0000ff,
               cream=0xf5e9d5, hud_red=0xc80000, hud_dark_green=0x009000, hud_green=0x00c800, sky=0x9fd6ff, ice=0x99e7ff, teal=0x1a88a2, deep_teal=0x03171b, violet=0xd299ff, meter_dark=0x2d2b00, meter=0xdbd300)
OTHER = {int(x, 16) for x in '''ff9933 cfcfcf 202020 303030 008000 999999 4c3d26 888800 2a1e06 ff891f ffaa44 404040 505050 333333 282315 37242b 333300 fcfce7 00c000 c00000 2f2a25 494034 ff991f ff6600 990000
585040 666666 faa500 dfdfdf 29ffbd ffc920 ff9720 ff9800 140b02 f7f0df eb9a2f 321e25 2d0000 b70000 140d20 563a8c 5a7b86 ff9820 7f7fff 339900 cc6600 005f00 11d311 ac1414 bf751d 525252 676725 ee1111
ff9900 ffa53d ff3333 302c27 0000cc 1d7878 c8c8c8 191919 0a2133 0e2537 12293b 162d3f 1a3143 1e3547 22394b 263d4f 2a4153 2e4557 32495b 364d5f f5bf18 8080ff 888888 9e9e9e 6b6b69 322b19 281515'''.split()}
KNOWN = set(COLOURS.values()) | OTHER
NAME = {}
for _k, _v in COLOURS.items(): NAME.setdefault(_v, _k)
DARK_TEXT = {0, 0x403020, 0x46320a, 0x800000, 0x0000ff, 0x4c3d26, 0x282315, 0x37242b, 0x2f2a25, 0x505050}       # never shadowed; every light text is


class UIError(Exception): pass


def colour(c, any_ok=False):
    if isinstance(c, str):
        if c not in COLOURS: raise UIError(f'no colour named {c!r}. Names: {", ".join(COLOURS)}')
        return COLOURS[c]
    if c & 0xffffff not in KNOWN and not any_ok: raise UIError(f'colour {c:06x} is in no two real interfaces; use a named one, or any_ok=True and say why')
    return c & 0xffffff


def frame(family, W, H, title=False, close=False, band=None):
    """The pieces of a box, without its well. title: the line under a title. band: the row of a table's heading line (thin only)."""
    if family == 'steel':
        p = [(310, 0, 0, 25, 30), (311, W - 25, 0, 25, 30), (312, 0, H - 30, 25, 30), (313, W - 25, H - 30, 25, 30), (172, -15, 30, 36, H - 60), (315, W - 21, 30, 36, H - 60), (314, 25, -15, W - 50, 36), (173, 25, H - 21, W - 50, 36)]
        return [(*q, True) for q in p + [(2546, 5, 14, W - 10, 26)] * bool(title) + [(535, W - 29, 6, 26, 23)] * bool(close)]
    if family == 'stone':
        p = [(824, 0, 0, 32, 32), (825, W - 32, 0, 32, 32), (826, 0, H - 32, 32, 32), (827, W - 32, H - 32, 32, 32), (820, 32, -13, W - 64, 32), (822, 32, H - 20, W - 64, 32), (821, -13, 32, 32, H - 64), (823, W - 20, 32, 32, H - 64)]
        return [(*q, True) for q in p + [(829, 0, 17, 32, 32), (830, W - 32, 17, 32, 32), (828, 11, 15, W - 22, 32)] * bool(title) + [(831, W - 26, 10, 16, 16)] * bool(close)]
    if family == 'thin':
        p = [(987, 16, -13, W - 32, 32), (989, 16, H - 20, W - 32, 32), (988, -14, 16, 32, H - 32), (990, W - 20, 16, 32, H - 32), (991, 0, 0, 32, 32), (992, W - 32, 0, 32, 32), (993, 0, H - 32, 32, 32), (994, W - 32, H - 32, 32, 32)]
        return [(*q, True) for q in p + ([(995, 0, band - 17, W, 32), (996, 0, band - 15, 32, 32), (997, W - 32, band - 15, 32, 32)] if band is not None else [])]
    if family in BEVELS:
        c, e, _ = BEVELS[family]
        return [(*q, True) for q in ((c, 0, 0, 9, 9), (c + 1, W - 9, 0, 9, 9), (c + 2, 0, H - 9, 9, 9), (c + 3, W - 9, H - 9, 9, 9), (e, 0, 9, 9, H - 18), (e + 1, 9, 0, W - 18, 9), (e + 2, W - 9, 9, 9, H - 18), (e + 3, 9, H - 9, W - 18, 9))]
    if family in TILES:
        t = TILES[family]; xs, ys = ((0, 6), (6, W - 12), (W - 6, 6)), ((0, 6), (6, H - 12), (H - 6, 6))
        return [(t + 3 * j + i, xs[i][0], ys[j][0], xs[i][1], ys[j][1], i == 1 or j == 1) for j in range(3) for i in range(3)]
    raise UIError(f'no frame family {family!r}: {", ".join(FAMILIES)}')


CORNERS = dict(steel=(310, 311, 312, 313), stone=(824, 825, 826, 827), thin=(991, 992, 993, 994), **{f: tuple(range(v[0], v[0] + 4)) for f, v in BEVELS.items()}, **{f: (t, t + 2, t + 6, t + 8) for f, t in TILES.items()})
PIECES = {f: {q[0] for q in frame(f, 100, 100)} for f in FAMILIES}
EXTRA = {2546, 535, 536, 828, 829, 830, 831, 995, 996, 997}


class Parts:
    """A growing component list. Every place is counted from the parent's top left corner; later parts are drawn over earlier ones."""

    def __init__(self, group): self.group, self.comps, self.names = group, [], {}

    def add(self, kind, parent, x, y, w, h, name=None, **kw):
        f = len(self.comps); self.comps.append(dict(id=self.group << 16 | f, group=self.group, file=f, kind=kind, parent=None if parent is None else self.group << 16 | parent, raw_position=[x, y], raw_size=[w, h], **kw))
        if name:
            if name in self.names: raise UIError(f'two parts are named {name!r}')
            self.names[name] = f
        return f

    def layer(self, parent, x, y, w, h, name=None, **kw): return self.add(0, parent, x, y, w, h, name, **kw)

    def sprite(self, parent, sid, x, y, w, h, tiled=True, name=None, **kw): return self.add(5, parent, x, y, w, h, name, sprites=[sid, -1], sprite_tiling=bool(tiled), **kw)

    def rect(self, parent, x, y, w, h, c, filled=True, name=None, **kw): return self.add(3, parent, x, y, w, h, name, colors=[c, 0, 0, 0], filled=filled, **kw)

    def text(self, parent, x, y, w, h, s, font='p12', c=0xff981f, align=(1, 1), line=0, name=None, **kw):
        return self.add(4, parent, x, y, w, h, name, text=s, font=FONTS.get(font, font), colors=[c, 0, 0, 0], text_shadow=c not in DARK_TEXT, text_alignment=list(align), line_height=line, **kw)

    def frame(self, parent, family, W, H, **kw):
        for s, x, y, w, h, t in frame(family, W, H, **kw): self.sprite(parent, s, x, y, w, h, t)

    def well(self, parent, kind, x, y, w, h, **kw): return self.sprite(parent, WELLS.get(kind, kind), x, y, w, h, **kw)

    def two_tone(self, parent, x, y, w, h, outer=0x0e0e0c, inner=0x474745): self.rect(parent, x, y, w, h, outer, False); self.rect(parent, x + 1, y + 1, w - 2, h - 2, inner, False)

    def hp_bar(self, parent, x, y, w, now, top, base=0xc80000, fill=0x00c800, value=True, name='hp'):
        """The bar of the game's own boss health display, 21 high. The fill keeps its size and slides under a cut: a server can move a
        component but not resize it, and the picture is the same."""
        b = self.layer(parent, x, y, w, 21); self.rect(b, 1, 1, w - 2, 19, COLOURS['frame'], False); i = self.layer(b, 2, 2, w - 4, 17); W = w - 4
        self.rect(i, 0, -2, W, 21, base); self.rect(i, W * now // top - W, -2, W, 21, fill, name=f'{name}.fill')
        if value: self.text(b, 0, 1, w, 21, f'{now} / {top}', 'p11', COLOURS['off_white'], name=f'{name}.text')
        return b

    def hp_hud(self, parent, x, y, title, now, top, W=150):
        """HPBAR_HUD (303) as the live game shows it, exact at W 150."""
        b = self.layer(parent, x, y, W, 42); self.rect(b, 1, 1, W - 2, 40, COLOURS['frame'], False); self.well(b, 'dark', 2, 2, W - 4, 38)
        self.text(self.layer(b, 0, 0, W, 19), 8, 2, W - 16, 19, title, 'p11'); self.hp_bar(b, 3, 18, W - 6, now, top); return b
