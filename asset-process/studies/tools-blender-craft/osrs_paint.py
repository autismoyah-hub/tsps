"""osrs_paint.py: OSRS facet shading baked into per-face HSL, from a declarative material recipe table.  UNTESTED.

Every default below comes from PAINT-STUDY.md (13 real top-tier models measured against our judged builds). None of
it has been judged by the owner: an asset painted with this module is READY TO SHOW, not good.

WHY. The classic client lights a face as  L_shown = L_painted * brightness / 128  (model_light.rs), with one fixed
light (-50, -10, -50) and no ambient occlusion. A dark face (L 12) therefore shows almost no shading, and a textured
face IGNORES its HSL entirely (0 pixels change when a textured face's lightness goes from 2 to 120). Jagex paints the
shading into the per-face colour instead: inside one material the lightness spans ~20-60 steps (p10..p90), rises on
up-facing and exposed faces (metals strongly), falls in creases, and the darker faces step one hue down and lose a
little saturation. Our Rework quiver used 9 steps of near-grey at L 11-20 and a texture that replaced it.

USE (inside Blender; see BLENDER-CRAFT-GUIDE.md):
    import sys; sys.path.insert(0, r'<ROOT>\\studies\\tools-blender-craft')
    import osrs_paint as op
    recipes = {'leather': op.recipe('leather', base=(4, 2, 22)),
               'steel':   op.recipe('metal',   base=(40, 1, 40)),
               'gold':    op.recipe('accent',  base=(6, 6, 50))}
    def tag(ob, poly_index):                # -> material key, or (key, part) ; None = leave the face alone
        return 'gold' if 'gem' in ob.name else 'leather'
    report = op.paint_objects(collection.objects, tag, recipes)   # assigns hsl_H_S_L[_flat][_tID] materials in place
    print(op.format_report(report))

Pure-array API (no bpy): paint_faces(V, F, keys, recipes, parts=None, groups=None) -> dict(h, s, l, texture, ...),
diagnose(V, F, h, s, l, texture, keys). V game units y-up, F outward triangles (craftgeo conventions).
"""
import math
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import craftgeo as G

# ------------------------------------------------------------------ recipes
# Weights are for standardised terms (z-scores inside one material); the summed field is renormalised, so a weight
# is a share of the ramp. Measured basis (PAINT-STUDY.md section 2, real band = 13 real models):
#   up    r(L, ny):      equip median 0.19, metal/armour 0.25-0.51, bosses 0.08
#   open  r(L, open):    equip median 0.22; s0 greys (metal) exposed-minus-occluded +24 to +43 L; leather ~0 or reversed
#   crease dL:           crease faces darker on 9 of 13 real (-1 to -29 L)
#   ridge dL:            ridge (convex) faces DARKER on most real gear (Dizana gold -22, Justiciar -13..-16); no lift
#   hue/sat on dark:     neighbour pairs: darker face one hue step down (toward red/magenta), saturation down
#   spread (p10..p90):   real main materials 21-62 L on gear (median ~28); ours 9
PRESETS = {
    'metal':   dict(spread=30, tones=8, w_up=0.30, w_height=0.05, w_open=0.35, w_crease=0.30, w_ridge=0.0,
                    w_plane=0.20, hue_shadow=0, sat_shadow=0, hue_light=0, sat_light=0),
    'leather': dict(spread=20, tones=7, w_up=0.15, w_height=0.15, w_open=0.10, w_crease=0.30, w_ridge=-0.10,
                    w_plane=0.25, hue_shadow=-1, sat_shadow=-1, hue_light=0, sat_light=0),
    'cloth':   dict(spread=22, tones=7, w_up=0.15, w_height=0.20, w_open=0.20, w_crease=0.35, w_ridge=0.0,
                    w_plane=0.20, hue_shadow=-1, sat_shadow=-1, hue_light=0, sat_light=0),
    'accent':  dict(spread=32, tones=6, w_up=0.30, w_height=0.05, w_open=0.10, w_crease=0.20, w_ridge=-0.30,
                    w_plane=0.15, hue_shadow=-1, sat_shadow=0, hue_light=0, sat_light=0),
    'chitin':  dict(spread=16, tones=6, w_up=0.15, w_height=0.05, w_open=0.35, w_crease=0.35, w_ridge=0.10,
                    w_plane=0.20, hue_shadow=-1, sat_shadow=-1, hue_light=0, sat_light=0),
    'flat':    dict(spread=0, tones=1, w_up=0, w_height=0, w_open=0, w_crease=0, w_ridge=0, w_plane=0,
                    hue_shadow=0, sat_shadow=0, hue_light=0, sat_light=0),
}
# plane: one stable pseudo-random tone offset per smooth plane (faces joined by folds under 30 degrees inside one
# material and part): real paint is "tone by plane" (PAINT.md rule 5; r(L, client light) ~ 0.01 on real gear, so
# planes are NOT toned by the engine's light direction).
TEXTURE_RULE = dict(min_open=0.75, max_fold=12.0, min_area_share=0.004)


def recipe(preset, base, texture=None, texture_rule=None, seam_dark=0, smooth=2, **over):
    """One material: preset name, base (h, s, l) = the material's MID tone, optional texture ID applied only where
    the texture rule allows (exposed, flat-ish, large faces; everything else keeps the painted ramp = bare trim),
    seam_dark = extra lightness steps taken off faces of this material that touch ANOTHER part."""
    r = dict(PRESETS[preset]); r.update(over)
    h, s, l = base
    if not (0 <= h <= 63 and 0 <= s <= 7 and 0 <= l <= 127):
        raise ValueError(f'base outside 6-3-7 HSL: {base}')
    if texture is not None and not (0 <= texture <= 210 and texture != 54):
        raise ValueError('unknown revision-239 texture ID')
    r.update(preset=preset, base=(int(h), int(s), int(l)), texture=texture,
             texture_rule=dict(TEXTURE_RULE, **(texture_rule or {})), seam_dark=seam_dark, smooth=smooth)
    return r


def ramp(base_l, spread, tones):
    """`tones` lightness levels centred on base_l, p10..p90 span ~ spread, deliberately UNEVEN steps (real ramps step
    4, 6, 2, 6, 7 .. : PAINT.md rule 3)."""
    if tones <= 1 or spread <= 0:
        return np.array([base_l], float)
    pattern = np.array([1.0, 0.7, 1.3, 0.85, 1.2, 0.75, 1.15, 0.9, 1.25, 0.8, 1.1, 0.95])
    steps = pattern[:tones - 1]
    pos = np.concatenate([[0], np.cumsum(steps)]); pos = pos - pos.mean()
    pos = pos / max(np.abs(pos).max(), 1e-9) * spread * 0.62
    return np.clip(np.round(base_l + pos), 2, 126)


# ------------------------------------------------------------------ core (no bpy)
def _z(x, w):
    m = G.wmean(x, w); sd = math.sqrt(max(G.wmean((x - m) ** 2, w), 0))
    return (x - m) / sd if sd > 1e-9 else np.zeros_like(x)


def paint_faces(V, F, keys, recipes, parts=None, groups=None, rays=48, reach=None):
    """V (n,3) game units y-up; F (m,3) outward triangles; keys: material key per triangle (None = not painted);
    parts: part label per triangle (seams are breaks between parts); groups: polygon id per triangle (one colour per
    polygon). Returns dict(h, s, l, texture, fields...)."""
    V = np.asarray(V, float); F = np.asarray(F, int)
    m = len(F)
    keys = np.array([k if k is not None else '' for k in keys], object)
    parts = np.array(parts if parts is not None else [''] * m, object)
    groups = np.asarray(groups if groups is not None else np.arange(m))
    paint = keys != ''
    n, c, a = G.face_frame(V, F)
    openness = G.cavity(V, F, mask=paint, rays=rays, reach=reach)
    openness = np.nan_to_num(openness, nan=1.0)
    fa, fb, ln, dih = G.edges(V, F)
    convex, concave_sh, convex_sh = G.per_face_edges(m, fa, fb, ln, dih)
    yv = V[np.unique(F[paint])][:, 1] if paint.any() else V[:, 1]
    hgt = (c[:, 1] - yv.min()) / max(yv.max() - yv.min(), 1e-9)

    def by_group(x):        # area-weighted mean over each polygon's triangles
        _, inv = np.unique(groups, return_inverse=True)
        num = np.bincount(inv, a * x); den = np.bincount(inv, a)
        return (num / np.where(den == 0, 1, den))[inv]
    ny, op_, cr_, rg_, hg_ = (by_group(x) for x in (n[:, 1], openness, concave_sh, convex_sh, hgt))
    same = (keys[fa] == keys[fb]) & (parts[fa] == parts[fb]) & (np.abs(dih) < 30) & paint[fa] & paint[fb]
    plane = _regions(m, fa[same], fb[same], groups)
    rng = np.random.default_rng(12345)
    plane_off = rng.uniform(-1, 1, plane.max() + 1)[plane]
    field = np.zeros(m)
    for key, r in recipes.items():
        sel = keys == key
        if not sel.any():
            continue
        w = a[sel]
        f = (r['w_up'] * _z(ny[sel], w) + r['w_height'] * _z(hg_[sel], w) + r['w_open'] * _z(op_[sel], w)
             - r['w_crease'] * _z(cr_[sel], w) + r['w_ridge'] * _z(rg_[sel], w)
             + r['w_plane'] * _z(plane_off[sel], w))
        field[sel] = f
    # smooth along smooth edges inside one material and part (gradients across curved surfaces, breaks at folds)
    sa, sb, sl = fa[same], fb[same], ln[same]
    iters = max([recipes[k]['smooth'] for k in recipes] + [0])
    for _ in range(iters):
        acc = field * 1.0; wt = np.ones(m)
        np.add.at(acc, sa, 0.5 * field[sb] * (sl > 0)); np.add.at(wt, sa, 0.5 * (sl > 0))
        np.add.at(acc, sb, 0.5 * field[sa] * (sl > 0)); np.add.at(wt, sb, 0.5 * (sl > 0))
        field = acc / wt
    field = by_group(field)
    H = np.zeros(m, int); S = np.zeros(m, int); L = np.zeros(m, int); T = np.full(m, -1)
    tone_idx = np.zeros(m, int)
    ramps = {}
    for key, r in recipes.items():
        sel = keys == key
        if not sel.any():
            continue
        f = _z(field[sel], a[sel])
        bh, bs, bl = r['base']
        rp = ramp(bl, r['spread'], r['tones']); ramps[key] = rp
        cont = bl + f * r['spread'] / 2.56
        idx = np.abs(cont[:, None] - rp[None]).argmin(1)
        tone_idx[sel] = idx
        Lk = rp[idx]
        t = np.clip((bl - Lk) / max(r['spread'] / 2, 1), -1, 1)        # + = darker than base
        Hk = np.where(t > 0, bh + np.round(r['hue_shadow'] * t), bh + np.round(r['hue_light'] * -t)) % 64
        Sk = np.where(t > 0, bs + np.round(r['sat_shadow'] * t), bs + np.round(r['sat_light'] * -t))
        H[sel] = Hk; S[sel] = np.clip(Sk, 0, 7); L[sel] = Lk
    # seam breaks: two parts of one material meeting edge to edge on one tone -> the less exposed side one tone darker;
    # recipe seam_dark: extra steps off every face of that material touching another part
    border = (parts[fa] != parts[fb]) & paint[fa] & paint[fb]
    for i, j in zip(fa[border], fb[border]):
        if keys[i] == keys[j] and L[i] == L[j]:
            k = i if op_[i] <= op_[j] else j
            rp = ramps[keys[k]]
            lower = rp[rp < L[k]]
            if len(lower):
                L[k] = lower.max()
    for key, r in recipes.items():
        if r['seam_dark']:
            touch = np.zeros(m, bool)
            np.put(touch, fa[border], True); np.put(touch, fb[border], True)
            sel = (keys == key) & touch
            L[sel] = np.clip(L[sel] - r['seam_dark'], 2, 126)
    # selective texture: exposed, flat-ish, not-tiny polygons only
    total = a[paint].sum()
    garea = _group_area(groups, a)
    for key, r in recipes.items():
        if r['texture'] is None:
            continue
        tr = r['texture_rule']
        sel = (keys == key) & (op_ >= tr['min_open']) & (by_group(np.abs(convex)) <= tr['max_fold']) & \
              (garea >= tr['min_area_share'] * total)
        T[sel] = r['texture']
    return dict(h=H, s=S, l=L, texture=T, openness=openness, convex=convex, concave_share=concave_sh, field=field,
                ramps={k: v.tolist() for k, v in ramps.items()})


def _regions(m, a, b, groups):
    """connected regions over the given face pairs, polygons kept whole; labels numbered by lowest face index."""
    parent = np.arange(m)

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    first = {}
    for i, g in enumerate(groups):
        if g in first:
            parent[find(i)] = find(first[g])
        else:
            first[g] = i
    for i, j in zip(a, b):
        ri, rj = find(i), find(j)
        if ri != rj:
            parent[max(ri, rj)] = min(ri, rj)
    roots = np.array([find(i) for i in range(m)])
    _, lab = np.unique(roots, return_inverse=True)
    return lab.ravel()


def _group_area(groups, a):
    _, inv = np.unique(groups, return_inverse=True)
    return np.bincount(inv, a)[inv]


def diagnose(V, F, h, s, l, texture, keys, parts=None):
    """Numbers to read beside the render (not a verdict). Real bands from PAINT-STUDY.md."""
    V = np.asarray(V, float); F = np.asarray(F, int)
    keys = np.array([k if k is not None else '' for k in keys], object)
    h, s, l, texture = map(np.asarray, (h, s, l, texture))
    n, c, a = G.face_frame(V, F)
    paint = keys != ''
    bare = paint & (texture < 0)
    A = a[paint].sum()
    fa, fb, ln, dih = G.edges(V, F)
    ok = paint[fa] & paint[fb]
    pa, pb, pl, pd = fa[ok], fb[ok], ln[ok], dih[ok]
    col = (h << 10) | (s << 7) | l
    same = keys[pa] == keys[pb]
    chg = (col[pa] != col[pb]) | (texture[pa] != texture[pb])
    dl = np.abs(l[pa].astype(float) - l[pb])
    flat = same & (np.abs(pd) < 8)
    out = dict(
        faces=int(paint.sum()),
        budget=dict(dark=float(a[paint & (l < 20)].sum() / A), accent=float(a[paint & (l >= 20) & (s >= 5)].sum() / A),
                    mass=float(a[paint & (l >= 20) & (s < 5)].sum() / A)),
        textured_share=float(a[paint & (texture >= 0)].sum() / A),
        colours=int(len(set(col[paint].tolist()))),
        within_change_share=float(pl[same & chg].sum() / max(pl[same].sum(), 1e-9)),
        flat_change_share=float(pl[flat & chg].sum() / max(pl[flat].sum(), 1e-9)),
        across_mean_absdL=float((pl[~same] * dl[~same]).sum() / max(pl[~same].sum(), 1e-9)) if (~same).any() else None,
        materials={})
    for k in sorted(set(keys[paint])):
        sel = bare & (keys == k)
        if not sel.any():
            continue
        L = l[sel].astype(float)
        out['materials'][k] = dict(area_share=float(a[keys == k].sum() / A), tones=int(len(set(l[sel]))),
                                   L_p10=G.wquant(L, a[sel], .1), L_p50=G.wquant(L, a[sel], .5),
                                   L_p90=G.wquant(L, a[sel], .9), r_L_ny=G.wcorr(L, n[sel, 1], a[sel]),
                                   hues=sorted(set(h[sel].tolist())), sats=sorted(set(s[sel].tolist())))
    out['bands'] = dict(flat_change_share='real gear 0.10-0.25 (ours Rework 0.02-0.05)',
                        across_mean_absdL='real 12.6-25.3 (Quiver v3 Rework 37-61)',
                        within_change_share='real 0.16-0.39',
                        main_material_p10_p90='real gear spans 21-62 L (ours Rework 9)',
                        dark_share='real gear 0.02-0.44 (L < 20)')
    return out


def format_report(d):
    b = d['budget']
    lines = [f"faces {d['faces']}  colours {d['colours']}  textured {d['textured_share']:.2f}  "
             f"budget dark {b['dark']:.2f} mass {b['mass']:.2f} accent {b['accent']:.2f}",
             f"paint change: within material {d['within_change_share']:.2f}, inside flat areas {d['flat_change_share']:.2f}"
             f" (real gear 0.10-0.25); across materials mean |dL| "
             + (f"{d['across_mean_absdL']:.1f}" if d['across_mean_absdL'] is not None else 'n/a') + " (real 12.6-25.3)"]
    for k, m in d['materials'].items():
        lines.append(f"  {k:12s} area {m['area_share']:.2f} tones {m['tones']:2d} L p10/50/90 "
                     f"{m['L_p10']:.0f}/{m['L_p50']:.0f}/{m['L_p90']:.0f} r(L,up) {m['r_L_ny']:+.2f} hues {m['hues']} sats {m['sats']}")
    return '\n'.join(lines)


# ------------------------------------------------------------------ Blender layer
MAT = re.compile(r'hsl_(\d+)_(\d+)_(\d+)(_flat)?(?:_p(\d+))?(?:_d(-?\d+))?(?:_t(\d+))?(?:_a(\d+))?(?:\.\d+)?')


def mesh_arrays(objs):
    """World-space triangles of mesh objects in GAME units y-up, outward (blender_kit's mapping inverted:
    Blender (x, y, z) -> game (128x, 128z, 128y), a mirror, so each triangle's order is reversed).
    Returns V, F, src (list of (object, polygon index) per triangle)."""
    V, F, src = [], [], []
    for ob in objs:
        if ob.type != 'MESH':
            continue
        me = ob.data
        me.calc_loop_triangles()
        mw = ob.matrix_world
        base = len(V)
        for v in me.vertices:
            p = mw @ v.co
            V.append((p.x * 128, p.z * 128, p.y * 128))
        for t in me.loop_triangles:
            a, b, c = t.vertices
            F.append((base + c, base + b, base + a))
            src.append((ob, t.polygon_index))
    return np.array(V, float), np.array(F, int), src


def paint_objects(objs, tag, recipes, keep_suffixes=True, rays=48, reach=None, dry_run=False):
    """Paint mesh objects (one joint occlusion scene). tag(ob, polygon_index) -> key | (key, part) | None.
    Default part = the object's name. Keeps each face's _flat / _pN / _dN / _aN suffixes. Returns diagnose() dict
    with 'assigned' (polygon -> material name count)."""
    import bpy
    sys.path.insert(0, str(HERE.parents[1] / 'tools'))
    import blender_kit as kit
    kit._mats.clear()        # its cache holds materials of a previously opened file
    objs = [o for o in objs if o.type == 'MESH']
    V, F, src = mesh_arrays(objs)
    keys, parts, groups = [], [], []
    gid = {}
    cache = {}
    for ob, pi in src:
        k = (ob.name, pi)
        if k not in cache:
            t = tag(ob, pi)
            cache[k] = (t, ob.name) if (t is None or isinstance(t, str)) else t
        key, part = cache[k]
        keys.append(key); parts.append(part)
        groups.append(gid.setdefault(k, len(gid)))
    res = paint_faces(V, F, keys, recipes, parts, groups, rays=rays, reach=reach)
    diag = diagnose(V, F, res['h'], res['s'], res['l'], res['texture'], keys, parts)
    diag['ramps'] = res['ramps']
    if dry_run:
        return diag
    done = set()
    for i, (ob, pi) in enumerate(src):
        if (ob.name, pi) in done or keys[i] is None:
            continue
        done.add((ob.name, pi))
        poly = ob.data.polygons[pi]
        old = ob.data.materials[poly.material_index].name if ob.data.materials else ''
        mt = MAT.fullmatch(old) if keep_suffixes else None
        flat = bool(mt and mt[4]); prio = int(mt[5]) if mt and mt[5] else None
        depth = int(mt[6]) if mt and mt[6] else None; alpha = int(mt[8]) if mt and mt[8] else 0
        tex = int(res['texture'][i]); tex = None if tex < 0 else tex
        m = kit.mat(int(res['h'][i]), int(res['s'][i]), int(res['l'][i]), flat=flat, prio=prio, depth=depth,
                    texture=tex, alpha=alpha)
        slots = ob.data.materials
        if slots.find(m.name) < 0:
            slots.append(m)
        poly.material_index = slots.find(m.name)
    return diag
