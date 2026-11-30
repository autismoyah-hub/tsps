"""w1_render.py: client renders of every W1-A subject + image metrics -> work/img/*.png, data/image.json, data/cams.json.
Venv Python. Real client renderer only (examples/asset_npc.exe draw).

Per subject (one camera, chosen as the 3/4 yaw with the largest drawn area at pitch 128 items / 150 creatures+scenery):
  lit     the colours as shipped, the client light (NPCs: stand frame 0 when the NPC has a stand sequence; ours and
          items: rest pose)
  unlit   brightness forced to 128 (ambient +64, contrast 400000): L_shown = L_painted (what the PAINT alone draws)
  grey    every untextured face h0 s0 L64, lit: what the GEOMETRY + normals alone draw
  1x      lit at game size (R2 convention: 0.455 px per unit worn, 0.26 px per unit NPC / scenery)
Image metrics on the eroded interior (silhouette edge excluded): mean Sobel |grad L*| ("detail energy"), mean
|L* - blur1.5| ("high-frequency texture"), share of interior pixels with |grad| > 6 L*/px ("crisp line pixels"),
L* p5/p50/p95, histogram of L* bins.
usage: python -I -B w1_render.py [KEY ...]
"""
import json, sys, time
from pathlib import Path
import numpy as np
from PIL import Image
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import w1lib as W
R = W.R
sys.path.insert(0, str(W.B / 'research-r2-jagex-shading'))
import r2_image as RI      # noqa: E402 (sobel, erode, blur; read-only)

IMG = W.WORK / 'img'; IMG.mkdir(exist_ok=True)
CAMS = W.DATA / 'cams.json'
CELL = (400, 400)
ZMIN = 105          # closer cameras clip small worn items at the near plane


def defs_for(s):
    """dict variant -> entry for asset_npc; NPCs get stand= from their definition so stand:0 works."""
    kind = s['src'][0]
    M = W.combined(s)
    extra = []
    if kind == 'npc':
        d = R.npcdef(s['src'][1])
        if d.get('stand'):
            extra.append(f"stand={d['stand']}")
        extra.append('zbuffer=1')
    elif s['cls'] == 'boss':
        extra.append('zbuffer=1')
    base = W.WORK / 'defs' / s['key']
    out = {}
    for var in ('lit', 'unlit', 'grey'):
        d = base / var; d.mkdir(parents=True, exist_ok=True)
        if var == 'grey':
            cols = np.where(M['tex'] >= 0, M['colors'], 64)
        else:
            cols = M['colors']          # recolours already applied by load()
        files = []; k0 = 0
        for k, (data, p) in enumerate(zip(s['datas'], s['parts'])):
            n = len(p['faces'])
            f = d / f'part-{k}.bin'
            f.write_bytes(R.patch(data, colors=[int(x) for x in cols[k0:k0 + n]])); k0 += n
            files.append(f)
        amb, con = s['ambient'], s['contrast']
        if var == 'unlit':
            amb, con = amb + 64, 400000
        sc = tuple(s['scale'])
        out[var] = str(R.write_def(d / 'v.def', files, ambient=amb, contrast=con, recolor=(), scale=sc,
                                   name=f"{s['key']}-{var}", extra=extra))
    return out, ('stand:0' if any(e.startswith('stand=') for e in extra) else 'bind')


def aim_of(s):
    M = W.combined(s)
    sy = s['scale'][1] / 128
    y = M['V'][:, 1] * sy
    return int(round(-(y.min() + y.max()) / 2))


def image_metrics(im, erode_px=2):
    a = np.asarray(im).astype(float)
    m = W.mask_of(im)
    inner = RI.erode(m, erode_px)
    if inner.sum() < 20:
        inner = m
    if inner.sum() == 0:
        return dict(px=0, inner_px=0, detail=float('nan'), hf=float('nan'), crisp_px=float('nan'),
                    L5=float('nan'), L50=float('nan'), L95=float('nan'), empty=True)
    L = W.lstar(a)
    g = RI.sobel(L)
    hf = np.abs(L - RI.blur(L, 1.5))
    v = L[inner]
    out = dict(px=int(m.sum()), inner_px=int(inner.sum()), detail=float(g[inner].mean()),
               hf=float(hf[inner].mean()), crisp_px=float((g[inner] > 6).mean()),
               L5=float(np.percentile(v, 5)), L50=float(np.percentile(v, 50)), L95=float(np.percentile(v, 95)))
    for lo, hi in ((0, 15), (15, 35), (35, 60), (60, 80), (80, 101)):
        out[f'Lstar_{lo}_{hi}'] = float(((v >= lo) & (v < hi)).mean())
    return out


def one_x_target(s):
    M = W.combined(s)
    sx, sy = s['scale'][0] / 128, s['scale'][1] / 128
    V = M['V'].astype(float) * np.array([sx, sy, sx])
    h = np.ptp(V[:, 1]); w = max(np.ptp(V[:, 0]), np.ptp(V[:, 2]))
    ppu = 0.455 if s['cls'] in ('armour', 'weapon') else 0.26
    return max(12, int(round(ppu * max(h, w / 1.6))))


def run(keys):
    cams = json.loads(CAMS.read_text()) if CAMS.exists() else {}
    res_p = W.DATA / 'image.json'
    res = json.loads(res_p.read_text()) if res_p.exists() else {}
    for k in keys:
        t = time.time()
        s = W.load(k)
        dv, row = defs_for(s)
        aim = aim_of(s)
        pitch = 128 if s['cls'] in ('armour', 'weapon') else 150
        if k not in cams:
            def fit(yaw, z=900):
                im = None
                for _ in range(6):
                    im = R.render([dv['lit']], yaw=yaw, pitch=pitch, zoom=z, cell=CELL, aim=aim, rows=(row,))[0][0]
                    b = R.bbox([im])
                    if b is None:
                        z = int(z * 2); continue
                    clipped = b[0] <= 0 or b[1] <= 0 or b[2] >= CELL[0] or b[3] >= CELL[1]
                    r = max((b[2] - b[0]) / CELL[0], (b[3] - b[1]) / CELL[1])
                    if clipped:
                        z = int(z * 1.6); continue
                    if abs(r - 0.85) < 0.04:
                        break
                    z = max(ZMIN, int(z * r / 0.85))
                    if z == ZMIN:
                        im = R.render([dv['lit']], yaw=yaw, pitch=pitch, zoom=z, cell=CELL, aim=aim, rows=(row,))[0][0]
                        break
                return z, im
            z0, _ = fit(1792)
            areas = {}
            for yaw in (1792, 256, 1280, 768):
                im = R.render([dv['lit']], yaw=yaw, pitch=pitch, zoom=int(z0 * 1.6), cell=CELL, aim=aim, rows=(row,))[0][0]
                areas[yaw] = int(W.mask_of(im).sum())
            yaw = max(areas, key=lambda y: areas[y] * (1.15 if y == 1792 else 1.0))
            z, im = fit(yaw, z0)
            b = R.bbox([im]); size = max(b[2] - b[0], b[3] - b[1])
            t1 = one_x_target(s)
            cams[k] = dict(yaw=yaw, pitch=pitch, zoom=z, aim=aim, row=row, size3=int(size), t1=t1,
                           zoom1=int(round(z * size / t1)), areas=areas)
            W.jdump(CAMS, cams)
        c = cams[k]
        ims = R.render([dv['lit'], dv['unlit'], dv['grey']], yaw=c['yaw'], pitch=c['pitch'], zoom=c['zoom'],
                       cell=CELL, aim=c['aim'], rows=(c['row'],))
        cell1 = (max(40, 2 * c['t1']), max(40, 2 * c['t1']))
        one = R.render([dv['lit'], dv['unlit']], yaw=c['yaw'], pitch=c['pitch'], zoom=c['zoom1'], cell=cell1,
                       aim=c['aim'], rows=(c['row'],))
        out = {}
        for var, im in zip(('lit', 'unlit', 'grey'), (ims[0][0], ims[1][0], ims[2][0])):
            im.save(IMG / f'{k}_{var}.png'); out[var] = image_metrics(im)
        one[0][0].save(IMG / f'{k}_lit1x.png'); one[1][0].save(IMG / f'{k}_unlit1x.png')
        out['lit1x'] = image_metrics(one[0][0], erode_px=1)
        out['unlit1x'] = image_metrics(one[1][0], erode_px=1)
        res[k] = out
        W.jdump(res_p, res)
        print(f"{k:14s} yaw={c['yaw']} z={c['zoom']} t1={c['t1']} detail lit={out['lit']['detail']:.2f} "
              f"unlit={out['unlit']['detail']:.2f} grey={out['grey']['detail']:.2f} 1x={out['lit1x']['detail']:.2f} "
              f"{time.time() - t:.1f}s", flush=True)


if __name__ == '__main__':
    done = json.loads((W.DATA / 'image.json').read_text()) if (W.DATA / 'image.json').exists() else {}
    run(sys.argv[1:] or [k for k in W.REG if k not in done])
