"""boards.py: the two proof boards. Private: cache-derived pictures (render/research-armour-craft-proof/, never committed).

usage: P boards.py [1|2|3|all]
  1 -> board-01-helms-anatomy.png      real helms beside Meridian v5 (Strong) and Umbral A / C (failed): client pictures
                                       close and at game size (1x, and 1x blown up x3 pixel for pixel), the measure map
                                       (void, signature, folds) and the measured numbers
  2 -> board-02-armour-sets-and-ground.png   real sets worn male and female, ground drops, chatheads and icons
  3 -> board-03-recipes.png             real paint beside the same geometry repainted with ARMOUR_RECIPES
All pictures are the client's own (tools/pose.py, research_pose.exe, research_items.exe, meridian_ground.exe).
"""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import sys, json, subprocess, pathlib, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import armlib as A
import itemlib as IL

OUT = A.OUT_RENDER
OUT.mkdir(parents=True, exist_ok=True)
WORK = A.HERE / 'work'
BG = (24, 22, 20)
FG = (235, 230, 220)
DIM = (160, 155, 145)
RED = (235, 80, 70)
GRN = (110, 210, 120)


def font(sz):
    for f in (_AP.fix('<FONT_DIR>/consola.ttf'), _AP.fix('<FONT_DIR>/arial.ttf')):
        try:
            return ImageFont.truetype(f, sz)
        except OSError:
            pass
    return ImageFont.load_default()


F12, F14, F18, F26 = font(12), font(14), font(18), font(26)


def pose(entries, zoom, yaw, cell, aim='head', extra=()):
    """tools/pose.py, one picture per entry (PIL images, no labels)."""
    with tempfile.TemporaryDirectory(dir=WORK) as t:
        p = pathlib.Path(t) / 'p.png'
        r = subprocess.run([A.PY, '-I', str(A.ROOT / 'tools/pose.py'), str(p), ','.join(entries), '--zoom', str(zoom),
                            '--yaw', str(yaw), '--aim', str(aim), '--cell', cell, '--keep-bmp', *extra], capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(r.stdout + r.stderr)
        im = Image.open(p.with_suffix('.bmp')).convert('RGB'); im.load()
    w = int(cell.split('x')[0])
    return [im.crop((i * w, 0, (i + 1) * w, im.height)) for i in range(len(entries))]


def rpose(entries, extra, cell):
    """research_pose.exe (female figure, chathead)."""
    with tempfile.TemporaryDirectory(dir=WORK) as t:
        bmp = pathlib.Path(t) / 'p.bmp'
        subprocess.run([IL.RESEARCH_POSE, IL.CACHE, str(bmp), *extra, f'cell={cell}', *entries], capture_output=True, check=True)
        im = Image.open(bmp).convert('RGB'); im.load()
    w = int(cell.split('x')[0])
    return [im.crop((i * w, 0, (i + 1) * w, im.height)) for i in range(len(entries))]


def icons(specs):
    with tempfile.TemporaryDirectory(dir=WORK) as t:
        bmp = pathlib.Path(t) / 'i.bmp'
        subprocess.run([IL.RESEARCH_ITEMS, IL.CACHE, 'icons', str(bmp), 'outline=1', 'shadow=302020', 'bg=3e3529', *specs],
                       capture_output=True, check=True)
        im = Image.open(bmp).convert('RGB'); im.load()
    return [im.crop((i * 36, 0, (i + 1) * 36, 32)) for i in range(len(specs))]


def ground(left, mid, right):
    with tempfile.TemporaryDirectory(dir=WORK) as t:
        bmp = pathlib.Path(t) / 'g.bmp'
        subprocess.run([str(_AP.exe('meridian_ground.exe', IL.EXE_DIR)), IL.CACHE, str(bmp), left, mid, right], capture_output=True, check=True)
        im = Image.open(bmp).convert('RGB'); im.load()
    return im


def m(path, slot):
    return f'model:{pathlib.Path(path).as_posix()}@{slot}'


def folder_set(folder, suffix=''):
    return '+'.join(m(f'{folder}/{k}{suffix}.bin', s) for k, s in
                    (('cuirass', 'body+arms'), ('legs', 'legs'), ('gauntlets', 'hands'), ('boots', 'feet')))


V5SET = '+'.join([m(A.BB / 'meridian-cuirass-v5/meridian-cuirass-v5-labelled.bin', 'body+arms'),
                  m(A.BB / 'meridian-legs-v5/meridian-legs-v5-labelled.bin', 'legs'),
                  m(A.BB / 'meridian-gauntlets-v5/meridian-gauntlets-v5-labelled.bin', 'hands'),
                  m(A.BB / 'meridian-boots-v5/meridian-boots-v5-labelled.bin', 'feet')])
OH = {k: (p, spec) for k, p, _, _, spec in A.OURS_HELMS}
COLS1 = [  # key, title, verdict, entry
    ('torva', 'Torva full helm', 'real (owner benchmark)', 'item:26382+item:26384+item:26386'),
    ('justiciar', 'Justiciar faceguard', 'real (owner benchmark)', 'item:22326+item:22327+item:22328'),
    ('inquisitor', "Inquisitor's great helm", 'real (unjudged)', 'item:24419+item:24420+item:24421'),
    ('faceguard', 'Neitiznot faceguard', 'real (owner benchmark)', 'item:24271+item:11832+item:11834'),
    ('masori', 'Masori mask (f)', 'real (unjudged)', 'item:27235+item:27238+item:27241'),
    ('serpentine', 'Serpentine helm', 'real (owner benchmark)', 'item:12931+item:11832+item:11834'),
    ('v5', 'Meridian helm v5', 'OURS - Strong', m(OH['v5'][0], 'head+hair+jaw') + '+' + V5SET),
    ('umbralA', 'Umbral helm A', 'OURS - failed', m(OH['umbralA'][0], 'head+hair+jaw') + '+' + folder_set(A.BB / 'umbral-helm-a', '-watch')),
    ('umbralC', 'Umbral helm C', 'OURS - failed', m(OH['umbralC'][0], 'head+hair+jaw') + '+' + folder_set(A.BB / 'umbral-helm-c')),
]


def measure_map(key):
    """front lightness map of the shell: void red outline, signature cyan, hard folds orange (side view beside)."""
    src = dict((k, i) for k, i, *_ in A.REAL_HELMS).get(key)
    mm = A.worn_real(src) if src else A.worn_ours(OH[key][0])
    s = A.shell(mm)
    ex = A.protrusion(s)
    H = json.load(open(A.HERE / 'data/helms.json'))[key]
    pr = ex > H['sig_thr']
    tiles = []
    for view in ('front', 'side'):
        idx, dep = A.raster(s['V'], s['F'], view, A.HEAD_BOX[view])
        msk = idx >= 0
        L = np.where(msk, s['l'][np.maximum(idx, 0)], 0)
        g = np.clip(40 + L * 1.6, 0, 255).astype(np.uint8)
        img = np.zeros(idx.shape + (3,), np.uint8); img[:] = (34, 31, 28)
        img[msk] = np.stack([g, g, g], -1)[msk]
        sig = msk & pr[np.maximum(idx, 0)]
        img[sig] = (img[sig] * 0.5 + np.array([40, 170, 200]) * 0.5).astype(np.uint8)
        if view == 'front':
            from scipy import ndimage
            u0, u1, h0, h1 = A.HEAD_BOX['front']
            Hh = h1 - (np.arange(idx.shape[0]) + 0.5) / A.S
            X = u0 + (np.arange(idx.shape[1]) + 0.5) / A.S
            XX, HH = np.meshgrid(X, Hh)
            zone = (np.abs(XX) <= 10) & (HH >= 168) & (HH <= 192)
            void = msk & zone & (L <= 12)
            edge = ndimage.binary_dilation(void, iterations=2) & ~void
            img[void] = (90, 10, 10)
            img[edge] = RED
        im = Image.fromarray(img).crop((60, 100, 260, 320))   # x -25..25, height 215..160
        tiles.append(im.resize((110, 121), Image.LANCZOS))
    t = Image.new('RGB', (240, 125), BG)
    t.paste(tiles[0], (5, 2)); t.paste(tiles[1], (125, 2))
    return t


def numbers(key):
    H = json.load(open(A.HERE / 'data/helms.json'))[key]
    px = json.load(open(A.HERE / 'data/scale.json'))['300']['px_per_unit']
    P = H['paint']
    sw = [H.get('sig_width_med_front'), H.get('sig_width_med_side')]
    rows = [
        ('faces', f"{H['faces']}"),
        ('stand-off med/p10', f"{H['so_med']:.1f} / {H['so_p10']:.1f}"),
        ('w / h vs bare head', f"{H['w_ratio']:.2f} / {H['h_ratio']:.2f}"),
        ('folds >45 / concave', f"{H['fold_fold45']:.2f} / {H['fold_concave']:.2f}"),
        ('big-plate share', f"{H['plate_big_share']:.2f}"),
        ('void u2 / framed', f"{H['void_area']:.0f} / {H['visor_framed']:.2f}"),
        ('slit h x w', f"{H['slit_h']:.1f} x {H['slit_w']:.1f}"),
        ('crest rise / paired', f"{H['rise_above_crown']:.0f} / {H['sig_paired']:.2f}"),
        ('crest width F/S px', ' / '.join('-' if w is None else f'{w * px:.1f}' for w in sw)),
        ('L min / main p50', f"{P['L_min']} / {P.get('main_p50', 0):.0f}"),
        ('main span / cavity', f"{P.get('main_span', 0):.0f} / {P.get('cavity_dL', 0):+.0f}"),
        ('flat paint change', f"{P['flat_change']:.2f}"),
    ]
    return rows


ACC_BAND = None


def bands():
    H = json.load(open(A.HERE / 'data/helms.json'))
    core = [k for k, r in H.items() if r['group'] == 'ACC']
    g = lambda f: (min(f(H[k]) for k in core), max(f(H[k]) for k in core))
    return dict(fold=g(lambda r: r['fold_fold45']), flat=g(lambda r: r['paint']['flat_change']), so=g(lambda r: r['so_med']))


def board1():
    W = 240
    cols = COLS1
    entries = [c[3] for c in cols]
    close_f = pose(entries, 130, 0, '240x260')
    close_q = pose(entries, 130, 256, '240x260')
    g_f = pose(entries, 300, 0, '80x110')
    g_q = pose(entries, 300, 256, '80x110')
    g_s = pose(entries, 300, 512, '80x110')
    g_body = pose(entries, 300, 192, '80x170', aim='body')
    head_h = 70
    rows_h = [260, 260, 110, 270, 125, 12 * 17 + 10]
    labels = ['close, front (zoom 130 = 4.1 px per unit)', 'close, three-quarter', 'GAME SIZE 1x: front | 3/4 | side (zoom 300 = 1.73 px per unit)',
              '1x three-quarter blown up x3, pixel for pixel                    | 1x whole figure', 'measured: front lightness map (void red, crest cyan) | side',
              'numbers (data/helms.json)']
    Wt = 200 + W * len(cols)
    Ht = 110 + head_h + sum(rows_h) + 8 * len(rows_h) + 60
    b = Image.new('RGB', (Wt, Ht), BG)
    d = ImageDraw.Draw(b)
    d.text((16, 14), 'Board 01 - helm anatomy: the owner\'s benchmark real helms beside our Strong Meridian v5 and the failed Umbral A and C',
           fill=FG, font=F26)
    d.text((16, 52), 'Client pictures (tools/pose.py, actor draw, bind pose, each helm on its own set as judged). Numbers: armour_study.py. '
           'Private: cache-derived. Nothing here is acceptance.', fill=DIM, font=F14)
    bd = bands()
    d.text((16, 76), f"Accepted band (5 real + v5): folds>45 {bd['fold'][0]:.2f}..{bd['fold'][1]:.2f}; flat paint change {bd['flat'][0]:.2f}..{bd['flat'][1]:.2f}; "
           f"stand-off median {bd['so'][0]:.1f}..{bd['so'][1]:.1f}.  Pre-registered test: 0 of 9 face/crest/fold/paint measures separate accepted from rejected (data/test.md).",
           fill=FG, font=F14)
    y0 = 110
    for i, c in enumerate(cols):
        x = 200 + i * W
        colr = GRN if 'Strong' in c[2] else (RED if 'failed' in c[2] else FG)
        d.text((x + 6, y0 + 4), c[1], fill=FG, font=F18)
        d.text((x + 6, y0 + 30), c[2], fill=colr, font=F14)
    y = y0 + head_h
    for r, (h, lab) in enumerate(zip(rows_h, labels)):
        d.text((10, y + 4), '\n'.join(_wrap(lab, 24)), fill=DIM, font=F12)
        for i, c in enumerate(cols):
            x = 200 + i * W
            if r == 0:
                b.paste(close_f[i], (x, y))
            elif r == 1:
                b.paste(close_q[i], (x, y))
            elif r == 2:
                b.paste(g_f[i], (x, y)); b.paste(g_q[i], (x + 80, y)); b.paste(g_s[i], (x + 160, y))
            elif r == 3:
                big = g_q[i].crop((15, 0, 65, 80)).resize((150, 240), Image.NEAREST)
                b.paste(big, (x, y)); b.paste(g_body[i], (x + 155, y + 50))
            elif r == 4:
                b.paste(measure_map(c[0]), (x, y))
            elif r == 5:
                for j, (k, v) in enumerate(numbers(c[0])):
                    d.text((x + 6, y + 4 + j * 17), f'{k:20s}{v}', fill=FG, font=F12)
        y += h + 8
        d.line((10, y - 4, Wt - 10, y - 4), fill=(60, 56, 50))
    d.text((16, y + 6), 'Read with REPORT.md: the numbers describe; they did NOT predict the verdicts (Umbral C is inside the accepted band on all but '
           'flat-area paint change). What the eye sees on C (lopsided crescent, soft face, cheek patchwork) is in REPORT.md.', fill=DIM, font=F14)
    p = OUT / 'board-01-helms-anatomy.png'
    b.save(p); print(p)


def _wrap(t, n):
    out, cur = [], ''
    for w in t.split():
        if len(cur) + len(w) + 1 > n:
            out.append(cur); cur = w
        else:
            cur = (cur + ' ' + w).strip()
    return out + [cur]


SETS2 = [  # title, helm, body, legs
    ('Torva', 26382, 26384, 26386), ('Justiciar', 22326, 22327, 22328), ('Oathplate', 30750, 30753, 30756),
    ("Inquisitor's", 24419, 24420, 24421), ('Masori (f)', 27235, 27238, 27241), ('Virtus', 26241, 26243, 26245),
    ('Ancestral', 21018, 21021, 21024),
]


def board2():
    I = json.load(open(A.HERE / 'data/items.json'))
    Pc = json.load(open(A.HERE / 'data/pieces.json'))
    W = 260
    ent = [f'item:{h}+item:{b_}+item:{l}' for _, h, b_, l in SETS2]
    male = pose(ent, 380, 192, '260x330', aim='body')
    male_back = pose(ent, 760, 1216, '130x330', aim='body')
    fem = rpose(ent, ['gender=1', 'zoom=380', 'yaw=192', 'aim=body', 'draw=actor'], '260x330')
    fem_back = rpose(ent, ['gender=1', 'zoom=760', 'yaw=1216', 'aim=body', 'draw=actor'], '130x330')
    chat_m = rpose([f'item:{h}' for _, h, _, _ in SETS2], ['head=1', 'draw=widget', 'yaw=1882', 'pitch=40', 'zoom=796'], '200x200')
    chat_f = rpose([f'item:{h}' for _, h, _, _ in SETS2], ['head=1', 'gender=1', 'draw=widget', 'yaw=1882', 'pitch=40', 'zoom=796'], '200x200')
    ic = icons([f'item:{i}' for s in SETS2 for i in s[1:]])
    Wt = 230 + W * len(SETS2)
    rows_h = [330, 330, 205, 200, 120, 15 * 17 + 10]
    labels = ['MALE worn, front 3/4 | (back, half size)', 'FEMALE worn (gender=1), same view', 'GROUND drop on the tile (meridian_ground.exe): helm / body / legs at half size; body and helm at 1x',
              'CHATHEAD male | female (head=1, widget draw)', 'INVENTORY icons helm / body / legs, 1x and x3', 'numbers (data/pieces.json, data/items.json)']
    Ht = 160 + sum(rows_h) + 8 * len(rows_h) + 40
    b = Image.new('RGB', (Wt, Ht), BG)
    d = ImageDraw.Draw(b)
    d.text((16, 14), 'Board 02 - complete real end-game sets: worn male and female, ground drops, chatheads and icons', fill=FG, font=F26)
    d.text((16, 52), 'Every picture is the client\'s own drawing of revision-239 items. Private: cache-derived. The patterns an original set must reproduce '
           'are listed in ARMOUR-CRAFT.md section 4.', fill=DIM, font=F14)
    y0 = 90
    for i, s in enumerate(SETS2):
        d.text((230 + i * W + 6, y0 + 10), s[0], fill=FG, font=F18)
    y = y0 + 50
    for r, (h, lab) in enumerate(zip(rows_h, labels)):
        d.text((10, y + 4), '\n'.join(_wrap(lab, 26)), fill=DIM, font=F12)
        for i, s in enumerate(SETS2):
            x = 230 + i * W
            if r == 0:
                b.paste(male[i].crop((40, 0, 220, 330)), (x, y)); b.paste(male_back[i].crop((25, 0, 105, 330)), (x + 180, y))
            elif r == 1:
                b.paste(fem[i].crop((40, 0, 220, 330)), (x, y)); b.paste(fem_back[i].crop((25, 0, 105, 330)), (x + 180, y))
            elif r == 2:
                g = ground(f'item:{s[1]}', f'item:{s[2]}', f'item:{s[3]}')
                crops = [g.crop((cx - 85, 25, cx + 85, 160)) for cx in (178, 383, 595)]       # helm, body, legs as placed
                for j, cimg in enumerate(crops):
                    b.paste(cimg.resize((85, 68), Image.LANCZOS), (x + j * 86, y))
                b.paste(crops[1], (x, y + 70)); b.paste(crops[0].crop((40, 0, 130, 135)), (x + 172, y + 70))
            elif r == 3:
                b.paste(chat_m[i].crop((25, 25, 150, 175)).resize((125, 150)), (x, y + 10))
                b.paste(chat_f[i].crop((25, 25, 150, 175)).resize((125, 150)), (x + 128, y + 10))
            elif r == 4:
                for j in range(3):
                    icn = ic[i * 3 + j]
                    b.paste(icn, (x + 6 + j * 40, y + 2))
                    b.paste(icn.resize((72, 64), Image.NEAREST), (x + 6 + j * 80 if j < 3 else 0, y + 44))
            elif r == 5:
                hb, bb_, lb = I[str(s[1])], I[str(s[2])], I[str(s[3])]
                key = {'Torva': 'torva', 'Justiciar': 'justiciar', 'Oathplate': 'oathplate', "Inquisitor's": 'inquisitor',
                       'Masori (f)': 'masori', 'Virtus': 'virtus', 'Ancestral': 'ancestral'}[s[0]]
                bo, le, se = Pc[key]['body'], Pc[key]['legs'], Pc[key]['seam']
                ln = [('faces h/b/l', f"{hb['male']['faces']}/{bb_['male']['faces']}/{lb['male']['faces']}"),
                      ('F/M width h/b/l', f"{hb['f_over_m_extent'][0]:.2f}/{bb_['f_over_m_extent'][0]:.2f}/{lb['f_over_m_extent'][0]:.2f}"),
                      ('F head drop (h)', f"{hb['f_minus_m_centre'][1]:+.1f}"),
                      ('chat / worn size', f"{hb.get('chat_m', {}).get('over_worn_extent', [0])[0]:.1f}x"),
                      ('chat faces / worn', f"{hb.get('chat_m', {}).get('face_ratio', 0):.2f}"),
                      ('ground: body lies', f"h {bb_['inv']['hi'][1] - bb_['inv']['lo'][1]:.0f} of {bb_['inv']['hi'][2] - bb_['inv']['lo'][2]:.0f}"),
                      ('icon zoom h/b/l', f"{hb['zoom']}/{bb_['zoom']}/{lb['zoom']}"),
                      ('icon xan body', f"{bb_['angles'][0]}"),
                      ('shoulder w/bare', f"{bo.get('width_ratio_shoulder', 0):.2f}"),
                      ('clear sh / waist', f"{bo.get('clear_shoulder_med', 0):.1f} / {bo.get('clear_waist_med', 0):.1f}"),
                      ('emblem u2', f"{bo.get('emblem_area', 0):.0f}"),
                      ('hip layers', f"{le.get('hip_layers_med', 0):.0f}"),
                      ('prio body', ','.join(sorted(bo['prio'], key=int))),
                      ('prio legs', ','.join(sorted(le['prio'], key=int))),
                      ('waist overlap', f"{se['legs_top'] - se['body_low']:.0f}")]
                for j, (k, v) in enumerate(ln):
                    d.text((x + 6, y + 4 + j * 17), f'{k:18s}{v}', fill=FG, font=F12)
        y += h + 8
        d.line((10, y - 4, Wt - 10, y - 4), fill=(60, 56, 50))
    p = OUT / 'board-02-armour-sets-and-ground.png'
    b.save(p); print(p)


def board3():
    """real paint vs ARMOUR_RECIPES on the same geometry (client pictures, helm alone on the bare figure)."""
    import armour_recipes as R
    V = json.load(open(A.HERE / 'data/recipe-validation.json'))
    pairs = [('torva_helm', 'item:26382', 'head+hair+jaw'), ('justiciar_helm', 'item:22326', 'head+hair+jaw'),
             ('oathplate_helm', 'item:30750', 'head+hair+jaw'), ('faceguard', 'item:24271', 'head+hair'),
             ('torva_body', 'item:26384', 'body+arms'), ('torva_helm_framed', 'item:26382', 'head+hair+jaw'),
             ('umbralC_as_dark_steel', m(OH['umbralC'][0], 'head+hair+jaw'), 'head+hair+jaw'),
             ('umbralC_framed', m(OH['umbralC'][0], 'head+hair+jaw'), 'head+hair+jaw')]
    ent = []
    for name, real, slot in pairs:
        ent += [real, m(V[name]['bin'], slot)]
    aim = ['head'] * 8 + ['body', 'body'] + ['head'] * 6
    pics_c, pics_g = [], []
    for i, e in enumerate(ent):
        z, a_ = (130, 'head') if aim[i] == 'head' else (300, 'body')
        pics_c.append(pose([e], z, 256, '200x220', aim=a_)[0])
        pics_g.append(pose([e], 300 if aim[i] == 'head' else 560, 256, '60x75' if aim[i] == 'head' else '90x150', aim=a_)[0])
    W = 210
    Wt = 20 + W * len(ent); Ht = 520
    b = Image.new('RGB', (Wt, Ht), BG); d = ImageDraw.Draw(b)
    d.text((16, 12), 'Board 03 - ARMOUR_RECIPES on real geometry: real paint (left of each pair) vs the recipe (right); close, then 1x and 1x blown up x2. Last three pairs: Torva with the visor_frame recipe, Umbral C repainted without / with visor_frame.',
           fill=FG, font=F18)
    for i, e in enumerate(ent):
        x = 10 + i * W
        name = pairs[i // 2][0]
        d.text((x + 4, 44), name + ('  REAL' if i % 2 == 0 else '  RECIPE'), fill=GRN if i % 2 else FG, font=F12)
        b.paste(pics_c[i], (x, 64))
        b.paste(pics_g[i], (x + 5, 300))
        if aim[i] == 'head':
            b.paste(pics_g[i].resize((pics_g[i].width * 2, pics_g[i].height * 2), Image.NEAREST), (x + 5 + pics_g[i].width + 4, 300))
        r = V[name]['real' if i % 2 == 0 else 'repaint']
        txt = [f"span {r.get('main_span', 0):.0f} p50 {r.get('main_p50', 0):.0f}", f"r(L,up) {r.get('main_r_up', 0):+.2f}",
               f"cavity {r.get('cavity_dL', 0):+.0f} crease {(r.get('crease_dL') or 0):+.0f}", f"flat chg {r['flat_change']:.2f}"]
        for j, t in enumerate(txt):
            d.text((x + 6, 460 + j * 14), t, fill=FG, font=F12)
    p = OUT / 'board-03-recipes.png'
    b.save(p); print(p)


if __name__ == '__main__':
    w = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if w in ('1', 'all'):
        board1()
    if w in ('2', 'all'):
        board2()
    if w in ('3', 'all'):
        board3()
