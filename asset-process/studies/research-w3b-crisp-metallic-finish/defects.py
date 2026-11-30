"""defects.py: Forensic Question 3 geometry autopsy -- shells, interpenetration and painter-order risk.

The client draws a model's faces with NO depth buffer: by priority, then by each face's mean depth (painter's
algorithm). Two shells that PASS THROUGH each other at the same priority therefore tear: whichever face's centre is
nearer wins the whole triangle, and the loser's slivers poke through ("defects where the hilt and blade meet").

Measures, per model: shells (connected by shared vertex index), pairs of triangles from different shells that
intersect (segment-triangle tests), where they are, which colours meet there, and the priority layering in use.
"""
import sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from w3blib import *
import scipy.sparse as sp
from scipy.sparse.csgraph import connected_components


def shells(F, nv):
    r = np.repeat(np.arange(len(F)), 3); c = F.ravel()
    g = sp.coo_matrix((np.ones(len(r)), (r, c + len(F))), shape=(len(F) + nv, len(F) + nv))
    n, lab = connected_components(g, directed=False)
    return lab[:len(F)]


def seg_tri(p, q, a, b, c, eps=1e-9):
    """does segment pq cross the interior of triangle abc (strictly, endpoints on the plane excluded)?"""
    n = np.cross(b - a, c - a)
    dp, dq = (p - a) @ n, (q - a) @ n
    if dp * dq >= -eps:
        return False
    t = dp / (dp - dq)
    x = p + t * (q - p)
    def side(u, v):
        return np.cross(v - u, x - u) @ n
    s1, s2, s3 = side(a, b), side(b, c), side(c, a)
    return (s1 > eps and s2 > eps and s3 > eps) or (s1 < -eps and s2 < -eps and s3 < -eps)


def intersections(V, F, sh, self_too=False):
    """triangle pairs that pass through each other: between shells, or (self_too) also inside a shell for faces
    sharing no vertex."""
    V = V.astype(float)
    lo = V[F].min(1); hi = V[F].max(1)
    hits = []
    order = np.argsort(lo[:, 0])
    for ii, i in enumerate(order):
        for j in order[ii + 1:]:
            if lo[j, 0] > hi[i, 0]:
                break
            if np.any(lo[j] > hi[i]) or np.any(lo[i] > hi[j]):
                continue
            if sh[i] == sh[j] and (not self_too or set(F[i].tolist()) & set(F[j].tolist())):
                continue
            A, B = V[F[i]], V[F[j]]
            if any(seg_tri(A[k], A[(k + 1) % 3], *B) for k in range(3)) or \
               any(seg_tri(B[k], B[(k + 1) % 3], *A) for k in range(3)):
                hits.append((int(i), int(j)))
    return hits


def family(c):
    h, s, l = (int(x) for x in R2.hsl_split(c))
    if h in (7, 8) and s == 7:
        return 'amber'
    if h in (7, 8):
        return 'gold'
    return 'iron'


def autopsy(m, label):
    V = np.array(m['vertices'], np.int64); F = np.array(m['faces'], np.int64); C = np.array(m['colors'])
    pr = np.array(m['priorities'] or [m.get('priority') or 0] * len(F))
    sh = shells(F, len(V))
    hits = intersections(V, F, sh)
    selfhits = intersections(V, F, sh, self_too=True)
    ns = int(sh.max() + 1)
    shell_info = []
    for k in range(ns):
        sel = sh == k
        fam = sorted({family(c) for c in C[sel]})
        shell_info.append(dict(shell=k, faces=int(sel.sum()), families=fam, bbox=[V[F[sel]].reshape(-1, 3).min(0).tolist(),
                                                                                   V[F[sel]].reshape(-1, 3).max(0).tolist()]))
    pairs = {}
    for i, j in hits:
        key = tuple(sorted((int(sh[i]), int(sh[j]))))
        pairs.setdefault(key, []).append((i, j))
    meet = []
    for (a, b), lst in sorted(pairs.items(), key=lambda kv: -len(kv[1])):
        cen = np.array([V[F[i]].mean(0) for i, _ in lst])
        same_prio = int(sum(pr[i] == pr[j] for i, j in lst))
        meet.append(dict(shells=[a, b], tri_pairs=len(lst), same_priority_pairs=same_prio,
                         families=sorted({family(C[i]) for i, _ in lst} | {family(C[j]) for _, j in lst}),
                         centre=cen.mean(0).round(1).tolist(), extent=[cen.min(0).tolist(), cen.max(0).tolist()]))
    return dict(label=label, faces=len(F), shells=ns, priorities=sorted(set(pr.tolist())),
                intersecting_tri_pairs=len(hits), self_intersections_all=len(selfhits), same_priority_intersections=int(sum(pr[i] == pr[j] for i, j in hits)),
                hit_faces=sorted({f for h in hits for f in h}), shell_info=shell_info, meetings=meet)


def main():
    out = {}
    subj = [('claymore', 'Eclipse Claymore (ground)', bin_part(ARS / 'ground-claymore.bin')),
            ('aegis', 'Eclipse Aegis (ground)', bin_part(ARS / 'ground-aegis.bin'))]
    for k, (lbl, iid) in REAL_WEAPONS.items():
        subj.append((k, lbl + ' (ground)', OC.decode_model(raw_bytes(IL.items()[iid]['model']))))
    for k, lbl, m in subj:
        r = autopsy(m, lbl)
        out[k] = r
        print(f"{k:11} faces {r['faces']:4} shells {r['shells']:3} priorities {r['priorities']} "
              f"intersecting pairs {r['intersecting_tri_pairs']:4} (same priority {r['same_priority_intersections']})", flush=True)
        for mt in r['meetings'][:6]:
            print('    ', mt['shells'], mt['tri_pairs'], mt['families'], mt['centre'])
    jdump(out, DATA / 'defects.json')


if __name__ == '__main__':
    main()
