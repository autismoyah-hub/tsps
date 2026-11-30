"""w3blib.py: shared helpers for research track W3-B (crisp metallic finish / anti-matte forensics).

Everything visual is drawn by the revision-239 client port (w1b_lab.exe: Model::combine, Model::light, the actor
painter). Geometry and lighting numbers use a line-for-line numpy port of model_light.rs (from research-r2's r2lib)
and of model_merge.rs (every worn piece is welded by EQUAL INTEGER COORDINATE when the player model is combined).

Private: cache-derived numbers and pictures stay on this machine. Run with the adapter venv, `python -I`.
"""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import hashlib, json, math, os, subprocess, sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
TF = HERE.parents[1]
BB = TF / 'builds'
RENDER = TF / 'render' / HERE.name
WORK = HERE / 'work'
DATA = HERE / 'data'
for d in (RENDER, WORK, DATA, WORK / 'cap', WORK / 'bins'):
    d.mkdir(parents=True, exist_ok=True)
for p in (TF / 'tools', BB / 'research-items', BB / 'research-r2-jagex-shading'):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
import osrscache as OC          # noqa: E402
import itemlib as IL            # noqa: E402
import r2lib as R2              # noqa: E402  (byte-exact colour / render-type patching, light port)

LAB = BB / 'research-w1b-armour-sets' / 'w1b_lab.exe'
CACHE = _AP.fix(r'<OSRS_CACHE_239>')
OBS = BB / 'w1-proof-obsidian-set' / 'item-pack'
ARS = BB / 'w2-proof-eclipse-arsenal' / 'item-pack'
KRAGOX = BB / 'boss-kragox' / 'kragox-final.bin'
WORN_LIGHT = '64,850,-30,-50,-30'
ALBEDO_LIGHT = '128,400000,-30,-50,-30'     # brightness 128 exactly: shown L = painted L (paint only)
BG = '667667'
CLAY = R2.hsl_pack(0, 0, 70)                 # neutral grey, s=0: shading = geometry + normals only

SLOTSPEC = {0: 'head', 1: 'cape', 3: 'weapon', 4: 'body', 5: 'shield', 6: 'arms', 7: 'legs', 8: 'hair', 9: 'hands',
            10: 'feet', 11: 'jaw'}
OBS_SPEC = {'helm': 'head+hair+jaw', 'platebody': 'body+arms', 'platelegs': 'legs', 'gauntlets': 'hands',
            'greaves': 'feet'}

# --------------------------------------------------------------------------------------------- subjects
REAL_SETS = {  # key: (label, [item ids: head, body, legs]) -- each set's OWN pieces only
    'torva': ('Torva', [26382, 26384, 26386]),
    'oathplate': ('Oathplate', [30750, 30753, 30756]),
    'justiciar': ('Justiciar', [22326, 22327, 22328]),
    'inquisitor': ("Inquisitor's", [24419, 24420, 24421]),
    'masori': ('Masori (f)', [27235, 27238, 27241]),
    'virtus': ('Virtus', [26241, 26243, 26245]),
    'bandos': ('Bandos (+N. faceguard)', [24271, 11832, 11834]),
    'crystal': ('Crystal', [23971, 23975, 23979]),
    'ancestral': ('Ancestral', [21018, 21021, 21024]),
}
REAL_WEAPONS = {
    'soulreaper': ('Soulreaper axe', 28338), 'elidinis': ("Elidinis' ward (f)", 27251),
    'dragonfire': ('Dragonfire ward', 22002), 'ags': ('Ancient godsword', 26233), 'colossal': ('Colossal blade', 27021),
}


def obs_pieces(g='male', slots=('helm', 'platebody', 'platelegs'), folder=OBS):
    return [(Path(folder) / f'{g}-{k}.bin', OBS_SPEC[k]) for k in slots]


def item_spec(d):
    return '+'.join(SLOTSPEC[p] for p in d['wear_positions'] if p in SLOTSPEC) or 'weapon'


# --------------------------------------------------------------------------------------------- loading
def raw_bytes(mid):
    return OC.unpack(OC.group(7, mid))


def item_parts(item_id, gender=0):
    """list of decoded worn parts (wear offset + item recolours applied) for a real item."""
    d = IL.items()[item_id]
    out = []
    for mid in IL.worn_ids(d, gender):
        m = OC.decode_model(raw_bytes(mid))
        rec = dict((a, b) for a, b in (d.get('recolor') or []))
        m['colors'] = [rec.get(c, c) for c in m['colors']]
        off = d['wear_offset'][gender]
        if off:
            m['vertices'] = [[v[0], v[1] + off, v[2]] for v in m['vertices']]
        out.append(m)
    return out


def bin_part(path):
    return OC.decode_model(Path(path).read_bytes())


def mesh(parts, weld=True):
    """dict(V, F, colors, rt, alpha, tex, prio, part). weld=True: model_merge.rs Model::combine (every equal integer
    coordinate becomes ONE vertex index, across and WITHIN parts); weld=False: plain concatenation (split vertices
    stay split, as a single-part NPC / ground model is drawn)."""
    pos, V, F, cols, rts, als, txs, prs, pid = {}, [], [], [], [], [], [], [], []
    off = 0
    for k, m in enumerate(parts):
        nf = len(m['faces'])
        if weld:
            def idx(i):
                p = tuple(int(x) for x in m['vertices'][i])
                if p not in pos:
                    pos[p] = len(V); V.append(p)
                return pos[p]
            F += [tuple(idx(i) for i in f) for f in m['faces']]
        else:
            V += [tuple(int(x) for x in v) for v in m['vertices']]
            F += [tuple(off + i for i in f) for f in m['faces']]
            off += len(m['vertices'])
        cols += list(m['colors']); rts += list(m['render_types'] or [0] * nf); als += list(m['alpha'] or [0] * nf)
        txs += list(m['face_textures'] or [-1] * nf)
        pr = m.get('priorities')
        prs += list(pr) if pr else [m.get('priority', 0) or 0] * nf
        pid += [k] * nf
    return dict(V=np.array(V, np.int64).reshape(-1, 3), F=np.array(F, np.int64).reshape(-1, 3),
                colors=np.array(cols, np.int64), rt=np.array(rts, np.int64) & 1 if rts else np.zeros(0, np.int64),
                alpha=np.array(als, np.int64), tex=np.array(txs, np.int64), prio=np.array(prs, np.int64),
                part=np.array(pid, np.int64))


# --------------------------------------------------------------------------------------------- client renders
def lab(entries, *, yaw=192, pitch=128, dist=984, focal=2000, aim=100, size=(650, 480), gender=0, seq=808, frame=0,
        light=WORN_LIGHT, draw='actor', head=False):
    """one client capture per entry (cached by argument hash). Returns list of RGB images."""
    w, h = size
    args = [f'zoom={dist}', f'yaw={yaw}', f'pitch={pitch}', f'gender={gender}', f'cell={w}x{h}', f'draw={draw}',
            ('center=model' if aim is None else f'aim={aim}')]
    if head:
        args.append('head=1')
    if seq is not None:
        args += [f'seq={seq}', f'frames={frame}']
    stamps = [os.path.getmtime(p.split(':', 1)[1].split('@')[0]) for e in entries for p in e.split('+')
              if p.startswith('model:')]
    key = hashlib.sha256(repr((args, entries, focal, light, BG, stamps)).encode()).hexdigest()[:20]
    pics = [WORK / 'cap' / f'{key}-{i}.png' for i in range(len(entries))]
    if not all(p.exists() for p in pics):
        bmp = WORK / 'cap' / f'{key}.bmp'
        env = {**os.environ, 'CRAFT_FOCAL': str(focal), 'W1B_LIGHT': light, 'W1B_BG': BG}
        r = subprocess.run([str(LAB), CACHE, str(bmp), *args, *entries], capture_output=True, env=env)
        s = (r.stdout + r.stderr).decode(errors='replace')
        if r.returncode or 'NOT APPLIED' in s or 'WARNING' in s:
            raise RuntimeError(s[-3000:])
        with Image.open(bmp) as im:
            im = im.convert('RGB')
        for i, p in enumerate(pics):
            im.crop((i * w, 0, (i + 1) * w, h)).save(p)
        bmp.unlink()
        (WORK / 'cap' / f'{key}.json').write_text(json.dumps(dict(args=args, entries=entries, focal=focal, light=light)))
    out = []
    for p in pics:
        with Image.open(p) as im:
            out.append(im.convert('RGB'))
    return out


def fgmask(im):
    a = np.asarray(im).astype(int)
    b = np.array([int(BG[i:i + 2], 16) for i in (0, 2, 4)])
    return np.abs(a - b).sum(2) > 0


def bbox(im):
    return ImageChops.difference(im, Image.new('RGB', im.size, '#' + BG)).getbbox()


def write_patched(src_bytes, colors, out):
    """byte-exact copy of a model file with only its colour stream replaced."""
    data = R2.patch(src_bytes, colors=colors)
    Path(out).write_bytes(data)
    return Path(out)


def clay_bin(src_bytes, out):
    m = OC.decode_model(src_bytes)
    return write_patched(src_bytes, [CLAY] * len(m['faces']), out)


def real_entry(item_id, mode='lit', gender=0):
    """lab entry for a real worn item; mode 'clay' writes colour-patched copies of its worn model(s)."""
    if mode != 'clay':
        return f'item:{item_id}'
    d = IL.items()[item_id]
    assert not any(d['wear_offset']), 'clay copy cannot carry a wear offset'
    spec = item_spec(d)
    ents = []
    for mid in IL.worn_ids(d, gender):
        p = WORK / 'bins' / f'clay-{mid}.bin'
        if not p.exists():
            clay_bin(raw_bytes(mid), p)
        ents.append(f'model:{p.as_posix()}@{spec}')
    return '+'.join(ents)


def bin_entry(path, spec, mode='lit'):
    path = Path(path)
    if mode == 'clay':
        p = WORK / 'bins' / f'clay-{path.parent.parent.name}-{path.parent.name}-{path.stem}.bin'
        if not p.exists() or p.stat().st_mtime < path.stat().st_mtime:
            clay_bin(path.read_bytes(), p)
        path = p
    return f'model:{path.as_posix()}@{spec}'


def light_mode(mode):
    return ALBEDO_LIGHT if mode == 'albedo' else WORN_LIGHT


# --------------------------------------------------------------------------------------------- image metrics
def luma(im):
    a = np.asarray(im).astype(float)
    return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]


def sobel(L):
    from scipy import ndimage
    gx = ndimage.sobel(L, 1); gy = ndimage.sobel(L, 0)
    return np.hypot(gx, gy) / 8.0       # per-pixel luma step (Sobel normalised to a unit step = 1)


def image_metrics(im):
    """lit-pixel statistics inside the subject (silhouette edge excluded for gradients)."""
    from scipy import ndimage
    import colorsys
    m = fgmask(im)
    inner = ndimage.binary_erosion(m, iterations=2)
    L = luma(im)
    v = L[m]
    pc = {f'p{q:02d}': float(np.percentile(v, q)) for q in (5, 10, 25, 50, 75, 95, 99)}
    G = sobel(L)[inner]
    a = np.asarray(im).astype(float)[m] / 255
    mx, mn = a.max(1), a.min(1)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    hi, lo = v >= np.percentile(v, 75), v <= np.percentile(v, 25)

    def hue(sel):
        rgb = a[sel]
        hs = np.array([colorsys.rgb_to_hsv(*p)[0] for p in rgb[::max(1, len(rgb) // 4000)]])
        ss = np.array([colorsys.rgb_to_hsv(*p)[1] for p in rgb[::max(1, len(rgb) // 4000)]])
        ang = hs * 2 * np.pi
        z = (ss * np.exp(1j * ang)).mean()
        return float(np.degrees(np.angle(z)) % 360), float(abs(z))
    h_hi, c_hi = hue(hi); h_lo, c_lo = hue(lo)
    deep = ndimage.binary_erosion(m, iterations=3)
    Lf = np.where(m, L, L[m].mean())
    wt = ndimage.white_tophat(Lf, size=7)[deep]       # thin BRIGHT lines (rim glints) <= ~6 px wide
    bt = ndimage.black_tophat(Lf, size=7)[deep]       # thin DARK lines (seams, crevices)
    return dict(px=int(m.sum()), **pc, glint_line_share=float((wt > 12).mean()), seam_line_share=float((bt > 12).mean()),
                glint_line_mean=float(wt.mean()), seam_line_mean=float(bt.mean()), dyn_p95_p10=pc['p95'] - pc['p10'], dyn_p99_p05=pc['p99'] - pc['p05'],
                grad_mean=float(G.mean()), grad_p90=float(np.percentile(G, 90)),
                edge_share_8=float((G >= 8).mean()), edge_share_16=float((G >= 16).mean()),
                sat_lit=float(sat[hi].mean()), sat_shadow=float(sat[lo].mean()),
                hue_lit=h_hi, hue_shadow=h_lo, chroma_lit=c_hi, chroma_shadow=c_lo,
                hue_shift=float(((h_hi - h_lo + 180) % 360) - 180))


# --------------------------------------------------------------------------------------------- geometry metrics
def face_normals(V, F):
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    n = np.cross(b - a, c - a).astype(float)
    area = 0.5 * np.linalg.norm(n, axis=1)
    nn = n / np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]
    return nn, area


def clusters(V, tol):
    """union-find of vertices whose positions are within `tol` units (tol=0: equal coordinates)."""
    from scipy.spatial import cKDTree
    parent = np.arange(len(V))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]; i = parent[i]
        return i
    if len(V):
        for i, j in cKDTree(V.astype(float)).query_pairs(tol + 1e-6):
            ri, rj = find(i), find(j)
            if ri != rj:
                parent[max(ri, rj)] = min(ri, rj)
    return np.array([find(i) for i in range(len(V))])


def geo_edges(M, tol=2.0):
    """faces adjacent across a GEOMETRIC edge (endpoints within tol units). Returns arrays (f1, f2, length,
    shared_index: True when both faces use the SAME two vertex indices = the client shades the edge smoothly)."""
    V, F = M['V'], M['F']
    cid = clusters(V, tol)
    emap = {}
    for fi, f in enumerate(F):
        for k in range(3):
            a, b = int(f[k]), int(f[(k + 1) % 3])
            ca, cb = cid[a], cid[b]
            if ca == cb:
                continue
            key = (min(ca, cb), max(ca, cb))
            emap.setdefault(key, []).append((fi, min(a, b), max(a, b)))
    f1, f2, ln, sh = [], [], [], []
    for key, lst in emap.items():
        if len(lst) != 2:
            continue
        (fa, a1, b1), (fb, a2, b2) = lst
        f1.append(fa); f2.append(fb)
        ln.append(float(np.linalg.norm(V[a1] - V[b1])))
        sh.append(a1 == a2 and b1 == b2)
    return np.array(f1, int), np.array(f2, int), np.array(ln), np.array(sh, bool)


def geometry_metrics(parts, weld=True):
    """Hypotheses A, C, D measured on the mesh the client lights (weld=True for worn)."""
    raw = mesh(parts, weld=False)
    M = mesh(parts, weld=weld)
    V, F = M['V'], M['F']
    nn, area = face_normals(V, F)
    keep = (M['alpha'] < 254) & (area > 0)
    tot = area[keep].sum()
    # raw split vertices: equal position, different index, inside the SAME part (what an author exported)
    dups = 0
    for k in range(int(raw['part'].max()) + 1 if len(raw['part']) else 0):
        used = np.unique(raw['F'][raw['part'] == k])
        pts = raw['V'][used]
        dups += len(pts) - len(np.unique(pts, axis=0))
    cl2 = clusters(M['V'], 2.0)
    near = len(M['V']) - len(np.unique(cl2))          # distinct vertices within 2 u of another: survive the weld
    f1, f2, ln, shared = geo_edges(M, 2.0)
    ok = keep[f1] & keep[f2]
    f1, f2, ln, shared = f1[ok], f2[ok], ln[ok], shared[ok]
    dih = np.degrees(np.arccos(np.clip((nn[f1] * nn[f2]).sum(1), -1, 1)))
    flat = M['rt'] == 1
    hard = (~shared) | flat[f1] | flat[f2]                 # client shading is discontinuous across this edge
    sharp = dih >= 35
    L = ln.sum() or 1
    # lighting: corner brightness from the model_light.rs port; normal bend = how far Gouraud bends a face's shading
    lt = R2.light(dict(V=V, F=F, rt=M['rt'], alpha=M['alpha'], colors=M['colors'], tex=M['tex']))
    vn = lt['vn'].astype(float)
    vnn = vn / np.maximum(np.linalg.norm(vn, axis=1), 1e-9)[:, None]
    bend = np.zeros(len(F))
    sm = (~flat) & keep
    for k in range(3):
        bend[sm] += np.degrees(np.arccos(np.clip((vnn[F[sm, k]] * nn[sm]).sum(1), -1, 1))) / 3
    # paint coherence (Hypothesis D): faces on the same plate (dihedral < 12 deg) with different paint
    h, s, l = R2.hsl_split(M['colors'])
    tx = M['tex'] >= 0
    co = dih < 12
    pair_ok = co & ~tx[f1] & ~tx[f2]
    dl = np.abs(l[f1] - l[f2])[pair_ok]
    dcol = (M['colors'][f1] != M['colors'][f2])[pair_ok]
    w = ln[pair_ok]
    small = dcol & (dl > 0) & (dl <= 8) & (h[f1][pair_ok] == h[f2][pair_ok])
    # per-plate value variance: plates = components joined across edges with dihedral < 12 deg
    import scipy.sparse as sp
    from scipy.sparse.csgraph import connected_components
    g = sp.coo_matrix((np.ones(co.sum()), (f1[co], f2[co])), shape=(len(F), len(F)))
    ncomp, lab = connected_components(g, directed=False)
    plate_sd = []
    for c in np.unique(lab[keep]):
        sel = (lab == c) & keep & ~tx
        if sel.sum() < 3 or area[sel].sum() < 0.002 * tot:
            continue
        mu = np.average(l[sel], weights=area[sel])
        plate_sd.append((area[sel].sum(), math.sqrt(np.average((l[sel] - mu) ** 2, weights=area[sel]))))
    plate_sd = np.array(plate_sd) if plate_sd else np.zeros((0, 2))
    # lit shading noise inside plates: corner brightness spread on near-coplanar plates (Gouraud blotches)
    br = np.nan_to_num(lt['bright'])
    pb = []
    for c in np.unique(lab[keep]):
        sel = (lab == c) & keep & ~flat
        if sel.sum() < 3 or area[sel].sum() < 0.002 * tot:
            continue
        b = br[sel]; wa = np.repeat(area[sel], 3)
        mu = np.average(b.ravel(), weights=wa)
        pb.append((area[sel].sum(), math.sqrt(np.average((b.ravel() - mu) ** 2, weights=wa))))
    pb = np.array(pb) if pb else np.zeros((0, 2))
    # speckle: a face whose paint differs from EVERY near-coplanar neighbour (isolated off-colour face)
    nb = [[] for _ in range(len(F))]
    for a_, b_ in zip(f1[pair_ok], f2[pair_ok]):
        nb[a_].append(b_); nb[b_].append(a_)
    spk = np.array([len(n) >= 2 and all(M['colors'][j] != M['colors'][i] for j in n) for i, n in enumerate(nb)])
    # triangle quality: slivers (longest edge^2 / (2*area) > 8)
    e2 = np.stack([((V[F[:, k]] - V[F[:, (k + 1) % 3]]) ** 2).sum(1) for k in range(3)], 1).max(1)
    sliv = keep & (e2 / np.maximum(2 * area, 1e-9) > 8)
    # bevel strips: narrow faces (min altitude <= 3 u) with a sharp (>= 30 deg) neighbour edge -> catch a thin glint
    alt = 2 * area / np.sqrt(np.maximum(e2, 1e-9))
    sharpnb = np.zeros(len(F), bool)
    sh30 = dih >= 30
    sharpnb[f1[sh30]] = True; sharpnb[f2[sh30]] = True
    strip = keep & (alt <= 3.0) & sharpnb
    # convex vs concave sharp edges (ridge catches light; crevice holds shadow)
    cen = V[F].mean(1)
    convex = ((cen[f2] - cen[f1]) * nn[f1]).sum(1) < 0
    # field coherence (Hypothesis D): per part, the largest area share inside any 9-L window of the non-accent paint
    fld = keep & ~tx & (s <= 2)
    coh = []
    for k in np.unique(M['part']):
        sel = fld & (M['part'] == k)
        if area[sel].sum() <= 0:
            continue
        best = max(area[sel & (l >= lo) & (l <= lo + 8)].sum() for lo in range(0, 120))
        coh.append((area[sel].sum(), best / area[sel].sum()))
    coh = np.array(coh)
    # painted light: correlation of painted L with the client sun's Lambert term, inside the main field
    lam = (lt['fn'].astype(float) @ np.array([-30., -50., -30.]))     # model_light.rs: brighter when positive
    def wcorr(x, y, w):
        mx, my = np.average(x, weights=w), np.average(y, weights=w)
        return float(np.average((x - mx) * (y - my), weights=w) / math.sqrt(np.average((x - mx) ** 2, weights=w) * np.average((y - my) ** 2, weights=w) + 1e-12))
    medL = np.median(l[fld]) if fld.any() else 0
    sharp_len = ln[sharp].sum()
    lw = area[keep & ~tx]
    lv = l[keep & ~tx]
    order = np.argsort(lv)
    cum = np.cumsum(lw[order]) / max(lw.sum(), 1e-9)

    def lq(q):
        return int(lv[order][np.searchsorted(cum, q)]) if len(lv) else 0
    return dict(
        faces=int(len(F)), verts_raw=int(len(raw['V'])), verts_welded=int(len(V)),
        split_dups_raw=int(dups), split_dup_share=dups / max(len(raw['V']), 1),
        near_dups_surviving=int(near), flat_face_share=float(area[flat & keep].sum() / tot),
        textured_share=float(area[tx & keep].sum() / tot), alpha_share=float(area[(M['alpha'] > 0) & (M['alpha'] < 254)].sum() / tot),
        edges=int(len(ln)),
        dihedral_median=float(np.median(dih)) if len(dih) else 0.0,
        sharp35_len_share=float(sharp_len / L),
        dih_bins_len_share={b: float(ln[(dih >= lo) & (dih < hi)].sum() / L) for b, lo, hi in
                            [('0-10', 0, 10), ('10-20', 10, 20), ('20-35', 20, 35), ('35-45', 35, 45),
                             ('45-90', 45, 90), ('90+', 90, 181)]},
        sharp_hard_coverage=float(ln[sharp & hard].sum() / max(sharp_len, 1e-9)),
        all_hard_len_share=float(ln[hard].sum() / L),
        normal_bend_mean=float(np.average(bend[sm], weights=area[sm])) if sm.any() else 0.0,
        colours=int(len(np.unique(M['colors'][keep]))),
        L_area_p10=lq(0.10), L_area_p50=lq(0.50), L_area_p90=lq(0.90), L_area_range=lq(0.90) - lq(0.10),
        S_area_mean=float(np.average(s[keep & ~tx], weights=lw)) if lw.sum() else 0.0,
        coplanar_colour_change_len_share=float(w[dcol].sum() / max(w.sum(), 1e-9)),
        coplanar_small_step_len_share=float(w[small].sum() / max(w.sum(), 1e-9)),
        coplanar_mean_dL=float(np.average(dl, weights=w)) if len(dl) else 0.0,
        plate_L_sd=float(np.average(plate_sd[:, 1], weights=plate_sd[:, 0])) if len(plate_sd) else 0.0,
        plates=int(len(plate_sd)),
        plate_bright_sd=float(np.average(pb[:, 1], weights=pb[:, 0])) if len(pb) else 0.0,
        speckle_area_share=float(area[spk & keep].sum() / tot),
        sliver_area_share=float(area[sliv].sum() / tot),
        mean_face_area=float(area[keep].mean()),
        bevel_strip_area_share=float(area[strip].sum() / tot),
        bevel_strips_per_1000_faces=float(1000 * strip.sum() / max(keep.sum(), 1)),
        convex_sharp_len_share=float(ln[sharp & convex].sum() / L),
        concave_sharp_len_share=float(ln[sharp & ~convex].sum() / L),
        field_coherence=float(np.average(coh[:, 1], weights=coh[:, 0])) if len(coh) else 0.0,
        dark_dead_share=float(area[keep & ~tx & (l <= 12)].sum() / tot),
        rim_bright_share=float(area[keep & ~tx & (l >= medL + 20)].sum() / tot),
        paint_light_corr=wcorr(l[fld].astype(float), lam[fld], area[fld]) if fld.sum() > 3 else 0.0,
    )


def jdump(obj, path):
    def cv(o):
        if isinstance(o, (np.integer,)): return int(o)
        if isinstance(o, (np.floating,)): return float(o)
        if isinstance(o, np.ndarray): return o.tolist()
        raise TypeError(type(o))
    Path(path).write_text(json.dumps(obj, indent=1, default=cv))
