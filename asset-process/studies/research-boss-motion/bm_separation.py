"""Which motioncheck measures separate real attacks from our judged ones? Leave-one-boss-out: each real boss's attacks
are marked against the band of the OTHER eight; ours against all nine. -> data/separation.json (+ printed table)
usage: bm_separation.py   (needs data/measure-*.json; joint steps via motioncheck.joint_steps, classic only)"""
import sys, json, pathlib, collections
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import bmlib as M, bm_measure as ME, motioncheck as MC

NAMES = ['v_peak', 'v_median', 'snap', 'disp_max', 'disp_tip_max', 'break', 'break512', 'lag4', 'bounce', 'top', 'step_med', 'step_p90', 'hold', 'anticip']
GET = {n: g for n, _, g, _ in MC.METRICS}


def attacks(key):
    d = json.loads((M.DATA / f'measure-{key}.json').read_text()); body = ME.body_vertices(key)[0]; out = []
    for q in d['seqs']:
        if q['role'] in M.ATTACK_ROLES and 'error' not in q and q['cycles'] <= 400:
            q = dict(q); q['joint_steps'] = MC.joint_steps(key, q['sid'], body); out.append(q)
    return out


def main():
    A = {k: attacks(k) for k in M.SUBJECTS}
    res = {}
    for n in NAMES:
        g = GET[n]; row = dict(real_low=0, real_high=0, real_n=0, ours=[])
        for b in M.REAL:
            others = [g(q) for k in M.REAL if k != b for q in A[k] if g(q) is not None]
            for q in A[b]:
                v = g(q)
                if v is None: continue
                row['real_n'] += 1; row['real_low'] += v < min(others); row['real_high'] += v > max(others)
        allr = [g(q) for k in M.REAL for q in A[k] if g(q) is not None]
        for k in M.OURS:
            for q in A[k]:
                v = g(q)
                if v is None: continue
                row['ours'].append(dict(key=k, sid=q['sid'], value=v, mark='LOW' if v < min(allr) else ('HIGH' if v > max(allr) else ('low' if v < np.percentile(allr, 25) else ('high' if v > np.percentile(allr, 75) else 'ok')))))
        res[n] = row
    print(f"{'measure':14s} real attacks flagged LOW / HIGH when held out (of n) | ours (sentinel, ray, Unsetting A, B)")
    for n, r in res.items():
        print(f"{n:14s} {r['real_low']:2d} / {r['real_high']:2d} of {r['real_n']:2d}   | " + ', '.join(f"{o['key']} {o['value']:.2f} {o['mark']}" for o in r['ours']))
    M.jdump(M.DATA / 'separation.json', res)


if __name__ == '__main__':
    main()
