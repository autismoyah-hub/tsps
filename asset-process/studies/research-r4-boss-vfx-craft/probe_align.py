"""probe_align.py KEY YAW: client picture vs own flat/wire raster at the same camera (alignment check)."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np, r4lib as R
from PIL import Image
key = sys.argv[1]; yaw = int(sys.argv[2]); cell = (700, 700)
sid = R.stand_sid(key); P, al = R.pose(key, sid, 0)
hh = P[:, 1].max(); aim = R.rest_half(key)
ext = max(hh, np.ptp(P[:, 0]), np.ptp(P[:, 2]))
zoom = int(ext * 512 / (0.85 * cell[1]))
cl = R.client_draw(key, [f'seq:{sid}:0'], yaw=yaw, zoom=zoom, cell=cell, aim=aim)[0]
fl = R.raster(key, P, al, yaw, zoom, aim, cell, 'flat')
wi = R.raster(key, P, al, yaw, zoom, aim, cell, 'wire')
mc, mf = R.mask_of(cl), R.mask_of(fl)
print(key, 'zoom', zoom, 'client box', R.bbox(mc), 'own box', R.bbox(mf), 'IoU %.3f' % ((mc & mf).sum() / max((mc | mf).sum(), 1)))
Image.fromarray(np.concatenate([cl, fl, wi], 1)).save(R.WORK / f'align-{key}-{yaw}.png')
