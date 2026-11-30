"""env_study.py: measure real revision-239 scenery (loc) models for the environment craft study.  Read only.

    P env_study.py measure          -> data/study.json (every number per model)
    P env_study.py table            -> data/tables.md, data/bands.json (per-category bands used by envcheck.py)

P = <PYTHON> -I -B.  Cache-derived numbers stay on this machine.

Models are read exactly as the client places them with shape 10: the definition's models for that shape, merged,
recoloured, scaled by the definition's scale opcodes; game units y UP (craftgeo.from_cache), x/z centred on the
footprint the way the client centres a size-N loc (the model's origin is the footprint centre).

Per model (opaque faces unless said):
  footprint fill   share of the def footprint (size_x x size_z x 128^2) covered by the model's ground projection
                   (8-unit raster of every drawn triangle); bbox fill = bbox area / footprint area; overhang = projected
                   area outside the footprint / footprint area
  contact          share of covered raster cells with geometry at y <= 6 (the model sits on the ground there);
                   base = lowest y; sunk = how far it goes below 0 (a ground cut); skirt = area share of up-facing faces
                   below y 12 that reach outside the footprint (a ground skirt)
  height ratio     height / (128 x max(size))
  density          triangles per footprint tile
  shading          flat share (render type 1) by faces; merge_normals opcode 22
  folds            edge length (welded 0.5) by |dihedral|: planar < 8, soft 8-30, firm 30-50, sharp >= 50; concave
                   <= -30 (gapcheck C9 proxy); ALL edges, and in-colour edges only (paint does not change)
  planar regions   coplanar regions (folds < 5 deg): area-weighted mean region area (units^2) and the share of area in
                   regions of >= 4 triangles ("broad planes")
  paint            L p10/50/90 (area-weighted, bare faces), main hue family's p10..p90 span and tone count, colour
                   count, hue families, r(L, up), r(L, height), dark share (L < 20), paint change across planar edges
                   (flat_change_share, the "flat-area paint variation" of PAINT-STUDY.md)
  textures/alpha   textured area share and ids; translucent area share and alpha values; priorities
  motion           classic sequence: frames, cycles, vertex labels moved by any frame (vs static), share of faces
                   that move, transform kinds used (1 translate, 2 rotate, 3 scale, 5 alpha), max displacement
"""
import collections, json, math, pathlib, sys

import numpy as np

sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent
TF = HERE.parents[1]
sys.path[:0] = [str(TF / 'studies/research-effects2'), str(TF / 'studies/tools-blender-craft')]
import objlib
from fxlib import names, oc, al
import craftgeo as G

DATA = HERE / 'data'

# (id, category, where / why).  2019-2025 content except where noted.
STUDY = [
    # A  monumental stone / metal architecture
    (52490, 'arch', 'Fortis Colosseum arena pillar 3x3 (Varlamore 2024)'),
    (52401, 'arch', 'Civitas illa Fortis temple pillar 2x2 (Varlamore 2024)'),
    (51404, 'arch', 'Ruins of Ralos / Cam Torum temple pillar, broken 2x2 (Varlamore 2024)'),
    (45582, 'arch', 'Tombs of Amascut Wardens pillar 2x2 (2022)'),
    (44296, 'arch', 'Necropolis obelisk 4x3 (Tombs of Amascut surface, 2022)'),
    (44111, 'arch', 'Desert rock steps 2x2 (Necropolis, 2022): stair / plinth block'),
    # B  animated raid set-pieces and translucent hazards
    (56976, 'animated', 'Cam Torum brazier 2x2 (Varlamore 2024): the Solar Brazier benchmark'),
    (56710, 'animated', 'Moon-puzzle brazier, lit 1x1 (Varlamore 2024)'),
    (45866, 'animated', 'Akkha teleport crystal 2x2 (Tombs of Amascut, 2022): floating crystal'),
    (52447, 'animated', 'Civitas fountain 3x3 (Varlamore 2024)'),
    (51424, 'animated', 'Ancient fountainhead 2x2 (Ruins of Ralos, 2024)'),
    (56249, 'animated', "Yama's glowing portal 3x3 (2025)"),
    # C  organic scenery
    (52449, 'organic', 'Varlamore cypress tree, medium 2x2 (2024)'),
    (36672, 'organic', 'Prifddinas tree 2x2 (2019)'),
    (55122, 'organic', 'Auburnvale pine tree 2x2 (Varlamore 2025, 3 models)'),
    (57221, 'organic', 'Custodia large roots 3x1 (Varlamore 2025)'),
    (48569, 'organic', 'Stranglewood big rock 2x2 (Desert Treasure II, 2023)'),
    (44109, 'organic', 'Desert rock outcrop 2x2 (Tombs of Amascut surface, 2022)'),
    (36370, 'organic', 'Prifddinas crystal support, large 3x3 (2019)'),
    (36217, 'organic', 'Prifddinas crystal outcrop 1x1 (2019): ore crystal cluster'),
]
CATS = {'arch': 'A  Monumental architecture', 'animated': 'B  Animated set-pieces / translucent',
        'organic': 'C  Organic scenery'}


def merged(d):
    shape = objlib.shape_for(d)
    ms = [oc.model(m) for m in objlib.models_for(d, shape)]
    m = dict(vertices=[], faces=[], colors=[], alpha=[], render_types=[], face_textures=[], priorities=[],
             vertex_skins=[], face_skins=[])
    for x in ms:
        o = len(m['vertices'])
        m['vertices'] += [list(v) for v in x['vertices']]
        m['faces'] += [(a + o, b + o, c + o) for a, b, c in x['faces']]
        n = len(x['faces'])
        for k, dflt in (('colors', 0), ('alpha', 0), ('render_types', 0), ('face_textures', -1), ('priorities', 0),
                        ('face_skins', 0)):
            v = x.get(k)
            m[k] += list(v) if v else [dflt] * n
        m['vertex_skins'] += list(x['vertex_skins'] or [0] * len(x['vertices']))
    if d['recolor']:
        rc = dict(d['recolor']); m['colors'] = [rc.get(c, c) for c in m['colors']]
    sx, sy, sz = d['scale']
    m['vertices'] = [[x * sx // 128, y * sy // 128, z * sz // 128] for x, y, z in m['vertices']]
    return m, shape, len(ms)


def raster_cover(V, F, cell=8.0):
    """set of (i, k) raster cells (x, z) touched by the ground projection of the triangles."""
    cells = set()
    for tri in V[F]:
        p = tri[:, [0, 2]]
        lo = np.floor(p.min(0) / cell).astype(int); hi = np.floor(p.max(0) / cell).astype(int)
        a, b, c = p
        den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        for i in range(lo[0], hi[0] + 1):
            for k in range(lo[1], hi[1] + 1):
                q = np.array([(i + .5) * cell, (k + .5) * cell])
                if abs(den) < 1e-9:
                    cells.add((i, k)); continue
                w1 = ((b[1] - c[1]) * (q[0] - c[0]) + (c[0] - b[0]) * (q[1] - c[1])) / den
                w2 = ((c[1] - a[1]) * (q[0] - c[0]) + (a[0] - c[0]) * (q[1] - c[1])) / den
                r = cell * 0.75 / max(np.linalg.norm(b - a), np.linalg.norm(c - a), 1e-9)
                if w1 >= -r and w2 >= -r and 1 - w1 - w2 >= -r:
                    cells.add((i, k))
    return cells


def regions(m, fa, fb):
    parent = np.arange(m)

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    for i, j in zip(fa, fb):
        ri, rj = find(i), find(j)
        if ri != rj:
            parent[max(ri, rj)] = min(ri, rj)
    return np.array([find(i) for i in range(m)])


def geometry(V, F, colors, size, flat):
    n, c, a = G.face_frame(V, F)
    A = a.sum()
    lo, hi = V[np.unique(F)].min(0), V[np.unique(F)].max(0)
    ext = hi - lo
    fx, fz = size[0] * 128, size[1] * 128
    cell = 8.0
    cov = raster_cover(V, F, cell)
    inside = {(i, k) for i, k in cov if -fx / 2 <= (i + .5) * cell <= fx / 2 and -fz / 2 <= (k + .5) * cell <= fz / 2}
    out_cells = len(cov) - len(inside)
    foot_cells = (fx / cell) * (fz / cell)
    # contact: covered cells that hold geometry at y <= 6
    low = V[:, 1] <= 6
    lowcells = set()
    for tri in F[low[F].any(1)]:
        pts = V[tri][low[tri]]
        for p in pts:
            lowcells.add((int(math.floor(p[0] / cell)), int(math.floor(p[2] / cell))))
    fa, fb, ln, dih = G.edges(V, F)
    same = colors[fa] == colors[fb]
    L = ln.sum() or 1; Ls = ln[same].sum() or 1
    ad = np.abs(dih)

    def bands(mask, tot):
        return dict(planar=float(ln[mask & (ad < 8)].sum() / tot), soft=float(ln[mask & (ad >= 8) & (ad < 30)].sum() / tot),
                    firm=float(ln[mask & (ad >= 30) & (ad < 50)].sum() / tot), sharp=float(ln[mask & (ad >= 50)].sum() / tot),
                    concave=float(ln[mask & (dih <= -30)].sum() / tot))
    allm = np.ones(len(ln), bool)
    cop = ad < 5
    reg = regions(len(F), fa[cop], fb[cop])
    cnt = collections.Counter(reg.tolist())
    rarea = collections.defaultdict(float)
    for r_, ar in zip(reg, a):
        rarea[r_] += ar
    big = np.array([cnt[r_] >= 4 for r_ in reg])
    mean_region = float(sum(v * v for v in rarea.values()) / max(A, 1e-9))     # area-weighted mean region area
    skirt = (n[:, 1] > 0.9) & (c[:, 1] < 12) & ((np.abs(c[:, 0]) > fx / 2) | (np.abs(c[:, 2]) > fz / 2))
    return dict(
        faces=int(len(F)), extent=[round(float(x), 1) for x in ext], base=round(float(lo[1]), 1),
        top=round(float(hi[1]), 1), sunk=round(float(max(0.0, -lo[1])), 1),
        height_ratio=round(float(hi[1] - max(lo[1], 0)) / (128 * max(size)), 3),
        footprint_fill=round(len(inside) / foot_cells, 3),
        bbox_fill=round(float(min(ext[0], fx) * min(ext[2], fz) / (fx * fz)), 3),
        overhang=round(out_cells / foot_cells, 3),
        contact=round(len(lowcells & cov) / max(len(cov), 1), 3),
        skirt_share=round(float(a[skirt].sum() / A), 4),
        tris_per_tile=round(len(F) / (size[0] * size[1]), 1),
        flat_share=round(float(flat.mean()), 3),
        folds_all={k: round(v, 3) for k, v in bands(allm, L).items()},
        folds_in_colour={k: round(v, 3) for k, v in bands(same, Ls).items()},
        mean_region_area=round(mean_region, 1),
        broad_plane_share=round(float(a[big].sum() / A), 3),
        mean_tri_area=round(float(A / len(F)), 1),
        up_area_share=round(float(a[n[:, 1] > 0.9].sum() / A), 3))


def paint(V, F, colors, tex, alpha):
    n, c, a = G.face_frame(V, F)
    h, s, l = G.hsl_split(colors)
    bare = tex < 0
    A = a.sum()
    out = dict(textured_share=round(float(a[~bare].sum() / A), 3),
               textures=sorted(set(int(t) for t in tex[~bare])),
               colours=int(len(set(colors[bare].tolist()))))
    if not bare.any():
        return out
    ab = a[bare]; Lb = l[bare].astype(float)
    fam = collections.defaultdict(float)
    for hh, ss, ar in zip(h[bare], s[bare], ab):
        fam[(int(hh) // 4, int(ss) >= 3)] += ar           # hue family: 4 hue steps, grey vs saturated
    main = max(fam, key=fam.get)
    sel = np.array([(int(hh) // 4, int(ss) >= 3) == main for hh, ss in zip(h[bare], s[bare])])
    hgt = (c[bare, 1] - V[:, 1].min()) / max(np.ptp(V[:, 1]), 1e-9)
    fa, fb, ln, dih = G.edges(V, F)
    ok = bare[fa] & bare[fb]
    planar = ok & (np.abs(dih) < 8)
    chg = colors[fa] != colors[fb]
    out.update(
        L_p10=round(G.wquant(Lb, ab, .1), 1), L_p50=round(G.wquant(Lb, ab, .5), 1), L_p90=round(G.wquant(Lb, ab, .9), 1),
        main_family=dict(hue_bin=main[0] * 4, saturated=main[1], area_share=round(fam[main] / ab.sum(), 3),
                         span=round(G.wquant(Lb[sel], ab[sel], .9) - G.wquant(Lb[sel], ab[sel], .1), 1),
                         tones=int(len(set(l[bare][sel].tolist())))),
        families=len([k for k, v in fam.items() if v / ab.sum() >= 0.03]),
        sat_p50=round(G.wquant(s[bare].astype(float), ab, .5), 1),
        r_L_up=round(G.wcorr(Lb, n[bare, 1], ab), 3), r_L_height=round(G.wcorr(Lb, hgt, ab), 3),
        dark_share=round(float(ab[Lb < 20].sum() / ab.sum()), 3),
        flat_change_share=round(float(ln[planar & chg].sum() / max(ln[planar].sum(), 1e-9)), 3))
    return out


LIGHT = np.array([-50.0, -10.0, -50.0])


def brightness(Vc, F, rt, ambient, contrast):
    """The client's loc light (location_merge.rs / world_mesh.rs: model.light(64 + ambient, 768 + contrast x 5,
    (-50, -10, -50)); model_light.rs): per face, the brightness that multiplies the painted L (/128). Vc: CACHE
    coordinates (y down), F: cache winding. Smooth faces (render type 0) average their three vertex normals (mean of
    the incident faces' unit normals x 256); flat faces (type 1) use the face normal with a 1.5x divisor."""
    t = Vc[F]
    nr = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    nl = np.linalg.norm(nr, axis=1); nl[nl == 0] = 1
    nu = nr / nl[:, None] * 256
    vn = np.zeros_like(Vc, float); cnt = np.zeros(len(Vc))
    for k in range(3):
        np.add.at(vn, F[:, k], nu); np.add.at(cnt, F[:, k], 1)
    vn /= np.maximum(cnt, 1)[:, None]
    length = int(math.sqrt((LIGHT ** 2).sum()))
    den = (768 + 5 * contrast) * length >> 8
    smooth = ambient + 64 + (vn[F] @ LIGHT).mean(1) / den
    flat = ambient + 64 + (nu @ LIGHT) / (den + den // 2)
    return np.where((rt & 1) == 1, flat, smooth)


def lit(Vc, F, rt, colors, area, ambient, contrast):
    b = brightness(Vc, F, rt, ambient, contrast)
    L = (colors & 127).astype(float)
    shown = np.clip(np.floor(L * b / 128), 2, 126)
    w = area

    def r2(x, y):
        r = G.wcorr(x, y, w)
        return round(float(r * r), 3) if r == r else 0.0
    return dict(lit_L_p10=round(G.wquant(shown, w, .1), 1), lit_L_p50=round(G.wquant(shown, w, .5), 1),
                lit_L_p90=round(G.wquant(shown, w, .9), 1),
                lit_span=round(G.wquant(shown, w, .9) - G.wquant(shown, w, .1), 1),
                brightness_p10=round(G.wquant(b, w, .1), 1), brightness_p90=round(G.wquant(b, w, .9), 1),
                r2_light=r2(shown, b), r2_paint=r2(shown, L))


def motion(d, m):
    if d['anim'] is None:
        return None
    s = al.sequence(d['anim'])
    if s['cached_animation'] is not None:
        return dict(kind='skeletal', cycles=objlib.seq_cycles(s), randomstart=d['randomstart'])
    seq, bid, base, frames = al.sequence_frames(d['anim'])
    labels = m['vertex_skins']
    rest = [list(v) for v in m['vertices']]
    moved = np.zeros(len(rest), bool)
    kinds = collections.Counter()
    maxd = 0.0
    alpha_labels = set()
    for fr in frames:
        for g, val in fr['groups'].items():
            kinds[base['types'][g]] += 1
            if base['types'][g] == 5:
                alpha_labels |= set(base['labels'][g])
        vv = [list(v) for v in rest]
        al.apply_frame(vv, labels, fr, base, mask=seq.get('interleave'))
        dv = np.linalg.norm(np.array(vv, float) - np.array(rest, float), axis=1)
        moved |= dv > 0.5
        maxd = max(maxd, float(dv.max()) if len(dv) else 0)
    F = np.array(m['faces'], int)
    face_moves = moved[F].any(1)
    lab = np.array(labels)
    moving_labels = sorted(set(lab[moved].tolist())); static_labels = sorted(set(lab[~moved].tolist()) - set(moving_labels))
    fs = np.array(m['face_skins'])
    return dict(kind='classic', frames=len(frames), cycles=int(sum(seq['lengths'])), loop=seq.get('loop_frames'),
                randomstart=d['randomstart'], base=bid, moving_vertex_share=round(float(moved.mean()), 3),
                moving_face_share=round(float(face_moves.mean()), 3), moving_labels=len(moving_labels),
                static_labels=len(static_labels), label_count=len(set(labels)),
                transform_kinds={int(k): int(v) for k, v in sorted(kinds.items())},
                alpha_face_labels=sorted(alpha_labels), faces_with_alpha_label=int(np.isin(fs, list(alpha_labels)).sum()) if alpha_labels else 0,
                max_displacement=round(maxd, 1))


def measure_one(oid, cat, why):
    d = objlib.obj(oid)
    m, shape, nmodels = merged(d)
    g = G.from_cache(dict(vertices=[tuple(v) for v in m['vertices']], faces=m['faces'], colors=m['colors'],
                          face_textures=m['face_textures'], alpha=m['alpha'], render_types=m['render_types']),
                     keep_translucent=True)
    V, Fall = g['V'], g['F']
    alpha = g['alpha']; rt = np.array(m['render_types'])
    drawn = g['keep']
    opaque = drawn & (alpha == 0)
    F = Fall[opaque]
    col = g['colors'][opaque]; tex = g['textures'][opaque]
    flat = (rt[opaque] & 1) == 1
    _, _, aa = G.face_frame(V, Fall)
    trans = drawn & (alpha > 0)
    row = dict(id=oid, symbol=names(6).get(oid, ''), name=d['name'], category=cat, why=why, size=d['size'],
               shape=shape, models=nmodels, ambient=d['ambient'], contrast=d['contrast'],
               ambient_client=d['ambient'], contrast_client=d['contrast'] * 5,
               merge_normals=d['merge_normals'], shadow=d['shadow'], solid=d['interact'] != 0, scale=d['scale'],
               mirror=d['mirror'], anim=d['anim'], randomstart=d['randomstart'],
               vertices=len(m['vertices']), faces_all=len(m['faces']),
               hidden_faces=int((~drawn).sum()),
               translucent_area_share=round(float(aa[trans].sum() / max(aa[drawn].sum(), 1e-9)), 3),
               alpha_values=sorted(set(int(x) for x in alpha[trans])),
               priorities=sorted(set(int(p) for p in m['priorities'])),
               vertex_labels=len(set(m['vertex_skins'])), face_labels=len(set(m['face_skins'])))
    # silhouette / footprint / folds over every DRAWN face (translucent included: a crystal or portal is mostly
    # translucent); paint over opaque faces when there are any
    row.update(geometry(V, Fall[drawn], g['colors'][drawn], d['size'], (rt[drawn] & 1) == 1))
    row['opaque_share'] = round(float(aa[opaque].sum() / max(aa[drawn].sum(), 1e-9)), 3)
    row['paint'] = paint(V, F, col, tex, alpha[opaque]) if opaque.any() else paint(V, Fall[drawn], g['colors'][drawn], g['textures'][drawn], alpha[drawn])
    Vc = np.array(m['vertices'], float); Fc = np.array(m['faces'], int)
    sel = opaque if opaque.any() else drawn
    selb = sel & (g['textures'] < 0)
    row['light'] = lit(Vc, Fc[selb], rt[selb], g['colors'][selb], aa[selb], d['ambient'], d['contrast'])
    if trans.any():
        row['paint_translucent'] = paint(V, Fall[trans], g['colors'][trans], g['textures'][trans], alpha[trans])
    try:
        row['motion'] = motion(d, m)
    except Exception as e:
        row['motion'] = dict(kind='error', error=str(e)[:80])
    return row


def measure():
    DATA.mkdir(exist_ok=True)
    rows = []
    for oid, cat, why in STUDY:
        r = measure_one(oid, cat, why)
        rows.append(r)
        print(f"{oid} {r['symbol'][:36]:36s} f{r['faces']:5d} fill {r['footprint_fill']:.2f} h/t {r['height_ratio']:.2f} "
              f"flat {r['flat_share']:.2f} conc {r['folds_all']['concave']:.3f} tex {r['paint']['textured_share']:.2f} "
              f"L {r['paint'].get('L_p10')}/{r['paint'].get('L_p90')} amb {r['ambient']} con {r['contrast']} "
              f"mot {(r['motion'] or {}).get('moving_face_share')}", flush=True)
    (DATA / 'study.json').write_text(json.dumps(rows, indent=1), encoding='utf-8')


# ------------------------------------------------------------------ tables and bands
KEYS = [('footprint_fill', 'footprint fill'), ('overhang', 'overhang'), ('contact', 'ground contact'),
        ('height_ratio', 'height / tile'), ('tris_per_tile', 'tris / tile'), ('flat_share', 'flat share'),
        ('folds_all.concave', 'concave folds'), ('folds_all.firm', 'firm folds'), ('folds_all.planar', 'planar edges'),
        ('broad_plane_share', 'broad planes'), ('paint.main_family.span', 'main ramp span'),
        ('paint.main_family.tones', 'main tones'), ('paint.flat_change_share', 'flat-area paint change'),
        ('paint.textured_share', 'textured share'), ('translucent_area_share', 'translucent share'),
        ('ambient', 'ambient (stored)'), ('contrast', 'contrast (stored)'), ('paint.L_p50', 'L p50'),
        ('paint.dark_share', 'dark share'), ('paint.r_L_up', 'r(L, up)'), ('paint.r_L_height', 'r(L, height)'),
        ('light.lit_L_p50', 'lit L p50'), ('light.lit_span', 'lit L span p10..p90'),
        ('light.r2_light', 'lit variance from light'), ('light.r2_paint', 'lit variance from paint')]


def get(r, k):
    for part in k.split('.'):
        r = r.get(part) if isinstance(r, dict) else None
        if r is None:
            return None
    return r


def table():
    rows = json.loads((DATA / 'study.json').read_text())
    bands = {}
    for cat in CATS:
        rs = [r for r in rows if r['category'] == cat]
        bands[cat] = {}
        for k, _ in KEYS:
            v = [get(r, k) for r in rs]; v = [float(x) for x in v if x is not None]
            if v:
                bands[cat][k] = dict(min=min(v), p25=float(np.percentile(v, 25)), median=float(np.median(v)),
                                     p75=float(np.percentile(v, 75)), max=max(v), n=len(v))
    allv = {}
    for k, _ in KEYS:
        v = [get(r, k) for r in rows]; v = [float(x) for x in v if x is not None]
        allv[k] = dict(min=min(v), p25=float(np.percentile(v, 25)), median=float(np.median(v)),
                       p75=float(np.percentile(v, 75)), max=max(v), n=len(v))
    bands['all'] = allv
    (DATA / 'bands.json').write_text(json.dumps(bands, indent=1), encoding='utf-8')
    L = []
    L.append('| id | model | size | tris | tris/tile | fill | overhang | contact | base | h/tile | flat | planar | firm | concave | broad planes | amb / con |')
    L.append('|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|')
    for r in rows:
        f = r['folds_all']
        L.append(f"| {r['id']} | {r['symbol']} | {r['size'][0]}x{r['size'][1]} | {r['faces']} | {r['tris_per_tile']:.0f} | "
                 f"{r['footprint_fill']:.2f} | {r['overhang']:.2f} | {r['contact']:.2f} | {r['base']:.0f} | {r['height_ratio']:.2f} | "
                 f"{r['flat_share']:.2f} | {f['planar']:.2f} | {f['firm']:.2f} | {f['concave']:.3f} | {r['broad_plane_share']:.2f} | "
                 f"{r['ambient']} / {r['contrast']} |")
    L.append('')
    L.append('| id | L p10/50/90 | main family (hue, sat) span / tones | colours | families | flat-area change | r(L,up) | r(L,h) | dark | textured (ids) | translucent (alpha) | priorities |')
    L.append('|---|---|---|---|---|---|---|---|---|---|---|---|')
    for r in rows:
        p = r['paint']; mf = p.get('main_family', {})
        L.append(f"| {r['id']} | {p.get('L_p10')}/{p.get('L_p50')}/{p.get('L_p90')} | h{mf.get('hue_bin')} {'sat' if mf.get('saturated') else 'grey'} "
                 f"{mf.get('span')} / {mf.get('tones')} | {p['colours']} | {p.get('families')} | {p.get('flat_change_share')} | {p.get('r_L_up')} | "
                 f"{p.get('r_L_height')} | {p.get('dark_share')} | {p['textured_share']:.2f} {p['textures'][:4]} | "
                 f"{r['translucent_area_share']:.2f} {r['alpha_values'][:5]} | {r['priorities']} |")
    L.append('')
    L.append('| id | painted L p10/50/90 | lit L p10/50/90 (client light, def ambient/contrast) | lit span | brightness p10..p90 (/128) | r2 light | r2 paint |')
    L.append('|---|---|---|---|---|---|---|')
    for r in rows:
        p = r['paint']; li = r['light']
        L.append(f"| {r['id']} | {p.get('L_p10')}/{p.get('L_p50')}/{p.get('L_p90')} | {li['lit_L_p10']}/{li['lit_L_p50']}/{li['lit_L_p90']} | "
                 f"{li['lit_span']} | {li['brightness_p10']}..{li['brightness_p90']} | {li['r2_light']} | {li['r2_paint']} |")
    L.append('')
    L.append('| id | anim | kind | frames / cycles | randomstart | labels moving / static | faces moving | transforms (1 move, 2 rot, 3 scale, 5 alpha) | max move |')
    L.append('|---|---|---|---|---|---|---|---|---|')
    for r in rows:
        mo = r['motion']
        if not mo:
            continue
        if mo['kind'] != 'classic':
            L.append(f"| {r['id']} | {r['anim']} | {mo['kind']} | - / {mo.get('cycles')} | {r['randomstart']} | | | | |"); continue
        L.append(f"| {r['id']} | {r['anim']} | classic | {mo['frames']} / {mo['cycles']} | {mo['randomstart']} | {mo['moving_labels']} / {mo['static_labels']} | "
                 f"{mo['moving_face_share']:.2f} | {mo['transform_kinds']} | {mo['max_displacement']} |")
    L.append('')
    L.append('Bands per category (min / p25 / median / p75 / max):')
    L.append('')
    L.append('| measure | ' + ' | '.join(CATS[c] for c in CATS) + ' |')
    L.append('|---|' + '---|' * len(CATS))
    for k, lab in KEYS:
        cells = []
        for c in CATS:
            b = bands[c].get(k)
            cells.append('n/a' if not b else f"{b['min']:.3g} / {b['p25']:.3g} / {b['median']:.3g} / {b['p75']:.3g} / {b['max']:.3g}")
        L.append(f'| {lab} | ' + ' | '.join(cells) + ' |')
    (DATA / 'tables.md').write_text('\n'.join(L) + '\n', encoding='utf-8')
    print('\n'.join(L))


if __name__ == '__main__':
    {'measure': measure, 'table': table}[sys.argv[1]]()
