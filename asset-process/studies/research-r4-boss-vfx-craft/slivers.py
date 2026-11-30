"""slivers.py : sliver-triangle maps (triangles with longest edge / height > 6 painted red, the rest raw paint dimmed),
stand pose, yaw 256 and 768-high, for Kragox, Vaelgor, Vorkath, Araxxor, Kaelith v3, Sol. Appended under board 01
(from work/board-01-base.png). Long thin triangles shade as streaks under the client's Gouraud light and break a smooth
mass into scratches; they are the mark of lofted tubes / fans."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np, cv2, r4lib as R
from PIL import Image, ImageDraw
KEYS = ['kragox', 'vaelgor', 'vorkath', 'araxxor', 'kaelith3', 'sol']
cell = (520, 420); tiles = []
for k in KEYS:
    m = R.M.load(k); P, al = R.pose(k, R.stand_sid(k), 0); F = m['F']
    e = np.stack([np.linalg.norm(P[F[:, i]] - P[F[:, (i + 1) % 3]], axis=1) for i in range(3)], 1)
    area = 0.5 * np.linalg.norm(np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]), axis=1)
    sl = e.max(1) ** 2 / np.maximum(2 * area, 1e-6) > 6
    drawn = (np.asarray(al) < 254) & (m['T'] < 2)
    share = (area * sl * drawn).sum() / (area * drawn).sum()
    zoom, aim = R.fit(k, P, cell, 0.85)
    for yaw, pitch in ((256, 128), (768, 320)):
        ids = R.raster(k, P, al, yaw, zoom, aim, cell, 'id', pitch=pitch)
        flat = R.raster(k, P, al, yaw, zoom, aim, cell, 'flat', ss=1, pitch=pitch).astype(float)
        img = flat * 0.45 + np.array(R.BG) * 0.0
        img[ids < 0] = R.BG
        hit = (ids >= 0) & sl[np.maximum(ids, 0)]
        img[hit] = (235, 60, 50)
        tiles.append(R.label(img.clip(0, 255).astype(np.uint8), f'{k}  yaw {yaw}{" high" if pitch > 128 else ""}  sliver area {share:.1%}', 13))
    print(k, f'{share:.3f}')
pn = R.grid(tiles, 12, pad=4)
head = Image.new('RGB', (pn.width, 34), (16, 15, 14))
ImageDraw.Draw(head).text((8, 6), 'Sliver map: red = triangles with longest edge / height > 6 (streak shading). Real bosses 3.0-14.2% of area (Akkha\'s cards highest), Kragox 1.9%, Vaelgor 21.4%.',
                          font=R.font(18, True), fill=(240, 232, 214))
base = Image.open(R.WORK / 'board-01-base.png')
pn = pn.resize((base.width, int(pn.height * base.width / pn.width)), Image.LANCZOS)
out = Image.new('RGB', (base.width, base.height + head.height + pn.height), (16, 15, 14))
out.paste(base, (0, 0)); out.paste(head, (0, base.height)); out.paste(pn, (0, base.height + head.height))
dst = R.RENDER / 'board-01-boss-autopsy-kragox-vaelgor-vorkath.png'; out.save(dst); print('wrote', dst, out.size)
