"""regionmaps.py [fam..]: region-coloured orthographic maps (side, front, q34) for every subject of a family, with face
counts per region -> work/regionmaps/FAM.png (checking sheet for regions_n2.json)."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np
from PIL import Image, ImageDraw
import n2lib as N
from boardkit import font
OUT = N.WORK / 'regionmaps'; OUT.mkdir(exist_ok=True)
for fam in sys.argv[1:] or ['dragon', 'monster', 'humanoid']:
    keys = N.FAMS[fam]; cell = 360
    can = Image.new('RGB', (cell * 3 + 300, cell * len(keys)), (16, 16, 20)); d = ImageDraw.Draw(can)
    for j, k in enumerate(keys):
        p = N.posed(k); ff = N.form_faces(k); _, fr = N.regions(k)
        F = p['F'][ff]; R = fr[ff]
        rgb = np.array([N.REGION_COL.get(r, (90, 90, 90)) for r in R])
        for i, v in enumerate(('side', 'front', 'q34')):
            im, _ = N.ortho_map(p['V'], F, rgb, v, cell); can.paste(im, (i * cell, j * cell))
        y = j * cell + 8; d.text((cell * 3 + 10, y), N.SUBJECTS[k]['label'], fill=(255, 255, 255), font=font(16, True)); y += 24
        for r in N.REGION_ORDER[fam] + sorted(set(R) - set(N.REGION_ORDER[fam])):
            n = int((R == r).sum())
            if n: d.text((cell * 3 + 10, y), f'{r:9s} {n:5d}  {100 * n / len(R):4.1f}%', fill=N.REGION_COL.get(r, (200, 200, 200)), font=font(14)); y += 18
    can.save(OUT / f'{fam}.png'); print(fam, 'ok')
