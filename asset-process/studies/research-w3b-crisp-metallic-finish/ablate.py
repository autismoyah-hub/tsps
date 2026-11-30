"""ablate.py: Forensic Question 2 -- single-variable treatments of Obsidian Eclipse Plate (read-only sources).

Writes work/variants/<variant>/male-<piece>.bin (and ground-helm.bin for the split check). Sources are the shipped
item-pack models (w1-proof-obsidian-set/item-pack); nothing there is written.

  A   shipped                                 (copied bytes)
  B   split normals ONLY: every vertex duplicated across edges >= 35 deg (same positions, same colours, 0 flat faces)
  B2  bevel strips ONLY: Blender 1.5-unit single-segment bevel on edges >= 35 deg; new strips inherit their
      neighbour's colour (geometry change, paint unchanged, still 0 flat faces, welded smooth shading)
  C   paint ONLY (byte-exact geometry): coherent role fields, baked light removed, recess / plate / steel-rim / gold
      value structure
  D   B2 geometry + C paint + strip paint: strips on role borders gold (concept edging), convex strips inside a role
      bright steel, concave strips recess; helm blade and crest strips gold (concept helm edging)
"""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import shutil, subprocess, tempfile
import sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from w3blib import *

SRC_ROLES = BB / 'w1-proof-obsidian-set'
VAR = WORK / 'variants'
PIECES = list(OBS_SPEC)
BLENDER = _AP.fix(r'<BLENDER>')
SPLIT_DEG, BEVEL_DEG, BEVEL_OFF = 35.0, 35.0, 1.5

P = lambda h, s, l: int(R2.hsl_pack(h, s, l))
PLATE, PLATE2, RECESS, RIM, GOLD = P(40, 0, 30), P(40, 0, 23), P(40, 0, 5), P(40, 1, 52), P(7, 4, 46)
UNDER = P(40, 0, 14)      # broad under-layer (mail, sleeves, thighs, soles): dark, but with lighting headroom
UNDER_ROLES = {'sleeve', 'upper_arm', 'hip_joint', 'cuisses', 'cuisses_lower', 'pelvis', 'waist_cap', 'sole',
               'shoulder_joint', 'wrist'}
RECESS_ROLES = {'neck_return', 'pauldron_underlap', 'shoulder_joint', 'sleeve', 'upper_arm', 'wrist_seal',
                'sternal_underlap', 'gorget_rebate', 'hip_joint', 'cuisses', 'cuisses_lower', 'shin_seal', 'pelvis',
                'knee_underlap', 'waist_cap', 'tasset_reverse', 'wrist', 'sole'}
MINOR_ROLES = {'gorget_plate', 'mantle', 'middle_lame', 'metacarpal', 'instep'}
RIM_ROLES = {'face_frame', 'collar_trim', 'pectoral_ridge', 'knee_ridge', 'scapular_plate', 'tasset_edge',
             'lame_chamfer', 'cuff_trim'}
GOLD_ROLES = {'brow_ridge', 'temple_spur', 'pauldron_trim', 'waist_trim', 'tasset_hem', 'upper_tasset_hem',
              'tasset_trim', 'cuff_lip', 'sabatons'}


def roles(piece):
    """per-face role of the shipped item-pack model (helm: nearest face centroid of the authored cage)."""
    r = json.loads((SRC_ROLES / f'male-{piece}.roles.json').read_text())
    a, b = bin_part(SRC_ROLES / f'male-{piece}.bin'), bin_part(OBS / f'male-{piece}.bin')
    if a['faces'] == b['faces']:
        return r
    from scipy.spatial import cKDTree
    ca = np.array(a['vertices'], float)[np.array(a['faces'])].mean(1)
    cb = np.array(b['vertices'], float)[np.array(b['faces'])].mean(1)
    return [r[i] for i in cKDTree(ca).query(cb)[1]]


def is_gold(c):
    h, s, l = R2.hsl_split(c)
    return int(h) in (7, 8) and int(s) >= 4 and int(l) < 70


def is_keep(c):
    h, s, l = R2.hsl_split(c)
    return int(c) == 0 or (int(h) == 7 and int(s) == 7)      # visor black and amber stay as shipped


def paint_c(colors, rl):
    out = []
    for c, r in zip(colors, rl):
        h, s, l = (int(x) for x in R2.hsl_split(c))
        if is_keep(c):
            out.append(int(c))
        elif is_gold(c) or (r in GOLD_ROLES and l > 30):
            out.append(GOLD)
        elif r in UNDER_ROLES:
            out.append(UNDER)
        elif r in RECESS_ROLES or l <= 4:
            out.append(RECESS)
        elif r in RIM_ROLES:
            out.append(RIM)
        elif r in MINOR_ROLES:
            out.append(PLATE2)
        elif r in GOLD_ROLES:
            out.append(RECESS)            # the iron faces of a trim role are its shadowed underside
        else:
            out.append(PLATE)
    return out


def split_normals(m, deg=SPLIT_DEG):
    """duplicate vertices so no two faces meeting at >= deg share a vertex index (positions unchanged)."""
    V = np.array(m['vertices'], np.int64); F = np.array(m['faces'], np.int64)
    nn, _ = face_normals(V, F)
    parent = {}

    def find(x):
        while parent.setdefault(x, x) != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    emap = {}
    for fi, f in enumerate(F):
        for k in range(3):
            a, b = int(f[k]), int(f[(k + 1) % 3])
            emap.setdefault((min(a, b), max(a, b)), []).append(fi)
    for (a, b), fs in emap.items():
        if len(fs) != 2:
            continue
        f, g = fs
        if math.degrees(math.acos(max(-1, min(1, float(nn[f] @ nn[g]))))) < deg:
            for v in (a, b):
                ra, rb = find((v, f)), find((v, g))
                if ra != rb:
                    parent[ra] = rb
    newV, skins, ids, NF = [], [], {}, []
    vs = m.get('vertex_skins') or [0] * len(V)
    for fi, f in enumerate(F):
        tri = []
        for v in f:
            key = find((int(v), fi))
            if key not in ids:
                ids[key] = len(newV); newV.append(V[v]); skins.append(vs[v])
            tri.append(ids[key])
        NF.append(tri)
    return np.array(newV), np.array(NF), skins


def save(path, m, V, F, colors, skins, prios):
    mm = dict(m); mm['V'] = np.asarray(V); mm['F'] = np.asarray(F)
    mm['vertex_skins'] = list(skins) if skins is not None else None
    mm['priorities'] = list(prios); mm['render_types'] = None; mm['face_skins'] = None
    mm['alpha'] = m.get('alpha'); mm['depth_bias'] = None
    IL.save_bin(path, mm, vertex_skins=mm['vertex_skins'], face_skins=None, priorities=mm['priorities'], colors=list(colors))


BORDER_DEG, FOLD_DEG = 15.0, 40.0


def select_edges(m, rl, piece):
    """edges to bevel and their class: 'border' (two different roles, not both recess, dihedral >= 15) -> concept
    edging; 'fold' (same role, convex, dihedral >= 40) -> steel glint (helm blades: gold, as the concept)."""
    V = np.array(m['vertices'], np.int64); F = np.array(m['faces'], np.int64)
    nn, _ = face_normals(V, F); cen = V[F].mean(1)
    emap = {}
    for fi, f in enumerate(F):
        for k in range(3):
            a, b = int(f[k]), int(f[(k + 1) % 3])
            emap.setdefault((min(a, b), max(a, b)), []).append(fi)
    out = []
    for (a, b), fs in emap.items():
        if len(fs) != 2:
            continue
        f, g = fs
        if is_keep(m['colors'][f]) or is_keep(m['colors'][g]):
            continue
        dih = math.degrees(math.acos(max(-1, min(1, float(nn[f] @ nn[g])))))
        convex = float((cen[g] - cen[f]) @ nn[f]) < 0
        rf, rg = rl[f], rl[g]
        low = RECESS_ROLES | UNDER_ROLES
        if rf != rg and not (rf in low and rg in low) and dih >= BORDER_DEG:
            # plate meeting the dark under-layer = the plate's outer edge -> gold edging (concept);
            # plate meeting plate = a lame / plate seam -> steel glint
            out.append((a, b, 'border' if (rf in low or rg in low or rf in GOLD_ROLES or rg in GOLD_ROLES) else 'fold'))
        elif rf == rg and convex and dih >= FOLD_DEG and rf not in RECESS_ROLES:
            out.append((a, b, 'helmgold' if piece == 'helm' and rf in ('temple_blade', 'temple_spur', 'shell') else 'fold'))
    return out


def bevel(m, tag, sel):
    V = np.array(m['vertices'], float); F = np.array(m['faces'])
    pr = m.get('priorities') or [m.get('priority', 0) or 0] * len(F)
    d = dict(V=V.tolist(), F=F.tolist(), color=list(m['colors']), prio=list(pr), skin=list(m.get('vertex_skins') or [0] * len(V)), edges=[[a, b] for a, b, _ in sel])
    i, o = WORK / f'bevel-{tag}-in.json', WORK / f'bevel-{tag}-out.json'
    i.write_text(json.dumps(d))
    r = subprocess.run([BLENDER, '-b', '--factory-startup', '-P', str(HERE / 'bl_bevel.py'), '--', str(i), str(o),
                        str(BEVEL_DEG), str(BEVEL_OFF)], capture_output=True, text=True)
    line = [x for x in r.stdout.splitlines() if x.startswith('BEVEL')]
    if r.returncode or not line:
        raise RuntimeError(r.stdout[-3000:] + r.stderr[-3000:])
    out = json.loads(o.read_text())
    Vf = np.array(out['V'])
    Vn = np.rint(Vf).astype(np.int64)
    # bone labels: every output vertex takes the label of the nearest ORIGINAL vertex (bevel offsets each new
    # vertex <= 1.5 u along a face from the corner it was cut from; Blender does not carry int labels reliably)
    from scipy.spatial import cKDTree
    skin0 = np.array(m.get('vertex_skins') or [0] * len(V))
    out['skin'] = skin0[cKDTree(V).query(Vf)[1]].tolist()
    Fn = np.array(out['F'], np.int64)
    # merge vertices that rounding made coincident only when they came from the same original corner is not
    # knowable here; drop faces that rounding made degenerate (zero area) instead.
    _, ar = face_normals(Vn, Fn)
    ok = ar > 0
    return Vn, Fn[ok], np.array(out['color'])[ok], np.array(out['prio'])[ok], out['skin'], np.array(out['src'])[ok], \
        dict(selected=dict((c, sum(1 for *_, k in sel if k == c)) for c in ('border', 'fold', 'helmgold')),
             bevelled_edges=out['bevelled_edges'], faces_before=len(F), faces_after=int(ok.sum()),
             degenerate_dropped=int((~ok).sum()), blender=line[0])


def strip_paint(V0, sel, V, F, colors, src):
    """D: each new bevel face takes the class of the nearest bevelled source edge: border -> gold edging,
    fold -> steel glint, helm blade/crest fold -> gold."""
    A = np.array([V0[a] for a, b, _ in sel], float); Bp = np.array([V0[b] for a, b, _ in sel], float)
    cls = [c for *_, c in sel]
    out = list(colors); stats = dict(border=0, fold=0, helmgold=0)
    cen = V[F].mean(1).astype(float)
    for fi in np.nonzero(src < 0)[0]:
        p = cen[fi]; d = Bp - A
        t = np.clip(((p - A) * d).sum(1) / np.maximum((d * d).sum(1), 1e-9), 0, 1)
        k = int(np.argmin(np.linalg.norm(A + t[:, None] * d - p, axis=1)))
        out[fi] = {'border': GOLD, 'fold': RIM, 'helmgold': GOLD}[cls[k]]; stats[cls[k]] += 1
    return out, stats


def main():
    if VAR.exists():
        shutil.rmtree(VAR)
    for v in ('A', 'B', 'B2', 'B3', 'C', 'D'):
        (VAR / v).mkdir(parents=True)
    log = {}
    for piece in PIECES:
        src = OBS / f'male-{piece}.bin'
        data = src.read_bytes()
        m = bin_part(src)
        m['V'] = np.array(m['vertices']); m['F'] = np.array(m['faces'])
        rl = roles(piece)
        pr = m.get('priorities') or [m.get('priority', 0) or 0] * len(m['faces'])
        shutil.copyfile(src, VAR / 'A' / f'male-{piece}.bin')
        # B
        Vb, Fb, sk = split_normals(m)
        save(VAR / 'B' / f'male-{piece}.bin', m, Vb, Fb, m['colors'], sk if m.get('vertex_skins') else None, pr)
        # B3: flat shading (render type 1, survives Model::combine) on every face touching a >= 35 deg edge
        Vb_ = np.array(m['vertices']); Fb_ = np.array(m['faces']); nb_, _ = face_normals(Vb_, Fb_)
        em = {}
        for fi, f in enumerate(Fb_):
            for q in range(3):
                a_, b_ = int(f[q]), int(f[(q + 1) % 3]); em.setdefault((min(a_, b_), max(a_, b_)), []).append(fi)
        flat = np.zeros(len(Fb_), int)
        for fs in em.values():
            if len(fs) == 2 and float(nb_[fs[0]] @ nb_[fs[1]]) <= math.cos(math.radians(SPLIT_DEG)):
                flat[fs] = 1
        mm = dict(m); mm['render_types'] = flat.tolist(); mm['face_skins'] = None; mm['depth_bias'] = None
        IL.save_bin(VAR / 'B3' / f'male-{piece}.bin', mm, face_skins=None, priorities=list(pr))
        # C
        cc = paint_c(m['colors'], rl)
        write_patched(data, cc, VAR / 'C' / f'male-{piece}.bin')
        # B2 / D
        sel = select_edges(m, rl, piece)
        Vn, Fn, col, prn, skn, srcn, info = bevel(m, piece, sel)
        sk2 = skn if m.get('vertex_skins') else None
        save(VAR / 'B2' / f'male-{piece}.bin', m, Vn, Fn, col, sk2, prn)
        base = [cc[s] if s >= 0 else col[i] for i, s in enumerate(srcn)]
        dcol, st = strip_paint(np.array(m['vertices']), sel, Vn, Fn, base, srcn)
        save(VAR / 'D' / f'male-{piece}.bin', m, Vn, Fn, dcol, sk2, prn)
        log[piece] = dict(flat_faces_B3=int(flat.sum()), split_vertices=dict(before=len(m['vertices']), after=len(Vb)), bevel=info, strip_paint=st,
                          C_colours=sorted(set(cc)))
        print(piece, log[piece], flush=True)
    # ground helm: split normals survive there (no Model::combine for a single-part ground model)
    g = bin_part(OBS / 'ground-helm.bin'); g['V'] = np.array(g['vertices']); g['F'] = np.array(g['faces'])
    Vg, Fg, _ = split_normals(g)
    gp = g.get('priorities') or [g.get('priority', 0) or 0] * len(g['faces'])
    save(VAR / 'B' / 'ground-helm.bin', g, Vg, Fg, g['colors'], None, gp)
    shutil.copyfile(OBS / 'ground-helm.bin', VAR / 'A' / 'ground-helm.bin')
    jdump(log, DATA / 'ablation-build.json')


if __name__ == '__main__':
    main()
