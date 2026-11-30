"""paint_study.py: how real top-tier Jagex models bake shading into per-face HSL, against our judged builds.

Two halves (both deterministic; private: cache-derived numbers stay on this machine):

  BLENDER (geometry + cavity via BVHTree, shares craftgeo.py with osrs_paint.py):
    blender -b --python-exit-code 1 --python paint_study.py -- measure      -> data/study.json
  VENV (texture sprites and the client renderer):
    P paint_study.py textures                                              -> data/textures.json
    P paint_study.py table                                                 prints the tables used in PAINT-STUDY.md

P = <PYTHON> -I -B

Terms (all area-weighted, on drawn OPAQUE faces; translucent / hidden faces removed):
  material   colours of one painted substance: (hue, sat) pairs merged greedily by area, hue within 2 steps and sat
             within 2 (sat 0 = one grey family). Materials under 4% of the opaque area or 10 faces are skipped.
  L          the face's raw HSL lightness (0-127) as painted; textured faces are measured separately (the client
             ignores a textured face's HSL: model_light.rs `shade`, so their L is not a painted ramp).
  ny         outward face normal's up component (y up).  hgt = height normalised 0 (lowest) .. 1 (highest).
  lit        the client's own light term for the face (n_raw . (-50,-10,-50)/|.|, cache coordinates, as model_light.rs).
  open       craftgeo.cavity: share of a cosine hemisphere (48 rays, reach 0.22 x diagonal) that escapes. 1 = exposed.
  convex     length-weighted mean signed dihedral of the face's edges in degrees (+ convex ridge, - concave crease).
"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TF = HERE.parents[1]
sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE), str(TF / 'tools')]
DATA = HERE / 'data'
B = TF / 'builds'

EQUIP = {
    # name: (model ids, recolours from the item definition)
    "Dizana's quiver 28951 worn": ([50822], [(64033, 37409)]),
    "Dizana's quiver 28951 ground": ([52244], [(64033, 37409)]),
    "Ava's assembler 22109 worn": ([34628], []),
    "Ava's assembler 22109 ground": ([35041], []),
    "Torva full helm 26382 worn": ([49446], []),
    "Torva platebody 26384 worn": ([49450], []),
    "Masori body (f) 27238 worn": ([45258], []),
    "Justiciar chestguard 22327 worn": ([35359], []),
    "Oathplate helm 30750 worn": ([56300], []),
    "Oathplate chest 30753 worn": ([56304], []),
}
BOSSES = {
    "Sol Heredit 12821": ([52580, 52582, 52578, 52585], []),
    "Branda 12596": ([55951], []),
    "Araxxor 13668": ([54289, 54290], []),
}
OURS = {
    "OURS Quiver v3 worn (Rework)": B / 'hd-original-meridian-quiver-v3/male-worn-untextured.bin',
    "OURS Quiver v3 ground (Rework)": B / 'hd-original-meridian-quiver-v3/ground-untextured.bin',
    "OURS Astrolabe pack v2 worn (Rework)": B / 'hd-original-astrolabe-pack-v2/male-worn-control-labelled.bin',
    "OURS Astrolabe pack v2 ground (Rework)": B / 'hd-original-astrolabe-pack-v2/ground-control.bin',
    "OURS Eclipse Archon B v2 (Close)": B / 'boss-eclipse-archon-b-v2/eclipse-archon-v2-final.bin',
    "OURS Kragox (Strong)": B / 'boss-kragox/kragox-final.bin',
}


def group_of(name):
    if name.startswith('OURS'):
        return 'ours'
    return 'boss' if name in BOSSES else 'equip'


def materials(h, s, area):
    """greedy (hue, sat) merge by area; returns material index per face and the seeds."""
    import numpy as np
    from collections import defaultdict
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
    return np.array([assign[(int(a), int(b))] for a, b in zip(h, s)]), seeds


def analyse(m, name):
    """m = craftgeo.from_cache(...) dict. Returns the per-model record."""
    import numpy as np
    import craftgeo as G
    V, F, keep = m['V'], m['F'], m['keep']
    n, c, area = G.face_frame(V, F)
    tex = m['textures']
    bare = keep & (tex < 0) & (area > 0)
    textured = keep & (tex >= 0) & (area > 0)
    h, s, l = G.hsl_split(m['colors'])
    yv = V[np.unique(F[keep])][:, 1]
    hgt = (c[:, 1] - yv.min()) / max(yv.max() - yv.min(), 1e-9)
    openness = G.cavity(V, F, mask=bare, occluders=keep)
    fa, fb, ln, dih = G.edges(V, F)
    convex, concave_share, convex_share = G.per_face_edges(len(F), fa, fb, ln, dih)
    mat, seeds = materials(h[bare], s[bare], area[bare])
    matf = np.full(len(F), -1); matf[bare] = mat
    A = area[bare].sum()
    rec = dict(name=name, group=group_of(name), faces=int(keep.sum()), outward=G.outward_score(V[:, :], F[keep]),
               textured_area_share=float(area[textured].sum() / max(area[keep].sum(), 1e-9)),
               textures=sorted(set(int(t) for t in tex[textured])),
               extent=[round(float(x)) for x in (V[np.unique(F[keep])].max(0) - V[np.unique(F[keep])].min(0))],
               materials=[])
    # whole-model value budget, as Kragox's plan words it (dark L < 20, accent s >= 5, else mass)
    lb, sb = l[bare], s[bare]; ab = area[bare]
    rec['budget'] = dict(dark=float(ab[lb < 20].sum() / A), accent=float(ab[(lb >= 20) & (sb >= 5)].sum() / A),
                         mass=float(ab[(lb >= 20) & (sb < 5)].sum() / A))
    rec['L_median'] = G.wquant(lb.astype(float), ab, 0.5)
    rec['distinct_colours'] = int(len(set(m['colors'][bare])))
    for k, (sh, ss) in enumerate(seeds):
        sel = bare & (matf == k)
        a = area[sel]
        if a.sum() < 0.04 * A or sel.sum() < 10:
            continue
        L = l[sel].astype(float); ny = n[sel, 1]; op = openness[sel]; cv = convex[sel]; lt = m['lit'][sel]
        hg = hgt[sel]
        q25, q75 = G.wquant(op, a, 0.25), G.wquant(op, a, 0.75)
        occl = op <= q25; expo = op >= q75
        ridge = cv >= 20; flat = (np.abs(cv) < 8)
        crease = concave_share[sel] >= 0.34
        r = dict(seed=[int(sh), int(ss)], area_share=float(a.sum() / A), faces=int(sel.sum()),
                 L_mean=G.wmean(L, a), L_sd=float(math.sqrt(G.wmean((L - G.wmean(L, a)) ** 2, a))),
                 L_p10=G.wquant(L, a, .1), L_p90=G.wquant(L, a, .9), tones=int(len(set(l[sel]))),
                 r_L_ny=G.wcorr(L, ny, a), r_L_hgt=G.wcorr(L, hg, a), r_L_lit=G.wcorr(L, lt, a),
                 r_L_open=G.wcorr(L, op, a),
                 dL_up_minus_down=(G.wmean(L[ny > 0.5], a[ny > 0.5]) - G.wmean(L[ny < -0.5], a[ny < -0.5]))
                 if (ny > 0.5).any() and (ny < -0.5).any() else float('nan'),
                 dL_top_minus_bottom=(G.wmean(L[hg > 0.66], a[hg > 0.66]) - G.wmean(L[hg < 0.33], a[hg < 0.33]))
                 if (hg > 0.66).any() and (hg < 0.33).any() else float('nan'),
                 dL_exposed_minus_occluded=G.wmean(L[expo], a[expo]) - G.wmean(L[occl], a[occl])
                 if occl.any() and expo.any() and q75 > q25 else float('nan'),
                 open_q25=q25, open_q75=q75,
                 dL_ridge_minus_flat=G.wmean(L[ridge], a[ridge]) - G.wmean(L[flat], a[flat])
                 if ridge.any() and flat.any() else float('nan'),
                 dL_crease_minus_rest=G.wmean(L[crease], a[crease]) - G.wmean(L[~crease], a[~crease])
                 if crease.any() and (~crease).any() else float('nan'),
                 ridge_share=float(a[ridge].sum() / a.sum()), crease_share=float(a[crease].sum() / a.sum()))
        # hue / sat along the ramp inside the material: darkest third vs lightest third
        lo, hi = G.wquant(L, a, 1 / 3), G.wquant(L, a, 2 / 3)
        d3, l3 = L <= lo, L >= hi
        if d3.any() and l3.any() and hi > lo:
            hh = h[sel].astype(float); sv = s[sel].astype(float)
            ref = sh
            hd = G.hue_delta(hh, ref)
            r['dH_dark_minus_light'] = G.wmean(hd[d3], a[d3]) - G.wmean(hd[l3], a[l3])
            r['dS_dark_minus_light'] = G.wmean(sv[d3], a[d3]) - G.wmean(sv[l3], a[l3])
            r['dL_light_minus_dark'] = G.wmean(L[l3], a[l3]) - G.wmean(L[d3], a[d3])
        rec['materials'].append(r)
    # neighbour pairs (shared edge), both bare
    ok = bare[fa] & bare[fb]
    pa, pb, pl, pd = fa[ok], fb[ok], ln[ok], dih[ok]
    same = matf[pa] == matf[pb]
    dl = l[pa].astype(float) - l[pb].astype(float)
    changes = (m['colors'][pa] != m['colors'][pb])
    rec['edges'] = dict(
        within_change_share=float(pl[same & changes].sum() / max(pl[same].sum(), 1e-9)),
        within_mean_absdL=float((pl[same] * np.abs(dl[same])).sum() / max(pl[same].sum(), 1e-9)),
        across_mean_absdL=float((pl[~same] * np.abs(dl[~same])).sum() / max(pl[~same].sum(), 1e-9))
        if (~same).any() else float('nan'),
        material_boundary_length_share=float(pl[~same].sum() / max(pl.sum(), 1e-9)),
        fold30_change_share=float(pl[same & (np.abs(pd) >= 30) & changes].sum() /
                                  max(pl[same & (np.abs(pd) >= 30)].sum(), 1e-9)),
        flat_change_share=float(pl[same & (np.abs(pd) < 8) & changes].sum() /
                                max(pl[same & (np.abs(pd) < 8)].sum(), 1e-9)))
    # seam darkening: faces of a material touching another material vs that material's interior
    touch = np.zeros(len(F), bool)
    np.put(touch, pa[~same], True); np.put(touch, pb[~same], True)
    dd, ww = [], []
    for k in range(len(seeds)):
        sel = bare & (matf == k)
        if area[sel].sum() < 0.04 * A:
            continue
        t1, t0 = sel & touch, sel & ~touch
        if area[t1].sum() > 0 and area[t0].sum() > 0:
            dd.append(G.wmean(l[t1].astype(float), area[t1]) - G.wmean(l[t0].astype(float), area[t0]))
            ww.append(area[sel].sum())
    rec['seam_dL_boundary_minus_interior'] = float(np.average(dd, weights=ww)) if dd else float('nan')
    # neighbour hue/sat shift: same family (hue within 6, both sat >= 2), lightness differs by >= 4
    fam = (s[pa] >= 2) & (s[pb] >= 2) & (np.abs(G.hue_delta(h[pa], h[pb])) <= 6) & (np.abs(dl) >= 4)
    if fam.sum() >= 5:
        dark = np.where(dl[fam] < 0, pa[fam], pb[fam]); light = np.where(dl[fam] < 0, pb[fam], pa[fam])
        w = pl[fam]
        rec['neighbour_shift'] = dict(pairs=int(fam.sum()),
                                      dH_dark_minus_light=float((w * G.hue_delta(h[dark], h[light])).sum() / w.sum()),
                                      warmer_share=float(w[_warmth(h[dark]) > _warmth(h[light])].sum() / w.sum()),
                                      cooler_share=float(w[_warmth(h[dark]) < _warmth(h[light])].sum() / w.sum()),
                                      dS_dark_minus_light=float((w * (s[dark].astype(float) - s[light])).sum() / w.sum()),
                                      more_sat_share=float(w[s[dark] > s[light]].sum() / w.sum()),
                                      less_sat_share=float(w[s[dark] < s[light]].sum() / w.sum()),
                                      dL=float((w * (l[light].astype(float) - l[dark])).sum() / w.sum()))
    # textured faces: what the texture replaced
    if textured.any():
        lt = l[textured].astype(float)
        rec['textured_faces'] = dict(faces=int(textured.sum()), L_mean_ignored=G.wmean(lt, area[textured]),
                                     per_texture={int(t): float(area[textured & (tex == t)].sum() / area[keep].sum())
                                                  for t in set(tex[textured])})
    # mean face size relative to model height (is the face big enough to carry texture texels?)
    rec['median_face_edge'] = float(np.median(np.sqrt(area[keep] * 2)))
    return rec


def _warmth(h):
    """closeness to orange (hue 7 of 64): higher = warmer."""
    import numpy as np
    return -np.abs(((np.asarray(h, float) - 7 + 32) % 64) - 32)


def load_corpus():
    import osrscache as OC
    import craftgeo as G
    out = {}
    for table in (EQUIP, BOSSES):
        for name, (ids, rc) in table.items():
            mm = OC.merge([OC.model(i) for i in ids]) if len(ids) > 1 else OC.model(ids[0])
            out[name] = G.from_cache(mm, rc)
    for name, p in OURS.items():
        out[name] = G.from_cache(OC.decode_model(p.read_bytes()))
    return out


def measure():
    import time
    corpus = load_corpus()
    recs = []
    for name, m in corpus.items():
        t = time.time()
        r = analyse(m, name)
        print(f'{name:42s} faces {r["faces"]:5d} materials {len(r["materials"])} outward {r["outward"]:+.3f} '
              f'tex {r["textured_area_share"]:.2f} {time.time() - t:5.1f}s', flush=True)
        recs.append(r)
    DATA.mkdir(exist_ok=True)
    (DATA / 'study.json').write_text(json.dumps(recs, indent=1, default=float), encoding='utf-8')


# ---------------------------------------------------------------- venv half
def textures():
    """Texture sprites the corpus uses (+ 95 and 11 that Quiver v3 used): mean luminance and contrast of the texels,
    the definition's average colour; and a renderer check that the client ignores a textured face's HSL."""
    import struct, hashlib, os, subprocess, tempfile
    import numpy as np
    from PIL import Image
    sys.path.append(str(B / 'research-animation')); sys.path.append(str(B / 'research-jagex-craft'))
    import animlib, osrscache as OC
    from author import native_codec
    import equip_board as E
    cache = animlib.Cache(OC.CACHE)
    defs = cache.files(9, 0)
    study = json.loads((DATA / 'study.json').read_text())
    used = sorted({t for r in study for t in r["textures"]} | {95, 11} | {12, 18, 40, 59, 88})  # + every texture worn cape-slot items use (tools-textures-alpha REPORT.md)
    out = dict(textures={})
    for tid in used:
        b = defs[tid]
        sprite, avg, opaque, direction, speed = struct.unpack('>HHBBB', b[:7])
        raw = cache.file(8, sprite, 0)
        count = int.from_bytes(raw[-2:], 'big')
        meta = len(raw) - 7 - count * 8
        w, hh, nn = struct.unpack_from('>HHB', raw, meta)
        x, y, sw, sh = (struct.unpack_from('>H', raw, meta + 5 + i * 2 * count)[0] for i in range(4))
        pal = np.vstack(([0, 0, 0], np.frombuffer(raw[meta - 3 * nn:meta], np.uint8).reshape(nn, 3))).astype(float)
        idx = np.frombuffer(raw[1:1 + sw * sh], np.uint8)
        idx = idx.reshape(sw, sh).T if raw[0] & 1 else idx.reshape(sh, sw)
        px = pal[idx].reshape(-1, 3)
        lum = (0.2126 * px[:, 0] + 0.7152 * px[:, 1] + 0.0722 * px[:, 2]) / 255
        ah, as_, al = OC.hsl_split(avg)
        out['textures'][tid] = dict(sprite=sprite, size=[w, hh], texel_lum_mean=float(lum.mean()),
                                    texel_lum_sd=float(lum.std()), texel_lum_p10=float(np.percentile(lum, 10)),
                                    texel_lum_p90=float(np.percentile(lum, 90)), avg_hsl=[ah, as_, al],
                                    users=[r['name'] for r in study if tid in r['textures']])
    # renderer check: the same textured worn quiver with every textured face's HSL lightness forced to 2 and to 120
    q = OC.decode_model((B / 'hd-original-meridian-quiver-v3/male-worn-labelled.bin').read_bytes())
    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        tmp = Path(tmp)
        specs = []
        for tag, L in (('orig', None), ('l2', 2), ('l120', 120)):
            g = {k: q[k] for k in ('vertices', 'faces', 'render_types', 'vertex_skins', 'face_skins', 'face_textures',
                                   'texture_coords', 'texture_triangles', 'texture_types')}
            cols = list(q['colors'])
            if L is not None:
                cols = [((c & ~127) | L) if t >= 0 else c for c, t in zip(cols, q['face_textures'])]
            g.update(colors=cols, priority=3)
            p = tmp / f'{tag}.bin'
            p.write_bytes(native_codec.model(g))
            specs.append('model:' + p.as_posix() + '@cape')
        ims = E.pose(specs, 896, 1344, (212, 160), 147, tmp)
        a = [np.asarray(im) for im in ims]
        out['renderer_check'] = dict(
            what='worn quiver v3 textured, textured faces HSL lightness replaced by 2 and by 120; craft_pose, yaw 896, focal 1344',
            differing_pixels_l2=int((a[0] != a[1]).any(2).sum()), differing_pixels_l120=int((a[0] != a[2]).any(2).sum()),
            drawn_pixels=int((a[0] != a[0][0, 0]).any(2).sum()))
    (DATA / 'textures.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
    print(json.dumps(out['renderer_check'], indent=1))
    for tid, t in out['textures'].items():
        print(tid, t['sprite'], 'lum %.3f sd %.3f p10 %.3f p90 %.3f' % (t['texel_lum_mean'], t['texel_lum_sd'],
              t['texel_lum_p10'], t['texel_lum_p90']), 'avg', t['avg_hsl'], t['users'])


def table():
    import numpy as np
    study = json.loads((DATA / 'study.json').read_text())

    def agg(r, k):
        v = [(m[k], m['area_share']) for m in r['materials'] if k in m and m[k] == m[k]]
        if not v:
            return float('nan')
        x, w = zip(*v)
        return float(np.average(x, weights=w))
    keys = ['L_sd', 'tones', 'r_L_ny', 'r_L_hgt', 'r_L_lit', 'r_L_open', 'dL_up_minus_down', 'dL_top_minus_bottom',
            'dL_exposed_minus_occluded', 'dL_ridge_minus_flat', 'dL_crease_minus_rest', 'dH_dark_minus_light',
            'dS_dark_minus_light']
    print('name'.ljust(40), ' '.join(k[:10].rjust(10) for k in keys))
    rows = []
    for r in study:
        vals = [agg(r, k) for k in keys]
        rows.append((r, vals))
        print(r['name'][:40].ljust(40), ' '.join(f'{v:10.2f}' for v in vals))
    print()
    print('name'.ljust(40), 'faces  tex  dark  accent  mass  Lmed  colours  within_chg fold_chg flat_chg seam_dL  across|dL| within|dL|  nb_dH  warm  cool  nb_dS  moreS lessS')
    for r in study:
        e = r['edges']; b = r['budget']; nb = r.get('neighbour_shift', {})
        print(r['name'][:40].ljust(40), f"{r['faces']:5d} {r['textured_area_share']:.2f} {b['dark']:.2f}  {b['accent']:.2f}  "
              f"{b['mass']:.2f} {r['L_median']:5.0f} {r['distinct_colours']:5d}     {e['within_change_share']:.2f}     "
              f"{e['fold30_change_share']:.2f}     {e['flat_change_share']:.2f}  {r['seam_dL_boundary_minus_interior']:+6.2f}"
              f"   {e['across_mean_absdL']:6.2f}    {e['within_mean_absdL']:6.2f}  "
              f"{nb.get('dH_dark_minus_light', float('nan')):+5.2f} {nb.get('warmer_share', float('nan')):.2f}  "
              f"{nb.get('cooler_share', float('nan')):.2f}  {nb.get('dS_dark_minus_light', float('nan')):+5.2f}  "
              f"{nb.get('more_sat_share', float('nan')):.2f}  {nb.get('less_sat_share', float('nan')):.2f}")
    print()
    for g in ('equip', 'boss', 'ours'):
        sub = [v for r, v in rows if r['group'] == g]
        if sub:
            med = np.nanmedian(np.array(sub), 0)
            print(f'MEDIAN {g:6s}'.ljust(40), ' '.join(f'{v:10.2f}' for v in med))
    reals = [v for r, v in rows if r['group'] != 'ours']
    arr = np.array(reals)
    print('REAL p10'.ljust(40), ' '.join(f'{v:10.2f}' for v in np.nanpercentile(arr, 10, 0)))
    print('REAL p90'.ljust(40), ' '.join(f'{v:10.2f}' for v in np.nanpercentile(arr, 90, 0)))


def detail():
    study = json.loads((DATA / 'study.json').read_text())
    for r in study:
        print(r['name'], 'extent', r['extent'], 'median edge %.1f' % r['median_face_edge'])
        for m in r['materials']:
            print('   seed h%2d s%d area %.2f faces %4d L %.0f (p10 %.0f p90 %.0f) tones %2d r_ny %+.2f r_open %+.2f '
                  'up-down %+5.1f exp-occ %+5.1f ridge %+5.1f crease %+5.1f dH %+5.2f dS %+5.2f' % (
                  *m['seed'], m['area_share'], m['faces'], m['L_mean'], m['L_p10'], m['L_p90'], m['tones'], m['r_L_ny'],
                  m['r_L_open'], m['dL_up_minus_down'], m['dL_exposed_minus_occluded'], m['dL_ridge_minus_flat'],
                  m['dL_crease_minus_rest'], m.get('dH_dark_minus_light', float('nan')), m.get('dS_dark_minus_light', float('nan'))))


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    {'measure': measure, 'textures': textures, 'table': table, 'detail': detail}[argv[0] if argv else 'table']()
