"""qem.py (N5-v2 copy): constrained quadric edge collapse with optional FIXED PER-REGION TRIANGLE BUDGETS.  UNTESTED.

N5-v2 addition: region (per-face int) + targets (list, one triangle budget per region).  A collapse is refused when it
would take any region below its budget; the loop runs until every region is at or under budget.  Pass labels that already
encode the region (role + nroles * region) so the region boundary is a locked feature curve: its vertices only slide
along the boundary, its corners never move, and both sides stay one welded surface (no stitching step).

N5 text follows.

Blender's DECIMATE modifier only honours `delimit` (seams / sharp / material) in its planar DISSOLVE mode; the COLLAPSE
mode that reaches a triangle budget has no delimit, only a soft vertex-group factor.  So the colour-seam-protected
collapse the N5 brief asks for is written here (Garland & Heckbert 1997 quadrics, boundary-plane constraints).

decimate(V, F, labels, target, ...)
  labels       per-face role ids; an edge between two different roles is a FEATURE edge.  With lock_features the
               colour boundary keeps its topology: an interior vertex may only collapse onto a boundary vertex (never
               the reverse), two boundary vertices only along a boundary edge, and boundary corners (3+ roles, or a
               dangling boundary) never move.  Boundary-plane quadrics (weight boundary_w x |e|^2) keep its shape.
  sharp_deg    edges with a dihedral angle >= sharp_deg get soft crease-plane quadrics (weight sharp_w).
  vweight      per-vertex importance (region weighting): a collapse costs max(w_a, w_b) x error.
  beta         |e|^2 regulariser: stops flat areas growing a few huge triangles (which end as slivers).
  qmin / qpen  collapses that create a triangle of quality < qmin are refused; others pay qpen (1 - q) |e|^2 / 100.
  Normal flips (> ~72 degrees) and link-condition violations (non-manifold results) are refused.
Returns V, F, labels (compacted), log.
"""
import heapq, math
import numpy as np


def _plane_q(n, d, w):
    a, b, c = float(n[0]), float(n[1]), float(n[2])
    return [w*a*a, w*a*b, w*a*c, w*a*d, w*b*b, w*b*c, w*b*d, w*c*c, w*c*d, w*d*d]


def _qerr(q, x, y, z):
    return (q[0]*x*x + 2*q[1]*x*y + 2*q[2]*x*z + 2*q[3]*x + q[4]*y*y + 2*q[5]*y*z + 2*q[6]*y
            + q[7]*z*z + 2*q[8]*z + q[9])


def _qsolve(q):
    a, b, c, e, f, i = q[0], q[1], q[2], q[4], q[5], q[7]
    det = a*(e*i - f*f) - b*(b*i - f*c) + c*(b*f - e*c)
    scale = (abs(a) + abs(e) + abs(i)) ** 3
    if scale == 0 or abs(det) < 1e-7 * scale:
        return None
    r0, r1, r2 = -q[3], -q[6], -q[8]
    x = (r0*(e*i - f*f) - b*(r1*i - f*r2) + c*(r1*f - e*r2)) / det
    y = (a*(r1*i - f*r2) - r0*(b*i - f*c) + c*(b*r2 - r1*c)) / det
    z = (a*(e*r2 - r1*f) - b*(b*r2 - r1*c) + r0*(b*f - e*c)) / det
    return (x, y, z)


def _tri(p0, p1, p2):
    """unit normal, area, quality (1 = equilateral)"""
    ux, uy, uz = p1[0]-p0[0], p1[1]-p0[1], p1[2]-p0[2]
    vx, vy, vz = p2[0]-p0[0], p2[1]-p0[1], p2[2]-p0[2]
    nx, ny, nz = uy*vz - uz*vy, uz*vx - ux*vz, ux*vy - uy*vx
    l = math.sqrt(nx*nx + ny*ny + nz*nz)
    s = (ux*ux + uy*uy + uz*uz + vx*vx + vy*vy + vz*vz
         + (p2[0]-p1[0])**2 + (p2[1]-p1[1])**2 + (p2[2]-p1[2])**2)
    if l == 0 or s == 0:
        return (0.0, 0.0, 0.0), 0.0, 0.0
    return (nx/l, ny/l, nz/l), l/2, 2*math.sqrt(3)*l/s


def decimate(V, F, labels, target, vweight=None, boundary_w=20.0, sharp_deg=None, sharp_w=4.0, beta=0.004,
             qmin=0.12, qpen=1.0, qgood=0.45, lock_features=True, flip_dot=0.3, verbose=False, trace_below=0,
             region=None, targets=None):
    V = [tuple(map(float, p)) for p in np.asarray(V)]
    F = [list(map(int, f)) for f in np.asarray(F)]
    lab = [int(x) for x in labels]
    reg = [0] * len(F) if region is None else [int(x) for x in region]
    tgt = [int(target)] if targets is None else [int(t) for t in targets]
    rcount = [0] * len(tgt)
    for r in reg:
        rcount[r] += 1
    nV = len(V)
    alive = [True] * len(F)
    vf = [set() for _ in range(nV)]
    for i, f in enumerate(F):
        for v in f:
            vf[v].add(i)
    Va, Fa = np.asarray(V), np.asarray(F)
    a0, b0, c0 = Va[Fa[:, 0]], Va[Fa[:, 1]], Va[Fa[:, 2]]
    nn = np.cross(b0 - a0, c0 - a0); ar = np.linalg.norm(nn, axis=1) / 2
    nrm = nn / np.maximum(2 * ar, 1e-12)[:, None]; cen = (a0 + b0 + c0) / 3
    unit = float(ar.mean())
    Q = [[0.0] * 10 for _ in range(nV)]
    for i, f in enumerate(F):
        q = _plane_q(nrm[i], -float(nrm[i] @ cen[i]), ar[i] / unit)
        for v in f:
            qv = Q[v]
            for k in range(10):
                qv[k] += q[k]
    ef = {}
    for i, f in enumerate(F):
        for a, b in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])):
            ef.setdefault((min(a, b), max(a, b)), []).append(i)
    feat = {}
    nfeat = nsharp = 0
    for (a, b), fs in ef.items():
        pa, pb = np.array(V[a]), np.array(V[b]); e = pb - pa; L2 = float(e @ e)
        if L2 == 0:
            continue
        ed = e / math.sqrt(L2)
        is_feat = len(fs) != 2 or lab[fs[0]] != lab[fs[1]]
        w = 0.0
        if is_feat:
            feat.setdefault(a, set()).add(b); feat.setdefault(b, set()).add(a); nfeat += 1; w = boundary_w
        elif sharp_deg is not None and len(fs) == 2:
            cosang = max(-1.0, min(1.0, float(nrm[fs[0]] @ nrm[fs[1]])))
            if math.degrees(math.acos(cosang)) >= sharp_deg:
                w = sharp_w; nsharp += 1
        if w:
            for fi in fs:
                pn = np.cross(ed, nrm[fi]); l = np.linalg.norm(pn)
                if l < 1e-9:
                    continue
                pn = pn / l
                q = _plane_q(pn, -float(pn @ pa), w * L2 / unit)
                for v in (a, b):
                    qv = Q[v]
                    for k in range(10):
                        qv[k] += q[k]
    if not lock_features:
        feat = {}
    vw = [1.0] * nV if vweight is None else [float(x) for x in vweight]
    stamp = [0] * nV

    def kind(v):
        s = feat.get(v)
        if not s:
            return 0
        return 1 if len(s) == 2 else 2

    def nbrs(v):
        out = set()
        for fi in vf[v]:
            out.update(F[fi])
        out.discard(v)
        return out

    def evaluate(a, b):
        ka, kb = kind(a), kind(b)
        fe = b in feat.get(a, ())
        if relax[0] < 2:
            if ka == 2 and kb == 2 and not (relax[0] == 1 and fe):
                return None
            if ka and kb and not fe:
                return None
        q = [x + y for x, y in zip(Q[a], Q[b])]
        if relax[0] < 2 and ka != kb:
            keep, rem = (a, b) if ka > kb else (b, a)
            cands = [V[keep]]
        else:
            keep, rem = a, b
            cands = [V[a], V[b], tuple((V[a][k] + V[b][k]) / 2 for k in range(3))]
            p = _qsolve(q)
            if p is not None:
                cands.insert(0, p)
        best = None
        for p in cands:
            err = max(_qerr(q, *p), 0.0)
            if best is None or err < best[0]:
                best = (err, p)
        err, p = best
        qlow = 1.0
        for v in (keep, rem):
            for fi in vf[v]:
                f = F[fi]
                if keep in f and rem in f:
                    continue
                n0, _, _ = _tri(*[V[x] for x in f])
                n1, a1, q1 = _tri(*[p if x in (keep, rem) else V[x] for x in f])
                if a1 == 0 or n1[0]*n0[0] + n1[1]*n0[1] + n1[2]*n0[2] < flip_dot:
                    why['flip'] += 1
                    return None
                if q1 < qlow:
                    qlow = q1
        if qlow < qmin * (0.5 ** relax[0]):
            why['quality'] += 1
            return None
        e2 = sum((V[a][k] - V[b][k]) ** 2 for k in range(3))
        short = max(0.0, qgood - qlow) / qgood
        cost = max(vw[a], vw[b]) * (err + beta * e2 + qpen * short * short * e2)
        return cost, keep, rem, p

    heap = []
    trace = []
    relax = [0]
    import collections
    why = collections.Counter()

    def push(a, b):
        r = evaluate(a, b)
        if r is not None:
            heapq.heappush(heap, (r[0], stamp[a], stamp[b], a, b, r[1], r[2], r[3]))

    for (a, b) in ef:
        push(a, b)
    nf = len(F); done = 0; levels = []
    def over():
        return any(rcount[r] > tgt[r] for r in range(len(tgt)))
    while over():
        if not heap:
            if relax[0] >= 2 or not lock_features:
                break
            levels.append((relax[0], nf)); relax[0] += 1
            live = set()
            for i, f in enumerate(F):
                if alive[i]:
                    for a, b in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])):
                        live.add((min(a, b), max(a, b)))
            for a, b in live:
                push(a, b)
            if verbose: print('  relax ->', relax[0], 'at faces', nf, flush=True)
            continue
        cost, sa, sb, a, b, keep, rem, p = heapq.heappop(heap)
        if stamp[a] != sa or stamp[b] != sb or sa < 0 or sb < 0:
            continue
        shared = vf[keep] & vf[rem]
        if len(shared) != 2:
            why['shared'] += 1
            continue
        drop = [0] * len(tgt)
        for fi in shared:
            drop[reg[fi]] += 1
        if any(drop[r] and rcount[r] - drop[r] < tgt[r] for r in range(len(tgt))):
            why['budget'] += 1
            continue
        if len(nbrs(keep) & nbrs(rem)) != 2:
            why['link'] += 1
            continue
        for fi in shared:
            alive[fi] = False; nf -= 1; rcount[reg[fi]] -= 1
            for v in F[fi]:
                vf[v].discard(fi)
        for fi in vf[rem]:
            F[fi] = [keep if x == rem else x for x in F[fi]]
            vf[keep].add(fi)
        vf[rem] = set()
        V[keep] = tuple(p)
        Q[keep] = [x + y for x, y in zip(Q[keep], Q[rem])]
        vw[keep] = max(vw[keep], vw[rem])
        fr = feat.pop(rem, set())
        for x in fr:
            feat[x].discard(rem)
            if x != keep:
                feat[x].add(keep); feat.setdefault(keep, set()).add(x)
        if keep in feat:
            feat[keep].discard(rem)
            if not feat[keep]:
                del feat[keep]
        for x in fr:
            if x in feat and not feat[x]:
                del feat[x]
        stamp[rem] = -1; stamp[keep] += 1; done += 1
        if nf < trace_below:
            vol = 0.0
            for i2, f2 in enumerate(F):
                if alive[i2]:
                    A_, B_, C_ = V[f2[0]], V[f2[1]], V[f2[2]]
                    vol += (A_[0]*(B_[1]*C_[2]-B_[2]*C_[1]) - A_[1]*(B_[0]*C_[2]-B_[2]*C_[0]) + A_[2]*(B_[0]*C_[1]-B_[1]*C_[0])) / 6
            trace.append((nf, vol, cost, keep, rem, tuple(p), relax[0]))
        ring = nbrs(keep)
        for x in ring:
            stamp[x] += 1
        seen = set()
        for x in ring:
            push(keep, x)
            for y in nbrs(x):
                if y != keep and (x, y) not in seen and (y, x) not in seen and stamp[y] >= 0:
                    seen.add((x, y)); push(x, y)
        if verbose and done % 5000 == 0:
            print('  collapses', done, 'faces', nf, flush=True)
    keepf = [i for i in range(len(F)) if alive[i]]
    Fo = np.array([F[i] for i in keepf]); Lo = np.array([lab[i] for i in keepf]); Ro = np.array([reg[i] for i in keepf])
    used = np.unique(Fo); remap = -np.ones(nV, int); remap[used] = np.arange(len(used))
    Vo = np.array([V[i] for i in used]); wo = np.array([vw[i] for i in used])
    return Vo, remap[Fo], Lo, dict(features=nfeat, sharp=nsharp, collapses=done, faces=int(len(Fo)), vweight=wo,
                                   region=Ro, region_faces=list(rcount), stalled=bool(over()), relax_levels=levels, relax_final=relax[0], refused=dict(why), trace=trace)
