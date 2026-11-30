"""osrs_paint_v2.py: STRUCTURAL face paint for the classic OSRS Gouraud client.  Every rule here is UNTESTED.

Built from research track R2 (SHADING-ANATOMY.md). What changed from osrs_paint.py (v1), and why:

  v1 (procedural)                                  v2 (structural)                         evidence (R2, cache rev 239)
  ---------------------------------------------    --------------------------------------  ---------------------------------
  per-face field (up, cavity, crease ...) + a     ONE TONE PER PLATE (faces of a key        plates explain 0.46-0.97 of real
  random tone offset per plane, then quantised    joined across folds < 30 deg); a tone     within-material L (eta2); real
                                                  changes only where the form folds or      geometry cues predict real L only
                                                  where the author says so                  weakly (median |r| <= 0.36) and
                                                                                            with flipping signs: no noise term
  per-face cavity + crease + up + random offset   PLATE-mean openness (main term) + plate   inside one material, real paint is
                                                  up; no random term; NO near-black from    lighter where open (plate r +0.36
                                                  occlusion (near-black only by role)       median) but real near-black sits on
                                                                                            exposed faces; ours put it in holes
  no notion of graphic darks                      ROLES: void / dark / body / light / glow  real near-black (L<15) on EXPOSED
                                                  regions an author tags; void = near-black faces: 5 of 9 models 7-28% of the
                                                  ON VISIBLE SURFACES (a graphic element,   exposed area; ours <= 5%. Real
                                                  not an occlusion term)                    voids sit on exposed faces (their
                                                                                            openness >= the rest on 4 of 7)
  flat/smooth left to the author                  smooth=True: every face smooth            0 of 10 real models (2017-2025) has
                                                  (render type 0): hard lines come from     a single flat-shaded face; none
                                                  PAINT steps, light stays continuous       splits a vertex normal
  hue/sat: one step down on darker faces          kept (PAINT-STUDY 2.3)
  strips: none                                    trim: narrow plates between larger        (design rule, weakly supported:
                                                  plates step `trim` tones (+ = lighter)    Torva light frame, Oathplate dark
                                                                                            grooves) -- UNTESTED

HELD-OUT RESULT (REPORT.md, board-02): WITHOUT a role map, v2's automatic plate field matched real Jagex paint WORSE
than v1 on all three test meshes (Torva +0.46 vs +0.71, Dizana -0.12 vs +0.31, Vorkath +0.28 vs +0.30). A 4-level
per-plate role map painted flat reached +0.61..+0.75. Use v2 with an AUTHORED `roles=` map and smooth=True; treat the
automatic mode as a starting point only.

Pure-array API (no bpy; cavity via craftgeo needs Blender's BVHTree for speed, or pass `openness`):
    res = paint_faces(V, F, keys, recipes, roles=None, openness=None, smooth=True)
    -> dict(h, s, l, render_types, plate, tone, field)
V (n,3) game units y-up; F (m,3) outward triangles (craftgeo conventions); keys: material key per face (None = leave
alone); roles: per face one of ROLES or None (None = 'body' with the plate field deciding the tone).
Binary API:   repaint_file(src_bin, dst_bin, keys, recipes, roles=None, smooth=True, openness=None)
              (patches only the colour stream, and with smooth=True the render-type stream: geometry, order,
              priorities, alpha, labels and texture data stay byte-identical)
Blender API:  paint_objects(objs, tag, recipes, role=None, smooth=True)   (tag(ob, poly) -> key | None,
              role(ob, poly) -> role | None); sets hsl_* materials like v1, and use_smooth on every polygon.
"""
import math, re, sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
TF = HERE.parents[1]
sys.path.insert(0, str(TF / 'studies/tools-blender-craft'))
import craftgeo as G          # read-only reuse: edges, cavity (BVHTree in Blender)

ROLES = ('void', 'dark', 'body', 'light', 'glow')

# spread = L steps from the darkest to the lightest plate tone of the material (not counting roles);
# tones = how many plate tones; ao = openness weight (share of the plate field); ao_cap = max steps a hidden plate
# may be darkened by openness; up = up-facing weight; height = height weight; trim = steps added to strip plates.
# Field weights LOCKED from the dev-set grid (r2_dev.py; dev = Oathplate, Justiciar, Twisted bow, Sol, Araxxor, Wardens
# pillar; the proof's test meshes Torva / Dizana / Vorkath were never used): up 0.3, openness 0.8, crease 0, height 0,
# no openness cap -- the configuration with the best dev median r_z (+0.28) and no dev model below 0 (v1 on dev: +0.13).
PRESETS = {
    'metal':   dict(spread=26, tones=5, up=0.3, height=0.0, ao=0.8, crease=0.0, ao_cap=None, trim=+2, hue_shadow=0, sat_shadow=0),
    'hued':    dict(spread=22, tones=5, up=0.3, height=0.0, ao=0.8, crease=0.0, ao_cap=None, trim=-1, hue_shadow=-1, sat_shadow=-1),
    'leather': dict(spread=20, tones=4, up=0.3, height=0.0, ao=0.8, crease=0.0, ao_cap=None, trim=-1, hue_shadow=-1, sat_shadow=-1),
    'accent':  dict(spread=24, tones=4, up=0.3, height=0.0, ao=0.8, crease=0.0, ao_cap=None, trim=+1, hue_shadow=-1, sat_shadow=0),
    'organic': dict(spread=18, tones=5, up=0.3, height=0.0, ao=0.8, crease=0.0, ao_cap=None, trim=0, hue_shadow=-1, sat_shadow=-1),
    'flat':    dict(spread=0, tones=1, up=0, height=0, ao=0, crease=0, ao_cap=None, trim=0, hue_shadow=0, sat_shadow=0),
}
# role levels relative to the material's base L (in units of spread), and absolute void lightness
ROLE_LEVEL = dict(dark=-0.75, body=0.0, light=+0.85)
ROLE_FIELD = 0.0         # share of the plate field kept inside a dark / light role
ROLE_BODY_FIELD = 0.25   # share of the plate field kept on body plates when a role map is given
VOID_L = 4
FOLD = 30.0        # plates: faces of one key and role joined across folds under FOLD degrees
STRIP = 0.12       # a plate is a strip when its mean face thinness (altitude / longest edge) is under this ...
STRIP_SHARE = 0.03  # ... and its area is under this share of its material


def recipe(preset, base, **over):
    """base (h, s, l) = the material's MID tone. Any PRESETS key can be overridden."""
    r = dict(PRESETS[preset]); r.update(over)
    h, s, l = base
    if not (0 <= h <= 63 and 0 <= s <= 7 and 0 <= l <= 127):
        raise ValueError(f'base outside 6-3-7 HSL: {base}')
    r.update(preset=preset, base=(int(h), int(s), int(l)))
    return r


def _plates(m, fa, fb, dih, keys, roles):
    parent = np.arange(m)

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]; i = parent[i]
        return i
    join = (keys[fa] == keys[fb]) & (roles[fa] == roles[fb]) & (np.abs(dih) < FOLD) & (keys[fa] != '')
    for i, j in zip(fa[join], fb[join]):
        ri, rj = find(i), find(j)
        if ri != rj:
            parent[max(ri, rj)] = min(ri, rj)
    roots = np.array([find(i) for i in range(m)])
    return np.unique(roots, return_inverse=True)[1].ravel()


def _wz(x, w):
    mu = (w * x).sum() / max(w.sum(), 1e-12)
    sd = math.sqrt(max((w * (x - mu) ** 2).sum() / max(w.sum(), 1e-12), 0))
    return (x - mu) / sd if sd > 1e-9 else np.zeros_like(x)


def paint_faces(V, F, keys, recipes, roles=None, openness=None, smooth=True, rays=48):
    V = np.asarray(V, float); F = np.asarray(F, int); m = len(F)
    keys = np.array([k if k is not None else '' for k in keys], object)
    roles = np.array([r if r is not None else 'body' for r in (roles if roles is not None else [None] * m)], object)
    bad = set(roles.tolist()) - set(ROLES)
    if bad:
        raise ValueError(f'unknown roles {bad}')
    paint = keys != ''
    n, c, a = G.face_frame(V, F)
    if openness is None:
        openness = G.cavity(V, F, mask=paint, rays=rays)
    openness = np.nan_to_num(np.asarray(openness, float), nan=1.0)
    fa, fb, ln, dih = G.edges(V, F)
    plate = _plates(m, fa, fb, dih, keys, roles)
    npl = plate.max() + 1
    A = np.bincount(plate, a, npl); Aw = np.maximum(A, 1e-12)
    pm = lambda x: (np.bincount(plate, a * x, npl) / Aw)
    up_p, op_p = pm(n[:, 1]), pm(openness)
    yv = V[np.unique(F[paint])][:, 1] if paint.any() else V[:, 1]
    hgt_p = (pm(c[:, 1]) - yv.min()) / max(np.ptp(yv), 1e-9)
    e0 = np.linalg.norm(V[F[:, 1]] - V[F[:, 0]], axis=1); e1 = np.linalg.norm(V[F[:, 2]] - V[F[:, 1]], axis=1)
    e2 = np.linalg.norm(V[F[:, 0]] - V[F[:, 2]], axis=1); emax = np.maximum(np.maximum(e0, e1), e2)
    tot = np.zeros(m); cc = np.zeros(m)
    for idx in (fa, fb):
        np.add.at(tot, idx, ln); np.add.at(cc, idx, ln * (dih <= -FOLD))
    cre_p = pm(cc / np.where(tot == 0, 1, tot))
    thin_p = pm(2 * a / np.maximum(emax, 1e-9) / np.maximum(emax, 1e-9))
    pkey = np.array([''] * npl, object); prole = np.array(['body'] * npl, object)
    pkey[plate] = keys; prole[plate] = roles
    H = np.zeros(m, int); S = np.zeros(m, int); L = np.zeros(m, int)
    tone_p = np.zeros(npl); field_p = np.zeros(npl)
    for key, r in recipes.items():
        sel = (pkey == key)
        if not sel.any():
            continue
        bh, bs, bl = r['base']
        w = A[sel]
        # the plate field: facing + height + a weak, capped openness term (hidden plates a little darker, never darkest)
        f = (r['up'] * _wz(up_p[sel], w) + r['height'] * _wz(hgt_p[sel], w) + r['ao'] * _wz(op_p[sel], w)
             - r.get('crease', 0) * _wz(cre_p[sel], w))
        f = _wz(f, w) if np.any(f) else f
        field_p[sel] = f
        # tones by area quantile of the field: `tones` levels across the spread
        T = max(int(r['tones']), 1)
        if T > 1:
            order = np.argsort(f); cw = np.cumsum(w[order]) / w.sum()
            q = np.empty(len(f)); q[order] = cw - w[order] / (2 * w.sum())
            lev = np.minimum((q * T).astype(int), T - 1)
            tone = bl + (lev / (T - 1) - 0.5) * r['spread']
        else:
            tone = np.full(len(f), float(bl))
        # cap how much darker than base a HIDDEN plate may go because of openness
        if r.get('ao_cap') is not None:
            hidden = op_p[sel] < 0.6
            tone = np.where(hidden & (tone < bl - r['ao_cap']), np.maximum(tone, bl - r['ao_cap']), tone)
        # strips (narrow, small plates): trim offset in tone steps
        step = r['spread'] / max(T - 1, 1)
        strip = (thin_p[sel] < STRIP) & (w < STRIP_SHARE * w.sum())
        tone = tone + strip * r['trim'] * step
        # roles
        rl = prole[sel]
        for role, lv in ROLE_LEVEL.items():
            if role == 'body':
                continue
            rs = rl == role
            tone[rs] = bl + lv * r['spread'] + (tone[rs] - bl) * ROLE_FIELD
        rb = rl == 'body'
        if rl.size and (rl != 'body').any():          # with a role map, body plates keep only part of the field
            tone[rb] = bl + (tone[rb] - bl) * ROLE_BODY_FIELD
        tone[rl == 'void'] = VOID_L
        tone_p[sel] = tone
    # neighbouring plates of one key that fold >= 45 deg but landed on the same tone: the less open one a step darker
    for i, j, d in zip(plate[fa], plate[fb], dih):
        if i != j and pkey[i] == pkey[j] and pkey[i] in recipes and abs(d) >= 45 and round(tone_p[i]) == round(tone_p[j]) \
                and prole[i] not in ('void', 'glow') and prole[j] not in ('void', 'glow'):
            r = recipes[pkey[i]]
            k = i if op_p[i] <= op_p[j] else j
            tone_p[k] -= max(2.0, r['spread'] / max(r['tones'] - 1, 1) / 2)
    for key, r in recipes.items():
        sel = keys == key
        if not sel.any():
            continue
        bh, bs, bl = r['base']
        t = tone_p[plate[sel]]
        Lk = np.clip(np.round(t), 2, 126).astype(int)
        dark = (bl - t) / max(r['spread'] / 2, 1)          # + = darker than base
        Hk = np.where(dark > 0.5, bh + r['hue_shadow'], bh) % 64
        Sk = np.clip(np.where(dark > 0.5, bs + r['sat_shadow'], bs), 0, 7)
        rl = roles[sel]
        Lk[rl == 'void'] = VOID_L; Sk[rl == 'void'] = np.minimum(bs, 1)
        Lk[rl == 'glow'] = bl; Hk[rl == 'glow'] = bh; Sk[rl == 'glow'] = bs
        H[sel], S[sel], L[sel] = Hk, Sk, Lk
    rt = np.zeros(m, int) if smooth else None
    return dict(h=H, s=S, l=L, render_types=rt, plate=plate, tone=tone_p[plate], field=field_p[plate],
                openness=openness)


def pack(h, s, l):
    return ((np.asarray(h, np.int64) & 63) << 10) | ((np.asarray(s, np.int64) & 7) << 7) | (np.asarray(l, np.int64) & 127)


# ------------------------------------------------------------------------------------------------ binary layer
def repaint_file(src, dst, keys, recipes, roles=None, smooth=True, openness=None):
    """Repaint a single-part model file in place of its colours (and render types when smooth). keys/roles per face
    in FILE order. Returns paint_faces' dict."""
    sys.path.insert(0, str(TF / 'tools'))
    sys.path.insert(0, str(TF / 'studies/research-r2-jagex-shading'))
    import osrscache as OC
    import r2lib
    data = Path(src).read_bytes()
    md = OC.decode_model(data)
    V = np.array(md['vertices'], float); V[:, 1] *= -1
    F = np.array(md['faces'], int)[:, ::-1]
    res = paint_faces(V, F, keys, recipes, roles=roles, openness=openness, smooth=smooth)
    cols = np.where(np.array([k is not None for k in keys]), pack(res['h'], res['s'], res['l']), np.array(md['colors']))
    rt = None
    if smooth and r2lib.streams(data)['render'] is not None:
        rt = np.where(np.array(md['render_types'] or [0] * len(F)) >= 2, md['render_types'] or 0, 0)
    Path(dst).write_bytes(r2lib.patch(data, colors=cols.tolist(), render_types=rt))
    return res


# ------------------------------------------------------------------------------------------------ Blender layer
MAT = re.compile(r'hsl_(\d+)_(\d+)_(\d+)(_flat)?(?:_p(\d+))?(?:_d(-?\d+))?(?:_t(\d+))?(?:_a(\d+))?(?:\.\d+)?')


def paint_objects(objs, tag, recipes, role=None, smooth=True, rays=48):
    """Blender: paint mesh objects jointly. tag(ob, poly) -> key | None; role(ob, poly) -> role | None.
    smooth=True drops every _flat suffix and sets use_smooth (the client draws them Gouraud). Keeps _p/_d/_t/_a."""
    sys.path.insert(0, str(TF / 'studies/tools-blender-craft'))
    sys.path.insert(0, str(TF / 'tools'))
    import osrs_paint as v1
    import blender_kit as kit
    kit._mats.clear()
    objs = [o for o in objs if o.type == 'MESH']
    V, F, src = v1.mesh_arrays(objs)
    cache = {}
    keys, roles = [], []
    for ob, pi in src:
        k = (ob.name, pi)
        if k not in cache:
            cache[k] = (tag(ob, pi), role(ob, pi) if role else None)
        keys.append(cache[k][0]); roles.append(cache[k][1])
    res = paint_faces(V, F, keys, recipes, roles=roles, smooth=smooth, rays=rays)
    done = set()
    for i, (ob, pi) in enumerate(src):
        if (ob.name, pi) in done or keys[i] is None:
            continue
        done.add((ob.name, pi))
        poly = ob.data.polygons[pi]
        old = ob.data.materials[poly.material_index].name if ob.data.materials else ''
        mt = MAT.fullmatch(old)
        flat = bool(mt and mt[4]) and not smooth
        prio = int(mt[5]) if mt and mt[5] else None
        depth = int(mt[6]) if mt and mt[6] else None
        alpha = int(mt[8]) if mt and mt[8] else 0
        mtl = kit.mat(int(res['h'][i]), int(res['s'][i]), int(res['l'][i]), flat=flat, prio=prio, depth=depth, alpha=alpha)
        if ob.data.materials.find(mtl.name) < 0:
            ob.data.materials.append(mtl)
        poly.material_index = ob.data.materials.find(mtl.name)
        if smooth:
            poly.use_smooth = True
    return res
