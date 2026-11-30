"""Question 1, as a rule: how Jagex sizes a region's face budget from its surface share.
Fit over every body region (head, torso, arms, legs, props) of the eleven real bosses:
    face share = c * (surface share) ** k        (log-log least squares; k = 1 means uniform face size)
and the residual by region (which regions get MORE faces than their surface asks for).
usage: budget_fit.py -> data/budget-fit.json"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from common import *
R = json.loads((DATA / 'regions.json').read_text())
BODY = ['head', 'torso', 'arms', 'legs', 'props']
def fit(keys):
    x, y, lab = [], [], []
    for k in keys:
        for r in BODY:
            g = R[k]['regions'][r]
            if g['faces'] >= 20 and g.get('area_share_body', 0) > 0.005:
                x.append(np.log(g['area_share_body'])); y.append(np.log(g['face_share_body'])); lab.append((k, r))
    x, y = np.array(x), np.array(y); A = np.stack([x, np.ones_like(x)], 1)
    (k_, c_), *_ = np.linalg.lstsq(A, y, rcond=None)
    res = y - (k_ * x + c_)
    by = {r: float(np.median([e for e, (kk, rr) in zip(res, lab) if rr == r])) for r in BODY if any(rr == r for _, rr in lab)}
    r2 = 1 - ((res ** 2).sum() / ((y - y.mean()) ** 2).sum())
    return dict(k=float(k_), c=float(np.exp(c_)), r2=float(r2), n=len(x), residual_by_region_log=by,
                multiplier_by_region={r: float(np.exp(v)) for r, v in by.items()})
real = list(BOSSES)
out = dict(all_real=fit(real), family_A=fit([k for k in real if BOSSES[k]['fam'] == 'A']), family_B=fit([k for k in real if BOSSES[k]['fam'] == 'B']),
           ours_wg_watcher=fit(['wg3', 'wg4', 'watcher4']))
# a worked target: a 3,400-face boss whose surface splits head 8 / torso 22 / arms 25 / legs 25 / props 20
ex = dict(head=.08, torso=.22, arms=.25, legs=.25, props=.20); f = out['all_real']
raw = {r: f['c'] * a ** f['k'] * f['multiplier_by_region'].get(r, 1) for r, a in ex.items()}; s = sum(raw.values())
out['worked_example'] = dict(surface=ex, face_share={r: v / s for r, v in raw.items()})
jdump(DATA / 'budget-fit.json', out)
print(json.dumps(out, indent=1))
