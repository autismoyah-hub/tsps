"""rig_audit.py: what a Stage 4 rig would need separated.  Colours every closed shell of the repaired master (one skin
= one colour), lists each shell's extent, and draws close-ups of the joints a rig must split (diagnostic raster of the
master, not the client).  UNTESTED.   -> data/rig-audit.json, render/.../rig-audit-<boss>.png"""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import sys, json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import n5lib as N, clean_vox as CV   # noqa: E402
R = HERE.parents[1] / 'render' / HERE.name
PAL = np.array([[.55, .55, .58], [.9, .3, .3], [.3, .8, .3], [.3, .5, .95], [.95, .8, .2], [.8, .3, .9], [.2, .85, .85], [1, .55, .2]])
VIEWS = {'valkyrion': [('front', -20, 10, None), ('glaive hand', -35, 10, ('box', (-180, -60, 150, -60, 120, 330))),
                       ('helm', -25, 8, ('box', (-80, -110, 360, 100, 120, 482))), ('shield arm', 60, 10, ('box', (60, -100, 150, 180, 110, 340)))],
         'ignithrax': [('front', -35, 15, None), ('jaw', -70, 5, ('box', (-120, -495, 150, 120, -250, 420))),
                       ('fore claws', -40, 10, ('box', (-200, -400, 0, 200, -50, 160))), ('wing root', 30, 30, ('box', (-250, -250, 250, 250, 200, 600)))],
         'charybdon': [('front', -20, 10, None), ('face', -10, 5, ('box', (-120, -160, 240, 120, 60, 435))),
                       ('small arms', -30, 5, ('box', (-160, -160, 60, 160, 40, 300))), ('rear', 160, 15, None)]}


def crop(V, F, b):
    x0, y0, z0, x1, y1, z1 = b
    c = V[F].mean(1); m = (c[:, 0] > x0) & (c[:, 0] < x1) & (c[:, 1] > y0) & (c[:, 1] < y1) & (c[:, 2] > z0) & (c[:, 2] < z1)
    return F[m]


def run(boss):
    p = np.load(N.WORK / boss / 'prep.npz'); V, F, alb = p['V'], p['F'], p['alb']
    lab = CV.shells(F, len(V)); ids, cnt = np.unique(lab, return_counts=True); order = ids[np.argsort(-cnt)]
    rank = {s: i for i, s in enumerate(order)}; sc = PAL[[min(rank[s], 7) for s in lab]]
    shells = []
    for s in order:
        m = lab == s; P = V[np.unique(F[m])]
        shells.append(dict(faces=int(m.sum()), lo=P.min(0).round().tolist(), hi=P.max(0).round().tolist()))
    tiles = []
    for name, yaw, pitch, sel in VIEWS[boss]:
        Fs = F if sel is None else crop(V, F, sel[1]); idx = np.isin(np.arange(len(F)), np.nonzero(np.isin(F.view([('', F.dtype)] * 3), Fs.view([('', F.dtype)] * 3)))[0]) if sel else slice(None)
        if sel is not None:
            keep = np.zeros(len(F), bool); c = V[F].mean(1); x0, y0, z0, x1, y1, z1 = sel[1]
            keep = (c[:, 0] > x0) & (c[:, 0] < x1) & (c[:, 1] > y0) & (c[:, 1] < y1) & (c[:, 2] > z0) & (c[:, 2] < z1)
        else:
            keep = np.ones(len(F), bool)
        a = N.raster(V, F[keep], np.clip(alb[keep] * 2.2, 0, 1), yaw, pitch, 480)
        b = N.raster(V, F[keep], sc[keep], yaw, pitch, 480)
        tiles.append((name, a, b))
    img = Image.new('RGB', (len(tiles) * 490 + 10, 1040), '#17191b'); d = ImageDraw.Draw(img)
    f = ImageFont.truetype(_AP.fix('<FONT_DIR>/segoeuib.ttf'), 22)
    for i, (name, a, b) in enumerate(tiles):
        img.paste(a, (10 + i * 490, 40)); img.paste(b, (10 + i * 490, 550)); d.text((10 + i * 490, 8), f'{boss}: {name}  (top: TRELLIS albedo x2.2, bottom: one colour per closed shell)', font=ImageFont.truetype(_AP.fix('<FONT_DIR>/segoeui.ttf'), 15), fill='white')
    img.save(R / f'rig-audit-{boss}.png')
    return dict(shells=len(shells), largest_share=shells[0]['faces'] / len(F), shell_list=shells[:12])


if __name__ == '__main__':
    out = {b: run(b) for b in ('valkyrion', 'ignithrax', 'charybdon')}
    (HERE / 'data/rig-audit.json').write_text(json.dumps(out, indent=1))
    for b, v in out.items():
        print(b, v['shells'], round(v['largest_share'], 3), [(s['faces'], s['lo'], s['hi']) for s in v['shell_list'][1:8]])
