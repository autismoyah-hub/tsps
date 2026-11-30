"""membrane.py -- hole filling for the stripped TRELLIS.2 skin with smooth harmonic membranes instead of N5 repair's
centroid fans.  Charybdon's double wall folds from the outer into the inner wall along 'rims' at limb junctions, so
stripping the inner wall leaves large NON-PLANAR hole loops (up to ~200 edges); a centroid fan over such a loop is
a crumpled, spiky sheet (seen at the groin from the front).  Here each loop gets R concentric rings + a centre vertex,
and the interior vertices are relaxed to the discrete harmonic (soap-film) surface with the loop fixed.
Same interface as N5 repair.repair (returns V, F, src (-1 = filled face), log)."""
import sys, numpy as np
sys.path.insert(0, r'D:/work/teacher-fable/builds/research-npc-n5-ai3d-to-osrs')
import repair as N5repair
from scipy.sparse import coo_matrix


def disk(V, loop, nv0):
    m = len(loop); P = V[loop]; c0 = P.mean(0)
    R = int(np.clip(round(m / 8), 1, 8))
    ids = [list(loop)]; newV = []; nv = nv0
    for r in range(1, R + 1):
        t = r / (R + 1); newV.append((1 - t) * P + t * c0); ids.append(list(range(nv, nv + m))); nv += m
    newV.append(c0[None]); ci = nv; nv += 1
    tri = []
    for r in range(R):
        a, b = ids[r], ids[r + 1]
        for i in range(m):
            j = (i + 1) % m
            # same orientation as N5's fan [loop[i+1], loop[i], centre]
            tri += [[a[j], a[i], b[i]], [a[j], b[i], b[j]]]
    last = ids[R]
    tri += [[last[(i + 1) % m], last[i], ci] for i in range(m)]
    return np.concatenate(newV), np.array(tri), nv


def relax(V, F, movable, iters=300):
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    A = coo_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(len(V), len(V))).tocsr()
    A.data[:] = 1; deg = np.asarray(A.sum(1)).ravel()
    for _ in range(iters):
        cen = (A @ V) / np.maximum(deg, 1)[:, None]
        V[movable] = cen[movable]
    return V


def repair(V, F, min_faces=20, rounds=6):
    V = np.asarray(V, float); F = np.asarray(F, int); src = np.arange(len(F)); log = {}
    lab = N5repair._shell_labels(F, len(V)); cnt = np.bincount(lab)
    keep = cnt[lab] >= min_faces
    log['floaters_removed_faces'] = int((~keep).sum())
    F, src = F[keep], src[keep]; removed = filled = 0; loops_n = []
    for r in range(rounds):
        u, fe, c = N5repair._edge_counts(F)
        bad = (c[fe] > 2).any(1); F, src = F[~bad], src[~bad]; removed += int(bad.sum())
        loops = N5repair._boundary_loops(F)
        newV = [V]; newF = [F]; newS = [src]; nv = len(V); mov = []
        for loop in loops:
            v, t, nv2 = disk(V, loop, nv); mov.append(np.arange(nv, nv2)); nv = nv2
            newV.append(v); newF.append(t); newS.append(-np.ones(len(t), int)); filled += len(t); loops_n.append(len(loop))
        V = np.concatenate(newV); F = np.concatenate(newF); src = np.concatenate(newS)
        if mov:
            mv = np.concatenate(mov); sub = np.isin(F, mv).any(1)
            V = relax(V, F[sub], mv)
        if not loops and not bad.any():
            break
    log.update(nonmanifold_faces_removed=removed, fill_faces=filled, rounds=r + 1, hole_loops=len(loops_n),
               hole_loop_sizes_top=sorted(loops_n, reverse=True)[:10])
    u, fe, c = N5repair._edge_counts(F)
    log.update(open_edges=int((c == 1).sum()), nonmanifold_edges=int((c > 2).sum()))
    used = np.unique(F); remap = -np.ones(len(V), int); remap[used] = np.arange(len(used))
    return V[used], remap[F], src, log
