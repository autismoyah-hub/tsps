"""Gear memory test (the kit's --memory is creatures only): N blockouts among real sets, play size shown x2, numbered.
usage: memsheet.py OUT SEED FOLDER,FOLDER,.."""
import sys, random, json
from pathlib import Path
from PIL import Image, ImageDraw
from osrskit import gear
from osrskit.overlay import Overlay
out, seed, folders = sys.argv[1], int(sys.argv[2]), sys.argv[3].split(',')
REAL = {'Masori': [27226, 27229, 27232], 'Armadyl': [11826, 11828, 11830], 'Crystal': [23971, 23975, 23979], 'Eclipse': [29010, 29004, 29007],
        'Hueycoatl': [30073, 30076, 30079], 'BlueMoon': [29019, 29013, 29016], 'Sunfire': [28933, 28936, 28939], 'Oathplate': [30750, 30753, 30756]}
R = random.Random(seed); G = [gear.Gear(f) for f in folders]; o = Overlay()
cast = [(f'OURS {G[0].d["name"] if False else g.d["name"]}', gear._cast(g, o, (), {}, 'm')[0]) for g in G]
rc = gear._cast(G[0], o, (), REAL, 'm')[1:]
cast += list(zip(REAL, rc)); R.shuffle(cast)
big, small = gear.draw([c for _, c in cast], o.build(), ('front34',), 3, ())
pics = [s[0].resize((s[0].width * 2, s[0].height * 2), 0) for s in small]
w, h = max(p.width for p in pics), max(p.height for p in pics); cols = 6; rows = (len(pics) + cols - 1) // cols
im = Image.new('RGB', (cols * (w + 6), rows * (h + 22)), (24, 26, 30)); d = ImageDraw.Draw(im)
for i, p in enumerate(pics):
    x, y = i % cols * (w + 6), i // cols * (h + 22); im.paste(p, (x, y + 20)); d.text((x + 6, y + 4), str(i + 1), fill=(255, 255, 160))
im.save(out + '.png'); Path(out + '.key.json').write_text(json.dumps({i + 1: n for i, (n, _) in enumerate(cast)}))
print(json.dumps({i + 1: n for i, (n, _) in enumerate(cast)}))
