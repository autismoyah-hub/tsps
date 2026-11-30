"""boards.py: N5 boards.  Every Fortis tile is pasted from its native client capture at exactly 1:1 (no resampling);
only the concept art (not a client picture) is reduced with LANCZOS to fit, and the wireframe tiles are a labelled
diagnostic raster of the shipped native mesh (n5lib.raster), not the client.   UNTESTED.
usage: python -I -B boards.py  -> render/research-npc-n5-ai3d-to-osrs/board-01..02 + metrics.json beside this file"""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import sys, json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE)); B = HERE.parent
import n5lib as N   # noqa: E402
TF = HERE.parents[1]; R = TF / 'render' / HERE.name
sys.path.insert(0, str(TF / 'tools'))
import osrscache as OC   # noqa: E402
F = lambda n: ImageFont.truetype(_AP.fix('<FONT_DIR>/segoeui.ttf'), n)
FB = lambda n: ImageFont.truetype(_AP.fix('<FONT_DIR>/segoeuib.ttf'), n)
BG = '#17191b'
CS = json.loads((HERE / 'data/concept-summary.json').read_text())


def metrics(boss, m):
    return json.loads((HERE / 'out' / f'{boss}-{m}.metrics.json').read_text(), parse_constant=lambda v: None)


def wire(boss, m, size=600):
    raw = (HERE / 'out' / f'{boss}-{m}.bin').read_bytes(); d = OC.decode_model(raw)
    V = np.array(d['vertices'], float); Fc = np.array(d['faces'])
    V = np.stack([V[:, 0], V[:, 2], -V[:, 1]], 1)          # cache (x, -up, z) -> (x, depth, up)
    rgb = N.osrs_to_rgb(d['colors'])
    return N.raster(V, Fc, rgb, yaw=-35, pitch=15, size=size, wire=(12, 12, 12), bg=(40, 42, 44))


def tile(path):
    im = Image.open(path).convert('RGB'); return im


def concept_tile(path, crop=None):
    im = Image.open(path).convert('RGB')
    if crop: im = im.crop(crop)
    t = Image.new('RGB', (600, 600), '#282a2b'); im = ImageOps.contain(im, (600, 600), Image.Resampling.LANCZOS)
    t.paste(im, ((600 - im.width) // 2, (600 - im.height) // 2)); return t


def line(a, boss, m, view):
    t = a['audit']['native_topology']; c = a['audit']['cleancheck']
    cc = CS.get(f"{ {'valkyrion': 'valk', 'ignithrax': 'ign', 'charybdon': 'cha'}[boss]}-{m}-{view}")
    s1 = f"{t['tris']:,} tris  ·  cleancheck {a['audit']['cleancheck_inside']}/7  ·  splotch {100*c['splotch']:.1f}%"
    s2 = f"open {t['open_edges']}  ·  non-manifold {t['nonmanifold_edges']}  ·  shells {t['shells']}  ·  slivers {100*t['sliver_share']:.0f}%"
    s3 = f"concept {view}: IoU {cc['iou']:.3f}  ·  EMD {cc['emd']:.1f}" if cc else ''
    return s1, s2, s3


def board1():
    cols = ['PB', 'M1', 'M2', 'M3Q', 'M3R', 'M4']
    names = {'PB': 'Pure-Blender best (reference)', 'M1': 'M1  Naive collapse + raw texture', 'M2': 'M2  Seam-locked QEM + N4 palette',
             'M3Q': 'M3a  QuadriFlow + N4 palette', 'M3R': 'M3b  Region-weighted seam QEM', 'M4': 'M4  Winner pipeline (= M3b settings)'}
    W, gap, left = 600, 14, 24
    bosses = [('valkyrion', 'valk', 'Valkyrion  (Pitch A)'), ('ignithrax', 'ign', 'Ignithrax  (Pitch B)')]
    rows = [('front', 'Front three-quarter  ·  native Fortis, 550 px'), ('head', 'Head / visor / skull close-up  ·  native Fortis'),
            ('wire', 'Wireframe of the shipped native mesh  ·  diagnostic raster, NOT the client')]
    block = 120 + 3 * (W + 44) + 20
    img = Image.new('RGB', (left * 2 + 6 * W + 5 * gap, 150 + 2 * block), BG); d = ImageDraw.Draw(img)
    d.text((left, 14), 'N5  ·  TRELLIS.2 master sculpt -> OSRS native model  ·  conversion ablation', font=FB(44), fill='#f1ede0')
    d.text((left, 80), 'Every Fortis tile is a native classic-client capture pasted 1:1. Metrics: N5 audit code on the native .bin; concept IoU/EMD from keyed Fortis frames (same cameras for all columns). Nothing here is accepted: owner verdict pending.',
           font=F(21), fill='#c9c1ad')
    y0 = 150
    for boss, short, title in bosses:
        d.text((left, y0), title, font=FB(34), fill='#e8c37a')
        view2 = 'rear' if boss == 'valkyrion' else 'side'
        for j, m in enumerate(cols):
            x = left + j * (W + gap); a = metrics(boss, m)
            d.text((x, y0 + 42), names[m], font=FB(22), fill='#f7c997' if m == 'M4' else 'white')
            s1, s2, s3 = line(a, boss, m, 'front')
            d.text((x, y0 + 70), s1, font=F(17), fill='#d8d2c4'); d.text((x, y0 + 90), s2, font=F(17), fill='#d8d2c4')
            d.text((x, y0 + 110 - 20 + 40), '', font=F(2))
        y = y0 + 120
        for rv, rname in rows:
            d.text((left, y), rname, font=FB(22), fill='#ded4bd'); y += 32
            for j, m in enumerate(cols):
                x = left + j * (W + gap)
                key = f'{short}-{m}'
                t = wire(boss, m) if rv == 'wire' else tile(R / f'{boss}--{key}-{rv}.png')
                img.paste(t, (x, y))
                if rv == 'front':
                    _, _, s3 = line(metrics(boss, m), boss, m, 'front')
                    d.rectangle((x, y + 600 - 28, x + 600, y + 600), fill='#000000'); d.text((x + 8, y + 600 - 26), s3, font=F(18), fill='#f0e6c8')
            y += W + 12
        y0 += block
    img.save(R / 'board-01-n5-method-ablation.png'); return img.size


def board2():
    W, gap, left = 600, 14, 24
    cols = ['Approved concept', 'Pure-Blender best', 'AI-3D -> OSRS winner (M4)', 'Real Jagex boss', 'Second reference']
    C = {'valkyrion': B / 'w3-boss-valkyrion-v2', 'ignithrax': B / 'w3-boss-ignithrax', 'charybdon': B / 'w3-boss-charybdon-v3'}
    spec = [('ignithrax', 'ign', 'Ignithrax  ·  Paint v3-N  vs  Ignithrax-AI', 'Vorkath', 'Vorkath (8061)', 'Yama', 'Yama (14176)',
             [('front', 'Front three-quarter  ·  550 px'), ('head', 'Head  ·  600 px native close-up'), ('1x', 'Fortis gameplay  ·  1×')]),
            ('valkyrion', 'valk', 'Valkyrion  ·  Paint v1-G  vs  Valkyrion-AI', 'Sol', 'Sol Heredit (12821)', 'Yama', 'Yama (14176)',
             [('front', 'Front three-quarter  ·  550 px'), ('rear', 'Rear three-quarter  ·  550 px'), ('1x', 'Fortis gameplay  ·  1×')]),
            ('charybdon', 'cha', 'Charybdon  ·  Paint v2  vs  Charybdon-AI', 'Tekton', 'Tekton (7541)', 'Kragox', 'Kragox [Strong]',
             [('front', 'Front three-quarter  ·  550 px'), ('rear', 'Rear three-quarter  ·  550 px'), ('1x', 'Fortis gameplay  ·  1×')])]
    rowh = W + 40
    H = 160 + 3 * (60 + 3 * rowh) + 20
    img = Image.new('RGB', (left * 2 + 5 * W + 4 * gap, H), BG); d = ImageDraw.Draw(img)
    d.text((left, 14), 'N5  ·  Pure-Blender  vs  AI-3D (TRELLIS.2 -> local Blender/QEM -> rev-239 native)  on Fortis sand', font=FB(44), fill='#f1ede0')
    d.text((left, 80), 'Native classic-client captures pasted 1:1, identical cameras per row (the pure-Blender build\'s own conventions). Concept art is reduced to fit; nothing else is resampled.',
           font=F(21), fill='#c9c1ad')
    d.text((left, 110), 'Owner judgment of these renders is the only acceptance. Every N5 rule is UNTESTED.', font=F(21), fill='#e8a77a')
    for j, c in enumerate(cols):
        d.text((left + j * (W + gap), 134), c, font=FB(24), fill='#f7c997' if j == 2 else 'white')
    y = 170
    for boss, short, title, real, rname, real2, r2name, rows in spec:
        d.text((left, y), title, font=FB(32), fill='#e8c37a')
        pb, ai = metrics(boss, 'PB'), metrics(boss, 'M4')
        msg = []
        for lab, a, m in (('Pure-Blender', pb, 'PB'), ('AI M4', ai, 'M4')):
            t = a['audit']['native_topology']
            msg.append(f"{lab}: {t['tris']:,} tris, cleancheck {a['audit']['cleancheck_inside']}/7, splotch {100*a['audit']['cleancheck']['splotch']:.1f}%, shells {t['shells']}")
        d.text((left + 760, y + 10), '     |     '.join(msg), font=F(19), fill='#d8d2c4')
        y += 56
        for view, vname in rows:
            d.text((left, y), vname, font=FB(20), fill='#ded4bd')
            for j in range(5):
                x = left + j * (W + gap)
                if j == 0:
                    if view == '1x':
                        t = Image.new('RGB', (600, 600), '#282a2b'); ImageDraw.Draw(t).text((30, 280), 'Concept has no gameplay scale', font=F(24), fill='#c2bbae')
                    elif view == 'head':
                        t = concept_tile(C[boss] / 'pitch-front.png', crop=(340, 200, 688, 548))
                    elif view == 'side':
                        t = concept_tile(C[boss] / 'pitch-side.png')
                    else:
                        t = concept_tile(C[boss] / f'pitch-{view}.png')
                    lab = ''
                else:
                    key = [None, f'{short}-PB', f'{short}-M4', real, real2][j]
                    t = tile(R / f'{boss}--{key}-{view}.png'); lab = [None, 'Pure-Blender', 'AI M4', rname, r2name][j]
                img.paste(t, (x + (600 - t.width) // 2, y + 28))
                if view != '1x' and j in (1, 2):
                    cv = 'front' if view in ('front', 'head') else view
                    cc = CS.get(f'{short}-{"PB" if j == 1 else "M4"}-{"side" if (boss == "ignithrax" and view != "front" and view != "head") else cv}')
                    if cc and view != 'head':
                        d.rectangle((x, y + 28 + 572, x + 600, y + 28 + 600), fill='#000000')
                        d.text((x + 8, y + 28 + 574), f'concept {cv}: IoU {cc["iou"]:.3f} · EMD {cc["emd"]:.1f}', font=F(18), fill='#f0e6c8')
                if j >= 3 and view == 'front':
                    d.text((x + 8, y + 32), lab, font=FB(18), fill='white')
            y += rowh
    img.save(R / 'board-02-n5-pure-blender-vs-ai3d-fortis.png'); return img.size


if __name__ == '__main__':
    print(board1()); print(board2())
