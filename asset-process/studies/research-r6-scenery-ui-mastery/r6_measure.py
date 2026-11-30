"""r6_measure.py: R6 Part A measurements -> data/measure.json, data/measure.md.

    P r6_measure.py

For every subject (8 real architecture, 8 real organic, our Rift Obelisk, Solar Brazier and proof tree):
  env       research-environments-craft/env_study geometry(), paint(), lit() (read-only import), so the numbers sit on
            the same scale as ENV-CRAFT.md: folds, broad planes, concave share, painted ramps, lit L, light r2
  shading   flat-shaded face share (render type 1); split normal positions (one position, >1 vertex index)
  views     the unlit albedo (client palette) at the game pitch (31 deg) from 8 yaws (0..315 step 45), orthographic,
            same scale for all 8. Over the visible pixels: colours that cover >= 0.5% (the colours you SEE),
            near-black share (painted L < 16), dark share (L < 28: R2's exposed dark band), grey S=0 share,
            main-material tones (distinct L covering >= 3% of that material's visible pixels) and its L p10..p90
  bands     the front unlit view at pitch 0, yaw 0 and 90: per pixel row, the median painted L of the model; rows
            grouped into horizontal value bands (a new band where the median moves >= 8 L and holds >= 1.5% of
            the height); dark bands = bands at least 12 L under the model's median; base contrast = median L of the
            lowest 12% of the height minus the model median; base hue shift = circular hue distance of the base
            from the body (does the base change MATERIAL, e.g. sand or moss, or only value)
  silhouette pitch 0, 8 yaws: silhouette area min/max (angle constancy); per-row width ratio side/front over the upper
            70% of the height (median): 1.0 = the same from front and side, 0.2 = a slab seen edge-on
  profile   front silhouette half-width per row (game units); ledges = places the width jumps by >= 4% of the max
            width within 2% of the height (cornices, steps, carved notches in profile); taper = top-third width /
            bottom-third width (excluding the lowest 8%)
  organic   shells (connected pieces, welded by position), sunk depth, share of faces under y 6 (ground contact)
Numbers are cache-derived and stay on this machine. Analysis, not acceptance; every rule drawn from it is UNTESTED.
"""
import collections, json, math, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import r6lib as L  # noqa: E402

ES, G = L.ES, L.G


def env_numbers(s, g):
    m = s['m']
    V, Fall = g['V'], g['F']
    drawn, opaque = g['keep'], g['opaque']
    flat = (g['rt'] & 1) == 1
    geo = ES.geometry(V, Fall[drawn], g['colors'][drawn], s['size'], flat[drawn])
    sel = opaque if opaque.any() else drawn
    paint = ES.paint(V, Fall[sel], g['colors'][sel], g['tex'][sel], g['alpha'][sel])
    Vc = np.array(m['vertices'], float); Fc = np.array(m['faces'], int)
    _, _, aa = G.face_frame(V, Fall)
    selb = sel & (g['tex'] < 0)
    lit = ES.lit(Vc, Fc[selb], g['rt'][selb], g['colors'][selb], aa[selb], s['ambient'], s['contrast'])
    # split normals: positions carried by more than one vertex index (among drawn faces)
    used = np.unique(Fc[drawn])
    pos = collections.Counter(tuple(Vc[i]) for i in used)
    split = sum(1 for v in pos.values() if v > 1)
    return dict(geometry=geo, paint=paint, light=lit, flat_share=round(float(flat[drawn].mean()), 3),
                split_positions=int(split), faces_drawn=int(drawn.sum()), colours_all=int(len(set(g['colors'][sel].tolist()))))


def views(s, g):
    W = H = 420
    # one scale for all yaws: fit the largest projected extent
    ext = np.array(L.extent(s))
    sc = 0.9 * W / max(ext.max(), 1) / 1.2
    pix = []
    for yaw in range(0, 360, 45):
        r = L.raster(s, yaw, 31, W, H, frame=None if not pix else frame)
        if not pix:
            frame = r['frame']
        f = r['fid'][r['cover']]
        pix.append(f[f >= 0])
    f = np.concatenate(pix)
    textured_seen = float((np.asarray(g['tex'])[f] >= 0).mean())
    f = f[np.asarray(g['tex'])[f] < 0]
    col = np.asarray(g['colors'])[f]
    h, sat, l = L.hsl(col)
    n = len(col)
    cnt = collections.Counter(col.tolist())
    seen = [c for c, k in cnt.items() if k / n >= 0.005]
    fam = collections.Counter(zip((h // 4).tolist(), (sat >= 3).tolist()))
    main = max(fam, key=fam.get)
    sel = ((h // 4) == main[0]) & ((sat >= 3) == main[1])
    lc = collections.Counter(l[sel].tolist())
    tones = [v for v, k in lc.items() if k / sel.sum() >= 0.03]
    return dict(textured_seen=round(textured_seen, 3), colours_seen=len(seen), near_black=round(float((l < 16).mean()), 3), dark=round(float((l < 28).mean()), 3),
                grey_s0=round(float((sat == 0).mean()), 3), main_family=[int(main[0]) * 4, bool(main[1])],
                main_share=round(float(sel.mean()), 3), main_tones=len(tones),
                main_L_p10=float(np.percentile(l[sel], 10)), main_L_p90=float(np.percentile(l[sel], 90)))


def rows_profile(r, g, s):
    fid, cov = r['fid'], r['cover']
    Lp = (np.asarray(g['colors']) & 127).astype(float)
    Lp[np.asarray(g['tex']) >= 0] = np.nan          # textured: no painted L
    Hh = np.asarray(g['colors']) >> 10 & 63
    ys = np.nonzero(cov.any(1))[0]
    y0, y1 = ys.min(), ys.max()
    med, hue, width = [], [], []
    for y in range(y0, y1 + 1):
        f = fid[y][cov[y]]
        med.append(float(np.nanmedian(Lp[f])) if len(f) and not np.isnan(Lp[f]).all() else np.nan)
        hue.append(float(np.median(Hh[f])) if len(f) else np.nan)
        xs = np.nonzero(cov[y])[0]
        width.append((xs.max() - xs.min() + 1) if len(xs) else 0)
    return np.array(med), np.array(hue), np.array(width, float), (y0, y1)


def bands(med):
    n = len(med)
    minrun = max(2, int(0.015 * n))
    segs = []
    start, cur = 0, med[0]
    for i in range(1, n):
        if abs(med[i] - cur) >= 8:
            # require the new level to hold
            j = min(n, i + minrun)
            if np.all(np.abs(med[i:j] - med[i]) < 8):
                segs.append((start, i, cur)); start, cur = i, med[i]
    segs.append((start, n, cur))
    return segs


def profile(s, g):
    out = {}
    ext = np.array(L.extent(s))
    W, H = 300, 420
    frame = None
    widths = {}
    areas = []
    for yaw in range(0, 360, 45):
        r = L.raster(s, yaw, 0, W, H, frame=frame)
        if frame is None:
            frame = r['frame']
        areas.append(int(r['cover'].sum()))
        if yaw in (0, 90):
            med, hue, wid, (y0, y1) = rows_profile(r, g, s)
            widths[yaw] = wid
            if yaw == 0:
                sc = frame[2]
                n = len(med)
                bmed = float(np.nanmedian(med))
                segs = bands(np.nan_to_num(med[::-1], nan=bmed))      # bottom -> top
                dark = [sg for sg in segs if sg[2] <= bmed - 12]
                base = med[::-1][:max(1, int(0.12 * n))]
                bhue = hue[::-1][:max(1, int(0.12 * n))]
                body_h = float(np.nanmedian(hue))
                dh = abs(float(np.nanmedian(bhue)) - body_h); dh = min(dh, 64 - dh)
                halfw = wid[::-1] / sc / 2
                k = max(1, int(0.02 * n))
                jumps = np.abs(halfw[k:] - halfw[:-k]) >= 0.04 * halfw.max()
                ledges = int(np.sum(jumps[1:] & ~jumps[:-1]) + (1 if jumps[0] else 0))
                lo8 = int(0.08 * n)
                third = (n - lo8) // 3
                taper = float(np.mean(halfw[n - third:]) / max(np.mean(halfw[lo8:lo8 + third]), 1e-9))
                out.update(bands=len(segs), dark_bands=len(dark), base_contrast=round(float(np.nanmedian(base)) - bmed, 1),
                           base_hue_shift=round(dh, 1), ledges=ledges, taper=round(taper, 2),
                           band_levels=[round(float(x[2])) for x in segs][:24])
    a = np.array(areas, float)
    out['silhouette_constancy'] = round(float(a.min() / a.max()), 3)
    w0, w90 = widths[0], widths[90]
    n = min(len(w0), len(w90))
    upper = slice(0, int(0.7 * n))       # rows from the top
    rr = np.minimum(w0[upper], w90[upper]) / np.maximum(np.maximum(w0[upper], w90[upper]), 1)
    out['side_front_ratio_upper'] = round(float(np.median(rr)), 3)
    return out


def organic(s, g):
    V, F = g['V'], g['F'][g['keep']]
    key = {tuple(np.round(v, 1)): i for i, v in enumerate(V)}
    canon = np.array([key[tuple(np.round(v, 1))] for v in V])
    parent = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    for a, b, c in canon[F]:
        ra, rb, rc = find(a), find(b), find(c)
        parent[rb] = ra; parent[find(rc)] = ra
    shells = len({find(x) for x in canon[F].ravel()})
    lowy = V[np.unique(F)][:, 1]
    return dict(shells=shells, sunk=round(float(max(0, -lowy.min())), 1),
                low_face_share=round(float((V[F][:, :, 1].min(1) <= 6).mean()), 3))


def measure(key):
    s = L.subject(key)
    g = L.geo(s); s['_geo'] = g
    row = dict(key=key, label=s['label'], oid=s['oid'], ours=s['ours'], size=s['size'], ambient=s['ambient'],
               contrast=s['contrast'], anim=s['anim'], extent=[round(x) for x in L.extent(s)])
    row.update(env_numbers(s, g))
    row['views'] = views(s, g)
    row['profile'] = profile(s, g)
    row['organic'] = organic(s, g)
    return row


def main():
    keys = ['obelisk', 'brazier'] + [k for k, _, _ in L.ARCH] + ['tree'] + [k for k, _, _ in L.ORGANIC]
    if len(sys.argv) > 1:
        keys = sys.argv[1:]
    out = {}
    p = L.DATA / 'measure.json'
    if p.exists() and len(sys.argv) > 1:
        out = json.loads(p.read_text())
    for k in keys:
        out[k] = measure(k)
        r = out[k]
        print(f"{k:10s} tris {r['faces_drawn']:5d} flat {r['flat_share']:.2f} split {r['split_positions']:3d} "
              f"cols {r['colours_all']:3d}/seen {r['views']['colours_seen']:2d} dark {r['views']['dark']:.2f} "
              f"nb {r['views']['near_black']:.2f} s0 {r['views']['grey_s0']:.2f} tones {r['views']['main_tones']} | "
              f"bands {r['profile']['bands']} dark {r['profile']['dark_bands']} base {r['profile']['base_contrast']} "
              f"dh {r['profile']['base_hue_shift']} ledges {r['profile']['ledges']} sil {r['profile']['silhouette_constancy']} "
              f"side/front {r['profile']['side_front_ratio_upper']} | shells {r['organic']['shells']} "
              f"lit p50 {r['light']['lit_L_p50']} span {r['light']['lit_span']} r2L {r['light']['r2_light']} "
              f"concave {r['geometry']['folds_all']['concave']} broad {r['geometry']['broad_plane_share']}")
    p.write_text(json.dumps(out, indent=1, default=float))
    table(out)


def table(out):
    Ls = ['# R6 measurements (generated by r6_measure.py; UNTESTED analysis, cache-derived, private)', '',
          '| subject | tris | flat | split | colours all / seen | near-black / dark (seen) | S0 grey | main tones | '
          'bands / dark bands | base dL / dHue | ledges | taper | silhouette constancy | side/front upper | concave | '
          'broad planes | lit L p50 / span | light r2 | amb/con | shells |',
          '|' + '---|' * 20]
    for k, r in out.items():
        v, p, ge, li = r['views'], r['profile'], r['geometry'], r['light']
        Ls.append(f"| {r['label']} | {r['faces_drawn']} | {r['flat_share']:.2f} | {r['split_positions']} | "
                  f"{r['colours_all']} / {v['colours_seen']} | {v['near_black']:.2f} / {v['dark']:.2f} | {v['grey_s0']:.2f} | "
                  f"{v['main_tones']} | {p['bands']} / {p['dark_bands']} | {p['base_contrast']:+.0f} / {p['base_hue_shift']:.0f} | "
                  f"{p['ledges']} | {p['taper']:.2f} | {p['silhouette_constancy']:.2f} | {p['side_front_ratio_upper']:.2f} | "
                  f"{ge['folds_all']['concave']:.3f} | {ge['broad_plane_share']:.2f} | {li['lit_L_p50']:.0f} / {li['lit_span']:.0f} | "
                  f"{li['r2_light']:.2f} | {r['ambient']}/{r['contrast']} | {r['organic']['shells']} |")
    (L.DATA / 'measure.md').write_text('\n'.join(Ls) + '\n')


if __name__ == '__main__':
    main()
