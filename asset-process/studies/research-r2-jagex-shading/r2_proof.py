"""r2_proof.py: Part B, the stripped-mesh repaint proof.   P r2_proof.py  -> data/proof.json, work/proof/*.bin

REAL meshes (Torva full helm 26382, Dizana's quiver 28951, Vorkath 8061): every face's colour is thrown away. What
is kept per face: its MATERIAL TAG only (hue/sat family of the shipped colour, merged as paint_study does) and, per
material, ONE base colour (modal hue, modal sat, area-median lightness). From that:
  stripped   every face of a material at its base colour (the control: no shading paint at all)
  v1         osrs_paint.py (v1) recipes on the material tags (cavity = the same BVH openness as v2)
  v2auto     osrs_paint_v2.py on the material tags only
  rolesflat  control: the ROLE map (below) painted flat at the v2 role levels, no v2 field
  v2roles    osrs_paint_v2.py on the material tags + ROLE map
ROLE map = what an author would hand over ("steel / trim / void"): per PLATE (one material, folds < 30 deg), its
role from its modal shipped lightness relative to its material: void (L <= 8 inside a material whose base > 16),
dark (< material p25), light (> material p75), else body. Four levels per plate, no per-face values. This DOES carry
design information from the original (which plates are dark or light) and is reported separately from v2auto.
Scores against the shipped paint (opaque untextured faces, area-weighted): r_z = correlation of lightness z-scored
inside each material (the PATTERN, base colours removed), mae_L = mean |L - L_real|; and on the client render (the
same camera as the board, lit): mean |dL*| over the union of drawn pixels.
OURS (Eclipse Warhelm, Quiver v4): original | v1 | v2auto (its render types kept) | v2auto + smooth | v2roles + smooth
(roles from our own shipped paint, the same rule).
"""
import json, math, sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import r2lib as R
import r2_features as RF
import r2_render as RR
import r2_measure as RM
import osrs_paint_v2 as P2
sys.path.insert(0, str(R.TF / 'studies/tools-blender-craft'))
import osrs_paint as P1
import craftgeo as CG

TESTS = ['torva', 'dizana', 'vorkath']
OWN = ['warhelm', 'quiver4']
V1_OF = dict(metal='metal', hued='cloth', leather='leather', accent='accent', organic='chitin')


def classify(key, h, s, l):
    if s <= 1:
        return 'metal' if R.REAL.get(key, {}).get('kind') != 'npc' or l < 70 else 'accent'
    if s >= 5 and l >= 40:
        return 'accent'
    if R.REAL.get(key, R.OURS.get(key, {})).get('kind') == 'npc':
        return 'organic'
    if 0 <= h <= 9 and l < 45:
        return 'leather'
    return 'hued'


def strict_materials(h, s, area):
    """the AUTHOR'S material labels as the shipped colours encode them: hue within 1 and sat within 1, greys (s0)
    split by their stored hue (Vorkath's bone h16 vs membrane h53/57). Lightness never enters."""
    from collections import defaultdict
    w = defaultdict(float)
    for hh, ss, a in zip(h, s, area):
        w[(int(hh), int(ss))] += a
    seeds, assign = [], {}
    for (hh, ss), _ in sorted(w.items(), key=lambda kv: -kv[1]):
        for k, (sh, s2) in enumerate(seeds):
            if abs(((hh - sh + 32) % 64) - 32) <= 1 and abs(ss - s2) <= 1 and (ss == 0) == (s2 == 0):
                assign[(hh, ss)] = k; break
        else:
            assign[(hh, ss)] = len(seeds); seeds.append((hh, ss))
    return np.array([assign[(int(a), int(b))] for a, b in zip(h, s)], int)


def setup(key):
    T = RF.table(key)
    M, op, A, L = T['M'], T['op'], T['A'], T['L']
    mat = np.full(len(L), -1); mat[op] = strict_materials(T['h'][op], T['s'][op], A[op])
    T['mat'] = mat
    keys = np.array([f'm{k}' if k >= 0 else None for k in mat], object)
    base, cls = {}, {}
    for k in np.unique(mat[op]):
        sel = op & (mat == k)
        hs = {}
        for hh, ss, a in zip(T['h'][sel], T['s'][sel], A[sel]):
            hs[(int(hh), int(ss))] = hs.get((int(hh), int(ss)), 0) + a
        (hh, ss), _ = max(hs.items(), key=lambda kv: kv[1])
        ll = int(round(RM.wq(L[sel], A[sel] + 1e-9, .5)))
        base[f'm{k}'] = (hh, ss, ll); cls[f'm{k}'] = classify(key, hh, ss, ll)
    # role map per plate (one material, folds < 30)
    pl = RF.RP.plates(M, T['G'], mat, 30)
    roles = np.array([None] * len(L), object)
    for k in np.unique(mat[op]):
        sel = op & (mat == k)
        q25, q75 = RM.wq(L[sel], A[sel] + 1e-9, .25), RM.wq(L[sel], A[sel] + 1e-9, .75)
        bl = base[f'm{k}'][2]
        for p in np.unique(pl[sel]):
            ps = sel & (pl == p)
            vals, inv = np.unique(L[ps], return_inverse=True)
            modal = vals[np.bincount(inv, A[ps]).argmax()]
            r = 'void' if (modal <= 8 and bl > 16) else 'dark' if modal < q25 else 'light' if modal > q75 else 'body'
            roles[ps] = r
    return T, keys, base, cls, roles


def colours_full(M, keys, h, s, l):
    out = M['colors'].copy()
    sel = np.array([k is not None for k in keys])
    out[sel] = R.hsl_pack(h, s, l)[sel]
    return out


def variants(key):
    T, keys, base, cls, roles = setup(key)
    M = T['M']
    V, F = RF.yup(M)
    opn = RF.openness(key)
    rec1 = {k: P1.recipe(V1_OF[cls[k]], base[k]) for k in base}
    rec2 = {k: P2.recipe(cls[k], base[k]) for k in base}
    # v1 with the same openness as v2 (craftgeo.cavity replaced by the precomputed BVH result)
    real_cavity = CG.cavity
    P1.G.cavity = lambda *a, **kw: opn.copy()
    try:
        r1 = P1.paint_faces(V, F, list(keys), rec1)
    finally:
        P1.G.cavity = real_cavity
    r2a = P2.paint_faces(V, F, list(keys), rec2, openness=opn)
    r2r = P2.paint_faces(V, F, list(keys), rec2, roles=list(roles), openness=opn)
    # controls
    hs = np.zeros(len(keys), int); ss = hs.copy(); ls = hs.copy()
    for i, k in enumerate(keys):
        if k is not None:
            hs[i], ss[i], ls[i] = base[k]
    lf = ls.copy()
    for i, (k, r) in enumerate(zip(keys, roles)):
        if k is None or r is None:
            continue
        rc = rec2[k]
        lf[i] = P2.VOID_L if r == 'void' else int(round(np.clip(base[k][2] + P2.ROLE_LEVEL.get(r, 0) * rc['spread'], 2, 126)))
    cols = dict(stripped=colours_full(M, keys, hs, ss, ls), v1=colours_full(M, keys, r1['h'], r1['s'], r1['l']),
                v2auto=colours_full(M, keys, r2a['h'], r2a['s'], r2a['l']), rolesflat=colours_full(M, keys, hs, ss, lf),
                v2roles=colours_full(M, keys, r2r['h'], r2r['s'], r2r['l']))
    return T, keys, base, cls, roles, cols


def score(T, colours):
    op = T['op']; A = T['A']; mat = T['mat']
    Lr = T['L']; Lv = (colours & 127).astype(float)
    w = A + 1e-9
    sel = op.copy()
    zr = RF.zin(Lr, mat, w, sel); zv = RF.zin(Lv, mat, w, sel)
    return dict(r_z=RF.wr(zv[sel], zr[sel], w[sel]), mae_L=float(np.average(np.abs(Lv - Lr)[sel], weights=w[sel])))


def image_err(a, b):
    m = R.mask_of(a) | R.mask_of(b)
    return float(np.abs(R.lstar(np.asarray(a)) - R.lstar(np.asarray(b)))[m].mean())


def run():
    out = {}
    for key in TESTS + OWN:
        s = R.subject(key)
        T, keys, base, cls, roles, cols = variants(key)
        M = T['M']
        rec = dict(name=s['name'], materials={k: dict(base=base[k], preset=cls[k]) for k in base},
                   roles={r: float(T['A'][T['op'] & (roles == r)].sum() / T['A'][T['op']].sum()) for r in ('void', 'dark', 'body', 'light')},
                   scores={}, defs={})
        defs = dict(real=RR.build(s, 'lit'))
        for name, c in cols.items():
            defs[name] = RR.build(s, 'p-' + name, c)
        if key in OWN and R.streams(s['datas'][0])['render'] is not None:
            allsmooth = np.where(M['rt'] >= 2, M['rt'], 0)
            defs['v2auto+smooth'] = RR.build(s, 'p-v2auto-smooth', cols['v2auto'], allsmooth)
            defs['v2roles+smooth'] = RR.build(s, 'p-v2roles-smooth', cols['v2roles'], allsmooth)
            defs['original+smooth'] = RR.build(s, 'p-orig-smooth', None, allsmooth)
        for name, c in cols.items():
            rec['scores'][name] = score(T, c)
        names = list(defs)
        ims = RR.shots(s, [defs[n] for n in names], 300, crop=False)
        for n, im in zip(names, ims):
            rec['scores'].setdefault(n, {})['image_dLstar_vs_real'] = image_err(im, ims[0])
        rec['defs'] = {n: str(d) for n, d in defs.items()}
        out[key] = rec
        print(key, json.dumps({n: {k: round(v, 3) for k, v in d.items()} for n, d in rec['scores'].items()}), flush=True)
    (R.DATA / 'proof.json').write_text(json.dumps(out, indent=1, default=str))


if __name__ == '__main__':
    run()
