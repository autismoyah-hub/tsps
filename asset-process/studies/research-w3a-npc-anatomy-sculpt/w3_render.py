"""w3_render.py: client renders (asset_npc draw: the game's own software painter, stand frame 0) of every subject:
  work/img/<key>-hero.png   high resolution by camera zoom (object 480 px native on a 560 canvas), yaw 1850 pitch 110
  work/img/<key>-side.png   yaw 1536 (profile), pitch 64
  work/img/<key>-1x.png     approx. played 1x (0.26 px per unit of height, R2 convention), native pixels, no resampling
-> data/cams.json"""
import sys, json
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import w3lib as W
import numpy as np
out = HERE / 'work/img'; out.mkdir(parents=True, exist_ok=True)
cams = json.loads((HERE / 'data/cams.json').read_text()) if (HERE / 'data/cams.json').exists() else {}
keys = sys.argv[1:] or (W.REAL_KEYS + W.OURS_KEYS)
for k in keys:
    c = {}
    for tag, yaw, pitch in (('hero', 1850, 110), ('side', 1536, 64)):
        im, z = W.draw_fit(k, yaw, pitch, 480, 560)
        im.save(out / f'{k}-{tag}.png'); c[tag] = dict(yaw=yaw, pitch=pitch, zoom=z)
        if tag == 'hero':
            b = W.bbox(im); H = float(np.ptp(W.posed(k)['V'][:, 1]))
            # approx played 1x: 0.26 px per unit of model height (R2 convention), native pixels
            im1, z1 = W.draw_fit(k, yaw, pitch, max(int(0.26 * H * max(b[2] - b[0], b[3] - b[1]) / max(b[3] - b[1], 1)), 12), 220)
            im1.save(out / f'{k}-1x.png'); bb = W.bbox(im1); c['1x'] = dict(zoom=z1, height_px=bb[3] - bb[1])
    cams[k] = c; print(k, c)
W.jdump(HERE / 'data/cams.json', cams)
