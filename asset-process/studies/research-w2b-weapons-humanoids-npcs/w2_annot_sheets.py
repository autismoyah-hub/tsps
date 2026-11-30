"""w2_annot_sheets.py: head-zone crops (top 45 % of the stand height, x2) with a 2.5 % height grid and a 0.05 x grid,
from work/img/boss/*_front.png and *_back.png, for the hand annotations in data/boss-annotations.json."""
import sys
from pathlib import Path
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).resolve().parent))
import w2lib as L
OUT = L.IMG / 'boss'
KS = ['sol', 'nex', 'akkha', 'vardorvis', 'yama', 'branda', 'eldric', 'vanstrom', 'kaelith2', 'kaelith3', 'kaelith4']


def head_crop(k, view='front', top=0.45, xr=(0.0, 1.0)):
    im = Image.open(OUT / f'{k}_{view}.png')
    b = L.bbox(im); H = b[3] - b[1]
    y0 = b[1]; y1 = int(b[1] + H * top)
    c = im.crop((0, max(0, y0 - 6), im.width, y1)).resize((im.width * 2, (y1 - max(0, y0 - 6)) * 2), Image.NEAREST)
    full_w = c.width; off = int(c.width * xr[0]); c = c.crop((off, 0, int(c.width * xr[1]), c.height))
    d = ImageDraw.Draw(c)
    for j in range(0, 41):
        f = 1 - j * 0.025          # height fraction from the feet
        y = (b[3] - H * f - max(0, y0 - 6)) * 2
        if 0 <= y < c.height:
            col = (90, 200, 255) if j % 2 == 0 else (60, 120, 160)
            d.line([(0, y), (c.width, y)] if j % 2 == 0 else [(0, y), (9, y)], fill=col + (0,) if False else col, width=1) if False else d.line([(0, y), (18 if j % 2 == 0 else 9, y)], fill=col)
            for xx in range(0, c.width, 6):
                d.point((xx, y), fill=col)
            if j % 2 == 0:
                L.text(d, (20, y - 7), f'{f * 100:.0f}', 11, col)
    for j in range(41):
        x = full_w * j / 40 - off
        if not 0 <= x < c.width:
            continue
        d.line([(x, c.height - (8 if j % 2 == 0 else 4)), (x, c.height)], fill=(255, 160, 90))
        if j % 2 == 0:
            L.text(d, (x + 1, c.height - 22), f'{j / 40:.2f}'[1:], 9, (255, 160, 90))
    L.text(d, (c.width - 120, 4), k, 14, (255, 255, 255))
    return c


if __name__ == '__main__':
    view = sys.argv[1] if len(sys.argv) > 1 else 'front'
    for n, sub in enumerate([KS[:4], KS[4:8], KS[8:]]):
        cs = [head_crop(k, view) for k in sub]
        W = Image.new('RGB', (sum(c.width for c in cs), max(c.height for c in cs)), L.BG)
        x = 0
        for c in cs:
            W.paste(c, (x, 0)); x += c.width
        W.save(OUT / f'annot_{view}_{n}.png')
