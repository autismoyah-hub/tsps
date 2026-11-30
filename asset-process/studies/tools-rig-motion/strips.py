"""strips.py PACKDIR OUT.png FILM:c,c,c[:crop] [FILM:...] [--scale 0.5]
Contact strips from an inscene_compare pack's films: the frame showing each listed client CYCLE (from the manifest's
frame durations: a frame merged over a hold shows every cycle of it), side by side, labelled; one row per film.
crop = top (the played 1x view) | bottom (the close views) | full. A picture to LOOK at, not a measurement."""
import sys, json
from pathlib import Path
from PIL import Image, ImageDraw
a = sys.argv; pack = Path(a[1]); out = a[2]
sc = float(a[a.index('--scale') + 1]) if '--scale' in a else 0.5
specs = [x for x in a[3:] if ':' in x and not x.startswith('--')]
man = json.loads((pack / 'manifest.json').read_text(encoding='utf-8'))
rows = []
for spec in specs:
    parts = spec.split(':'); film, cyc = parts[0], [int(c) for c in parts[1].split(',')]; crop = parts[2] if len(parts) > 2 else 'full'
    rec = man['files'][film]; durs = rec['durations_ms']; starts = [0]
    for d in durs[:-1]: starts.append(starts[-1] + d // 20)
    im = Image.open(pack / film); tiles = []
    for c in cyc:
        k = max(i for i, s in enumerate(starts) if s <= c); im.seek(k); f = im.convert('RGB')
        w, h = f.size
        if crop == 'top': f = f.crop((0, 0, w, h // 2))
        elif crop == 'bottom': f = f.crop((0, h // 2, w, h))
        f = f.resize((int(f.size[0] * sc), int(f.size[1] * sc)))
        d = ImageDraw.Draw(f); d.rectangle((0, 0, 92, 14), fill=(0, 0, 0)); d.text((3, 1), f'cycle {c}', fill=(255, 230, 150))
        tiles.append(f)
    row = Image.new('RGB', (sum(t.size[0] for t in tiles) + 4 * len(tiles), tiles[0].size[1] + 16), (20, 20, 20))
    ImageDraw.Draw(row).text((4, 2), f'{film}  ({crop})', fill=(220, 220, 220)); x = 0
    for t in tiles: row.paste(t, (x, 16)); x += t.size[0] + 4
    rows.append(row)
W = max(r.size[0] for r in rows); sheet = Image.new('RGB', (W, sum(r.size[1] for r in rows)), (20, 20, 20)); y = 0
for r in rows: sheet.paste(r, (0, y)); y += r.size[1]
sheet.save(out); print(out, sheet.size)
