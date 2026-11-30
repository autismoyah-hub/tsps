"""Questions 1 and 3: where the faces go, how the surface is split, how joints and plates are built, per anatomical
region, on the assembled rest/bind mesh (geometry and topology do not change with posing; pictures in pose are in
proportions.py).
usage: measure_regions.py [KEY..]   -> data/regions.json (one record per mesh)
"""
import sys, os, collections, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy.spatial import cKDTree
from common import *
from segment import segment

BODY = ['head', 'torso', 'arms', 'legs', 'props']

def scale_of(key):
    if key in BOSSES: return boss_def(key)['scale']
    return json.loads(pathlib.Path(OURS[key]['path']).read_text()).get('scale', [128, 128])

def wq(x, w, q):
    if len(x) == 0: return None
    o = np.argsort(x); x, w = np.asarray(x)[o], np.asarray(w)[o]; c = np.cumsum(w)
    return float(x[min(np.searchsorted(c, q * c[-1]), len(x) - 1)])

def measure(key):
    s = segment(key); m = s['m']; V, F, C = m['V'], m['F'], m['C']
    drawn = s['drawn']; reg = s['region']; home = s['home']
    area, unit, cen = face_geometry(V, F)
    # outward orientation decided on the opaque body
    body = drawn & np.isin(reg, BODY)
    ctr = (cen[body] * area[body, None]).sum(0) / max(area[body].sum(), 1e-9)
    sign = 1.0 if float(((cen[body] - ctr) * unit[body]).sum(1) @ area[body]) >= 0 else -1.0
    unit = unit * sign
    out = dict(key=key, name=BOSSES[key]['name'] if key in BOSSES else OURS[key]['name'], family=BOSSES[key]['fam'] if key in BOSSES else 'ours',
               verdict=None if key in BOSSES else OURS[key]['verdict'], weighted=bool(m['weighted']), scale=scale_of(key))
    nd = int(drawn.sum()); out['faces_drawn'] = nd; out['faces_stored'] = int(len(F)); out['vertices'] = int(len(V))
    out['faces_translucent'] = int(s['trans'].sum()); out['faces_alpha254'] = int(s['special'].sum()); out['faces_undrawn'] = int((~drawn).sum())
    Vb = V[np.unique(F[body])]; H = float(Vb[:, 1].max() - Vb[:, 1].min()); out['body_height_units'] = H
    out['body_extent_units'] = (Vb.max(0) - Vb.min(0)).round().tolist()
    tot_all = float(area[drawn].sum()); tot_body = float(area[body].sum())
    # ------------------------------------------------ Q1 budget
    R = {}
    for r in REGIONS:
        f = drawn & (reg == r)
        R[r] = dict(faces=int(f.sum()), face_share_all=float(f.sum() / nd), area_share_all=float(area[f].sum() / tot_all))
        if r in BODY:
            R[r]['face_share_body'] = float(f.sum() / max(body.sum(), 1)); R[r]['area_share_body'] = float(area[f].sum() / tot_body)
            R[r]['density'] = R[r]['face_share_body'] / max(R[r]['area_share_body'], 1e-9) if f.sum() else None
            rel = area[f] / tot_body * 1e4
            R[r]['face_area_med_e4'] = float(np.median(rel)) if f.sum() else None
            R[r]['face_area_p10_e4'] = float(np.quantile(rel, .1)) if f.sum() else None
            R[r]['face_area_p90_e4'] = float(np.quantile(rel, .9)) if f.sum() else None
            R[r]['colours'] = int(len(set(C[f].tolist())))
            R[r]['parts'] = int(len(set(s['fp'][f].tolist())))
    # where translucent faces live anatomically
    tr = drawn & (s['trans'] | s['special'])
    out['translucent_home'] = {r: int((tr & (home == r)).sum()) for r in REGIONS if (tr & (home == r)).sum()}
    out['regions'] = R
    out['vfx_plus_ground_face_share'] = float((R['vfx']['faces'] + R['ground']['faces']) / nd)
    # ------------------------------------------------ Q3 surface: triangle shape and edge folds per region
    Fd = F[body]; regd = reg[body]; Cd = C[body]; ad = area[body]; ud = unit[body]; cd = cen[body]; idx_body = np.nonzero(body)[0]
    fp_body = s['fp'][body]
    ea = np.linalg.norm(V[Fd[:, 0]] - V[Fd[:, 1]], axis=1); eb = np.linalg.norm(V[Fd[:, 1]] - V[Fd[:, 2]], axis=1); ec = np.linalg.norm(V[Fd[:, 2]] - V[Fd[:, 0]], axis=1)
    longest = np.maximum(ea, np.maximum(eb, ec)); aspect = longest ** 2 / np.maximum(ad * 2.3094, 1e-9)
    edges = collections.defaultdict(list)
    for i, f in enumerate(Fd):
        for a, b in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])): edges[(min(a, b), max(a, b))].append(i)
    e2 = [(k, v) for k, v in edges.items() if len(v) == 2]
    ka = np.array([k for k, _ in e2]); ia = np.array([v[0] for _, v in e2]); ib = np.array([v[1] for _, v in e2])
    el = np.linalg.norm(V[ka[:, 0]] - V[ka[:, 1]], axis=1)
    fold = np.degrees(np.arccos(np.clip((ud[ia] * ud[ib]).sum(1), -1, 1)))
    concave = ((cd[ib] - cd[ia]) * ud[ia]).sum(1) > 1e-6
    paint = Cd[ia] != Cd[ib]
    for r in BODY:
        f = regd == r
        if not f.any(): continue
        R[r]['aspect_med'] = float(np.median(aspect[f])); R[r]['aspect_p90'] = float(np.quantile(aspect[f], .9))
        R[r]['sliver_share'] = float((aspect[f] > 5).mean())
        R[r]['edge_med_over_height'] = float(np.median(longest[f]) / H)
        inside = (regd[ia] == r) & (regd[ib] == r)
        if inside.any():
            L = el[inside]; fo = fold[inside]; same = ~paint[inside]; cv = concave[inside]
            R[r]['fold_med'] = wq(fo, L, .5)
            R[r]['fold_smooth_lt30'] = float(L[fo < 30].sum() / L.sum())
            R[r]['fold_firm_30_50'] = float(L[(fo >= 30) & (fo < 50)].sum() / L.sum())
            R[r]['fold_hard_ge50'] = float(L[fo >= 50].sum() / L.sum())
            R[r]['hard_over_firm'] = float(L[fo >= 50].sum() / max(L[(fo >= 30) & (fo < 50)].sum(), 1e-9))
            R[r]['concave30_same_paint'] = float(L[(fo >= 30) & cv & same].sum() / max(L.sum(), 1e-9))
            R[r]['paint_edge_share'] = float(L[~same].sum() / L.sum())
            R[r]['hard_folds_on_paint_change'] = float(L[(fo >= 50) & ~same].sum() / max(L[fo >= 50].sum(), 1e-9))
    # ------------------------------------------------ joints between regions (welded seams)
    J = {}
    cross = regd[ia] != regd[ib]
    for i in np.nonzero(cross)[0]:
        pair = '|'.join(sorted((regd[ia[i]], regd[ib[i]])))
        J.setdefault(pair, []).append(i)
    joints = {}
    for pair, ii in J.items():
        ii = np.array(ii); L = el[ii]; fo = fold[ii]
        verts = set(ka[ii].ravel().tolist())
        joints[pair] = dict(edges=int(len(ii)), ring_vertices=len(verts), length_over_height=float(L.sum() / H), fold_med=wq(fo, L, .5),
                            hard_share=float(L[fo >= 50].sum() / L.sum()), smooth_share=float(L[fo < 30].sum() / L.sum()),
                            paint_change_share=float(L[paint[ii]].sum() / L.sum()), concave_share=float(L[concave[ii] & (fo >= 30)].sum() / L.sum()))
    out['region_joints'] = joints
    # ------------------------------------------------ joints between PARTS inside limbs: ring at the joint vs ring mid-part
    rings = {}
    for r in ('arms', 'legs', 'torso', 'head'):
        fr = regd == r
        if fr.sum() < 20: continue
        jring, mring = [], []
        parts = collections.Counter(fp_body[fr].tolist())
        for p, n in parts.items():
            if n < 12: continue
            sel = fr & (fp_body == p)
            Fp = Fd[sel]; vs = np.unique(Fp); P = V[vs]
            c0 = P.mean(0); u, sv, vt = np.linalg.svd(P - c0, full_matrices=False); ax = vt[0]
            pe = set()
            for f in Fp:
                for a, b in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])): pe.add((min(a, b), max(a, b)))
            pe = np.array(list(pe)); d0 = (V[pe[:, 0]] - c0) @ ax; d1 = (V[pe[:, 1]] - c0) @ ax
            mring.append(int(((d0 < 0) != (d1 < 0)).sum()))
        # joint rings: vertices shared by faces of two different parts in this region
        pr = collections.defaultdict(set)
        sel = (regd[ia] == r) & (regd[ib] == r) & (fp_body[ia] != fp_body[ib])
        for i in np.nonzero(sel)[0]:
            pr[tuple(sorted((fp_body[ia[i]], fp_body[ib[i]])))].update(ka[i].tolist())
        big = [len(v) for k, v in pr.items() if parts.get(k[0], 0) >= 12 and parts.get(k[1], 0) >= 12]
        rings[r] = dict(mid_part_ring_med=float(np.median(mring)) if mring else None, mid_part_ring_p90=float(np.quantile(mring, .9)) if mring else None,
                        joint_ring_med=float(np.median(big)) if big else None, joint_ring_p90=float(np.quantile(big, .9)) if big else None,
                        joints=len(big), parts=len([p for p, n in parts.items() if n >= 12]))
    out['rings'] = rings
    # ------------------------------------------------ shells: one skin and the pieces laid on it
    parent = {int(v): int(v) for v in np.unique(Fd)}
    def find(i):
        while parent[i] != i: parent[i] = parent[parent[i]]; i = parent[i]
        return i
    for f in Fd:
        a = find(int(f[0])); parent[find(int(f[1]))] = a; parent[find(int(f[2]))] = a
    sh = np.array([find(int(f[0])) for f in Fd]); cnt = collections.Counter(sh.tolist())
    main = cnt.most_common(1)[0][0]
    out['shells'] = len(cnt); out['largest_shell_share'] = cnt[main] / len(Fd)
    out['shells_by_region'] = {r: len(set(sh[regd == r].tolist())) for r in BODY if (regd == r).any()}
    out['main_shell_region_faces'] = {r: int(((sh == main) & (regd == r)).sum()) for r in BODY if (regd == r).any()}
    mv = np.unique(Fd[sh == main]); vpart = s['vp']
    # the main skin as a dense point sample of its SURFACE (vertices plus points inside every triangle), each point
    # remembering its nearest corner (for the part / bone it follows)
    rng_ = np.random.default_rng(239); pts = [V[np.unique(Fd)]]; own = [np.unique(Fd)]
    nper = np.clip((ad / max(ad.sum(), 1) * 80000).astype(int), 2, 200)
    for f_, k_ in zip(Fd, nper):
        u_ = rng_.random((k_, 2)); flip = u_.sum(1) > 1; u_[flip] = 1 - u_[flip]
        P_ = V[f_[0]] + u_[:, :1] * (V[f_[1]] - V[f_[0]]) + u_[:, 1:] * (V[f_[2]] - V[f_[0]])
        w_ = np.stack([1 - u_.sum(1), u_[:, 0], u_[:, 1]], 1); pts.append(P_); own.append(f_[np.argmax(w_, 1)])
    pts_all = np.concatenate(pts); own_all = np.concatenate(own)
    vshell = {}
    for f_, k_ in zip(Fd, sh): vshell[int(f_[0])] = k_; vshell[int(f_[1])] = k_; vshell[int(f_[2])] = k_
    shell_of_pt = np.array([vshell[int(v)] for v in own_all])
    tree = cKDTree(pts_all[shell_of_pt == main]); own_main = own_all[shell_of_pt == main]
    pieces = []
    for k, n in cnt.items():
        if k == main or n < 4: continue
        fs = sh == k; vs = np.unique(Fd[fs]); d, j = tree.query(V[vs]); j = np.searchsorted(mv, own_main[j])
        other = shell_of_pt != k; d_any, _ = cKDTree(pts_all[other]).query(V[vs])
        e_open = 0; e_tot = 0
        for f in Fd[fs]:
            for a, b in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])):
                e_tot += 1; e_open += len(edges[(min(a, b), max(a, b))]) == 1
        lh = lambda c: hsl(c)[2]
        mreg = collections.Counter(regd[fs].tolist()).most_common(1)[0][0]
        # paint contrast with the skin under it: lightness of the piece's faces vs skin faces nearest its centroid
        pieces.append(dict(faces=int(n), region=mreg, gap_med=float(np.median(d)) / H, gap_med_units=float(d.min()), touch_share=float((d <= 3).mean()), closest_any=float(d_any.min()), near_any=int((d_any <= 3).sum()), touch_any=float((d_any <= 3).mean()),
                           same_part_as_skin=float((vpart[vs] == vpart[mv[j]]).mean()) if not m['weighted'] else float(np.mean([
                               set(t[0] for t in m['W'][a]) & set(t[0] for t in m['W'][mv[b]]) != set() for a, b in zip(vs, j)])),
                           open_edge_share=e_open / e_tot))
    out['pieces'] = dict(count=len(pieces), faces=int(sum(p['faces'] for p in pieces)),
                         gap_med_units=float(np.median([p['gap_med_units'] for p in pieces])) if pieces else None,
                         same_part_share_med=float(np.median([p['same_part_as_skin'] for p in pieces])) if pieces else None,
                         open_share_med=float(np.median([p['open_edge_share'] for p in pieces])) if pieces else None,
                         touch_share_med=float(np.median([p['touch_share'] for p in pieces])) if pieces else None,
                         closest_any_med=float(np.median([p['closest_any'] for p in pieces])) if pieces else None,
                         touching_pieces=int(sum(1 for p in pieces if p['closest_any'] <= 3)),
                         list=sorted([dict(faces=p['faces'], region=p['region'], closest_units=round(p['gap_med_units'], 1), touch=round(p['touch_share'], 2), closest_any=round(p['closest_any'], 1), near_any=p['near_any'], touch_any=round(p['touch_any'], 2), same_part=round(p['same_part_as_skin'], 2), open=round(p['open_edge_share'], 2)) for p in pieces], key=lambda q: -q['faces'])[:12],
                         by_region=dict(collections.Counter(p['region'] for p in pieces)),
                         faces_by_region={r: int(sum(p['faces'] for p in pieces if p['region'] == r)) for r in BODY})
    # ------------------------------------------------ small painted/modelled marks and their size at game scale
    sc = np.array(scale_of(key), float)
    nb = len(Fd); par = list(range(nb))
    def f2(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for k, v in edges.items():
        for j in v[1:]:
            if Cd[v[0]] == Cd[j]: par[f2(j)] = f2(v[0])
    roots = np.array([f2(i) for i in range(nb)]); ra = collections.Counter()
    for r_, a_ in zip(roots, ad): ra[r_] += a_
    marks = []
    for r_, a_ in ra.items():
        if a_ > 0.012 * tot_body: continue
        ff = np.nonzero(roots == r_)[0]; vs = np.unique(Fd[ff]); P = V[vs]
        ext = float(np.max(P.max(0) - P.min(0))) * sc[0] / 128
        marks.append((ext, regd[ff[0]], a_))
    px = np.array([e * 0.445 for e, _, _ in marks])
    out['marks'] = dict(count=len(marks), under_2px_share=float((px < 2).mean()) if len(px) else None, med_px=float(np.median(px)) if len(px) else None,
                        by_region={r: int(sum(1 for e, rr, a in marks if rr == r)) for r in BODY})
    return out

if __name__ == '__main__':
    keys = sys.argv[1:] or list(BOSSES) + list(OURS)
    path = DATA / 'regions.json'
    allr = json.loads(path.read_text()) if path.exists() else {}
    for k in keys:
        allr[k] = measure(k); print(k, allr[k]['faces_drawn'], {r: round(v['face_share_all'], 3) for r, v in allr[k]['regions'].items()})
    jdump(path, allr)
