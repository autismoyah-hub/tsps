"""boards_v2.py: N5-v2 showdown board.  Every Fortis tile is a native classic-client capture pasted 1:1 (no resampling,
no nearest-neighbour upscaling); only the concept art (not a client picture) is reduced with LANCZOS to fit a tile.
UNTESTED: nothing on the board is accepted; owner verdict pending.
usage: python -I -B boards_v2.py -> render/research-npc-n5v2-ai3d-bosses/board-01-n5v2-showdown-fortis.png"""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps
HERE = Path(__file__).resolve().parent; B = HERE.parent; TF = HERE.parents[1]
R = TF / 'render' / HERE.name
F = lambda n: ImageFont.truetype(_AP.fix('<FONT_DIR>/segoeui.ttf'), n)
FB = lambda n: ImageFont.truetype(_AP.fix('<FONT_DIR>/segoeuib.ttf'), n)
BG = '#17191b'
CS = json.loads((HERE / 'data/concept-summary.json').read_text())
V1 = B / 'research-npc-n5-ai3d-to-osrs/out'


def metrics(boss, key):
    if key.endswith('-PB'):
        p = V1 / f'{boss}-PB.metrics.json'
    elif key.endswith('-v1'):
        p = V1 / f'{boss}-M4.metrics.json'
    else:
        p = HERE / 'out' / f'{boss}-v2.metrics.json'
    return json.loads(p.read_text(), parse_constant=lambda v: None)


def concept_tile(path, crop=None):
    im = Image.open(path).convert('RGB')
    if crop: im = im.crop(crop)
    t = Image.new('RGB', (600, 600), '#282a2b'); im = ImageOps.contain(im, (600, 600), Image.Resampling.LANCZOS)
    t.paste(im, ((600 - im.width) // 2, (600 - im.height) // 2)); return t


def mline(boss, key):
    a = metrics(boss, key)['audit']; t = a['native_topology']; c = a['cleancheck']; n4 = a['n4'] or {}
    return (f"{t['tris']:,} tris · cleancheck {a['cleancheck_inside']}/7 · splotch {100*c['splotch']:.1f}% · slivers {100*t['sliver_share']:.0f}%",
            f"open {t['open_edges']} · non-manifold {t['nonmanifold_edges']} · shells {t['shells']} · up-corr {n4.get('wm_corr_up', 0):.2f}")


def board():
    W, gap, left = 600, 14, 24
    cols = ['Approved concept', 'Pure-Blender (Stage 3/4 rest mesh)', 'AI-3D N5-v1 (M4)', 'AI-3D N5-v2 (N7 + head budget + N4 paint)',
            'Real Jagex boss', 'Second reference']
    spec = [('ignithrax', 'ign', 'Ignithrax  ·  pitch B', B / 'w3-boss-ignithrax', 'Vorkath', 'Vorkath (8061)', 'Yama', 'Yama (14176)',
             [('front', 'Front three-quarter · 550 px', 'pitch-front.png', None),
              ('rear', 'Rear three-quarter · 550 px  (concept: its side view; the concept has no rear)', 'pitch-side.png', None),
              ('head', 'Head / open jaw · 600 px native close-up', 'pitch-front.png', (340, 200, 688, 548)),
              ('1x', 'Fortis gameplay · 1x', None, None)]),
            ('charybdon', 'cha', 'Charybdon  ·  pitch C', B / 'w3-boss-charybdon-v3', 'Tekton', 'Tekton (7541)', 'Kragox', 'Kragox [Strong]',
             [('front', 'Front three-quarter · 550 px', 'pitch-front.png', None),
              ('rear', 'Rear three-quarter · 550 px', 'pitch-rear.png', None),
              ('head', 'Skull / rib-furnace · 600 px native close-up', 'pitch-front.png', (120, 90, 480, 450)),
              ('1x', 'Fortis gameplay · 1x', None, None)])]
    rowh = W + 40
    H = 200 + 2 * (110 + 4 * rowh) + 30
    img = Image.new('RGB', (left * 2 + 6 * W + 5 * gap, H), BG); d = ImageDraw.Draw(img)
    d.text((left, 14), 'N5-v2  ·  N7 zero-fusion TRELLIS.2 masters -> head-budgeted seam-locked QEM -> concept-role N4 paint  ·  native Fortis showdown',
           font=FB(42), fill='#f1ede0')
    d.text((left, 78), 'Native classic-client captures pasted 1:1 with identical cameras per row (pure-Blender conventions; AI head close-ups re-aimed at each mesh\'s own head). '
           'Concept art is reduced to fit; nothing else is resampled.', font=F(21), fill='#c9c1ad')
    d.text((left, 108), 'Owner judgment of these renders is the only acceptance. Every N5-v2 rule is UNTESTED. Pure-Blender = the locked Stage 3 rest mesh that Stage 4 rigs unchanged.',
           font=F(21), fill='#e8a77a')
    for j, c in enumerate(cols):
        d.text((left + j * (W + gap), 150), c, font=FB(23), fill='#f7c997' if j == 3 else 'white')
    y = 190
    for boss, short, title, cdir, real, rname, real2, r2name, rows in spec:
        d.text((left, y), title, font=FB(34), fill='#e8c37a')
        for j, key in ((1, f'{short}-PB'), (2, f'{short}-v1'), (3, f'{short}-v2')):
            s1, s2 = mline(boss, key); x = left + j * (W + gap)
            d.text((x, y + 48), s1, font=F(17), fill='#d8d2c4'); d.text((x, y + 70), s2, font=F(17), fill='#d8d2c4')
        y += 110
        for view, vname, cfile, crop in rows:
            d.text((left, y), vname, font=FB(20), fill='#ded4bd')
            for j in range(6):
                x = left + j * (W + gap)
                if j == 0:
                    if cfile is None:
                        t = Image.new('RGB', (600, 600), '#282a2b'); ImageDraw.Draw(t).text((30, 280), 'Concept has no gameplay scale', font=F(24), fill='#c2bbae')
                    else:
                        t = concept_tile(cdir / cfile, crop)
                else:
                    key = [None, f'{short}-PB', f'{short}-v1', f'{short}-v2', real, real2][j]
                    t = Image.open(R / f'{boss}--{key}-{view}.png').convert('RGB')
                img.paste(t, (x + (600 - t.width) // 2, y + 28))
                if j >= 4 and view == 'front':
                    d.text((x + 8, y + 32), [rname, r2name][j - 4], font=FB(18), fill='white')
                if j in (1, 2, 3) and view in ('front', 'rear'):
                    cv = view if not (boss == 'ignithrax' and view == 'rear') else 'side'
                    k = f"{[None, f'{short}-PB', f'{short}-v1', f'{short}-v2'][j]}-{cv}"
                    cc = CS.get(k)
                    if cc:
                        d.rectangle((x, y + 28 + 572, x + 600, y + 28 + 600), fill='#000000')
                        d.text((x + 8, y + 28 + 574), f'concept {cv}: IoU {cc["iou"]:.3f} · EMD {cc["emd"]:.1f}' + ('  (side camera)' if cv == 'side' else ''),
                               font=F(18), fill='#f0e6c8')
            y += rowh
        y += 10
    out = R / 'board-01-n5v2-showdown-fortis.png'; img.save(out, optimize=True); return img.size


if __name__ == '__main__':
    print(board())
