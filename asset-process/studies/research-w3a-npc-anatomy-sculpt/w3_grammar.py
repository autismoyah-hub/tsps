"""w3_grammar.py: design-grammar measurements on the native hero renders (work/img/<key>-hero.png, 480 px object) and
head false-colour renders at the same camera -> data/grammar.json, work/img/<key>-headmask.png.   UNTESTED, post hoc.

Per subject (figure = non-background pixels of the lit render):
  accent_share      share of figure pixels that are ACCENTS: CIE L*a*b* chroma > 30 with L* > 35, or L* > 72
  accent_clusters   connected accent blobs >= 0.3 % of the figure
  hook_share        largest accent blob / all accent pixels (one unmistakable hero hook -> high)
  rest_share        share of figure pixels with L* < 22 (dark structural rest zones)
  detail_conc       share of all edge pixels (Canny on L*) that fall in the densest 20 % of 16 px cells: detail
                    concentrated in focal zones (high) vs busy uniform detail everywhere (low, ~0.2-0.35)
  edge_density      edge pixels / figure pixels
  head_px_3x / head_px_1x   head pixels visible at the hero camera (480 px object) and scaled to ~1x by the measured
                    1x/hero height ratio (area scales with its square)
  head_contrast     |median L* of head pixels - median L* of the ring of figure pixels within 12 px around the head|
  head_top          head centroid height in the figure box (0 = bottom, 1 = top)
"""
import json, sys
from pathlib import Path
import numpy as np
import cv2
from PIL import Image
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import w3lib as W

IMG = HERE / 'work/img'
cams = json.loads((HERE / 'data/cams.json').read_text())
form = json.loads((HERE / 'data/form-audit.json').read_text())
KEYS = [k for k in W.REAL_KEYS if k != 'eldric'] + W.OURS_KEYS


def lab(im):
    a = cv2.cvtColor(np.asarray(im.convert('RGB')), cv2.COLOR_RGB2LAB).astype(float)
    L = a[..., 0] * 100 / 255; A = a[..., 1] - 128; Bb = a[..., 2] - 128
    return L, np.hypot(A, Bb)


def measure(k):
    im = Image.open(IMG / f'{k}-hero.png')
    fig = W.mask_of(im)
    L, C = lab(im)
    acc = fig & (((C > 30) & (L > 35)) | (L > 72))
    n, labs, st, _ = cv2.connectedComponentsWithStats(acc.astype(np.uint8), connectivity=8)
    big = [st[i, 4] for i in range(1, n) if st[i, 4] >= 0.003 * fig.sum()]
    edges = cv2.Canny(np.clip(L * 2.55, 0, 255).astype(np.uint8), 40, 100) > 0
    edges &= cv2.erode(fig.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0      # inner detail, not the outline
    cells = []
    for y in range(0, fig.shape[0], 16):
        for x in range(0, fig.shape[1], 16):
            f = fig[y:y + 16, x:x + 16].sum()
            if f > 64: cells.append((edges[y:y + 16, x:x + 16].sum(), f))
    cells.sort(key=lambda t: -t[0] / t[1])
    top = cells[:max(1, len(cells) // 5)]
    conc = sum(e for e, _ in top) / max(sum(e for e, _ in cells), 1)
    out = dict(accent_share=float(acc.sum() / fig.sum()), accent_clusters=len(big),
               hook_share=float(max(big) / max(acc.sum(), 1)) if big else 0.0, rest_share=float((fig & (L < 22)).sum() / fig.sum()),
               detail_conc=float(conc), edge_density=float(edges.sum() / fig.sum()))
    # head at the same camera: false colour head (white) / rest (black), posed static path, same fit
    h, how = W.head_mask(k)
    if h is not None:
        p = W.posed(k); hf = h[p['F']].sum(1) >= 2
        col = np.where(hf, W.hsl_pack if False else (0 << 10) | (0 << 7) | 127, (0 << 10) | (0 << 7) | 2)
        hm, _ = W.draw_fit(k, 1850, 110, 480, 560, colours=col, tag='head')
        HL, _ = lab(hm)
        head = W.mask_of(hm) & (HL > 50)
        # register the false-colour render to the lit one (the static path centres a few px differently):
        # integer shift that maximises silhouette IoU, searched around the phase-correlation estimate
        hfig = W.mask_of(hm)
        (dx, dy), _ = cv2.phaseCorrelate(fig.astype(np.float32), hfig.astype(np.float32))
        best = (-1, 0, 0)
        for sy in range(int(round(-dy)) - 6, int(round(-dy)) + 7):
            for sx in range(int(round(-dx)) - 6, int(round(-dx)) + 7):
                m = np.roll(np.roll(hfig, sy, 0), sx, 1)
                iou = (m & fig).sum() / max((m | fig).sum(), 1)
                if iou > best[0]: best = (iou, sx, sy)
        head = np.roll(np.roll(head, best[2], 0), best[1], 1)
        Image.fromarray((head * 255).astype(np.uint8)).save(IMG / f'{k}-headmask.png')
        out['head_align'] = dict(iou=float(best[0]), dx=int(best[1]), dy=int(best[2]))
        ys, xs = np.nonzero(head)
        if len(xs):
            ring = cv2.dilate(head.astype(np.uint8), np.ones((25, 25), np.uint8)) > 0
            ring &= ~head & fig
            r1 = cams.get(k, {}).get('1x', {}).get('height_px'); b = W.bbox(im)
            s = (r1 / max(b[3] - b[1], 1)) if r1 else 0.3
            out.update(head_px_3x=int(head.sum()), head_px_1x=float(head.sum() * s * s),
                       head_contrast=float(abs(np.median(L[head & fig]) - np.median(L[ring])) if (head & fig).any() and ring.any() else 0),
                       head_top=float(1 - (ys.mean() - b[1]) / max(b[3] - b[1], 1)), head_method=how)
    return out


if __name__ == '__main__':
    res = {}
    for k in KEYS:
        res[k] = measure(k); res[k].update(grp=W.SUBJ[k]['grp'], verdict=W.SUBJ[k]['verdict'], arch=W.SUBJ[k]['arch'],
                                           label=W.SUBJ[k]['label'])
        print(k, {a: round(b, 3) if isinstance(b, float) else b for a, b in res[k].items() if a not in ('label', 'head_method')})
    W.jdump(HERE / 'data/grammar.json', res)
