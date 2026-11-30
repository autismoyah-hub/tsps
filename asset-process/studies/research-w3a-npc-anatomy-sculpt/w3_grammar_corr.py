"""w3_grammar_corr.py: grade correlation of the design-grammar measures (our 6 humanoid builds; all 14) and the real
ranges -> data/grammar-corr.json.  Head measures exclude subjects whose head mask registered to the lit render with
silhouette IoU < 0.6 (Araxxor, Phosani: translucent parts differ between the two draw paths).  UNTESTED, post hoc."""
import json
from pathlib import Path
import numpy as np
from scipy.stats import spearmanr
HERE = Path(__file__).resolve().parent
g = json.loads((HERE / 'data/grammar.json').read_text())
G = {'Rework': 0, 'Clearly below': 1, 'Usable': 2, 'Close': 3, 'Strong': 4}
hum = [k for k in g if g[k]['grp'] == 'ours' and g[k]['arch'] == 'humanoid']; allo = [k for k in g if g[k]['grp'] == 'ours']
ok_head = lambda k: g[k].get('head_align', {}).get('iou', 1.0) >= 0.6
out = {}
for c in ['accent_share', 'accent_clusters', 'hook_share', 'rest_share', 'detail_conc', 'edge_density', 'head_px_1x', 'head_contrast', 'head_top']:
    hd = c.startswith('head')
    def sp(ks):
        ks = [k for k in ks if g[k].get(c) is not None and (not hd or ok_head(k))]
        x = np.array([g[k][c] for k in ks], float); y = np.array([G[g[k]['verdict']] for k in ks], float)
        r, p = spearmanr(x, y); return dict(rho=round(float(r), 2), p=round(float(p), 3), n=len(ks))
    def rng(ks):
        v = [g[k][c] for k in ks if g[k].get(c) is not None and (not hd or ok_head(k))]
        return [round(float(np.percentile(v, q)), 3) for q in (10, 50, 90)] + [len(v)]
    out[c] = dict(humanoid=sp(hum), pooled=sp(allo),
                  real_humanoid_p10_p50_p90_n=rng([k for k in g if g[k]['grp'] == 'real' and g[k]['arch'] == 'humanoid']),
                  real_all_p10_p50_p90_n=rng([k for k in g if g[k]['grp'] == 'real']))
    print(c, out[c])
(HERE / 'data/grammar-corr.json').write_text(json.dumps(out, indent=1))
