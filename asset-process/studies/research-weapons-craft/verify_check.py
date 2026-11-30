"""verify_check.py: weaponcheck.py against the 17 real items (must have no FAIL) and against damaged copies (each must
FAIL on the check it targets). Real items are run twice: from the cache (item:/ground:/@female) and from .bin files
written through the project's own encoder (itemlib.save_bin, as an author's export would be), and the two runs must
give the same level on every row.

  P verify_check.py            -> data/verify-check.json, data/verify-check.txt ; exit 0 when every expectation holds
Files written: data/bins/ (real copies and damaged copies; private, never committed).
"""
import json, math, sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import wlib as W  # noqa: E402
import weaponcheck as C  # noqa: E402

BINS = W.DATA / 'bins'


def to_bin(m, path, **kw):
    mm = dict(m)
    mm['V'] = np.rint(np.array(m['vertices'], float)).astype(np.int32).reshape(-1, 3)
    mm['F'] = np.array(m['faces'], np.int32).reshape(-1, 3)
    if not mm.get('priorities'):
        mm['priorities'] = [m.get('uniform_priority') or 0] * len(mm['F'])
    V = kw.pop('V', None)
    W.IL.save_bin(path, mm, V=V, **kw)
    return path


def real_bins(iid):
    BINS.mkdir(parents=True, exist_ok=True)
    w = to_bin(W.worn(iid, 0), BINS / f'{iid}-worn.bin')
    g = to_bin(W.ground(iid), BINS / f'{iid}-ground.bin')
    fm = W.worn(iid, 1)
    f = to_bin(fm, BINS / f'{iid}-female.bin') if fm else None
    return w, g, f


def levels(R):
    return {r['check']: r['level'] for r in R.rows}


def rot(axis, deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    if axis == 'x':
        return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
    if axis == 'z':
        return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def damaged(iid, cls, kind):
    """returns (worn path, ground path or None, expected failing check)."""
    m = W.worn(iid, 0)
    V = np.array(m['vertices'], float)
    c, vec, lo, hi = W.pca(V)
    out = BINS / 'damaged' / f'{iid}-{kind}.bin'
    out.parent.mkdir(parents=True, exist_ok=True)
    nv, nf = len(V), len(m['faces'])
    gpath = None
    if kind == 'unlabelled':
        to_bin(m, out, vertex_skins=[0] * nv); exp = 'labels.all_labelled'
    elif kind == 'priority4':
        to_bin(m, out, priorities=[4] * nf); exp = 'priority.opaque'
    elif kind == 'wrong_labels':
        lab = 50 if cls == 'shield' else 161
        to_bin(m, out, vertex_skins=[lab] * nv); exp = 'labels.scheme'
    elif kind == 'off_hand':
        d = np.array([40.0, 0, 0]) * (1 if cls == 'shield' else -1)
        to_bin(m, out, V=np.rint(V + d)); exp = 'grip.contact'
    elif kind == 'upright':
        if cls == 'shield':
            R = rot('z', 90); exp = 'bind.plate_faces_out'
        else:
            R = rot('x', 90); exp = 'bind.axis_level'
        h = W.hands()[28 if cls == 'shield' else 27] * [1, -1, 1]      # rotate about the hand (cache coords)
        to_bin(m, out, V=np.rint((V - h) @ R.T + h)); exp = exp
    elif kind == 'thinned':
        P = (V - c) @ vec
        if cls == 'shield':
            P[:, 2] *= 0.12; exp = 'members.plate_thickness'          # paper-thin plate
        else:
            P[:, 1:] *= 0.12; exp = 'members.p10_cross_section'
        to_bin(m, out, V=np.rint(P @ vec.T + c))
    elif kind == 'stretched':
        P = (V - c) @ vec
        P[:, 0] *= 2.6
        h = W.hands()[28 if cls == 'shield' else 27] * [1, -1, 1]
        Q = P @ vec.T + c
        to_bin(m, out, V=np.rint(Q - (Q.mean(0) - V.mean(0)))); exp = 'span.length'
    elif kind == 'flat_paint':
        A = W.arrays(m)
        mats, seeds = W.materials(A['h'], A['s'], A['area'])
        col = np.array(m['colors'])
        for k in np.unique(mats):
            sel = mats == k
            vals, cnt = np.unique(col[sel], return_counts=True)
            col[sel] = vals[np.argmax(cnt)]
        to_bin(m, out, colors=col.tolist()); exp = 'paint.main_tones'
    elif kind == 'grip_moved':
        ax = vec[:, 0]
        L = hi[0] - lo[0]
        shift = 0.40 * L if cls == 'bow' else 0.37 * L
        sign = 1.0
        # move along the axis so the hand slides toward the far end (bows) / toward the middle (1h)
        hc = W.hands()[27] * [1, -1, 1]
        t = (hc - c) @ ax
        if cls == '1h':
            sign = 1.0 if t > 0 else -1.0
        to_bin(m, out, V=np.rint(V + sign * shift * ax)); exp = 'grip.station'
    elif kind == 'narrow_string':
        roots = W.shells(np.array(m['faces']), nv)
        Vn = V.copy()
        for r in np.unique(roots):
            vi = np.where(roots == r)[0]
            if len(vi) < 3:
                continue
            cc, vv, l2, h2 = W.pca(V[vi])
            e = h2 - l2
            if e[0] > 20 and e[1] < 3:
                P = (V[vi] - cc) @ vv; P[:, 1] *= 0.45; Vn[vi] = P @ vv.T + cc
        to_bin(m, out, V=np.round(Vn)); exp = 'members.ribbon_width'
    elif kind == 'ground_tilted':
        g = W.ground(iid)
        G = np.array(g['vertices'], float)
        gc, gv, _, _ = W.pca(G)
        R = rot('x', 35) if abs(gv[0, 0]) < 0.7 else rot('z', 35)
        gpath = to_bin(g, BINS / 'damaged' / f'{iid}-ground-tilted.bin', V=np.rint((G - gc) @ R.T + gc))
        to_bin(m, out); exp = 'ground.lies_flat'
    else:
        raise KeyError(kind)
    return out, gpath, exp


CONTROLS = {
    'bow': (20997, ['unlabelled', 'priority4', 'wrong_labels', 'off_hand', 'upright', 'thinned', 'stretched',
                    'flat_paint', 'grip_moved', 'ground_tilted']),
    '2h': (22325, ['unlabelled', 'priority4', 'wrong_labels', 'off_hand', 'upright', 'thinned', 'stretched',
                   'flat_paint', 'ground_tilted']),
    '1h': (26219, ['unlabelled', 'priority4', 'wrong_labels', 'off_hand', 'upright', 'thinned', 'stretched',
                   'flat_paint', 'grip_moved', 'ground_tilted']),
    'shield': (22002, ['unlabelled', 'priority4', 'wrong_labels', 'off_hand', 'upright', 'thinned', 'stretched',
                       'flat_paint', 'ground_tilted']),
    'bow-string': (27610, ['narrow_string']),
}


def main():
    log, ok_all = [], True
    res = dict(real=[], controls=[])
    for s in W.STUDY:
        iid, cls = s['id'], s['cls']
        Ri, _ = C.check(f'item:{iid}', cls, f'ground:{iid}', f'item:{iid}@female')
        w, g, f = real_bins(iid)
        Rb, _ = C.check(str(w), cls, str(g), str(f) if f else None)
        li, lb = levels(Ri), levels(Rb)
        same = li == lb
        fails = [k for k, v in li.items() if v == 'FAIL']
        warns = [k for k, v in li.items() if v == 'WARN']
        ok = not fails and same and not [k for k, v in lb.items() if v == 'FAIL']
        ok_all &= ok
        res['real'].append(dict(id=iid, cls=cls, verdict=Ri.worst(), bin_verdict=Rb.worst(), same_levels=same,
                                fails=fails, warns=warns, bin_diff={k: (li.get(k), lb.get(k)) for k in set(li) | set(lb)
                                                                    if li.get(k) != lb.get(k)}))
        log.append(f"REAL    {iid:6d} {s['short'][:22]:22s} {cls:6s} item {Ri.worst():4s} bin {Rb.worst():4s} "
                   f"same-levels {same}  {'OK' if ok else 'PROBLEM'}  warns {warns}")
    for key, (iid, kinds) in CONTROLS.items():
        cls = key.split('-')[0]
        for kind in kinds:
            wpath, gpath, exp = damaged(iid, cls, kind)
            R, _ = C.check(str(wpath), cls, str(gpath) if gpath else f'ground:{iid}')
            lv = levels(R)
            hit = lv.get(exp) == 'FAIL'
            others = sorted(k for k, v in lv.items() if v == 'FAIL' and k != exp)
            ok_all &= hit and R.worst() == 'FAIL'
            res['controls'].append(dict(id=iid, cls=cls, damage=kind, expected=exp, expected_level=lv.get(exp),
                                        verdict=R.worst(), other_fails=others))
            log.append(f"CONTROL {iid:6d} {cls:6s} {kind:14s} expects {exp:28s} -> {str(lv.get(exp)):4s} verdict "
                       f"{R.worst():4s} {'OK' if hit else 'MISSED'}  also {others}")
    log.append('ALL EXPECTATIONS HOLD' if ok_all else 'SOME EXPECTATION FAILED')
    print('\n'.join(log))
    (W.DATA / 'verify-check.txt').write_text('\n'.join(log) + '\n')
    (W.DATA / 'verify-check.json').write_text(json.dumps(res, indent=1))
    sys.exit(0 if ok_all else 1)


if __name__ == '__main__':
    main()
