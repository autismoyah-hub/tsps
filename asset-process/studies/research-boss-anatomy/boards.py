"""The visual comparison boards (render/research-boss-anatomy-boards/). Private: cache-derived.
usage: boards.py [N..]   1 stand line-up, 3 silhouette grammar, 4 budget bars, 5 folds and seams, 6 yaws at 1x, 7 Araxxor target
"""
import sys, os, json, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw
from common import *

W = RENDER / 'work'
R = json.loads((DATA / 'regions.json').read_text())
P = json.loads((DATA / 'proportions.json').read_text()) if (DATA / 'proportions.json').exists() else {}
A = [k for k in BOSSES if BOSSES[k]['fam'] == 'A']; Bk = [k for k in BOSSES if BOSSES[k]['fam'] == 'B']; O = list(OURS)
def name(k): return BOSSES[k]['name'] if k in BOSSES else f"{OURS[k]['name']} ({OURS[k]['verdict']})"
BGc = (40, 38, 34); FG = (232, 230, 225); MUTED = (160, 156, 150)

def label(im, text, size=16, h=26, color=FG):
    im = Image.fromarray(im) if isinstance(im, np.ndarray) else im
    out = Image.new('RGB', (im.width, im.height + h), BGc); out.paste(im, (0, h))
    ImageDraw.Draw(out).text((6, 4), text, fill=color, font=font(size)); return out

def grid(tiles, cols, pad=8):
    w = max(t.width for t in tiles); h = max(t.height for t in tiles); rows = -(-len(tiles) // cols)
    out = Image.new('RGB', (cols * (w + pad) + pad, rows * (h + pad) + pad), BGc)
    for i, t in enumerate(tiles): out.paste(t, (pad + (i % cols) * (w + pad), pad + (i // cols) * (h + pad)))
    return out

def title(img, text, sub=None):
    h = 64 if sub else 40
    out = Image.new('RGB', (img.width, img.height + h), BGc); out.paste(img, (0, h)); d = ImageDraw.Draw(out)
    d.text((10, 6), text, fill=FG, font=font(24))
    if sub: d.text((10, 38), sub, fill=MUTED, font=font(15))
    return out

def crop_figure(a, pad=10):
    m = (a != BG).any(2)
    if not m.any(): return a
    ys, xs = np.nonzero(m)
    return a[max(0, ys.min() - pad):ys.max() + pad, max(0, xs.min() - pad):xs.max() + pad]

def fit(a, h, w=None):
    im = Image.fromarray(a) if isinstance(a, np.ndarray) else a
    s = h / im.height
    if w and im.width * s > w: s = w / im.width
    return im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)

def pad_to(im, w, h):
    out = Image.new('RGB', (w, h), tuple(int(x) for x in BG)); out.paste(im, ((w - im.width) // 2, h - im.height)); return out

# ------------------------------------------------------------------------------------------------ 1
def board1():
    tiles = []
    for k in A + Bk:
        a = np.asarray(Image.open(W / f'stand-{k}.png'))
        views = [crop_figure(a[:, i * 420:(i + 1) * 420]) for i in (0, 1, 2)]
        ims = [pad_to(fit(v, 260, 300), 300, 270) for v in views]
        row = Image.new('RGB', (900, 270)); [row.paste(im, (i * 300, 0)) for i, im in enumerate(ims)]
        tiles.append(label(row, f"{name(k)}  ·  family {BOSSES[k]['fam']}  ·  npc {BOSSES[k]['npc']}"))
    img = title(grid(tiles, 2), 'Board 1 · The eleven real bosses in their own stand pose (frame 0), yaw 0 / 256 / 512',
                'Drawn by the client harness (asset_bone grid, lit once at rest as the game does). Each figure is scaled to its cell; sizes are not comparable here (see board 6).')
    img.save(RENDER / 'board-01-stand-lineup.png')

# ------------------------------------------------------------------------------------------------ 3
def board3():
    tiles = []
    for k in A + Bk + O:
        a = np.asarray(Image.open(W / f'coded-{k}.png'))
        f, s = crop_figure(a[:, :640]), crop_figure(a[:, 640:])
        row = Image.new('RGB', (560, 300), tuple(int(x) for x in BG)); row.paste(pad_to(fit(f, 290, 270), 275, 300), (0, 0)); row.paste(pad_to(fit(s, 290, 270), 275, 300), (285, 0))
        p = P.get(k, {}); fn = p.get('front_noprops', {}); fr = p.get('front', {})
        line = (f"H/W {fn.get('h_over_w', 0):.2f} · shoulder/H {fn.get('shoulder_px_over_height') or 0:.2f} · head h {fr.get('head_height_share', 0):.2f} · "
                f"props h {fr.get('props_height_share', 0):.2f} · solidity {fr.get('solidity', 0):.2f}")
        t = label(row, name(k), 15, 24); t = label(t, '', 1, 1)
        t2 = Image.new('RGB', (t.width, t.height + 22), BGc); t2.paste(t, (0, 0)); ImageDraw.Draw(t2).text((6, t.height + 2), line, fill=MUTED, font=font(13))
        tiles.append(t2)
    img = grid(tiles, 4)
    leg = Image.new('RGB', (img.width, 34), BGc); d = ImageDraw.Draw(leg); x = 10
    for r in ['head', 'torso', 'arms', 'legs', 'props']:
        d.rectangle((x, 8, x + 20, 26), fill=REGION_RGB[r]); d.text((x + 26, 8), REGION_NAME[r], fill=FG, font=font(14)); x += 60 + 8 * len(REGION_NAME[r])
    full = Image.new('RGB', (img.width, img.height + 34), BGc); full.paste(leg, (0, 0)); full.paste(img, (0, 34))
    # recolour code colours to the board palette for legibility
    title(full, 'Board 3 · Silhouette grammar: every pixel coloured by anatomical region, in the stand pose (front | side, pitch 0)',
          'Rows: family A (Track 1), family B (Track 2), our five judged builds (rest pose). Translucent body faces drawn as their region; effects, ground and alpha-254 volumes not drawn.').save(RENDER / 'board-03-silhouette-grammar.png')

# ------------------------------------------------------------------------------------------------ 4
def board4():
    keys = A + Bk + O; BODY = ['head', 'torso', 'arms', 'legs', 'props']
    rowh = 30; left = 260; barw = 620; gap = 40
    H = 170 + len(keys) * rowh + 3 * 20
    img = Image.new('RGB', (left + 2 * barw + gap + 60, H), BGc); d = ImageDraw.Draw(img)
    d.text((10, 8), 'Board 4 · Where the faces go (left: % of all drawn faces) and how fine each region is cut (right: density)', fill=FG, font=font(22))
    d.text((10, 40), 'Density = region face share / region surface share on the opaque body (1 = average face size; 2 = faces half the size). Real bosses: head 1.4-3.8, props 0.5-0.8.', fill=MUTED, font=font(14))
    x0 = left; x1 = left + barw + gap
    d.text((x0, 66), 'share of drawn faces', fill=MUTED, font=font(14)); d.text((x1, 66), 'density by region (dot), 1.0 line', fill=MUTED, font=font(14))
    y = 92; prev = None
    for k in keys:
        g = BOSSES[k]['fam'] if k in BOSSES else 'ours'
        if g != prev: y += 12; d.text((10, y - 4), {'A': 'Family A · Track 1', 'B': 'Family B · Track 2', 'ours': 'Ours (judged)'}[g], fill=(220, 190, 120), font=font(14)); y += 18; prev = g
        d.text((10, y + 6), name(k)[:34], fill=FG, font=font(14))
        x = x0
        for r in REGIONS:
            sh = R[k]['regions'][r]['face_share_all']; w = int(sh * barw)
            if w > 0:
                d.rectangle((x, y + 4, x + w - 1, y + rowh - 6), fill=REGION_RGB[r])
                if w > 26: d.text((x + 3, y + 7), f'{100 * sh:.0f}', fill=(20, 20, 20), font=font(12))
            x += w
        # density panel: 0..4 scale
        d.line((x1 + int(barw * 1 / 4), y + 2, x1 + int(barw * 1 / 4), y + rowh - 4), fill=(90, 90, 90))
        for r in BODY:
            dv = R[k]['regions'][r].get('density')
            if dv: cx = x1 + int(barw * min(dv, 4) / 4); d.ellipse((cx - 6, y + rowh // 2 - 6, cx + 6, y + rowh // 2 + 6), fill=REGION_RGB[r], outline=(20, 20, 20))
        y += rowh
    for i in range(5): d.text((x1 + int(barw * i / 4) - 4, y + 4), str(i), fill=MUTED, font=font(12))
    lx = 10; ly = H - 22
    for r in REGIONS:
        d.rectangle((lx, ly, lx + 14, ly + 14), fill=REGION_RGB[r]); d.text((lx + 18, ly - 2), r, fill=FG, font=font(13)); lx += 90
    img.save(RENDER / 'board-04-face-budget.png')

# ------------------------------------------------------------------------------------------------ 5
def fold_view(k, view, h=420):
    from segment import segment
    import cv2
    s = segment(k); m = s['m']; d = s['drawn']; body = d & np.isin(s['region'], ['head', 'torso', 'arms', 'legs', 'props'])
    V = m['V']; F = m['F'][body]; C = m['C'][body]; reg = s['region'][body]
    Vb = V[np.unique(F)]; lo, hi = Vb.min(0), Vb.max(0); px = h / max(hi[1] - lo[1], (hi[0] - lo[0]) * .8, 1)
    cols = [tuple(int(c * .55 + 60) for c in rgb(x)) for x in C]
    im, _ = ortho(V, F, cols, view, px, lo, hi)
    area, unit, cen = face_geometry(V, F)
    edges = collections.defaultdict(list)
    for i, f in enumerate(F):
        for a, b in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])): edges[(min(a, b), max(a, b))].append(i)
    (ax, ay), az = VIEWS[view]
    sgn = -1 if view == 'back' else 1
    vis = (unit[:, az] * -sgn) > 0.05            # faces turned toward the viewer (rough visibility)
    def P2(v):
        x = (V[v, ax] - lo[ax]) * px + 8
        if view == 'back': x = im.shape[1] - x
        return int(x), int((V[v, ay] - lo[ay]) * px + 8)
    for (a, b), fs in edges.items():
        if len(fs) != 2 or not (vis[fs[0]] or vis[fs[1]]): continue
        i, j = fs; fo = np.degrees(np.arccos(np.clip(unit[i] @ unit[j], -1, 1)))
        col = None
        if reg[i] != reg[j]: col = (255, 255, 255) if C[i] != C[j] else (255, 40, 200)
        elif fo >= 50: col = (60, 220, 255)
        elif fo >= 30 and C[i] == C[j]: col = (255, 220, 40)
        if col: cv2.line(im, P2(a), P2(b), col, 1, cv2.LINE_AA)
    return im

def board5():
    keys = ['branda', 'sol', 'nightmare', 'araxxor', 'yama', 'maggot', 'wg3', 'wg4', 'watcher4']
    tiles = []
    for k in keys:
        f = fold_view(k, 'front'); s = fold_view(k, 'side')
        row = Image.new('RGB', (900, 440), tuple(int(x) for x in BG)); row.paste(pad_to(fit(f, 430, 440), 445, 440), (0, 0)); row.paste(pad_to(fit(s, 430, 440), 445, 440), (455, 0))
        r = R[k]['regions']; j = R[k]['region_joints']
        seam = [v['paint_change_share'] for kk, v in j.items() if kk in ('head|torso', 'arms|torso', 'legs|torso')]
        t = label(row, f"{name(k)}  ·  seams with a paint change {100 * np.mean(seam):.0f}%  ·  firm folds on props {100 * (r['props'].get('fold_firm_30_50') or 0):.0f}%", 15)
        tiles.append(t)
    img = grid(tiles, 3)
    title(img, 'Board 5 · How surfaces are split: hard folds ≥50° (cyan), uncommitted firm folds 30-50° inside one paint (yellow), region seams with a paint change (white) and without (magenta)',
          'Rest / bind mesh, orthographic, faces in their paint (darkened), edges of faces turned to the viewer. Real bosses put a paint change on 20-50% of seam length; our Warden-Generals on 0%.').save(RENDER / 'board-05-folds-and-seams.png')

# ------------------------------------------------------------------------------------------------ 6
def board6():
    keys = ['branda', 'sol', 'nex', 'nightmare', 'araxxor', 'doom', 'maggot', 'yama', 'wg4', 'watcher4', 'unset_b']
    tiles = []
    for k in keys:
        a = np.asarray(Image.open(W / f'coded-yaws-{k}.png'))     # 1280 x 640: two rows of four yaws
        cells = [a[r * 320:(r + 1) * 320, c * 320:(c + 1) * 320] for r in range(2) for c in range(4)]
        p = P.get(k, {})
        ims = [pad_to(fit(crop_figure(c), 150, 150), 150, 155) for c in cells]
        row = Image.new('RGB', (8 * 150, 155)); [row.paste(im, (i * 150, 0)) for i, im in enumerate(ims)]
        hv = p.get('head_visible_min'); tiles.append(label(row, f"{name(k)} · head share worst yaw {100 * (hv or 0):.0f}% · area min/max {p.get('game_px_min_over_max', 0):.2f}", 14))
    title(grid(tiles, 1), 'Board 6 · Reading from every camera yaw: the eight yaws of the game camera (pitch 192), stand pose, coded by region',
          'Each cell is scaled to fit; numbers come from the true-scale pictures (data/proportions.json "yaws").').save(RENDER / 'board-06-every-yaw.png')

# ------------------------------------------------------------------------------------------------ 7
def board7():
    a = np.asarray(Image.open(W / 'stand-araxxor.png'))
    views = [pad_to(fit(crop_figure(a[:, i * 420:(i + 1) * 420]), 230, 400), 400, 240) for i in range(4)]
    top = Image.new('RGB', (1600, 240)); [top.paste(v, (i * 400, 0)) for i, v in enumerate(views)]
    c = np.asarray(Image.open(W / 'coded-araxxor.png'))
    cod = Image.new('RGB', (1600, 300), tuple(int(x) for x in BG)); cod.paste(pad_to(fit(crop_figure(c[:, :640]), 280, 780), 790, 300), (0, 0)); cod.paste(pad_to(fit(crop_figure(c[:, 640:]), 280, 780), 790, 300), (800, 0))
    pm = Image.open(W / 'parts-araxxor.png'); pm = fit(pm, 560, 1600)
    sheet = B / 'research-boss-anatomy' / 'work-araxxor' / 'sheet' / 'sheet-13668.png'
    parts = [label(top, 'Real Araxxor 13668, stand 11473 frame 0, yaw 0 / 256 / 512 / 1536 (client harness)'),
             label(cod, 'The same pose coded by region: head (red), torso (blue), legs (yellow)'),
             label(pm, 'Rest mesh: paint (top) and the 170 vertex labels of base 2351 (bottom); the tall spiral and the dome are effects')]
    if sheet.exists(): parts.append(label(fit(Image.open(sheet), 520, 1600), 'Stock sheet_npc through the one-model adapter: the alpha-254 dome is painted opaque (green) and hides the spider: NOT usable as is'))
    sb = B / 'research-boss-anatomy' / 'work-araxxor' / 'sheet-body' / 'board-paint.png'
    if sb.exists(): parts.append(label(fit(Image.open(sb), 560, 1600), 'Adapter part 2: sheet_boss with the dome, spiral and acid pool (654 faces) set undrawn: the spider fills every view'))
    hgt = sum(p.height for p in parts) + 10 * len(parts); img = Image.new('RGB', (max(p.width for p in parts) + 20, hgt), BGc); y = 0
    for p in parts: img.paste(p, (10, y)); y += p.height + 10
    title(img, 'Board 7 · Track 2 Phase 2 target: Araxxor 13668', 'Classic base 2351 (222 groups, 18 sequences); models 54289 (3,350 faces) + 54290 (380-face alpha-254 dome). One-model merge draws identically on every frame of all 18 sequences.').save(RENDER / 'board-07-araxxor-target.png')

if __name__ == '__main__':
    which = [int(x) for x in sys.argv[1:]] or [1, 3, 4, 5, 6, 7]
    for n in which: globals()[f'board{n}'](); print('board', n)
