"""crispqem.py -- hard seam-locked, normal-coherent quadric decimation for ai3d_crisp_osrs.py.  STATUS: UNTESTED.

Adapted from research-npc-n5-ai3d-to-osrs/qem.py (Garland-Heckbert quadrics, link condition, flip guard).
What is different:
  * every colour seam (edge between two labels) and every open edge is split into chains between junctions;
    each chain is simplified with Douglas-Peucker at tolerance eps ON THE DENSE MESH.  The surviving DP vertices
    and all junctions are FIXED (rank 3) and never move.  Every other seam vertex (rank 1) may only collapse along
    its own seam edge onto a neighbour's existing position, never to an 'optimal' point and never across the seam.
    So the final seam is exactly the DP polyline of the faired dense seam: no sawtooth, no drift.
  * interior vertices (rank 0) collapse onto seam vertices or to their quadric optimum.
  * normal coherence: a collapse pays npen * (1 - min cos(new normal, original dense normal)) * |e|^2 so plates
    stay planar instead of crumpling, and sliver-making collapses pay qpen as in N5.
  * eps can be searched so the fixed seam vertices use a chosen share of the vertex budget.
"""
import heapq, math, collections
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
    ux, uy, uz = p1[0]-p0[0], p1[1]-p0[1], p1[2]-p0[2]
    vx, vy, vz = p2[0]-p0[0], p2[1]-p0[1], p2[2]-p0[2]
    nx, ny, nz = uy*vz - uz*vy, uz*vx - ux*vz, ux*vy - uy*vx
    l = math.sqrt(nx*nx + ny*ny + nz*nz)
    s = (ux*ux + uy*uy + uz*uz + vx*vx + vy*vy + vz*vz + (p2[0]-p1[0])**2 + (p2[1]-p1[1])**2 + (p2[2]-p1[2])**2)
    if l == 0 or s == 0:
        return (0.0, 0.0, 0.0), 0.0, 0.0
    return (nx/l, ny/l, nz/l), l/2, 2*math.sqrt(3)*l/s


# ------------------------------------------------------------------ seam chains + Douglas-Peucker
def seam_graph(F, lab):
    ef = collections.defaultdict(list)
    for i, f in enumerate(F):
        for a, b in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])):
            ef[(min(a, b), max(a, b))].append(i)
    seam = [e for e, fs in ef.items() if len(fs) != 2 or lab[fs[0]] != lab[fs[1]]]
    adj = collections.defaultdict(list)
    for a, b in seam:
        adj[a].append(b); adj[b].append(a)
    vlabs = collections.defaultdict(set)
    for i, f in enumerate(F):
        for v in f:
            vlabs[int(v)].add(int(lab[i]))
    junction = {v for v, n in adj.items() if len(n) != 2 or len(vlabs[v]) >= 3}
    return seam, adj, junction


def chains(adj, junction):
    seen = set(); out = []
    def walk(start, nxt):
        path = [start, nxt]; seen.add((min(start, nxt), max(start, nxt)))
        prev, cur = start, nxt
        while cur not in junction:
            n = [x for x in adj[cur] if x != prev]
            if not n: break
            nx_ = n[0]
            e = (min(cur, nx_), max(cur, nx_))
            if e in seen: break
            seen.add(e); path.append(nx_); prev, cur = cur, nx_
            if cur == start: break
        return path
    for j in junction:
        for n in adj[j]:
            if (min(j, n), max(j, n)) not in seen:
                out.append(walk(j, n))
    # closed loops without junctions
    for v in list(adj):
        for n in adj[v]:
            if (min(v, n), max(v, n)) not in seen:
                out.append(walk(v, n))
    return out


def _dp(P, eps):
    if len(P) <= 2:
        return [0, len(P) - 1]
    a, b = P[0], P[-1]; ab = b - a; L = np.linalg.norm(ab)
    if L < 1e-12:
        d = np.linalg.norm(P - a, axis=1)
    else:
        d = np.linalg.norm(np.cross(P - a, ab / L), axis=1)
    i = int(d.argmax())
    if d[i] <= eps:
        return [0, len(P) - 1]
    left = _dp(P[:i + 1], eps); right = _dp(P[i:], eps)
    return left[:-1] + [k + i for k in right]


def dp_keep(V, ch, eps):
    keep = set()
    for path in ch:
        P = V[path]
        if path[0] == path[-1] and len(path) > 3:      # closed loop: split at farthest point
            d = np.linalg.norm(P - P[0], axis=1); m = int(d.argmax())
            idx = _dp(P[:m + 1], eps) + [k + m for k in _dp(P[m:], eps)]
        else:
            idx = _dp(P, eps)
        keep.update(path[k] for k in idx)
    return keep


# ------------------------------------------------------------------ decimation
def decimate(V, F, labels, target, eps=None, seam_share=0.45, sharp_deg=34, sharp_w=6.0, boundary_w=40.0, beta=0.01,
             qmin=0.05, qpen=0.5, qgood=0.4, npen=4.0, flip_dot=0.35, seam_cost=0.25, verbose=False):
    V0 = np.asarray(V, float); F0 = np.asarray(F, int); lab = [int(x) for x in labels]
    seam, adj, junction = seam_graph(F0, lab)
    ch = chains(adj, junction)
    # eps search: fixed seam vertices ~ seam_share of the final vertex count (target faces ~ 2 x vertices)
    if eps is None:
        want = seam_share * target / 2
        lo, hi = 1e-5, float(np.linalg.norm(V0.max(0) - V0.min(0))) * 0.05
        for _ in range(30):
            mid = math.sqrt(lo * hi)
            n = len(dp_keep(V0, ch, mid) | junction)
            if n > want: lo = mid
            else: hi = mid
        eps = hi
    fixed = dp_keep(V0, ch, eps) | junction
    nV = len(V0)
    rank = [0] * nV
    for v in adj:
        rank[v] = 1
    for v in fixed:
        rank[v] = 3
    Vl = [tuple(p) for p in V0]; Fl = [list(map(int, f)) for f in F0]
    alive = [True] * len(Fl)
    vf = [set() for _ in range(nV)]
    for i, f in enumerate(Fl):
        for v in f:
            vf[v].add(i)
    a0, b0, c0 = V0[F0[:, 0]], V0[F0[:, 1]], V0[F0[:, 2]]
    nn = np.cross(b0 - a0, c0 - a0); ar = np.linalg.norm(nn, axis=1) / 2
    nrm = nn / np.maximum(2 * ar, 1e-12)[:, None]; cen = (a0 + b0 + c0) / 3
    orig_n = [tuple(x) for x in nrm]                  # every live face remembers the dense normal it descends from
    unit = float(ar.mean())
    Q = [[0.0] * 10 for _ in range(nV)]
    for i in range(len(Fl)):
        q = _plane_q(nrm[i], -float(nrm[i] @ cen[i]), ar[i] / unit)
        for v in Fl[i]:
            qv = Q[v]
            for k in range(10): qv[k] += q[k]
    ef = {}
    for i, f in enumerate(Fl):
        for a, b in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])):
            ef.setdefault((min(a, b), max(a, b)), []).append(i)
    feat = collections.defaultdict(set)
    nsharp = 0
    for (a, b), fs in ef.items():
        pa, pb = V0[a], V0[b]; e = pb - pa; L2 = float(e @ e)
        if L2 == 0: continue
        ed = e / math.sqrt(L2)
        is_feat = len(fs) != 2 or lab[fs[0]] != lab[fs[1]]
        w = 0.0
        if is_feat:
            feat[a].add(b); feat[b].add(a); w = boundary_w
        elif len(fs) == 2 and math.degrees(math.acos(max(-1., min(1., float(nrm[fs[0]] @ nrm[fs[1]]))))) >= sharp_deg:
            w = sharp_w; nsharp += 1
        if w:
            for fi in fs:
                pn = np.cross(ed, nrm[fi]); l = np.linalg.norm(pn)
                if l < 1e-9: continue
                pn = pn / l; q = _plane_q(pn, -float(pn @ pa), w * L2 / unit)
                for v in (a, b):
                    qv = Q[v]
                    for k in range(10): qv[k] += q[k]
    stamp = [0] * nV
    why = collections.Counter()
    relax = [0]

    def nbrs(v):
        out = set()
        for fi in vf[v]: out.update(Fl[fi])
        out.discard(v); return out

    def evaluate(a, b):
        ra, rb = rank[a], rank[b]
        if ra == 3 and rb == 3: return None
        fe = b in feat[a]
        q = [x + y for x, y in zip(Q[a], Q[b])]
        if ra and rb:
            if not fe: return None                    # two seam vertices only along their own seam
            if ra == 3: opts = [(a, b)]
            elif rb == 3: opts = [(b, a)]
            else: opts = [(a, b), (b, a)]
            cands = [(k, r, Vl[k]) for k, r in opts]
        elif ra or rb:
            k, r = (a, b) if ra else (b, a)
            cands = [(k, r, Vl[k])]
        else:
            cands = [(a, b, Vl[a]), (a, b, Vl[b]), (a, b, tuple((Vl[a][i] + Vl[b][i]) / 2 for i in range(3)))]
            p = _qsolve(q)
            if p is not None: cands.insert(0, (a, b, p))
        e2 = sum((Vl[a][i] - Vl[b][i]) ** 2 for i in range(3))
        best = None
        for keep, rem, p in cands:
            err = max(_qerr(q, *p), 0.0)
            qlow = 1.0; nlow = 1.0; bad = False
            for v in (keep, rem):
                for fi in vf[v]:
                    f = Fl[fi]
                    if keep in f and rem in f: continue
                    n0, _, _ = _tri(*[Vl[x] for x in f])
                    n1, a1, q1 = _tri(*[p if x in (keep, rem) else Vl[x] for x in f])
                    if a1 == 0 or n1[0]*n0[0] + n1[1]*n0[1] + n1[2]*n0[2] < flip_dot:
                        bad = True; break
                    o = orig_n[fi]; dn = n1[0]*o[0] + n1[1]*o[1] + n1[2]*o[2]
                    if dn < nlow: nlow = dn
                    if q1 < qlow: qlow = q1
                if bad: break
            if bad:
                why['flip'] += 1; continue
            if qlow < qmin * (0.5 ** relax[0]):
                why['quality'] += 1; continue
            short = max(0.0, qgood - qlow) / qgood
            cost = err + beta * e2 + qpen * short * short * e2 + npen * max(0.0, 1 - nlow) * e2
            if ra and rb: cost *= seam_cost
            if best is None or cost < best[0]:
                best = (cost, keep, rem, p)
        return best

    heap = []
    def push(a, b):
        r = evaluate(a, b)
        if r is not None:
            heapq.heappush(heap, (r[0], stamp[a], stamp[b], a, b, r[1], r[2], r[3]))
    for (a, b) in ef: push(a, b)
    nf = len(Fl); done = 0; levels = []
    while nf > target:
        if not heap:
            if relax[0] >= 2: break
            levels.append((relax[0], nf)); relax[0] += 1
            live = set()
            for i, f in enumerate(Fl):
                if alive[i]:
                    for a, b in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])): live.add((min(a, b), max(a, b)))
            for a, b in live: push(a, b)
            continue
        cost, sa, sb, a, b, keep, rem, p = heapq.heappop(heap)
        if stamp[a] != sa or stamp[b] != sb or sa < 0 or sb < 0: continue
        shared = vf[keep] & vf[rem]
        if len(shared) != 2:
            why['shared'] += 1; continue
        if len(nbrs(keep) & nbrs(rem)) != 2:
            why['link'] += 1; continue
        for fi in shared:
            alive[fi] = False; nf -= 1
            for v in Fl[fi]: vf[v].discard(fi)
        for fi in vf[rem]:
            Fl[fi] = [keep if x == rem else x for x in Fl[fi]]; vf[keep].add(fi)
        vf[rem] = set()
        Vl[keep] = tuple(p)
        Q[keep] = [x + y for x, y in zip(Q[keep], Q[rem])]
        fr = feat.pop(rem, set())
        for x in fr:
            feat[x].discard(rem)
            if x != keep: feat[x].add(keep); feat[keep].add(x)
        feat[keep].discard(rem)
        rank[keep] = max(rank[keep], rank[rem]) if rank[rem] < 3 else rank[keep]
        stamp[rem] = -1; stamp[keep] += 1; done += 1
        ring = nbrs(keep)
        for x in ring: stamp[x] += 1
        seen = set()
        for x in ring:
            push(keep, x)
            for y in nbrs(x):
                if y != keep and (x, y) not in seen and (y, x) not in seen and stamp[y] >= 0:
                    seen.add((x, y)); push(x, y)
        if verbose and done % 5000 == 0:
            print('  collapses', done, 'faces', nf, flush=True)
    keepf = [i for i in range(len(Fl)) if alive[i]]
    Fo = np.array([Fl[i] for i in keepf]); Lo = np.array([lab[i] for i in keepf])
    used = np.unique(Fo); remap = -np.ones(nV, int); remap[used] = np.arange(len(used))
    Vo = np.array([Vl[i] for i in used])
    return Vo, remap[Fo], Lo, dict(eps=eps, fixed_seam_vertices=len(fixed), seam_edges_dense=len(seam), chains=len(ch),
                                   sharp=nsharp, collapses=done, faces=int(len(Fo)), stalled=bool(nf > target),
                                   relax_levels=levels, relax_final=relax[0], refused=dict(why),
                                   fixed_mask=np.isin(used, list(fixed)))
