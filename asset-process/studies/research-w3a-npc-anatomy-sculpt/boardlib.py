"""boardlib.py: board composition helpers for W3-A (Pillow).  Tiles are native renders cropped / downsampled only;
nothing is ever upscaled."""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

BG = (24, 25, 28); PANEL = (34, 35, 39); INK = (236, 236, 236); INK2 = (170, 176, 182); DIM = (120, 124, 130)
GOOD = (120, 200, 120); WARN = (240, 180, 70); BAD = (235, 95, 80); REAL = (120, 180, 255); OURS = (255, 214, 120)
VCOL = {'Strong': (110, 210, 120), 'Close': (190, 220, 110), 'Usable': (240, 200, 90), 'Clearly below': (235, 110, 80),
        'Rework': (200, 70, 160), 'REAL': (120, 180, 255)}


def font(n, bold=False):
    return ImageFont.truetype(_AP.fix('<FONT_DIR>/') + ('segoeuib.ttf' if bold else 'segoeui.ttf'), n)


def fit(im, w, h, bg=BG):
    """crop to content (alpha or non-bg) and DOWNSCALE (never up) into w x h, centred."""
    im = im.convert('RGBA')
    a = np.asarray(im)
    if a[..., 3].min() == 255:
        rgb = a[..., :3].astype(int)
        corner = rgb[0, 0]
        m = np.abs(rgb - corner).sum(2) > 0
    else:
        m = a[..., 3] > 0
    ys, xs = np.nonzero(m)
    if len(xs):
        pad = 6
        im = im.crop((max(xs.min() - pad, 0), max(ys.min() - pad, 0), min(xs.max() + pad + 1, im.width),
                      min(ys.max() + pad + 1, im.height)))
    s = min(w / im.width, h / im.height, 1.0)
    if s < 1:
        im = im.resize((max(int(im.width * s), 1), max(int(im.height * s), 1)), Image.Resampling.LANCZOS)
    out = Image.new('RGB', (w, h), bg)
    if a[..., 3].min() == 255:
        out.paste(im.convert('RGB'), ((w - im.width) // 2, (h - im.height) // 2))
    else:
        out.paste(im, ((w - im.width) // 2, (h - im.height) // 2), im)
    return out


def text_block(d, xy, lines, size=18, color=INK, width=None, gap=4, bold_first=False):
    x, y = xy
    for i, ln in enumerate(lines):
        col = color
        if isinstance(ln, tuple): ln, col = ln
        f = font(size, bold_first and i == 0)
        if width:
            words = ln.split(' '); cur = ''
            for wd in words:
                t = (cur + ' ' + wd).strip()
                if d.textlength(t, font=f) > width and cur:
                    d.text((x, y), cur, fill=col, font=f); y += size + gap; cur = wd
                else:
                    cur = t
            if cur: d.text((x, y), cur, fill=col, font=f); y += size + gap
        else:
            d.text((x, y), ln, fill=col, font=f); y += size + gap
    return y


def strip(d, box, title, real_vals, ours, fmt='{:.2f}', lo=None, hi=None, note=None, log=False):
    """one strip plot: real values as blue ticks with p10-p90 band, ours as labelled verdict-coloured dots.
    ours: list of (label, value, verdict)."""
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=PANEL)
    d.text((x0 + 12, y0 + 8), title, fill=INK, font=font(19, True))
    if note: d.text((x0 + 12, y0 + 32), note, fill=INK2, font=font(14))
    vals = [v for v in real_vals if v is not None] + [v for _, v, _ in ours if v is not None]
    lo = min(vals) if lo is None else lo; hi = max(vals) if hi is None else hi
    if log:
        tf = lambda v: np.log10(max(v, 1e-3)); lo_t, hi_t = tf(lo), tf(hi)
    else:
        tf = lambda v: v; lo_t, hi_t = lo, hi
    if hi_t <= lo_t: hi_t = lo_t + 1
    ax0, ax1 = x0 + 40, x1 - 40; ay = y0 + 92
    X = lambda v: ax0 + (tf(v) - lo_t) / (hi_t - lo_t) * (ax1 - ax0)
    rv = np.array([v for v in real_vals if v is not None], float)
    if len(rv):
        p10, p50, p90 = np.percentile(rv, [10, 50, 90])
        d.rectangle((X(p10), ay - 14, X(p90), ay + 14), fill=(46, 66, 96))
        for v in rv: d.line((X(v), ay - 12, X(v), ay + 12), fill=REAL, width=2)
        d.line((X(p50), ay - 18, X(p50), ay + 18), fill=(200, 225, 255), width=3)
    d.line((ax0, ay, ax1, ay), fill=DIM, width=1)
    d.text((ax0, ay + 18), fmt.format(lo), fill=DIM, font=font(13)); d.text((ax1 - 40, ay + 18), fmt.format(hi), fill=DIM, font=font(13))
    # ours: stagger labels
    placed = []
    for i, (lab, v, verdict) in enumerate(sorted(ours, key=lambda t: t[1])):
        if v is None: continue
        x = X(min(max(v, lo), hi))
        row = 0
        while any(abs(x - px) < 95 and r == row for px, r in placed): row += 1
        placed.append((x, row))
        yy = ay + 40 + row * 34
        c = VCOL.get(verdict, OURS)
        d.ellipse((x - 7, ay - 7, x + 7, ay + 7), fill=c, outline=(0, 0, 0))
        d.line((x, ay + 7, x, yy), fill=c, width=1)
        d.text((x - 4, yy), f'{lab} {fmt.format(v)}', fill=c, font=font(14))


def header(d, W, title, sub, y=18):
    d.text((30, y), title, fill=INK, font=font(44, True))
    y += 60
    for s in sub:
        d.text((32, y), s, fill=INK2, font=font(20)); y += 28
    return y + 8
