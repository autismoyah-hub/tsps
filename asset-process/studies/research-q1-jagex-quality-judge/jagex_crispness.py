"""jagex_crispness.py: surface-crispness, paint and geometry forensics for one OSRS model or NPC (Track Q1, A-035). UNTESTED.

usage (<PYTHON> -I -B):
  jagex_crispness.py ENTRY [--json] [--out FILE.json] [--scale 128,128] [--ambient 0] [--contrast 0] [--no-render]
  ENTRY = model.bin | def.json (models / scale / ambient / contrast as the build folders write them) | npc:ID | an NPC .def
          (key=value lines with models=PATH) | a Q1 panel key (kragox, valk_n7, ...)

What it measures (all on the drawn opaque skin of the REST mesh, lit exactly as the client lights it; cleanlib.py of
research-clean is the loader and light, read only). Vertices are welded by position first, so a colour boundary is seen
whether or not the author split vertices there.

  PAINT / SEAM AXIS (A2)
    seam                  an edge whose two faces' paint differs by CIE76 dE > 12 (unlit colour through the game's table)
    seam_zigzag           share of interior seam-chain vertices that turn > 30 deg with the OPPOSITE sense (about the surface
                          normal) to the previous vertex: the sawtooth signature of a colour boundary that follows triangle
                          edges instead of an edge loop
    seam_turn_mean        mean absolute turning angle (deg) at interior seam vertices
    seam_inflation        seam length / length after 3 passes of [1 2 1] smoothing (endpoints fixed) - 1
    seam_tortuosity4      mean over 4-edge windows of path / chord - 1
    seam_density          seam length / sqrt(skin area)
    speckle_share         skin area in single-face colour islands (a face whose every neighbour is a seam)
    speckle_per_kface     such islands per 1,000 skin faces
    island3_share         skin area in colour islands of at most 3 faces
  SHADING / NORMAL COHERENCE (A2)
    crumple_share         skin area of faces with BOTH a convex and a concave in-material neighbour fold of > 8 deg
                          (crumpled foil: plates that should be one plane or one smooth curve)
    in_mat_dih_std        length-weighted std of the signed dihedral over in-material edges (deg)
    shading_noise         mean |lit lightness of a face - mean of its in-material neighbours| (client light, 0..127 scale)
  GEOMETRY AXIS (A1)
    normal_entropy        area-weighted entropy (bits) of face normals over 192 equal-area directions: sculpted > blocky
    flat_share            in-material edge length with |dihedral| < 3 deg (big planar slabs)
    big_face_share        skin area in faces larger than (4% of the height)^2
    faces                 skin faces
  PALETTE / TONE (A3)
    colours, colour_entropy (bits, area-weighted), hue_families (with >= 2% area), sat_mean (0..7), garish_share (S >= 5,
    paint L 40..100), offhue_share (saturated area outside the two largest hue families), dead_black (lit L <= 12),
    midtone (lit L 25..80), levels_per_material (paint L levels per hue family x saturation group, >= 0.5% area each,
    area-weighted), bucket_dominance (area share of each material's single most common colour, area-weighted),
    lit_range_in_material (lit L p90 - p10 within a material, area-weighted)
  RENDER (proxy: cleanlib's own z-buffer view, client light, 550 px front 3/4; the panel also measures the native arena frames)
    r_edge_density, r_fragment_len, r_short_frag_share, r_lap_noise, r_sil_solidity, r_sil_complexity
  EXISTING GATES (for honest comparison): cleancheck lines passed (of 7, vs research-clean's 24-creature bands), splotch,
    sliver_share (edge / height > 6, the HEAVY-RESEARCH-SYNTHESIS definition), faces.
Nothing here accepts an asset. It is a filter to stop weak work before an owner sitting; the owner's eye is the standard.
"""
import sys, json, math, pathlib, collections, hashlib, tempfile
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
B = HERE.parent
sys.dont_write_bytecode = True
sys.path[:0] = [str(B / 'research-clean')]
import cleanlib as cl          # noqa: E402  read only
import cmesh                   # noqa: E402
cmesh.DATA = HERE / 'data' / 'cmesh'          # merged meshes are cached HERE, never in research-clean
import cleancheck as cc        # noqa: E402  read only (its bands.json is read, never written)

DE_SEAM = 12.0


# ------------------------------------------------------------------------------------------------ colour
def _lab(rgb):
    c = np.asarray(rgb, float) / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = c @ M.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[:, 1] - 16, 500 * (f[:, 0] - f[:, 1]), 200 * (f[:, 1] - f[:, 2])], 1)


def paint_lab(C):
    return _lab(cl.TABLE[np.asarray(C, int) & 0xFFFF])


# ------------------------------------------------------------------------------------------------ entry
def norm(entry, scale=None, ambient=0, contrast=0):
    e = str(entry)
    try:
        sys.path.insert(0, str(HERE)); import q1lib as Q
        if e in Q.SUBJ: return Q.mesh_def(e)
    except Exception:
        pass
    p = pathlib.Path(e)
    if e.startswith('npc:') or e.isdigit(): return 'npc:' + e.split(':')[-1]
    if p.suffix.lower() == '.json': return 'def:' + str(p.resolve())
    d = HERE / 'work' / 'cli-defs'; d.mkdir(parents=True, exist_ok=True)
    if p.suffix.lower() == '.def':
        kv = dict(l.split('=', 1) for l in p.read_text().splitlines() if '=' in l)
        models = [m for m in kv['models'].replace('|', ',').split(',') if m]
        sc = [int(x) for x in kv.get('scale', '128,128').split(',')]
        j = dict(name=kv.get('name', p.stem), models=models, scale=sc, ambient=int(kv.get('ambient', 0)), contrast=int(kv.get('contrast', 0)))
    else:
        j = dict(name=p.stem, models=[str(p.resolve())], scale=scale or [128, 128], ambient=ambient, contrast=contrast)
    out = d / (p.stem + '-' + hashlib.md5(json.dumps(j, sort_keys=True).encode()).hexdigest()[:6] + '.json')
    out.write_text(json.dumps(j))
    return 'def:' + str(out)


# ------------------------------------------------------------------------------------------------ topology (welded)
def welded(c):
    keep = np.nonzero(c['drawn'] & (c['A'] == 0))[0]
    V = np.rint(c['V']).astype(np.int64)
    uq, inv = np.unique(V, axis=0, return_inverse=True)
    inv = inv.reshape(-1)
    F = inv[c['F'][keep]]
    ok = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])
    keep, F = keep[ok], F[ok]
    P = uq.astype(float)
    a, b, d = P[F[:, 0]], P[F[:, 1]], P[F[:, 2]]
    n = np.cross(b - a, d - a); ar = np.linalg.norm(n, axis=1) / 2
    unit = n / np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None] * c['sign']
    cen = (a + b + d) / 3
    E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); E.sort(1)
    fid = np.tile(np.arange(len(F)), 3)
    o = np.lexsort((E[:, 1], E[:, 0])); E, fid = E[o], fid[o]
    same = (E[1:] == E[:-1]).all(1)
    # manifold pairs only: an edge appearing exactly twice
    start = np.concatenate([[True], ~same]); grp = np.cumsum(start) - 1
    cnt = np.bincount(grp)
    first = np.nonzero(start)[0]
    two = cnt == 2
    i0 = first[two]
    ea, eb, ev = fid[i0], fid[i0 + 1], E[i0]
    L = np.linalg.norm(P[ev[:, 0]] - P[ev[:, 1]], axis=1)
    ang = np.degrees(np.arccos(np.clip((unit[ea] * unit[eb]).sum(1), -1, 1)))
    convex = ((cen[eb] - cen[ea]) * unit[ea]).sum(1) < 0
    dih = np.where(convex, ang, -ang)
    return dict(inv=inv, keep=keep, F=F, P=P, area=ar, unit=unit, cen=cen, ea=ea, eb=eb, ev=ev, elen=L, dih=dih,
                C=c['C'][keep], LC=c['LC'][keep].astype(float), hgt=float(np.ptp(P[np.unique(F)][:, 1])))


# ------------------------------------------------------------------------------------------------ seams
def seam_chains(ev, nverts):
    """split the seam edge set into chains through vertices of seam-degree 2"""
    adj = collections.defaultdict(list)
    for k, (a, b) in enumerate(ev):
        adj[int(a)].append((int(b), k)); adj[int(b)].append((int(a), k))
    used = np.zeros(len(ev), bool); chains = []
    def walk(v, k):
        path = [v]; edges = []
        while True:
            used[k] = True; a, b = ev[k]; w = int(b) if int(a) == v else int(a)
            path.append(w); edges.append(k)
            if len(adj[w]) != 2: break
            nxt = [kk for (_, kk) in adj[w] if not used[kk]]
            if not nxt: break
            v, k = w, nxt[0]
        return path
    for v, lst in adj.items():
        if len(lst) != 2:
            for _, k in lst:
                if not used[k]: chains.append((walk(v, k), False))
    for k in range(len(ev)):                      # closed loops
        if not used[k]:
            p = walk(int(ev[k][0]), k); chains.append((p, True))
    return chains


def seam_metrics(g, vnormal):
    P = g['P']; lab = paint_lab(g['C'])
    dE = np.linalg.norm(lab[g['ea']] - lab[g['eb']], axis=1)
    seam = dE > DE_SEAM
    ev = g['ev'][seam]
    chains = seam_chains(ev, len(P))
    turns, zig, zig_n, infl_num, infl_den, tort = [], 0, 0, 0.0, 0.0, []
    seg_turn = []
    for path, closed in chains:
        X = P[path]
        if len(X) < 3: continue
        d = np.diff(X, axis=0); ln = np.linalg.norm(d, axis=1); ok = ln > 1e-9
        if ok.sum() < 2: continue
        u = d / np.maximum(ln, 1e-9)[:, None]
        cosv = np.clip((u[:-1] * u[1:]).sum(1), -1, 1); t = np.degrees(np.arccos(cosv))
        cr = np.cross(u[:-1], u[1:]); sgn = np.sign((cr * vnormal[path[1:-1]]).sum(1))
        turns.extend(t.tolist())
        big = t > 30
        for i in range(1, len(t)):
            zig_n += 1
            if big[i] and big[i - 1] and sgn[i] != 0 and sgn[i] == -sgn[i - 1]: zig += 1
        seg_turn.append((path, t))
        # inflation vs a smoothed curve
        Y = X.copy()
        for _ in range(3):
            Y[1:-1] = 0.25 * Y[:-2] + 0.5 * Y[1:-1] + 0.25 * Y[2:]
        infl_num += ln.sum(); infl_den += np.linalg.norm(np.diff(Y, axis=0), axis=1).sum()
        if len(X) >= 5:
            for i in range(len(X) - 4):
                ch = np.linalg.norm(X[i + 4] - X[i]); pl = ln[i:i + 4].sum()
                if ch > 1e-9: tort.append(pl / ch - 1)
    # colour islands (components over non-seam edges)
    nf = len(g['F']); parent = np.arange(nf)
    def find(x):
        r = x
        while parent[r] != r: r = parent[r]
        while parent[x] != r: parent[x], x = r, parent[x]
        return r
    for a, b in zip(g['ea'][~seam], g['eb'][~seam]):
        ra, rb = find(a), find(b)
        if ra != rb: parent[ra] = rb
    roots = np.array([find(i) for i in range(nf)])
    _, inv, size = np.unique(roots, return_inverse=True, return_counts=True)
    fsize = size[inv]
    tot = g['area'].sum()
    # a single-face island only counts when the face has 3 manifold neighbours (not an open border face)
    nb = np.bincount(np.concatenate([g['ea'], g['eb']]), minlength=nf)
    one = (fsize == 1) & (nb >= 3)
    # accent fragmentation: separate regions of bright saturated accent paint (S >= 4, paint L >= 50), and their outline spikes
    C = np.asarray(g['C'], int) & 0xFFFF
    acc = (((C >> 7) & 7) >= 4) & ((C & 127) >= 50)
    acc_roots = np.unique(roots[acc]) if acc.any() else np.array([], int)
    acc_area = np.array([g['area'][roots == r].sum() for r in acc_roots]) / tot if len(acc_roots) else np.zeros(0)
    tt = np.concatenate([t for _, t in seg_turn]) if seg_turn else np.zeros(0)
    return dict(
        seam_spike_share=float((tt > 110).mean()) if len(tt) else 0.0,
        accent_share=float(acc_area.sum()), accent_regions_per_kface=float(len(acc_roots) * 1000 / nf),
        accent_tiny_region_share=float(acc_area[acc_area < 0.002].sum() / max(acc_area.sum(), 1e-9)) if len(acc_area) else 0.0,
        regions_per_kface=float(len(size) * 1000 / nf),
        seam_zigzag=zig / max(zig_n, 1), seam_turn_mean=float(np.mean(turns)) if turns else 0.0,
        seam_inflation=float(infl_num / max(infl_den, 1e-9) - 1), seam_tortuosity4=float(np.mean(tort)) if tort else 0.0,
        seam_density=float(g['elen'][seam].sum() / math.sqrt(max(tot, 1e-9))),
        speckle_share=float(g['area'][one].sum() / tot), speckle_per_kface=float(one.sum() * 1000 / nf),
        island3_share=float(g['area'][(fsize <= 3) & (nb >= 2)].sum() / tot),
    ), dict(seam=seam, chains=seg_turn, speckle=one, dE=dE)


# ------------------------------------------------------------------------------------------------ shading / geometry
def _fib_dirs(n=192):
    i = np.arange(n) + 0.5; phi = np.arccos(1 - 2 * i / n); th = math.pi * (1 + 5 ** 0.5) * i
    return np.stack([np.cos(th) * np.sin(phi), np.sin(th) * np.sin(phi), np.cos(phi)], 1)


DIRS = _fib_dirs()


def shape_metrics(g, seam):
    inm = ~seam
    L, dih = g['elen'], g['dih']
    w = L[inm]; dd = dih[inm]
    nf = len(g['F'])
    conv = np.zeros(nf, bool); conc = np.zeros(nf, bool)
    m8 = inm & (np.abs(dih) > 8)
    for side in ('ea', 'eb'):
        f = g[side][m8 & (dih > 0)]; conv[f] = True
        f = g[side][m8 & (dih < 0)]; conc[f] = True
    crumple = conv & conc
    tot = g['area'].sum()
    lit = g['LC'].mean(1)
    acc = np.zeros(nf); cnt = np.zeros(nf)
    ea, eb = g['ea'][inm], g['eb'][inm]
    np.add.at(acc, ea, lit[eb]); np.add.at(cnt, ea, 1); np.add.at(acc, eb, lit[ea]); np.add.at(cnt, eb, 1)
    has = cnt > 0
    noise = np.abs(lit[has] - acc[has] / cnt[has])
    mu = np.average(dd, weights=w) if len(w) else 0
    bins = np.argmax(g['unit'] @ DIRS.T, 1)
    hist = np.bincount(bins, weights=g['area'], minlength=len(DIRS)); p = hist / hist.sum(); p = p[p > 0]
    big = g['area'] > (0.04 * g['hgt']) ** 2 / 2 * 2
    return dict(
        crumple_share=float(g['area'][crumple].sum() / tot),
        in_mat_dih_std=float(math.sqrt(np.average((dd - mu) ** 2, weights=w))) if len(w) else 0.0,
        shading_noise=float(np.average(noise, weights=g['area'][has])) if has.any() else 0.0,
        normal_entropy=float(-(p * np.log2(p)).sum()),
        flat_share=float(w[np.abs(dd) < 3].sum() / max(w.sum(), 1e-9)),
        big_face_share=float(g['area'][big].sum() / tot),
        faces=int(nf),
    ), dict(crumple=crumple)


def palette_metrics(g):
    C = np.asarray(g['C'], int) & 0xFFFF; a = g['area']; tot = a.sum()
    H, S, Lp = (C >> 10) & 63, (C >> 7) & 7, C & 127
    lit = g['LC'].mean(1)
    uc, inv = np.unique(C, return_inverse=True); ca = np.bincount(inv, weights=a) / tot
    fam_map = cmesh.hue_clusters(uc.tolist())
    def fam(c):
        h, s, l = (c >> 10) & 63, (c >> 7) & 7, c & 127
        if l <= 6: return 'k'
        if l >= 122: return 'w'
        if s == 0: return 'g'
        return int(fam_map.get(h, h))
    fams = np.array([str(fam(int(c))) for c in uc])
    fa = collections.Counter()
    for f, x in zip(fams, ca): fa[f] += x
    hue_fams = [f for f, x in fa.items() if x >= 0.02 and f not in ('k', 'w', 'g')]
    top2 = [f for f, _ in sorted(((f, x) for f, x in fa.items() if f not in ('k', 'w', 'g')), key=lambda t: -t[1])[:2]]
    sat = (S >= 4)
    fam_face = fams[inv]
    off = sat & ~np.isin(fam_face, top2)
    # materials: hue family x saturation
    mat = np.array([f'{f}|{s}' for f, s in zip(fam_face, S)])
    levels, dom, rng, wts = [], [], [], []
    for m in np.unique(mat):
        sel = mat == m; am = a[sel].sum()
        if am / tot < 0.01: continue
        lv = collections.Counter()
        for l, x in zip(Lp[sel], a[sel]): lv[int(l)] += x
        levels.append(sum(1 for x in lv.values() if x / tot >= 0.005)); dom.append(max(lv.values()) / am)
        q = lit[sel]; o = np.argsort(q); cw = np.cumsum(a[sel][o]) / am
        rng.append(q[o][min(np.searchsorted(cw, 0.9), len(q) - 1)] - q[o][min(np.searchsorted(cw, 0.1), len(q) - 1)])
        wts.append(am)
    wts = np.array(wts) if wts else np.array([1.0])
    pr = ca[ca > 0]
    return dict(
        colours=int(len(uc)), colour_entropy=float(-(pr * np.log2(pr)).sum()), hue_families=int(len(hue_fams)),
        sat_mean=float(np.average(S, weights=a)), garish_share=float(a[(S >= 5) & (Lp >= 40)].sum() / tot),
        offhue_share=float(a[off].sum() / tot), dead_black=float(a[lit <= 12].sum() / tot),
        midtone=float(a[(lit >= 25) & (lit <= 80)].sum() / tot),
        levels_per_material=float(np.average(levels, weights=wts)) if levels else 0.0,
        bucket_dominance=float(np.average(dom, weights=wts)) if dom else 1.0,
        lit_range_in_material=float(np.average(rng, weights=wts)) if rng else 0.0,
    )


# ------------------------------------------------------------------------------------------------ render metrics
def image_metrics(img, mask, prefix='r_'):
    """crispness of a rendered picture: img HxWx3 uint8, mask HxW bool (drawn pixels)"""
    import cv2
    m = mask.astype(np.uint8)
    inner = cv2.erode(m, np.ones((5, 5), np.uint8)).astype(bool)
    grey = (np.asarray(img, float) @ np.array([0.299, 0.587, 0.114])).astype(np.float32)
    lap = np.abs(cv2.Laplacian(grey, cv2.CV_32F, ksize=3))
    ed = cv2.Canny(grey.astype(np.uint8), 24, 60).astype(bool) & inner
    n, lab, st, _ = cv2.connectedComponentsWithStats(ed.astype(np.uint8), connectivity=8)
    sizes = st[1:, cv2.CC_STAT_AREA] if n > 1 else np.array([0])
    cnts, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    big = max(cnts, key=cv2.contourArea) if cnts else None
    area = float(m.sum()); sol = comp = 0.0
    if big is not None and area > 0:
        hull = cv2.convexHull(big); sol = area / max(cv2.contourArea(hull), 1)
        per = sum(cv2.arcLength(c, True) for c in cnts); comp = per ** 2 / (4 * math.pi * area)
    lab = cv2.cvtColor(np.ascontiguousarray(np.asarray(img, np.uint8)), cv2.COLOR_RGB2LAB).astype(np.float32)
    chroma_g = np.hypot(cv2.Sobel(lab[..., 1], cv2.CV_32F, 1, 0) + 0, cv2.Sobel(lab[..., 1], cv2.CV_32F, 0, 1)) +         np.hypot(cv2.Sobel(lab[..., 2], cv2.CV_32F, 1, 0), cv2.Sobel(lab[..., 2], cv2.CV_32F, 0, 1))
    ce = (chroma_g > 60) & inner
    k = cv2.morphologyEx(ce.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    cc_, _ = cv2.findContours(k, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
    per = sum(cv2.arcLength(c, False) for c in cc_ if len(c) > 10)
    poly = sum(len(cv2.approxPolyDP(c, 1.5, False)) for c in cc_ if len(c) > 10)
    out_extra = {prefix + 'chroma_edge_density': float(ce.sum() / max(inner.sum(), 1)),
                 prefix + 'chroma_corner_rate': float(poly / max(per, 1) * 100)}
    return {**out_extra, prefix + 'edge_density': float(ed.sum() / max(inner.sum(), 1)),
            prefix + 'fragment_len': float(sizes.mean()) if len(sizes) else 0.0,
            prefix + 'short_frag_share': float((sizes < 8).sum() / max(len(sizes), 1)),
            prefix + 'lap_noise': float(lap[inner].mean()) if inner.any() else 0.0,
            prefix + 'sil_solidity': float(sol), prefix + 'sil_complexity': float(comp)}


def proxy_render(c, size=550):
    img, ids = cl.view(c, yaw=-40.0, pitch=22.0, size=size, bg=(0, 0, 0))
    return img, ids >= 0


# ------------------------------------------------------------------------------------------------ gates
def _sliver(c):
    V, F = c['V'], c['F'][c['drawn']]
    a, b, d = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    Ls = np.stack([np.linalg.norm(a - b, axis=1), np.linalg.norm(b - d, axis=1), np.linalg.norm(d - a, axis=1)], 1)
    ar = np.linalg.norm(np.cross(b - a, d - a), axis=1) / 2
    h = 2 * ar / np.maximum(Ls.max(1), 1e-9)
    return float(((Ls.max(1) / np.maximum(h, 1e-9)) > 6).mean())


def gate_metrics(c):
    try:
        m, _ = cc.measure(c)
    except Exception as e:            # cleancheck's feature finder fails on some meshes (logged, never silently passed)
        return dict(cleancheck_pass=float('nan'), splotch=float('nan'), sliver_share=_sliver(c), cc_firm_share=float('nan'),
                    cc_hard_over_firm=float('nan'), gate_faces=int(c['drawn'].sum()), cleancheck_error=repr(e)[:200])
    rows = cc.bands(); passed = 0
    for key, text, side, fmt in cc.LINES:
        lo, med, hi, n = cc.band_of(rows, key)
        passed += int(m[key] <= hi + 1e-12 if side == 'max' else m[key] >= lo - 1e-12)
    return dict(cleancheck_pass=passed, splotch=float(m['splotch']), sliver_share=_sliver(c),
                cc_firm_share=float(m['firm_share']), cc_hard_over_firm=float(m['hard_over_firm']), gate_faces=int(m['faces']))


# ------------------------------------------------------------------------------------------------ main
def analyse(entry, render=True, gates=True, keep=False):
    c = cl.load(entry)
    g = welded(c)
    vn = np.zeros((len(g['P']), 3))
    for k in range(3): np.add.at(vn, g['F'][:, k], g['unit'] * g['area'][:, None])
    vn /= np.maximum(np.linalg.norm(vn, axis=1), 1e-9)[:, None]
    out = dict(entry=entry, name=c['name'], height=g['hgt'])
    sm, sx = seam_metrics(g, vn); out.update(sm)
    sh, hx = shape_metrics(g, sx['seam']); out.update(sh)
    out.update(palette_metrics(g))
    if gates: out.update(gate_metrics(c))
    if render:
        img, mask = proxy_render(c); out.update(image_metrics(img, mask, 'p_'))
    if keep:
        return out, dict(c=c, g=g, vn=vn, **sx, **hx)
    return out


def main():
    a = sys.argv[1:]
    if not a or a[0] in ('-h', '--help'): print(__doc__); return
    opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    sc = [int(x) for x in opt('--scale', '128,128').split(',')]
    e = norm(a[0], sc, int(opt('--ambient', 0)), int(opt('--contrast', 0)))
    r = analyse(e, render='--no-render' not in a)
    if opt('--out'): pathlib.Path(opt('--out')).write_text(json.dumps(r, indent=1))
    if '--json' in a: print(json.dumps(r, indent=1)); return
    for k, v in r.items(): print(f'{k:24s} {v:.4f}' if isinstance(v, float) else f'{k:24s} {v}')
    print('\nUNTESTED filter. The owner\'s judgment of the render is the only acceptance.')


if __name__ == '__main__':
    main()
