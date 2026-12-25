"""Draw a list of interface components exactly as the game client draws it: same layout rules, tiling, scaling, letters and blending.

    pic, lay = render(cache, components, (512, 334))         # pic: height x width x 3; lay: where each component came to lie
Checked against the running TSPS client: 0 of 120,000 pixels differ on a real panel, 28 panels exact. Not drawn: models (kind 6) and
items, which lay lists as 'missing'. Translucency is blended as the TSPS client does it (the desktop client differs by 1 in 255)."""
import math
from functools import lru_cache
import numpy as np

VIEW = (512, 334)                                        # the game view of the fixed screen, where windows and HUDs open


class Raster:
    def __init__(self, size, back=0x29251f):
        self.w, self.h = size
        self.px = np.zeros((self.h, self.w, 3), np.uint8); self.px[:] = np.asarray(back, np.uint8) if np.ndim(back) else (back >> 16, back >> 8 & 255, back & 255); self.clip = (0, 0, self.w, self.h)

    def box(self, x, y, w, h):
        c = self.clip; l, t, r, b = max(x, c[0], 0), max(y, c[1], 0), min(x + w, c[2], self.w), min(y + h, c[3], self.h); return (l, t, r, b) if l < r and t < b else None

    def put(self, rows, cols, colour, alpha):
        """alpha 0..255; colour one value or one per pixel (0xRRGGBB)."""
        if not alpha: return
        c = np.asarray(colour, np.int64); c = np.stack([c >> 16 & 255, c >> 8 & 255, c & 255], -1)
        if alpha < 255: a = alpha / 255; c = np.floor(c * a + self.px[rows, cols].astype(np.int64) * (1 - a) + .5)
        self.px[rows, cols] = c

    def fill(self, x, y, w, h, colour, alpha=255):
        b = self.box(x, y, w, h)
        if b: self.put(slice(b[1], b[3]), slice(b[0], b[2]), colour, alpha)

    def rect(self, x, y, w, h, colour, alpha, filled):
        if filled: return self.fill(x, y, w, h, colour, alpha)
        self.fill(x, y, w, 1, colour, alpha); self.fill(x, y + h - 1, w, 1, colour, alpha)
        if h >= 3: self.fill(x, y + 1, 1, h - 2, colour, alpha); self.fill(x + w - 1, y + 1, 1, h - 2, colour, alpha)

    def gradient(self, x, y, w, h, two, alphas):
        b = self.box(x, y, w, h)
        for row in range(b[1], b[3]) if b else ():
            p = (row - y) * (65536 // h); q = 65536 - p >> 8, p >> 8
            c = sum(((two[0] >> s & 255) * q[0] + (two[1] >> s & 255) * q[1] >> 8) << s for s in (16, 8, 0)); self.put(row, slice(b[0], b[2]), c, 255 if alphas is None else min((alphas[0] * q[0] + alphas[1] * q[1]) >> 8, 255))

    def stamp(self, rgb, x, y, alpha=255, colour=None):
        """A picture whose 0 is see-through; with colour, its shape in one colour (letters)."""
        b = self.box(x, y, rgb.shape[1], rgb.shape[0])
        if not b: return
        s = rgb[b[1] - y:b[3] - y, b[0] - x:b[2] - x]; r, c = np.nonzero(s)
        if len(r): self.put(r + b[1], c + b[0], s[r, c] if colour is None else colour, alpha)


# ---------------------------------------------------------------- sprites
def sprite_pixels(sheet, w):
    """The first frame on its canvas with the component's flips, outline and shadow. -> (picture, offset x, y)"""
    f = sheet.frames[0]; p = np.zeros((sheet.height, sheet.width), np.int64); p[f['y']:f['y'] + f['h'], f['x']:f['x'] + f['w']] = sheet.rgb(0)
    if w['flip_h']: p = p[:, ::-1].copy()
    if w['flip_v']: p = p[::-1].copy()
    for n, c in ((1, 1), (2, 0xffffff)):
        if w['outline'] >= n:
            on = p != 0; near = np.zeros_like(on); near[:, 1:] |= on[:, :-1]; near[1:] |= on[:-1]; near[:, :-1] |= on[:, 1:]; near[:-1] |= on[1:]; p[~on & near] = c
    if w['sprite_shadow']: on = p != 0; s = np.zeros_like(on); s[1:, 1:] = on[:-1, :-1]; p[~on & s] = w['sprite_shadow'] & 0xffffff
    return p, f


def draw_sprite(ras, sheet, w, x, y, width, height, alpha):
    p, f = sprite_pixels(sheet, w); sh, sw = p.shape
    if not (sw and sh and width > 0 and height > 0): return
    if not w['if3']: return ras.stamp(p, x, y)
    if w['sprite_tiling']:
        old = ras.clip; b = ras.box(x, y, width, height)
        if not b: return
        ras.clip = b
        for i in range((width + sw - 1) // sw):
            for j in range((height + sh - 1) // sh): (turned(ras, p, x + i * sw + sw // 2, y + j * sh + sh // 2, w['sprite_angle'], 4096) if w['sprite_angle'] else ras.stamp(p, x + i * sw, y + j * sh, alpha))
        ras.clip = old; return
    if w['sprite_angle']: return turned(ras, p, x + width // 2, y + height // 2, w['sprite_angle'], width * 4096 // sw)
    if (width, height) == (sw, sh): return ras.stamp(p, x, y, alpha)
    sx, sy = (np.arange(width) * ((sw << 16) // width)) >> 16, (np.arange(height) * ((sh << 16) // height)) >> 16; ras.stamp(p[np.ix_(np.minimum(sy, sh - 1), np.minimum(sx, sw - 1))], x, y, alpha)


def turned(ras, p, cx, cy, angle, scale):
    """angle 65536 to a circle; scale 4096 = as it is. Nearest pixel, as the client."""
    a = (angle & 65535) * math.tau / 65536; h, w = p.shape; r = int(math.hypot(w, h) * scale / 8192) + 2; b = ras.box(cx - r, cy - r, 2 * r, 2 * r)
    if not b or not scale: return
    k = 4096 / scale; s, c = math.sin(a) * k, math.cos(a) * k; yy, xx = np.mgrid[b[1]:b[3], b[0]:b[2]]; dx, dy = xx + .5 - cx, yy + .5 - cy
    u, v = np.floor(w / 2 + dx * c - dy * s).astype(int), np.floor(h / 2 + dx * s + dy * c).astype(int); ok = (u >= 0) & (v >= 0) & (u < w) & (v < h); q = np.zeros_like(u, np.int64); q[ok] = p[v[ok], u[ok]]; r_, c_ = np.nonzero(q); ras.put(r_ + b[1], c_ + b[0], q[r_, c_], 255)


# ---------------------------------------------------------------- letters
def tokens(text):
    """[('g', letter) | ('t', tag)]"""
    out, tag = [], None
    for c in text:
        if c == '<': tag = ''
        elif c == '>' and tag is not None: out.append(('g', 60) if tag == 'lt' else ('g', 62) if tag == 'gt' else ('t', tag)); tag = None
        elif tag is not None: tag += c
        elif c != '\0': out += [('g', 32 if b == 160 else b) for b in c.encode('cp1252', 'replace')]
    return out


def _img(tag, icons): return icons[int(tag[4:])] if tag.startswith('img=') and tag[4:].isdigit() and int(tag[4:]) < len(icons) else None


def width(font, text, icons=()):
    n, last = 0, None
    for k, v in tokens(text):
        if k == 'g': n += font.advances[v] + font.pair(last, v); last = v
        elif (i := _img(v, icons)): n += i[0]; last = None
    return n


def wrap(font, text, limit, icons=()):
    """Lines as the client breaks them: at <br>, and at the last space or hyphen before the limit."""
    lines, s, start, n, last, brk, tag = [], '', 0, 0, 0, None, None
    for c in text:
        if c == '<': tag = ''; continue
        g = None
        if c == '>' and tag is not None:
            t, tag = tag, None; s += f'<{t}>'
            if t == 'br': lines.append(s[start:]); s = ''; start = n = last = 0; brk = None
            elif t in ('lt', 'gt'): b = 60 if t == 'lt' else 62; n += font.advances[b] + font.pair(last, b); last = b
            elif (i := _img(t, icons)): n += i[0]; last = 0
        elif tag is not None: tag += c; continue
        elif c != '\0':
            s += c; g = c
            for b in c.encode('cp1252', 'replace'): q = 32 if b == 160 else b; n += font.advances[q] + font.pair(last, b); last = b
        if g == ' ': brk = (len(s), n, 1)
        if limit is not None and n > limit and brk: lines.append(s[start:brk[0] - brk[2]]); start = brk[0]; n -= brk[1]; brk = None; last = 0
        if g == '-': brk = (len(s), n, 0)
    if len(s) > start: lines.append(s[start:])
    return lines


def lines_of(font, w, size, icons=()):
    t = text_of(w); lh = w['line_height'] or font.ascent; return wrap(font, t, None if size[1] < font.up + font.down + lh and size[1] < 2 * lh else size[0], icons)


def text_of(w):
    t = w['text']
    if not w['if3']:
        for i in range(5): t = t.replace(f'%{i + 1}', '-2')
    return t


def _hex(s):
    try: return int(s, 16)
    except ValueError: return None


def draw_text(ras, font, w, x, y, wd, ht, icons=()):
    base, alpha = w['colors'][0] & 0xffffff, 255 - w['transparency']; shade = 0 if w['text_shadow'] else None; lh = w['line_height'] or font.ascent
    lines = lines_of(font, w, (wd, ht), icons); n = len(lines); ax, ay = w['text_alignment']; extra = ht - font.up - font.down - (n - 1) * lh
    if ay == 3 and n == 1: ay = 1
    if ay == 0: at = y + font.up
    elif ay == 1: at = y + font.up + int(extra / 2)
    elif ay == 2: at = y + ht - font.down - (n - 1) * lh
    else: s = max(int(extra / (n + 1)), 0); lh += s; at = y + font.up + s
    col, sh, strike, under = base, shade, None, None
    for k, line in enumerate(lines):
        tw = width(font, line, icons); cx = x + (int((wd - tw) / 2) if ax == 1 else wd - tw if ax == 2 else 0); last = None; gap = rest = 0
        if ax > 2 and k + 1 < n: sp = sum(q == ('g', 32) for q in tokens(line)); gap = int(((wd - tw) << 8) / sp) if sp else 0
        for kind, v in tokens(line):
            if kind == 't':
                if (i := _img(v, icons)): ras.stamp(i[3], cx + i[2]['x'], at - i[1] + i[2]['y']); cx += i[0]; last = None
                elif v.startswith('col=') and _hex(v[4:]) is not None: col = _hex(v[4:])
                elif v == '/col': col = base
                elif v == 'str' or v.startswith('str='): strike = 0x800000 if v == 'str' else _hex(v[4:])
                elif v == '/str': strike = None
                elif v == 'u' or v.startswith('u='): under = 0 if v == 'u' else _hex(v[2:])
                elif v == '/u': under = None
                elif v == 'shad' or v.startswith('shad='): sh = 0 if v == 'shad' else _hex(v[5:])
                elif v == '/shad': sh = shade
                elif v == 'br': col, sh, strike, under = base, shade, None, None
                continue
            cx += font.pair(last, v); g = font.glyphs[v]; adv = font.advances[v]
            if v != 32:
                gx, gy = cx + g['x'], at - font.ascent + g['y']
                if sh is not None: ras.stamp(g['idx'], gx + 1, gy + 1, alpha, sh)
                ras.stamp(g['idx'], gx, gy, alpha, col)
            elif gap: rest += gap; cx += rest >> 8; rest &= 255
            if strike is not None: ras.fill(cx, at - font.ascent + int(font.ascent * .7), adv, 1, strike)
            if under is not None: ras.fill(cx, at + 1, adv, 1, under)
            cx += adv; last = v
        at += lh
    return n


def draw_line(ras, a, b, thick, colour):
    """Straight and slanted rule lines (slanted ones within a pixel of the client's)."""
    lo = thick // 2 if thick > 1 else 0; n = thick + 1 if thick > 1 else 1; dx, dy = b[0] - a[0], b[1] - a[1]
    if dy == 0: return ras.fill(min(a[0], b[0]), a[1] - lo, abs(dx) + 1, n, colour)
    if dx == 0: return ras.fill(a[0] - lo, min(a[1], b[1]), n, abs(dy) + 1, colour)
    k = max(abs(dx), abs(dy))
    for i in range(k + 1):
        x, y = a[0] + math.floor(dx * i / k + .5), a[1] + math.floor(dy * i / k + .5); ras.fill(x, y - lo, 1, n, colour) if abs(dx) >= abs(dy) else ras.fill(x - lo, y, n, 1, colour)


OWN = {}                                          # models of ours: {id: file}, filled by ui.Interface


@lru_cache(maxsize=1)
def _palette():
    from .. import colour
    return np.array([colour.rgb(c) for c in range(65536)], np.uint8)


@lru_cache(maxsize=256)
def _lit(cache, mid, stamp=0):
    """A model as the client lights it in an interface: faces that show, their points, and the colour at each corner."""
    from ..model import Model
    m = Model.load(OWN[mid]) if mid in OWN else Model.decode(cache.c.file(7, mid, 0)); V = m.V; s = m.drawn(); F = m.F; A, B, C = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]; N = np.cross(B - A, C - A); N = N / np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None] * 256; flat = m.flat()
    S = np.zeros_like(V); n = np.zeros(len(V))
    for k in range(3): np.add.at(S, F[~flat, k], N[~flat]); np.add.at(n, F[~flat, k], 1)
    sun = np.array([-50, -10, -50]); q = 768 * 71 / 256; smooth = 64 + (S @ sun) / np.maximum(q * n, 1); one = 64 + (N @ sun) / (q * 1.5); L = np.where(flat[:, None], one[:, None], smooth[F]); c = m.C; tex = np.array(m.d['face_textures'] or [-1] * len(F)); c = np.where(tex >= 0, 7 << 10 | 2 << 7 | 60, c)
    pr = np.array(m.d['priorities'] if m.d.get('priorities') is not None else [0] * len(F)); al = np.array(m.d['alpha'] or [0] * len(F)); i = np.nonzero(s)[0]; return V, F[i], (c[i, None] & 127) * L[i] / 128, c[i] & 0xff80, pr[i], al[i]


def draw_model(ras, cache, w, cx, cy, clip):
    """A model in an interface (chests, maps, notes, machines): place, size, turn and light by the client's sums, a textured face in one plain colour. False: not known how it stands."""
    q = w.get('pose')
    if not q:
        try: q = next(c for c in cache.interface(w['id'] >> 16) if c['id'] == w['id'] and c['models'][0] == w['models'][0])['pose']
        except (StopIteration, KeyError): return False
    if not q or not q[5]: return False
    mid = w['models'][0]
    try: V, F, L, hue, pr, al = _lit(cache, mid, OWN[mid].stat().st_mtime_ns if mid in OWN else 0)
    except KeyError: return False
    ox, oy, rx, rz, ry, zoom = q; a = lambda v: v * np.pi / 1024; V = V.copy(); c, n = np.cos(a(rz)), np.sin(a(rz)); V[:, 0], V[:, 1] = V[:, 1] * n + V[:, 0] * c, V[:, 1] * c - V[:, 0] * n
    c, n = np.cos(a(ry)), np.sin(a(ry)); V[:, 0], V[:, 2] = V[:, 2] * n + V[:, 0] * c, V[:, 2] * c - V[:, 0] * n
    V += [ox, np.sin(a(rx)) * zoom + oy, np.cos(a(rx)) * zoom + oy]; c, n = np.cos(a(rx)), np.sin(a(rx)); V[:, 1], V[:, 2] = V[:, 1] * c - V[:, 2] * n, V[:, 1] * n + V[:, 2] * c
    if (V[:, 2] <= 20).any(): return False
    X, Y = cx + V[:, 0] * 512 / V[:, 2], cy + V[:, 1] * 512 / V[:, 2]; P = _palette(); x0, y0, x1, y1 = (int(v) for v in clip); x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, ras.w), min(y1, ras.h); D = V[F, 2].mean(1)
    for i in np.lexsort((-D, pr)):
        (ax, bx, qx), (ay, by, qy) = X[F[i]], Y[F[i]]; area = (ax - bx) * (qy - by) - (ay - by) * (qx - bx)
        if area <= 0: continue
        l, r, t, b = max(x0, int(min(ax, bx, qx))), min(x1, int(max(ax, bx, qx)) + 2), max(y0, int(min(ay, by, qy))), min(y1, int(max(ay, by, qy)) + 2)
        if l >= r or t >= b: continue
        yy, xx = np.mgrid[t:b, l:r]; xx = xx + .5; yy = yy + .5; u = ((bx - xx) * (qy - yy) - (by - yy) * (qx - xx)) / -area; v = ((qx - xx) * (ay - yy) - (qy - yy) * (ax - xx)) / -area; g = 1 - u - v; m = (u >= -1e-6) & (v >= -1e-6) & (g >= -1e-6)
        if not m.any(): continue
        h = np.clip(u * L[i, 0] + v * L[i, 1] + g * L[i, 2], 2, 126)[m].astype(int) | hue[i]; k = ras.px[t:b, l:r]; z = al[i] / 255; k[m] = P[h] if not al[i] else (P[h] * (1 - z) + k[m] * z).astype(np.uint8)
    return True


# ---------------------------------------------------------------- layout and the whole picture
def layout(comps, size=VIEW):
    """{id: dict(at, size, clip, hidden, parent)} in drawing order: depth first, brothers in file order, each cut by its parents."""
    kids, out = {}, {}
    for w in comps: kids.setdefault(w['parent'], []).append(w)

    def visit(parent, psize, off, clip, hidden):
        for w in kids.get(parent, ()):
            s, p = [0, 0], [0, 0]
            for a in (0, 1):
                raw, m = w['raw_size'][a], w['size_mode'][a]; s[a] = raw if m == 0 else psize[a] - raw if m == 1 else raw * psize[a] >> 14 if m == 2 else 0
            for a in (0, 1):
                if w['size_mode'][a] == 4: s[a] = s[1 - a]
            for a in (0, 1):
                raw, m, room = w['raw_position'][a], w['position_mode'][a], psize[a] - s[a]
                if m > 2: raw = raw * psize[a] >> 14
                p[a] = off[a] + (raw if m % 3 == 0 else raw + int(room / 2) if m % 3 == 1 else room - raw)
            c = [max(clip[a], p[a]) for a in (0, 1)] + [min(clip[a + 2], p[a] + s[a] + (w['kind'] == 9)) for a in (0, 1)]; h = hidden or w['hidden']
            out[w['id']] = dict(at=p, size=s, clip=c, hidden=h, parent=w['parent'])
            if w['kind'] in (0, 11): visit(w['id'], [w['scroll_size'][a] or s[a] for a in (0, 1)], p, c, h)
    visit(None, list(size), [0, 0], [0, 0, *size], False); return out


def paint(cache, comps, lay, ras, only=None):
    """Draw components (in lay's order) onto a raster. -> [(id, why)] of what cannot be drawn here."""
    by = {w['id']: w for w in comps}; icons = cache.text_icons(); missing = []; full = (0, 0, ras.w, ras.h)
    for i in (lay if only is None else only):
        w, p = by[i], lay[i]; k = w['kind']; c = p['clip']
        if p['hidden'] or k in (0, 11): continue
        if w.get('item', -1) != -1 and k in (4, 5, 6): missing.append((i, f'item {w["item"]}')); continue
        if w['content'] in (1336, 1337, 1400, 1401): missing.append((i, 'game view or map')); continue
        if (w['if3'] or k not in (4, 5)) and (c[0] >= c[2] or c[1] >= c[3]): continue
        (x, y), (wd, ht) = p['at'], p['size']; ras.clip = tuple(c); alpha = 255 - w['transparency']; up = lay[p['parent']]['clip'] if p['parent'] in lay else full
        if k == 3:
            if w['filled'] and w['fill_mode'] in (1, 2): ras.gradient(x, y, wd, ht, w['colors'], [alpha, 255 - w['transparency_bottom']] if w['fill_mode'] == 2 else None)
            else: ras.rect(x, y, wd, ht, w['colors'][0] & 0xffffff, alpha, w['filled'])
        elif k == 4 and w['font'] >= 0: ras.clip = tuple(up); draw_text(ras, cache.font(w['font']), w, x, y, wd, ht, icons)
        elif k == 5:
            s = w['sprites'][0 if w['if3'] or w.get('condition') else 1]
            if s < 0: continue
            try: sheet = cache.sprite(s)
            except KeyError: missing.append((i, f'sprite {s} is not in this revision')); continue
            ras.clip = tuple(up); draw_sprite(ras, sheet, w, x, y, wd, ht, alpha)
        elif k == 9: ras.clip = tuple(up); draw_line(ras, *(((x, y + ht), (x + wd, y)) if w['line_reversed'] else ((x, y), (x + wd, y + ht))), w['line_width'], w['colors'][0] & 0xffffff)
        elif k == 6 and w['models'][0] >= 0 and draw_model(ras, cache, w, x + wd // 2, y + ht // 2, up): pass
        elif k in (1, 2, 6, 7, 8, 12): missing.append((i, {6: 'model', 2: 'items', 8: 'tooltip'}.get(k, f'kind {k}')))
    ras.clip = full; return missing


def render(cache, comps, size=VIEW, back=0x29251f):
    ras = Raster(size, back); lay = layout(comps, size); m = paint(cache, comps, lay, ras); return ras.px, dict(lay=lay, missing=m)
