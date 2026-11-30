"""wlib.py: shared measurement code for the endgame weapon / off-hand study (research-weapons-craft).

Read-only use of shared code: tools/osrscache.py (model decoder, a port of the client's), research-items/itemlib.py
(model loading, encoder), tools-blender-craft/craftgeo.py (edges, face frames) and paint_study.py (material split).
Nothing outside this folder is written.

COORDINATES. Raw decoded models are in cache coordinates: x (the figure's RIGHT is -x), y DOWN, z (the figure's FRONT
is -z). Every measurement here converts to WORLD = (x, up = -y, z) and says so. Game units: 128 to a tile.
"""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import json, math, re, sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
TF = HERE.parents[1]
sys.dont_write_bytecode = True
for p in (TF / 'tools', TF / 'studies/research-items', TF / 'studies/tools-blender-craft'):
    if str(p) not in sys.path:
        sys.path.append(str(p))
import osrscache as O          # noqa: E402
import itemlib as IL           # noqa: E402
import craftgeo as G           # noqa: E402

ARCH = Path(_AP.fix(r'<REFERENCE_ARCHIVE>'))
TSPS = Path(_AP.fix(r'<TSPS_CHECKOUT>\server\data\definitions'))
CACHE = str(O.CACHE)
DATA = HERE / 'data'
PROOF = TF / 'render/research-weapons-craft-proof'
POSE = _AP.exe('craft_pose.exe', TF / 'studies/research-jagex-craft')          # read-only use (built by research-jagex-craft)
EXAMPLES = _AP.bindir()
GROUND = _AP.exe('live_ground.exe', EXAMPLES)
ICONS = _AP.exe('research_items.exe', EXAMPLES)

# --------------------------------------------------------------------------------------------- the study set
# attack = the sequence the real item plays when it attacks (sequence-names.json names in the comment); the
# server's own table (item-combat-styles.json) uses the generic class sequence where noted.
STUDY = [
    # class bow
    dict(id=20997, cls='bow', short='Twisted bow', attack=426),            # HUMAN_BOW
    dict(id=25865, cls='bow', short='Bow of faerdhinen', attack=426),
    dict(id=27610, cls='bow', short='Venator bow', attack=9858),           # HUMAN_WEAPON_BOW_VENATOR01_SHOOT (server: 426)
    dict(id=11235, cls='bow', short='Dark bow', attack=426),
    # class 2h
    dict(id=22325, cls='2h', short='Scythe of vitur', attack=8056),        # SCYTHE_OF_VITUR_ATTACK (server: 440)
    dict(id=28338, cls='2h', short='Soulreaper axe', attack=10172),        # ANCIENT_AXE_CRUSH (server: 395/401)
    dict(id=27275, cls='2h', short="Tumeken's shadow", attack=9493),       # TOA_SOT_CAST_B (server: 0)
    dict(id=21003, cls='2h', short='Elder maul', attack=7516),             # HUMAN_ELDER_MAUL_ATTACK
    # class 1h
    dict(id=26219, cls='1h', short="Osmumten's fang", attack=9471),        # HUMAN_OSMUMTENS_FANG (server: 412/390)
    dict(id=22324, cls='1h', short='Ghrazi rapier', attack=8145),          # GHRAZI_RAPIER_ATTACK
    dict(id=23995, cls='1h', short='Blade of saeldor', attack=390),        # HUMAN_SWORD_SLASH
    dict(id=27690, cls='1h', short='Voidwaker', attack=390),
    # class shield (no attack of its own: the block sequence, and a slash with a 1h in the other hand on the boards)
    dict(id=12817, cls='shield', short='Elysian spirit shield', attack=1156),   # HUMAN_SHIELD_DEFENCE (server block)
    dict(id=22002, cls='shield', short='Dragonfire ward', attack=1156),
    dict(id=21000, cls='shield', short='Twisted buckler', attack=1156),
    dict(id=27251, cls='shield', short="Elidinis' ward (f)", attack=1156),
    dict(id=22322, cls='shield', short='Avernic defender', attack=1156),
]
BY_ID = {s['id']: s for s in STUDY}
CLASSES = ['bow', '2h', '1h', 'shield']
CAST = 1167                          # HUMAN_CASTWAVE_STAFF (the brief's cast; Shadow's real cast is 9493)
DEFAULT_ANIMS = dict(stand=808, walk=819, run=824)

# standard male figure (research-items/data/kits-male.txt): hands kit 33 = model 176, vertex labels 27/28 = the hands
HANDS_MODEL = 176
UNITS_PER_PX_1X = 128 / 33.3          # default zoom: 33.3 px per tile at the faithful rig (PRESETS.md)
UNITS_PER_PX_CLOSE = UNITS_PER_PX_1X / 1.75


def item_def(iid):
    p = next((ARCH / 'items').glob(f'*/{iid}.json'))
    return json.loads(p.read_text())


_server = None


def server(iid):
    """The TSPS server's row for an item: stand/walk/run/block sequences, weapon interface, two-handed flag."""
    global _server
    if _server is None:
        _server = {x['id']: x for x in json.loads((TSPS / 'item-gameplay.json').read_text(encoding='utf8'))}
    return _server.get(iid, {})


def anims(iid):
    s = server(iid)
    out = {k: s.get(f'{k}Anim') or DEFAULT_ANIMS.get(k) for k in ('stand', 'walk', 'run')}
    out['block'] = s.get('blockAnim') or 424
    out['attack'] = BY_ID[iid]['attack'] if iid in BY_ID else None
    out['server_has_row'] = bool(s.get('standAnim'))
    return out


# --------------------------------------------------------------------------------------------- models
def _decode(mid):
    raw = O.unpack(O.group(7, mid))
    return O.decode_model(raw)


def _recolor(m, d):
    rc = d.get('recolors') or []
    if not rc:
        return m
    col = list(m['colors'])
    pairs = [tuple(p) for p in rc] if rc and isinstance(rc[0], (list, tuple)) else list(zip(rc[0::2], rc[1::2]))
    for a, b in pairs:
        col = [b if c == a else c for c in col]
    m = dict(m); m['colors'] = col
    return m


def merged(mids):
    ms = [_decode(i) for i in mids if i not in (-1, None)]
    if not ms:
        return None
    if len(ms) == 1:
        return ms[0]
    vs, fs = [], []
    for m in ms:
        vs += list(m['vertex_skins'] or [0] * len(m['vertices']))
        fs += list(m['face_skins'] or [0] * len(m['faces']))
    out = O.merge(ms)
    out['vertex_skins'] = vs; out['face_skins'] = fs
    out.setdefault('priorities', [])
    return out


def worn(iid, gender=0):
    d = item_def(iid)
    ids = d['wear_models'][gender]
    m = merged(ids)
    if m is None:
        return None
    m = _recolor(m, d)
    m['source'] = f'item:{iid} worn {"male" if gender == 0 else "female"} models {[i for i in ids if i != -1]}'
    return m


def ground(iid):
    """The inventory / ground model with the definition's scale (x, y, z / 128) and recolours."""
    d = item_def(iid)
    m = _recolor(_decode(d['inventory_model']), d)
    sc = np.array(d.get('scale') or [128, 128, 128], float) / 128
    m = dict(m); m['vertices'] = (np.array(m['vertices'], float) * sc).tolist()
    m['source'] = f'item:{iid} inventory model {d["inventory_model"]} scale {d.get("scale")}'
    return m


def from_bin(path):
    m = O.decode_model(Path(path).read_bytes())
    m['source'] = str(path)
    return m


def load(spec, gender=0):
    """item:ID (male worn) | item:ID@female | ground:ID | PATH.bin"""
    if spec.startswith('item:'):
        iid, _, g = spec[5:].partition('@')
        return worn(int(iid), 1 if g == 'female' else gender)
    if spec.startswith('ground:'):
        return ground(int(spec[7:]))
    return from_bin(spec)


def arrays(m):
    """WORLD vertices (x, up, z) float, faces int, per-face h s l, area, render type, alpha, texture, priority."""
    V = np.array(m['vertices'], float).reshape(-1, 3) * [1, -1, 1]
    F = np.array(m['faces'], int).reshape(-1, 3)
    c = np.array(m['colors'], int)
    h, s, l = (c >> 10) & 63, (c >> 7) & 7, c & 127
    nf = len(F)
    rt = np.array(m.get('render_types') or [0] * nf, int)
    al = np.array(m.get('alpha') or [0] * nf, int)
    tx = np.array(m.get('face_textures') or [-1] * nf, int)
    pr = np.array(m.get('priorities') or ([m.get('uniform_priority') or 0] * nf), int)
    t = V[F]
    area = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) / 2
    vs = np.array(m.get('vertex_skins') or [0] * len(V), int)
    fs = np.array(m.get('face_skins') or [0] * nf, int)
    return dict(V=V, F=F, h=h, s=s, l=l, area=area, rt=rt, alpha=al, tex=tx, prio=pr, vskin=vs, fskin=fs, col=c)


def hist(xs):
    vals, cnt = np.unique(np.asarray(xs), return_counts=True)
    return {int(v): int(n) for v, n in zip(vals, cnt)}


# --------------------------------------------------------------------------------------------- hands
_hands = None


def hands():
    """Bind-pose centroids (WORLD) of the standard male hands: label 27 and 28 of hands kit model 176."""
    global _hands
    if _hands is None:
        m = _decode(HANDS_MODEL)
        V = np.array(m['vertices'], float) * [1, -1, 1]
        sk = np.array(m['vertex_skins'])
        _hands = {int(k): V[sk == k].mean(0) for k in (27, 28)}
    return _hands


# --------------------------------------------------------------------------------------------- geometry
def pca(V, w=None):
    c = V.mean(0) if w is None else (V * w[:, None]).sum(0) / w.sum()
    X = V - c
    cov = np.cov(X.T) if w is None else (X * w[:, None]).T @ X / w.sum()
    ev, vec = np.linalg.eigh(cov)
    vec = vec[:, ::-1]
    P = X @ vec
    return c, vec, P.min(0), P.max(0)


def shells(F, nv):
    parent = list(range(nv))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]; a = parent[a]
        return a
    for a, b, c in F:
        for p, q in ((a, b), (b, c)):
            rp, rq = find(p), find(q)
            if rp != rq:
                parent[rp] = rq
    roots = np.array([find(i) for i in range(nv)])
    return roots


def section_points(V, F, axis, origin, t):
    """Points where the plane {(p - origin) . axis = t} cuts the triangles."""
    d = (V - origin) @ axis - t
    tri = d[F]
    pts = []
    for k in range(3):
        a, b = F[:, k], F[:, (k + 1) % 3]
        da, db = d[a], d[b]
        cross = (da * db) < 0
        if cross.any():
            u = da[cross] / (da[cross] - db[cross])
            pts.append(V[a[cross]] + (V[b[cross]] - V[a[cross]]) * u[:, None])
    del tri
    return np.concatenate(pts) if pts else np.zeros((0, 3))


def member_profile(V, F, stations=40):
    """Cross-section of every connected shell at `stations` planes along the WHOLE model's long axis.
    Returns rows (station fraction, shell id, broad extent, narrow extent) using the section's own 2D PCA, so a
    diagonal string or limb is measured across itself, not across the model's axes."""
    c, vec, lo, hi = pca(V)
    ax = vec[:, 0]
    roots = shells(F, len(V))
    rows = []
    for k in range(stations):
        frac = (k + 0.5) / stations
        t = lo[0] + (hi[0] - lo[0]) * frac
        for r in np.unique(roots):
            fsel = roots[F[:, 0]] == r
            if fsel.sum() < 2:
                continue
            P = section_points(V, F[fsel], ax, c, t)
            if len(P) < 2:
                continue
            Q = P - P.mean(0)
            Q = Q - np.outer(Q @ ax, ax)
            if len(P) >= 3:
                ev, v2 = np.linalg.eigh(np.cov(Q.T))
                v2 = v2[:, ::-1]
                pr = Q @ v2[:, :2]
                e = pr.max(0) - pr.min(0)
            else:
                e = np.array([np.linalg.norm(Q[0] - Q[1]), 0.0])
            rows.append((frac, int(r), float(e[0]), float(e[1])))
    return rows


def raster(P2, F, res=1.0):
    """Fill the triangles of 2D points P2 (units) into a boolean mask at `res` units per pixel."""
    from PIL import Image, ImageDraw
    lo = P2.min(0) - 2
    Q = (P2 - lo) / res
    W, H = (np.ceil(Q.max(0)) + 3).astype(int)
    im = Image.new('1', (int(W), int(H)), 0)
    dr = ImageDraw.Draw(im)
    for f in F:
        dr.polygon([tuple(Q[i]) for i in f], fill=1, outline=1)
    return np.array(im, bool)


def solidity(mask):
    import cv2
    m = mask.astype(np.uint8)
    cnt, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not cnt:
        return 0.0, 0.0
    hull = cv2.convexHull(np.concatenate(cnt))
    hm = np.zeros_like(m); cv2.fillPoly(hm, [hull], 1)
    filled = m.sum()
    # holes: background pixels enclosed by the outer contour
    outer = np.zeros_like(m); cv2.drawContours(outer, cnt, -1, 1, thickness=-1)
    return float(filled / max(hm.sum(), 1)), float((outer.sum() - filled) / max(outer.sum(), 1))


def kabsch(A, B):
    """Best rotation R (and translation) taking A onto B (rows paired). Returns R, rms."""
    a, b = A - A.mean(0), B - B.mean(0)
    U, S, Vt = np.linalg.svd(a.T @ b)
    dd = np.sign(np.linalg.det(U @ Vt))
    D = np.diag([1, 1, dd])
    R = (U @ D @ Vt).T
    rms = float(np.sqrt(((a @ R.T - b) ** 2).sum(1).mean()))
    return R, rms


def materials(h, s, area):
    """Greedy (hue, sat) merge by area (research-paint / paint_study.py rule): index per face, seeds."""
    from collections import defaultdict
    w = defaultdict(float)
    for hh, ss, a in zip(h, s, area):
        w[(int(hh), int(ss))] += a
    seeds, assign = [], {}
    for (hh, ss), _ in sorted(w.items(), key=lambda kv: -kv[1]):
        for k, (sh, s2) in enumerate(seeds):
            grey = ss <= 1 and s2 <= 1
            near = ss > 1 and s2 > 1 and abs(((hh - sh + 32) % 64) - 32) <= 2 and abs(ss - s2) <= 2
            if grey or near:
                assign[(hh, ss)] = k; break
        else:
            assign[(hh, ss)] = len(seeds); seeds.append((hh, ss))
    return np.array([assign[(int(a), int(b))] for a, b in zip(h, s)], int), seeds


def wq(x, w, q):
    o = np.argsort(x); x, w = np.asarray(x, float)[o], np.asarray(w, float)[o]
    c = np.cumsum(w)
    return float(x[np.searchsorted(c, q * c[-1])]) if len(x) else float('nan')


def paint_stats(A, keep=None):
    """Per-material lightness ramps and the paint-change shares of PAINT-STUDY.md (craftgeo edges, folds < 8 deg)."""
    keep = np.ones(len(A['F']), bool) if keep is None else keep
    V, F = A['V'], A['F']
    h, s, l, area, tex = A['h'], A['s'], A['l'], A['area'], A['tex']
    mat, seeds = materials(h[keep], s[keep], area[keep])
    mats = np.full(len(F), -1); mats[keep] = mat
    tot = area[keep].sum() or 1
    out = dict(materials=[])
    for k, (sh, ss) in enumerate(seeds):
        sel = mats == k
        if area[sel].sum() / tot < 0.01:
            continue
        L = l[sel]
        out['materials'].append(dict(hue=int(sh), sat=int(ss), area_share=round(float(area[sel].sum() / tot), 3),
                                     faces=int(sel.sum()), tones=int(len(np.unique(L))),
                                     L_p10=wq(L, area[sel], .1), L_p50=wq(L, area[sel], .5), L_p90=wq(L, area[sel], .9),
                                     L_min=int(L.min()), L_max=int(L.max())))
    # edges between kept faces (positions welded to 0.5 units: craftgeo.edges on y-up, outward faces)
    Fk = F.copy()
    fa, fb, ln, dih = G.edges(V, Fk[:, ::-1])
    ok = keep[fa] & keep[fb]
    fa, fb, ln, dih = fa[ok], fb[ok], ln[ok], dih[ok]
    col = A['col']
    same = mats[fa] == mats[fb]
    chg = (col[fa] != col[fb]) | (tex[fa] != tex[fb])
    flat = same & (np.abs(dih) < 8)
    dl = np.abs(l[fa].astype(float) - l[fb])
    out['flat_change_share'] = float(ln[flat & chg].sum() / max(ln[flat].sum(), 1e-9)) if flat.any() else None
    out['flat_edge_length'] = float(ln[flat].sum())
    out['within_change_share'] = float(ln[same & chg].sum() / max(ln[same].sum(), 1e-9)) if same.any() else None
    out['seam_mean_absdL'] = float((ln[~same] * dl[~same]).sum() / max(ln[~same].sum(), 1e-9)) if (~same).any() else None
    k = keep
    out['dark_share'] = float(area[k & (l < 20)].sum() / tot)
    out['bright_share'] = float(area[k & (l >= 80)].sum() / tot)
    out['accent_share'] = float(area[k & (s >= 5) & (l >= 20)].sum() / tot)
    out['L_p05'] = wq(l[k], area[k], .05); out['L_p50'] = wq(l[k], area[k], .5); out['L_p95'] = wq(l[k], area[k], .95)
    out['colours'] = int(len(np.unique(col[k])))
    out['_mats'] = mats
    out['_edges'] = (fa, fb)
    return out


def accent_patches(A, mats, edges, accent_mats):
    """Connected patches (faces joined by a shared edge) of the accent materials; areas in units^2."""
    fa, fb = edges
    sel = np.isin(mats, accent_mats)
    idx = np.where(sel)[0]
    if not len(idx):
        return []
    parent = {i: i for i in idx}

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]; a = parent[a]
        return a
    for a, b in zip(fa, fb):
        if sel[a] and sel[b]:
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[ra] = rb
    groups = {}
    for i in idx:
        groups.setdefault(find(i), []).append(i)
    return sorted((float(A['area'][g].sum()) for g in groups.values()), reverse=True)


def angle_deg(u, v):
    return float(np.degrees(np.arccos(np.clip(abs(np.dot(u, v)) / (np.linalg.norm(u) * np.linalg.norm(v)), -1, 1))))


def point_surface_distance(p, V, F):
    """Smallest distance from point p to the triangles (closest point on triangle, Ericson's regions, vectorised)."""
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    ab, ac, ap = b - a, c - a, p - a
    d1, d2 = (ab * ap).sum(1), (ac * ap).sum(1)
    bp = p - b; d3, d4 = (ab * bp).sum(1), (ac * bp).sum(1)
    cp = p - c; d5, d6 = (ab * cp).sum(1), (ac * cp).sum(1)
    va = d3 * d6 - d5 * d4; vb = d5 * d2 - d1 * d6; vc = d1 * d4 - d3 * d2
    den = va + vb + vc
    den = np.where(np.abs(den) < 1e-12, 1e-12, den)
    v = vb / den; w = vc / den
    q = a + ab * v[:, None] + ac * w[:, None]                           # interior
    # edge and vertex regions
    m = (d1 <= 0) & (d2 <= 0); q[m] = a[m]
    m = (d3 >= 0) & (d4 <= d3); q[m] = b[m]
    m = (d6 >= 0) & (d5 <= d6); q[m] = c[m]
    m = (vc <= 0) & (d1 >= 0) & (d3 <= 0) & ~((d1 <= 0) & (d2 <= 0))
    t = d1 / np.where(np.abs(d1 - d3) < 1e-12, 1e-12, d1 - d3); q[m] = (a + ab * t[:, None])[m]
    m2 = (vb <= 0) & (d2 >= 0) & (d6 <= 0) & ~((d1 <= 0) & (d2 <= 0))
    t = d2 / np.where(np.abs(d2 - d6) < 1e-12, 1e-12, d2 - d6); q[m2] = (a + ac * t[:, None])[m2]
    m3 = (va <= 0) & ((d4 - d3) >= 0) & ((d5 - d6) >= 0)
    t = (d4 - d3) / np.where(np.abs((d4 - d3) + (d5 - d6)) < 1e-12, 1e-12, (d4 - d3) + (d5 - d6))
    q[m3] = (b + (c - b) * t[:, None])[m3]
    return float(np.linalg.norm(q - p, axis=1).min())
