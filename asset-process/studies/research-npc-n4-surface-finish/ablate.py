"""ablate.py (Study 2): render and measure every Vaelgor v3 variant (variants.py) beside real Vorkath, real Yama and
Kragox [Strong], all through the client's own NPC path at stand frame 0.
Renders: 3/4 hero and profile at 480 px native (largest side), a head close-up rendered natively at 1000 px and
cropped (never resampled), and the played ~1x size from W3-A's per-boss 1x zoom.  Measures: the N4 mesh audit on
each variant's assembled client mesh, picture measures, and changed pixels against A.  UNTESTED."""
import json, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
from PIL import Image
import n4lib as N
import variants as VAR

IDS = json.loads((N.DATA / 'variant-ids.json').read_text())
CAMS = json.loads((N.W3A / 'data/cams.json').read_text())
HERO = (1850, 110); SIDE = (1536, 64)
VKEYS = list(VAR.VARIANTS)
SWEEP = [f'sweep_{a}_{c}' for a, c in VAR.SWEEP]
REFS = ['vorkath', 'yama', 'kragox']


def ent(v):
    return (f'npc:{IDS[v]["npc"]}', f'seq:{IDS["stand"]}:0'), IDS['cache']


def binhash(v):
    import hashlib
    mv = v if v in VAR.VARIANTS else 'A'
    f = VAR.OUT / f'{ {"D": "A", "F15": "F"}.get(mv, mv)}.bin'
    return hashlib.md5(f.read_bytes()).hexdigest()[:10] + str(IDS[v]['ambient']) + '/' + str(IDS[v]['contrast'])


def shot(v, cam, target=480, out=540):
    if v in IDS:
        e, c = ent(v)
        return N.tile('vaelgor3', cam[0], cam[1], target=target, out=out, entry=e, cache=c, tag='n4-' + v + binhash(v))
    return N.tile(v, cam[0], cam[1], target=target, out=out)


def head_box(target=1000, out=1500):
    """the head's box in the close-up frame: Vaelgor's head faces painted white (static posed path, same pose)."""
    m = N.W.posed('vaelgor3')
    hm, _ = N.W.head_mask('vaelgor3')
    hf = hm[m['F']].all(1)
    cols = np.where(hf, N.pack(0, 0, 127), N.pack(0, 0, 1))
    im = N.tile('vaelgor3', HERO[0], HERO[1], target=target, out=out, colours=cols, tag='n4-headmask')
    a = np.asarray(im).astype(int)
    ys, xs = np.nonzero(a.sum(2) > 600)
    x0, x1, y0, y1 = np.percentile(xs, 1), np.percentile(xs, 99), np.percentile(ys, 1), np.percentile(ys, 99)
    side = int(max(x1 - x0, y1 - y0) + 80)
    cx, cy = int((x0 + x1) / 2), int((y0 + y1) / 2)
    x = min(max(cx - side // 2, 0), out - side); y = min(max(cy - side // 2, 0), out - side)
    return (x, y, x + side, y + side)


def close(v, box, target=1000, out=1500):
    return shot(v, HERO, target, out).crop(box)


def onex(v, key_for_cam='vaelgor3', cell=(260, 220)):
    z = CAMS[key_for_cam]['1x']['zoom']
    if v in IDS:
        e, c = ent(v)
        return N.W.draw_raw([e[0]], [e[1]], HERO[0], HERO[1], z, cell, cache=c)[0][0]
    s = N.W.SUBJ[v]
    e, row, c = N.W.entry(v)
    return N.W.draw_raw([e], [row], HERO[0], HERO[1], CAMS[v]['1x']['zoom'], cell, cache=c)[0][0]


def _register(lit, mask_im):
    """integer shift (dx, dy) that best lays the static-path silhouette onto the client render (FFT cross-correlation)."""
    A = N.W.mask_of(lit).astype(float); Bm = N.W.mask_of(mask_im).astype(float)
    c = np.fft.ifft2(np.fft.fft2(A) * np.conj(np.fft.fft2(Bm))).real
    dy, dx = np.unravel_index(np.argmax(c), c.shape)
    H, W_ = A.shape
    return (dx if dx <= W_ // 2 else dx - W_), (dy if dy <= H // 2 else dy - H)


def headshot(key, side=520, variant=None, pad=0.35):
    """native head close-up: the head-mask box (registered onto the client render, padded by `pad` so jaw and horns
    are in) is made `side` px by choosing the render target; the crop is never resized."""
    mkey = 'vaelgor3' if variant else key
    m = N.W.posed(mkey); hm, _ = N.W.head_mask(mkey); hf = hm[m['F']].all(1)
    cols = np.where(hf, N.pack(0, 0, 127), N.pack(0, 0, 1))

    def lit(t, out):
        if variant:
            e, c = ent(variant)
            return N.tile('vaelgor3', HERO[0], HERO[1], target=t, out=out, entry=e, cache=c, tag='n4-' + variant + binhash(variant))
        return N.tile(key, HERO[0], HERO[1], target=t, out=out)

    def box(t, out):
        mi = N.tile(mkey, HERO[0], HERO[1], target=t, out=out, colours=cols, tag='n4-headmask')
        dx, dy = _register(lit(t, out), mi)
        a = np.asarray(mi).astype(int); ys, xs = np.nonzero(a.sum(2) > 600)
        x0, x1, y0, y1 = np.percentile(xs, 1) + dx, np.percentile(xs, 99) + dx, np.percentile(ys, 1) + dy, np.percentile(ys, 99) + dy
        sd = max(x1 - x0, y1 - y0) * (1 + 2 * pad)
        return (x0 + x1) / 2, (y0 + y1) / 2, sd, (dx, dy)
    cx, cy, s0, _ = box(600, 900)
    t = min(int(600 * side / s0), 1400)
    for _ in range(6):                     # wide bosses (Araxxor's legs) can overflow the painter's framebuffer: back off
        out = int(1500 * t / 1000) + 200
        try:
            cx, cy, s1, sh = box(t, out); im = lit(t, out)
            break
        except RuntimeError:
            t = int(t * 0.8)
    x = int(min(max(cx - side / 2, 0), out - side)); y = int(min(max(cy - side / 2, 0), out - side))
    return im.crop((x, y, x + side, y + side))


def main():
    box = head_box()
    defs = VAR.defs({k: VAR.OUT / f'{k}.bin' for k in ('A', 'B', 'C', 'E', 'E2', 'P', 'F', 'FB')})
    out = dict(variants={}, refs={}, sweep={}, head_box=box)
    base = np.asarray(shot('A', HERO)).astype(int)
    hm, _ = N.W.head_mask('vaelgor3')
    for v in VKEYS:
        m = N.client_mesh(defpath=defs[v], tag='vaelgor-' + v)
        hf = hm[m['F']].all(1) if len(m['V']) == len(hm) else None
        if hf is None:                                      # B adds vertices: head = faces whose positions are in the head set
            P = N.W.posed('vaelgor3')['Vrest']
            hp = {tuple(p) for p in P[hm]}
            hv = np.array([tuple(p) in hp for p in m['V'].tolist()])
            hf = hv[m['F']].all(1)
        a = N.audit(m, hf)
        im = shot(v, HERO); a['image_hero'] = N.image_metrics(im)
        a['image_side'] = N.image_metrics(shot(v, SIDE))
        a['image_close'] = N.image_metrics(close(v, box))
        a['changed_px_vs_A'] = int((np.abs(np.asarray(im).astype(int) - base).sum(2) > 0).sum())
        out['variants'][v] = a
        print(v, 'changed', a['changed_px_vs_A'], 'dd12', round(a['dark_dead12_share'], 3), 'Sdark', round(a['S_dark'], 2),
              'p99', round(a['image_hero']['p99'], 1), 'glint', round(a['image_hero']['glint_line_share'], 3), flush=True)
    for r in REFS:
        out['refs'][r] = dict(image_hero=N.image_metrics(shot(r, HERO)), image_side=N.image_metrics(shot(r, SIDE)))
    for s_ in SWEEP:
        im = shot(s_, HERO, 300, 340)
        out['sweep'][s_] = dict(ambient=IDS[s_]['ambient'], contrast=IDS[s_]['contrast'], image=N.image_metrics(im))
    N.jdump(N.DATA / 'ablation.json', out)


if __name__ == '__main__':
    main()
