"""pilchart.py: two small Pillow chart primitives for the boards (the project venv has no matplotlib).
Dark surface, recessive grid, thin marks, legend always present for >= 2 series, ours marked by shape (diamond) AND
direct label, never by colour alone."""
import math
from PIL import Image, ImageDraw
import w2alib as W

SURF = (26, 24, 22); BG = (16, 15, 14); GRID = (46, 42, 38); AX = (107, 101, 92); INK = (226, 220, 205); INK2 = (150, 145, 135)
OURS = (255, 170, 60)


def _nice(lo, hi, n=5):
    span = max(hi - lo, 1e-9); step = 10 ** math.floor(math.log10(span / n))
    for m in (1, 2, 2.5, 5, 10):
        if span / (step * m) <= n: step *= m; break
    t = math.floor(lo / step) * step; out = []
    while t <= hi + 1e-9: out.append(round(t, 6)); t += step
    return out


def hbars(rows, keys, colours, w=1000, row_h=13, label_w=250, title=None, legend=True):
    """rows: list of (label, {key: value 0..1}, ours). Stacked horizontal bars, 1 px surface gap between segments."""
    top = 60 if title else 36
    h = top + row_h * len(rows) + 40
    im = Image.new('RGB', (w, h), BG); d = ImageDraw.Draw(im)
    if title: d.text((8, 6), title, font=W.font(15, True), fill=INK)
    # legend
    x = label_w; y = top - 24
    for k in keys:
        d.rectangle((x, y + 2, x + 12, y + 14), fill=colours[k]); d.text((x + 16, y), k, font=W.font(12), fill=INK); x += 18 + int(d.textlength(k, font=W.font(12))) + 14
    pw = w - label_w - 20
    for i, (lab, vals, ours) in enumerate(rows):
        yy = top + i * row_h
        d.text((6, yy - 1), lab[:38], font=W.font(10, ours), fill=OURS if ours else INK2)
        xx = label_w
        for k in keys:
            v = vals.get(k, 0)
            if v <= 0: continue
            x1 = xx + v * pw
            if x1 - xx >= 1.5: d.rectangle((xx, yy + 1, x1 - 1, yy + row_h - 2), fill=colours[k])
            xx = x1
    for t in (0, .25, .5, .75, 1):
        xx = label_w + t * pw; d.line((xx, top - 2, xx, top + row_h * len(rows)), fill=GRID)
        d.text((xx - 10, top + row_h * len(rows) + 4), f'{t:.0%}', font=W.font(11), fill=INK2)
    d.text((label_w, top + row_h * len(rows) + 20), 'share of the effect\'s pixels at PEAK, by rendered colour class', font=W.font(12), fill=INK2)
    return im


def scatter(points, w=820, h=560, xlabel='', ylabel='', title='', xlim=None, ylim=None, legend=None, label_rule=None):
    """points: list of dict(x, y, label, ours, colour). legend: list of (name, colour, marker)."""
    im = Image.new('RGB', (w, h), BG); d = ImageDraw.Draw(im)
    L, R, T, B = 92, 20, 40, 60
    pw, ph = w - L - R, h - T - B
    xs = [p['x'] for p in points]; ys = [p['y'] for p in points]
    x0, x1 = xlim or (min(xs), max(xs)); y0, y1 = ylim or (min(ys), max(ys))
    if x1 == x0: x1 = x0 + 1
    if y1 == y0: y1 = y0 + 1
    px = lambda v: L + (v - x0) / (x1 - x0) * pw
    py = lambda v: T + ph - (v - y0) / (y1 - y0) * ph
    d.rectangle((L, T, L + pw, T + ph), fill=SURF)
    for t in _nice(x0, x1):
        if x0 <= t <= x1: d.line((px(t), T, px(t), T + ph), fill=GRID); d.text((px(t) - 10, T + ph + 4), f'{t:g}', font=W.font(11), fill=INK2)
    for t in _nice(y0, y1):
        if y0 <= t <= y1: d.line((L, py(t), L + pw, py(t)), fill=GRID); d.text((L - 8 - d.textlength(f'{t:g}', font=W.font(11)), py(t) - 7), f'{t:g}', font=W.font(11), fill=INK2)
    d.rectangle((L, T, L + pw, T + ph), outline=AX)
    d.text((8, 8), title, font=W.font(15, True), fill=INK)
    d.text((L, h - 26), xlabel, font=W.font(12), fill=INK)
    # y label rotated
    tl = Image.new('RGBA', (int(d.textlength(ylabel, font=W.font(12))) + 6, 16), (0, 0, 0, 0))
    ImageDraw.Draw(tl).text((2, 0), ylabel, font=W.font(12), fill=INK)
    tl = tl.rotate(90, expand=True); im.paste(tl, (2, T + max(0, (ph - tl.height) // 2)), tl)
    for p in sorted(points, key=lambda p: p.get('ours', False)):
        cx, cy = px(min(max(p['x'], x0), x1)), py(min(max(p['y'], y0), y1))
        col = OURS if p.get('ours') else p.get('colour', (143, 200, 240))
        if p.get('ours'):
            r = 7; d.polygon([(cx, cy - r - 2), (cx + r + 2, cy), (cx, cy + r + 2), (cx - r - 2, cy)], fill=BG)
            d.polygon([(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)], fill=col)
        else:
            r = 4; d.ellipse((cx - r - 2, cy - r - 2, cx + r + 2, cy + r + 2), fill=SURF); d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=col)
        if p.get('ours') or (label_rule and label_rule(p)):
            d.text((cx + 8, cy - 7), p['label'], font=W.font(11, p.get('ours', False)), fill=OURS if p.get('ours') else INK2)
    if legend:
        x = L + 6; y = T + 6
        for name, col, mk in legend:
            if mk == 'D': d.polygon([(x + 6, y), (x + 12, y + 6), (x + 6, y + 12), (x, y + 6)], fill=col)
            else: d.ellipse((x + 1, y + 1, x + 11, y + 11), fill=col)
            d.text((x + 16, y - 1), name, font=W.font(12), fill=INK); y += 17
    return im
