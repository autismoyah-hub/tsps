"""Follow-through measured on POSES, not on speed: in each attack, the cycle at which every region (and every classic
joint) reaches its extreme (furthest from the stand pose), relative to the torso's extreme.
A classic frame changes every joint on the same cycle, so speed peaks coincide; overlap shows up as joints reaching
their extremes on DIFFERENT frames.   usage: bm_lag.py -> data/lag.json (+ printed summary)
"""
import sys, json, pathlib, collections
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import bmlib as M
import bm_measure as ME


def main():
    out = {}; pooled = collections.defaultdict(list); pooled_ours = collections.defaultdict(list)
    for key in M.SUBJECTS:
        body, reg, _ = ME.body_vertices(key); P0, _ = ME.stand_ref(key)
        d = json.loads((M.DATA / f'measure-{key}.json').read_text()); H = d['H']
        for q in d['seqs']:
            if q.get('role') not in M.ATTACK_ROLES or 'error' in q or q['cycles'] > 400: continue
            r = M.track(key, q['sid']); pc = M.per_cycle(r); T = len(pc)
            res = {}
            for nm in ('torso', 'arms', 'props', 'head', 'legs', 'vfx'):
                sel = body & (reg == nm) if nm != 'vfx' else (reg == 'vfx')
                if sel.sum() < 8: continue
                dist = np.linalg.norm(r['poses'][:, sel] - P0[sel][None], axis=-1).mean(1)[pc] / H * 100
                res[nm] = dict(extreme_cycle=int(dist.argmax()), extreme_pct=float(dist.max()))
            if 'torso' in res:
                for nm, v in res.items():
                    v['lag'] = v['extreme_cycle'] - res['torso']['extreme_cycle']
                    if nm != 'torso': (pooled_ours if M.SUBJECTS[key]['group'] == 'ours' else pooled)[nm].append(v['lag'])
            out[f"{key}:{q['sid']}"] = dict(role=q['role'], cycles=T, regions=res)
            print(key, q['sid'], q['role'], T, ' '.join(f"{k}@{v['extreme_cycle']}({v.get('lag', 0):+d})" for k, v in res.items()))
    summ = {k: dict(n=len(v), median=float(np.median(v)), p25=float(np.percentile(v, 25)), p75=float(np.percentile(v, 75)),
                    share_later=float(np.mean(np.array(v) > 0)), share_same=float(np.mean(np.array(v) == 0))) for k, v in pooled.items()}
    summ_o = {k: dict(n=len(v), median=float(np.median(v))) for k, v in pooled_ours.items()}
    print('REAL', json.dumps(summ, indent=1)); print('OURS', json.dumps(summ_o))
    M.jdump(M.DATA / 'lag.json', dict(per_sequence=out, real=summ, ours=summ_o))


if __name__ == '__main__':
    main()
