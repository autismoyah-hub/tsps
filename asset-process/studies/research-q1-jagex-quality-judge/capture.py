"""capture.py: native Fortis captures of all 20 panel subjects (UNTESTED; see q1lib.py for the cameras).
usage: python -I -B capture.py hero | head | onex | anchors | all | sheet
Writes render/research-q1-jagex-quality-judge/native/<key>-{hero550,head600,onex,anchor450}.png (native pixels only) and
frames/<key>-*-mask.png (the drawn-pixel mask: frame minus the empty arena plate)."""
import sys, json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).resolve().parent))
import q1lib as Q

N = Q.R / 'native'; N.mkdir(exist_ok=True)
HEADS = Q.DATA / 'head-points.json'


def hero(k):
    t, m, cam = Q.fit_hero(k); t.save(N / f'{k}-hero550.png'); m.save(Q.FR / f'{k}-hero550-mask.png'); return k, cam


def head(k):
    pts = json.loads(HEADS.read_text())
    t, m, cam = Q.head_shot(k, pts[k]); t.save(N / f'{k}-head600.png'); m.save(Q.FR / f'{k}-head600-mask.png'); return k, cam


def onex(k):
    Q.onex(k).save(N / f'{k}-onex.png'); return k, 'native'


def anchor(k):
    t, m, cam = Q.anchor_hero(k); t.save(N / f'{k}-anchor450.png'); return k, cam


def run(fn, keys):
    with ThreadPoolExecutor(max_workers=6) as ex:
        for k, cam in ex.map(fn, keys):
            print(fn.__name__, k, cam if not isinstance(cam, dict) else {a: cam[a] for a in cam if a != 'box'}, flush=True)


def sheet(view='hero550', cols=5, grid=True):
    keys = list(Q.SUBJ); ims = [Image.open(N / f'{k}-{view}.png') for k in keys]
    w, h = ims[0].size; rows = (len(ims) + cols - 1) // cols
    S = Image.new('RGB', (cols * w, rows * (h + 24)), (20, 20, 22)); d = ImageDraw.Draw(S)
    for i, (k, im) in enumerate(zip(keys, ims)):
        x, y = (i % cols) * w, (i // cols) * (h + 24)
        S.paste(im, (x, y + 24)); d.text((x + 6, y + 4), k, fill=(255, 220, 120), font=Q.font(16, True))
        if grid:
            for g in range(0, w, 100):
                d.line([(x + g, y + 24), (x + g, y + 24 + h)], fill=(255, 0, 255)); d.line([(x, y + 24 + g), (x + w, y + 24 + g)], fill=(255, 0, 255))
    out = Q.WORK / f'sheet-{view}.png'; S.save(out); print(out)


if __name__ == '__main__':
    what = sys.argv[1]; keys = sys.argv[2:] or list(Q.SUBJ)
    if what in ('hero', 'all'): run(hero, keys)
    if what in ('head', 'all'): run(head, keys)
    if what in ('onex', 'all'): run(onex, keys)
    if what in ('anchors', 'all'): run(anchor, Q.ANCHORS)
    if what == 'sheet': sheet(*(sys.argv[2:3] or ['hero550']))
