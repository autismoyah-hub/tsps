"""surface_audit.py: W1-A surface / detail / palette audit for an OSRS model (real cache model or one of ours).
Venv Python 3.13 + numpy. No Blender needed for the measurements; `blender_audit()` at the bottom runs the same audit
on the evaluated triangles of a Blender object (bpy) so an author can call it from inside a build script.

Every threshold here is UNTESTED until the owner judges an asset built to it. The audit REPORTS; it never strips
colours, never merges plates and never vetoes a silhouette. Its job is to tell an author where a model sits in the
measured distribution of real 2017-2025 Jagex assets of the same class (data/norms.json, written by w1_report.py),
and which of its numbers fall outside the real p10..p90 band.

Usage (command line):
    python -I -B surface_audit.py MODEL.bin [--cls boss|armour|weapon|scenery] [--json OUT.json]
Library:
    from surface_audit import audit_model, audit_arrays, compare_to_norms
    rep = audit_model(decoded_model_dict)          # tools/osrscache.decode_model output (recolours applied)

Definitions (all area-weighted unless stated; "paint set" = opaque, untextured, drawn faces):
  palette   n_col distinct HSL16 words in the paint set; n_col95 colours covering 95% of paint area;
            families = greedy (hue +-2, sat +-2, all s0 one grey family) merge by area (R2/paint_study rule);
            tones_per_family (area-weighted mean count of distinct L in a family with >= 2% area);
            ramp = p5..p95 L span inside a family; step = median gap between a family's sorted distinct L.
  value     area share of painted L (0..127) in bins <=15 | 16-32 | 33-55 | 56-80 | >80; the same on SHOWN L
            (client light port, NPC/worn light) = what the light + paint actually draw.
  hue/sat   chromatic hue families >= 3% area, circular hue spread, mean S, share S>=4 ("loud"), share S=0;
            clash mass = area of a 2nd chromatic family >= 16 hue steps (90 deg) from the 1st (both sat >= 2).
  folds     every edge shared by two faces (welded by position): dihedral angle between face normals.
            fold fractions = edge-LENGTH share in [0,10) [10,35) [35,75] (75,180]; crease density =
            length of edges >= 35 deg / sqrt(total area) (scale free); convex vs concave by the face centroids.
  paint x geometry  colour-boundary density = length of edges whose two faces differ in colour / sqrt(area);
            boundary dL: length-weighted median |dL| across colour boundaries; micro share (|dL| 1..8) vs bold
            share (|dL| >= 20); coupling = share of crease length that is also a colour boundary.
            crevice dark / ridge light: painted L of the faces on concave (convex) creases minus the model median L.
  seams     faces >= 15 L darker than the area-weighted mean of their neighbours (dark framing lines / channels):
            area share, mean drop, median width (min altitude, game units), recess (mean signed offset of the
            seam face from its neighbours' planes, negative = sunk).
  relief    vertex displacement from an umbrella-Laplacian smoothed copy after 2 / 8 / 32 iterations, mean over
            vertices, as a fraction of the bbox diagonal (high / mid / low frequency relief) and in game units.
  topology  faces, slivers (longest edge / its height > 6), flat-shaded share, triangle area p90/p10.
"""
import json, math, sys
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True

BINS = [(0, 15), (16, 32), (33, 55), (56, 80), (81, 127)]
BIN_NAMES = ['deep<=15', 'dark16-32', 'mid33-55', 'light56-80', 'hot>80']


# ------------------------------------------------------------------------------------------------ helpers
def hsl_split(c):
    c = np.asarray(c, np.int64)
    return (c >> 10) & 63, (c >> 7) & 7, c & 127


def wq(x, w, q):
    x = np.asarray(x, float); w = np.asarray(w, float)
    if len(x) == 0 or w.sum() <= 0:
        return float('nan')
    o = np.argsort(x); x = x[o]; w = w[o]
    cw = np.cumsum(w)
    return float(np.interp(q * cw[-1], cw, x))


def materials(h, s, area):
    """greedy (hue, sat) merge by area: hue within 2, sat within 2, sat 0 = one grey family (R2 / paint_study rule)."""
    w = defaultdict(float)
    for hh, ss, a in zip(h, s, area):
        w[(int(hh), int(ss))] += a
    seeds, assign = [], {}
    for (hh, ss), _ in sorted(w.items(), key=lambda kv: -kv[1]):
        for k, (sh, s2) in enumerate(seeds):
            grey = ss == 0 and s2 == 0
            near = ss > 0 and s2 > 0 and abs(((hh - sh + 32) % 64) - 32) <= 2 and abs(ss - s2) <= 2
            if grey or near:
                assign[(hh, ss)] = k; break
        else:
            assign[(hh, ss)] = len(seeds); seeds.append((hh, ss))
    return np.array([assign[(int(a), int(b))] for a, b in zip(h, s)], int), seeds


def _tdiv(a, b):
    a = np.asarray(a, np.int64); b = np.asarray(b, np.int64)
    q = np.abs(a) // np.abs(b)
    return np.where((a < 0) ^ (b < 0), -q, q)


def shown_lightness(V, F, colors, rt, alpha, tex, ambient=64, contrast=850, direction=(-30, -50, -30)):
    """client light port (model_light.rs, as research-r2 r2lib.light): per-face mean shown L (2..126)."""
    V = np.asarray(V, np.int64); F = np.asarray(F, np.int64)
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    d, e = b - a, c - a
    n = np.stack([d[:, 1] * e[:, 2] - e[:, 1] * d[:, 2], d[:, 2] * e[:, 0] - e[:, 2] * d[:, 0],
                  d[:, 0] * e[:, 1] - e[:, 0] * d[:, 1]], 1).astype(np.int64)
    big = np.abs(n).max(1)
    for i in np.nonzero(big > 8192)[0]:
        while np.any(np.abs(n[i]) > 8192):
            n[i] >>= 1
    ln = np.maximum(np.sqrt((n * n).sum(1).astype(float)).astype(np.int64), 1)
    n = _tdiv(n * 256, ln[:, None])
    vn = np.zeros((len(V), 3), np.int64); vc = np.zeros(len(V), np.int64)
    sm = (np.asarray(rt) & 1) == 0
    for k in range(3):
        np.add.at(vn, F[sm, k], n[sm]); np.add.at(vc, F[sm, k], 1)
    D = np.array(direction, np.int64)
    length = int(math.sqrt(int((D * D).sum())))
    den = (contrast * length) >> 8
    br = np.zeros((len(F), 3))
    for k in range(3):
        v = F[:, k]
        br[:, k] = ambient + _tdiv((vn[v] * D).sum(1), den * np.maximum(vc[v], 1))
    fl = ~sm
    br[fl, :] = (ambient + _tdiv((n[fl] * D).sum(1), den + den // 2))[:, None]
    L = (np.asarray(colors, np.int64) & 127)[:, None]
    shown = np.clip((L * br.astype(np.int64)) >> 7, 2, 126).astype(float)
    return shown.mean(1)


# ------------------------------------------------------------------------------------------------ the audit
def audit_arrays(V, F, colors, rt=None, alpha=None, tex=None, prio=None, light=(64, 850), direction=(-30, -50, -30)):
    """V (n,3) int game units, F (m,3), colors packed HSL16 per face (recolours applied). Returns a flat dict."""
    V = np.asarray(V, np.int64); F = np.asarray(F, np.int64)
    m = len(F)
    colors = np.asarray(colors, np.int64)
    rt = np.zeros(m, int) if rt is None or len(rt) == 0 else np.asarray(rt, int)
    alpha = np.zeros(m, int) if alpha is None or len(alpha) == 0 else np.asarray(alpha, int)
    tex = -np.ones(m, int) if tex is None or len(tex) == 0 else np.asarray(tex, int)
    prio = np.zeros(m, int) if prio is None or len(prio) == 0 else np.asarray(prio, int)
    Vf = V.astype(float)
    a, b, c = Vf[F[:, 0]], Vf[F[:, 1]], Vf[F[:, 2]]
    cr = np.cross(b - a, c - a)
    area = np.linalg.norm(cr, axis=1) / 2
    nrm = cr / np.maximum(np.linalg.norm(cr, axis=1, keepdims=True), 1e-12)
    cen = (a + b + c) / 3
    hidden = (colors >= 65534) | (alpha >= 254) | ((rt & 3) >= 2) & (tex < 0)
    drawn = ~hidden & (area > 0)
    textured = drawn & (tex >= 0)
    transl = drawn & ~textured & (alpha > 0)
    paint = drawn & ~textured & (alpha == 0)
    out = dict(faces=int(m), verts=int(len(V)), drawn_faces=int(drawn.sum()))
    A = area[drawn].sum()
    out['area_total'] = float(A)
    out['bbox_diag'] = float(np.linalg.norm(np.ptp(Vf[np.unique(F[drawn])], 0))) if drawn.any() else 0.0
    out['textured_area'] = float(area[textured].sum() / max(A, 1e-9))
    out['textured_faces'] = int(textured.sum())
    out['texture_ids'] = sorted(set(int(t) for t in tex[textured]))
    out['translucent_area'] = float(area[transl].sum() / max(A, 1e-9))
    out['alpha_values'] = sorted(set(int(x) for x in alpha[drawn & (alpha > 0)]))
    out['priorities'] = sorted(set(int(x) for x in prio[drawn]))
    out['flat_share'] = float(((rt & 1) == 1)[paint].mean()) if paint.any() else 0.0
    # topology
    ed = np.stack([np.linalg.norm(b - a, axis=1), np.linalg.norm(c - b, axis=1), np.linalg.norm(a - c, axis=1)], 1)
    lmax = ed.max(1)
    hgt = 2 * area / np.maximum(lmax, 1e-9)
    out['sliver_share'] = float((lmax / np.maximum(hgt, 1e-9) > 6)[drawn].mean()) if drawn.any() else 0.0
    ar = area[drawn]
    out['tri_area_p90_p10'] = float(np.percentile(ar, 90) / max(np.percentile(ar, 10), 1e-6)) if len(ar) else 0
    out['tri_area_mean'] = float(ar.mean()) if len(ar) else 0
    # ---------------------------------------------------------------- palette (paint set)
    ap = area[paint]; cp = colors[paint]
    h, s, L = hsl_split(cp)
    Ap = ap.sum()
    out['paint_area_share'] = float(Ap / max(A, 1e-9))
    if Ap <= 0:
        return out
    uniq, inv = np.unique(cp, return_inverse=True)
    ca = np.bincount(inv, weights=ap)
    out['n_col'] = int(len(uniq))
    out['n_col_all'] = int(len(np.unique(colors[drawn & ~textured])))
    srt = np.sort(ca)[::-1] / Ap
    cs = np.cumsum(srt)
    out['n_col90'] = int(np.searchsorted(cs, 0.90) + 1)
    out['n_col95'] = int(np.searchsorted(cs, 0.95) + 1)
    out['n_col99'] = int(np.searchsorted(cs, 0.99) + 1)
    out['top_colour_share'] = float(srt[0])
    mat, seeds = materials(h, s, ap)
    fams = []
    for k, (hh, ss) in enumerate(seeds):
        sel = mat == k
        fa = ap[sel].sum() / Ap
        Ls = L[sel]
        dl = np.unique(Ls)
        steps = np.diff(dl)
        fams.append(dict(hue=int(hh), sat=int(ss), area=float(fa), tones=int(len(dl)),
                         ramp=float(wq(Ls, ap[sel], .95) - wq(Ls, ap[sel], .05)),
                         full_span=int(dl.max() - dl.min()),
                         step=float(np.median(steps)) if len(steps) else 0.0,
                         L_med=float(wq(Ls, ap[sel], .5)),
                         L_tones=[int(x) for x in dl]))
    fams.sort(key=lambda f: -f['area'])
    out['families'] = fams
    big = [f for f in fams if f['area'] >= 0.02]
    out['n_fam'] = int(len(big))
    out['n_fam5'] = int(sum(f['area'] >= 0.05 for f in fams))
    wsum = sum(f['area'] for f in big) or 1
    out['tones_per_fam'] = float(sum(f['tones'] * f['area'] for f in big) / wsum)
    out['tones_max'] = int(max((f['tones'] for f in big), default=0))
    out['ramp_mean'] = float(sum(f['ramp'] * f['area'] for f in big) / wsum)
    out['step_median'] = float(np.median([f['step'] for f in big if f['tones'] > 1])) if any(
        f['tones'] > 1 for f in big) else 0.0
    out['main_family_tones'] = int(fams[0]['tones'])
    out['main_family_ramp'] = float(fams[0]['ramp'])
    # value budgets: painted and shown
    shownL = shown_lightness(V, F, colors, rt, alpha, tex, light[0], light[1], direction)[paint]
    for nm, arr in (('val', L), ('shown', shownL)):
        for (lo, hi), bn in zip(BINS, BIN_NAMES):
            out[f'{nm}_{bn}'] = float(ap[(arr >= lo) & (arr <= hi)].sum() / Ap)
        out[f'{nm}_median'] = wq(arr, ap, .5)
        out[f'{nm}_p10'] = wq(arr, ap, .1)
        out[f'{nm}_p90'] = wq(arr, ap, .9)
    out['shown_std'] = float(np.sqrt(np.average((shownL - np.average(shownL, weights=ap)) ** 2, weights=ap)))
    out['val_std'] = float(np.sqrt(np.average((L - np.average(L, weights=ap)) ** 2, weights=ap)))
    # hue / saturation
    out['sat_mean'] = float(np.average(s, weights=ap))
    out['sat_zero_share'] = float(ap[s == 0].sum() / Ap)
    out['sat_loud_share'] = float(ap[s >= 4].sum() / Ap)
    out['sat_hist'] = [float(ap[s == k].sum() / Ap) for k in range(8)]
    chrom = [f for f in fams if f['sat'] > 0 and f['area'] >= 0.03]
    out['n_hue_fam'] = int(len(chrom))
    hf = defaultdict(float)
    for f in fams:
        if f['sat'] > 0:
            hf[f['hue']] += f['area']
    # circular hue spread (64 steps) over chromatic area
    if hf:
        th = np.array([k * 2 * math.pi / 64 for k in hf]); w = np.array(list(hf.values()))
        R_ = abs(np.sum(w * np.exp(1j * th))) / w.sum()
        out['hue_spread'] = float(math.sqrt(max(-2 * math.log(max(R_, 1e-9)), 0)) * 64 / (2 * math.pi))
        top = sorted(hf.items(), key=lambda kv: -kv[1])
        out['hue_dominant'] = int(top[0][0])
        out['chroma_area'] = float(sum(hf.values()))
        out['accent_area'] = float(sum(v for _, v in top[1:]))
        if len(top) > 1:
            d = abs(((top[1][0] - top[0][0] + 32) % 64) - 32)
            out['hue_dist_top2'] = int(d)
    else:
        out['hue_spread'] = 0.0; out['chroma_area'] = 0.0; out['accent_area'] = 0.0
    # clash mass: area of the 2nd chromatic family (sat >= 2, >= 3% area) when it sits >= 16 hue steps (90 deg)
    # from the largest chromatic family. Real p90 ~0.10; every judged winner of ours 0.00 (data/palette.json).
    ch = sorted([f for f in fams if f['sat'] >= 2], key=lambda f: -f['area'])
    out['clash_mass'] = 0.0
    for f in ch[1:]:
        if abs(((f['hue'] - ch[0]['hue'] + 32) % 64) - 32) >= 16 and f['area'] >= 0.03:
            out['clash_mass'] = float(f['area']); break
    # ---------------------------------------------------------------- edges, folds, paint x geometry
    key = {}
    pid = np.array([key.setdefault(tuple(p), len(key)) for p in V.tolist()])
    edges = defaultdict(list)
    for i in np.nonzero(drawn & ~transl)[0]:
        f = F[i]
        for u, v in ((0, 1), (1, 2), (2, 0)):
            p, q = pid[f[u]], pid[f[v]]
            if p != q:
                edges[(min(p, q), max(p, q))].append(i)
    P = np.zeros((len(key), 3))
    for i in range(len(V)):
        P[pid[i]] = Vf[i]
    ea, eb, elen = [], [], []
    for (p, q), fs in edges.items():
        if len(fs) == 2:
            ea.append(fs[0]); eb.append(fs[1]); elen.append(np.linalg.norm(P[p] - P[q]))
    ea = np.array(ea, int); eb = np.array(eb, int); elen = np.array(elen)
    sq = math.sqrt(max(area[drawn & ~transl].sum(), 1e-9))
    if len(ea):
        cosang = np.clip((nrm[ea] * nrm[eb]).sum(1), -1, 1)
        ang = np.degrees(np.arccos(cosang))
        convex = ((cen[eb] - cen[ea]) * nrm[ea]).sum(1) < 0
        Lt = elen.sum()
        for nm, lo, hi in (('fold_smooth', 0, 10), ('fold_soft', 10, 35), ('fold_crisp', 35, 75.0001), ('fold_hard', 75.0001, 181)):
            out[nm] = float(elen[(ang >= lo) & (ang < hi)].sum() / Lt)
        cre = ang >= 35
        out['crease_density'] = float(elen[cre].sum() / sq)
        out['crisp_density'] = float(elen[(ang >= 35) & (ang <= 75)].sum() / sq)
        out['edge_len_density'] = float(Lt / sq)
        out['concave_share_of_creases'] = float(elen[cre & ~convex].sum() / max(elen[cre].sum(), 1e-9))
        out['normal_variation'] = float(np.average(ang, weights=elen))
        # paint relations on edges between two paint faces
        both = paint[ea] & paint[eb]
        La = colors[ea] & 127; Lb = colors[eb] & 127
        diff = (colors[ea] != colors[eb]) & both
        dL = np.abs(La - Lb)
        out['colour_boundary_density'] = float(elen[diff].sum() / sq)
        if diff.any():
            out['boundary_dL_median'] = wq(dL[diff], elen[diff], .5)
            bl = elen[diff].sum()
            out['boundary_micro_share'] = float(elen[diff & (dL >= 1) & (dL <= 8)].sum() / bl)
            out['boundary_bold_share'] = float(elen[diff & (dL >= 20)].sum() / bl)
            out['boundary_hue_change_share'] = float(elen[diff & (((colors[ea] >> 7) != (colors[eb] >> 7)))].sum() / bl)
            out['boundary_on_fold_share'] = float(elen[diff & (ang >= 20)].sum() / bl)
        out['crease_painted_share'] = float(elen[cre & diff].sum() / max(elen[cre & both].sum(), 1e-9))
        Lmed = wq(L, ap, .5)
        cc = cre & both & ~convex; cv = cre & both & convex
        out['crevice_dL'] = float(np.average(np.minimum(La, Lb)[cc] - Lmed, weights=elen[cc])) if cc.any() else float('nan')
        out['ridge_dL'] = float(np.average(np.maximum(La, Lb)[cv] - Lmed, weights=elen[cv])) if cv.any() else float('nan')
        # seams: faces darker than their neighbours by >= 15
        nb = defaultdict(list)
        for x, y_, l_ in zip(ea, eb, elen):
            nb[x].append(y_); nb[y_].append(x)
        Lall = colors & 127
        seam, drop, width, recess = [], [], [], []
        for i in np.nonzero(paint)[0]:
            js = [j for j in nb.get(i, []) if paint[j]]
            if not js:
                continue
            wj = area[js]
            mL = np.average(Lall[js], weights=wj + 1e-9)
            if mL - Lall[i] >= 15:
                seam.append(i); drop.append(mL - Lall[i]); width.append(hgt[i])
                recess.append(float(np.mean([((cen[i] - cen[j]) * nrm[j]).sum() for j in js])))
        out['seam_area_share'] = float(area[seam].sum() / Ap) if seam else 0.0
        out['seam_face_share'] = float(len(seam) / max(paint.sum(), 1))
        out['seam_drop_mean'] = float(np.mean(drop)) if seam else 0.0
        out['seam_width_median'] = float(np.median(width)) if seam else 0.0
        out['seam_width_rel'] = float(np.median(width) / max(out['bbox_diag'], 1e-9)) if seam else 0.0
        out['seam_recess_mean'] = float(np.mean(recess)) if seam else 0.0
        out['seam_recessed_share'] = float(np.mean(np.array(recess) < -0.5)) if seam else 0.0
        out['seam_density'] = float(math.sqrt(area[seam].sum()) / sq * len(seam) ** 0.5) if seam else 0.0
    # ---------------------------------------------------------------- relief spectrum (Laplacian residuals)
    used = np.unique(pid[np.unique(F[drawn & ~transl])])
    nbv = defaultdict(set)
    for (p, q) in edges:
        nbv[p].add(q); nbv[q].add(p)
    idx = {p: k for k, p in enumerate(used)}
    rows, cols = [], []
    for p in used:
        for q in nbv.get(p, ()):
            if q in idx:
                rows.append(idx[p]); cols.append(idx[q])
    X0 = P[used].copy()
    if len(rows):
        rows = np.array(rows); cols = np.array(cols)
        deg = np.bincount(rows, minlength=len(used)).astype(float)
        X = X0.copy(); res = {}
        for it in range(1, 33):
            S = np.zeros_like(X)
            np.add.at(S, rows, X[cols])
            avg = np.where(deg[:, None] > 0, S / np.maximum(deg[:, None], 1), X)
            X = 0.5 * X + 0.5 * avg
            if it in (2, 8, 32):
                res[it] = float(np.linalg.norm(X0 - X, axis=1).mean())
        dg = max(out['bbox_diag'], 1e-9)
        out['relief2'] = res[2] / dg; out['relief8'] = res[8] / dg; out['relief32'] = res[32] / dg
        out['relief2_u'] = res[2]; out['relief8_u'] = res[8]
        out['relief_hi_share'] = res[2] / max(res[32], 1e-9)
    return out


def audit_model(m, light=(64, 850), direction=(-30, -50, -30)):
    """m: osrscache.decode_model dict (or an r2lib.combined dict with V/F/colors/rt/alpha/tex/prio).
    light = (64 + ambient, 850 + 5 * contrast) for NPCs / worn items; scenery: (64 + a, 768 + 5 * c), (-50, -10, -50)."""
    if 'V' in m and 'F' in m:
        return audit_arrays(m['V'], m['F'], m['colors'], m.get('rt'), m.get('alpha'), m.get('tex'), m.get('prio'),
                            light, direction)
    return audit_arrays(m['vertices'], m['faces'], m['colors'], m.get('render_types'), m.get('alpha'),
                        m.get('face_textures'), m.get('priorities'), light, direction)


# ------------------------------------------------------------------------------------------------ norms
KEY_METRICS = [
    # (metric, plain meaning, direction-of-concern)  direction: 'low' = being below p10 is the concern, 'high' above p90, 'both'
    ('n_col', 'distinct paint colours', 'low'),
    ('tones_per_fam', 'tones per material family', 'low'),
    ('ramp_mean', 'L ramp span per family', 'low'),
    ('n_hue_fam', 'chromatic hue families >=3%', 'high'),
    ('clash_mass', 'complementary clash mass', 'high'),
    ('hue_spread', 'hue spread (HSL16 steps)', 'high'),
    ('sat_loud_share', 'area at saturation >= 4', 'high'),
    ('val_deep<=15', 'painted area L<=15', 'low'),
    ('val_light56-80', 'painted area L56-80', 'low'),
    ('shown_std', 'spread of shown lightness', 'low'),
    ('crease_density', 'fold-line (>=35deg) density', 'low'),
    ('crisp_density', 'crisp fold (35-75deg) density', 'low'),
    ('colour_boundary_density', 'colour-boundary line density', 'low'),
    ('boundary_micro_share', 'micro-tonal boundaries share', 'both'),
    ('seam_area_share', 'dark seam / framing area', 'low'),
    ('relief2', 'high-frequency relief', 'low'),
    ('relief8', 'mid-frequency relief', 'low'),
    ('sliver_share', 'sliver triangles', 'high'),
    ('flat_share', 'flat-shaded faces', 'high'),
]


def compare_to_norms(rep, cls, norms_path=HERE / 'data' / 'norms.json'):
    """list of (metric, value, p10, p50, p90, flag) against the real distribution for the class."""
    nm = json.loads(Path(norms_path).read_text())[cls]
    out = []
    for k, label, d in KEY_METRICS:
        if k not in rep or k not in nm:
            continue
        v = rep[k]; p10, p50, p90 = nm[k]['p10'], nm[k]['p50'], nm[k]['p90']
        flag = ''
        if d in ('low', 'both') and v < p10:
            flag = 'BELOW real p10'
        if d in ('high', 'both') and v > p90:
            flag = 'ABOVE real p90'
        out.append((k, label, v, p10, p50, p90, flag))
    return out


def blender_audit(obj, cls='boss'):
    """Inside Blender: audit the evaluated mesh of `obj`. Colours from a face attribute named 'hsl16' (INT, FACE)
    if present, else 0. Coordinates are taken as Blender units = game units, z-up converted to y-down."""
    import bpy  # noqa
    dg = bpy.context.evaluated_depsgraph_get()
    me = obj.evaluated_get(dg).to_mesh()
    me.calc_loop_triangles()
    V = np.array([(v.co.x, -v.co.z, v.co.y) for v in me.vertices]).round().astype(np.int64)
    F = np.array([t.vertices[:] for t in me.loop_triangles], np.int64)
    att = me.attributes.get('hsl16')
    cols = np.array([att.data[t.polygon_index].value if att else 0 for t in me.loop_triangles], np.int64)
    rt = np.array([0 if me.polygons[t.polygon_index].use_smooth else 1 for t in me.loop_triangles])
    rep = audit_arrays(V, F, cols, rt)
    obj.evaluated_get(dg).to_mesh_clear()
    return rep, compare_to_norms(rep, cls)


if __name__ == '__main__':
    import argparse
    sys.path.insert(0, str(HERE.parents[1] / 'tools'))
    import osrscache as OC
    ap_ = argparse.ArgumentParser()
    ap_.add_argument('model'); ap_.add_argument('--cls', default='boss'); ap_.add_argument('--json')
    a_ = ap_.parse_args()
    m = OC.decode_model(Path(a_.model).read_bytes())
    rep = audit_model(m)
    for k, label, v, p10, p50, p90, flag in compare_to_norms(rep, a_.cls):
        print(f'{label:34s} {v:9.3f}   real {a_.cls} p10 {p10:8.3f}  p50 {p50:8.3f}  p90 {p90:8.3f}  {flag}')
    if a_.json:
        Path(a_.json).write_text(json.dumps(rep, indent=1, default=float))
