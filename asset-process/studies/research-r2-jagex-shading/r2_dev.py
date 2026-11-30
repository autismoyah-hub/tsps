"""r2_dev.py: tune osrs_paint_v2 on a DEV set of real models that are NOT the proof's test meshes.
P r2_dev.py -> prints r_z / mae per config; data/dev.json. Test meshes (torva, dizana, vorkath) are never used here."""
import itertools, json, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import r2lib as R, r2_features as RF, r2_proof as PR
import osrs_paint_v2 as P2
DEV = ['oathplate', 'justiciar', 'tbow', 'sol', 'araxxor', 'pillar']

def run(configs):
    pre = {k: PR.setup(k) for k in DEV}
    res = {}
    for name, (over, glob) in configs.items():
        for g, v in glob.items(): setattr(P2, g, v)
        rz = {}; rr = {}
        for k, (T, keys, base, cls, roles) in pre.items():
            V, F = RF.yup(T['M']); opn = RF.openness(k)
            rec = {m: P2.recipe(cls[m], base[m], **over) for m in base}
            a = P2.paint_faces(V, F, list(keys), rec, openness=opn)
            b = P2.paint_faces(V, F, list(keys), rec, roles=list(roles), openness=opn)
            rz[k] = PR.score(T, PR.colours_full(T['M'], keys, a['h'], a['s'], a['l']))['r_z']
            rr[k] = PR.score(T, PR.colours_full(T['M'], keys, b['h'], b['s'], b['l']))['r_z']
        res[name] = dict(auto=rz, roles=rr, auto_med=float(np.median(list(rz.values()))), roles_med=float(np.median(list(rr.values()))))
        print(f"{name:28s} auto med {res[name]['auto_med']:+.2f} " + ' '.join(f'{v:+.2f}' for v in rz.values()) +
              f" | roles med {res[name]['roles_med']:+.2f} " + ' '.join(f'{v:+.2f}' for v in rr.values()), flush=True)
    return res

if __name__ == '__main__':
    cfg = {}
    # baselines: v1 on dev
    for up, ao, cr, hg in itertools.product((0.1, 0.3, 0.5), (0.2, 0.5, 0.8), (0.0, 0.25), (0.0, 0.2)):
        cfg[f'up{up} ao{ao} cr{cr} h{hg}'] = (dict(up=up, ao=ao, crease=cr, height=hg, ao_cap=None), {})
    res = run(cfg)
    best = max(res, key=lambda k: res[k]['auto_med'])
    print('BEST auto', best, res[best]['auto_med'])
    rf = {}
    over = cfg[best][0]
    for bf, rfld in itertools.product((0.0, 0.25, 0.5), (0.0, 0.25)):
        rf[f'{best} body{bf} role{rfld}'] = (over, dict(ROLE_BODY_FIELD=bf, ROLE_FIELD=rfld))
    res2 = run(rf)
    (R.DATA / 'dev.json').write_text(json.dumps(dict(grid=res, roles=res2, best=best), indent=1))
