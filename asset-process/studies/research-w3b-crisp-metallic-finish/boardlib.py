"""boardlib.py: drawing helpers for the W3-B boards (Pillow). Every picture pasted is a native client capture
(cropped, never resampled); charts are drawn here from data/*.json."""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
from PIL import Image, ImageDraw, ImageFont
import numpy as np

BGC = '#20282b'; INK = '#f3f0e7'; INK2 = '#b9c0c2'; GRID = '#3a4549'; OURS = '#e0a63a'; REAL = '#8d999d'
BAND = '#2d393d'; WARN = '#ff8a7a'


def font(n, bold=False):
    return ImageFont.truetype(_AP.fix('<FONT_DIR>/segoeuib.ttf') if bold else _AP.fix('<FONT_DIR>/segoeui.ttf'), n)


def board(w, h, title, sub=None):
    im = Image.new('RGB', (w, h), BGC)
    d = ImageDraw.Draw(im)
    d.text((28, 14), title, font=font(46, True), fill=INK)
    if sub:
        d.text((30, 76), sub, font=font(24), fill=INK2)
    return im


def txt(im, x, y, t, n=22, fill=INK, bold=False):
    ImageDraw.Draw(im).text((x, y), t, font=font(n, bold), fill=fill)


def para(im, x, y, w, t, n=22, fill=INK, gap=6, bold_first=False):
    """wrapped paragraph; returns the y below it."""
    d = ImageDraw.Draw(im)
    f = font(n)
    for k, block in enumerate(t.split('\n')):
        words = block.split(' ')
        line = ''
        for wd in words:
            test = (line + ' ' + wd).strip()
            if d.textlength(test, font=f) > w and line:
                d.text((x, y), line, font=f, fill=fill); y += n + gap; line = wd
            else:
                line = test
        d.text((x, y), line, font=font(n, bold_first and k == 0) if bold_first and k == 0 else f, fill=fill)
        y += n + gap
    return y


def crop_center(im, box, w, h):
    """native crop of size w x h centred on box (no resampling)."""
    cx, cy = (box[0] + box[2]) // 2, (box[1] + box[3]) // 2
    x0, y0 = max(0, min(im.width - w, cx - w // 2)), max(0, min(im.height - h, cy - h // 2))
    return im.crop((x0, y0, x0 + w, y0 + h))


def bars(im, x, y, w, h, title, labels, values, ours=(0,), band=None, fmt='{:.2f}', note=None, unit=''):
    """horizontal single-measure bar chart: ours in the accent, real sets neutral, real-set range as a band."""
    d = ImageDraw.Draw(im)
    d.text((x, y), title, font=font(22, True), fill=INK)
    yy = y + 34
    if note:
        d.text((x, yy), note, font=font(17), fill=INK2); yy += 26
    lw = 190
    vmax = max(max(values), band[1] if band else 0) * 1.12 or 1
    vmin = min(0, min(values))
    span = vmax - vmin
    px = lambda v: x + lw + (v - vmin) / span * (w - lw - 70)
    rh = (y + h - yy) / len(values)
    if band:
        d.rectangle((px(band[0]), yy - 4, px(band[1]), yy + rh * len(values)), fill=BAND)
        d.text((px(band[0]) + 4, y + h + 2), 'real plate-set range', font=font(15), fill=INK2)
    d.line((px(0), yy - 4, px(0), yy + rh * len(values)), fill=GRID, width=2)
    for i, (lab, v) in enumerate(zip(labels, values)):
        cy = yy + i * rh
        col = OURS if i in ours else REAL
        d.text((x, cy + rh / 2 - 11), lab, font=font(18, i in ours), fill=INK if i in ours else INK2)
        bh = max(6, min(18, rh - 8))
        x0, x1 = sorted((px(0), px(v)))
        d.rounded_rectangle((x0, cy + rh / 2 - bh / 2, max(x1, x0 + 2), cy + rh / 2 + bh / 2), radius=4, fill=col)
        d.text((max(px(v), px(0)) + 6, cy + rh / 2 - 11), fmt.format(v) + unit, font=font(17), fill=INK)
