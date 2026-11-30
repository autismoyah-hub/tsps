"""cullcheck.py KEY..: client silhouette / own two-sided silhouette at 8 yaws (pitch 128 and 320). Under ~0.9 means
surfaces the client culls as back faces (open single-sided sheets seen from behind) -> see-through holes in game."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np, r4lib as R
cell = (500, 500)
for key in sys.argv[1:]:
    sid = R.stand_sid(key); P, al = R.pose(key, sid, 0); zoom, aim = R.fit(key, P, cell, 0.6)
    row = []
    for pitch in (128, 320):
        for yaw in range(0, 2048, 256):
            c = R.mask_of(R.client_draw(key, [f'seq:{sid}:0'], yaw=yaw, zoom=zoom, pitch=pitch, cell=cell, aim=aim)[0])
            f = R.mask_of(R.raster(key, P, al, yaw, zoom, aim, cell, 'flat', pitch=pitch))
            row.append(c.sum() / max(f.sum(), 1))
    print(f'{key:10s} min {min(row):.2f} median {np.median(row):.2f}  ' + ' '.join(f'{x:.2f}' for x in row), flush=True)
