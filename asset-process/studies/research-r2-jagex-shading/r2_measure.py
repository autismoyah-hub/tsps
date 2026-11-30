"""r2_measure.py: face-by-face and normal-by-normal measures of real Jagex surface craft vs our Sitting-i builds.

    P r2_measure.py            -> data/measure.json and printed tables (P = venv python -I -B)

Deliberately NOT the PAINT-STUDY global histograms (lightness span, flat-area change share). These measure STRUCTURE:
  normals   flat-shaded share; split-normal (duplicate position) share; Gouraud range inside a face (client light port)
  paint     spatial coherence of the painted lightness over the surface graph (Moran's I), speckle (single-face islands),
            same-colour patch size, roughness ratio (neighbour |dL| / random-pair |dL|), how much of L a smooth
            low-order field of position+normal explains (R2), whether paint changes sit on geometric features
  value     how the SHOWN lightness splits into painted L and engine brightness (log-variance shares), per face and
            within faces (Gouraud gradient)
  facets    faces per model-height^2, median edge length / height, thin-strip share (bevel bands)
  hue       H and S along the lightness ramp of each main material (shadow -> highlight trajectories)
All on drawn opaque untextured faces; area-weighted where it says so. Cache coordinates (y down).
"""
import json, math, sys
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import r2lib as R


def materials(h, s, area):
    """greedy (hue, sat) merge by area: hue within 2, sat within 2, sat 0 = one grey family (paint_study.py rule)."""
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


def geometry(M):
    V = M['V'].astype(float); F = M['F']
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    cr = np.cross(b - a, c - a)
    area = np.linalg.norm(cr, axis=1) / 2
    n = cr / np.maximum(np.linalg.norm(cr, axis=1, keepdims=True), 1e-12)
    cen = (a + b + c) / 3
    # adjacency by welded POSITION (what the eye sees), edge -> faces
    key = {}
    pid = np.array([key.setdefault(tuple(p), len(key)) for p in M['V'].tolist()])
    edges = defaultdict(list)
    for i, f in enumerate(F):
        for u, v in ((0, 1), (1, 2), (2, 0)):
            p, q = pid[f[u]], pid[f[v]]
            edges[(min(p, q), max(p, q))].append(i)
    fa, fb, ln, dih, vi = [], [], [], [], []
    for (p, q), fs in edges.items():
        if len(fs) < 2:
            continue
        L = np.linalg.norm(V[np.where(pid == p)[0][0]] - V[np.where(pid == q)[0][0]]) if False else None
        for x in range(len(fs)):
            for y in range(x + 1, len(fs)):
                fa.append(fs[x]); fb.append(fs[y]); vi.append((p, q))
    fa = np.array(fa, int); fb = np.array(fb, int)
    # edge length from the first vertex index of each position
    first = {}
    for i, p in enumerate(pid):
        first.setdefault(p, i)
    P = np.array([V[first[p]] for p, _ in vi]) if vi else np.zeros((0, 3))
    Q = np.array([V[first[q]] for _, q in vi]) if vi else np.zeros((0, 3))
    ln = np.linalg.norm(P - Q, axis=1)
    cosang = np.clip((n[fa] * n[fb]).sum(1), -1, 1)
    ang = np.degrees(np.arccos(cosang))
    convex = ((cen[fb] - cen[fa]) * n[fa]).sum(1) < 0
    dih = np.where(convex, ang, -ang)            # + ridge, - crease
    # split normals: same position, different vertex index, both used by smooth faces
    used = np.zeros(len(V), bool); used[F[M['rt'] == 0].ravel()] = True
    cnt = defaultdict(int)
    for i in np.where(used)[0]:
        cnt[pid[i]] += 1
    split_pos = sum(1 for v in cnt.values() if v > 1)
    # face thinness: shortest altitude / longest edge (bevel strips are thin)
    e0 = np.linalg.norm(b - a, axis=1); e1 = np.linalg.norm(c - b, axis=1); e2 = np.linalg.norm(a - c, axis=1)
    emax = np.maximum(np.maximum(e0, e1), e2)
    alt = 2 * area / np.maximum(emax, 1e-9)
    thin = alt / np.maximum(emax, 1e-9)
    return dict(area=area, n=n, cen=cen, fa=fa, fb=fb, ln=ln, dih=dih, pid=pid, split_pos=split_pos,
                used_pos=len(cnt), emax=emax, alt=alt, thin=thin, elen=np.concatenate([e0, e1, e2]))


def wq(x, w, q):
    o = np.argsort(x); x = np.asarray(x)[o]; w = np.asarray(w)[o]
    cw = np.cumsum(w); return float(np.interp(q * cw[-1], cw, x)) if len(x) else float('nan')


def moran(x, fa, fb, wts):
    if len(x) < 3 or len(fa) == 0:
        return float('nan')
    d = x - x.mean()
    den = (d * d).sum()
    if den == 0:
        return float('nan')
    return float(len(x) / wts.sum() * (wts * d[fa] * d[fb]).sum() / den)


def smooth_r2(L, cen, n, w):
    """area-weighted R2 of L on a smooth low-order field: quadratic in normalised position + normal components."""
    c = (cen - cen.mean(0)) / max(cen.std(0).max(), 1e-9)
    X = np.column_stack([np.ones(len(L)), c, c ** 2, c[:, 0] * c[:, 1], c[:, 0] * c[:, 2], c[:, 1] * c[:, 2], n])
    W = np.sqrt(w)
    beta, *_ = np.linalg.lstsq(X * W[:, None], L * W, rcond=None)
    res = L - X @ beta
    tot = (w * (L - np.average(L, weights=w)) ** 2).sum()
    return float(1 - (w * res ** 2).sum() / tot) if tot > 0 else float('nan')


def analyse(key):
    s = R.subject(key)
    M = R.combined(s['parts'])
    G = geometry(M)
    lit = R.light(M, 64 + s['ambient'], 850 + 5 * s['contrast'])
    h, sat, L = R.hsl_split(M['colors'])
    drawn = (lit['kind'] < 2) & (G['area'] > 0)
    opaque = drawn & (M['alpha'] == 0) & (M['tex'] < 0)
    A = G['area']
    Vy = -M['V'][:, 1].astype(float)          # up
    height = Vy.max() - Vy.min()
    out = dict(key=key, name=s['name'], faces=int(len(M['F'])), verts=int(len(M['V'])),
               drawn=int(drawn.sum()), opaque=int(opaque.sum()), height=float(height),
               ambient=s['ambient'], contrast=s['contrast'])
    # --- normals
    out['flat_share'] = float(A[drawn & (M['rt'] == 1)].sum() / A[drawn].sum())
    out['split_normal_positions'] = G['split_pos']; out['smooth_positions'] = G['used_pos']
    out['split_share'] = G['split_pos'] / max(G['used_pos'], 1)
    out['parts'] = len(s['parts'])
    sh = lit['shown']; br = lit['bright']
    smooth_f = opaque & (lit['kind'] == 0)
    within = np.nanmax(br[smooth_f], 1) - np.nanmin(br[smooth_f], 1) if smooth_f.any() else np.array([0.0])
    out['gouraud_within_face_bright_mean'] = float(np.average(within, weights=A[smooth_f])) if smooth_f.any() else 0.0
    # --- value decomposition (log variance) on opaque faces
    fb_mean = np.nanmean(br, 1)
    ok = opaque & (L > 2) & (fb_mean > 0)
    w = A[ok]
    lp = np.log(L[ok].astype(float)); lb = np.log(fb_mean[ok])
    vp = np.average((lp - np.average(lp, weights=w)) ** 2, weights=w)
    vb = np.average((lb - np.average(lb, weights=w)) ** 2, weights=w)
    cov = np.average((lp - np.average(lp, weights=w)) * (lb - np.average(lb, weights=w)), weights=w)
    # within-face Gouraud (corner spread of log brightness)
    corner = np.log(np.maximum(br[ok], 1)); vin = np.nanmean(np.nanvar(corner, 1)) if ok.any() else 0
    out['value_split'] = dict(paint_var=float(vp), light_var_between_faces=float(vb), light_var_within_faces=float(vin),
                              cov=float(cov), paint_share=float(vp / (vp + vb + vin)) if (vp + vb + vin) > 0 else None,
                              r_paint_light=float(cov / math.sqrt(vp * vb)) if vp > 0 and vb > 0 else None)
    # --- facets
    out['faces_per_h2'] = float(drawn.sum() / max(height, 1) ** 2 * 100 ** 2)   # faces per (100 units)^2 of height^2
    out['median_edge_over_h'] = float(np.median(G['elen']) / max(height, 1))
    out['thin_share'] = float(A[opaque & (G['thin'] < 0.12)].sum() / A[opaque].sum())
    # --- materials & paint structure
    mat, seeds = materials(h[opaque], sat[opaque], A[opaque])
    matf = np.full(len(L), -1); matf[opaque] = mat
    out['materials'] = []
    fa, fb, ln, dih = G['fa'], G['fb'], G['ln'], G['dih']
    same_all = (matf[fa] == matf[fb]) & (matf[fa] >= 0)
    Aop = A[opaque].sum()
    for k, (sh_, ss_) in enumerate(seeds):
        sel = opaque & (matf == k)
        if A[sel].sum() < 0.05 * Aop or sel.sum() < 12:
            continue
        idx = np.where(sel)[0]; loc = -np.ones(len(L), int); loc[idx] = np.arange(len(idx))
        e = same_all & (matf[fa] == k)
        ea, eb, el, ed = loc[fa[e]], loc[fb[e]], ln[e], dih[e]
        x = L[idx].astype(float); wa = A[idx]
        dL = np.abs(x[ea] - x[eb])
        col = M['colors'][idx]
        chg = col[ea] != col[eb]
        rng = np.random.default_rng(7)
        ra, rb = rng.integers(0, len(x), 4000), rng.integers(0, len(x), 4000)
        rand_dL = np.abs(x[ra] - x[rb]).mean()
        # islands: a face whose colour differs from every same-material neighbour
        nb_same = np.zeros(len(x)); nb_tot = np.zeros(len(x))
        np.add.at(nb_tot, ea, 1); np.add.at(nb_tot, eb, 1)
        np.add.at(nb_same, ea, (~chg).astype(float)); np.add.at(nb_same, eb, (~chg).astype(float))
        island = (nb_tot > 0) & (nb_same == 0)
        # patches of identical colour
        parent = np.arange(len(x))
        def find(i):
            while parent[i] != i:
                parent[i] = parent[parent[i]]; i = parent[i]
            return i
        for i, j in zip(ea[~chg], eb[~chg]):
            ri, rj = find(i), find(j)
            if ri != rj: parent[ri] = rj
        roots = np.array([find(i) for i in range(len(x))])
        pa = np.bincount(np.unique(roots, return_inverse=True)[1], wa)
        patch_mean = float((pa ** 2).sum() / pa.sum() / wa.sum())       # area-weighted mean patch share
        feat = np.abs(ed) >= 25
        chg_len = el[chg].sum()
        rec = dict(hue=int(sh_), sat=int(ss_), area_share=float(wa.sum() / Aop), faces=int(len(x)),
                   tones=int(len(set(x.tolist()))), L_p10=wq(x, wa, .1), L_p50=wq(x, wa, .5), L_p90=wq(x, wa, .9),
                   moran=moran(x, ea, eb, el), island_share=float(wa[island].sum() / wa.sum()),
                   patches_per_100_faces=float(len(pa) / len(x) * 100), patch_mean_share=patch_mean,
                   rough_ratio=float((el * dL).sum() / max(el.sum(), 1e-9) / max(rand_dL, 1e-9)),
                   step_median=float(np.median(dL[chg])) if chg.any() else 0.0,
                   smooth_r2=smooth_r2(x, G['cen'][idx], G['n'][idx], wa),
                   change_on_features=float(el[chg & feat].sum() / max(chg_len, 1e-9)),
                   features_share=float(el[feat].sum() / max(el.sum(), 1e-9)),
                   crease_minus_rest=None, thin_minus_rest=None)
        rec['feature_lift'] = rec['change_on_features'] / max(rec['features_share'], 1e-9)
        # crease faces (touching an edge <= -25 deg) vs rest, and thin strips vs rest
        cre = np.zeros(len(x), bool); np.put(cre, ea[ed <= -25], True); np.put(cre, eb[ed <= -25], True)
        if cre.any() and (~cre).any():
            rec['crease_minus_rest'] = float(np.average(x[cre], weights=wa[cre]) - np.average(x[~cre], weights=wa[~cre]))
        th = G['thin'][idx] < 0.12
        if th.any() and (~th).any():
            rec['thin_minus_rest'] = float(np.average(x[th], weights=wa[th]) - np.average(x[~th], weights=wa[~th]))
        # hue / sat trajectory along L (quintiles of area)
        traj = []
        qs = [wq(x, wa, q) for q in (0, .2, .4, .6, .8, 1.0)]
        hh = h[idx].astype(float); ss = sat[idx].astype(float)
        for lo, hi in zip(qs[:-1], qs[1:]):
            m = (x >= lo) & (x <= hi)
            if not m.any(): continue
            ang = np.angle(np.average(np.exp(2j * np.pi * hh[m] / 64), weights=wa[m])) / (2 * np.pi) * 64 % 64
            traj.append(dict(L=float(np.average(x[m], weights=wa[m])), H=float(ang), S=float(np.average(ss[m], weights=wa[m]))))
        rec['trajectory'] = traj
        out['materials'].append(rec)
    # whole-model structure on the main materials, area weighted
    if out['materials']:
        ww = np.array([m['area_share'] for m in out['materials']])
        for k in ('moran', 'island_share', 'rough_ratio', 'smooth_r2', 'feature_lift', 'patch_mean_share', 'step_median'):
            vals = np.array([m[k] if m[k] is not None and not (isinstance(m[k], float) and math.isnan(m[k])) else np.nan
                             for m in out['materials']])
            ok2 = ~np.isnan(vals)
            out[k] = float(np.average(vals[ok2], weights=ww[ok2])) if ok2.any() else None
    out['distinct_colours'] = int(len(set(M['colors'][opaque].tolist())))
    out['textured_faces'] = int((M['tex'] >= 0).sum())
    out['textures'] = sorted(set(int(t) for t in M['tex'] if t >= 0))
    return out


ORDER = list(R.REAL) + list(R.OURS)

if __name__ == '__main__':
    keys = sys.argv[1:] or ORDER
    res = {}
    for k in keys:
        res[k] = analyse(k)
        r = res[k]
        print(f"{r['name'][:34]:34s} F{r['faces']:5d} flat {r['flat_share']:.2f} split {r['split_share']:.2f} "
              f"gour {r['gouraud_within_face_bright_mean']:5.1f} paint_share {r['value_split']['paint_share']:.2f} "
              f"r(p,l) {r['value_split']['r_paint_light'] or 0:+.2f} | moran {r.get('moran') or 0:+.2f} isl {r.get('island_share') or 0:.2f} "
              f"rough {r.get('rough_ratio') or 0:.2f} R2 {r.get('smooth_r2') or 0:.2f} featlift {r.get('feature_lift') or 0:.2f} "
              f"patch {r.get('patch_mean_share') or 0:.3f} step {r.get('step_median') or 0:.1f} | f/h2 {r['faces_per_h2']:.0f} "
              f"edge/h {r['median_edge_over_h']:.3f} thin {r['thin_share']:.2f} cols {r['distinct_colours']}", flush=True)
    old = json.loads((R.DATA / 'measure.json').read_text()) if (R.DATA / 'measure.json').exists() else {}
    old.update(res)
    (R.DATA / 'measure.json').write_text(json.dumps(old, indent=1))
