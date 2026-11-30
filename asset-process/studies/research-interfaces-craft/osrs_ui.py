"""osrs_ui.py: composable OSRS interface / HUD builder (research track #4). ALL DEFAULTS UNTESTED until the owner
judges them.

Authors describe an interface as a tree of widgets; osrs_ui lays it out (measuring every string with the real cache
fonts), refuses layouts that would overlap or clip, and emits the static component list (the `proof/rebuild-148.json`
form) that the exact renderer (research-interfaces/iface.py), the gate (ifgate.py) and the TSPS delivery channel
(to_tsps.py -> registerCustomInterface) all take. Frames, wells, buttons and bars are the RECIPES of INTERFACES.md
v2 (via ifkit.py, pixel-exact over hundreds of real boxes); nothing here is a hand-drawn rectangle where Jagex uses
sprites.

    from osrs_ui import *
    ui = Interface(30920)                                   # modal; Interface(30921, pane='hud') for an overlay
    ui.root = Window('Eclipse Sanctum', 300, 250, body=VStack([
        ItemGrid(4, 2, items=[(995, 25000), (565, 300)]),
        HStack([IconButton('bin'), Spacer(flex=1), IconButton('coins'), IconButton('sack')], gap=4),
    ]))
    ui.save('chest.json')                                   # then: P uicheck.py chest.json

Coordinates are pixels. Colours are palette NAMES from INTERFACES.md section 12 ('orange', 'white', 'hud green', ...)
or 0xRRGGBB values that are in that palette; anything else raises UIError (pass unlisted_ok=True to override, and say
why in your report). Fonts are 'p11', 'p12', 'b12', 'q8' only (98.7% of the 9,277 visible texts of 973 drawn states).
"""
import json
from pathlib import Path

import uilib as U
from uilib import C, PAL, iface, ifkit, R

FONTS = {'p11': 494, 'p12': 495, 'b12': 496, 'q8': 497}
# colours a real HUD uses that the palette lacks (one group each): NIGHTMARE_TOTEMS 413 meters
EXTRA_COLOURS = {'meter base': 0x2d2b00, 'meter yellow': 0xdbd300}
PALETTE = dict(PAL.NAMED)
PALETTE.update(EXTRA_COLOURS)
ALLOWED = set(PALETTE.values()) | set(PAL.OTHER)
ICONS = {  # chest-style icon buttons, measured on 23/539/771/246 (back 170 36x36) and 868 (back 761 40x40)
    'bin': (1235, (3, 7)), 'coins': (1227, (4, 7)), 'sack': (1226, (2, 7)),
}
ICON_OFFSET_761 = (5, 9)
SHADOW = ifkit.shadow_for


class UIError(Exception):
    pass


class LayoutError(UIError):
    pass


def colour(c, unlisted_ok=False):
    if isinstance(c, str):
        if c not in PALETTE:
            raise UIError(f'unknown palette name {c!r}')
        return PALETTE[c]
    c = int(c) & 0xffffff
    if c not in ALLOWED and not unlisted_ok:
        raise UIError(f'colour {c:06x} is not in the measured palette (INTERFACES.md 12); use a palette name')
    return c


_fonts = {}


def font(name):
    if name not in FONTS:
        raise UIError(f'font {name!r}: use p11, p12, b12 or q8')
    fid = FONTS[name]
    if fid not in _fonts:
        _fonts[fid] = C.font(R.cache(), fid)
    return _fonts[fid]


def text_size(s, fname, line_height=0, shadow=True):
    """(w, h) of the letters box iface.py draws for `s` (lines split by <br>), shadow included."""
    f = font(fname)
    lines = s.split('<br>')
    w = max(iface.text_width(f.metrics, ln, []) for ln in lines)
    lh = line_height or f.metrics.ascent
    h = f.max_ascent + f.max_descent + (len(lines) - 1) * lh
    return w + (1 if shadow else 0), h


# ---------------------------------------------------------------------------------------------------- nodes
class Node:
    flex = 0

    def pref(self):
        return (0, 0)

    def emit(self, ui, parent, x, y, w, h):
        raise NotImplementedError

    def _check_fits(self, w, h, what=None):
        pw, ph = self.pref()
        if pw > w or ph > h:
            raise LayoutError(f'{what or type(self).__name__} needs {pw}x{ph}, given {w}x{h}')


class Spacer(Node):
    def __init__(self, w=0, h=0, flex=0):
        self.w, self.h, self.flex = w, h, flex

    def pref(self):
        return (self.w, self.h)

    def emit(self, ui, parent, x, y, w, h):
        pass


class Label(Node):
    """A text. font p11/p12/b12/q8; colour by palette name; shadow by the light/dark rule unless given (98.7-99.9%
    of orange/white/red/grey/yellow text carries it, 0% of dark-brown 403020); align 'left'|'centre'|'right',
    valign 'top'|'centre'|'bottom'. Lines are explicit: 'a<br>b'. emphasis: {'part': 'light orange'} -> <col> spans.
    The component's box is the rectangle the layout gives it; the label refuses a box smaller than its letters."""
    AL = {'left': 0, 'centre': 1, 'center': 1, 'right': 2, 'top': 0, 'bottom': 2}

    def __init__(self, text, font='p12', colour='orange', align='centre', valign='centre', shadow=None,
                 line_height=0, emphasis=None, w=None, h=None, unlisted_ok=False, flex=0):
        self.text, self.font, self.align, self.valign = text, font, align, valign
        self.col = globals()['colour'](colour, unlisted_ok)
        self.shadow = SHADOW(self.col) if shadow is None else bool(shadow)
        self.lh, self.w, self.h, self.flex = line_height, w, h, flex
        self.emphasis = {k: globals()['colour'](v, unlisted_ok) for k, v in (emphasis or {}).items()}
        globals()['font'](font)

    def markup(self):
        s = self.text
        for part, c in self.emphasis.items():
            s = s.replace(part, f'<col={c:06x}>{part}</col>')
        return s

    def pref(self):
        tw, th = text_size(self.text, self.font, self.lh, self.shadow)
        return (max(tw, self.w or 0), max(th, self.h or 0))

    def emit(self, ui, parent, x, y, w, h):
        self._check_fits(w, h, f'Label {self.text!r}')
        return ui.kit.text(parent, x, y, w, h, self.markup(), self.font, self.col, self.shadow,
                           (self.AL[self.align], self.AL[self.valign]), self.lh)


class Fixed(Node):
    """Give a child an exact size (the child is laid out inside it)."""

    def __init__(self, child, w=None, h=None, flex=0):
        self.child, self.w, self.h, self.flex = child, w, h, flex

    def pref(self):
        cw, ch = self.child.pref()
        return (self.w if self.w is not None else cw, self.h if self.h is not None else ch)

    def emit(self, ui, parent, x, y, w, h):
        fw = self.w if self.w is not None else w
        fh = self.h if self.h is not None else h
        if fw > w or fh > h:
            raise LayoutError(f'Fixed {fw}x{fh} does not fit its {w}x{h} slot')
        return self.child.emit(ui, parent, x, y, fw, fh)


class Stack(Node):
    """VStack / HStack. gap between children; pad (l, t, r, b); cross 'stretch'|'start'|'centre'|'end';
    justify 'start'|'centre'|'end'|'between'. Children with flex > 0 share the spare main-axis space. Raises
    LayoutError when the children do not fit (no overlap, no clipping by construction)."""
    axis = 1

    def __init__(self, children, gap=4, pad=(0, 0, 0, 0), cross='stretch', justify='start', flex=0, layer=True):
        self.children, self.gap, self.pad, self.cross, self.justify, self.flex = list(children), gap, pad, cross, \
            justify, flex
        self.layer = layer

    def pref(self):
        ps = [c.pref() for c in self.children]
        a = self.axis
        main = sum(p[a] for p in ps) + self.gap * max(len(ps) - 1, 0)
        cross = max((p[1 - a] for p in ps), default=0)
        l, t, r, b = self.pad
        return (main + l + r, cross + t + b) if a == 0 else (cross + l + r, main + t + b)

    def emit(self, ui, parent, x, y, w, h):
        self._check_fits(w, h)
        if self.layer:
            parent = ui.kit.layer(parent, x, y, w, h)
            x = y = 0
        l, t, r, b = self.pad
        ix, iy, iw, ih = x + l, y + t, w - l - r, h - t - b
        a = self.axis
        avail = (iw, ih)[a]
        ps = [c.pref() for c in self.children]
        spare = avail - (sum(p[a] for p in ps) + self.gap * max(len(ps) - 1, 0))
        flex = sum(c.flex for c in self.children)
        pos = 0
        gap = self.gap
        if flex == 0:
            if self.justify == 'centre':
                pos = spare // 2
            elif self.justify == 'end':
                pos = spare
            elif self.justify == 'between' and len(ps) > 1:
                gap = self.gap + spare // (len(ps) - 1)
        given = spare
        for c, p in zip(self.children, ps):
            m = p[a]
            if flex and c.flex:
                add = spare * c.flex // flex
                given -= add
                m += add
            cross_avail = (ih, iw)[a]
            cs = cross_avail if self.cross == 'stretch' else p[1 - a]
            co = 0 if self.cross in ('stretch', 'start') else (cross_avail - cs) // 2 if self.cross == 'centre' \
                else cross_avail - cs
            if a == 1:
                c.emit(ui, parent, ix + co, iy + pos, cs, m)
            else:
                c.emit(ui, parent, ix + pos, iy + co, m, cs)
            pos += m + gap


class VStack(Stack):
    axis = 1


class HStack(Stack):
    axis = 0


class Grid(Node):
    """Children in rows of `cols`, every cell the size of the largest child (or `cell`)."""

    def __init__(self, children, cols, gap=(4, 4), cell=None, flex=0):
        self.children, self.cols, self.gap, self.cell, self.flex = list(children), cols, gap, cell, flex

    def _cell(self):
        if self.cell:
            return self.cell
        ps = [c.pref() for c in self.children] or [(0, 0)]
        return (max(p[0] for p in ps), max(p[1] for p in ps))

    def pref(self):
        cw, ch = self._cell()
        rows = (len(self.children) + self.cols - 1) // self.cols
        return (self.cols * cw + (self.cols - 1) * self.gap[0], rows * ch + max(rows - 1, 0) * self.gap[1])

    def emit(self, ui, parent, x, y, w, h):
        self._check_fits(w, h)
        cw, ch = self._cell()
        lay = ui.kit.layer(parent, x, y, w, h)
        for k, c in enumerate(self.children):
            r, q = divmod(k, self.cols)
            c._check_fits(cw, ch) if hasattr(c, '_check_fits') else None
            c.emit(ui, lay, q * (cw + self.gap[0]), r * (ch + self.gap[1]), cw, ch)


class Place(Node):
    """Absolute placement inside a layer: items = [(x, y, w, h, node)]. For rebuilding a measured panel. Refuses an
    item outside the layer; overlapping items must be declared (allow_overlap) because the draw order decides."""

    def __init__(self, items, w=None, h=None, allow_overlap=False, flex=0):
        self.items, self.w, self.h, self.allow_overlap, self.flex = items, w, h, allow_overlap, flex

    def pref(self):
        if self.w is not None and self.h is not None:
            return (self.w, self.h)
        return (max((x + w for x, y, w, h, n in self.items), default=0),
                max((y + h for x, y, w, h, n in self.items), default=0))

    def emit(self, ui, parent, x, y, w, h):
        lay = ui.kit.layer(parent, x, y, w, h)
        for k, (ax, ay, aw, ah, n) in enumerate(self.items):
            if ax < 0 or ay < 0 or ax + aw > w or ay + ah > h:
                raise LayoutError(f'Place item {k} ({ax},{ay},{aw},{ah}) outside its {w}x{h} layer')
            if not self.allow_overlap:
                for bx, by, bw, bh, _ in self.items[k + 1:]:
                    if ax < bx + bw and bx < ax + aw and ay < by + bh and by < ay + ah:
                        raise LayoutError(f'Place item {k} overlaps another; pass allow_overlap=True if meant')
            n.emit(ui, lay, ax, ay, aw, ah)


# ---------------------------------------------------------------------------------------------- frames & boxes
class Well(Node):
    """A tiled backing (INTERFACES.md 3): 'backing' 297, 'light well' 1040, 'dark well' 897, 'beige well' 1545.
    Opaque, unflipped, tiled from its own corner unless told otherwise (real translucency values: 100/120/125/150)."""

    def __init__(self, kind='dark well', child=None, transparency=0, flip_h=False, pad=(0, 0, 0, 0), w=None, h=None,
                 flex=0):
        self.kind, self.child, self.tr, self.flip_h, self.pad, self.w, self.h, self.flex = kind, child, transparency, \
            flip_h, pad, w, h, flex

    def pref(self):
        cw, ch = self.child.pref() if self.child else (0, 0)
        l, t, r, b = self.pad
        return (max(cw + l + r, self.w or 0), max(ch + t + b, self.h or 0))

    def emit(self, ui, parent, x, y, w, h):
        lay = ui.kit.layer(parent, x, y, w, h)
        ui.kit.well(lay, self.kind, 0, 0, w, h, self.tr, self.flip_h)
        if self.child:
            l, t, r, b = self.pad
            self.child.emit(ui, lay, l, t, w - l - r, h - t - b)
        return lay


BEVEL_FAMILIES = {'dark bevel': 'dark bevel box', 'medium bevel': 'medium bevel box', 'light bevel': 'light bevel box',
                  'beige bevel': 'beige bevel box'}


class Inset(Node):
    """A framed inner box in one of the measured families, its child inside with `pad`:
    'dark bevel' | 'medium bevel' | 'light bevel' | 'beige bevel' (9px corners, own backing; 2.4/2.6),
    'steel' (2.2, contents before frame), 'thin' (2.5; header_line = the band's 3px line y; contents before frame),
    'grey tile' | 'red tile' (2.7), 'two-tone' (2.8 outlines 0e0e0c/474745). backing: True (family default),
    False, or a well name."""

    def __init__(self, child=None, family='dark bevel', pad=(6, 6, 6, 6), backing=True, header_line=None,
                 w=None, h=None, flex=0, backing_transparency=0):
        self.child, self.family, self.pad, self.backing, self.header_line = child, family, pad, backing, header_line
        self.w, self.h, self.flex, self.btr = w, h, flex, backing_transparency

    def pref(self):
        cw, ch = self.child.pref() if self.child else (0, 0)
        l, t, r, b = self.pad
        return (max(cw + l + r, self.w or 0), max(ch + t + b, self.h or 0))

    def emit(self, ui, parent, x, y, w, h):
        K = ui.kit
        lay = K.layer(parent, x, y, w, h)
        f = self.family
        l, t, r, b = self.pad

        def child():
            if self.child:
                self.child.emit(ui, lay, l, t, w - l - r, h - t - b)
        if f in BEVEL_FAMILIES:
            K.bevel_box(lay, BEVEL_FAMILIES[f], w, h, backing=self.backing)
            child()
        elif f in ('grey tile', 'red tile'):
            K.tile_box(lay, f + ' box', w, h)
            child()
        elif f == 'steel':
            if self.backing:
                K.sprite(lay, ifkit.BACKING if self.backing is True else ifkit.WELLS[self.backing], 1, 1, w - 2, h - 2)
            child()
            K.steel_panel(lay, w, h, None, close=False, backing=False)
        elif f == 'thin':
            bk = None if not self.backing else ('backing' if self.backing is True else self.backing)
            if bk:
                K.well(lay, bk, 0, 0, w, h, self.btr)
            child()
            K.thin_box(lay, w, h, band_line_y=self.header_line)
        elif f == 'two-tone':
            child()
            K.two_tone(lay, 0, 0, w, h)
        else:
            raise UIError(f'unknown inset family {f!r}')
        return lay


class Window(Node):
    """The modal panel: titled steel border 2.1 (26 of 28 TSPS-exact modals; 'stone' 2.3 on request), b12 orange
    shadowed title centred in (6, 6, W-12, 24), close 535 at (W-29, 6) (25 of 28), content after the frame in
    (10, 40, W-20, H-50) (the commonest margins). Centred in the 512x334 modal unless at=(x, y)."""

    def __init__(self, title, w, h, body=None, close=True, frame='steel', pad=(10, 40, 10, 10), at=None, extras=()):
        self.title, self.w, self.h, self.body, self.close, self.frame, self.pad, self.at = title, w, h, body, close, \
            frame, pad, at
        self.extras = list(extras)   # [(x, y, w, h, node)] in panel coordinates, drawn after the body (e.g. a tab)
        if w > 512 or h > 334:
            raise LayoutError(f'window {w}x{h} does not fit the 512x334 modal')
        tw, th = text_size(title, 'b12')
        if tw > w - 62:
            raise LayoutError(f'title {title!r} ({tw}px) collides with the close button in a {w}px window')

    def pref(self):
        return (self.w, self.h)

    def emit(self, ui, parent, x=0, y=0, w=None, h=None):
        K = ui.kit
        W, H = self.w, self.h
        root = K.layer(parent, *(self.at or (0, 0)), W, H, centred=self.at is None)
        if self.frame == 'steel':
            K.steel_panel(root, W, H, self.title, close=self.close)
        elif self.frame == 'stone':
            K.stone_panel(root, W, H, self.title, close=self.close)
        else:
            raise UIError('frame: steel or stone')
        if self.body:
            l, t, r, b = self.pad
            self.body._check_fits(W - l - r, H - t - b, 'window body') if hasattr(self.body, '_check_fits') else None
            self.body.emit(ui, root, l, t, W - l - r, H - t - b)
        for ex, ey, ew, eh, node in self.extras:
            if ex < 0 or ey < 0 or ex + ew > W or ey + eh > H:
                raise LayoutError(f'window extra at ({ex},{ey},{ew},{eh}) outside the {W}x{H} window')
            node.emit(ui, root, ex, ey, ew, eh)
        return root


# --------------------------------------------------------------------------------------------- controls
class Button(Node):
    """A text button: a box family with its label filling it (INTERFACES.md 5.4/6). Default dark bevel, p12 orange
    shadowed centred (70 uses in 34 groups). Height default 25 (tile buttons 80x25/89x25, bevel 120x30/130x28)."""

    def __init__(self, text, family='dark bevel', font='p12', colour='orange', w=None, h=25, padx=10, flex=0):
        self.label = Label(text, font, colour)
        self.family, self.w, self.h, self.padx, self.flex = family, w, h, padx, flex

    def pref(self):
        lw, lh = self.label.pref()
        return (max(self.w or 0, lw + 2 * self.padx), max(self.h, lh + 4))

    def emit(self, ui, parent, x, y, w, h):
        self._check_fits(w, h)
        lay = Inset(None, self.family, pad=(0, 0, 0, 0)).emit(ui, parent, x, y, w, h)
        self.label.emit(ui, lay, 0, 0, w, h)
        return lay


class IconButton(Node):
    """Chest-style icon button: slot back 170 (36x36; ToB/CoX/ToA/Colosseum) or 761 (40x40; Moons) with a 29x22
    icon: 'bin' 1235, 'coins' 1227, 'sack' 1226, at the measured offsets; or icon=<sprite id>."""

    def __init__(self, icon, back=170, flex=0):
        self.back, self.flex = back, flex
        if isinstance(icon, str):
            self.sid, off = ICONS[icon]
        else:
            self.sid, off = icon, None
        self.off = ICON_OFFSET_761 if back == 761 else off
        self.size = 40 if back == 761 else 36

    def pref(self):
        return (self.size, self.size)

    def emit(self, ui, parent, x, y, w, h):
        lay = ui.kit.layer(parent, x, y, self.size, self.size)
        ui.kit.sprite(lay, self.back, 0, 0, self.size, self.size, tiled=False)
        sh = C.sprite_sheet(R.cache(), self.sid)
        sw, shh = sh.width, sh.height
        ox, oy = self.off or ((self.size - sw) // 2, (self.size - shh) // 2)
        ui.kit.sprite(lay, self.sid, ox, oy, sw, shh, tiled=False)
        return lay


class Icon(Node):
    """A single cache sprite at its native size (an icon badge)."""

    def __init__(self, sid, flex=0):
        self.sid, self.flex = sid, flex
        sh = C.sprite_sheet(R.cache(), sid)
        self.sw, self.sh = sh.width, sh.height

    def pref(self):
        return (self.sw, self.sh)

    def emit(self, ui, parent, x, y, w, h):
        return ui.kit.sprite(parent, self.sid, x + (w - self.sw) // 2, y + (h - self.sh) // 2, self.sw, self.sh,
                             tiled=False)


class TabBar(Node):
    """Tabs as grey tile boxes (2.7; 383's tab 57x20, p11 orange shadowed centred). The active tab's label is white
    (UNTESTED: no real multi-tab state was measured)."""

    def __init__(self, tabs, active=0, tab_w=None, tab_h=20, gap=2, font='p11', flex=0):
        self.tabs, self.active, self.tab_w, self.tab_h, self.gap, self.font, self.flex = tabs, active, tab_w, tab_h, \
            gap, font, flex

    def _w(self):
        return self.tab_w or max(text_size(t, self.font)[0] for t in self.tabs) + 12

    def pref(self):
        return (len(self.tabs) * self._w() + (len(self.tabs) - 1) * self.gap, self.tab_h)

    def emit(self, ui, parent, x, y, w, h):
        self._check_fits(w, h)
        tw = self._w()
        lay = ui.kit.layer(parent, x, y, w, self.tab_h)
        for k, t in enumerate(self.tabs):
            Button(t, 'grey tile', self.font, 'white' if (self.active is not None and k == self.active) else 'orange',
                   tw, self.tab_h, 0) \
                .emit(ui, lay, k * (tw + self.gap), 0, tw, self.tab_h)


class ItemGrid(Node):
    """An item grid laid out by the inv_init rule (INTERFACES.md 8): 36x32 slots, first flush top-left, last flush
    bottom-right. pitch (x, y) default 42x36 (the inventory pitch; 9 of 31 measured grids, the commonest). The grid
    layer is declared in the JSON ("grids") for the gate; each slot is a 36x32 layer; items [(id, qty)] are drawn
    on the proof boards by the client's own icon function (the server fills them in the game)."""

    def __init__(self, cols, rows, items=(), pitch=(42, 36), slot_backs=False, stackable=(), flex=0):
        self.cols, self.rows, self.items, self.pitch, self.backs, self.flex = cols, rows, list(items), pitch, \
            slot_backs, flex
        self.stackable = set(stackable)
        if len(self.items) > cols * rows:
            raise LayoutError(f'{len(self.items)} items in a {cols}x{rows} grid')
        if pitch[0] < 36 or pitch[1] < 32:
            raise LayoutError('pitch below the 36x32 slot: slots would overlap')

    def pref(self):
        return (36 + self.pitch[0] * (self.cols - 1), 32 + self.pitch[1] * (self.rows - 1))

    def emit(self, ui, parent, x, y, w, h):
        self._check_fits(w, h)
        gw, gh = self.pref()
        lay = ui.kit.layer(parent, x + (w - gw) // 2, y, gw, gh)
        ui.grids.append(dict(layer=lay, columns=self.cols, rows=self.rows))
        for k in range(self.cols * self.rows):
            r, q = divmod(k, self.cols)
            sx, sy = q * self.pitch[0], r * self.pitch[1]
            if self.backs:
                ui.kit.sprite(lay, 170, sx, sy - 2, 36, 36, tiled=False)
            slot = ui.kit.layer(lay, sx, sy, 36, 32)
            if k < len(self.items):
                iid, qty = self.items[k] if isinstance(self.items[k], (tuple, list)) else (self.items[k], 1)
                ui.items.append(dict(file=slot, item=iid, qty=qty, stackable=iid in self.stackable or qty != 1))
        return lay


class Table(Node):
    """Thin-border box with a header band (INTERFACES.md 2.5 + 5.5): equal columns, headings b12 orange centred in
    (col x, 0, col w, L+3), body cells in (col x, L+3, col w, H-L-4); optional translucent light-well stripes
    [(y, h, transparency)] (648: (30, 23, 125)) drawn before the frame."""

    def __init__(self, headings, cells=None, header_line=27, stripes=(), w=None, h=None, flex=0, backing=None):
        self.headings, self.cells, self.L, self.stripes, self.w, self.h, self.flex = headings, cells or [], \
            header_line, list(stripes), w, h, flex
        self.backing = backing

    def pref(self):
        return (self.w or 0, self.h or self.L + 3 + 20)

    def emit(self, ui, parent, x, y, w, h):
        K = ui.kit
        lay = K.layer(parent, x, y, w, h)
        if self.backing:
            K.well(lay, self.backing, 0, 0, w, h)
        for sy, sh, tr in self.stripes:
            K.well(lay, 'light well', 1, sy, w - 2, sh, tr)
        n = len(self.headings)
        cw = w // n
        L = self.L
        for k, head in enumerate(self.headings):
            if head:
                Label(head, 'b12', 'orange').emit(ui, lay, k * cw, 0, cw, L + 3)
        for k, cell in enumerate(self.cells):
            if cell is not None:
                cell.emit(ui, lay, k * cw, L + 3, cw, h - L - 4)
        K.thin_box(lay, w, h, band_line_y=L)
        return lay


class StatBar(Node):
    """A bar. style 'hp' = HPBAR_HUD 303's bar (21px layer: 1px 191511 rim, 17px fill: hud red c80000 under
    hud green 00c800, value p11 off-white eaeaea shadowed centred); style 'meter' = NIGHTMARE_TOTEMS 413's meter
    (11px: 191511 rim around a 9px 2d2b00 base and dbd300 fill)."""

    def __init__(self, current, maximum, style='hp', base=None, fill=None, value=True, w=None, flex=0):
        self.cur, self.max, self.style, self.value, self.w, self.flex = current, maximum, style, value, w, flex
        self.base = colour(base or ('hud red' if style == 'hp' else 'meter base'))
        self.fill = colour(fill or ('hud green' if style == 'hp' else 'meter yellow'))

    def pref(self):
        return (self.w or 40, 21 if self.style == 'hp' else 11)

    def emit(self, ui, parent, x, y, w, h):
        K = ui.kit
        if self.style == 'hp':          # 303: bar layer (3, 18, W-6, 21) of the box
            bl = K.layer(parent, x, y, w, 21)
            K.rect(bl, 1, 1, w - 2, 19, 0x191511, False)
            inner = K.layer(bl, 2, 2, w - 4, 17)
            f = (w - 4) * self.cur // self.max
            K.rect(inner, 0, -2, w - 4, 21, self.base)
            if f:
                K.rect(inner, 0, -2, f, 21, self.fill)
            if self.value:
                K.text(bl, 0, 1, w, 21, f'{self.cur} / {self.max}', 'p11', 0xeaeaea, True, (1, 1))
            return bl
        bl = K.layer(parent, x, y + (h - 11) // 2, w, 11)   # 413 meter: rim (0,0,w,11), base/fill (1,1,w-2,9)
        K.rect(bl, 0, 0, w, 11, 0x191511, False)
        K.rect(bl, 1, 1, w - 2, 9, self.base)
        f = (w - 2) * self.cur // self.max
        if f:
            K.rect(bl, 1, 1, f, 9, self.fill)
        return bl


class BossHud(Node):
    """Boss HUD for the HUD pane: HPBAR_HUD 303's box grammar (fill-parent root; box layer at (2, 25); 1px 191511
    frame at (1, 1, W-2, H-2); dark well 897 at (2, 2, W-4, H-4)); one 303 block per boss (name p11 orange
    shadowed centred in (8, 2, W-16, 19), bar layer (3, 18, W-6, 21)), stacked at a 40px pitch; then optional meter
    rows (label p11, 413 meter, optional icon badge) and a footer row (phase left, timer right; p11 white). With one
    boss, no meters and no footer at W=150 this is exactly 303 (the gate's 7.1 recipe)."""

    def __init__(self, bosses, meters=(), footer=None, w=150, at=(2, 25)):
        self.bosses, self.meters, self.footer, self.w, self.at = list(bosses), list(meters), footer, w, at

    def height(self):
        h = 2 + 40 * len(self.bosses)
        h += 16 * len(self.meters)
        if self.footer:
            h += 16
        if self.meters or self.footer:
            h += 3
        return h

    def emit(self, ui, parent=None, x=0, y=0, w=None, h=None):
        K = ui.kit
        root = K.layer(None, 0, 0, 0, 0, fill_parent=True)
        W, H = self.w, self.height()
        box = K.layer(root, self.at[0], self.at[1], W, H)
        K.rect(box, 1, 1, W - 2, H - 2, 0x191511, False)
        K.well(box, 'dark well', 2, 2, W - 4, H - 4)
        oy = 0
        for name, cur, mx in self.bosses:
            if text_size(name, 'p11')[0] > W - 16:
                raise LayoutError(f'boss name {name!r} wider than the HUD')
            nl = K.layer(box, 0, oy, W, 19)
            K.text(nl, 8, 2, W - 16, 19, name, 'p11', 0xff981f, True, (1, 1))
            StatBar(cur, mx, 'hp').emit(ui, box, 3, oy + 18, W - 6, 21)
            oy += 40
        rowy = oy + 2
        for m in self.meters:
            label, cur, mx = m[:3]
            icon = m[3] if len(m) > 3 else None
            row = K.layer(box, 5, rowy, W - 10, 14)
            lx = 0
            if icon is not None:
                ic = Icon(icon)
                ic.emit(ui, row, 0, 0, 14, 14)
                lx = 16
            lw = text_size(label, 'p11')[0]
            K.text(row, lx, 0, lw, 14, label, 'p11', 0xff981f, True, (0, 1))
            mx0 = lx + lw + 4
            if W - 10 - mx0 < 30:
                raise LayoutError('meter label leaves under 30px for its meter')
            StatBar(cur, mx, 'meter').emit(ui, row, mx0, 0, W - 10 - mx0, 14)
            rowy += 16
        if self.footer:
            left, right = self.footer
            row = K.layer(box, 5, rowy, W - 10, 14)
            K.text(row, 0, 0, W - 10, 14, left, 'p11', 0xffffff, True, (0, 1))
            K.text(row, 0, 0, W - 10, 14, right, 'p11', 0xffffff, True, (2, 1))
            if text_size(left, 'p11')[0] + text_size(right, 'p11')[0] + 6 > W - 10:
                raise LayoutError('footer texts collide')
        return root


# ---------------------------------------------------------------------------------------------- interface
class Interface:
    """One interface group. pane 'modal' (main modal 512x334) or 'hud' (overlay: a fill-parent root in the HUD
    pane). Set .root to a Window (modal) or a BossHud / overlay node, then save()."""

    def __init__(self, group=30920, pane='modal'):
        self.group, self.pane = group, pane
        self.kit = ifkit.Kit(group)
        self.grids, self.items = [], []
        self.root = None

    def build(self):
        self.kit = ifkit.Kit(self.group)
        self.grids, self.items = [], []
        self.root.emit(self, None, 0, 0, 512, 334)
        return self.kit.comps

    def save(self, path, **meta):
        comps = self.build()
        d = dict(group=self.group, overlay=self.pane == 'hud', pane=self.pane, built_by='osrs_ui.py (UNTESTED)',
                 grids=self.grids, items=self.items, components=comps)
        d.update(meta)
        Path(path).write_text(json.dumps(d, indent=1))
        return path


__all__ = ['Interface', 'Window', 'VStack', 'HStack', 'Grid', 'Place', 'Spacer', 'Fixed', 'Label', 'Well', 'Inset',
           'Button', 'IconButton', 'Icon', 'TabBar', 'ItemGrid', 'Table', 'StatBar', 'BossHud', 'UIError',
           'LayoutError', 'colour', 'text_size', 'PALETTE']


def letters_size(s, fname, line_height=0, shadow=True, colour=0xff981f, align=0):
    """{(w, h)} of the pixels the letters (and shadow) actually cover, drawn alone by iface.py with the given line
    alignment (0 left, 1 centre, 2 right): what a rules sheet's 'letters' column gives (INTERFACES.md 5.1). A set,
    because centred lines round differently in odd and even boxes."""
    import numpy as np
    f = font(fname)
    out = set()
    for bw in (560, 561):
        ras = iface.Raster(600, 200, 0xff00ff00)
        iface.draw_paragraph(ras, f, s, [10, 10, bw, 160], dict(color=colour, shadow=0 if shadow else None, alpha=255),
                             [align, 0], line_height, [])
        m = (ras.rgb() != np.array([0, 255, 0])).any(-1)
        ys, xs = np.nonzero(m)
        if len(xs):
            out.add((int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1)))
    return out


__all__.append('letters_size')
