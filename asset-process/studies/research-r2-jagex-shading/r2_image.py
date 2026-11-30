"""r2_image.py: image-space measures of 'texture' on client renders (lit / unlit albedo / grey normals-only).

    P r2_image.py [keys]      -> data/image.json, printed table

Per subject, the three variants are drawn from ONE camera (r2_render.camera, ~260 px tall; the four helms share one
lens). Inside the model's own pixels (silhouette eroded 1 px so the outline does not count):
  grad   Sobel |grad L*| per pixel (CIE L*, 0-100): FLAT < 0.75 (one constant tone: a flat-shaded facet or an unlit
         painted field), SOFT 0.75-8 (a Gouraud gradient), HARD >= 12 (a line: paint step, facet step, silhouette-in)
  hard lines of the LIT picture, attributed: share that is also a hard pixel of the UNLIT albedo (a PAINT line) vs of
         the GREY normals-only picture (a LIGHT/geometry line), within 1 px
  detail mean |L* - gaussian(L*, 1.5 px)| (local contrast, the 'busy-ness' at the pixel scale)
  plates connected regions of exactly one RGB in the lit picture, per 1000 model pixels, and the share of model pixels
         in regions >= 40 px (big constant plates = flat shading or unlit flat fields)
  value  lit L* p5 / p50 / p95, dark accent share (L* < 8), highlight share (L* > p50 + 20)
"""
import json, sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import r2lib as R
import r2_render as RR


def sobel(L):
    p = np.pad(L, 1, mode='edge')
    gx = (p[:-2, 2:] + 2 * p[1:-1, 2:] + p[2:, 2:] - p[:-2, :-2] - 2 * p[1:-1, :-2] - p[2:, :-2]) / 8
    gy = (p[2:, :-2] + 2 * p[2:, 1:-1] + p[2:, 2:] - p[:-2, :-2] - 2 * p[:-2, 1:-1] - p[:-2, 2:]) / 8
    return np.hypot(gx, gy)


def erode(m, k=1):
    for _ in range(k):
        p = np.pad(m, 1)
        m = m & p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]
    return m


def dilate(m, k=1):
    for _ in range(k):
        p = np.pad(m, 1)
        m = m | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
    return m


def blur(L, s=1.5):
    r = int(3 * s + 1); x = np.arange(-r, r + 1); k = np.exp(-x * x / (2 * s * s)); k /= k.sum()
    p = np.pad(L, r, mode='edge')
    p = np.apply_along_axis(lambda v: np.convolve(v, k, 'valid'), 1, p)
    return np.apply_along_axis(lambda v: np.convolve(v, k, 'valid'), 0, p)


def components(rgb, mask):
    """sizes of 4-connected regions of identical RGB inside mask."""
    h, w, _ = rgb.shape
    code = (rgb[..., 0].astype(np.int64) << 16) | (rgb[..., 1].astype(np.int64) << 8) | rgb[..., 2]
    lab = -np.ones((h, w), np.int64)
    sizes = []
    for y in range(h):
        for x in range(w):
            if not mask[y, x] or lab[y, x] >= 0:
                continue
            c = code[y, x]; n = 0; st = [(y, x)]; lab[y, x] = len(sizes)
            while st:
                a, b = st.pop(); n += 1
                for u, v in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)):
                    if 0 <= u < h and 0 <= v < w and mask[u, v] and lab[u, v] < 0 and code[u, v] == c:
                        lab[u, v] = len(sizes); st.append((u, v))
            sizes.append(n)
    return np.array(sizes)


def measure_images(lit, unlit, grey):
    a = {k: np.asarray(v).astype(float) for k, v in dict(lit=lit, unlit=unlit, grey=grey).items()}
    mask = R.mask_of(lit) & R.mask_of(unlit)
    inner = erode(mask, 1)
    L = {k: R.lstar(v) for k, v in a.items()}
    G = {k: sobel(v) for k, v in L.items()}
    n = inner.sum()
    out = dict(pixels=int(mask.sum()))
    for k in L:
        g = G[k][inner]
        out[k] = dict(flat=float((g < 0.75).mean()), soft=float(((g >= 0.75) & (g < 8)).mean()),
                      hard=float((g >= 12).mean()), detail=float(np.abs(L[k] - blur(L[k]))[inner].mean()))
    hard_lit = (G['lit'] >= 12) & inner
    pl = dilate(G['unlit'] >= 12, 1); gl = dilate(G['grey'] >= 12, 1)
    nh = max(hard_lit.sum(), 1)
    out['lit_hard_lines'] = dict(paint_only=float((hard_lit & pl & ~gl).sum() / nh), light_only=float((hard_lit & gl & ~pl).sum() / nh),
                                 both=float((hard_lit & pl & gl).sum() / nh), neither=float((hard_lit & ~pl & ~gl).sum() / nh))
    sizes = components(np.asarray(lit), mask)
    out['plates_per_1000px'] = float(len(sizes) / mask.sum() * 1000)
    out['big_plate_share'] = float(sizes[sizes >= 40].sum() / mask.sum())
    Ll = L['lit'][mask]
    p5, p50, p95 = np.percentile(Ll, [5, 50, 95])
    out['value'] = dict(p5=float(p5), p50=float(p50), p95=float(p95), dark=float((Ll < 8).mean()),
                        high=float((Ll > p50 + 20).mean()))
    return out


if __name__ == '__main__':
    keys = sys.argv[1:] or list(R.REAL) + list(R.OURS)
    res = json.loads((R.DATA / 'image.json').read_text()) if (R.DATA / 'image.json').exists() else {}
    for k in keys:
        s = R.subject(k)
        defs = RR.standard(s)
        lit, unlit, grey = RR.shots(s, [defs['lit'], defs['unlit'], defs['grey']], 260, crop=False)
        r = measure_images(lit, unlit, grey)
        r['name'] = s['name']
        res[k] = r
        f = lambda d: f"{d['flat']:.2f}/{d['soft']:.2f}/{d['hard']:.2f} d{d['detail']:.1f}"
        hl = r['lit_hard_lines']
        print(f"{s['name'][:32]:32s} px{r['pixels']:6d} LIT {f(r['lit'])} | UNLIT {f(r['unlit'])} | GREY {f(r['grey'])} | "
              f"lines paint {hl['paint_only'] + hl['both']:.2f} light-only {hl['light_only']:.2f} | plates/1k {r['plates_per_1000px']:.0f} "
              f"big {r['big_plate_share']:.2f} | L* {r['value']['p5']:.0f}/{r['value']['p50']:.0f}/{r['value']['p95']:.0f} "
              f"dark {r['value']['dark']:.2f} hi {r['value']['high']:.2f}", flush=True)
    (R.DATA / 'image.json').write_text(json.dumps(res, indent=1))
