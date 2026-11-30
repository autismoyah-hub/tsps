"""n4lib.py: shared helpers for research track N4 (boss/NPC surface crispness, split normals, flat facets,
NPC ambient/contrast headers, emissive craft).

Every rule drawn from these measurements is UNTESTED until the owner judges an asset built from it.

Ground truth used here
* Mesh: the client's own assembled NPC rest mesh (`asset_bone merged`, via research-boss-motion/bmlib.load_entry).
  npc_model::mesh keeps a SINGLE-model NPC exactly as stored (split vertices survive) and runs Model::combine on a
  MULTI-model NPC (every equal integer coordinate becomes one vertex: splits are welded away).
* Light: a numpy port of src/model_light.rs (normals(), light_with_normals()): brightness per corner =
  (64 + ambient) + dot(n_sum, (-30,-50,-30)) / (((850 + 5*contrast_stored) * 65 >> 8) * count); flat faces use
  the face normal and 1.5x that divisor; shown L = (L_paint * b >> 7) clamped 2..126.
* Pictures: asset_npc draw (classic software painter, the client's code) through research-w3a's w3lib (read only,
  its WORK / DATA redirected into this folder). High resolution comes from the camera zoom, never from resampling.

Private: everything here is cache-derived and stays on this machine. Run with the adapter venv, `python -I -B`.
"""
import json, math, sys, subprocess, hashlib
from pathlib import Path

import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
TF = HERE.parents[1]
B = TF / 'builds'
RENDER = TF / 'render' / HERE.name
WORK = HERE / 'work'
DATA = HERE / 'data'
for d in (RENDER, WORK, DATA, WORK / 'merged', WORK / 'defs', WORK / 'cap'):
    d.mkdir(parents=True, exist_ok=True)
W3A = B / 'research-w3a-npc-anatomy-sculpt'
sys.path.insert(0, str(W3A))
import w3lib as W            # noqa: E402  (read only; paths redirected below)
W.WORK = WORK; W.DATA = DATA; W.M.WORK = WORK; W.M.DATA = DATA
for _p in W3A.glob('data/npc-*.npcdef.json'):           # reuse W3-A's definition dumps (copies, read only source)
    if not (DATA / _p.name).exists():
        (DATA / _p.name).write_text(_p.read_text())
M = W.M
OC = W.OC
CACHE = W.CACHE
BG = W.BG
PY = W.PY
BLENDER = W.BLENDER
SUN = np.array([-30., -50., -30.])
CLAY = 70                                  # HSL16 hue 0 sat 0 L 70

# ------------------------------------------------------------------------------------------------ subjects
STUDY = ['vorkath', 'sol', 'yama', 'araxxor', 'verzik2', 'verzik3', 'branda', 'nex', 'doom', 'vardorvis', 'duke',
         'zebak', 'akkha', 'baba', 'tekton']
OURS3 = ['kragox', 'vaelgor3', 'kaelith5']
EXTRA_REAL = ['hydra', 'phosani', 'whisperer', 'leviathan', 'tormented', 'amox', 'eldric', 'kephri', 'nylo']
# header census only (ambient / contrast as stored), more modern NPCs
HEADER_EXTRA = {12812: 'Minotaur (Fortis)', 12817: 'Javelin Colossus (Fortis)', 12818: 'Manticore (Fortis)',
                13011: 'Blood Moon', 13012: 'Eclipse Moon', 13013: 'Blue Moon', 14009: 'The Hueycoatl',
                14922: 'Frost dragon (2025)', 15548: 'Scurrius', 15742: 'Maggot King', 7551: 'Great Olm',
                8360: 'Maiden', 8388: 'Sotetseg', 11761: "Elidinis' Warden", 12077: 'Phantom Muspah'}


def label(key):
    return W.SUBJ[key]['label'].replace('OURS ', '')


def verdict(key):
    s = W.SUBJ[key]
    return 'REAL' if s['grp'] == 'real' else s['verdict']


def model_ids(key):
    """raw model sources in the order npc_model::mesh concatenates them: list of bytes."""
    s = W.SUBJ[key]
    if s['grp'] == 'real':
        d = W.npcdef(s['npc'])
        ids = [int(x.split('-')[1].split('.')[0]) for x in d['models'].split('|') if x]
        return [OC.unpack(OC.group(7, i)) for i in ids], ids
    return [Path(W.OURS[key]['bin']).read_bytes()], [str(W.OURS[key]['bin'])]


def header(key):
    s = W.SUBJ[key]
    if s['grp'] == 'real':
        d = W.npcdef(s['npc'])
        return int(d.get('ambient', 0)), int(d.get('contrast', 0))
    o = W.OURS[key]
    return int(o['amb']), int(o['con'])


# ------------------------------------------------------------------------------------------------ meshes
def client_mesh(key=None, defpath=None, tag=None):
    """the rest mesh exactly as the client lights it. key: a w3lib subject; defpath: a text definition of ours."""
    if defpath is not None:
        m = M.load_entry(CACHE, None, 'n4-' + (tag or Path(defpath).stem), npcdef=defpath, refresh=True)
        raws = []
        for p in m['kv']['models'].split('|'):
            raws.append(Path(p).read_bytes())
        amb = int(m['kv'].get('ambient', 0)); con = int(m['kv'].get('contrast', 0))
        nmodels = len(raws)
    else:
        p = W.posed(key)
        m = dict(V=p['Vrest'], F=p['F'], C=p['C'], T=p['T'], A=p['A'], L=p['L'])
        raws, _ = model_ids(key)
        amb, con = header(key)
        nmodels = len(raws)
    tex = []
    for r in raws:
        d = OC.decode_model(r)
        ft = d['face_textures'] or [-1] * len(d['faces'])
        tex += list(ft)
    tex = np.array(tex, np.int64)
    if len(tex) != len(m['F']):
        tex = np.full(len(m['F']), -1, np.int64)
    return dict(V=np.asarray(m['V'], np.int64), F=np.asarray(m['F'], np.int64), C=np.asarray(m['C'], np.int64),
                T=np.asarray(m['T'], np.int64), A=np.asarray(m['A'], np.int64), tex=tex, amb=amb, con=con,
                nmodels=nmodels, L=np.asarray(m.get('L', np.zeros(len(m['V']))), np.int64))


def hsl(C):
    C = np.asarray(C, np.int64)
    return (C >> 10) & 63, (C >> 7) & 7, C & 127


def pack(h, s, l):
    return (np.asarray(h, np.int64) << 10) | (np.asarray(s, np.int64) << 7) | np.asarray(l, np.int64)


# ------------------------------------------------------------------------------------------------ client light port
def face_normals_int(V, F):
    a, b, c = V[F[:, 0]].astype(np.int64), V[F[:, 1]].astype(np.int64), V[F[:, 2]].astype(np.int64)
    d, e = b - a, c - a
    n = np.stack([d[:, 1] * e[:, 2] - e[:, 1] * d[:, 2], d[:, 2] * e[:, 0] - e[:, 2] * d[:, 0],
                  d[:, 0] * e[:, 1] - e[:, 0] * d[:, 1]], 1)
    for _ in range(40):
        big = np.abs(n).max(1) > 8192
        if not big.any(): break
        n[big] >>= 1
    ln = np.maximum(np.sqrt((n * n).sum(1).astype(float)).astype(np.int64), 1)
    return np.trunc(n * 256 / ln[:, None]).astype(np.int64)        # Rust integer division truncates toward 0


def light(mesh, amb=None, con=None):
    """per-corner brightness b (nf,3) as the client computes it (flat faces: one value repeated) and shown L."""
    V, F, T = mesh['V'], mesh['F'], mesh['T']
    amb = mesh['amb'] if amb is None else amb
    con = mesh['con'] if con is None else con
    ambient, contrast = 64 + amb, 850 + 5 * con
    n = face_normals_int(V, F)
    sm = T == 0
    vs = np.zeros((len(V), 3), np.int64); cnt = np.zeros(len(V), np.int64)
    for k in range(3):
        np.add.at(vs, F[sm, k], n[sm]); np.add.at(cnt, F[sm, k], 1)
    length = int(math.sqrt(30 * 30 + 50 * 50 + 30 * 30))
    den = (contrast * length) >> 8
    d = np.array([-30, -50, -30], np.int64)
    b = np.zeros((len(F), 3))
    for k in range(3):
        vi = F[:, k]
        dv = (vs[vi] * d).sum(1)
        div = den * np.maximum(cnt[vi], 1)
        b[:, k] = ambient + np.trunc(dv / div)
    fl = T == 1
    if fl.any():
        bf = ambient + np.trunc((n[fl] * d).sum(1) / (den + den // 2))
        b[fl] = bf[:, None]
    h, s, l = hsl(mesh['C'])
    shown = np.clip((l[:, None] * b.astype(np.int64)) >> 7, 2, 126)
    return dict(b=b, shown=shown, fn=n, den=den)


# ------------------------------------------------------------------------------------------------ geometry
def edges_by_position(V, F):
    """geometric edges between faces (endpoints at EQUAL positions). Returns f1, f2, length, shared_index."""
    _, pid = np.unique(V, axis=0, return_inverse=True)
    pid = pid.ravel()
    E = []
    for k in range(3):
        a, b = F[:, k], F[:, (k + 1) % 3]
        E.append(np.stack([np.arange(len(F)), pid[a], pid[b], a, b], 1))
    E = np.concatenate(E)
    lo = np.minimum(E[:, 1], E[:, 2]); hi = np.maximum(E[:, 1], E[:, 2])
    key = lo * (pid.max() + 1) + hi
    order = np.argsort(key, kind='stable')
    key, E = key[order], E[order]
    uniq, start, counts = np.unique(key, return_index=True, return_counts=True)
    two = counts == 2
    i1, i2 = start[two], start[two] + 1
    e1, e2 = E[i1], E[i2]
    f1, f2 = e1[:, 0], e2[:, 0]
    s1 = np.sort(e1[:, 3:5], 1); s2 = np.sort(e2[:, 3:5], 1)
    shared = (s1 == s2).all(1)
    ln = np.linalg.norm((V[e1[:, 3]] - V[e1[:, 4]]).astype(float), axis=1)
    ok = (f1 != f2) & (e1[:, 1] != e1[:, 2])
    eb = E[start[counts == 1]]
    border_len = float(np.linalg.norm((V[eb[:, 3]] - V[eb[:, 4]]).astype(float), axis=1).sum())
    return f1[ok], f2[ok], ln[ok], shared[ok], int((counts > 2).sum()), border_len


def wcorr(x, y, w):
    if len(x) < 4 or w.sum() <= 0: return float('nan')
    mx, my = np.average(x, weights=w), np.average(y, weights=w)
    vx = np.average((x - mx) ** 2, weights=w); vy = np.average((y - my) ** 2, weights=w)
    if vx <= 1e-12 or vy <= 1e-12: return float('nan')
    return float(np.average((x - mx) * (y - my), weights=w) / math.sqrt(vx * vy))


def head_faces(key, mesh):
    try:
        hm, how = W.head_mask(key)
    except Exception as e:                       # noqa: BLE001
        return None, f'no head mask ({e})'
    if hm is None:
        return None, 'no head placed'
    return hm[mesh['F']].all(1), how


def audit(mesh, head=None):
    """every N4 surface measure of one client mesh. head: (nf,) bool or None."""
    V, F, C, T, A, tex = mesh['V'], mesh['F'], mesh['C'], mesh['T'], mesh['A'], mesh['tex']
    nf = len(F)
    drawn = (T < 2) & (A != 255)
    opaque = drawn & (A == 0)
    tx = tex >= 0
    a, b_, c = V[F[:, 0]].astype(float), V[F[:, 1]].astype(float), V[F[:, 2]].astype(float)
    cr = np.cross(b_ - a, c - a)
    area = 0.5 * np.linalg.norm(cr, axis=1)
    nn = cr / np.maximum(np.linalg.norm(cr, axis=1), 1e-9)[:, None]
    vis = drawn & (area > 0) & (A != 254)          # alpha 254 = the painter's 'shift' face (heat-haze shimmer), not a surface
    keep = vis & (A == 0)                          # opaque surface: every share below is of OPAQUE area
    trans = vis & (A > 0)
    shimmer = drawn & (area > 0) & (A == 254)
    tot = area[keep].sum()
    h, s, l = hsl(C)
    paint = keep & ~tx                             # faces whose painted colour is what you see
    pw = area[paint]
    # ---- split vertices that survive (positions carried by more than one index, among used vertices)
    used = np.unique(F[keep])
    _, inv, cnts = np.unique(V[used], axis=0, return_inverse=True, return_counts=True)
    split_v = int(len(used) - len(cnts))
    # ---- edges
    f1, f2, ln, shared, nonman, border = edges_by_position(V, F)
    ok = keep[f1] & keep[f2]
    f1, f2, ln, shared = f1[ok], f2[ok], ln[ok], shared[ok]
    dih = np.degrees(np.arccos(np.clip((nn[f1] * nn[f2]).sum(1), -1, 1)))
    flat = T == 1
    split_e = (~shared) & ~flat[f1] & ~flat[f2]
    hard = (~shared) | flat[f1] | flat[f2]
    L = ln.sum() or 1.0
    sharp = dih >= 35
    sharp45 = dih >= 45
    cen = V[F].mean(1)
    convex = ((cen[f2] - cen[f1]) * nn[f1]).sum(1) < 0
    # ---- narrow bevel strips (W3-B definition)
    e2 = np.stack([((V[F[:, k]] - V[F[:, (k + 1) % 3]]).astype(float) ** 2).sum(1) for k in range(3)], 1).max(1)
    alt = 2 * area / np.sqrt(np.maximum(e2, 1e-9))
    sharpnb = np.zeros(nf, bool); sharpnb[f1[dih >= 30]] = True; sharpnb[f2[dih >= 30]] = True
    strip = keep & (alt <= 3.0) & sharpnb
    # ---- per-face incident dihedral (max), concavity (length-weighted signed dihedral, concave positive)
    maxd = np.zeros(nf)
    np.maximum.at(maxd, f1, dih); np.maximum.at(maxd, f2, dih)
    sgn = np.where(convex, -dih, dih)
    cav_n = np.zeros(nf); cav_d = np.zeros(nf)
    np.add.at(cav_n, f1, sgn * ln); np.add.at(cav_n, f2, sgn * ln); np.add.at(cav_d, f1, ln); np.add.at(cav_d, f2, ln)
    cav = cav_n / np.maximum(cav_d, 1e-9)
    # ---- flat placement
    fa = area[flat & keep]
    flat_on_sharp = float(area[flat & keep & (maxd >= 35)].sum() / max(fa.sum(), 1e-9)) if fa.sum() else float('nan')
    flat_on_smooth = float(area[flat & keep & (maxd < 20)].sum() / max(fa.sum(), 1e-9)) if fa.sum() else float('nan')
    # ---- lighting (client port)
    lt = light(mesh)
    bmean = lt['b'].mean(1)
    shown = lt['shown'].mean(1)
    lam = (lt['fn'] @ SUN) / (256 * np.linalg.norm(SUN))          # -1..1, + = faces the sun
    up = -nn[:, 1]                                                  # model y is DOWN: up-facing = -ny
    lat_dir = np.array([-30., 0., -30.]) / np.linalg.norm([-30., 0., -30.])
    lat = nn @ lat_dir                                              # side-sun component only
    hgt = -cen[:, 1]
    # within-material residual: demean L inside each (hue, sat) family
    fam = h * 8 + s
    lres = l.astype(float).copy()
    for f_ in np.unique(fam[paint]):
        sel = paint & (fam == f_)
        lres[sel] = l[sel] - np.average(l[sel], weights=area[sel])
    X = np.stack([up, lat, (hgt - hgt[paint].mean()) / (hgt[paint].std() + 1e-9), cav / 45.0], 1)[paint]
    y = lres[paint]
    wsq = np.sqrt(pw)
    beta = np.linalg.lstsq(np.c_[np.ones(len(y)), X] * wsq[:, None], y * wsq, rcond=None)[0][1:] if paint.sum() > 8 else np.zeros(4)
    # ---- painted value distribution
    order = np.argsort(l[paint]); cum = np.cumsum(pw[order]) / max(pw.sum(), 1e-9)
    lq = lambda q: int(l[paint][order][min(np.searchsorted(cum, q), len(order) - 1)]) if paint.any() else 0
    dark = paint & (l <= 25); lite = paint & (l >= 50)
    # ---- glow / emissive paint
    g70 = paint & (l >= 70); g90 = paint & (l >= 90)
    nb_sum = np.zeros(nf); nb_w = np.zeros(nf)
    m12 = g70[f1] & ~g70[f2]; m21 = g70[f2] & ~g70[f1]
    np.add.at(nb_sum, f1[m12], l[f2[m12]] * ln[m12]); np.add.at(nb_w, f1[m12], ln[m12])
    np.add.at(nb_sum, f2[m21], l[f1[m21]] * ln[m21]); np.add.at(nb_w, f2[m21], ln[m21])
    rim = g70 & (nb_w > 0)
    frame_L = float(nb_sum[rim].sum() / nb_w[rim].sum()) if rim.any() else float('nan')
    glow_L = float(np.average(l[g70], weights=area[g70])) if g70.any() else float('nan')
    # glow faces vs light: mean shown L and how many face away from the sun
    glow_shown = float(np.average(shown[g70], weights=area[g70])) if g70.any() else float('nan')
    # ---- head
    hd = {}
    if head is not None:
        hk = head & paint; bk = paint & ~head
        hd = dict(head_area_share=float(area[head & keep].sum() / tot),
                  head_glow70_share_of_glow=float(area[g70 & head].sum() / max(area[g70].sum(), 1e-9)) if g70.any() else float('nan'),
                  head_glow70_area_share=float(area[g70 & head].sum() / max(area[hk].sum(), 1e-9)),
                  head_L_range=(float(np.percentile(l[hk], 90) - np.percentile(l[hk], 10)) if hk.sum() > 4 else float('nan')),
                  body_L_range=(float(np.percentile(l[bk], 90) - np.percentile(l[bk], 10)) if bk.sum() > 4 else float('nan')),
                  head_L_max=int(l[hk].max()) if hk.any() else 0,
                  head_dark_share=float(area[hk & (l <= 20)].sum() / max(area[hk].sum(), 1e-9)),
                  head_face_density=float((head & keep).sum() / max(area[head & keep].sum(), 1e-9) * 1e4),
                  body_face_density=float((~head & keep).sum() / max(area[~head & keep].sum(), 1e-9) * 1e4),
                  head_flat_share=float(area[head & keep & flat].sum() / max(area[head & keep].sum(), 1e-9)),
                  head_split_edge_share=float(ln[split_e & head[f1] & head[f2]].sum() / max(ln[head[f1] & head[f2]].sum(), 1e-9)))
    def group_stats(sel, tag):
        if not sel.any():
            return {f'{tag}_area_share': 0.0}
        ns = np.zeros(nf); nw = np.zeros(nf)
        x12 = sel[f1] & ~sel[f2]; x21 = sel[f2] & ~sel[f1]
        np.add.at(ns, f1[x12], l[f2[x12]] * ln[x12]); np.add.at(nw, f1[x12], ln[x12])
        np.add.at(ns, f2[x21], l[f1[x21]] * ln[x21]); np.add.at(nw, f2[x21], ln[x21])
        rr = sel & (nw > 0)
        mL = float(np.average(l[sel], weights=area[sel]))
        fr = float(ns[rr].sum() / nw[rr].sum()) if rr.any() else float('nan')
        o = {f'{tag}_area_share': float(area[sel].sum() / tot), f'{tag}_mean_L': mL, f'{tag}_max_L': int(l[sel].max()),
             f'{tag}_L_p10': float(np.percentile(l[sel], 10)), f'{tag}_L_p90': float(np.percentile(l[sel], 90)),
             f'{tag}_mean_S': float(np.average(s[sel], weights=area[sel])), f'{tag}_frame_L': fr,
             f'{tag}_frame_contrast': mL - fr if rr.any() else float('nan'),
             f'{tag}_hues': sorted({int(x) for x in h[sel]}), f'{tag}_shown_L': float(np.average(shown[sel], weights=area[sel])),
             f'{tag}_flat_share': float(area[sel & flat].sum() / area[sel].sum()), f'{tag}_faces': int(sel.sum()),
             f'{tag}_frame_dark_share': float((nw[rr] > 0).sum() and (ns[rr] / nw[rr] <= 25).mean()) if rr.any() else float('nan')}
        if head is not None:
            o[f'{tag}_head_share'] = float(area[sel & head].sum() / area[sel].sum())
        return o
    hot = paint & (l >= 60) & (s >= 4)
    pale = paint & (l >= 70) & (s <= 2)
    gs = {**group_stats(hot, 'hot'), **group_stats(pale, 'pale')}
    texids = {}
    for t in np.unique(tex[keep & tx]):
        texids[int(t)] = float(area[keep & (tex == t)].sum() / tot)
    alpha_vals = {}
    for av in np.unique(A[drawn & (A > 0)]):
        alpha_vals[int(av)] = float(area[drawn & (A == av)].sum() / tot)
    tg = trans & (l >= 70) & ~tx
    return dict(
        faces=int(nf), verts=int(len(V)), models=int(mesh['nmodels']), welded_by_combine=bool(mesh['nmodels'] > 1),
        ambient=int(mesh['amb']), contrast_stored=int(mesh['con']), light_denominator=int(lt['den']),
        dir_amplitude_smooth=float(256 * 65 / lt['den']), dir_amplitude_flat=float(256 * 65 / (lt['den'] + lt['den'] // 2)),
        split_verts=split_v, split_vert_share=float(split_v / max(len(used), 1)),
        split_edge_len_share=float(ln[split_e].sum() / L), hard_edge_len_share=float(ln[hard].sum() / L),
        sharp35_len_share=float(ln[sharp].sum() / L), sharp45_len_share=float(ln[sharp45].sum() / L),
        sharp35_hard_coverage=float(ln[sharp & hard].sum() / max(ln[sharp].sum(), 1e-9)),
        sharp45_split_coverage=float(ln[sharp45 & split_e].sum() / max(ln[sharp45].sum(), 1e-9)),
        split_edges_on_soft_share=float(ln[split_e & (dih < 20)].sum() / max(ln[split_e].sum(), 1e-9)) if split_e.any() else float('nan'),
        flat_area_share=float(fa.sum() / tot), flat_count=int((flat & keep).sum()),
        flat_on_sharp35=flat_on_sharp, flat_on_soft20=flat_on_smooth,
        flat_mean_L=float(np.average(l[flat & paint], weights=area[flat & paint])) if (flat & paint).any() else float('nan'),
        smooth_mean_L=float(np.average(l[~flat & paint], weights=area[~flat & paint])) if (~flat & paint).any() else float('nan'),
        nonmanifold_edges=nonman, border_len_ratio=float(border / L),
        bevel_strip_area_share=float(area[strip].sum() / tot),
        convex35_len_share=float(ln[sharp & convex].sum() / L), concave35_len_share=float(ln[sharp & ~convex].sum() / L),
        dihedral_median=float(np.median(dih)) if len(dih) else 0.0,
        textured_area_share=float(area[keep & tx].sum() / tot), textures=texids,
        translucent_area_ratio=float(area[trans].sum() / tot), shimmer254_area_ratio=float(area[shimmer].sum() / tot),
        shimmer254_faces=int(shimmer.sum()), alpha_values=alpha_vals,
        translucent_glow70_area_ratio=float(area[tg].sum() / tot),
        translucent_mean_L=float(np.average(l[trans], weights=area[trans])) if trans.any() else float('nan'),
        translucent_mean_alpha=float(np.average(A[trans], weights=area[trans])) if trans.any() else float('nan'),
        colours=int(len(np.unique(C[paint]))),
        L_p10=lq(0.10), L_p50=lq(0.50), L_p90=lq(0.90), L_range=lq(0.90) - lq(0.10),
        dark_dead12_share=float(area[paint & (l <= 12)].sum() / tot),
        dark25_share=float(area[dark].sum() / tot),
        S_mean=float(np.average(s[paint], weights=pw)) if paint.any() else 0.0,
        S_dark=float(np.average(s[dark], weights=area[dark])) if dark.any() else float('nan'),
        S_lite=float(np.average(s[lite], weights=area[lite])) if lite.any() else float('nan'),
        corr_L_sun=wcorr(l[paint].astype(float), lam[paint], pw), corr_L_up=wcorr(l[paint].astype(float), up[paint], pw),
        corr_L_side=wcorr(l[paint].astype(float), lat[paint], pw), corr_L_height=wcorr(l[paint].astype(float), hgt[paint], pw),
        corr_L_cavity=wcorr(l[paint].astype(float), cav[paint], pw),
        wm_corr_sun=wcorr(lres[paint], lam[paint], pw), wm_corr_up=wcorr(lres[paint], up[paint], pw),
        wm_corr_side=wcorr(lres[paint], lat[paint], pw), wm_corr_height=wcorr(lres[paint], hgt[paint], pw),
        wm_corr_cavity=wcorr(lres[paint], cav[paint], pw),
        beta_up=float(beta[0]), beta_side=float(beta[1]), beta_height_sd=float(beta[2]), beta_cavity45=float(beta[3]),
        glow70_area_share=float(area[g70].sum() / tot), glow90_area_share=float(area[g90].sum() / tot),
        glow70_mean_L=glow_L, glow70_mean_S=float(np.average(s[g70], weights=area[g70])) if g70.any() else float('nan'),
        glow70_frame_L=frame_L, glow70_frame_contrast=(glow_L - frame_L) if g70.any() and rim.any() else float('nan'),
        glow70_shown_L=glow_shown, glow70_flat_share=float(area[g70 & flat].sum() / max(area[g70].sum(), 1e-9)) if g70.any() else float('nan'),
        glow70_faces=int(g70.sum()), glow70_hues=sorted({int(x) for x in h[g70]}),
        top_L=int(l[paint].max()) if paint.any() else 0,
        mean_brightness=float(bmean[keep].mean()), shown_L_p50=float(np.median(shown[paint])) if paint.any() else 0.0,
        **gs, **hd)


# ------------------------------------------------------------------------------------------------ image measures
def image_metrics(im, bg=BG):
    """lit-pixel statistics inside the subject (W3-B definitions, background = this renderer's)."""
    from scipy import ndimage
    a = np.asarray(im).astype(float)
    m = np.abs(a - np.array(bg)).sum(2) > 0
    inner = ndimage.binary_erosion(m, iterations=2)
    Lm = 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
    v = Lm[m]
    if not len(v):
        return {}
    gx = ndimage.sobel(Lm, 1); gy = ndimage.sobel(Lm, 0); G = (np.hypot(gx, gy) / 8.0)[inner]
    rgb = a[m] / 255
    mx, mn = rgb.max(1), rgb.min(1)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    hi, lo = v >= np.percentile(v, 75), v <= np.percentile(v, 25)
    deep = ndimage.binary_erosion(m, iterations=3)
    Lf = np.where(m, Lm, v.mean())
    wt = ndimage.white_tophat(Lf, size=7)[deep]; bt = ndimage.black_tophat(Lf, size=7)[deep]
    return dict(px=int(m.sum()), p05=float(np.percentile(v, 5)), p10=float(np.percentile(v, 10)),
                p50=float(np.percentile(v, 50)), p90=float(np.percentile(v, 90)), p99=float(np.percentile(v, 99)),
                dyn_p95_p10=float(np.percentile(v, 95) - np.percentile(v, 10)),
                crush20_share=float((v <= 20).mean()), bright200_share=float((v >= 200).mean()),
                bright160_share=float((v >= 160).mean()),
                glint_line_share=float((wt > 12).mean()), seam_line_share=float((bt > 12).mean()),
                grad_mean=float(G.mean()), edge_share_16=float((G >= 16).mean()),
                sat_lit=float(sat[hi].mean()), sat_shadow=float(sat[lo].mean()))


# ------------------------------------------------------------------------------------------------ drawing
def tile(key, yaw=1750, pitch=110, target=400, out=440, colours=None, tag='stand', entry=None, cache=None):
    """native render through the client's painter: real NPC / packed ours = stand frame 0 path; colours given = the
    posed static path (same silhouette) with every face recoloured."""
    keyid = hashlib.sha256(repr((key, yaw, pitch, target, out, None if colours is None else hashlib.md5(np.asarray(colours, np.int64).tobytes()).hexdigest(),
                                 tag, entry, cache)).encode()).hexdigest()[:20]
    p = WORK / 'cap' / f'{keyid}.png'
    if p.exists():
        with Image.open(p) as im:
            return im.convert('RGB')
    im, z = W.draw_fit(key, yaw, pitch, target=target, out=out, colours=colours, tag=tag, entry_override=entry, cache=cache)
    im.save(p)
    return im


def jdump(path, obj):
    def cv(o):
        if isinstance(o, np.integer): return int(o)
        if isinstance(o, np.floating): return float(o)
        if isinstance(o, np.ndarray): return o.tolist()
        return str(o)
    Path(path).write_text(json.dumps(obj, indent=1, default=cv), encoding='utf-8')


def font(n, bold=False):
    return W.font(n, bold)


# ------------------------------------------------------------------------------------------------ per-face maps
def face_classes(mesh):
    """per-face masks used by the maps: crevice (touches a concave >= 35 deg edge), strip (W3-B narrow bevel strip),
    flat, dead (painted L <= 12), hot (L >= 60, s >= 4), pale (L >= 70, s <= 1..2), trans (alpha 1..253), shimmer (254)."""
    V, F, C, T, A = mesh['V'], mesh['F'], mesh['C'], mesh['T'], mesh['A']
    nf = len(F)
    a, b_, c = V[F[:, 0]].astype(float), V[F[:, 1]].astype(float), V[F[:, 2]].astype(float)
    cr = np.cross(b_ - a, c - a); area = 0.5 * np.linalg.norm(cr, axis=1)
    nn = cr / np.maximum(np.linalg.norm(cr, axis=1), 1e-9)[:, None]
    f1, f2, ln, shared, _, _ = edges_by_position(V, F)
    dih = np.degrees(np.arccos(np.clip((nn[f1] * nn[f2]).sum(1), -1, 1)))
    cen = V[F].mean(1)
    convex = ((cen[f2] - cen[f1]) * nn[f1]).sum(1) < 0
    crev = np.zeros(nf, bool); m_ = (dih >= 35) & ~convex; crev[f1[m_]] = True; crev[f2[m_]] = True
    e2 = np.stack([((V[F[:, k]] - V[F[:, (k + 1) % 3]]).astype(float) ** 2).sum(1) for k in range(3)], 1).max(1)
    alt = 2 * area / np.sqrt(np.maximum(e2, 1e-9))
    s30 = np.zeros(nf, bool); s30[f1[dih >= 30]] = True; s30[f2[dih >= 30]] = True
    h, s, l = hsl(C)
    opaque = (A == 0) & (T < 2)
    return dict(crevice=crev & opaque, strip=(alt <= 3) & s30 & opaque, flat=(T == 1) & opaque,
                dead=(l <= 12) & opaque, hot=(l >= 60) & (s >= 4) & opaque, pale=(l >= 70) & (s <= 2) & opaque,
                trans=(A > 0) & (A < 254), shimmer=A == 254, l=l, s=s, h=h)


MAPC = dict(base=pack(0, 0, 62), crevice=pack(43, 6, 40), strip=pack(32, 7, 70), flat=pack(10, 7, 80),
            dead=pack(0, 7, 34), hot=pack(5, 7, 70), pale=pack(0, 0, 120), trans=pack(32, 7, 64), shimmer=pack(53, 7, 60),
            dark=pack(0, 0, 14))


def map_tile(key, colours, show_shimmer=False, **kw):
    """the posed static path with every face recoloured; show_shimmer=True turns alpha-254 'shift' faces into opaque
    faces so their extent can be seen (they are near-invisible in the game)."""
    p = W.posed(key)
    saved = p['A']
    if show_shimmer:
        A2 = p['A'].copy(); A2[A2 == 254] = 0; p['A'] = A2
    try:
        return tile(key, colours=colours, tag='n4map-sh' if show_shimmer else 'n4map', **kw)
    finally:
        p['A'] = saved
