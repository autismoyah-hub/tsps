"""armlib.py: loaders and measures for research-armour-craft (helms and armour sets). Private: cache-derived numbers.

Frame: worn space, game units, y UP (feet 0, collar ~164, crown 196), x = the wearer's left is +x, front is -z.
Meshes are loaded through craftgeo.from_cache (y flipped AND winding reversed, so (b-a)x(c-a) points out).
Imported by armour_study.py (the survey), armourcheck.py (the CLI checker), boards.py and armour_recipes.py.
"""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import sys, math, json, pathlib
import numpy as np

sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent
ROOT = pathlib.Path(_AP.fix('<ROOT>'))
BB = ROOT / 'builds'
for p in (ROOT / 'tools', BB / 'research-items', BB / 'research-fit', BB / 'tools-blender-craft'):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
import osrscache                    # noqa: E402
import itemlib as IL                # noqa: E402  (research-items: item definitions, client exes)
import craftgeo as G                # noqa: E402
import osrs_paint as OP             # noqa: E402
import fitlib                       # noqa: E402  (research-fit: bare head, stand-off rays)
import lib as FL                    # noqa: E402  (research-fit: kits)
from scipy import ndimage           # noqa: E402
from scipy.spatial import ConvexHull  # noqa: E402

PY = _AP.fix(r'<PYTHON>')
OUT_RENDER = ROOT / 'render' / 'research-armour-craft-proof'

# ------------------------------------------------------------------------------------------------ registry
# Helms. group: ACC accepted by the owner / REJ rejected / REF unjudged real (descriptive only) / NEW unjudged ours.
REAL_HELMS = [  # key, item id, label, group, body id, legs id
    ('torva', 26382, 'Torva full helm', 'ACC', 26384, 26386),
    ('oathplate', 30750, 'Oathplate helm', 'ACC', 30753, 30756),
    ('justiciar', 22326, 'Justiciar faceguard', 'ACC', 22327, 22328),
    ('faceguard', 24271, 'Neitiznot faceguard', 'ACC', 11832, 11834),
    ('serpentine', 12931, 'Serpentine helm', 'ACC', 11832, 11834),
    ('inquisitor', 24419, "Inquisitor's great helm", 'REF', 24420, 24421),
    ('masori', 27235, 'Masori mask (f)', 'REF', 27238, 27241),
    ('virtus', 26241, 'Virtus mask', 'REF', 26243, 26245),
    ('ancestral', 21018, 'Ancestral hat', 'REF', 21021, 21024),
    ('armadyl', 11826, 'Armadyl helmet', 'REF', 11828, 11830),
]
OURS_HELMS = [  # key, path, label, group, slotspec
    ('v5', BB / 'meridian-helm-v5-astra/meridian-helm-v5-astra-labelled.bin', 'Meridian helm v5 (Strong)', 'ACC', 'head+hair+jaw'),
    ('umbralA', BB / 'umbral-helm-a/umbral-helm-a-labelled.bin', 'Umbral A (failed)', 'REJ', 'head+hair+jaw'),
    ('umbralB', BB / 'umbral-helm-b/umbral-helm-b-labelled.bin', 'Umbral B (not chosen)', 'REJ', 'head+hair'),
    ('umbralC', BB / 'umbral-helm-c/umbral-helm-c-labelled.bin', 'Umbral C (failed)', 'REJ', 'head+hair+jaw'),
    ('v4a', BB / 'meridian-helm-v4-a/meridian-helm-v4-a-labelled.bin', 'Meridian v4-a (rejected)', 'REJ', 'head+hair+jaw'),
    ('v4b', BB / 'meridian-helm-v4-b/meridian-helm-v4-b-labelled.bin', 'Meridian v4-b (rejected)', 'REJ', 'head+hair+jaw'),
    ('v4c', BB / 'meridian-helm-v4-c/meridian-helm-v4-c-labelled.bin', 'Meridian v4-c (rejected)', 'REJ', 'head+hair+jaw'),
    ('v3a', BB / 'meridian-helm-v3/meridian-helm-v3-a-labelled.bin', 'Meridian v3-a (rejected)', 'REJ', 'head+hair+jaw'),
    ('v2a', BB / 'meridian-helm-v2/meridian-helm-v2-a-labelled.bin', 'Meridian v2-a (rejected)', 'REJ', 'head+hair+jaw'),
    ('umbralA2', BB / 'research-helm2/umbral-helm-a2/umbral-helm-a2-labelled.bin', 'Umbral A2 (never shown)', 'NEW', 'head+hair+jaw'),
]
REAL_SETS = [  # key, label, body id, legs id
    ('torva', 'Torva', 26384, 26386), ('justiciar', 'Justiciar', 22327, 22328), ('oathplate', 'Oathplate', 30753, 30756),
    ('inquisitor', "Inquisitor's", 24420, 24421), ('masori', 'Masori (f)', 27238, 27241), ('virtus', 'Virtus', 26243, 26245),
    ('ancestral', 'Ancestral', 21021, 21024), ('bandos', 'Bandos', 11832, 11834),
]
OURS_SETS = [  # key, label, body path, legs path, verdict
    ('meridianV5', 'Meridian v5 set (Strong)', BB / 'meridian-cuirass-v5/meridian-cuirass-v5-labelled.bin',
     BB / 'meridian-legs-v5/meridian-legs-v5-labelled.bin', 'Strong'),
    ('umbralC', 'Umbral set (C folder; "the set is fine")', BB / 'umbral-helm-c/cuirass.bin', BB / 'umbral-helm-c/legs.bin', 'fine'),
]
ACC = ['torva', 'oathplate', 'justiciar', 'faceguard', 'serpentine', 'v5']
REJ = ['umbralA', 'umbralB', 'umbralC', 'v4a', 'v4b', 'v4c', 'v3a', 'v2a']


def item(i):
    return IL.items()[i]


# ------------------------------------------------------------------------------------------------ loading
def _decoded(ids):
    ms = [osrscache.model(k) for k in ids]
    return osrscache.merge(ms) if len(ms) > 1 else ms[0]


def pack(m, recolor=(), label=''):
    """decoded model -> measuring dict (y up, outward winding, per-face h/s/l, flags)."""
    g = G.from_cache(m, recolors=recolor, keep_translucent=True)
    h, s, l = G.hsl_split(g['colors'])
    nf = len(g['F'])
    vs = m.get('vertex_skins') or [0] * len(g['V'])
    pr = m.get('priorities') or [0] * nf
    if not isinstance(pr, (list, tuple)) or len(pr) != nf:
        pr = [m.get('uniform_priority') or 0] * nf
    return dict(V=g['V'], F=g['F'], h=np.asarray(h), s=np.asarray(s), l=np.asarray(l), raw=g['colors'],
                keep=g['keep'], flat=g['flat'], tex=g['textures'], alpha=g['alpha'],
                prio=np.asarray(pr, int), vskin=np.asarray(vs, int), label=label)


def worn_real(item_id, gender=0):
    d = item(item_id)
    ids = IL.worn_ids(d, gender)
    m = pack(_decoded(ids), d.get('recolor') or (), d['name'])
    off = d['wear_offset'][gender]
    if off:
        m['V'] = m['V'] - np.array([0, off, 0])      # cache y is down: + offset lowers the model
    return m


def worn_ours(path):
    return pack(osrscache.decode_model(pathlib.Path(path).read_bytes()), (), pathlib.Path(path).stem)


def inv_real(item_id):
    d = item(item_id)
    return pack(osrscache.model(d['model']), d.get('recolor') or (), d['name'] + ' (inventory/ground)')


def head_real(item_id, gender=0):
    d = item(item_id)
    ids = IL.head_ids(d, gender)
    return pack(_decoded(ids), d.get('recolor') or (), d['name'] + ' (chathead)') if ids else None


def wearer(m):
    """faces that redraw the wearer (skin, hair base colour, eye black) - research-fit's rule."""
    # AMENDMENT A1 (PREREG): research-fit's rule also drops colour 0 ("eye black"); on real helms colour 0 is the
    # painted visor void (Torva's T, Justiciar's slits), so pure black faces are KEPT as helm faces here.
    return np.array([fitlib.wearer_face((int(a), int(b), int(c)), int(r)) and int(r) != 0
                     for a, b, c, r in zip(m['h'], m['s'], m['l'], m['raw'])], bool)


def shell(m):
    """the helm's own drawn faces (not the wearer, not hidden), as a sub-mesh dict."""
    keep = m['keep'] & ~wearer(m)
    tri = m['V'][m['F']]
    a2 = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1)
    keep &= a2 > 1e-9
    return sub(m, keep)


FACE_KEYS = ('h', 's', 'l', 'raw', 'keep', 'flat', 'tex', 'alpha', 'prio')


def sub(m, sel):
    sel = np.asarray(sel, bool)
    out = dict(m)
    for k in FACE_KEYS + ('F',):
        out[k] = m[k][sel]
    return out


def as_fit(m):
    """the dict research-fit's fitlib expects (V up, F list, col (h,s,l), raw)."""
    return dict(V=m['V'], F=[tuple(f) for f in m['F']], col=list(zip(m['h'].tolist(), m['s'].tolist(), m['l'].tolist())),
                raw=m['raw'].tolist())


# ------------------------------------------------------------------------------------------------ geometry
def frame(m):
    return G.face_frame(m['V'], m['F'])          # n, centroid, area


def folds(m):
    """length-weighted fold bands over welded two-face edges (signed: + convex, - concave)."""
    fa, fb, ln, dih = G.edges(m['V'], m['F'])
    T = ln.sum() or 1.0
    a = np.abs(dih)
    return dict(edge_len=round(float(T), 1),
                flat=float(ln[a < 8].sum() / T), soft=float(ln[(a >= 8) & (a < 30)].sum() / T),
                firm=float(ln[(a >= 30) & (a <= 50)].sum() / T), sharp=float(ln[a > 50].sum() / T),
                fold45=float(ln[a > 45].sum() / T),
                concave=float(ln[dih <= -30].sum() / T), convex_sharp=float(ln[dih > 50].sum() / T)), (fa, fb, ln, dih)


def weld_ids(V, tol=0.5):
    key = np.round(V / tol).astype(np.int64)
    _, vid = np.unique(key, axis=0, return_inverse=True)
    return vid.ravel()


def components(F, nv, vid=None):
    """face components joined by shared (welded) vertices."""
    if vid is None:
        vid = np.arange(nv)
    parent = np.arange(vid.max() + 1)

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    for a, b, c in F:
        ra, rb, rc = find(vid[a]), find(vid[b]), find(vid[c])
        parent[rb] = ra; parent[find(rc)] = ra
    lab = np.array([find(vid[f[0]]) for f in F])
    _, lab = np.unique(lab, return_inverse=True)
    return lab


def plates(m, fold_lim=20.0):
    """faces joined across welded edges folded < fold_lim -> label per face."""
    fa, fb, ln, dih = G.edges(m['V'], m['F'])
    nf = len(m['F'])
    parent = np.arange(nf)

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    for a, b, d in zip(fa, fb, dih):
        if abs(d) < fold_lim:
            parent[find(b)] = find(a)
    lab = np.array([find(i) for i in range(nf)])
    _, lab = np.unique(lab, return_inverse=True)
    return lab


# ------------------------------------------------------------------------------------------------ raster
S = 4                                    # raster pixels per game unit
VIEWS = {  # name: (image-x axis fn, image-up fn, depth fn (smaller = nearer the viewer))
    'front': (lambda P: P[:, 0], lambda P: P[:, 1], lambda P: P[:, 2]),
    'side': (lambda P: -P[:, 2], lambda P: P[:, 1], lambda P: -P[:, 0]),
}


def raster(V, F, view, box):
    """nearest-face index image (-1 = empty) and depth, orthographic. box = (u0, u1, h0, h1) in game units."""
    fu, fv, fd = VIEWS[view]
    u0, u1, h0, h1 = box
    W, H = int((u1 - u0) * S), int((h1 - h0) * S)
    idx = np.full((H, W), -1, int); dep = np.full((H, W), np.inf)
    P = V
    U, Hh, D = fu(P), fv(P), fd(P)
    for fi, (a, b, c) in enumerate(F):
        xs = (np.array([U[a], U[b], U[c]]) - u0) * S
        ys = (h1 - np.array([Hh[a], Hh[b], Hh[c]])) * S
        ds = np.array([D[a], D[b], D[c]])
        x0, x1 = max(int(math.floor(xs.min())), 0), min(int(math.ceil(xs.max())), W - 1)
        y0, y1 = max(int(math.floor(ys.min())), 0), min(int(math.ceil(ys.max())), H - 1)
        if x1 < x0 or y1 < y0:
            continue
        den = (ys[1] - ys[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (ys[0] - ys[2])
        if abs(den) < 1e-9:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        w0 = ((ys[1] - ys[2]) * (gx - xs[2]) + (xs[2] - xs[1]) * (gy - ys[2])) / den
        w1 = ((ys[2] - ys[0]) * (gx - xs[2]) + (xs[0] - xs[2]) * (gy - ys[2])) / den
        w2 = 1 - w0 - w1
        inside = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
        if not inside.any():
            continue
        z = w0 * ds[0] + w1 * ds[1] + w2 * ds[2]
        sub_d = dep[y0:y1 + 1, x0:x1 + 1]; sub_i = idx[y0:y1 + 1, x0:x1 + 1]
        upd = inside & (z < sub_d)
        sub_d[upd] = z[upd]; sub_i[upd] = fi
    return idx, dep


HEAD_BOX = {'front': (-40, 40, 140, 240), 'side': (-40, 40, 140, 240)}


def solidity(mask):
    ys, xs = np.nonzero(mask)
    if len(xs) < 10:
        return None
    pts = np.c_[xs, ys].astype(float)
    pts = np.vstack([pts, pts + [1, 0], pts + [0, 1], pts + [1, 1]])
    return float(mask.sum() / ConvexHull(pts).volume)


# ------------------------------------------------------------------------------------------------ paint helpers
def families(m, sel=None):
    """material families: greedy merge of (hue, sat) by area (hue within 2, sat within 2; s <= 1 = one grey family).
    -> key per face (str)."""
    n, c, a = frame(m)
    sel = np.ones(len(m['F']), bool) if sel is None else sel
    h, s = m['h'], m['s']
    pairs = {}
    for i in np.nonzero(sel)[0]:
        k = ('grey',) if s[i] <= 1 else (int(h[i]), int(s[i]))
        pairs[k] = pairs.get(k, 0) + a[i]
    fam = {}
    reps = []
    for k, _ in sorted(pairs.items(), key=lambda t: -t[1]):
        if k == ('grey',):
            fam[k] = 'grey'; continue
        for r in reps:
            dh = abs(((k[0] - r[0]) + 32) % 64 - 32)
            if dh <= 2 and abs(k[1] - r[1]) <= 2:
                fam[k] = f'h{r[0]}s{r[1]}'; break
        else:
            reps.append(k); fam[k] = f'h{k[0]}s{k[1]}'
    out = np.array([''] * len(m['F']), object)
    for i in np.nonzero(sel)[0]:
        out[i] = fam[('grey',) if s[i] <= 1 else (int(h[i]), int(s[i]))]
    return out


def wq(x, w, q):
    return float(G.wquant(np.asarray(x, float), np.asarray(w, float), q))


def paint_numbers(m, keys=None):
    """per-material ramps, flat-area paint change, cavity and crease darkening, value budget."""
    n, c, a = frame(m)
    keys = families(m) if keys is None else keys
    d = OP.diagnose(m['V'], m['F'], m['h'], m['s'], m['l'], np.full(len(m['F']), -1), keys)
    A = a.sum() or 1
    mats = sorted(d['materials'].items(), key=lambda t: -t[1]['area_share'])
    main = mats[0][0] if mats else None
    out = dict(faces=d['faces'], colours=d['colours'], flat_change=d['flat_change_share'],
               within_change=d['within_change_share'], across_dL=d['across_mean_absdL'],
               dark_share=float(a[m['l'] <= 20].sum() / A), black_share=float(a[m['l'] <= 6].sum() / A),
               L_min=int(m['l'].min()), L_max=int(m['l'].max()),
               grey_share=float(a[m['s'] <= 1].sum() / A),
               accent_share=float(a[(m['s'] >= 3)].sum() / A),
               mats={k: dict(area=round(v['area_share'], 3), tones=v['tones'], p10=round(v['L_p10']), p50=round(v['L_p50']),
                             p90=round(v['L_p90']), r_up=round(v['r_L_ny'], 2), hues=v['hues'][:6], sats=v['sats'])
                     for k, v in mats[:5]},
               main=main)
    if main:
        sel = keys == main
        op = G.cavity(m['V'], m['F'], mask=sel, rays=48)
        o = op[sel]; L = m['l'][sel].astype(float); w = a[sel]
        q1, q3 = np.nanpercentile(o, 25), np.nanpercentile(o, 75)
        lo, hi = o <= q1, o >= q3
        out['cavity_dL'] = float((L[hi] * w[hi]).sum() / max(w[hi].sum(), 1e-9) - (L[lo] * w[lo]).sum() / max(w[lo].sum(), 1e-9)) \
            if hi.any() and lo.any() and q3 > q1 else 0.0
        out['main_span'] = float(wq(L, w, .9) - wq(L, w, .1))
        out['main_p50'] = float(wq(L, w, .5))
        out['main_r_up'] = float(G.wcorr(L, n[sel, 1], w))
        out['main_r_height'] = float(G.wcorr(L, c[sel, 1], w))
        fa, fb, ln, dih = G.edges(m['V'], m['F'])
        conv, cc, cv = G.per_face_edges(len(m['F']), fa, fb, ln, dih)
        cr = sel & (cc >= 0.3)
        rest = sel & ~cr
        out['crease_dL'] = float((m['l'][cr] * a[cr]).sum() / max(a[cr].sum(), 1e-9) - (m['l'][rest] * a[rest]).sum() / max(a[rest].sum(), 1e-9)) if cr.any() else None
    return out


# ------------------------------------------------------------------------------------------------ helm measures
_HEAD_R_CACHE = {}


def head_radius(dirs):
    """distance from the head centre to the bare head's far surface along each unit direction (nan = miss)."""
    return fitlib.ray_far(fitlib.CENTRE, dirs, fitlib.head_tris())


def protrusion(m):
    """per-face radial excess of the shell over the bare head (units)."""
    n, c, a = frame(m)
    d = c - fitlib.CENTRE
    r = np.linalg.norm(d, axis=1)
    u = d / np.maximum(r, 1e-9)[:, None]
    rh = head_radius(u)
    ex = r - rh
    ex[np.isnan(ex)] = 0.0
    return ex


def helm_measures(m_full, want_paint=True):
    m = shell(m_full)
    V, F = m['V'], m['F']
    n, c, a = frame(m)
    A = a.sum()
    R = {}
    # --- envelope -----------------------------------------------------------------------------------
    lo, hi = V[np.unique(F)].min(0), V[np.unique(F)].max(0)
    R['bbox_w'], R['bbox_top'], R['bbox_low'] = float(hi[0] - lo[0]), float(hi[1]), float(lo[1])
    R['bbox_front'], R['bbox_back'], R['bbox_d'] = float(lo[2]), float(hi[2]), float(hi[2] - lo[2])
    R['w_ratio'] = R['bbox_w'] / 22.0
    R['h_ratio'] = (hi[1] - lo[1]) / 32.0
    R['d_ratio'] = R['bbox_d'] / 24.0
    try:
        hv = np.vstack([FL.kit('hair')[0], FL.kit('jaw')[0]])
        R['hull_ratio'] = float(ConvexHull(V[np.unique(F)]).volume / ConvexHull(hv).volume)
    except Exception:
        R['hull_ratio'] = None
    so = fitlib.standoff(as_fit(m))
    for k in ('cover', 'so_med', 'so_p10', 'so_p90', 'so_brow', 'so_temple', 'so_cheek', 'so_crown', 'so_jaw', 'so_nape'):
        R[k] = so.get(k)
    # --- polygon budget, folds ----------------------------------------------------------------------
    R['faces'] = int(len(F))
    R['verts'] = int(len(np.unique(weld_ids(V)[np.unique(F)])))
    R['flat_shaded'] = float(a[m['flat']].sum() / A)
    fb_, (fa, fb, ln, dih) = folds(m)
    R.update({'fold_' + k: v for k, v in fb_.items()})
    pl = plates(m)
    parea = np.bincount(pl, weights=a)
    R['plates'] = int(len(parea))
    R['plate_big_share'] = float(parea[parea >= 0.04 * A].sum() / A)
    R['plates_over_2pct'] = int((parea >= 0.02 * A).sum())
    # --- protrusions (crest / horns / wings / fins) ----------------------------------------------------
    ex = protrusion(m)
    so_med = R['so_med'] if R['so_med'] is not None else 0.0
    thr = max(3.5, so_med + 3.0)
    pr = ex > thr
    R['sig_thr'] = thr
    R['sig_area_share'] = float(a[pr].sum() / A)
    R['rise_above_crown'] = float(max(hi[1] - 196.0, 0))
    R['reach_behind'] = float(max(hi[2] - 4.0, 0))
    R['wid_head'] = R['bbox_w'] / 22.0
    comps = []
    if pr.any():
        vid = weld_ids(V)
        idxs = np.nonzero(pr)[0]
        lab = components(F[idxs], len(V), vid)
        for k in range(lab.max() + 1):
            fi = idxs[lab == k]
            ca = a[fi].sum()
            if ca < 0.5:
                continue
            cen = (c[fi] * a[fi, None]).sum(0) / ca
            pts = c[fi]
            comps.append(dict(faces=fi, area=float(ca), cen=cen, xmin=float(V[F[fi]].reshape(-1, 3)[:, 0].min()),
                              xmax=float(V[F[fi]].reshape(-1, 3)[:, 0].max())))
        # pairing
        for i, ci in enumerate(comps):
            mir = ci['cen'] * [-1, 1, 1]
            ci['paired'] = False
            for j, cj in enumerate(comps):
                if j != i and np.linalg.norm(cj['cen'] - mir) <= 2.5 and 0.6 <= cj['area'] / ci['area'] <= 1.67:
                    ci['paired'] = True
            # self symmetry: sample the component's triangles, mirror, nearest distance
            T = V[F[ci['faces']]]
            rng = np.random.default_rng(7)
            w = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1)
            pick = rng.choice(len(T), size=300, p=w / w.sum())
            r1, r2 = rng.random(300), rng.random(300)
            sw = np.sqrt(r1)
            P = T[pick, 0] * (1 - sw)[:, None] + T[pick, 1] * (sw * (1 - r2))[:, None] + T[pick, 2] * (sw * r2)[:, None]
            Q = P * [-1, 1, 1]
            dd = np.sqrt(((Q[:, None, :] - P[None, :, :]) ** 2).sum(2)).min(1)
            width = max(ci['xmax'] - ci['xmin'], 1.0)
            ci['self_sym'] = bool(ci['xmin'] < 0 < ci['xmax'] and dd.mean() <= 1.0 and dd.mean() / width < 0.15)
            ci['self_dev'] = float(dd.mean())
    tot = sum(ci['area'] for ci in comps)
    R['sig_components'] = len(comps)
    R['sig_paired'] = float(sum(ci['area'] for ci in comps if ci['paired'] or ci['self_sym']) / tot) if tot > 0 else 1.0
    R['sig_list'] = [dict(area=round(ci['area'], 1), cen=[round(float(x), 1) for x in ci['cen']], paired=ci['paired'],
                          self_sym=ci['self_sym'], self_dev=round(ci['self_dev'], 2)) for ci in comps]
    # --- silhouettes and protrusion widths ------------------------------------------------------------
    for view in ('front', 'side'):
        idx, dep = raster(V, F, view, HEAD_BOX[view])
        mask = idx >= 0
        R[f'sil_area_{view}'] = float(mask.sum() / S / S)
        R[f'solidity_{view}'] = solidity(mask)
        if pr.any():
            prm = mask & pr[np.maximum(idx, 0)]
            R[f'sig_sil_share_{view}'] = float(prm.sum() / max(mask.sum(), 1))
            # protrusion silhouettes on their own (behind-shell parts count too)
            idx2, _ = raster(V, F[pr], view, HEAD_BOX[view])
            pm = idx2 >= 0
            if pm.sum() > 4:
                dt = ndimage.distance_transform_edt(pm)
                ridge = pm & (dt >= ndimage.maximum_filter(dt, size=3) - 1e-9)
                wd = 2 * dt[ridge] / S
                R[f'sig_width_med_{view}'] = float(np.median(wd))
                R[f'sig_width_p10_{view}'] = float(np.percentile(wd, 10))
                R[f'sig_thin_share_{view}'] = float((wd < 2.0).mean())
            else:
                R[f'sig_width_med_{view}'] = R[f'sig_width_p10_{view}'] = R[f'sig_thin_share_{view}'] = None
        else:
            R[f'sig_sil_share_{view}'] = 0.0
            R[f'sig_width_med_{view}'] = R[f'sig_width_p10_{view}'] = R[f'sig_thin_share_{view}'] = None
        if view == 'front':
            R.update(visor(m, idx, dep, a))
    if want_paint:
        P = paint_numbers(m)
        R['paint'] = P
        R['flat_paint_change'] = P['flat_change']
        R['cavity_dL'] = P.get('cavity_dL')
    return R


def visor(m, idx, dep, a):
    """face-zone construction in the front raster."""
    import cv2
    u0, u1, h0, h1 = HEAD_BOX['front']
    H, W = idx.shape
    xs = u0 + (np.arange(W) + 0.5) / S
    hs = h1 - (np.arange(H) + 0.5) / S
    X, Hh = np.meshgrid(xs, hs)
    zone = (np.abs(X) <= 10) & (Hh >= 168) & (Hh <= 192)
    mask = idx >= 0
    L = np.where(mask, m['l'][np.maximum(idx, 0)], -1)
    Sat = np.where(mask, m['s'][np.maximum(idx, 0)], -1)
    med = wq(m['l'], a, .5)
    lit = mask & (L >= med)
    dark = mask & (L <= 12)
    void = dark & zone
    lab, nl = ndimage.label(void)
    sizes = ndimage.sum(void, lab, range(1, nl + 1)) if nl else np.array([])
    keep = [i + 1 for i, s_ in enumerate(sizes) if s_ >= S * S]
    void = np.isin(lab, keep)
    out = dict(void_area=float(void.sum() / S / S), void_parts=len(keep), face_zone_cover=float((mask & zone).sum() / zone.sum()),
               face_zone_dark=float(void.sum() / max((mask & zone).sum(), 1)), shell_L_med=med)
    if not void.any():
        out.update(visor_framed=0.0, visor_recess=0.0, visor_rim_contrast=0.0, void_straight=0.0, slit_h=0.0, slit_w=0.0,
                   glow_area=0.0, void_top=None, void_bottom=None)
        return out
    # boundary of the void: outside 4-neighbours
    ring1 = ndimage.binary_dilation(void, structure=ndimage.generate_binary_structure(2, 1)) & ~void
    out['visor_framed'] = float((ring1 & lit).sum() / max(ring1.sum(), 1))
    ring = ndimage.binary_dilation(void, iterations=int(1.5 * S)) & ~void & mask
    ringlit = ring & ~dark
    if ringlit.any():
        out['visor_recess'] = float(np.median(dep[void]) - np.median(dep[ringlit]))
        out['visor_rim_contrast'] = float(np.median(L[ringlit]) - np.median(L[void]))
    else:
        out['visor_recess'] = out['visor_rim_contrast'] = 0.0
    # largest void outline straightness
    big = lab == max(keep, key=lambda k: (lab == k).sum())
    cs, _ = cv2.findContours(big.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    cnt = max(cs, key=len)
    per = cv2.arcLength(cnt, True)
    ap = cv2.approxPolyDP(cnt, 0.5 * S, True).reshape(-1, 2)
    seg = np.linalg.norm(np.roll(ap, -1, 0) - ap, axis=1)
    out['void_straight'] = float(seg[seg >= 2 * S].sum() / max(per, 1e-9))
    out['void_corners'] = int(len(ap))
    # slits: per void component, height and width (units); report the largest two above height 176 (eye line)
    comps = []
    for k in keep:
        yy, xx = np.nonzero(lab == k)
        comps.append(dict(area=len(yy) / S / S, h=(yy.max() - yy.min() + 1) / S, w=(xx.max() - xx.min() + 1) / S,
                          top=float(h1 - yy.min() / S), bottom=float(h1 - (yy.max() + 1) / S)))
    comps.sort(key=lambda t: -t['area'])
    out['void_top'] = max(t['top'] for t in comps)
    out['void_bottom'] = min(t['bottom'] for t in comps)
    out['slit_h'] = comps[0]['h']; out['slit_w'] = comps[0]['w']
    out['void_list'] = [{k: round(v, 1) for k, v in t.items()} for t in comps[:4]]
    # glow: bright saturated pixels in the zone mostly surrounded by void
    cand = mask & zone & (Sat >= 3) & (L >= 30)
    near = ndimage.uniform_filter(void.astype(float), size=S * 2 + 1)
    glow = cand & (near >= 0.35)
    out['glow_area'] = float(glow.sum() / S / S)
    return out


# ------------------------------------------------------------------------------------------------ armour pieces
BANDS_H = dict(shoulder=(150, 166), chest=(135, 150), waist=(112, 126), hips=(95, 112), thigh=(60, 95), shin=(20, 60))


def bare(kits):
    Vs, Fs, o = [], [], 0
    for k in kits:
        V, F = FL.kit(k)
        Vs.append(V); Fs += [(a + o, b + o, c + o) for a, b, c in F]; o += len(V)
    return np.vstack(Vs), np.array(Fs)


def ray_far_xz(orig_h, T, n=36):
    """horizontal rays from the body axis (0, h, -1) at n bearings -> farthest hit radius per bearing."""
    out = []
    dirs = np.array([(math.sin(2 * math.pi * k / n), 0.0, -math.cos(2 * math.pi * k / n)) for k in range(n)])
    return fitlib.ray_far(np.array([0.0, orig_h, -1.0]), dirs, T)


def piece_measures(m_full, slot, want_paint=True):
    """body (torso + arms) or legs piece, male worn, bind pose."""
    m = sub(m_full, m_full['keep'] & ~wearer(m_full))
    V, F = m['V'], m['F']
    n, c, a = frame(m)
    A = a.sum()
    R = {}
    used = np.unique(F)
    lo, hi = V[used].min(0), V[used].max(0)
    R['bbox'] = [[round(float(x), 1) for x in lo], [round(float(x), 1) for x in hi]]
    R['faces'] = int(len(F)); R['verts'] = int(len(np.unique(weld_ids(V)[used])))
    R['flat_shaded'] = float(a[m['flat']].sum() / A)
    fb_, _ = folds(m)
    R.update({'fold_' + k: v for k, v in fb_.items()})
    T = V[F]
    kits = ('body', 'arms') if slot == 'body' else ('legs',)
    bV, bF = bare(kits)
    bT = bV[bF]
    for band, (h0, h1) in BANDS_H.items():
        hs = np.arange(h0 + 1, h1, 3)
        diffs, widths = [], []
        for hgt in hs:
            ra = ray_far_xz(hgt, T); rb = ray_far_xz(hgt, bT)
            ok = ~np.isnan(ra) & ~np.isnan(rb)
            if ok.sum() >= 6:
                diffs.append(ra[ok] - rb[ok])
        if diffs:
            d = np.concatenate(diffs)
            R[f'clear_{band}_med'] = float(np.median(d)); R[f'clear_{band}_p90'] = float(np.percentile(d, 90))
        sel = (V[:, 1] >= h0) & (V[:, 1] < h1)
        sel[np.setdiff1d(np.arange(len(V)), used)] = False
        R[f'width_{band}'] = float(V[sel, 0].max() - V[sel, 0].min()) if sel.sum() > 2 else None
    bare_w = {b: None for b in BANDS_H}
    for band, (h0, h1) in BANDS_H.items():
        sel = (bV[:, 1] >= h0) & (bV[:, 1] < h1)
        bare_w[band] = float(bV[sel, 0].max() - bV[sel, 0].min()) if sel.sum() > 2 else None
        if R.get(f'width_{band}') and bare_w[band]:
            R[f'width_ratio_{band}'] = R[f'width_{band}'] / bare_w[band]
    if slot == 'body':
        R['pauldron_overhang'] = float(hi[0] - 33.0) if hi[0] > 0 else None     # bare arms reach x 33
        R['pauldron_top'] = float(V[used][np.abs(V[used][:, 0]) > 18, 1].max()) if (np.abs(V[used][:, 0]) > 18).any() else None
        R['waist_taper'] = (R['width_waist'] / R['width_chest']) if R.get('width_waist') and R.get('width_chest') else None
        idx, dep = raster(V, F, 'front', (-48, 48, 100, 180))
        H_, W_ = idx.shape
        xs = -48 + (np.arange(W_) + 0.5) / S; hs = 180 - (np.arange(H_) + 0.5) / S
        X, Hh = np.meshgrid(xs, hs)
        zone = (np.abs(X) <= 12) & (Hh >= 130) & (Hh <= 160) & (idx >= 0)
        if zone.sum() > 20:
            dz = dep[zone]
            R['chest_relief'] = float(np.percentile(dz, 90) - np.percentile(dz, 10))
            keys = families(m)
            Lz = m['l'][idx[zone]]; Kz = keys[idx[zone]]
            fams, cnt = np.unique(Kz, return_counts=True)
            mainf = fams[cnt.argmax()]
            mainL = np.median(Lz[Kz == mainf])
            emb = np.zeros_like(zone)
            emb[zone] = (Kz != mainf) | (np.abs(Lz - mainL) >= 20)
            centre = (np.abs(X) <= 7) & (Hh >= 132) & (Hh <= 158)
            lab, nl = ndimage.label(emb & centre)
            if nl:
                sizes = ndimage.sum(emb, lab, range(1, nl + 1))
                k = int(np.argmax(sizes)) + 1
                yy, xx = np.nonzero(lab == k)
                R['emblem_area'] = float(len(yy) / S / S)
                R['emblem_w'] = float((xx.max() - xx.min() + 1) / S); R['emblem_h'] = float((yy.max() - yy.min() + 1) / S)
            else:
                R['emblem_area'] = 0.0
    else:
        # tasset layering: front rays at hip heights, count separated surface layers
        layers = []
        for hgt in range(98, 116, 3):
            for x in np.arange(-14, 15, 2.0):
                o = np.array([x, hgt, -60.0]); d = np.array([0, 0, 1.0])
                ts = _all_hits(o, d, T)
                if len(ts):
                    ts = np.sort(ts)
                    layers.append(1 + int((np.diff(ts) > 1.0).sum()))
        R['hip_layers_med'] = float(np.median(layers)) if layers else None
        R['hip_layers_p90'] = float(np.percentile(layers, 90)) if layers else None
    # labels and priorities
    vs = m['vskin']
    R['labels'] = {int(k): int(v) for k, v in zip(*np.unique(vs[used], return_counts=True))}
    R['prio'] = {int(k): int(v) for k, v in zip(*np.unique(m['prio'], return_counts=True))}
    if want_paint:
        R['paint'] = paint_numbers(m)
    return R


def _all_hits(o, d, T):
    v0, e1, e2 = T[:, 0], T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]
    p = np.cross(d, e2); det = (e1 * p).sum(1)
    ok = np.abs(det) > 1e-9
    inv = np.where(ok, 1.0 / np.where(ok, det, 1), 0)
    t0 = o - v0
    u = (t0 * p).sum(1) * inv
    q = np.cross(t0, e1)
    v = (q @ d) * inv
    t = (e2 * q).sum(1) * inv
    hit = ok & (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6) & (t > 0)
    return t[hit]


def seam_check(body, legs):
    """near-coplanar overlapping faces between two worn pieces (z-fight / tear candidates in the actor draw order)."""
    mb = sub(body, body['keep']); ml = sub(legs, legs['keep'])
    nb, cb, ab = frame(mb); nl_, cl, al = frame(ml)
    zb = (cb[:, 1] > 100) & (cb[:, 1] < 130); zl = (cl[:, 1] > 100) & (cl[:, 1] < 130)
    ib, il = np.nonzero(zb)[0], np.nonzero(zl)[0]
    pairs = 0; same_prio = 0
    if len(ib) and len(il):
        D = np.linalg.norm(cb[ib][:, None] - cl[il][None], axis=2)
        dot = nb[ib] @ nl_[il].T
        close = (D < 1.5) & (dot > 0.95)
        pairs = int(close.sum())
        bi, li = np.nonzero(close)
        same_prio = int((mb['prio'][ib[bi]] == ml['prio'][il[li]]).sum())
    # priorities of the two pieces in the waist band
    pb = mb['prio'][zb]; pl = ml['prio'][zl]
    return dict(coplanar_pairs=pairs, coplanar_same_prio=same_prio,
                body_waist_prio=sorted(set(pb.tolist())), legs_waist_prio=sorted(set(pl.tolist())),
                body_low=float(mb['V'][np.unique(mb['F'])][:, 1].min()), legs_top=float(ml['V'][np.unique(ml['F'])][:, 1].max()))


# ------------------------------------------------------------------------------------------------ complete item
def pca_tilt(V):
    """angle (deg) between the longest principal axis and the floor plane, and the floor offset."""
    X = V - V.mean(0)
    w, U = np.linalg.eigh(X.T @ X)
    ax = U[:, -1]
    return float(np.degrees(np.arcsin(abs(ax[1]))))


def item_record(item_id):
    d = item(item_id)
    out = dict(id=item_id, name=d['name'], wear_positions=d['wear_positions'], zoom=d['zoom'], angles=d['angles'],
               offset=d['offset'], wear_offset=d['wear_offset'], wear_models=d['wear_models'], head_models=d['head_models'],
               inv_model=d['model'], scale=d.get('scale'), ambient=d.get('ambient'), contrast=d.get('contrast'))
    mm, mf = worn_real(item_id, 0), worn_real(item_id, 1)
    em = mm['V'][np.unique(mm['F'])]; ef = mf['V'][np.unique(mf['F'])]
    out['male'] = dict(faces=int(len(mm['F'])), verts=int(len(mm['V'])), lo=em.min(0).round(1).tolist(), hi=em.max(0).round(1).tolist())
    out['female'] = dict(faces=int(len(mf['F'])), verts=int(len(mf['V'])), lo=ef.min(0).round(1).tolist(), hi=ef.max(0).round(1).tolist())
    ext_m = em.max(0) - em.min(0); ext_f = ef.max(0) - ef.min(0)
    out['f_over_m_extent'] = (ext_f / np.maximum(ext_m, 1e-9)).round(3).tolist()
    out['f_minus_m_centre'] = ((ef.max(0) + ef.min(0)) / 2 - (em.max(0) + em.min(0)) / 2).round(1).tolist()
    out['f_same_ids'] = d['wear_models'][0] == d['wear_models'][1]
    out['f_same_topology'] = bool(len(mm['F']) == len(mf['F']) and np.array_equal(mm['F'], mf['F']))
    if out['f_same_topology']:
        dv = mf['V'] - mm['V']
        out['f_vertex_shift'] = dict(mean=np.round(dv.mean(0), 2).tolist(), max_abs=float(np.abs(dv - dv.mean(0)).max()))
    inv = inv_real(item_id)
    ei = inv['V'][np.unique(inv['F'])]
    out['inv'] = dict(faces=int(len(inv['F'])), lo=ei.min(0).round(1).tolist(), hi=ei.max(0).round(1).tolist(),
                      long_axis_tilt=round(pca_tilt(ei), 1), same_as_worn=d['model'] in d['wear_models'][0])
    out['inv_over_worn_faces'] = round(len(inv['F']) / max(len(mm['F']), 1), 2)
    for g, key in ((0, 'chat_m'), (1, 'chat_f')):
        hm = head_real(item_id, g)
        if hm is not None:
            eh = hm['V'][np.unique(hm['F'])]
            ext = eh.max(0) - eh.min(0)
            sh = shell(mm) if g == 0 else shell(mf)
            ew = sh['V'][np.unique(sh['F'])]
            out[key] = dict(ids=IL.head_ids(d, g), faces=int(len(hm['F'])), extent=ext.round(1).tolist(),
                            over_worn_extent=(ext / np.maximum(ew.max(0) - ew.min(0), 1e-9)).round(2).tolist(),
                            face_ratio=round(len(hm['F']) / max(len(mm['F']), 1), 2))
    return out


def jdump(obj, path):
    def conv(o):
        if isinstance(o, (np.integer,)):
            return int(o)
        if isinstance(o, (np.floating,)):
            return None if np.isnan(o) else round(float(o), 4)
        if isinstance(o, np.ndarray):
            return o.tolist()
        if isinstance(o, np.bool_):
            return bool(o)
        raise TypeError(type(o))
    pathlib.Path(path).write_text(json.dumps(obj, indent=1, default=conv))
