"""boardparts.py: tiles for the N2 boards.  Every client tile is a native render (resolution from the camera zoom);
board tiles are only cropped or downscaled, never upscaled.  Orthographic tiles are drawn by this track's own
z-buffered rasteriser at their final size."""
import sys, math, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np
from PIL import Image, ImageDraw
import n2lib as N, n2anat as A
from boardkit import font, BG, PANEL, INK, INK2, DIM, GOOD, WARN, BAD, REAL, OURS, VCOL

FA = A.FA
CREASE = [(8, 25, (120, 130, 140)), (25, 75, (255, 214, 90)), (75, 181, (255, 80, 70))]


def client(key, yaw=1700, pitch=128, target=300, out=340, colours=None):
    """the game's own painter (asset_npc draw), stand frame 0.  colours -> posed static model with per-face colours."""
    if colours is None:
        e, row, c = N.entry(key)
        im, z = N.W.draw_fit(None, yaw, pitch, target=target, out=out, entry_override=(e, row), cache=c)
    else:
        im, z = N.W.draw_fit(key, yaw, pitch, target=target, out=out, colours=colours, tag='mark')
    return im


def client_static(key, yaw, pitch, zoom, cell, colours):
    e = 'def:' + N.W.static_def(key, colours, 'mk').as_posix()
    return N.W.draw_raw([e], ['bind'], yaw, pitch, zoom, cell)[0][0]


def form(key):
    p = N.posed(key); ff = N.form_faces(key); _, fr = N.regions(key)
    keep = ff & (fr != 'other')
    return p['V'], p['F'][keep], fr[keep], np.nonzero(keep)[0]


def clay(V, F, rgb, view, cell, box=None):
    im, fid = N.ortho_map(V, F, rgb, view, cell, box=box)
    return im, fid


def wire(V, F, view, cell, base=(150, 150, 156), face_rgb=None, box=None, crease=True, width=1, only=None):
    """clay + visible-edge wire; edges coloured by dihedral (grey 8-25, yellow 25-75, red > 75 deg); faint grey below 8."""
    rgb = np.tile(np.array(base, float), (len(F), 1)) if face_rgb is None else np.asarray(face_rgb, float)
    v = N.VIEW_DEG[view] if isinstance(view, str) else view
    if box is None: box = N.view_box(V[np.unique(F)], v)
    im, fid = N.ortho_map(V, F, rgb, view, cell, box=box)
    xy, _, s = FA.project(V, v, cell, box)
    vis = np.zeros(len(F), bool)
    ids, cnt = np.unique(fid[fid >= 0], return_counts=True); vis[ids[cnt >= 2]] = True
    if only is not None: vis &= only
    e, f1, f2, ang, el, sgn, Fw, Pw = A.dihedrals(V, F)
    # map welded edge -> original vertex coords via faces: draw with welded positions projected
    xyw, _, _ = FA.project(Pw, v, cell, box)
    d = ImageDraw.Draw(im)
    ev = vis[f1] | vis[f2]
    order = np.argsort(ang)
    for i in order:
        if not ev[i]: continue
        a = ang[i]
        col = (60, 62, 68)
        if crease:
            for lo, hi, c in CREASE:
                if lo <= a < hi: col = c
        (x0, y0), (x1, y1) = xyw[e[i, 0]], xyw[e[i, 1]]
        d.line([(x0, y0), (x1, y1)], fill=col, width=width)
    return im


def skin_map(V, F, view, cell):
    _, _, _, _, area = FA.tri_geom(V, F)
    Fw, _ = A.weld_vertices(V, F)
    lab = FA.shells_of(Fw, Fw.max() + 1)
    sa = np.bincount(lab, weights=area)
    order = np.argsort(-sa); rank = np.empty_like(order); rank[order] = np.arange(len(order))
    pal = [(70, 150, 235), (240, 120, 60), (110, 200, 110), (230, 200, 70), (200, 100, 220), (90, 210, 210), (240, 90, 120),
           (160, 160, 90), (130, 110, 230), (220, 160, 120)]
    rgb = np.array([pal[rank[l] % len(pal)] if rank[l] < 10 else (230, 230, 230) for l in lab], float)
    im, _ = N.ortho_map(V, F, rgb, view, cell)
    return im, int((sa >= 0.002 * sa.sum()).sum()), float(sa.max() / sa.sum())


def chart(series, w, h, title, xlab='', ylab='', yr=None, xr=(0, 1), legend=True, hlines=()):
    """series: list of (name, xs, ys, colour, width)."""
    im = Image.new('RGB', (w, h), PANEL); d = ImageDraw.Draw(im)
    d.text((10, 6), title, fill=INK, font=font(15, True))
    L, T, R, Bm = 52, 32, w - 12, h - 34
    allv = [y for s in series for y in s[2] if y is not None and not (isinstance(y, float) and math.isnan(y))]
    if yr is None:
        yr = (min(allv + [0]), max(allv) * 1.08 if allv else 1)
    d.rectangle([L, T, R, Bm], outline=(70, 72, 78))
    for k in range(5):
        yv = yr[0] + (yr[1] - yr[0]) * k / 4; py = Bm - (Bm - T) * k / 4
        d.line([(L, py), (R, py)], fill=(52, 54, 60)); d.text((6, py - 7), f'{yv:.2f}', fill=DIM, font=font(11))
    for yv, col, lab in hlines:
        py = Bm - (Bm - T) * (yv - yr[0]) / (yr[1] - yr[0]); d.line([(L, py), (R, py)], fill=col, width=1)
        d.text((R - 6 - d.textlength(lab, font=font(11)), py - 14), lab, fill=col, font=font(11))
    d.text((L, Bm + 14), xlab, fill=DIM, font=font(12)); d.text((L + 4, T + 2), ylab, fill=DIM, font=font(11))
    for name, xs, ys, col, wd in series:
        pts = [(L + (R - L) * (x - xr[0]) / (xr[1] - xr[0]), Bm - (Bm - T) * (y - yr[0]) / (yr[1] - yr[0]))
               for x, y in zip(xs, ys) if y is not None and not (isinstance(y, float) and math.isnan(y))]
        if len(pts) > 1: d.line(pts, fill=col, width=wd)
        for p in pts: d.ellipse([p[0] - 2, p[1] - 2, p[0] + 2, p[1] + 2], fill=col)
    if legend:
        y = T + 4
        for name, xs, ys, col, wd in series:
            tw = d.textlength(name, font=font(12))
            d.rectangle([R - tw - 26, y + 4, R - tw - 14, y + 10], fill=col); d.text((R - tw - 8, y), name, fill=INK2, font=font(12)); y += 16
    return im


def table(rows, colw, rowh=22, head_bold=True, size=13, colours=None):
    W = sum(colw); H = rowh * len(rows) + 4
    im = Image.new('RGB', (W, H), PANEL); d = ImageDraw.Draw(im)
    for j, row in enumerate(rows):
        x = 0; y = 2 + j * rowh
        if j % 2 == 1: d.rectangle([0, y, W, y + rowh - 1], fill=(40, 41, 46))
        for i, (cell, cw) in enumerate(zip(row, colw)):
            col = INK if j == 0 or i == 0 else INK2
            if colours and (j, i) in colours: col = colours[(j, i)]
            d.text((x + 6, y + 3), str(cell), fill=col, font=font(size, bold=(j == 0 and head_bold) or i == 0))
            x += cw
    return im


def label(im, text, sub=None, col=INK):
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, im.width, 22 if not sub else 40], fill=(20, 20, 24))
    d.text((6, 3), text, fill=col, font=font(14, True))
    if sub: d.text((6, 21), sub, fill=DIM, font=font(12))
    return im


def text_panel(w, lines, size=14, title=None, gap=5):
    from boardkit import text_block
    im = Image.new('RGB', (w, 4000), PANEL); d = ImageDraw.Draw(im)
    y = 8
    if title: d.text((10, y), title, fill=INK, font=font(17, True)); y += 28
    y = text_block(d, (10, y), lines, size=size, width=w - 20, gap=gap)
    return im.crop((0, 0, w, y + 8))


def subset_def(key, mask, tag, colours=None):
    """posed stand-frame-0 static model of the faces in `mask` (full face index space), re-indexed, written with the
    native codec; priorities / render types / alpha copied like w3lib.static_def.  -> def path"""
    p = N.posed(key)
    F = p['F'][mask]
    used, inv = np.unique(F, return_inverse=True)
    Fi = inv.reshape(-1, 3)
    C = (np.asarray(p['C']) if colours is None else np.asarray(colours))[mask]
    Vs = np.asarray(p['Vs'][used]).copy(); Vs[:, 0] -= int(round(Vs[:, 0].mean())); Vs[:, 2] -= int(round(Vs[:, 2].mean()))
    g = dict(vertices=[list(map(int, v)) for v in Vs], faces=[tuple(map(int, f)) for f in Fi],
             colors=[int(c) & 0xffff for c in C], priority=0)
    T = np.asarray(p['T'])[mask]; Al = np.asarray(p['A'])[mask].copy()
    if (T == 1).any(): g['render_types'] = [1 if int(t) == 1 else 0 for t in T]
    Al[T >= 2] = 255
    if Al.any(): g['alpha'] = [int(a) for a in Al]
    d = N.WORK / 'static' / key; d.mkdir(parents=True, exist_ok=True)
    (d / f'{tag}.bin').write_bytes(N.W.native_codec.model(g))
    sc = p['scale']
    f = d / f'{tag}.def'
    f.write_text('\n'.join([f'name={key}-{tag}', 'models=' + (d / f'{tag}.bin').as_posix(), f'ambient={p["amb"]}',
                            f'contrast={p["con"]}', f'scale={sc[0]},{sc[1]}', 'zbuffer=1']) + '\n')
    return f


def client_subset(key, mask, tag, yaw, pitch=128, target=520, out=580, colours=None):
    f = subset_def(key, mask, tag, colours)
    im, z = N.W.draw_fit(None, yaw, pitch, target=target, out=out, entry_override=('def:' + f.as_posix(), 'bind'), cache=N.CACHE)
    return im


def section(w, title, sub=None):
    im = Image.new('RGB', (w, 46 if sub else 32), BG); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 6, im.height], fill=(120, 180, 255))
    d.text((14, 4), title, fill=INK, font=font(19, True))
    if sub: d.text((14, 27), sub, fill=DIM, font=font(13))
    return im


def row(ims, gap=8, bg=BG):
    w = sum(i.width for i in ims) + gap * (len(ims) - 1); h = max(i.height for i in ims)
    can = Image.new('RGB', (w, h), bg); x = 0
    for i in ims: can.paste(i, (x, 0)); x += i.width + gap
    return can


def stack(ims, gap=10, bg=BG, w=None):
    w = w or max(i.width for i in ims); h = sum(i.height for i in ims) + gap * (len(ims) - 1)
    can = Image.new('RGB', (w, h), bg); y = 0
    for i in ims: can.paste(i, (0, y)); y += i.height + gap
    return can


def tips_overlay(im, V, F, view, cell, box, H, colour=(255, 255, 255), min_len=0.008, filt=None):
    tips, P = A.spike_tips(V, F, H, cone=45.0, min_len=min_len)
    pts = np.array([t[0] for t in tips if filt is None or filt(t)]) if tips else np.zeros((0, 3))
    if not len(pts): return im, 0
    xy, _, _ = FA.project(pts, N.VIEW_DEG[view] if isinstance(view, str) else view, cell, box)
    d = ImageDraw.Draw(im)
    for x, y in xy: d.ellipse([x - 4, y - 4, x + 4, y + 4], outline=colour, width=2)
    return im, len(pts)


def legend(items, w, size=13, cols=1):
    rows_ = math.ceil(len(items) / cols); im = Image.new('RGB', (w, rows_ * (size + 7) + 10), PANEL); d = ImageDraw.Draw(im)
    cw = w // cols
    for i, (txt, col) in enumerate(items):
        x = 8 + (i // rows_) * cw; y = 6 + (i % rows_) * (size + 7)
        d.rectangle([x, y + 3, x + 12, y + 13], fill=col); d.text((x + 18, y), txt, fill=INK2, font=font(size))
    return im


def lineup(keys, yaw=1700, target=270, out=318, meas=None):
    tiles = []
    for k in keys:
        im = client(k, yaw, 128, target=target, out=out)
        s = N.SUBJECTS[k]; col = OURS if s['src'] == 'ours' else REAL
        sub = (f"{meas[k]['tris']} tris" if meas else '') + (f"  {s.get('verdict')}" if s['src'] == 'ours' else '')
        tiles.append(label(im, s['label'], sub, col))
    return row(tiles, gap=10)


def region_tile(k, view, cell, meas, order):
    V, F, R, _ = form(k)
    im, _ = clay(V, F, np.array([N.REGION_COL.get(r, (90, 90, 90)) for r in R]), view, cell)
    label(im, N.SUBJECTS[k]['label'].replace('OURS ', '*'), None, OURS if N.SUBJECTS[k]['src'] == 'ours' else REAL)
    b = meas[k]['budget']
    bar = Image.new('RGB', (cell, 58), PANEL); dd = ImageDraw.Draw(bar); x = 4
    for r in order:
        if r in b:
            w_ = int((cell - 8) * b[r]['share']); dd.rectangle([x, 4, x + w_, 20], fill=N.REGION_COL[r]); x += w_
    dd.text((4, 24), f"head {100 * b['HEAD_TOTAL']['share']:.0f} % at {b['HEAD_TOTAL']['density']:.1f}x | {meas[k]['tris']} tris", fill=INK2, font=font(12))
    c = meas[k]['construction']
    dd.text((4, 40), f"skins {c['shells']}, main {c['main_shell_share']:.2f}, slit {c['slit_share']:.3f}", fill=DIM, font=font(12))
    return stack([im, bar], gap=0)


def head_proud_tile(k, view, cell, meas):
    """silhouettes: body grey, head red where it breaks the outline, dark red where the body covers it; lines at the
    head top (red) and the arm top (green)."""
    V, F, R, _ = form(k)
    hm = np.isin(R, ('head', 'skull', 'jaw', 'horns'))
    v = N.VIEW_DEG[view] if isinstance(view, str) else view
    box = N.view_box(V[np.unique(F)], v)
    sb, s = A._sil(V, F[~hm], v, cell, box); sh, _ = A._sil(V, F[hm], v, cell, box)
    img = np.zeros((cell, cell, 3), np.uint8); img[:] = (18, 18, 22)
    img[sb] = (105, 108, 116); img[sh & ~sb] = (235, 70, 60); img[sh & sb] = (125, 40, 40)
    im = Image.fromarray(img); d = ImageDraw.Draw(im)
    am = R == 'arm'
    for msk, col, txt in ((hm, (235, 70, 60), 'head top'), (am, (90, 210, 110), 'arm top')):
        if not msk.any(): continue
        Q = V[np.unique(F[msk])]
        xy, _, _ = FA.project(Q, v, cell, box); y = xy[:, 1].min()
        d.line([(0, y), (cell, y)], fill=col, width=1); d.text((cell - 70, y - 15), txt, fill=col, font=font(12))
    hd = meas[k]['head']
    key = 'head_free_side' if view == 'side' else 'head_free_q34' if view == 'q34' else 'head_free_front'
    cap = label(Image.new('RGB', (cell, 42), BG), N.SUBJECTS[k]['label'].replace('OURS ', '*') + f': {view}',
                f"head free {hd.get(key, 0):.2f} (bright red share)", OURS if N.SUBJECTS[k]['src'] == 'ours' else REAL)
    return stack([cap, im], gap=0)


def dorsal_tile(k, cell, meas):
    from scipy.signal import find_peaks
    V, F, R, _ = form(k)
    bm = np.isin(R, ('neck', 'torso', 'tail', 'carapace'))
    if bm.sum() < 30: bm = np.ones(len(F), bool)
    v = N.VIEW_DEG['side']; box = N.view_box(V[np.unique(F[bm])], v)
    m, s = A._sil(V, F[bm], v, cell, box)
    allm, _ = A._sil(V, F, v, cell, box)
    img = np.zeros((cell, cell, 3), np.uint8); img[:] = (18, 18, 22); img[allm] = (60, 62, 70); img[m] = (60, 150, 235)
    im = Image.fromarray(img); d = ImageDraw.Draw(im)
    cols = np.nonzero(m.any(0))[0]
    top = np.array([np.nonzero(m[:, x])[0].min() for x in cols], float)
    H = meas[k]['H']
    pk, _ = find_peaks(-top, prominence=0.015 * H * s)
    d.line(list(zip(cols.tolist(), top.tolist())), fill=(255, 214, 90), width=1)
    for i in pk: d.ellipse([cols[i] - 5, top[i] - 5, cols[i] + 5, top[i] + 5], outline=(255, 80, 70), width=2)
    dd = meas[k].get('dorsal', {})
    cap = label(Image.new('RGB', (cell, 42), BG), N.SUBJECTS[k]['label'].replace('OURS ', '*'),
                f"{dd.get('ridge_peaks', 0)} ridge peaks, spacing {dd.get('mean_spacing_L') or 0:.3f} L", OURS if N.SUBJECTS[k]['src'] == 'ours' else REAL)
    return stack([cap, im], gap=0)


def weapon_tile(k, view, cell, meas):
    V, F, R, _ = form(k)
    hm = np.isin(R, ('head',)); wm = R == 'weapon'; cm = R == 'cape'
    v = N.VIEW_DEG[view] if isinstance(view, str) else view
    box = N.view_box(V[np.unique(F)], v)
    sb, s = A._sil(V, F[~(hm | wm | cm)], v, cell, box); sh, _ = A._sil(V, F[hm], v, cell, box)
    sw, _ = A._sil(V, F[wm], v, cell, box) if wm.any() else (np.zeros_like(sb), s)
    sc, _ = A._sil(V, F[cm], v, cell, box) if cm.any() else (np.zeros_like(sb), s)
    img = np.zeros((cell, cell, 3), np.uint8); img[:] = (18, 18, 22)
    img[sc] = (150, 120, 90); img[sb] = (105, 108, 116); img[sh] = (235, 70, 60); img[sw] = (245, 245, 245); img[sw & sh] = (255, 170, 0)
    im = Image.fromarray(img)
    hu = meas[k].get('humanoid', {})
    g = hu.get(f'weapon_head_gap_{view}_H'); o = hu.get(f'weapon_head_occluded_{view}')
    sub = 'no weapon' if g is None else f"gap {g:.3f} Hb, head hidden by weapon {o:.0%}"
    cap = label(Image.new('RGB', (cell, 42), BG), N.SUBJECTS[k]['label'].replace('OURS ', '*') + f': {view}', sub,
                OURS if N.SUBJECTS[k]['src'] == 'ours' else REAL)
    return stack([cap, im], gap=0)


def skin_tile(k, view, cell, meas):
    V, F, R, _ = form(k)
    im, n, main = skin_map(V, F, view, cell)
    c = meas[k]['construction']
    cap = label(Image.new('RGB', (cell, 42), BG), N.SUBJECTS[k]['label'].replace('OURS ', '*'),
                f"{c['shells']} skins (>= 0.2 % area), largest {c['main_shell_share']:.0%}, air slit {c['slit_share']:.0%}",
                OURS if N.SUBJECTS[k]['src'] == 'ours' else REAL)
    return stack([cap, im], gap=0)
