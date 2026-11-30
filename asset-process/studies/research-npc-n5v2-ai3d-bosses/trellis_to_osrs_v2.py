"""trellis_to_osrs_v2.py: N7 zero-fusion TRELLIS.2 master (.glb) -> OSRS revision-239 native boss model.  UNTESTED.

Research track N5-v2.  Every rule here is UNTESTED until the owner judges a render built with it; a clean audit means
"ready to be shown", never "accepted" (AGENTS.md rule 1).

usage (venv Python 3.13, <PYTHON> venv; Blender 5.2.2 LTS):
  python -I -B trellis_to_osrs_v2.py stage BOSS            Blender: import + weld + height-match      (work/BOSS/high.npz)
  python -I -B trellis_to_osrs_v2.py prepare BOSS          hidden-shell removal, repair, regions, features, roles
  python -I -B trellis_to_osrs_v2.py build BOSS [k=v ..]   two-region seam-locked QEM, flips, snap, N4 paint, encode, audit
  python -I -B trellis_to_osrs_v2.py rig BOSS              N7 rigging-clearance measurements (data/rig-BOSS.json)

What changed from N5 (trellis_to_osrs.py, M4):
 1. HEAD_REGION / BODY_REGION partition along a neck plane (roles_v2.head_mask).  One QEM pass with a FIXED triangle
    budget per region (head 850-1,050, body ~2,850-3,050).  The region seam is a locked feature curve (its vertices only
    slide along it), so the two regions are never cut apart and need no stitching: one welded skin, 0 open, 0 non-manifold.
 2. Shells fully enclosed by the skin (TRELLIS's hidden inner copies of claws / eyes / teeth) are deleted before repair;
    every remaining shell is kept and must be the one skin (cleancheck small_lumps / features_as_lumps = 0).
 3. Roles from anatomy + concept palette (roles_v2), not from the TRELLIS albedo alone.  Paint value comes from per-part
    steps (plates, bevels, belly segments, albedo tone) with a weak +-2 top-light, not +-5 on flat mud.
 4. A same-role, near-coplanar Delaunay edge-flip pass after QEM to cut sliver triangles without moving a vertex.
Coordinates: Blender axes in game units (x across, y depth, front at -y, z up, ground 0); encoded Mesh.vert(x, z, y)
with reversed winding (the convention of the pure-Blender exporters and N5)."""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import sys, json, time, subprocess, importlib.util, platform, math
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.dont_write_bytecode = True
import n5lib as N, qem, repair as RP, meshstat as MS, roles_v2 as RO, features_v2 as FE   # noqa: E402
from scipy.spatial import cKDTree   # noqa: E402

TF = HERE.parents[1]
BLENDER = _AP.fix(r'<BLENDER>')
OUT = HERE / 'out'; OUT.mkdir(exist_ok=True)
RAW = TF / 'studies/research-ai3d-hybrid-ab/raw-n7'
BOSSES = {
    'ignithrax': dict(glb='ignithrax-openjaw-trellis2.glb', height=641, size=4, family='dragon', name='Ignithrax-AI-v2',
                      wingvox=(4.0, 1.6, 160000)),      # wing-only solidify 4 u + voxel 1.6 u + pre-collapse to 160k
    'charybdon': dict(glb='charybdon-clearlimb-trellis2.glb', height=435, size=5, family='monster', name='Charybdon-AI-v2'),
}
DEFAULTS = dict(head=950, body=2950, boundary_w=20.0, sharp_deg=35.0, sharp_w=4.0, beta=0.004, qmin=0.05, qpen=0.6,
                levels=1, toplight=0, smooth_iters=4, island=1.5, small_frac=0.06, flips=1)


def blender(script, *args):
    r = subprocess.run([BLENDER, '-b', '--factory-startup', '--python-exit-code', '1', '-P', str(HERE / script), '--',
                        *map(str, args)], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stdout[-3000:] + r.stderr[-3000:])
    return r.stdout


def stage(boss):
    cfg = BOSSES[boss]
    return blender('bl_stage_v2.py', boss, (RAW / cfg['glb']).as_posix(), cfg['height'], 0)


# ------------------------------------------------------------------ prepare
def enclosed_shells(V, F):
    """shells (other than the biggest) whose every vertex lies under the main skin (nearest-face normal test)."""
    from clean_vox import shells
    lab = shells(F, len(V)); ids, cnt = np.unique(lab, return_counts=True); main = ids[cnt.argmax()]
    pts, fid = N.surface_points(V, F[lab == main]); tree = cKDTree(pts)
    c, n, _ = N.face_geom(V, F[lab == main])
    drop = np.zeros(len(F), bool); info = []
    for s in ids:
        if s == main: continue
        m = lab == s; P = V[np.unique(F[m])]; dd, j = tree.query(P); f = fid[j]
        inside = (((P - c[f]) * n[f]).sum(1) < 0).mean()
        info.append(dict(faces=int(m.sum()), centre=P.mean(0).round().tolist(), gap_min=float(dd.min()), inside_share=float(inside)))
        if inside == 1.0:
            drop |= m
    return drop, info


def smooth_roles(V, F, lab, region, nl, iters, min_area_region, keep_small, small_frac):
    """N5 majority smoothing, then island dissolve with a per-REGION minimum island area (the head's triangles are smaller,
    so its islands may be smaller) and a small_frac allowance for roles that are small on purpose."""
    fa, fb, _, _ = N.face_adjacency(F)
    _, _, ar = N.face_geom(V, F); lab = lab.copy()
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    for _ in range(iters):
        votes = np.zeros((len(F), nl)); np.add.at(votes, (np.arange(len(F)), lab), ar * 1.5)
        ok = region[fa] == region[fb]
        np.add.at(votes, (fa[ok], lab[fb[ok]]), ar[fb[ok]]); np.add.at(votes, (fb[ok], lab[fa[ok]]), ar[fa[ok]])
        lab = votes.argmax(1)
    for _ in range(8):
        same = (lab[fa] == lab[fb]) & (region[fa] == region[fb])
        g = coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(len(F), len(F)))
        nc, comp = connected_components(g, directed=False)
        carea = np.bincount(comp, ar, minlength=nc)
        lim = min_area_region[region] * np.where(np.isin(lab, keep_small), small_frac, 1.0)
        small = carea[comp] < lim
        if not small.any(): break
        votes = np.zeros((nc, nl)); d = (lab[fa] != lab[fb]) & (region[fa] == region[fb])
        np.add.at(votes, (comp[fa[d]], lab[fb[d]]), 1); np.add.at(votes, (comp[fb[d]], lab[fa[d]]), 1)
        new = votes.argmax(1); ok = small & (votes[comp].sum(1) > 0)
        lab[ok] = new[comp[ok]]
    return lab


def clean_region(F, c, head):
    """head region = the connected head component containing the frontmost head face; enclosed body islands join it."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    fa, fb, _, _ = N.face_adjacency(F)
    for want in (True, False):
        m = head if want else ~head
        k = m[fa] & m[fb]
        g = coo_matrix((np.ones(k.sum()), (fa[k], fb[k])), shape=(len(F), len(F)))
        nc, comp = connected_components(g, directed=False)
        sizes = np.bincount(comp[m], minlength=nc)
        keep = comp == np.argmax(sizes) if want else comp == np.argmax(sizes)
        head = np.where(m & ~keep, not want, head)
    return head


def prepare(boss, dump=True):
    W = N.WORK / boss; t0 = time.time(); log = {}
    h = np.load(W / 'high.npz'); A, Mx = N.load_tex(boss)
    rgb, orm = N.sample_faces(h['UV'], A, Mx)
    log['master'] = N.topo(h['V'], h['F']); log['master_genus'] = MS.genus(h['V'], h['F'])
    drop, info = enclosed_shells(h['V'], h['F'])
    log['enclosed_shells_removed'] = int(sum(i['inside_share'] == 1.0 for i in info)); log['small_shells'] = info
    F0 = h['F'][~drop]; rgb0 = rgb[~drop]
    V, F, src, rlog = RP.repair(h['V'], F0, min_faces=60)
    log['repair'] = rlog
    alb = np.zeros((len(F), 3)); ok = src >= 0; alb[ok] = rgb0[src[ok]]
    if (~ok).any():
        (fill,), _, _ = N.transfer(V, F[ok], V, F[~ok], alb[ok]); alb[~ok] = fill
    wv = BOSSES[boss].get('wingvox')
    if wv:
        # thin interpenetrating wing sheets carry ~100+ handles each wrist: thicken the wings only, voxel-fuse, pre-collapse
        c0, _, _ = N.face_geom(V, F)
        hv = RO.head_mask(boss, V[:, 0], V[:, 1], V[:, 2])
        wt = np.clip((np.abs(V[:, 0]) - 95) / 25, 0, 1) * np.clip((V[:, 2] - 220) / 20, 0, 1) * (~hv)
        np.savez(W / 'wv-in.npz', V=V, F=F, W=wt)
        out = blender('bl_wingvox_v2.py', W / 'wv-in.npz', W / 'wv-out.npz', *wv)
        log['wingvox'] = json.loads(out.split('WINGVOX', 1)[1].strip().splitlines()[0])
        d = np.load(W / 'wv-out.npz')
        V2, F2, src2, rl2 = RP.repair(d['V'], d['F'], min_faces=60); log['wingvox_repair'] = rl2
        (alb,), _, _ = N.transfer(V, F, V2, F2, alb)
        log['pre_wingvox_genus'] = MS.genus(V, F); V, F = V2, F2
    c, n, ar = N.face_geom(V, F)
    head = clean_region(F, c, RO.head_mask(boss, c[:, 0], c[:, 1], c[:, 2]))
    region = head.astype(int)                       # 1 = HEAD_REGION, 0 = BODY_REGION
    feat = FE.compute(boss, V, F, alb, head)
    lab0 = RO.assign(boss, feat)
    roles = RO.ROLES[boss]; nl = len(roles)
    tri_area = np.array([ar[~head].sum() / DEFAULTS['body'], ar[head].sum() / DEFAULTS['head']]) * DEFAULTS['island']
    keep = [roles.index(r) for r in RO.SMALL[boss]]
    lab = smooth_roles(V, F, lab0, region, nl, DEFAULTS['smooth_iters'], tri_area, keep, DEFAULTS['small_frac'])
    # neck seam: count its loops
    fa, fb, va, vb = N.face_adjacency(F); seam = region[fa] != region[fb]
    log['neck_seam_edges'] = int(seam.sum())
    log['head_area_share'] = float(ar[head].sum() / ar.sum()); log['head_faces_master'] = int(head.sum())
    log['role_area_raw'] = {r: float(ar[lab0 == i].sum() / ar.sum()) for i, r in enumerate(roles)}
    log['role_area'] = {r: float(ar[lab == i].sum() / ar.sum()) for i, r in enumerate(roles)}
    log['repaired'] = N.topo(V, F); log['repaired_genus'] = MS.genus(V, F); log['seconds'] = time.time() - t0
    tone = feat['L'].copy()
    extra = {k: feat[k] for k in ('plate_phase', 'belly_dist', 'concave') if k in feat}
    if dump:
        np.savez(W / 'prep.npz', V=V, F=F, alb=alb, lab0=lab0, lab=lab, region=region, tone=tone, **extra)
        (W / 'prep.json').write_text(json.dumps(log, indent=1, default=float))
        role_preview(boss, V, F, lab, region)
    return log


ROLE_RGB = lambda boss: N.osrs_to_rgb([int(N.pack(*RO.SWATCH[boss][r][:2], (RO.SWATCH[boss][r][2] + RO.SWATCH[boss][r][3]) // 2)) for r in RO.ROLES[boss]])


def role_preview(boss, V, F, lab, region, name='roles-preview.png'):
    from PIL import Image, ImageDraw
    rgb = ROLE_RGB(boss)[lab]
    rgb = np.clip(rgb * 1.6, 0, 1)
    views = [(-35, 15, None), (35, 15, None), (180, 20, None), (90, 5, None), (-20, 5, 'head')]
    tiles = []
    c, _, _ = N.face_geom(V, F)
    for yaw, pitch, crop in views:
        if crop == 'head':
            k = region == 1
            tiles.append(N.raster(V, F[k], rgb[k], yaw, pitch, 560))
        else:
            tiles.append(N.raster(V, F, rgb, yaw, pitch, 560))
    seam = rgb.copy(); seam[region == 1] = seam[region == 1] * 0.5 + np.array([.5, 0, 0])
    tiles.append(N.raster(V, F, seam, -60, 10, 560))
    img = Image.new('RGB', (3 * 560, 2 * 560 + 30), (30, 30, 30)); d = ImageDraw.Draw(img)
    for i, t in enumerate(tiles): img.paste(t, ((i % 3) * 560, 30 + (i // 3) * 560))
    d.text((6, 6), f'{boss} roles: ' + '  '.join(RO.ROLES[boss]) + '   (last tile: HEAD_REGION tinted red)', fill='white')
    img.save(N.WORK / boss / name)


# ------------------------------------------------------------------ flips (sliver reduction, no vertex moves)
def flip_pass(V, F, L, R, max_dihedral=12.0, rounds=6):
    F = F.copy(); total = 0
    def qual(a, b, c):
        _, ar, q = qem._tri(V[a], V[b], V[c]); return q, ar
    for _ in range(rounds):
        E = {}
        for i, f in enumerate(F):
            for k in range(3):
                a, b = f[k], f[(k + 1) % 3]; E.setdefault((min(a, b), max(a, b)), []).append(i)
        edges = set(E); changed = 0; touched = set()
        for (a, b), fs in E.items():
            if len(fs) != 2: continue
            i, j = fs
            if i in touched or j in touched or L[i] != L[j] or R[i] != R[j]: continue
            fi, fj = list(F[i]), list(F[j])
            # orient: fi = (a, b, c), fj = (b, a, d)
            k = fi.index(a)
            if fi[(k + 1) % 3] != b:
                a, b = b, a; k = fi.index(a)
                if fi[(k + 1) % 3] != b: continue
            c = fi[(k + 2) % 3]; d = [v for v in fj if v not in (a, b)][0]
            if (min(c, d), max(c, d)) in edges: continue
            n1, _, _ = qem._tri(V[a], V[b], V[c]); n2, _, _ = qem._tri(V[b], V[a], V[d])
            if np.degrees(np.arccos(np.clip(np.dot(n1, n2), -1, 1))) > max_dihedral: continue
            q0 = min(qual(a, b, c)[0], qual(b, a, d)[0])
            m1, a1, q1 = qem._tri(V[a], V[d], V[c]); m2, a2, q2 = qem._tri(V[d], V[b], V[c])
            if a1 <= 0 or a2 <= 0 or np.dot(m1, n1) < 0.9 or np.dot(m2, n1) < 0.9: continue
            if min(q1, q2) > q0 * 1.15 + 0.02:
                F[i] = [a, d, c]; F[j] = [d, b, c]; edges.discard((min(a, b), max(a, b))); edges.add((min(c, d), max(c, d)))
                touched.update((i, j)); changed += 1
        total += changed
        if not changed: break
    return F, total


# ------------------------------------------------------------------ paint (N4, concept roles, per-part value steps)
def paint(boss, V, F, lab, tone, extra, levels=3, toplight=2):
    roles = RO.ROLES[boss]; sw = RO.SWATCH[boss]
    c, n, ar = N.face_geom(V, F)
    fa, fb, _, _ = N.face_adjacency(F)
    Ls = tone.copy()
    for _ in range(4):
        acc = Ls * ar; w = ar.copy(); same = lab[fa] == lab[fb]
        np.add.at(acc, fa[same], Ls[fb[same]] * ar[fb[same]]); np.add.at(w, fa[same], ar[fb[same]])
        np.add.at(acc, fb[same], Ls[fa[same]] * ar[fa[same]]); np.add.at(w, fb[same], ar[fa[same]])
        Ls = acc / np.maximum(w, 1e-12)
    col = np.zeros(len(F), int); step = np.zeros(len(F))
    x, y, z = c.T
    if boss == 'ignithrax':
        hide = lab == roles.index('hide')
        step[hide & (z < 150) & (np.abs(x) < 200)] -= 1.5            # legs a step darker (shadowed limbs)
        step[hide & (y > 200)] += 1                                     # tail a step lighter than the legs
        bel = lab == roles.index('belly')
        if 'belly_dist' in extra:
            seg = np.floor(extra['belly_dist'] / FE.PLATE).astype(int)
            step[bel & (seg % 2 == 1)] += 3                             # alternating segmented chest plates
        mem = lab == roles.index('membrane')
        step[mem & (np.abs(x) > 330)] += 2                              # outer membrane panels a shade lighter
        step[hide & (n[:, 2] > 0.6) & (z > 250)] += 2                   # dorsal top bevel (back, neck top, wing arms)
    else:
        ob = lab == roles.index('obsidian')
        back = (y > 10) & (z > 160) & (np.abs(x) < 125)
        step[ob & back & (n[:, 2] > 0.45)] += 4                         # crisp top bevel on the back armour slabs
        step[ob & (z < 120)] -= 2                                       # legs / fists a step darker
        step[ob & (np.abs(x) > 140) & (z > 230)] += 2                   # pauldron slabs a step lighter
        rb = lab == roles.index('rib')
        step[rb & (n[:, 2] > 0.3)] += 2                                 # rib tops catch light (bevel)
    for i, r in enumerate(roles):
        m = lab == i
        if not m.any(): continue
        h, s, lo, hi = sw[r]
        lv = levels if (m.sum() > 12 and hi - lo >= 4) else 1
        if lv > 1:
            cuts = np.quantile(Ls[m], np.linspace(0, 1, lv + 1)[1:-1]); k = np.searchsorted(cuts, Ls[m])
        else:
            k = np.zeros(m.sum(), int)
        base = lo + (hi - lo) * (k + 0.5) / lv
        up = n[m, 2]
        tl = toplight if r not in RO.HOT[boss] else 0
        l = np.round(base + step[m] + tl * np.where(up > 0.55, 1, np.where(up < -0.55, -1, 0)))
        l = np.clip(l, lo, hi + 4)
        col[m] = N.pack(h, s, l)
    return col


# ------------------------------------------------------------------ integer grid (N5, unchanged)
def snap(V, F):
    Vr = np.round(V).astype(int); n = len(V)
    vn = np.zeros((n, 3)); c, fn, ar = N.face_geom(V, F)
    for k in range(3): np.add.at(vn, F[:, k], fn * ar[:, None])
    vn /= np.maximum(np.linalg.norm(vn, axis=1), 1e-9)[:, None]
    steps = [np.sign(np.round(vn * s)).astype(int) for s in (1.0, 1.5)]
    moved = 0
    for it in range(6):
        key = {}; clash = set()
        for i, p in enumerate(map(tuple, Vr)):
            if p in key: clash.add(i)
            else: key[p] = i
        a, b, cc = Vr[F[:, 0]], Vr[F[:, 1]], Vr[F[:, 2]]
        zero = np.linalg.norm(np.cross(b - a, cc - a), axis=1) == 0
        bad = clash | set(F[zero][:, 0].tolist())
        if not bad: break
        for i in bad:
            for st in (steps[0][i], steps[1][i], -steps[0][i], np.array([0, 0, 1]), np.array([1, 0, 0])):
                cand = tuple(Vr[i] + st * (1 + it // 2))
                if cand not in key:
                    key.pop(tuple(Vr[i]), None); Vr[i] = cand; key[cand] = i; moved += 1; break
    return Vr.astype(float), moved


# ------------------------------------------------------------------ encode + audits (N5 audit code, same bands)
def encode(V, F, col, path, boss):
    spec = importlib.util.spec_from_file_location('tools_author', TF / 'tools/author.py')
    au = importlib.util.module_from_spec(spec); spec.loader.exec_module(au)
    m = au.Mesh()
    idx = [m.vert(x, z, y) for x, y, z in V]
    for (a, b, c), cc in zip(F, col):
        m.tri(idx[a], idx[c], idx[b], int(cc))
    raw = m.encode(); Path(path).write_bytes(raw)
    d = Path(path).with_suffix('.def')
    d.write_text(f'name={BOSSES[boss]["name"]}\nsize={BOSSES[boss]["size"]}\nambient=0\ncontrast=0\nmodels={Path(path).as_posix()}\n')
    return raw, d


def audit(binpath, defpath, family, tag):
    from contextlib import redirect_stdout
    sys.path[:0] = [str(HERE.parent / d) for d in ('research-clean', 'research-npc-n4-surface-finish')]
    import cleancheck as C, npc_surface_audit as NS, osrscache as OC
    raw = Path(binpath).read_bytes(); m = OC.decode_model(raw)
    Vg = np.array(m['vertices'], float); Fg = np.array(m['faces'])
    for field in ('vertex_skins', 'priorities', 'render_types', 'alpha', 'face_skins'):
        if m.get(field) is None:
            m[field] = [0] * (len(m['vertices']) if field == 'vertex_skins' else len(m['faces']))
    m['depth'] = m['depth_bias']
    cl = C.cl.from_mesh(m, tag); stats, off = C.measure(cl)
    outside, lines = C.report(tag, stats, C.bands(), quiet=True)
    Path(binpath).with_suffix('.cleancheck.log').write_text('\n'.join(lines))
    try:
        C.picture(cl, stats, off, Path(binpath).with_suffix('.cleancheck.png'))
    except Exception as e:
        print('cleancheck picture failed', e)
    jn = Path(binpath).with_suffix('.n4.json')
    sys.argv = ['audit', 'def:' + str(defpath), '--json', str(jn)]
    with Path(binpath).with_suffix('.n4.log').open('w') as lg, redirect_stdout(lg):
        NS.main()
    n4 = json.loads(jn.read_text(), parse_constant=lambda v: None)
    topo = N.topo(Vg, Fg)
    flat = int(sum(1 for t in m['render_types'] if t == 1))
    return dict(cleancheck_outside=outside, cleancheck_inside=7 - len(outside), cleancheck=C.jsonable(stats),
                n4=n4, native_topology=topo, native_genus=MS.genus(Vg, Fg), flat_faces=flat,
                native_bytes=len(raw), colours=len(set(m['colors'])))


# ------------------------------------------------------------------ build
def build(boss, tag='v2', **over):
    cfg = dict(DEFAULTS, **over); W = N.WORK / boss; t0 = time.time(); log = dict(params=cfg)
    roles = RO.ROLES[boss]; nl = len(roles)
    p = np.load(W / 'prep.npz'); Vp, Fp, lab, region, tone = p['V'], p['F'], p['lab'], p['region'], p['tone']
    extra_p = {k: p[k] for k in ('plate_phase', 'belly_dist', 'concave') if k in p}
    qlab = lab + nl * region
    V, F, QL, qlog = qem.decimate(Vp, Fp, qlab, cfg['head'] + cfg['body'], region=region, targets=[cfg['body'], cfg['head']],
                                  boundary_w=cfg['boundary_w'], sharp_deg=cfg['sharp_deg'], sharp_w=cfg['sharp_w'],
                                  beta=cfg['beta'], qmin=cfg['qmin'], qpen=cfg['qpen'])
    Rg = qlog.pop('region'); L = QL % nl; qlog.pop('vweight'); qlog.pop('trace', None); log['qem'] = qlog
    # QEM can leave a few fins; remove + fan-fill (labels / regions carried over)
    V, F2, src, rl = RP.repair(V, F, min_faces=0); log['post_repair'] = rl
    if (src < 0).any() or len(F2) != len(F):
        Lk = np.zeros(len(F2), int); Rk = np.zeros(len(F2), int); Lk[src >= 0] = L[src[src >= 0]]; Rk[src >= 0] = Rg[src[src >= 0]]
        if (src < 0).any():
            Lk[src < 0] = N.transfer_label(V, F2[src >= 0], Lk[src >= 0], V, F2[src < 0], nl)[0]
            Rk[src < 0] = N.transfer_label(V, F2[src >= 0], Rk[src >= 0], V, F2[src < 0], 2)[0]
        F, L, Rg = F2, Lk, Rk
    log['sliver_before_flips'] = N.topo(V, F)['sliver_share']
    if cfg['flips']:
        F, nflip = flip_pass(V, F, L, Rg); log['flips'] = nflip
    log['region_tris'] = dict(head=int((Rg == 1).sum()), body=int((Rg == 0).sum()))
    (tn,), _, _ = N.transfer(Vp, Fp, V, F, tone)
    extra = {}
    for k, v in extra_p.items():
        (extra[k],), _, _ = N.transfer(Vp, Fp, V, F, v)
    # drop zero-volume crumbs QEM can leave (two triangles back to back = a 'small closed lump' for cleancheck)
    from clean_vox import shells as _sh
    sl = _sh(F, len(V)); cnt = np.bincount(sl); keepf = cnt[sl] >= 8
    log['crumb_faces_dropped'] = int((~keepf).sum())
    if (~keepf).any():
        F, L, Rg, tn = F[keepf], L[keepf], Rg[keepf], tn[keepf]; extra = {k: v[keepf] for k, v in extra.items()}
        used = np.unique(F); rm = -np.ones(len(V), int); rm[used] = np.arange(len(used)); V, F = V[used], rm[F]
    extra.update(votes(boss, Vp, Fp, lab, V, F))
    L = RO.post_roles(boss, V, F, L, extra, Rg)
    V, moved = snap(V, F); log['snap_moved_vertices'] = moved
    col = paint(boss, V, F, L, tn, extra, cfg['levels'], cfg['toplight'])
    name = f'{boss}-{tag}'
    np.savez(W / f'res-{tag}.npz', V=V, F=F, L=L, R=Rg, col=col, tone=tn, **{'x_' + k: v for k, v in extra.items()})
    log['geometry_from'] = tag
    return finish(boss, tag, V, F, L, Rg, col, log, t0)


def finish(boss, tag, V, F, L, Rg, col, log, t0):
    roles = RO.ROLES[boss]; name = f'{boss}-{tag}'
    raw, d = encode(V, F, col, OUT / f'{name}.bin', boss)
    log['pre_encode_topology'] = N.topo(V, F)
    log['audit'] = audit(OUT / f'{name}.bin', d, BOSSES[boss]['family'], name)
    c, _, ar = N.face_geom(V, F)
    log['role_area'] = {r: float(ar[L == i].sum() / ar.sum()) for i, r in enumerate(roles)}
    log['seconds'] = time.time() - t0
    log['versions'] = dict(blender='5.2.2 LTS', python=platform.python_version(), numpy=np.__version__)
    (OUT / f'{name}.metrics.json').write_text(json.dumps(log, indent=1, default=float))
    role_preview(boss, V, F, L, Rg, name=f'roles-{tag}.png')
    a = log['audit']; t = a['native_topology']; n4 = a['n4'] or {}
    print(name, 'tris', t['tris'], log.get('region_tris'), 'clean %d/7' % a['cleancheck_inside'], a['cleancheck_outside'],
          'splotch %.3f' % a['cleancheck']['splotch'], 'open', t['open_edges'], 'nm', t['nonmanifold_edges'], 'shells', t['shells'],
          'sliver %.3f (pre-flip %.3f)' % (t['sliver_share'], log['sliver_before_flips']), 'dead12', n4.get('dark_dead12_share'),
          'corr_up', n4.get('wm_corr_up'), 'split', n4.get('split_verts'), '%.0fs' % log['seconds'], flush=True)
    return log


def votes(boss, Vp, Fp, lab, V, F):
    """share of the nearest master surface samples carrying each RESTORE role, per final face."""
    out = {}; R = RO.ROLES[boss]
    if RO.RESTORE[boss]:
        _, vt = N.transfer_label(Vp, Fp, lab, V, F, len(R))
        for role in RO.RESTORE[boss]:
            out['vote_' + role] = vt[:, R.index(role)] / np.maximum(vt.sum(1), 1)
    return out


def repaint(boss, src='v2', tag=None, **over):
    """re-run only the paint on a built geometry (res-SRC.npz): for paint ablations without re-decimating."""
    cfg = dict(DEFAULTS, **over); t0 = time.time(); tag = tag or src
    d = np.load(N.WORK / boss / f'res-{src}.npz')
    V, F, L, Rg, tn = d['V'], d['F'], d['L'], d['R'], d['tone']
    extra = {k[2:]: d[k] for k in d.files if k.startswith('x_')}
    p = np.load(N.WORK / boss / 'prep.npz'); extra.update(votes(boss, p['V'], p['F'], p['lab'], V, F))
    L = RO.post_roles(boss, V, F, L, extra, Rg)
    col = paint(boss, V, F, L, tn, extra, cfg['levels'], cfg['toplight'])
    np.savez(N.WORK / boss / f'res-{tag}.npz', V=V, F=F, L=L, R=Rg, col=col, tone=tn, **{'x_' + k: v for k, v in extra.items()})
    prev = json.loads((OUT / f'{boss}-{src}.metrics.json').read_text(), parse_constant=lambda v: None)
    log = {k: prev[k] for k in prev if k not in ('audit', 'seconds', 'role_area')}
    log['params'] = cfg; log['geometry_from'] = src; log['region_tris'] = prev.get('region_tris')
    return finish(boss, tag, V, F, L, Rg, col, log, t0)


if __name__ == '__main__':
    cmd, boss = sys.argv[1], sys.argv[2]
    if cmd == 'stage':
        print(stage(boss)[-600:])
    elif cmd == 'prepare':
        print(json.dumps({k: v for k, v in prepare(boss).items() if k != 'small_shells'}, indent=1, default=float))
    elif cmd == 'build':
        kw = {}; tag = 'v2'
        for a in sys.argv[3:]:
            k, v = a.split('=')
            if k == 'tag': tag = v
            else: kw[k] = type(DEFAULTS[k])(v)
        build(boss, tag, **kw)
    elif cmd == 'repaint':
        kw = {}; src = sys.argv[3]; tag = None
        for a in sys.argv[4:]:
            k, v = a.split('=')
            if k == 'tag': tag = v
            else: kw[k] = type(DEFAULTS[k])(v)
        repaint(boss, src, tag, **kw)
    elif cmd == 'rig':
        import rig_v2; print(json.dumps(rig_v2.run(boss), indent=1, default=float))
