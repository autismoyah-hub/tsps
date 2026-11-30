"""headzoom.py KEY FMIN [HMIN]: part map of the front of the animal only (vertices with f >= FMIN), side/front/top/below."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np
from PIL import Image, ImageDraw
import n2lib as N
from boardkit import font
key, fmin = sys.argv[1], float(sys.argv[2]); hmin = float(sys.argv[3]) if len(sys.argv) > 3 else -1
p = N.posed(key); fr = N.frame(key); pid = N.parts(key); ff = N.form_faces(key)
F = p['F'][ff]
sel = (fr['f'][F] >= fmin).all(1) & (fr['hn'][F] >= hmin).all(1)
F = F[sel]; fp = pid[F[:, 0]]
col = N.part_colours(pid); rgb = np.array([col[int(q)] for q in fp])
labs = {int(q): (fp == q) for q in sorted(set(fp.tolist()))}
cell = 760; tiles = []
for v in ('side', 'front', 'top', (90.0, -60.0)):
    im, _ = N.ortho_map(p['V'], F, rgb, v, cell, labels=labs)
    ImageDraw.Draw(im).text((8, 6), f'{key} f>={fmin} {v}', fill=(255, 255, 255), font=font(16, True)); tiles.append(im)
can = Image.new('RGB', (cell * 2, cell * 2))
for i, t in enumerate(tiles): can.paste(t, ((i % 2) * cell, (i // 2) * cell))
can.save(N.WORK / 'partmaps' / f'{key}-head.png'); print(len(F), 'faces', len(labs), 'parts')
