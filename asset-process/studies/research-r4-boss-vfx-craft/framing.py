"""framing.py KEY YAW[,YAW..] [PITCH]: client-shaded stand pose at each yaw with a 10% grid (work/frame-KEY.png), to choose crop boxes."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np, r4lib as R
from PIL import Image, ImageDraw
key = sys.argv[1]; yaws = [int(y) for y in sys.argv[2].split(',')]; pitch = int(sys.argv[3]) if len(sys.argv) > 3 else 128
cell = (1000, 1000); sid = R.stand_sid(key); cells = []
for y in yaws:
    v = R.views(key, sid, 0, y, cell, frac=0.6, modes=("client",), pitch=pitch)
    im = Image.fromarray(v['client']); d = ImageDraw.Draw(im)
    for k in range(1, 10):
        d.line((k * 100, 0, k * 100, 1000), fill=(90, 160, 90)); d.line((0, k * 100, 1000, k * 100), fill=(90, 160, 90))
        d.text((k * 100 + 3, 3), str(k), fill=(160, 255, 160), font=R.font(22)); d.text((3, k * 100 + 3), str(k), fill=(160, 255, 160), font=R.font(22))
    cells.append(R.label(im.resize((500, 500)), f'{key} yaw {y} pitch {pitch}', 16))
R.grid(cells, len(cells)).save(R.WORK / f'frame-{key}-p{pitch}.png')
