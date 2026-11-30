"""cropview.py BOARD.png OUTPREFIX W H: cut a board into full-resolution tiles for inspection (work/inspect/)."""
import sys, pathlib
from PIL import Image
im = Image.open(sys.argv[1]); pre = sys.argv[2]; w, h = int(sys.argv[3]), int(sys.argv[4])
out = pathlib.Path(__file__).resolve().parent / 'work' / 'inspect'; out.mkdir(parents=True, exist_ok=True)
n = 0
for y in range(0, im.height, h):
    for x in range(0, im.width, w):
        im.crop((x, y, min(x + w, im.width), min(y + h, im.height))).save(out / f'{pre}-{y // h}-{x // w}.png'); n += 1
print(n, 'tiles', im.size)
