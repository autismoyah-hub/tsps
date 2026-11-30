"""overview.py KEY..: client-shaded stand pose at 8 yaws (work/overview-KEY.png), for choosing crops."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np, r4lib as R
from PIL import Image
YAWS = [0, 256, 512, 768, 1024, 1280, 1536, 1792]
def fit(key, cell, frac=0.9):
    sid = R.stand_sid(key); P, al = R.pose(key, sid, 0)
    ext = max(P[:, 1].max(), np.ptp(P[:, 0]), np.ptp(P[:, 2]))
    return sid, int(ext * 512 / (frac * cell[1])), R.rest_half(key)
for key in sys.argv[1:]:
    cell = (360, 360); sid, zoom, aim = fit(key, cell)
    cells = [R.label(R.client_draw(key, [f'seq:{sid}:0'], yaw=y, zoom=zoom, cell=cell, aim=aim)[0], f'{key} yaw {y}') for y in YAWS]
    R.grid(cells, 8).save(R.WORK / f'overview-{key}.png'); print(key, zoom)
