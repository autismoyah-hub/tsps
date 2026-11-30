"""ai3d_crisp_osrs.py -- TRELLIS.2 .glb master -> crisp, seam-locked, Jagex-style HSL OSRS mesh.  STATUS: UNTESTED
(research track P1, A-035; owner judgment of the rendered result is the only acceptance).

Stages (each writes an .npz in the work folder so any stage can be re-run alone):
  dense   load the raw .glb, convert to the native frame (x, -z, y), weld, keep the shells the config names,
          repair to a closed 2-manifold WITHOUT voxels or dilation (thin wings keep their real thickness),
          sample the embedded baseColor / metallicRoughness textures onto every dense face (7 barycentric taps).
  bake    Blender: per-vertex ambient occlusion (hemisphere rays) and per-face exterior visibility (fins).
  segment per-face unary costs from texture colour + config spatial rules -> Potts mean-field MRF on the dense
          mesh with crease-aware edge weights (boundaries prefer to sit on real geometric creases), island cleanup,
          optional tonal sub-labels (AO / convexity steps) for the procedural paint.
  fair    surface-constrained fairing of every label-boundary polyline on the dense mesh (tangential smoothing
          of boundary vertices along their polyline, projected back to the raw surface).
  reduce  hard seam-locked QEM (N5 qem.decimate, features locked, boundary quadrics) + normal-coherence relaxation
          of interior vertices (projected back onto the dense surface).
  paint   'proc' (P1-B: material base + baked AO / convexity steps) or 'tex' (P1-C: TRELLIS baseColor remapped into
          the per-material Jagex gamut and quantised).
Everything material-specific lives in a config dict (VALKYRION below); a new boss gets a new config.
"""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import json, math, sys, subprocess, time
from pathlib import Path
import numpy as np
import trimesh
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix, csr_matrix, diags
from scipy.sparse.csgraph import connected_components

HERE = Path(__file__).resolve().parent
B = HERE.parent
N5 = B / 'research-npc-n5-ai3d-to-osrs'
sys.path[:0] = [str(N5), str(B / 'research-bosses')]
import repair as N5repair
import n5lib as lib

BLENDER = _AP.fix(r'<BLENDER>')
PY = _AP.fix(r'<PYTHON>')


def log(*a):
    print(time.strftime('%H:%M:%S'), *a, flush=True)


# ------------------------------------------------------------------ geometry helpers
def face_geom(V, F):
    return lib.face_geom(V, F)


def vertex_normals(V, F):
    c, n, a = face_geom(V, F)
    vn = np.zeros_like(V)
    for k in range(3):
        np.add.at(vn, F[:, k], n * a[:, None])
    return vn / np.maximum(np.linalg.norm(vn, axis=1), 1e-12)[:, None]


def edges_unique(F):
    e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1)
    return np.unique(e, axis=0)


def vertex_adjacency(F, n):
    e = edges_unique(F)
    A = coo_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(n, n)).tocsr()
    return A


def face_adjacency(F):
    """(fa, fb, ea, eb): face pairs sharing an edge and the shared edge's vertices."""
    return lib.face_adjacency(F)


# ------------------------------------------------------------------ stage: dense
def _sample_tex(img, uv):
    return lib.bilinear(img, uv)


def load_dense(glb, shells_min_faces=300, keep='all', do_repair=True):
    """Raw master -> closed dense mesh in the native frame + per-face texture samples. No voxels, no dilation."""
    m = trimesh.load(glb, force='mesh', process=False)
    v = m.vertices[:, [0, 2, 1]] * [1, -1, 1]
    f = m.faces
    mat = m.visual.material
    base = np.asarray(mat.baseColorTexture.convert('RGB'), np.float32) / 255
    mr = np.asarray(mat.metallicRoughnessTexture.convert('RGB'), np.float32) / 255 if mat.metallicRoughnessTexture is not None else None
    uv = m.visual.uv
    bary = np.array([[1/3, 1/3, 1/3], [.6, .2, .2], [.2, .6, .2], [.2, .2, .6], [.45, .45, .1], [.1, .45, .45], [.45, .1, .45]])
    fuv = uv[f]                                    # (F,3,2)
    taps = np.einsum('kj,fjd->fkd', bary, fuv)     # (F,7,2)
    col = _sample_tex(base, taps.reshape(-1, 2)).reshape(len(f), 7, 3)
    col_lin = (col ** 2.2).mean(1) ** (1 / 2.2)    # average in linear light
    met = _sample_tex(mr, taps.reshape(-1, 2)).reshape(len(f), 7, 3).mean(1) if mr is not None else np.zeros((len(f), 3))
    vu, ids = np.unique(v.round(5), axis=0, return_inverse=True)
    ids = ids.reshape(-1); f = ids[f]
    a = trimesh.Trimesh(vu, f, process=False)
    good = a.nondegenerate_faces() & a.unique_faces()
    f, col_lin, met = f[good], col_lin[good], met[good]
    lab = N5repair._shell_labels(f, len(vu)); cnt = np.bincount(lab)
    keepmask = cnt[lab] >= shells_min_faces if keep == 'all' else lab == cnt.argmax()
    f, col_lin, met = f[keepmask], col_lin[keepmask], met[keepmask]
    shell_sizes = sorted(np.bincount(N5repair._shell_labels(f, len(vu)))[np.bincount(N5repair._shell_labels(f, len(vu))) > 0].tolist(), reverse=True)
    c0 = vu[f].mean(1)
    if not do_repair:
        used = np.unique(f); remap = -np.ones(len(vu), int); remap[used] = np.arange(len(used))
        return vu[used], remap[f], col_lin, met, dict(shells_kept=shell_sizes)
    V, F, src, rlog = N5repair.repair(vu, f, min_faces=0)
    # filled faces (src -1) take the colour of the nearest original face
    C = np.zeros((len(F), 3)); M = np.zeros((len(F), 3))
    ok = src >= 0
    C[ok] = col_lin[src[ok]]; M[ok] = met[src[ok]]
    if (~ok).any():
        q = cKDTree(c0).query(V[F[~ok]].mean(1))[1]
        C[~ok] = col_lin[q]; M[~ok] = met[q]
    # drop zero-area faces left by repair fills (they would poison normals)
    rlog['shells_kept'] = shell_sizes
    return V, F, C, M, rlog


# ------------------------------------------------------------------ stage: bake (Blender)
BAKE_SCRIPT = r"""
import bpy, sys, numpy as np, math
from mathutils.bvhtree import BVHTree
from mathutils import Vector
mode, src, dst, maxd, nray = sys.argv[sys.argv.index('--')+1:]
maxd=float(maxd); nray=int(nray)
d=np.load(src); V=d['V']; F=d['F']; VN=d['VN']; FN=d['FN']; FC=d['FC']
tree=BVHTree.FromPolygons(V.tolist(), F.tolist(), all_triangles=True)
rng=np.random.default_rng(7)
u=rng.random((nray,2)); r=np.sqrt(u[:,0]); t=2*math.pi*u[:,1]
H=np.stack([r*np.cos(t), r*np.sin(t), np.sqrt(1-u[:,0])],1)      # cosine-weighted hemisphere
def frame(n):
    a=np.array([1.,0,0]) if abs(n[0])<.9 else np.array([0,1.,0])
    t1=np.cross(n,a); t1/=np.linalg.norm(t1); return t1, np.cross(n,t1)
if mode in ('esc','esc2'):
    # a face is exterior if ANY hemisphere ray from it escapes to infinity (closed cavities never escape)
    scale=float(np.linalg.norm(V.max(0)-V.min(0)))
    esc=np.zeros(len(F),np.int32)
    for i,(p,n) in enumerate(zip(FC,FN)):
        t1,t2=frame(n); dirs=H[:,:1]*t1+H[:,1:2]*t2+H[:,2:]*n
        if mode=='esc2': dirs=np.concatenate([dirs,-dirs]).reshape(2,-1,3).transpose(1,0,2).reshape(-1,3)   # both sides: winding-agnostic
        for dd in dirs:
            o=Vector(p+dd*maxd)
            loc,_,_,_=tree.ray_cast(o, Vector(dd), scale*4)
            if loc is None:
                esc[i]+=1
                if esc[i]>=3: break
    np.savez(dst, ESC=esc)
else:
    ao=np.zeros(len(V))
    for i,(p,n) in enumerate(zip(V,VN)):
        t1,t2=frame(n); dirs=H[:,:1]*t1+H[:,1:2]*t2+H[:,2:]*n
        o=Vector(p+n*maxd*.004); hit=0
        for dd in dirs:
            loc,_,_,_=tree.ray_cast(o, Vector(dd), maxd)
            if loc is not None: hit+=1
        ao[i]=hit/nray
    np.savez(dst, AO=ao)
"""


def bake(mode, V, F, npz_out, maxd=0.05, nray=40):
    """mode 'esc': maxd is the ray start offset (skips coplanar duplicate sheets); mode 'ao': maxd is the AO radius."""
    c, n, a = face_geom(V, F)
    tmp = Path(npz_out).with_suffix('.in.npz')
    np.savez(tmp, V=V, F=F, VN=vertex_normals(V, F), FN=n, FC=c)
    script = Path(npz_out).with_suffix('.bake.py'); script.write_text(BAKE_SCRIPT)
    r = subprocess.run([BLENDER, '-b', '--python-exit-code', '1', '-P', str(script), '--', mode, str(tmp), str(npz_out), str(maxd), str(nray)],
                       capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stdout[-3000:] + r.stderr[-3000:])
    tmp.unlink(); script.unlink()
    return dict(np.load(npz_out))


def orient_outward(V, F):
    """BFS-propagate a consistent winding across manifold edges, then flip each component so its normals point away
    from the component centroid on (area-weighted) average.  Works on open meshes; no networkx."""
    from collections import deque
    F = F.copy(); nF = len(F)
    em = {}
    for i, f in enumerate(F):
        for k in range(3):
            a, b = int(f[k]), int(f[(k + 1) % 3]); em.setdefault((min(a, b), max(a, b)), []).append(i)
    nbr = [[] for _ in range(nF)]
    for (a, b), fs in em.items():
        if len(fs) == 2:
            nbr[fs[0]].append((fs[1], a, b)); nbr[fs[1]].append((fs[0], a, b))
    def has(f, a, b):
        return any(int(f[k]) == a and int(f[(k + 1) % 3]) == b for k in range(3))
    seen = np.zeros(nF, bool); comp = -np.ones(nF, int); flipped = 0; cid = 0
    for s0 in range(nF):
        if seen[s0]: continue
        seen[s0] = True; comp[s0] = cid; q = deque([s0])
        while q:
            i = q.popleft()
            for j, a, b in nbr[i]:
                if seen[j]: continue
                # consistent iff the shared edge runs opposite ways in i and j
                if has(F[i], a, b) == has(F[j], a, b):
                    F[j] = F[j][::-1]; flipped += 1
                seen[j] = True; comp[j] = cid; q.append(j)
        cid += 1
    c, n, a = face_geom(V, F)
    for k in range(cid):
        idx = comp == k
        cen = (c[idx] * a[idx, None]).sum(0) / max(a[idx].sum(), 1e-12)
        if ((n[idx] * (c[idx] - cen)).sum(1) * a[idx]).sum() < 0:
            F[idx] = F[idx][:, ::-1]; flipped += int(idx.sum())
    return F, flipped


def strip_inner_walls(V, F, attrs, esc, min_island_faces=60, min_esc=1, cap=True):
    """TRELLIS.2 masters are double-walled hollow skins.  Delete the enclosed inner wall (faces from which no ray
    escapes), keeping small never-escaping islands inside exterior regions (deep crevices) and dropping small
    escaping islands inside the cavity (noise); then cap each opening with a centroid fan (N5 repair) so the
    part stays closed.  Returns V, F, attrs, log."""
    ext = esc >= min_esc
    fa, fb, ea, eb = face_adjacency(F)
    for flip_to, cls in ((True, ~ext), (False, ext)):
        same = cls[fa] & cls[fb]
        g = coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(len(F), len(F)))
        nc, comp = connected_components(g, directed=False)
        size = np.bincount(comp, minlength=nc)
        small = cls & (size[comp] < min_island_faces)
        ext[small] = flip_to
    keep = ext
    F2 = F[keep]; A2 = [a[keep] for a in attrs]
    c0 = V[F2].mean(1)
    if cap:
        V3, F3, src, rlog = N5repair.repair(V, F2, min_faces=20, rounds=6)
    else:   # open result: only drop faces on non-manifold edges and tiny shells, no hole fans
        lab0 = N5repair._shell_labels(F2, len(V)); okf = np.bincount(lab0)[lab0] >= 20
        u, fe, cnt = N5repair._edge_counts(F2); okf &= ~(cnt[fe] > 2).any(1)
        src = np.flatnonzero(okf); F3 = F2[okf]
        used = np.unique(F3); remap = -np.ones(len(V), int); remap[used] = np.arange(len(used)); V3 = V[used]; F3 = remap[F3]
        rlog = {}
    out = []
    for a in A2:
        b = np.zeros((len(F3),) + a.shape[1:]); ok = src >= 0; b[ok] = a[src[ok]]
        if (~ok).any():
            b[~ok] = a[cKDTree(c0).query(V3[F3[~ok]].mean(1))[1]]
        out.append(b)
    F3, flipped = orient_outward(V3, F3)
    rlog.update(inner_removed=int((~keep).sum()), kept=int(keep.sum()), cap_faces=int((src < 0).sum()), rewound=flipped)
    return V3, F3, out, rlog, (src < 0)


# ------------------------------------------------------------------ dense features
def convexity(V, F, radius):
    """signed mean-curvature proxy at a metric scale: n . (p - centroid of the surface within radius) / radius.
    > 0 convex ridge (bevel crest), < 0 concave crevice."""
    VN = vertex_normals(V, F)
    tree = cKDTree(V)
    out = np.zeros(len(V))
    nb = tree.query_ball_point(V, radius)
    for i, idx in enumerate(nb):
        if len(idx) < 4:
            continue
        out[i] = VN[i] @ (V[i] - V[idx].mean(0)) / radius
    return out


def dihedral(V, F):
    fa, fb, ea, eb = face_adjacency(F)
    c, n, a = face_geom(V, F)
    cosang = np.clip((n[fa] * n[fb]).sum(1), -1, 1)
    ang = np.degrees(np.arccos(cosang))
    # convex/concave sign: other face's opposite vertex relative to this face plane
    return fa, fb, ea, eb, ang


def srgb_lab(rgb):
    return lib.srgb_to_lab(np.clip(rgb, 0, 1).astype(np.float32))


# ------------------------------------------------------------------ stage: segment (Potts mean-field MRF)
def mrf_segment(V, F, unary, lam=2.0, crease_deg=28.0, crease_w=0.25, iters=30, init=None):
    """mean-field Potts on the face graph.  unary (F, K): cost (lower = better).
    pairwise weight per shared edge = lam * edge_length / mean_edge * (crease_w if dihedral >= crease_deg else 1),
    so a label boundary is cheap along a real crease and expensive across a smooth plate."""
    fa, fb, ea, eb, ang = dihedral(V, F)
    L = np.linalg.norm(V[ea] - V[eb], axis=1); L = L / L.mean()
    w = lam * L * np.where(ang >= crease_deg, crease_w, 1.0)
    nF, K = unary.shape
    W = coo_matrix((np.r_[w, w], (np.r_[fa, fb], np.r_[fb, fa])), shape=(nF, nF)).tocsr()
    Q = np.exp(-(unary - unary.min(1, keepdims=True)))
    Q /= Q.sum(1, keepdims=True)
    if init is not None:
        Q = 0.5 * Q + 0.5 * np.eye(K)[init]
    for it in range(iters):
        msg = W @ Q                          # sum_j w_ij Q_j(k)
        E = unary - msg                      # Potts: cost w_ij * [l_i != l_j] = const - w_ij [l_i == l_j]
        E -= E.min(1, keepdims=True)
        Q = np.exp(-E); Q /= Q.sum(1, keepdims=True)
    lab = Q.argmax(1)
    # ICM polish (hard labels)
    for it in range(8):
        onehot = np.eye(K)[lab]
        E = unary - W @ onehot
        new = E.argmin(1)
        if (new == lab).all():
            break
        lab = new
    return lab


def island_cleanup(V, F, lab, K, min_area, keep_small=(), small_frac=0.25):
    return lib.smooth_labels(V, F, lab, K, iters=0, min_area=min_area, keep_small=keep_small, small_frac=small_frac)


# ------------------------------------------------------------------ stage: fair (boundary polylines on the dense mesh)
def boundary_structure(F, lab):
    fa, fb, ea, eb = face_adjacency(F)
    d = lab[fa] != lab[fb]
    be = np.stack([ea[d], eb[d]], 1)                 # boundary edges
    nV = F.max() + 1
    deg = np.bincount(be.ravel(), minlength=nV)
    # number of distinct labels around each vertex
    vl = {}
    for k in range(3):
        for v, l in zip(F[:, k], lab):
            vl.setdefault(int(v), set()).add(int(l))
    nlab = np.zeros(nV, int)
    for v, s in vl.items():
        nlab[v] = len(s)
    return be, deg, nlab


def fair_boundaries(V, F, lab, iters=12, step=0.5, project=True):
    """Move only boundary vertices of degree 2 (not junctions) toward the midpoint of their two boundary
    neighbours, then project back onto the original dense surface. Faces that would flip are left alone."""
    V = V.copy(); V0 = V.copy(); F0 = F.copy()
    be, deg, nlab = boundary_structure(F, lab)
    nb = {}
    for a, b in be:
        nb.setdefault(int(a), []).append(int(b)); nb.setdefault(int(b), []).append(int(a))
    movable = np.array([v for v, n in nb.items() if len(n) == 2 and nlab[v] == 2], int)
    if len(movable) == 0:
        return V, dict(moved=0)
    P = np.array([nb[v] for v in movable])
    surf = SurfaceProjector(V0, F0)
    c, n0, _ = face_geom(V, F)
    vf = [[] for _ in range(len(V))]
    for i, f in enumerate(F):
        for x in f:
            vf[x].append(i)
    for it in range(iters):
        target = V[P].mean(1)
        newp = V[movable] + step * (target - V[movable])
        if project:
            newp = surf(newp)
        # flip guard per vertex
        old = V[movable].copy(); V[movable] = newp
        fl = np.unique(np.concatenate([vf[v] for v in movable]))
        cc, nn, aa = face_geom(V, F[fl])
        bad = ((nn * n0[fl]).sum(1) < 0.2) | (aa < 1e-12)
        if bad.any():
            badv = np.isin(movable, F[fl[bad]].ravel())
            V[movable[badv]] = old[badv]
    return V, dict(moved=int(len(movable)))


# ------------------------------------------------------------------ seam metrics (dense or low)
def seam_metrics(V, F, lab, scale=1.0):
    """sawtooth index of label-boundary polylines: mean |turning angle| (deg) at boundary vertices of degree 2,
    share of them turning > 50 deg, and length ratio polyline / 3-point-smoothed polyline - 1."""
    be, deg, nlab = boundary_structure(F, lab)
    nb = {}
    for a, b in be:
        nb.setdefault(int(a), []).append(int(b)); nb.setdefault(int(b), []).append(int(a))
    turns = []
    for v, n in nb.items():
        if len(n) != 2:
            continue
        a = V[n[0]] - V[v]; b = V[n[1]] - V[v]
        la, lb = np.linalg.norm(a), np.linalg.norm(b)
        if la == 0 or lb == 0:
            continue
        turns.append(180 - math.degrees(math.acos(np.clip(a @ b / la / lb, -1, 1))))
    turns = np.array(turns) if turns else np.zeros(1)
    L = np.linalg.norm(V[be[:, 0]] - V[be[:, 1]], axis=1).sum() * scale if len(be) else 0.0
    return dict(boundary_edges=int(len(be)), boundary_length=float(L), mean_turn_deg=float(turns.mean()),
                zigzag_share=float((turns > 50).mean()), p90_turn_deg=float(np.percentile(turns, 90)))


# ------------------------------------------------------------------ stage: reduce (hard seam-locked QEM)
def seam_locked_qem(V, F, lab, target, sharp_deg=34, beta=0.02, qmin=0.06, qpen=0.6, boundary_w=60.0, sharp_w=6.0, verbose=False):
    import importlib.util
    spec = importlib.util.spec_from_file_location('qem', N5 / 'qem.py'); qem = importlib.util.module_from_spec(spec); spec.loader.exec_module(qem)
    Vo, Fo, Lo, info = qem.decimate(V, F, lab, target, boundary_w=boundary_w, sharp_deg=sharp_deg, sharp_w=sharp_w,
                                    beta=beta, qmin=qmin, qpen=qpen, lock_features=True, verbose=verbose)
    info.pop('vweight', None); info.pop('trace', None)
    return Vo, Fo, Lo, info


def relax_interior(V, F, lab, dense_V, dense_F, iters=6, step=0.35, keep=None):
    """Normal-coherence relaxation: interior (non-boundary) vertices move tangentially toward their 1-ring centroid
    and are projected back onto the dense surface, which removes the QEM 'crumpled foil' jitter without moving
    seams or silhouette creases (vertices on dihedral >= 40 deg edges are kept)."""
    V = V.copy()
    surf = SurfaceProjector(dense_V, dense_F)
    be, deg, nlab = boundary_structure(F, lab)
    fa, fb, ea, eb, ang = dihedral(V, F)
    fixed = np.zeros(len(V), bool); fixed[be.ravel()] = True
    fixed[ea[ang >= 40]] = True; fixed[eb[ang >= 40]] = True
    if keep is not None:
        fixed |= keep
    A = vertex_adjacency(F, len(V))
    deg_ = np.asarray(A.sum(1)).ravel()
    mov = np.flatnonzero(~fixed)
    c, n0, _ = face_geom(V, F)
    vf = [[] for _ in range(len(V))]
    for i, f in enumerate(F):
        for x in f:
            vf[x].append(i)
    for it in range(iters):
        VN = vertex_normals(V, F)
        cen = (A @ V) / np.maximum(deg_, 1)[:, None]
        d = cen - V
        d -= (d * VN).sum(1, keepdims=True) * VN          # tangential only
        newp = V[mov] + step * d[mov]
        newp = surf(newp)
        old = V[mov].copy(); V[mov] = newp
        cc, nn, aa = face_geom(V, F)
        bad = ((nn * n0).sum(1) < 0.5) | (aa < 1e-12)
        if bad.any():
            bv = np.isin(mov, F[bad].ravel()); V[mov[bv]] = old[bv]
    return V


# ------------------------------------------------------------------ transfer dense -> low per-face attributes
def dense_to_low(dense_V, dense_F, attrs, low_V, low_F, low_lab=None, dense_lab=None, k=8):
    """area-weighted average of dense per-face attributes over the dense faces nearest each low face's sample points,
    restricted to dense faces with the same label when labels are given."""
    dc, dn, da = face_geom(dense_V, dense_F)
    lc, ln, la = face_geom(low_V, low_F)
    bary = np.array([[1/3, 1/3, 1/3], [.6, .2, .2], [.2, .6, .2], [.2, .2, .6]])
    pts = np.einsum('kj,fjd->fkd', bary, low_V[low_F]).reshape(-1, 3)
    out = []
    if dense_lab is None:
        tree = cKDTree(dc); dist, idx = tree.query(pts, k=k)
        w = da[idx] / np.maximum(dist, 1e-6)
        for A in attrs:
            vals = (A[idx] * (w[..., None] if A.ndim > 1 else w)).sum(1) / (w.sum(1)[:, None] if A.ndim > 1 else w.sum(1))
            out.append(vals.reshape(len(low_F), 4, *A.shape[1:]).mean(1))
        return out
    res = [np.zeros((len(low_F),) + A.shape[1:]) for A in attrs]
    for l in np.unique(low_lab):
        sel = np.flatnonzero(low_lab == l)
        dsel = np.flatnonzero(dense_lab == l)
        if len(dsel) == 0:
            dsel = np.arange(len(dense_F))
        tree = cKDTree(dc[dsel])
        p = np.einsum('kj,fjd->fkd', bary, low_V[low_F[sel]]).reshape(-1, 3)
        dist, idx = tree.query(p, k=min(k, len(dsel)))
        idx = dsel[idx]
        w = da[idx] / np.maximum(dist, 1e-6)
        for j, A in enumerate(attrs):
            if A.ndim > 1:
                vals = (A[idx] * w[..., None]).sum(1) / w.sum(1)[:, None]
            else:
                vals = (A[idx] * w).sum(1) / w.sum(1)
            res[j][sel] = vals.reshape(len(sel), 4, *A.shape[1:]).mean(1)
    return res


# ------------------------------------------------------------------ HSL
def pack(h, s, l):
    return (np.asarray(h, int) << 10) | (np.asarray(s, int) << 7) | np.clip(np.asarray(l, int), 0, 127)


def unpack(c):
    c = np.asarray(c)
    return (c >> 10) & 63, (c >> 7) & 7, c & 127


# ------------------------------------------------------------------ surface distance on the face graph
def face_distance(V, F, seeds, allowed=None, maxd=np.inf):
    """Dijkstra over face centroids (edge-adjacent faces) from seed faces; returns distance per face (inf if not
    reached).  allowed: bool mask of faces the front may pass through."""
    from scipy.sparse.csgraph import dijkstra
    fa, fb, ea, eb = face_adjacency(F)
    c, n, a = face_geom(V, F)
    w = np.linalg.norm(c[fa] - c[fb], axis=1) + 1e-9
    if allowed is not None:
        ok = (allowed[fa] | seeds[fa]) & (allowed[fb] | seeds[fb]); fa, fb, w = fa[ok], fb[ok], w[ok]
    nF = len(F)
    G = csr_matrix((np.r_[w, w], (np.r_[fa, fb], np.r_[fb, fa])), shape=(nF + 1, nF + 1)).tolil()
    s = np.flatnonzero(seeds)
    G[nF, s] = 1e-9; G = G.tocsr()
    d = dijkstra(G, directed=True, indices=nF, limit=maxd)
    return d[:nF]


# ------------------------------------------------------------------ closest point on a triangle mesh (no rtree)
def _closest_on_tri(P, A, Bv, Cv):
    """vectorised Ericson closest point on triangle ABC for each row."""
    ab = Bv - A; ac = Cv - A; ap = P - A
    d1 = (ab * ap).sum(-1); d2 = (ac * ap).sum(-1)
    bp = P - Bv; d3 = (ab * bp).sum(-1); d4 = (ac * bp).sum(-1)
    cp = P - Cv; d5 = (ab * cp).sum(-1); d6 = (ac * cp).sum(-1)
    va = d3 * d6 - d5 * d4; vb = d5 * d2 - d1 * d6; vc = d1 * d4 - d3 * d2
    denom = np.where(va + vb + vc == 0, 1e-30, va + vb + vc)
    v = vb / denom; w = vc / denom
    res = A + ab * v[..., None] + ac * w[..., None]
    # edge / vertex regions
    m = (d1 <= 0) & (d2 <= 0); res[m] = A[m]
    m2 = (d3 >= 0) & (d4 <= d3); res[m2 & ~m] = Bv[m2 & ~m]; m |= m2
    m3 = (d6 >= 0) & (d5 <= d6); res[m3 & ~m] = Cv[m3 & ~m]; m |= m3
    t = d1 / np.where(d1 - d3 == 0, 1e-30, d1 - d3); m4 = (vc <= 0) & (d1 >= 0) & (d3 <= 0) & ~m
    res[m4] = (A + ab * t[..., None])[m4]; m |= m4
    t = d2 / np.where(d2 - d6 == 0, 1e-30, d2 - d6); m5 = (vb <= 0) & (d2 >= 0) & (d6 <= 0) & ~m
    res[m5] = (A + ac * t[..., None])[m5]; m |= m5
    t = (d4 - d3) / np.where((d4 - d3) + (d5 - d6) == 0, 1e-30, (d4 - d3) + (d5 - d6)); m6 = (va <= 0) & ((d4 - d3) >= 0) & ((d5 - d6) >= 0) & ~m
    res[m6] = (Bv + (Cv - Bv) * t[..., None])[m6]
    return res


class SurfaceProjector:
    def __init__(self, V, F, k=24):
        self.V, self.F, self.k = V, F, k
        self.tree = cKDTree(V[F].mean(1))

    def __call__(self, P, return_face=False):
        P = np.asarray(P, float)
        _, idx = self.tree.query(P, k=self.k)
        T = self.V[self.F[idx]]                       # (n,k,3,3)
        Q = _closest_on_tri(np.repeat(P[:, None], self.k, 1), T[..., 0, :], T[..., 1, :], T[..., 2, :])
        d = np.linalg.norm(Q - P[:, None], axis=-1); j = d.argmin(1)
        out = Q[np.arange(len(P)), j]
        return (out, idx[np.arange(len(P)), j]) if return_face else out


def sawtooth(V, F, lab, thr=30.0):
    """zig-zag index of colour seams: share of adjacent seam-vertex pairs whose turns are both > thr degrees and of
    opposite sign about the surface normal (a 'Z' step = sawtooth).  Smooth curves and real corners turn one way."""
    be, deg, nlab = boundary_structure(F, lab)
    VN = vertex_normals(V, F)
    nb = {}
    for a, b in be:
        nb.setdefault(int(a), []).append(int(b)); nb.setdefault(int(b), []).append(int(a))
    turn = {}
    for v, n in nb.items():
        if len(n) != 2: continue
        a = V[v] - V[n[0]]; b = V[n[1]] - V[v]
        la, lb = np.linalg.norm(a), np.linalg.norm(b)
        if la == 0 or lb == 0: continue
        ang = math.degrees(math.acos(np.clip(a @ b / la / lb, -1, 1)))
        turn[v] = ang * np.sign(np.cross(a, b) @ VN[v])
    pairs = z = 0
    for a, b in be:
        a, b = int(a), int(b)
        if a in turn and b in turn:
            pairs += 1
            if abs(turn[a]) > thr and abs(turn[b]) > thr and turn[a] * turn[b] < 0: z += 1
    return dict(seam_pairs=pairs, sawtooth_share=z / max(pairs, 1))


# ------------------------------------------------------------------ closed shell for hollow masters (buckler-type)
def voxel_closed_shell(V, F, pitch, dil=2.1, smooth=.9):
    """N7 solid.py surface extraction (dilate -> fill -> signed field -> dual contouring), used ONLY to get a closed
    topology for parts with large hollow rims.  Bloat is removed afterwards by projecting onto the true exterior."""
    from scipy import ndimage as nd
    m = trimesh.Trimesh(V, F, process=False)
    vox = m.voxelized(pitch); pad = 7; grid = np.pad(vox.matrix, pad)
    d0 = nd.distance_transform_edt(~grid) <= dil
    filled = nd.binary_fill_holes(d0)
    field = nd.gaussian_filter(nd.distance_transform_edt(filled) - nd.distance_transform_edt(~filled), smooth)
    inside = field > 0
    cells = np.zeros(tuple(s - 1 for s in field.shape), bool)
    bits = [(i, j, k) for i in range(2) for j in range(2) for k in range(2)]
    def corner(bit): return tuple(slice(t, t + s - 1) for t, s in zip(bit, field.shape))
    for bit in bits: cells |= (inside[corner(bit)] != inside[corner((0, 0, 0))])
    pos = np.argwhere(cells); idx = np.full(field.shape, -1); idx[tuple(pos.T)] = np.arange(len(pos))
    acc = np.zeros_like(pos, float); count = np.zeros(len(pos))
    for bit in bits:
        for axis in range(3):
            if bit[axis]: continue
            step = np.eye(3, dtype=int)[axis]; a = pos + bit; b = a + step
            da = field[tuple(a.T)]; db = field[tuple(b.T)]; mask = (da > 0) != (db > 0)
            acc[mask] += a[mask] + (da[mask] / (da[mask] - db[mask]))[:, None] * step; count[mask] += 1
    v = (acc / count[:, None] - pad) * pitch + vox.transform[:3, 3]; faces = []
    for axis in range(3):
        step = np.eye(3, dtype=int); p = np.argwhere(inside != np.roll(inside, -1, axis))
        e1, e2 = step[(axis + 1) % 3], step[(axis + 2) % 3]
        quad = np.column_stack([idx[tuple((p - k).T)] for k in [e1 + e2, e2, np.zeros(3, int), e1]])
        inv = ~inside[tuple(p.T)]; quad[inv] = quad[inv, ::-1]
        faces.extend([quad[:, [0, 1, 2]], quad[:, [0, 2, 3]]])
    return v, np.concatenate(faces)


BL_DECIMATE = r'''
import bpy, sys, numpy as np
src, dst, target = sys.argv[sys.argv.index('--')+1:]
d=np.load(src); me=bpy.data.meshes.new('m'); me.from_pydata((d['V']*500).tolist(),[],d['F'].tolist()); o=bpy.data.objects.new('m',me)
bpy.context.collection.objects.link(o); bpy.context.view_layer.objects.active=o
md=o.modifiers.new('d','DECIMATE'); md.ratio=float(target)/len(me.polygons); md.use_collapse_triangulate=True
bpy.ops.object.modifier_apply(modifier=md.name)
np.savez(dst, V=np.array([p.co[:] for p in me.vertices])/500, F=np.array([p.vertices[:] for p in me.polygons]))
'''


def blender_decimate(V, F, target, work):
    src = Path(work) / 'dec-in.npz'; dst = Path(work) / 'dec-out.npz'; sc = Path(work) / 'dec.py'
    np.savez(src, V=V, F=F); sc.write_text(BL_DECIMATE)
    subprocess.run([BLENDER, '-b', '--python-exit-code', '1', '-P', str(sc), '--', str(src), str(dst), str(target)], capture_output=True, check=True)
    d = np.load(dst); return d['V'], d['F']


# ------------------------------------------------------------------ CLI: run the whole pipeline for one config
STAGES = ['dense', 'feat', 'segment', 'tone', 'reduce']


def run(config='valkyrion_config', work=None, stages=STAGES, parts=None, tags=(('low', 'budget'), ('lowd', 'budget_d'))):
    """python ai3d_crisp_osrs.py --config charybdon_config --work work-charybdon [--stages dense,feat,...] [--parts a,b]
    A config module defines RAW (glb path pattern under builds/), PARTS {name: mode/ao/conv/budget/budget_d/materials},
    MAT, unary(), optional post(), tone_field(), tone_splits().  Painting/mounting is boss-specific (see p1_build.py)."""
    import os, importlib
    env = dict(os.environ, P1_CONFIG=config, P1_WORK=str(work or HERE / 'work'), PYTHONUTF8='1')
    K = importlib.import_module(config)
    names = parts or list(K.PARTS)
    for st in stages:
        if st == 'reduce':
            procs = [subprocess.Popen([PY, '-B', str(HERE / 'stage_reduce.py'), n, str(K.PARTS[n][key]), tag], env=env)
                     for n in names for tag, key in tags]
            if any(p.wait() for p in procs): raise RuntimeError('reduce failed')
        else:
            r = subprocess.run([PY, '-B', str(HERE / f'stage_{st}.py'), *names], env=env)
            if r.returncode: raise RuntimeError(f'stage {st} failed')
        log('stage done', st)


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--config', default='valkyrion_config'); ap.add_argument('--work', default=None)
    ap.add_argument('--stages', default=','.join(STAGES)); ap.add_argument('--parts', default=None)
    a = ap.parse_args()
    run(a.config, Path(a.work) if a.work else None, a.stages.split(','), a.parts.split(',') if a.parts else None)
