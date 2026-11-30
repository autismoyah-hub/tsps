"""Shared panel builders for boards 02/03 (PIL + one batched Blender run). UNTESTED tooling."""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import sys, json, subprocess, math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
R5 = Path(__file__).resolve().parent
sys.path[:0] = [str(R5)]
from rlib import font, BG, pose, OUTR
BL = _AP.fix(r'<BLENDER>')
M = json.loads((R5 / 'data/measure.json').read_text())
PZ = json.loads((R5 / 'data/pose.json').read_text())
PANEL = R5 / 'work/panels'; PANEL.mkdir(parents=True, exist_ok=True)


def blender_batch(jobs):
    todo = [j for j in jobs if not Path(j['out']).exists()]
    if todo:
        jf = R5 / 'work/jobs.json'; jf.write_text(json.dumps(todo))
        p = subprocess.run([BL, '-b', '--factory-startup', '-P', str(R5 / 'bl_r5.py'), '--', str(jf)], capture_output=True, text=True)
        assert 'DONE' in p.stdout, p.stdout[-2000:] + p.stderr[-2000:]


def bjob(key, mode, view, size, margin=1.12, explode=None, tag=''):
    d = np.load(R5 / f'data/{key}.npz')
    V = d['V'][np.unique(d['F'][d['keep'].astype(bool)])]
    c = (V.min(0) + V.max(0)) / 2; e = V.max(0) - V.min(0)
    yaw = math.radians(view[0])
    horiz = abs(math.sin(yaw)) * e[2] + abs(math.cos(yaw)) * e[0]
    asp = size[0] / size[1]
    sc = max(horiz, e[1] * asp) * margin * (1.25 if explode else 1)
    out = PANEL / f'{key}-{mode}-{view[0]}-{view[1]}{tag}.png'
    j = dict(npz=str(R5 / f'data/{key}.npz'), out=str(out), mode=mode, view=view, aim=c.tolist(), scale=float(sc), size=size)
    if explode: j['explode'] = explode
    return j


def sections_panel(key, fracs=(0.15, 0.5, 0.85), size=(250, 170)):
    """width profile strip (top) + section outlines at three stations (bottom), one common scale."""
    r = M[key]
    im = Image.new('RGB', size, '#202327'); d = ImageDraw.Draw(im)
    broad = np.array(r['broad']); n = len(broad)
    W_, H_ = size
    top_h = 58
    s1 = (W_ - 16) / n
    mx = max(broad.max(), 1)
    for i, b in enumerate(broad):
        h = b / mx * (top_h - 14) / 2
        d.rectangle((8 + i * s1, top_h / 2 - h, 8 + (i + 1) * s1 - 1, top_h / 2 + h), fill='#7b8794')
    for br in r['breaks']:
        x = 8 + br['at'] * n * s1
        d.line((x, 4, x, top_h - 4), fill='#ff6a3d', width=1)
    for f in fracs:
        x = 8 + f * n * s1
        d.line((x, top_h - 6, x, top_h), fill='#ffd75e', width=2)
    d.text((6, 0), f'{len(r["breaks"])} silhouette breaks (orange)', font=font(10), fill='#ddd')
    secs = {round(s['frac'], 2): s for s in r['sections']}
    allp = np.concatenate([np.array(secs[f]['segs']).reshape(-1, 2) for f in fracs if secs.get(f) and secs[f]['segs']] or [np.zeros((1, 2))])
    span = max(np.abs(allp).max(), 1)
    cw = W_ / len(fracs); ch = H_ - top_h - 14
    sc = min(cw, ch) / 2.1 / span
    for k, f in enumerate(fracs):
        s = secs.get(f)
        cx, cy = cw * (k + 0.5), top_h + 6 + ch / 2
        if not s or not s['segs']: continue
        for a, b in s['segs']:
            d.line((cx + a[0] * sc, cy - a[1] * sc, cx + b[0] * sc, cy - b[1] * sc), fill='#ffd75e', width=1)
        d.text((cx - cw / 2 + 4, H_ - 13), f"{f:.2f}: {s.get('broad', 0):.0f}x{s.get('thin', 0):.0f}u c{s.get('corners')}", font=font(10), fill='#ccc')
    return im


def text_panel(lines, size=(300, 170), hi=()):
    im = Image.new('RGB', size, '#202327'); d = ImageDraw.Draw(im)
    for i, ln in enumerate(lines):
        d.text((6, 4 + i * 15), ln, font=font(11, i in hi), fill='#ffd27a' if i in hi else '#e6e1d6')
    return im


def heat_panel(key, size=(200, 170)):
    """shield outer-surface height map (x, outward) over (z, y)."""
    h = np.load(R5 / f'data/{key}-height.npy')
    m = np.isfinite(h)
    v = np.where(m, h, np.nan)
    lo, hi = np.nanpercentile(v, 2), np.nanpercentile(v, 98)
    t = np.clip((v - lo) / max(hi - lo, 1e-6), 0, 1)
    rgb = np.zeros(h.shape + (3,), np.uint8)
    # dark blue -> teal -> yellow
    c0, c1, c2 = np.array([30, 40, 110]), np.array([40, 160, 150]), np.array([250, 230, 90])
    a = np.clip(t * 2, 0, 1)[..., None]; b = np.clip(t * 2 - 1, 0, 1)[..., None]
    col = (c0 * (1 - a) + c1 * a) * (1 - b) + c2 * b
    rgb[m] = col[m].astype(np.uint8)
    rgb[~m] = (32, 35, 39)
    im = Image.fromarray(rgb[::-1])          # y up
    im = im.resize((max(1, int(im.width * min(size[0] / im.width, (size[1] - 16) / im.height))),
                    max(1, int(im.height * min(size[0] / im.width, (size[1] - 16) / im.height)))), Image.NEAREST)
    out = Image.new('RGB', size, '#202327'); out.paste(im, ((size[0] - im.width) // 2, 0))
    ImageDraw.Draw(out).text((4, size[1] - 14), f'front height {lo:.0f}..{hi:.0f} u (x out)', font=font(10), fill='#ccc')
    return out


def fit(im, size, bg='#202327'):
    im = im.copy(); im.thumbnail(size, Image.LANCZOS)
    out = Image.new('RGB', size, bg); out.paste(im, ((size[0] - im.width) // 2, (size[1] - im.height) // 2)); return out


def board(title, subtitle, colnames, sections, dest, label_w=190, notes=()):
    """sections: [(section_title, [(row_label, [cells])])] cells already sized."""
    cw = [max(c[k].width for _, rows in sections for _, c in rows if k < len(c)) for k in range(len(colnames))]
    W_ = label_w + sum(cw) + 6 * len(cw) + 10
    H_ = 110 + sum(30 + sum(max(c.height for c in cells) + 6 for _, cells in rows) for _, rows in sections) + 20 * len(notes) + 20
    page = Image.new('RGB', (W_, H_), BG); d = ImageDraw.Draw(page)
    d.text((12, 8), title, font=font(24, True), fill='#faf6ed')
    d.text((12, 42), subtitle, font=font(14), fill='#c9c3b6')
    x = label_w
    for k, n in enumerate(colnames):
        d.multiline_text((x + 3, 70), n, font=font(13, True), fill='#ebcc96'); x += cw[k] + 6
    y = 104
    for st, rows in sections:
        d.text((12, y + 4), st, font=font(17, True), fill='#9fd3ff'); y += 30
        for lab, cells in rows:
            h = max(c.height for c in cells)
            d.multiline_text((12, y + 6), lab, font=font(13), fill='#ddd8cc')
            x = label_w
            for k, c in enumerate(cells):
                page.paste(c, (x + (cw[k] - c.width) // 2, y + (h - c.height) // 2)); x += cw[k] + 6
            y += h + 6
    for i, n in enumerate(notes):
        d.text((12, y + 8 + 20 * i), n, font=font(14), fill='#e8e2d4')
    page.save(dest)
    return page
