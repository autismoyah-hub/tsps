"""boards.py: the three R3 boards (private: cache-derived pictures -> render/research-r3-armour-anatomy/).

usage: P -I -B boards.py [1] [2] [3]
  1 board-01-helm-layers.png               real endgame helms vs Meridian v5 (accepted) / Eclipse Warhelm (Rework) / Umbral C
  2 board-02-quiver-and-body-layers.png    back-slot gear vs Quiver v4, endgame platebody / platelegs anatomy
  3 board-03-layered-helm-proof.png        Warhelm | Layered Research Proof v2 (UNTESTED) | Torva | Justiciar
Client pictures: research-jagex-craft craft_pose.exe / live_ground.exe through equip_board (read-only import).
Dissection pictures: Blender 5.2 (bl_render.py).  Sections & depth maps: anatomy.py (numpy + PIL).
"""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import sys, json, math, pathlib, subprocess, tempfile
import numpy as np
from PIL import Image, ImageDraw

H = pathlib.Path(__file__).resolve().parent
ROOT = pathlib.Path(_AP.fix('<ROOT>'))
sys.path[:0] = [str(H), str(ROOT / 'studies/research-jagex-craft')]
import anatomy as A
import equip_board as E

OUT = ROOT / 'render/research-r3-armour-anatomy'
OUT.mkdir(parents=True, exist_ok=True)
WORK = H / 'work'
BL = _AP.fix(r'<BLENDER>')
BG, FG, DIM, ACC, RED, GRN, YEL = (22, 21, 20), (236, 232, 222), (165, 160, 150), (240, 200, 120), (235, 95, 80), (120, 210, 130), (235, 215, 120)
DATA = json.loads((H / 'data/anatomy.json').read_text())
SIL = json.loads((H / 'data/silhouette.json').read_text())
PARTS = json.loads((H / 'data/parts.json').read_text())
K = A.kits()

BB = ROOT / 'builds'
OURS = {
    'v5': (BB / 'meridian-helm-v5-astra/meridian-helm-v5-astra-labelled.bin').as_posix(),
    'warhelm': (ROOT / 'render/equip-eclipse-warhelm-final/male-worn.bin').as_posix(),
    'umbralC': (BB / 'umbral-helm-c/umbral-helm-c-labelled.bin').as_posix(),
    'proof': (H / 'proof/proof-worn.bin').as_posix(),
    'quiver4': (BB / 'hd-original-meridian-quiver-v4/male-worn-labelled.bin').as_posix(),
    'v5body': (BB / 'meridian-cuirass-v5/meridian-cuirass-v5-labelled.bin').as_posix(),
    'v5legs': (BB / 'meridian-legs-v5/meridian-legs-v5-labelled.bin').as_posix(),
}
SLOT = {'helm': '@head+hair+jaw', 'back': '@cape', 'body': '@body+arms', 'legs': '@legs'}
IDS = {'torva': 26382, 'oathplate': 30750, 'justiciar': 22326, 'inquisitor': 24419, 'masori': 27235, 'faceguard': 24271,
       'serpentine': 12931, 'dizana': 28951, 'ava': 22109, 'infernal': 21295, 'masoriasm': 27374, 'torva_body': 26384,
       'torva_legs': 26386, 'just_body': 22327, 'just_legs': 22328, 'oath_body': 30753, 'oath_legs': 30756}
NAMES = {'torva': 'Torva full helm 26382', 'oathplate': 'Oathplate helm 30750', 'justiciar': 'Justiciar faceguard 22326',
         'inquisitor': "Inquisitor's great helm 24419", 'masori': 'Masori mask (f) 27235', 'faceguard': 'Neitiznot faceguard 24271',
         'serpentine': 'Serpentine helm 12931', 'v5': 'Meridian helm v5 (ours, Strong)', 'warhelm': 'Eclipse Warhelm (ours, Rework)',
         'umbralC': 'Umbral C (ours, failed)', 'proof': 'Layered Research Proof v2 (UNTESTED)',
         'dizana': "Dizana's quiver 28951", 'ava': "Ava's assembler 22109", 'infernal': 'Infernal cape 21295',
         'masoriasm': 'Masori assembler 27374', 'quiver4': 'Meridian Astral Quiver v4 (ours, Usable)',
         'torva_body': 'Torva platebody 26384', 'torva_legs': 'Torva platelegs 26386', 'just_body': 'Justiciar chestguard 22327',
         'just_legs': 'Justiciar legguards 22328', 'oath_body': 'Oathplate chest 30753', 'oath_legs': 'Oathplate legs 30756',
         'v5body': 'Meridian cuirass v5 (ours, Strong)', 'v5legs': 'Meridian legs v5 (ours, Strong)'}
OURS_KEYS = {'v5', 'warhelm', 'umbralC', 'proof', 'quiver4', 'v5body', 'v5legs'}


def entry(key, kind):
    if key in OURS:
        return f"model:{OURS[key]}{SLOT[kind]}"
    return f"item:{IDS[key]}"


def F(n, bold=False):
    return E.font(n, bold)


def text(im, xy, s, size=14, fill=FG, bold=False):
    ImageDraw.Draw(im).text(xy, s, font=F(size, bold), fill=fill)


def blender(jobs):
    """run one Blender batch; return images in job order."""
    with tempfile.TemporaryDirectory(dir=WORK) as t:
        t = pathlib.Path(t)
        for i, j in enumerate(jobs):
            j['out'] = (t / f'{i:03d}.png').as_posix()
        (t / 'jobs.json').write_text(json.dumps(jobs))
        r = subprocess.run([BL, '-b', '--factory-startup', '--python-exit-code', '1', '-P', str(H / 'bl_render.py'), '--',
                            str(t / 'jobs.json')], capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(r.stdout[-3000:] + r.stderr[-3000:])
        ims = []
        for j in jobs:
            im = Image.open(j['out']).convert('RGB'); im.load(); ims.append(im)
    return ims


def client(entries, yaw, focal, cell, aim):
    with tempfile.TemporaryDirectory(dir=WORK) as t:
        return E.pose(entries, yaw, focal, cell, aim, pathlib.Path(t))


def ground(specs, focal=700):
    with tempfile.TemporaryDirectory(dir=WORK) as t:
        im, _ = E.ground(specs, pathlib.Path(t), focal)
    return im


def gspec(key):
    if key == 'proof':
        p = H / 'proof/proof-ground.bin'
    elif key == 'warhelm':
        p = ROOT / 'render/equip-eclipse-warhelm-final/ground.bin'
    else:
        return f'item:{IDS[key]}'
    d = WORK / f'{key}.def'
    d.write_bytes(E.itemcodec.encode(dict(model=1000100)))
    return f'def:{d}+model:{p}'


# ----------------------------------------------------------------------------------------- 2-D dissection panels
def _frame(W, H_, scale, u0, v0, v1, top):
    im = Image.new('RGB', (W, H_), (28, 27, 25))
    d = ImageDraw.Draw(im)
    for g in range(-60, 260, 5):
        x = (g - u0) * scale
        if 0 <= x <= W:
            d.line([(x, 0), (x, H_)], fill=(40, 39, 36) if g % 10 else (52, 50, 46))
        y = (g - v0) * scale if top else (v1 - g) * scale
        if 0 <= y <= H_:
            d.line([(0, y), (W, y)], fill=(40, 39, 36) if g % 10 else (52, 50, 46))
    return im, d


def hsec_overlay(key, ys=(174, 182, 188), box=(-24, 24, -28, 20), scale=4.4, kit=True, cols=None):
    """top view (front UP): horizontal cuts, one colour per height; head kit at the middle height in brown."""
    cols = cols or [(90, 200, 230), (240, 240, 235), (240, 150, 70), (170, 120, 230), (120, 220, 120)]
    m = A.load(key)
    u0, u1, v0, v1 = box
    W, H_ = int((u1 - u0) * scale), int((v1 - v0) * scale)
    im, d = _frame(W, H_, scale, u0, v0, v1, True)
    P = lambda p: ((p[0] - u0) * scale, (p[2] - v0) * scale)
    if kit:
        for kn in ('hair', 'jaw'):
            kv, kf = K[kn]
            for p0, p1, _ in A.cut(kv, kf, 1, ys[len(ys) // 2]):
                d.line([P(p0), P(p1)], fill=(125, 95, 80), width=1)
    for y, c in zip(ys, cols):
        for p0, p1, fi in A.cut(m['V'], m['F'], 1, y):
            cc = (200, 60, 220) if m['l'][fi] <= 14 else c
            d.line([P(p0), P(p1)], fill=cc, width=2)
    return im


def sag_overlay(key, box=(-30, 18, 158, 214), scale=4.4, xs=(0.0, 5.0)):
    """side view (front LEFT): sagittal cut x=0 in face colours (voids magenta), x=5 dim, bare head kit brown."""
    m = A.load(key)
    u0, u1, v0, v1 = box
    W, H_ = int((u1 - u0) * scale), int((v1 - v0) * scale)
    im, d = _frame(W, H_, scale, u0, v0, v1, False)
    P = lambda p: ((p[2] - u0) * scale, (v1 - p[1]) * scale)
    for kn in ('hair', 'jaw'):
        kv, kf = K[kn]
        for p0, p1, _ in A.cut(kv, kf, 0, 0.0):
            d.line([P(p0), P(p1)], fill=(125, 95, 80), width=1)
    for p0, p1, fi in A.cut(m['V'], m['F'], 0, xs[1]):
        d.line([P(p0), P(p1)], fill=(95, 110, 150), width=1)
    for p0, p1, fi in A.cut(m['V'], m['F'], 0, xs[0]):
        c = tuple(int(min(255, v * 255 * 1.5 + 30)) for v in m['rgb'][fi])
        if m['l'][fi] <= 14:
            c = (210, 60, 230)
        d.line([P(p0), P(p1)], fill=c, width=3)
    return im


def depth_panel(key, size=210):
    dep = np.load(WORK / f'depth-{key}.npy')
    idx = np.load(WORK / f'didx-{key}.npy')
    m = A.load(key)
    rgb = np.zeros(dep.shape + (3,), np.uint8)
    rgb[:] = (28, 27, 25)
    ok = idx >= 0
    z = np.clip((dep[ok] - (-27.0)) / (21.0), 0, 1)        # -27 (near) .. -6 (far)
    near = np.array([255, 214, 120]); far = np.array([30, 50, 120])
    rgb[ok] = (near * (1 - z)[:, None] + far * z[:, None]).astype(np.uint8)
    dark = np.zeros_like(ok); dark[ok] = m['l'][idx[ok]] <= 14
    from scipy import ndimage
    edge = dark & ~ndimage.binary_erosion(dark)
    rgb[edge] = (230, 60, 240)
    im = Image.fromarray(rgb).resize((size, int(size * dep.shape[0] / dep.shape[1])), Image.Resampling.NEAREST)
    return im


def stats_lines(key):
    r = DATA.get(key) or {}
    s = SIL.get(key, {})
    p = s.get('profile', {})
    out = [f"{r.get('faces', '?')} tris, {r.get('colour', {}).get('colours', '?')} colours, {r.get('components', '?')} welded part(s)"]
    if p:
        w170, w182, d194 = p.get('170', {}).get('w'), p.get('182', {}).get('w'), p.get('194', {}).get('d')
        out.append(f"jaw w170/w182 {w170 / w182:.2f}   crown d194/dmax {d194 / s['d_max']:.2f}")
    pl = r.get('plates', {})
    out.append(f"facets {pl.get('facets')}  mean {pl.get('mean_area')} u2  top-5 {pl.get('top5_share')}")
    fd = r.get('frontdepth', {})
    if fd:
        out.append(f"visor recess {fd['visor_recess']:+.1f}u  brow step {fd['brow_overhang_4u']:.1f}/{fd['brow_overhang_max']:.1f}u")
        out.append(f"black seen from front {fd['dark_px'] / 16:.0f} u2   relief p10-90 {fd['relief_p10_p90']:.1f}u")
    hr = r.get('horns', {})
    if hr.get('root'):
        out.append(f"above y197: root {hr['root']['wx']}x{hr['root']['wz']}u  rise {hr['rise']}u  tip {hr['top']}")
    th = r.get('thickness', {})
    out.append(f"wall<3u share {th.get('thin_lt3_share')}  hard folds>=60 {r.get('folds', {}).get('hard_ge60')}")
    return out


def grid_board(title, subtitle, rows, cols, cellw, cellh, label_w=200, stats_w=0, stats=None, gap=6, top=100, colnames_h=40):
    W = label_w + len(cols) * (cellw + gap) + stats_w + 20
    Hh = top + colnames_h + len(rows) * (cellh + gap) + 10
    im = Image.new('RGB', (W, Hh), BG)
    text(im, (16, 10), title, 26, FG, True)
    for i, s in enumerate(subtitle):
        text(im, (16, 44 + i * 17), s, 13, DIM)
    for j, c in enumerate(cols):
        x = label_w + j * (cellw + gap)
        for k, line in enumerate(c.split('\n')):
            text(im, (x + 2, top + k * 16), line, 13, ACC, True)
    if stats_w:
        text(im, (label_w + len(cols) * (cellw + gap) + 4, top), 'measured (descriptive, NOT bounds)', 13, ACC, True)
    return im, top + colnames_h


# ----------------------------------------------------------------------------------------- board 1
HELM_ROWS = ['torva', 'oathplate', 'justiciar', 'inquisitor', 'masori', 'v5', 'warhelm', 'umbralC']


def board1():
    cw, ch = 200, 200
    cols = ['client 3/4 close\n(craft_pose, actor)', 'Blender front\nflat planes + wire', 'Blender side (wearer L)\nflat planes + wire',
            'Blender rear 3/4\nflat planes + wire', 'sagittal cut x=0 (bright)\nx=5 (blue), head kit (brown)',
            'horizontal cuts y174 cyan\ny182 white  y188 orange', 'front depth map\nnear warm .. far blue',
            'near-planar plates\n(group colours, 1.5u apart)']
    title = 'R3 · Endgame helm structural teardown — layer by layer   (UNTESTED research; descriptions, not acceptance)'
    sub = ['Real revision-239 helms (top 5) vs our Meridian v5 (accepted "Strong"), Eclipse Warhelm (Sitting i "Rework", 51/51 armourcheck ok) and Umbral C (failed).',
           'Sections: magenta = black void faces (L<=14). Grid 5 u. Top view has the FRONT UP; side cut has the FRONT LEFT. Numbers: data/anatomy.json, data/silhouette.json.',
           'Read across a row: silhouette volume -> plate layering -> how the face design sits on (or in) the shell -> crest/horn roots.']
    im, y0 = grid_board(title, sub, HELM_ROWS, cols, cw, ch, label_w=190, stats_w=420)
    jobs = []
    for k in HELM_ROWS:
        aim = [0, 186, -4]
        jobs += [dict(key=k, view='front', mode='shade', wire=True, wire_thick=0.07, size=[cw, ch], scale=52, aim=aim),
                 dict(key=k, view='side', mode='shade', wire=True, wire_thick=0.07, size=[cw, ch], scale=52, aim=aim),
                 dict(key=k, view='r34', mode='shade', wire=True, wire_thick=0.07, size=[cw, ch], scale=52, aim=aim),
                 dict(key=k, view='q34', mode='explode', explode=1.5, explode_by='plates', explode_colour='group',
                      size=[cw, ch], scale=56, aim=aim, centre=[0, 184, -4])]
    bl = blender(jobs)
    cl = client([entry(k, 'helm') for k in HELM_ROWS], 192, 3000, (cw, ch), 187)
    for i, k in enumerate(HELM_ROWS):
        y = y0 + i * (ch + 6)
        text(im, (10, y + 6), NAMES[k].replace(' (', '\n('), 14, YEL if k in OURS_KEYS else FG, True)
        if k == 'warhelm':
            text(im, (10, y + 48), 'Sitting i: Rework / No\n"geometry and texturing\nneed a lot of work"', 12, RED)
        cells = [cl[i], bl[4 * i], bl[4 * i + 1], bl[4 * i + 2], sag_overlay(k).resize((cw, ch)),
                 hsec_overlay(k).resize((cw, ch)), depth_panel(k, cw), bl[4 * i + 3]]
        for j, c in enumerate(cells):
            im.paste(c.crop((0, 0, cw, ch)) if c.size != (cw, ch) else c, (190 + j * (cw + 6), y))
        sx = 190 + len(cells) * (cw + 6) + 4
        for n, line in enumerate(stats_lines(k)):
            text(im, (sx, y + 6 + n * 18), line, 13, FG if k not in OURS_KEYS else YEL)
    # ------------------------------------------------ section B: crest / horn engineering
    crest_keys = ['torva', 'faceguard', 'serpentine', 'masori', 'oathplate', 'justiciar', 'warhelm', 'umbralC']
    jobs = []
    for k in crest_keys:
        jobs.append(dict(key=k, view='q34', mode='shade', wire=True, wire_thick=0.06, size=[cw, ch], scale=30, aim=[6, 197, -4]))
        jobs.append(dict(key=k, view='front', mode='shade', wire=True, wire_thick=0.06, size=[cw, ch], scale=30, aim=[6, 197, -6]))
    bl2 = blender(jobs)
    yb = im.height
    ext = Image.new('RGB', (im.width, 2 * (ch + 6) + 160 + 400), BG)
    text(ext, (16, 8), 'B · Crest / horn / fin roots — close-ups (q3/4 and front, upper head, scale 30 u across)', 20, FG, True)
    text(ext, (16, 36), 'Slices of faces above y=197 on the wearer-left half: root = first slice (width x depth), facets = segments round the slice.', 13, DIM)
    for j, k in enumerate(crest_keys):
        x = 190 + j * (cw + 6)
        text(ext, (x, 58), NAMES[k].split(' (')[0][:26], 13, YEL if k in OURS_KEYS else ACC, True)
        ext.paste(bl2[2 * j], (x, 78))
        ext.paste(bl2[2 * j + 1], (x, 78 + ch + 6))
        hr = DATA[k]['horns']
        lines = ([f"root {hr['root']['wx']}x{hr['root']['wz']}u ({hr['root']['facets']} seg)",
                  f"mid  {hr['mid']['wx']}x{hr['mid']['wz']}u ({hr['mid']['facets']})", f"rise {hr['rise']}u to y{hr['top']}"]
                 if hr.get('root') else ['crest starts below y197'])
        for n, l in enumerate(lines):
            text(ext, (x, 78 + 2 * (ch + 6) + n * 16), l, 12, FG)
    text(ext, (10, 90), 'q3/4', 14, DIM); text(ext, (10, 90 + ch + 6), 'front', 14, DIM)
    # ------------------------------------------------ section C: complete item (chathead + icon), reused client renders
    yc = 78 + 2 * (ch + 6) + 70
    text(ext, (16, yc), 'C · Complete item — dialogue chathead & 36x32 icon (client renders from Stage 4, render/equip-eclipse-warhelm-final/, reused read-only)', 20, FG, True)
    ch_img = Image.open(ROOT / 'render/equip-eclipse-warhelm-final/chathead-comparison.png').convert('RGB')
    ic_img = Image.open(ROOT / 'render/equip-eclipse-warhelm-final/inventory-comparison.png').convert('RGB')
    ext.paste(ch_img.crop((0, 40, ch_img.width, 290)), (16, yc + 34))
    ext.paste(ic_img.crop((0, 40, ic_img.width, ic_img.height)), (16 + ch_img.width + 20, yc + 34))
    notes = ['Chathead: Torva/Justiciar show a CLOSED lower edge (collar/underside plate) and fill ~70 % of the frame height;',
             'the Warhelm chathead shows a detached gold sliver at its lower left, a light-grey shell (the 4x head reads lighter than worn)',
             'and horns that read as two thin spikes; its black T is ~1/4 of the face, Torva\'s T + dark frame are the face.',
             "Icon: Torva's icon is one dark mass with a light frame and a black T; Justiciar one pale mass with a gold star.",
             'The Warhelm icon reads as gold strips on a grey egg between two spikes - three ideas instead of one silhouette.']
    for n, l in enumerate(notes):
        text(ext, (16 + ch_img.width + 20, yc + 34 + ic_img.height - 30 + n * 17), l, 12, FG)
    full = Image.new('RGB', (im.width, im.height + ext.height), BG)
    full.paste(im, (0, 0)); full.paste(ext, (0, im.height))
    full.save(OUT / 'board-01-helm-layers.png')
    print('board 1', full.size)


# ----------------------------------------------------------------------------------------- board 2
BACK_ROWS = ['dizana', 'ava', 'infernal', 'masoriasm', 'quiver4']
BODY_ROWS = ['torva_body', 'just_body', 'oath_body', 'v5body', 'torva_legs', 'just_legs', 'oath_legs', 'v5legs']


def back_lines(k):
    r = DATA[k]
    comps = PARTS[k]['components']
    out = [f"{r['faces']} tris, {r['colour']['colours']} colours, {len(comps)} welded part(s)",
           f"facets {r['plates']['facets']}  mean {r['plates']['mean_area']} u2  top-5 {r['plates']['top5_share']}",
           f"soft folds<20 {r['folds']['soft_lt20']}  hard>=60 {r['folds']['hard_ge60']}"]
    small = [c for c in comps[1:] if c['faces'] <= 16]
    if small:
        out.append(f"{len(small)} small separate cards/plates (<=16 tris)")
    return out


def body_lines(k):
    r = DATA[k]
    comps = PARTS[k]['components']
    b = PARTS[k]['bands']
    out = [f"{r['faces']} tris, {r['colour']['colours']} colours, {len(comps)} welded parts"]
    out.append('parts: ' + ', '.join(f"{c['faces']}t y{c['lo'][1]:.0f}-{c['hi'][1]:.0f}" for c in comps[:5]))
    if 'body' in k:
        ws = {int(y): v['w'] for y, v in b.items()}
        sh = max(ws[y] for y in ws if 140 <= y <= 156)
        wa = min(ws[y] for y in ws if 118 <= y <= 128)   # above the 8-tri waist cap at y114-121
        out.append(f"shoulder w {sh:.0f}u (y140-156)  waist w {wa:.0f}u (y118-128)  ratio {wa / sh:.2f}")
    else:
        fz = {int(y): v['front_z'] for y, v in b.items() if v['front_z'] is not None}
        ws = {int(y): v['w'] for y, v in b.items()}
        knee = min(fz[y] for y in fz if 50 <= y <= 64)
        shin = max(fz[y] for y in fz if 30 <= y <= 46)
        hip = max(ws[y] for y in ws if 70 <= y <= 100)
        out.append(f"knee front ahead of shin front: up to {shin - knee:.1f}u   max thigh/tasset w {hip:.0f}u")
    out.append(f"facets {r['plates']['facets']}  mean {r['plates']['mean_area']} u2")
    return out


def board2():
    cw, ch = 200, 220
    cols = ['client rear 3/4 close', 'Blender rear 3/4\nflat planes + wire', 'Blender side\nflat planes + wire',
            'Blender back\nwire only', 'separate welded parts\n(exploded, group colours)', 'horizontal cuts, top view\n(front UP; key under cell)']
    title = 'R3 · Back-slot gear & full-set body/legs anatomy   (UNTESTED research; descriptions, not acceptance)'
    sub = ["[quoted words withheld]",
           'B: Torva / Justiciar / Oathplate body and legs vs our Meridian v5 set (accepted). Sections: bands every few units; magenta = black faces.',
           'Barrel numbers (PCA of the emblem panel faces): Dizana panel 41.9 x 17.9 x 4.7 u, framed by leather both sides; Quiver v4 panel 40.3 x 26.5 x 12.1 u, wraps the barrel.']
    rows = BACK_ROWS + BODY_ROWS
    im, y0 = grid_board(title, sub, rows, cols, cw, ch, label_w=190, stats_w=470)
    jobs = []
    for k in BACK_ROWS:
        aim = [4, 150, 18] if k != 'infernal' else [0, 100, 10]
        sc = 90 if k != 'infernal' else 170
        jobs += [dict(key=k, view='r34', mode='shade', wire=True, wire_thick=0.1, size=[cw, ch], scale=sc, aim=aim),
                 dict(key=k, view='side', mode='shade', wire=True, wire_thick=0.1, size=[cw, ch], scale=sc, aim=aim),
                 dict(key=k, view='back', mode='wire', wire_thick=0.12, size=[cw, ch], scale=sc, aim=aim),
                 dict(key=k, view='r34', mode='explode', explode=7, explode_colour='group', size=[cw, ch], scale=sc * 1.15,
                      aim=aim, centre=[aim[0], aim[1], aim[2] - 6])]
    for k in BODY_ROWS:
        aim = [0, 140, 0] if 'body' in k else [0, 66, 0]
        sc = 100 if 'body' in k else 118
        jobs += [dict(key=k, view='q34', mode='shade', wire=True, wire_thick=0.1, size=[cw, ch], scale=sc, aim=aim),
                 dict(key=k, view='side', mode='shade', wire=True, wire_thick=0.1, size=[cw, ch], scale=sc, aim=aim),
                 dict(key=k, view='back', mode='wire', wire_thick=0.12, size=[cw, ch], scale=sc, aim=aim),
                 dict(key=k, view='q34', mode='explode', explode=7, explode_colour='group', size=[cw, ch], scale=sc * 1.15,
                      aim=aim, centre=aim)]
    bl = blender(jobs)
    clb = client([entry(k, 'back') for k in BACK_ROWS], 1216, 1500, (cw, ch), 150)
    clbody = client([entry(k, 'body' if 'body' in k else 'legs') for k in BODY_ROWS[:4]], 192, 1100, (cw, ch), 140)
    cllegs = client([entry(k, 'legs') for k in BODY_ROWS[4:]], 192, 900, (cw, ch), 64)
    cl = clb + clbody + cllegs
    for i, k in enumerate(rows):
        y = y0 + i * (ch + 6)
        if i == len(BACK_ROWS):
            ImageDraw.Draw(im).line([(10, y - 4), (im.width - 10, y - 4)], fill=ACC, width=2)
        text(im, (10, y + 6), NAMES[k].replace(' (', '\n('), 14, YEL if k in OURS_KEYS else FG, True)
        if 'body' in k:
            sec = hsec_overlay(k, ys=(165, 150, 135, 122, 114), box=(-46, 46, -30, 30), scale=2.2, kit=False)
        elif 'legs' in k:
            sec = hsec_overlay(k, ys=(105, 85, 62, 45, 28), box=(-32, 32, -26, 26), scale=3.1, kit=False)
        else:
            sec = hsec_overlay(k, ys=(140, 150, 160), box=(-30, 36, -20, 46), scale=3.0, kit=False)
        cells = [cl[i], bl[4 * i], bl[4 * i + 1], bl[4 * i + 2], bl[4 * i + 3], sec]
        for j, c in enumerate(cells):
            if c.size != (cw, ch):
                c2 = Image.new('RGB', (cw, ch), (28, 27, 25)); c.thumbnail((cw, ch)); c2.paste(c, ((cw - c.width) // 2, (ch - c.height) // 2)); c = c2
            im.paste(c, (190 + j * (cw + 6), y))
        sx = 190 + len(cells) * (cw + 6) + 4
        lines = back_lines(k) if k in BACK_ROWS else body_lines(k)
        for n, line in enumerate(lines):
            text(im, (sx, y + 6 + n * 18), line, 13, FG if k not in OURS_KEYS else YEL)
        if k in BACK_ROWS:
            text(im, (190 + 5 * (cw + 6) + 2, y + ch - 16), 'y140 cyan 150 white 160 orange', 10, DIM)
        if 'body' in k:
            text(im, (190 + 5 * (cw + 6) + 2, y + ch - 16), 'y165 cyan 150 white 135 orange 122 violet 114 green', 10, DIM)
        if 'legs' in k:
            text(im, (190 + 5 * (cw + 6) + 2, y + ch - 16), 'y105 cyan 85 white 62 orange 45 violet 28 green', 10, DIM)
    im.save(OUT / 'board-02-quiver-and-body-layers.png')
    print('board 2', im.size)


# ----------------------------------------------------------------------------------------- board 3
def board3():
    keys = ['warhelm', 'proof', 'torva', 'justiciar']
    heads = ['Sitting i Eclipse Warhelm\n(owner: Rework / No)', 'LAYERED RESEARCH PROOF v3\nUNTESTED - not accepted',
             'Real Torva full helm 26382', 'Real Justiciar faceguard 22326']
    cw, ch = 300, 260
    W = 170 + 4 * (cw + 10) + 20
    rows_h = [ch, ch, 150, 300, ch, ch, ch, 260, 260]
    Hh = 130 + sum(h + 30 for h in rows_h) + 260
    im = Image.new('RGB', (W, Hh), BG)
    text(im, (16, 10), 'R3 · Board 03 — Layered helm structural proof   (UNTESTED RESEARCH PROOF — never an accepted asset)', 24, FG, True)
    text(im, (16, 44), 'Proof v3 built only from armour_kit.py: chamfered-box shell pulled INSIDE the hidden bare head, so the plates themselves form the outer surface (v2 stacked them on a', 13, DIM)
    text(im, (16, 61), 'full-size shell: fit.py failed 9/9 core stand-off lines, it read as a bin). Black T inlay, ONE light-steel frame of overlapping bars, 3 u gold brow chevron (frame 2 u: a 1 u step over the slot),', 13, DIM)
    text(im, (16, 78), 'cheek guards, flared gold collar lip, side-broad crest wedge, hexagon horns in gold boss plates. 522 tris (real 214-402), 11 colours, priority 6, 0 textures. fit.py: 3 of 9 core lines still FAIL.', 13, DIM)
    for j, h in enumerate(heads):
        for k2, l in enumerate(h.split('\n')):
            text(im, (170 + j * (cw + 10), 100 + k2 * 17), l, 14, (RED if j == 0 else YEL if j == 1 else ACC), True)
    y = 140
    ents = [entry(k, 'helm') for k in keys]
    # row: close-up hi-res 3x (focal x3 of the 1x close lens)
    close34 = client(ents, 192, 4032, (cw, ch), 188)   # 3 x the 1344 hi-res close lens: head window
    closeF = client(ents, 0, 4032, (cw, ch), 188)
    nat = client(ents, 192, 448, (100, 87), 186)                     # 1x: vanilla max zoom-in lens
    natF = client(ents, 0, 448, (100, 87), 186)
    rowsimgs = [('3x close-up\nfront 3/4\n(focal 4032 =\n3 x 1344 lens)', close34), ('3x close-up\nfront\n(focal 4032)', closeF)]
    for title, ims in rowsimgs:
        text(im, (12, y + 6), title, 14, FG, True)
        for j, c in enumerate(ims):
            im.paste(c, (170 + j * (cw + 10), y))
        y += ch + 30
    text(im, (12, y + 6), '1x native\n(focal 448 = max\nzoom-in), 3/4 +\nfront, + 3/4 head\nsame pixels 3x', 14, FG, True)
    for j in range(4):
        x = 170 + j * (cw + 10)
        im.paste(nat[j], (x, y)); im.paste(natF[j], (x + 100, y))
        im.paste(nat[j].crop((32, 18, 68, 66)).resize((90, 120), Image.Resampling.NEAREST), (x + 205, y))
    y += 150 + 30
    # Blender wire rows
    jobs = []
    for k in keys:
        jobs.append(dict(key=k, view='q34', mode='wire', wire_thick=0.07, size=[cw, 300], scale=52, aim=[0, 187, -4]))
    for k in keys:
        jobs.append(dict(key=k, view='front', mode='shade', wire=True, wire_thick=0.07, size=[cw, ch], scale=50, aim=[0, 187, -4]))
    for k in keys:
        jobs.append(dict(key=k, view='q34', mode='explode', explode=2.5, explode_by='plates', explode_colour='group', size=[cw, ch], scale=54, aim=[0, 187, -4], centre=[0, 184, -4]))
    bl = blender(jobs)
    text(im, (12, y + 6), 'wireframe\n(Blender, q3/4)', 14, FG, True)
    for j in range(4):
        im.paste(bl[j], (170 + j * (cw + 10), y))
    y += 300 + 30
    text(im, (12, y + 6), 'flat planes\n+ wire, front', 14, FG, True)
    for j in range(4):
        im.paste(bl[4 + j], (170 + j * (cw + 10), y))
    y += ch + 30
    text(im, (12, y + 6), 'near-planar\nplates (layers)', 14, FG, True)
    for j in range(4):
        im.paste(bl[8 + j], (170 + j * (cw + 10), y))
    y += ch + 30
    text(im, (12, y + 6), 'sagittal cut\nx=0 / x=5\n+ cuts y174/\n182/188', 14, FG, True)
    for j, k in enumerate(keys):
        x = 170 + j * (cw + 10)
        im.paste(sag_overlay(k).resize((150, 176)), (x, y))
        im.paste(hsec_overlay(k).resize((150, 150)), (x + 150, y))
    y += ch + 30
    text(im, (12, y + 6), 'ground drop\n(live_ground,\nfocal 700)', 14, FG, True)
    g1 = ground([gspec('warhelm'), gspec('proof'), gspec('torva')], 700)
    g2 = ground([gspec('torva'), gspec('proof'), gspec('justiciar')], 700)
    g1 = g1.resize((g1.width, g1.height)); g2 = g2.resize((g2.width, g2.height))
    im.paste(g1, (170, y))
    text(im, (170, y - 18), 'Warhelm | Proof v3 | Torva', 12, DIM)
    y += g1.height + 28
    im.paste(g2, (170, y))
    text(im, (170, y - 18), 'Torva | Proof v3 | Justiciar', 12, DIM)
    y += g2.height + 30
    # verdict text (filled from the visual inspection written into REPORT.md)
    notes = json.loads((H / 'data/board3-notes.json').read_text()) if (H / 'data/board3-notes.json').exists() else {}
    text(im, (16, y), 'Visual inspection (author, not the owner):', 16, ACC, True)
    for n, l in enumerate(notes.get('better', [])):
        text(im, (16, y + 24 + n * 17), '+ ' + l, 13, GRN)
    off = y + 24 + len(notes.get('better', [])) * 17 + 6
    for n, l in enumerate(notes.get('worse', [])):
        text(im, (16, off + n * 17), '- ' + l, 13, RED)
    im = im.crop((0, 0, W, off + len(notes.get('worse', [])) * 17 + 20))
    im.save(OUT / 'board-03-layered-helm-proof.png')
    print('board 3', im.size)


if __name__ == '__main__':
    which = sys.argv[1:] or ['1', '2', '3']
    if '1' in which:
        board1()
    if '2' in which:
        board2()
    if '3' in which:
        board3()
