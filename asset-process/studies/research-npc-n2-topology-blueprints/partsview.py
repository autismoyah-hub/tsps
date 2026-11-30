"""partsview.py KEY SPEC [name]: part map of only the parts in SPEC (e.g. 27-51,60) with the rest as grey context."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np
from PIL import Image, ImageDraw
import n2lib as N
from boardkit import font
key, spec = sys.argv[1], sys.argv[2]; name = sys.argv[3] if len(sys.argv) > 3 else 'sel'
p = N.posed(key); pid = N.parts(key); ff = N.form_faces(key)
F = p['F'][ff]; fp = pid[F[:, 0]]
sel = np.array([N._match(spec, dict(part=int(q))) for q in fp])
col = N.part_colours(pid)
rgb = np.array([col[int(q)] if s else (70, 70, 74) for q, s in zip(fp, sel)])
labs = {int(q): (fp == q) & sel for q in sorted(set(fp[sel].tolist()))}
cell = 640; tiles = []
for v in ('side', 'front', 'top', 'q34', 'side_r', 'back'):
    im, _ = N.ortho_map(p['V'], F, rgb, v, cell, labels=labs)
    ImageDraw.Draw(im).text((8, 6), f'{key} [{spec}] {v}', fill=(255, 255, 255), font=font(15, True)); tiles.append(im)
can = Image.new('RGB', (cell * 3, cell * 2))
for i, t in enumerate(tiles): can.paste(t, ((i % 3) * cell, (i // 3) * cell))
can.save(N.WORK / 'partmaps' / f'{key}-{name}.png')
