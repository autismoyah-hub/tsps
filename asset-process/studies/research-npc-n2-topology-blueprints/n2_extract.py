"""n2_extract.py: blueprint raw data -> data/extract.json.  PRIVATE (cache-derived).  UNTESTED.
  * station tables (body along the length for dragons / monsters, along the height for humanoids and monsters)
  * skull / jaw stations for every subject with a head, Vorkath head parts dissected label by label
  * colour accents (cache HSL faces): share, regions, recessed share (the 'core / furnace' relief question)
"""
import sys, pathlib, json; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np
import n2lib as N, n2anat as A
FA = A.FA

# Vorkath head parts, named by looking at work/partmaps/vorkath-head.png (side, front, top, below)
VORKATH_HEAD_NAMES = {
    160: 'cranium + snout + upper fang row (one welded block)', 158: 'lower jaw + lower tooth row',
    157: 'mouth floor / tongue', 147: 'brow horn R (long swept)', 149: 'brow horn L (long swept)',
    146: 'horn base / brow ridge R', 148: 'horn base / brow ridge L', 150: 'cheek spike R (main)', 151: 'cheek spike R (tip)',
    152: 'cheek spike R (small)', 153: 'cheek spike L (main)', 155: 'cheek spike L (small)', 144: 'eye L (inner)',
    145: 'eye L / socket', 161: 'cheek / jaw hinge (centre-line label)', 165: 'cheek / jaw hinge (centre-line label)',
}
VORKATH_COLLAR = {163: 'occipital crest spike', 164: 'occipital collar block (skull -> neck ring)', 166: 'nape plate',
                  168: 'neck crest spike 1', 169: 'neck crest plate', 170: 'neck crest spike 2', 171: 'throat plate'}


def samples(key):
    p = N.posed(key); ff = N.form_faces(k_ := key); _, fr = N.regions(key)
    keep = ff & (fr != 'other')
    V = p['V']; F = p['F'][keep]; R = fr[keep]
    _, _, _, _, area = FA.tri_geom(V, F)
    ok = area > 1e-9
    F, R, area = F[ok], R[ok], area[ok]
    P, idx = FA.sample_points(V, F, area, n=40000, seed=3)
    U = V[np.unique(F)]
    return dict(V=V, F=F, R=R, area=area, P=P, PR=R[idx], H=float(np.ptp(U[:, 1])), lo=U.min(0), hi=U.max(0),
                C=np.asarray(p['C'])[keep][ok], keepidx=np.nonzero(keep)[0][ok])


def head_stations(S, n=8):
    hm = np.isin(S['PR'], ('skull', 'jaw', 'head'))
    if hm.sum() < 50: return None
    Q = S['P'][hm]; z0, z1 = Q[:, 2].min(), Q[:, 2].max(); Lh = z1 - z0
    rows = []
    for reg in ('skull', 'jaw', 'head'):
        m = S['PR'] == reg
        if m.sum() < 30: continue
        st = A.stations_along(S['P'], S['PR'], (reg,), 'z', n, Lh, lo_hi=(z0, z1))
        for r in st:
            for kk in ('centre_h_H', 'width_H', 'height_H'):
                if kk in r: r[kk.replace('_H', '_Lh')] = r.pop(kk)
        rows.append(dict(region=reg, stations=st))
    return dict(head_length_H=float(Lh / S['H']), note='t: 0 = back of head, 1 = snout tip; sizes / head length', tables=rows)


def dissect(S, names, key):
    pid = N.parts(key)
    F = S['F']; fp = pid[F[:, 0]]
    hm = np.isin(S['R'], ('skull', 'jaw', 'horns'))
    Hv = S['V'][np.unique(F[hm])]
    z0, z1 = Hv[:, 2].min(), Hv[:, 2].max(); h0, h1 = Hv[:, 1].min(), Hv[:, 1].max(); x0, x1 = Hv[:, 0].min(), Hv[:, 0].max()
    Lh = z1 - z0
    e, f1, f2, ang, el, sgn, _, _ = A.dihedrals(S['V'], F)
    rows = []
    for q, nm in names.items():
        m = fp == q
        if not m.any(): continue
        Vq = S['V'][np.unique(F[m])]
        em = m[f1] & m[f2]
        a = ang[em]
        rows.append(dict(part=int(q), name=nm, tris=int(m.sum()), region=str(S['R'][m][0]),
                         pos_front=round(float(1 - (Vq[:, 2].mean() - z0) / Lh), 3),
                         pos_up=round(float((Vq[:, 1].mean() - h0) / (h1 - h0)), 3),
                         pos_side=round(float((Vq[:, 0].mean() - (x0 + x1) / 2) / ((x1 - x0) / 2)), 3),
                         len_Lh=round(float(np.ptp(Vq[:, 2]) / Lh), 3), height_Lh=round(float(np.ptp(Vq[:, 1]) / Lh), 3),
                         width_Lh=round(float(np.ptp(Vq[:, 0]) / Lh), 3),
                         median_internal_crease_deg=round(float(np.median(a[a >= 8])), 1) if (a >= 8).any() else None,
                         hard_edge_share=round(float(el[em][a >= 75].sum() / max(el[em].sum(), 1e-9)), 3)))
    rows.sort(key=lambda r: -r['tris'])
    return dict(head_length_H=float(Lh / S['H']), head_tris=int(hm.sum()), parts=rows,
                frame='pos_front 0 back .. 1 snout tip; pos_up 0 bottom .. 1 top of the head; pos_side -1 .. 1; sizes / head length')


def accents(S):
    C = S['C'].astype(int)
    light = C & 127; sat = (C >> 7) & 7
    base = np.median(light)
    acc = (light >= base + 30) | ((sat >= 5) & (light >= base + 12))
    out = dict(body_light_median=float(base), accent_area_share=float(S['area'][acc].sum() / S['area'].sum()))
    if not acc.any(): return out
    out['accent_regions'] = {r: round(float(S['area'][acc & (S['R'] == r)].sum() / S['area'][acc].sum()), 3) for r in sorted(set(S['R'][acc].tolist()))}
    # recess: neighbours (sharing an edge, not accent) standing in front of the accent face's plane
    e, f1, f2, ang, el, sgn, Fw, Pw = A.dihedrals(S['V'], S['F'])
    cen = Pw[Fw].mean(1)
    n = np.cross(Pw[Fw[:, 1]] - Pw[Fw[:, 0]], Pw[Fw[:, 2]] - Pw[Fw[:, 0]]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    off = np.zeros(len(S['F'])); cnt = np.zeros(len(S['F']))
    for a_, b_ in ((f1, f2), (f2, f1)):
        m = acc[a_] & ~acc[b_]
        d = ((cen[b_[m]] - cen[a_[m]]) * n[a_[m]]).sum(1)
        np.add.at(off, a_[m], d); np.add.at(cnt, a_[m], 1)
    has = cnt > 0
    rec = has & (off / np.maximum(cnt, 1) > 0.5)
    out['accent_border_faces'] = int(has.sum())
    out['recessed_share_of_border'] = float(S['area'][rec].sum() / max(S['area'][has].sum(), 1e-9))
    return out


res = {}
for k, s in N.SUBJECTS.items():
    S = samples(k); fam = s['fam']
    r = dict(fam=fam, H=S['H'])
    if fam in ('dragon', 'monster'):
        r['body_stations'] = A.stations_along(S['P'], S['PR'], ('skull', 'jaw', 'head', 'neck', 'torso', 'tail', 'carapace'), 'z', 20, S['H'])
    if fam in ('humanoid', 'monster'):
        r['height_stations'] = A.stations_along(S['P'], S['PR'], ('head', 'torso', 'leg', 'skull', 'jaw', 'neck', 'carapace', 'tail'), 'h', 20, S['H'])
    hs = head_stations(S)
    if hs: r['head_stations'] = hs
    r['accents'] = accents(S)
    if k == 'vorkath':
        r['skull_dissection'] = dissect(S, VORKATH_HEAD_NAMES, k)
        r['collar_dissection'] = dissect(S, VORKATH_COLLAR, k)
    res[k] = r
    print(k, 'ok', flush=True)
N.jdump(N.DATA / 'extract.json', res)
