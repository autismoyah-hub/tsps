"""w3_measure.py: npc_form_audit on every subject (posed at stand frame 0, opaque faces) -> data/form-audit.json.
Also rank correlation of each metric with the owner's grade over our 14 graded builds -> data/form-verdict-corr.json,
and the real-boss distribution (p10 / p50 / p90) -> data/form-norms.json.   UNTESTED: correlations are post-hoc."""
import sys, json, time
from pathlib import Path
import numpy as np
from scipy.stats import spearmanr
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import w3lib as W, npc_form_audit as A

SKIP = {'eldric': 'opaque geometry nearly empty (translucent ice body)'}
out = {}
for k in W.REAL_KEYS + W.OURS_KEYS:
    if k in SKIP: continue
    t = time.time()
    p = W.posed(k); s = W.SUBJ[k]
    h, how = W.head_mask(k)
    r = A.audit(p['V'], p['F'], p['form'], s['arch'], head=h, flat=(p['T'] == 1))
    r.update(key=k, label=s['label'], grp=s['grp'], arch=s['arch'], verdict=s['verdict'], grade=s['grade'],
             head_method=how, posed=p['posed_ok'], stand=p['stand'],
             opaque_share=float(p['form'].sum() / max(p['drawn'].sum(), 1)))
    out[k] = r
    print(f'{k:10s} {time.time() - t:5.1f}s shells {r["shells"]:3d} slit {r["slit_share"]:.3f} head {how}')
W.jdump(HERE / 'data/form-audit.json', out)
num = [c for c, v in next(iter(out.values())).items() if isinstance(v, (int, float)) and not isinstance(v, bool)
       and c not in ('grade',)]
ours = [k for k in W.OURS_KEYS if k in out]
g = np.array([out[k]['grade'] for k in ours], float)
corr, norms = {}, {}
for c in num:
    x = np.array([out[k].get(c, np.nan) for k in ours], float)
    ok = ~np.isnan(x)
    if ok.sum() >= 6 and np.ptp(x[ok]) > 0:
        rho, pv = spearmanr(x[ok], g[ok]); corr[c] = dict(rho=float(rho), p=float(pv), n=int(ok.sum()))
    rv = np.array([out[k].get(c, np.nan) for k in out if out[k]['grp'] == 'real'], float); rv = rv[~np.isnan(rv)]
    if len(rv): norms[c] = dict(p10=float(np.percentile(rv, 10)), p50=float(np.percentile(rv, 50)),
                                p90=float(np.percentile(rv, 90)), n=int(len(rv)))
W.jdump(HERE / 'data/form-verdict-corr.json', dict(sorted(corr.items(), key=lambda kv: -abs(kv[1]['rho']))))
W.jdump(HERE / 'data/form-norms.json', norms)
for c, v in sorted(corr.items(), key=lambda kv: -abs(kv[1]['rho']))[:25]:
    print(f'{c:22s} rho {v["rho"]:+.2f} p {v["p"]:.3f}  real p50 {norms.get(c, {}).get("p50", float("nan")):.3f}')
