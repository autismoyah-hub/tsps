"""trellis_to_osrs.py: TRELLIS.2 textured master sculpt (.glb) -> OSRS revision-239 native NPC model.  STATUS: UNTESTED.

Research track N5.  Every rule this script encodes is UNTESTED until the owner judges an asset built with it;
a clean audit means "ready to be shown", never "accepted" (AGENTS.md rule 1).

usage (venv Python 3.13, <PYTHON> venv; Blender 5.2.2 LTS for the stage):
  python -I -B trellis_to_osrs.py prepare BOSS            Blender stage + repair + albedo + roles   (work/BOSS/prep.npz)
  python -I -B trellis_to_osrs.py build BOSS METHOD [k=v ..]   one conversion                     (out/BOSS-METHOD.*)
  python -I -B trellis_to_osrs.py all BOSS METHOD..        prepare if needed, then build each method
BOSS: a key of BOSSES below (add an entry for a new boss: glb, height, NPC size, landmark rule; roles in roles.py).

METHODS
  M1   Blender DECIMATE (COLLAPSE) of the raw welded master to ~3,800 tris; colour = mean UV texture sample per face,
       converted straight to the nearest packed HSL.  The naive baseline: no repair, no palette.
  M2   repaired master -> colour roles (Lab rules + area-weighted majority smoothing + island dissolve) ->
       role-seam-LOCKED quadric collapse (qem.py; Blender's COLLAPSE has no delimit) with >=35 deg crease quadrics ->
       N4 palette paint.
  M3Q  QuadriFlow (Blender) on the voxel-remeshed master, shrink-wrapped back onto the master, triangulated; roles
       transferred from the repaired master by nearest surface samples -> N4 paint.
  M3R  M2 + region weighting: landmark vertices (head box + hot/small roles) cost W x more to collapse, tuned so they
       keep ~18-25% of the budget; broad areas simplify first.
  M4   the winner (M3R settings) with the final budget, used for all three bosses.
OUTPUT  out/BOSS-METHOD.bin (welded, every face smooth, integer grid, one colour per face), .def (ambient 0,
        contrast 0), .json (geometry + colours + roles), metrics in out/BOSS-METHOD.metrics.json.
Coordinates: Blender axes in game units (x across, y depth, front at -y, z up, ground z = 0); encoded as
Mesh.vert(x, z, y) with reversed winding, the convention of the pure-Blender Valkyrion / Ignithrax exporters."""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import sys, json, time, subprocess, importlib.util, platform
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.dont_write_bytecode = True
import n5lib as N, qem, repair as RP, roles as RO, clean_vox as CV, meshstat as MS   # noqa: E402

TF = HERE.parents[1]
BLENDER = _AP.fix(r'<BLENDER>')
OUT = HERE / 'out'; OUT.mkdir(exist_ok=True)
BOSSES = {
    # height = the pure-Blender build's height in game units; size = NPC tile size; qf = QuadriFlow quad target
    'valkyrion': dict(height=482, size=3, qf=2300, family='humanoid', name='Valkyrion-AI', land_w=2.0),
    'ignithrax': dict(height=641, size=4, qf=2000, family='dragon', name='Ignithrax-AI', land_w=3.0),
    'charybdon': dict(height=435, size=5, qf=2300, family='monster', name='Charybdon-AI', land_w=5.0),
}
DEFAULTS = dict(tris=3800, boundary_w=20.0, sharp_deg=35.0, sharp_w=4.0, beta=0.002, qmin=0.05, qpen=0.3,
                land_w=1.0, levels=2, toplight=5, smooth_iters=4, island=1.5)
METHODS = {
    'M2': dict(),
    'M3R': dict(land_w=6.0),
    'M2S': dict(qpen=1.5, qmin=0.15),          # sliver-penalty probe (not a board method)
    'M4': dict(land_w=6.0),                      # winner = M3R settings (qpen 1.5 probe distorted the helm)
}


def blender(script, *args):
    r = subprocess.run([BLENDER, '-b', '--factory-startup', '--python-exit-code', '1', '-P', str(HERE / script), '--',
                        *map(str, args)], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stdout[-3000:] + r.stderr[-3000:])
    return r.stdout


# ------------------------------------------------------------------ prepare
def prepare(boss):
    cfg = BOSSES[boss]; W = N.WORK / boss; t0 = time.time(); log = {}
    if not (W / 'high.npz').exists():
        blender('bl_stage.py', boss, cfg['height'], cfg['qf'])
    if not (W / 'vox_clean.npz').exists():
        d = np.load(W / 'vox.npz'); V, F, info = CV.clean(d['V'], d['F']); np.savez(W / 'vox_clean.npz', V=V, F=F)
    if not (W / 'qf.npz').exists() or len(np.load(W / 'qf.npz')['F']) > 50000:
        try:
            blender('bl_stage.py', 'qf', boss, cfg['height'], cfg['qf'])
        except RuntimeError as e:
            log['quadriflow_error'] = str(e)[-400:]
    h = np.load(W / 'high.npz')
    A, M = N.load_tex(boss)
    rgb, orm = N.sample_faces(h['UV'], A, M)
    V, F, src, rlog = RP.repair(h['V'], h['F'], min_faces=60)
    log['repair'] = rlog; log['master'] = N.topo(h['V'], h['F']); log['master_genus'] = MS.genus(h['V'], h['F'])
    alb = np.zeros((len(F), 3)); ok = src >= 0; alb[ok] = rgb[src[ok]]
    if (~ok).any():                                   # fill faces take the colour of their nearest master face
        (fill,), _, _ = N.transfer(V, F[ok], V, F[~ok], alb[ok]); alb[~ok] = fill
    rc = RO.ROLES[boss]; nl = len(rc['roles'])
    lab0 = N.classify(alb, rc['rules'], rc['roles'])
    c, nrm, ar = N.face_geom(V, F)
    if boss == 'valkyrion':
        # the TRELLIS helm carries the concept's amber T-visor as gold paint: front-facing gold on the helm centre line
        lo, hi = V.min(0), V.max(0); sp = hi - lo
        helm = (c[:, 2] > lo[2] + 0.84 * sp[2]) & (c[:, 0] > lo[0] + 0.18 * sp[0])
        hx = np.median(c[helm, 0])
        vis = helm & np.isin(lab0, [rc['roles'].index('gold'), rc['roles'].index('glow')]) & (nrm[:, 1] < -0.45) & (np.abs(c[:, 0] - hx) < 22)
        lab0[vis] = rc['roles'].index('glow'); log['visor_faces'] = int(vis.sum())
    lab = N.smooth_labels(V, F, lab0, nl, iters=DEFAULTS['smooth_iters'],
                          min_area=ar.sum() / DEFAULTS['tris'] * DEFAULTS['island'], keep_small=(rc['roles'].index(rc['hot']),), small_frac=0.06)
    log['role_area_raw'] = {r: float(ar[lab0 == i].sum() / ar.sum()) for i, r in enumerate(rc['roles'])}
    log['role_area'] = {r: float(ar[lab == i].sum() / ar.sum()) for i, r in enumerate(rc['roles'])}
    log['repaired'] = N.topo(V, F); log['repaired_genus'] = MS.genus(V, F); log['seconds'] = time.time() - t0
    np.savez(W / 'prep.npz', V=V, F=F, src=src, alb=alb, lab0=lab0, lab=lab)

    (W / 'prep.json').write_text(json.dumps(log, indent=1, default=float))
    return log


# ------------------------------------------------------------------ landmarks
def landmark_vertices(boss, V, F, lab):
    rc = RO.ROLES[boss]; lo, hi = V.min(0), V.max(0); span = hi - lo
    if boss == 'valkyrion':
        head = (V[:, 2] > lo[2] + 0.80 * span[2]) & (V[:, 0] > lo[0] + 0.18 * span[0])
    elif boss == 'ignithrax':
        head = (V[:, 1] < lo[1] + 0.20 * span[1]) & (V[:, 2] > lo[2] + 0.15 * span[2])
    else:
        head = (V[:, 2] > lo[2] + 0.70 * span[2]) & (np.abs(V[:, 0] - (lo[0] + hi[0]) / 2) < 0.22 * span[0]) & (V[:, 1] < (lo[1] + hi[1]) / 2)
    small = [rc['roles'].index(r) for r in rc['landmark']['roles'] if r in rc['roles']]
    m = head.copy()
    sel = np.isin(lab, small)
    m[np.unique(F[sel])] = True
    return m


# ------------------------------------------------------------------ paint (N4)
def paint_n4(boss, V, F, lab, alb, levels=2, toplight=5):
    """one packed HSL per face: role swatch; albedo lightness (graph-smoothed) split into `levels` steps inside the
    role's range; +-toplight by up-facing (N4 R5, vertical only: the master's baked side light is dropped)."""
    rc = RO.ROLES[boss]; roles = rc['roles']
    c, n, ar = N.face_geom(V, F)
    L, _, _ = N.lab_feats(alb)
    fa, fb, _, _ = N.face_adjacency(F)
    Ls = L.copy()
    for _ in range(6):                                  # smooth inside each role only
        acc = Ls * ar; w = ar.copy()
        same = lab[fa] == lab[fb]
        np.add.at(acc, fa[same], Ls[fb[same]] * ar[fb[same]]); np.add.at(w, fa[same], ar[fb[same]])
        np.add.at(acc, fb[same], Ls[fa[same]] * ar[fa[same]]); np.add.at(w, fb[same], ar[fa[same]])
        Ls = acc / np.maximum(w, 1e-12)
    col = np.zeros(len(F), int); lvl = np.zeros(len(F), int)
    for i, r in enumerate(roles):
        m = lab == i
        if not m.any(): continue
        h, s, lo, hi = rc['swatch'][r]
        if levels > 1 and m.sum() > 8:
            cuts = np.quantile(Ls[m], np.linspace(0, 1, levels + 1)[1:-1])
            k = np.searchsorted(cuts, Ls[m])
        else:
            k = np.zeros(m.sum(), int)
        base = lo + (hi - lo) * (k + 0.5) / max(levels, 1)
        up = n[m, 2]
        l = np.round(base + toplight * np.where(up > 0.52, 1, np.where(up < -0.52, -1, 0)))
        floor = lo if r not in ('socket', 'mouth') else 8
        l = np.clip(l, floor, hi + toplight)
        col[m] = N.pack(h, s, l); lvl[m] = k
    return col


def paint_raw(rgb):
    return N.rgb_to_osrs(np.clip(rgb, 0, 1))


# ------------------------------------------------------------------ integer grid
def snap(V, F):
    """round to whole game units without letting two distinct vertices merge (a merge on a thin rim makes a
    non-manifold edge) or a face collapse to zero area: offenders step 1 u along their normal's dominant axes."""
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


# ------------------------------------------------------------------ encode + audits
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


def audit(binpath, defpath, boss, tag):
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
    except Exception as e:                                    # picture is a convenience only
        print('cleancheck picture failed', e)
    jn = Path(binpath).with_suffix('.n4.json')
    sys.argv = ['audit', 'def:' + str(defpath), '--json', str(jn)]
    with Path(binpath).with_suffix('.n4.log').open('w') as lg, redirect_stdout(lg):
        NS.main()
    n4 = json.loads(jn.read_text(), parse_constant=lambda v: None)
    bp = Path(binpath).with_suffix('')
    bo = HERE / 'out' / f'blueprint-{bp.name}'
    subprocess.run([sys.executable, '-I', '-B', str(HERE.parent / 'research-npc-n2-topology-blueprints/blueprint_check.py'),
                    str(binpath), '--family', BOSSES[boss]['family'], '--out', str(bo), '--label', tag],
                   capture_output=True, text=True)
    bpj = json.loads((bo / 'report.json').read_text(), parse_constant=lambda v: None) if (bo / 'report.json').exists() else None
    topo = N.topo(Vg, Fg)
    flat = int(sum(1 for t in m['render_types'] if t == 1))
    return dict(cleancheck_outside=outside, cleancheck_inside=7 - len(outside), cleancheck=C.jsonable(stats),
                n4=n4, blueprint=bpj, native_topology=topo, native_genus=MS.genus(Vg, Fg), flat_faces=flat,
                native_bytes=len(raw), colours=len(set(m['colors'])))


# ------------------------------------------------------------------ build
def build(boss, method, **over):
    cfg = dict(DEFAULTS, **METHODS.get(method, {}), **over)
    W = N.WORK / boss; t0 = time.time(); log = dict(method=method, params=cfg)
    rc = RO.ROLES[boss]
    p = np.load(W / 'prep.npz'); Vp, Fp, lab, alb = p['V'], p['F'], p['lab'], p['alb']
    if method == 'M1':
        d = np.load(W / 'm1.npz'); V, F = d['V'], d['F']
        A, M = N.load_tex(boss); rgb, _ = N.sample_faces(d['UV'], A, M)
        col = paint_raw(rgb)
        L = N.transfer_label(Vp, Fp, lab, V, F, len(rc['roles']))[0]
    elif method == 'M3Q':
        d = np.load(W / 'qf.npz'); V, F = d['V'], d['F']
        L, _ = N.transfer_label(Vp, Fp, lab, V, F, len(rc['roles']))
        (rgb,), _, _ = N.transfer(Vp, Fp, V, F, alb)
        col = paint_n4(boss, V, F, L, rgb, cfg['levels'], cfg['toplight'])
    else:
        vw = None
        if method in ('M3R', 'M4') and 'land_w' not in over:
            cfg['land_w'] = BOSSES[boss].get('land_w', cfg['land_w'])
        if cfg['land_w'] != 1.0:
            lm = landmark_vertices(boss, Vp, Fp, lab); vw = np.where(lm, cfg['land_w'], 1.0)
            log['landmark_vertex_share'] = float(lm.mean())
        V, F, L, qlog = qem.decimate(Vp, Fp, lab, cfg['tris'], vweight=vw, boundary_w=cfg['boundary_w'],
                                     sharp_deg=cfg['sharp_deg'], sharp_w=cfg['sharp_w'], beta=cfg['beta'],
                                     qmin=cfg['qmin'], qpen=cfg['qpen'])
        if vw is not None:
            lmf = (qlog['vweight'][F] > 1).sum(1) >= 2
            log['landmark_face_share'] = float(lmf.mean())
        qlog.pop('vweight'); qlog.pop('trace', None); log['qem'] = qlog
        (rgb,), _, _ = N.transfer(Vp, Fp, V, F, alb)
        col = paint_n4(boss, V, F, L, rgb, cfg['levels'], cfg['toplight'])
    tag = f'{boss}-{method}'
    if method not in ('M1', 'M3Q'):
        # QEM can leave a few fins (an edge with 3+ faces); remove them and fan-fill, labels carried over
        V, F2, src, rl = RP.repair(V, F, min_faces=0); log['post_repair'] = rl
        if (src < 0).any() or len(F2) != len(F):
            Lk = np.zeros(len(F2), int); Lk[src >= 0] = L[src[src >= 0]]
            if (src < 0).any():
                Lk[src < 0] = N.transfer_label(V, F2[src >= 0], Lk[src >= 0], V, F2[src < 0], len(rc['roles']))[0]
            (rgb,), _, _ = N.transfer(Vp, Fp, V, F2, alb)
            F, L = F2, Lk; col = paint_n4(boss, V, F, L, rgb, cfg['levels'], cfg['toplight'])
    V, moved = snap(V, F); log['snap_moved_vertices'] = moved
    np.savez(W / f'res-{method}.npz', V=V, F=F, L=L, col=col)
    raw, d = encode(V, F, col, OUT / f'{tag}.bin', boss)
    log['pre_encode_topology'] = N.topo(V, F)
    log['audit'] = audit(OUT / f'{tag}.bin', d, boss, tag)
    log['seconds'] = time.time() - t0
    log['versions'] = dict(blender='5.2.2 LTS', python=platform.python_version(), numpy=np.__version__)
    (OUT / f'{tag}.metrics.json').write_text(json.dumps(log, indent=1, default=float))
    a = log['audit']
    print(tag, 'tris', a['native_topology']['tris'], 'clean %d/7' % a['cleancheck_inside'], 'splotch %.3f' % a['cleancheck']['splotch'],
          'open', a['native_topology']['open_edges'], 'nonman', a['native_topology']['nonmanifold_edges'],
          'sliver %.3f' % a['native_topology']['sliver_share'], 'lm', log.get('landmark_face_share'), '%.0fs' % log['seconds'], flush=True)
    return log


if __name__ == '__main__':
    cmd, boss = sys.argv[1], sys.argv[2]
    if cmd == 'prepare':
        print(json.dumps(prepare(boss), indent=1, default=float))
    elif cmd == 'build':
        kw = {}
        for a in sys.argv[4:]:
            k, v = a.split('='); kw[k] = type(DEFAULTS[k])(v)
        build(boss, sys.argv[3], **kw)
    elif cmd == 'all':
        if not (N.WORK / boss / 'prep.npz').exists():
            prepare(boss)
        for m in sys.argv[3:]:
            build(boss, m)
