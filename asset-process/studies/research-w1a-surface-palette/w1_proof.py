"""w1_proof.py: the controlled single-variable proof (Part 4).  Venv Python; real client renderer.

QUESTION: does replacing our flat, coarsely-stepped plate paint with the micro-tonal ramp STRUCTURE measured on
real Jagex bosses (coherent per-plate ramps, ~3 L steps, not light-baked) make Vaelgor v2 / Kaelith v4 read as
"textured, crisp and deep" -- with NOTHING else changed?

Variable changed: per-face L inside each existing colour plate (ONLY the colour stream's lightness bits).
Held fixed: geometry, face order, render types, priorities, alpha, labels, every face's HUE and SATURATION, every
plate's area-weighted mean L (+-1), emissive / eye / tooth plates (L >= 85 or < 6 faces), translucent faces.
Byte check: every changed byte lies in the colour stream; the decoded geometry and all other streams are identical.

Recipe "plate ramp" (UNTESTED, authored from the measurements in data/measure.json, ramps.json, cues.json):
  1. plate = connected faces sharing one exact HSL word (welded-position adjacency).
  2. along the plate's principal axis (area-weighted PCA of face centres), a linear ramp t in [-1, 1];
     the end nearer the model's centre is the DARK end (root dark -> tip light). Design choice, not measured: real
     ramps follow no single global cue (cues.json: all median |r| < 0.15).
  3. delta L = round(t * A / STEP) * STEP with STEP = 3 (real boss median step 4.0, p10 2.85) and amplitude
     A = clip(2 + plate_extent / 18, 3, 9) -> 3 to 7 tones per plate.
  4. faces in a concave crease (mean signed dihedral to neighbours > 25 deg) one STEP darker (crevice dL real p50 -2.9).
  5. shift the plate (in whole STEPs) so its area-weighted mean L is unchanged to within STEP/2; snap every L to
     the FAMILY grid (darkest original tone of that hue/sat + k * STEP) so tones are shared between plates; clamp.
variants:  A shipped | B plate-ramp (THE proof) | C palette-only (see PALETTES; hue/sat remap, L kept) | D = B + C
           E value-architecture only: hue/sat kept, each family's L range linearly remapped into the measured
             dark-theme budget (VALUES; body to the L 6-34 band like Kragox / Yama / Doom, accents kept bright)
           F = E + C (value architecture + analogous palette): the full "archetype" repaint, two variables
usage: python -I -B w1_proof.py build | render | measure
"""
import json, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
from PIL import Image
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import w1lib as W
import surface_audit as SA
R = W.R
OUT = HERE / 'proof'; OUT.mkdir(exist_ok=True)
IMG = W.WORK / 'proof-img'; IMG.mkdir(exist_ok=True)
SUBJ = ['vaelgor2', 'kaelith4']
VARS = 'ABCDEF'
STEP = 4            # real boss median L step 4.0 (data/norms.json)

# palette-only remap (variant C): (hue, sat) -> (hue, sat) per source family, L untouched. From Part 2 archetypes.
PALETTES = {
    # Vaelgor v2: saturated blue membrane (h40 s2) + bone (h8 s2) + orange (h4 s6) + amber eye (h7 s7)
    # -> "Volcanic / Obsidian" archetype (Kragox, Yama, Doom): warm-tinted near-neutral body, bone, ember accent
    'vaelgor2': {(40, 2): (62, 1), (8, 2): (7, 2), (4, 6): (5, 6), (7, 7): (7, 7)},
    # Kaelith v4: indigo (h41 s2), magenta (h58 s5), steel (h5 s2), gold (h6 s5)
    # -> "Crimson / aged bronze" archetype (Oathplate, Sol, Branda): warm tinted steel, oxblood accent, restrained gold
    'kaelith4': {(41, 2): (0, 1), (58, 5): (1, 4), (5, 2): (6, 1), (6, 5): (7, 4), (9, 6): (9, 6)},
}


# value-architecture remap (variant E): (hue, sat) family -> (L_lo, L_hi) for its darkest..lightest original tone
VALUES = {
    'vaelgor2': {(40, 2): (6, 34), (8, 2): (52, 76), (4, 6): (40, 72), (7, 7): (83, 90)},
    'kaelith4': {(41, 2): (8, 36), (58, 5): (8, 26), (5, 2): (16, 56), (6, 5): (44, 86), (9, 6): (109, 109)},
}


def value_arch(s, cols):
    mp = VALUES[s['key']]
    M = W.combined(s)
    h, sat, L = SA.hsl_split(cols)
    paint = (M['tex'] < 0) & (cols < 65534)
    out = cols.copy()
    rng = {}
    for i in np.nonzero(paint)[0]:
        kk = (int(h[i]), int(sat[i])); lo, hi = rng.get(kk, (999, -1)); rng[kk] = (min(lo, L[i]), max(hi, L[i]))
    for i in np.nonzero(paint)[0]:
        kk = (int(h[i]), int(sat[i]))
        best = min(mp, key=lambda kv: (abs(((kk[0] - kv[0] + 32) % 64) - 32) + 3 * abs(kk[1] - kv[1])))
        if abs(((kk[0] - best[0] + 32) % 64) - 32) > 3 or abs(kk[1] - best[1]) > 2:
            continue
        lo, hi = rng[kk]; tlo, thi = mp[best]
        f = 0.5 if hi == lo else (L[i] - lo) / (hi - lo)
        out[i] = W.hsl_pack(h[i], sat[i], int(round(tlo + f * (thi - tlo))))
    return out


def mesh(s):
    M = W.combined(s)
    V = M['V'].astype(float); F = M['F']
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    cr = np.cross(b - a, c - a); area = np.linalg.norm(cr, axis=1) / 2
    n = cr / np.maximum(np.linalg.norm(cr, axis=1, keepdims=True), 1e-12)
    cen = (a + b + c) / 3
    kk = {}; pid = np.array([kk.setdefault(tuple(p), len(kk)) for p in M['V'].tolist()])
    ed = defaultdict(list)
    for i, f in enumerate(F):
        for u, v in ((0, 1), (1, 2), (2, 0)):
            p, q = pid[f[u]], pid[f[v]]; ed[(min(p, q), max(p, q))].append(i)
    nb = defaultdict(list)
    for fs in ed.values():
        if len(fs) == 2:
            nb[fs[0]].append(fs[1]); nb[fs[1]].append(fs[0])
    return M, area, n, cen, nb


def plate_ramp(s):
    M, area, n, cen, nb = mesh(s)
    col = M['colors'].copy()
    h, sat, L = SA.hsl_split(col)
    paint = (M['tex'] < 0) & (M['alpha'] == 0) & (col < 65534) & (area > 0)
    centre = np.average(cen[paint], axis=0, weights=area[paint])
    plate = -np.ones(len(col), int); k = 0
    for i in np.nonzero(paint)[0]:
        if plate[i] >= 0: continue
        plate[i] = k; st = [i]
        while st:
            x = st.pop()
            for j in nb[x]:
                if plate[j] < 0 and paint[j] and col[j] == col[i]:
                    plate[j] = k; st.append(j)
        k += 1
    conc = np.zeros(len(col))
    for i in np.nonzero(paint)[0]:
        js = nb[i]
        if js:
            conc[i] = np.mean([np.sign(((cen[j] - cen[i]) * n[i]).sum()) *
                               np.degrees(np.arccos(np.clip((n[i] * n[j]).sum(), -1, 1))) for j in js])
    newL = L.astype(float).copy()
    grid0 = {}
    for i in np.nonzero(paint)[0]:
        kk = (int(h[i]), int(sat[i])); grid0[kk] = min(grid0.get(kk, 999), int(L[i]))
    info = dict(plates=int(k), ramped=0)
    for p in range(k):
        sel = np.nonzero(plate == p)[0]
        if len(sel) < 6 or L[sel[0]] >= 85:
            continue
        w = area[sel] + 1e-9
        X = cen[sel]; mu = np.average(X, axis=0, weights=w)
        C = np.cov((X - mu).T, aweights=w)
        ax = np.linalg.eigh(C)[1][:, -1]
        t = (X - mu) @ ax
        if np.dot(centre - mu, ax) > 0:       # the end nearer the model centre is dark
            t = -t
        ext = np.ptp(t)
        t = 2 * (t - t.min()) / max(ext, 1e-9) - 1
        A = float(np.clip(2 + ext / 18, 4, 8))
        d = np.round(t * A / STEP) * STEP
        d[conc[sel] > 25] -= STEP
        base = L[sel[0]]
        Lp = base + d
        Lp += STEP * round((base - np.average(Lp, weights=w)) / STEP)   # keep the plate's mean (whole steps)
        g0 = grid0[(int(h[sel[0]]), int(sat[sel[0]]))]
        Lp = g0 + np.round((Lp - g0) / STEP) * STEP                        # shared family grid
        newL[sel] = np.clip(Lp, 2, 126)
        info['ramped'] += 1
    out = (col & ~127) | newL.astype(np.int64)
    out[~paint] = col[~paint]
    return out, info


def palette_only(s, cols):
    mp = PALETTES[s['key']]
    h, sat, L = SA.hsl_split(cols)
    out = cols.copy()
    paint = (W.combined(s)['tex'] < 0) & (cols < 65534)
    for i in np.nonzero(paint)[0]:
        # nearest source family key
        best = min(mp, key=lambda kv: (abs(((int(h[i]) - kv[0] + 32) % 64) - 32) + 3 * abs(int(sat[i]) - kv[1])))
        if abs(((int(h[i]) - best[0] + 32) % 64) - 32) <= 3 and abs(int(sat[i]) - best[1]) <= 2:
            nh, ns = mp[best]
            out[i] = W.hsl_pack(nh, ns, L[i])
    return out


def build():
    rep = {}
    for key in SUBJ:
        s = W.load(key)
        M = W.combined(s)
        A_ = M['colors'].copy()
        B_, info = plate_ramp(s)
        C_ = palette_only(s, A_)
        D_ = palette_only(s, B_)
        E_ = value_arch(s, A_)
        F_ = palette_only(s, E_)
        rep[key] = dict(info=info, variants={})
        for nm, cols in (('A', A_), ('B', B_), ('C', C_), ('D', D_), ('E', E_), ('F', F_)):
            data = s['datas'][0]
            nb = R.patch(data, colors=[int(x) for x in cols])
            f = OUT / f'{key}-{nm}.bin'; f.write_bytes(nb)
            # byte audit: only colour-stream bytes may differ
            st = R.streams(data); cs, cn = st['color']
            diff = [i for i in range(len(data)) if data[i] != nb[i]]
            outside = [i for i in diff if not (cs <= i < cs + cn)]
            m0 = W.OC.decode_model(data); m1 = W.OC.decode_model(nb)
            same = all(m0[k] == m1[k] for k in ('vertices', 'faces', 'render_types', 'priorities', 'alpha',
                                                  'face_textures', 'vertex_skins', 'face_skins'))
            h0, s0, _ = SA.hsl_split(np.array(m0['colors'])); h1, s1, _ = SA.hsl_split(np.array(m1['colors']))
            rep[key]['variants'][nm] = dict(file=str(f), changed_bytes=len(diff), outside_colour_stream=len(outside),
                                           other_streams_identical=bool(same),
                                           hue_sat_unchanged=bool((h0 == h1).all() and (s0 == s1).all()))
            print(key, nm, rep[key]['variants'][nm])
    W.jdump(OUT / 'build.json', rep)


def defs(key, nm, unlit=False):
    s = W.load(key)
    f = OUT / f'{key}-{nm}.bin'
    d = W.WORK / 'defs' / 'proof'; d.mkdir(parents=True, exist_ok=True)
    return str(R.write_def(d / f'{key}-{nm}{"-u" if unlit else ""}.def', [f], ambient=64 if unlit else 0,
                           contrast=400000 if unlit else 0, scale=tuple(s['scale']), name=f'{key}-{nm}',
                           extra=['zbuffer=1']))


def render():
    cams = json.loads((W.DATA / 'cams.json').read_text())
    for key in SUBJ:
        c = cams[key]
        # three views: board camera 3x, a second yaw 3x, game 1x
        ents = [defs(key, nm) for nm in VARS]
        for tag, yaw, zoom, cell in (('3x', c['yaw'], c['zoom'], (400, 400)),
                                     ('3x-b', (c['yaw'] + 1024) % 2048, c['zoom'], (400, 400)),
                                     ('1x', c['yaw'], c['zoom1'], (c['t1'] + 24, c['t1'] + 24))):
            ims = R.render(ents, yaw=yaw, pitch=c['pitch'], zoom=zoom, cell=cell, aim=c['aim'], rows=('bind',))
            for nm, im in zip(VARS, ims):
                im[0].save(IMG / f'{key}-{nm}-{tag}.png')
        ims = R.render([defs(key, nm, True) for nm in VARS], yaw=c['yaw'], pitch=c['pitch'], zoom=c['zoom'],
                       cell=(400, 400), aim=c['aim'], rows=('bind',))
        for nm, im in zip(VARS, ims):
            im[0].save(IMG / f'{key}-{nm}-unlit.png')
    print('rendered')


def measure():
    sys.path.insert(0, str(HERE))
    import w1_render as WR
    out = {}
    for key in SUBJ:
        s = W.load(key)
        for nm in VARS:
            m = W.OC.decode_model((OUT / f'{key}-{nm}.bin').read_bytes())
            rep = SA.audit_model(m)
            img = WR.image_metrics(Image.open(IMG / f'{key}-{nm}-3x.png'))
            img1 = WR.image_metrics(Image.open(IMG / f'{key}-{nm}-1x.png'), erode_px=1)
            keep = {k: rep.get(k) for k in ('n_col', 'n_col95', 'tones_per_fam', 'tones_max', 'step_median',
                                            'boundary_micro_share', 'boundary_bold_share', 'colour_boundary_density',
                                            'crevice_dL', 'ridge_dL', 'seam_area_share', 'val_deep<=15',
                                            'val_light56-80', 'shown_std', 'sat_mean', 'sat_loud_share', 'n_hue_fam')}
            keep.update({f'img3_{k}': v for k, v in img.items() if k in ('detail', 'hf', 'crisp_px')})
            keep.update({f'img1_{k}': v for k, v in img1.items() if k in ('detail', 'hf', 'crisp_px')})
            out[f'{key}-{nm}'] = keep
            print(key, nm, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in keep.items()})
    W.jdump(OUT / 'measure.json', out)


if __name__ == '__main__':
    {'build': build, 'render': render, 'measure': measure}[sys.argv[1]]()
