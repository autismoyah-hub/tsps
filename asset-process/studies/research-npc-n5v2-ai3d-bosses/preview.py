"""quick diagnostic raster of a staged master (not the client): albedo x2.2 from 6 directions -> work/BOSS/preview.png"""
import sys, numpy as np
from pathlib import Path
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).resolve().parent)); import n5lib as N
boss = sys.argv[1]; src = sys.argv[2] if len(sys.argv) > 2 else 'high'
d = np.load(N.WORK / boss / f'{src}.npz'); V, F = d['V'], d['F']
if 'UV' in d:
    A, M = N.load_tex(boss); rgb, _ = N.sample_faces(d['UV'], A, M)
else:
    rgb = d['alb']
views = [(0, 10, 'front -Y'), (-35, 15, 'q34'), (90, 5, '+X'), (180, 10, 'rear'), (-90, 5, '-X'), (0, 80, 'top')]
img = Image.new('RGB', (3 * 520, 2 * 540), (30, 30, 30)); dr = ImageDraw.Draw(img)
for i, (y, p, t) in enumerate(views):
    im = N.raster(V, F, np.clip(rgb * 2.2, 0, 1), y, p, 520); img.paste(im, ((i % 3) * 520, (i // 3) * 540 + 20)); dr.text(((i % 3) * 520 + 5, (i // 3) * 540 + 3), t, fill='white')
img.save(N.WORK / boss / f'preview-{src}.png')
print(V.min(0), V.max(0))
