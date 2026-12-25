"""A group of them with a player on their own ground (quay, cellar, tide), twice play size and at play size. python osrs.py run src/group.py [OUTNAME] [place,place]"""
import sys, math
from pathlib import Path
from PIL import Image, ImageDraw
from osrskit import stage
from osrskit.asset import Asset
from osrskit.overlay import Overlay

PLACES = {
    # name: (tile, player offset, five tile offsets for them: the last is the old one)
    'quay': ((3028, 3217, 0), (0, 0), [(-1, -1), (0, -1), (-1, -3), (0, -4), (-1, -2)]),
    'cellar': ((3237, 9867, 0), (1, 0), [(-1, 0), (0, -2), (-2, -1), (-1, 1), (-2, -3)]),
    'tide': ((2852, 3428, 0), (1, 0), [(-1, 0), (0, -2), (-2, -1), (-1, 1), (-2, -3)]),
}
root = Path(__file__).resolve().parents[1]
out = root / (sys.argv[1] if len(sys.argv) > 1 else 'group')
places = (sys.argv[2] if len(sys.argv) > 2 else 'quay,cellar,tide').split(',')
o = Overlay(); C = Asset(root / 'common'); O = Asset(root / 'old')
cn, cc = C.place(o); on, oc = O.place(o)
cache = o.build()


def facing(a, b):
    """The client's angle from tile a toward tile b: 0 south, 512 west, 1024 north, 1536 east."""
    return int(round(math.atan2(a[0] - b[0], a[1] - b[1]) / math.tau * 2048)) % 2048


rows = []
for name in places:
    at, me, them = PLACES[name]
    s = stage.Scene(cache, at)
    plays = [('idle', 0), ('walk', 6), ('attack', 0), ('idle', 47), ('idle', 80)]
    for i, off in enumerate(them):
        nid, clips = (on, oc) if i == 4 else (cn, cc)
        clip, start = plays[i]
        s.npc(nid, 1, [(clips[clip], start)], off=off, angle=facing(off, me))
    s.player(off=me, angle=facing(me, them[0]))
    s.shoot('two', 'play', [14], 1, 2, up=40)
    s.shoot('one', 'play', [14], 1, 1, up=40)
    r = s.run()
    rows.append((name, r['two'][14], r['one'][14]))
H = 668
sheet = Image.new('RGB', (1024 + 8 + 512, H * len(rows) + 8 * (len(rows) - 1)), (24, 25, 29))
for i, (name, two, one) in enumerate(rows):
    y = i * (H + 8)
    sheet.paste(two, (0, y)); sheet.paste(one, (1032, y))
    d = ImageDraw.Draw(sheet); d.text((1036, y + 340), 'the same at true play size (512 x 334 client view)', fill=(220, 220, 220)); d.text((1036, y + 356), name, fill=(220, 220, 220))
    k = two.crop((300, 190, 724, 478)).resize((424 * 1, 288 * 1), 0)
sheet.save(f'{out}.png'); print(f'{out}.png')
