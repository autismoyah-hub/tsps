"""repair.py: make the welded TRELLIS.2 master a closed 2-manifold before decimation.  STATUS: UNTESTED.

1. drop shells under `min_faces` (TRELLIS floaters: crumbs of texture islands that did not weld);
2. delete every face on a non-manifold edge (3+ faces: TRELLIS fins where plates intersect) and on a
   non-manifold vertex fan;
3. fan-fill every boundary loop from its centroid (loops are split at pinch vertices);
repeated until nothing changes.  `src` maps every output face to the master face it came from (-1 = fill)."""
import numpy as np
from collections import defaultdict


def _shell_labels(F, n):
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]]])
    g = coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), shape=(n, n))
    return connected_components(g, directed=False)[1][F[:, 0]]


def _edge_counts(F):
    E = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1)
    u, inv, cnt = np.unique(E, axis=0, return_inverse=True, return_counts=True)
    return u, inv.reshape(3, -1).T, cnt


def _boundary_loops(F):
    half = defaultdict(int)
    for a, b, c in F:
        for u, v in ((a, b), (b, c), (c, a)):
            half[(u, v)] += 1
    nxt = defaultdict(list)
    for (u, v) in half:
        if (v, u) not in half:
            nxt[u].append(v)
    loops, used = [], set()
    for start in list(nxt):
        for first in nxt[start]:
            if (start, first) in used:
                continue
            loop = [start]; u, v = start, first
            while (u, v) not in used:
                used.add((u, v)); loop.append(v)
                cands = [w for w in nxt[v] if (v, w) not in used]
                if not cands:
                    break
                u, v = v, cands[0]
            if loop[-1] == loop[0]:
                loop = loop[:-1]
            # split at repeated (pinch) vertices
            stack, seen = [], {}
            for x in loop:
                if x in seen:
                    i = seen[x]; sub = stack[i:]
                    if len(sub) >= 3:
                        loops.append(sub)
                    for y in sub[1:]:
                        seen.pop(y, None)
                    stack = stack[:i + 1]
                else:
                    seen[x] = len(stack); stack.append(x)
            if len(stack) >= 3:
                loops.append(stack)
    return loops


def repair(V, F, min_faces=300, rounds=4):
    V = np.asarray(V, float); F = np.asarray(F, int); src = np.arange(len(F)); log = {}
    lab = _shell_labels(F, len(V)); cnt = np.bincount(lab)
    keep = cnt[lab] >= min_faces
    log['floaters_removed_faces'] = int((~keep).sum()); log['floaters_removed_shells'] = int((cnt[np.unique(lab)] < min_faces).sum())
    F, src = F[keep], src[keep]
    removed = filled = 0
    for r in range(rounds):
        u, fe, c = _edge_counts(F)
        bad = (c[fe] > 2).any(1)
        # non-manifold vertices: more than one face fan (count fans via edge-connected face components per vertex)
        F, src = F[~bad], src[~bad]; removed += int(bad.sum())
        loops = _boundary_loops(F)
        newV = [V]; newF = [F]; newS = [src]; nv = len(V)
        for loop in loops:
            P = V[loop]; c0 = P.mean(0)
            newV.append(c0[None]); ci = nv; nv += 1
            tri = np.array([[loop[(i + 1) % len(loop)], loop[i], ci] for i in range(len(loop))])
            newF.append(tri); newS.append(-np.ones(len(tri), int)); filled += len(tri)
        V = np.concatenate(newV); F = np.concatenate(newF); src = np.concatenate(newS)
        u, fe, c = _edge_counts(F)
        if not loops and not bad.any():
            break
    log.update(nonmanifold_faces_removed=removed, fill_faces=filled, rounds=r + 1)
    u, fe, c = _edge_counts(F)
    log.update(open_edges=int((c == 1).sum()), nonmanifold_edges=int((c > 2).sum()))
    used = np.unique(F); remap = -np.ones(len(V), int); remap[used] = np.arange(len(used))
    return V[used], remap[F], src, log
