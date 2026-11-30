"""analysis.py: what the panel numbers can and cannot do (UNTESTED). Reads data/panel-metrics.json, data/correlations.json.
Writes data/analysis.json and prints a summary.
  1. Real-band disqualifiers: a metric's real band = [min, max] over the 6 real bosses. A build OUTSIDE the band on a
     paint-failure metric is flagged. Checked: false flags on Strong/Close, catches on Clearly below/Rework.
  2. Render-busyness family (POST HOC, chosen after seeing that the three Laplacian-noise measures led the table): mean
     z (against the real six) of ahero_lap_noise, ahead_lap_noise, p_lap_noise. Reported with its own rho; it must be
     re-tested on the next sitting's bosses before anyone trusts it.
  3. Geometry vs paint on Valkyrion N7 / N9 (the owner: N7 best geometry, unusable paint; N9 lost to N7).
"""
import json, sys
from pathlib import Path
import numpy as np
from scipy.stats import spearmanr
HERE = Path(__file__).resolve().parent
rows = json.loads((HERE / 'data/panel-metrics.json').read_text())
real = [r for r in rows.values() if r['group'] == 'real']; ours = [r for r in rows.values() if r['group'] == 'ours']

DQ = {'offhue_share': 'max', 'speckle_share': 'max'}       # paint disqualifiers (above the real maximum = flagged)


def band(m):
    v = np.array([r[m] for r in real]); return float(v.min()), float(v.max())


def zreal(r, m):
    v = np.array([x[m] for x in real]); return (r[m] - v.mean()) / (v.std() or 1e-9)


out = {}
# 1. disqualifiers
flags = {}
for r in ours:
    f = [m for m, side in DQ.items() if (r[m] > band(m)[1] if side == 'max' else r[m] < band(m)[0])]
    flags[r['key']] = f
out['disqualifier_bands'] = {m: band(m) for m in DQ}
out['disqualifier_flags'] = flags
out['dq_false_flags_on_strong_or_close'] = [k for k, f in flags.items() if f and rows[k]['tier'] >= 2]
out['dq_caught_below'] = [k for k, f in flags.items() if f and rows[k]['tier'] <= 0]
out['dq_missed_below'] = [k for k, f in flags.items() if not f and rows[k]['tier'] <= 0]
# general band violations (every metric) vs tier
mets = [m for m, v in real[0].items() if isinstance(v, (int, float)) and not isinstance(v, bool) and m not in ('tier', 'height')
        and all(np.isfinite(r[m]) for r in rows.values())]
viol = {r['key']: sum(1 for m in mets if not (band(m)[0] <= r[m] <= band(m)[1])) for r in ours}
t = [rows[k]['tier'] for k in viol]
out['band_violations'] = viol
out['band_violations_rho_ours14'] = float(spearmanr(list(viol.values()), t)[0])
# 2. busyness family
for r in rows.values():
    r['BUSY'] = float(np.mean([zreal(r, m) for m in ('ahero_lap_noise', 'ahead_lap_noise', 'p_lap_noise')]))
b14 = spearmanr([r['BUSY'] for r in ours], [r['tier'] for r in ours]); b20 = spearmanr([r['BUSY'] for r in rows.values()], [r['tier'] for r in rows.values()])
out['busy'] = {k: round(r['BUSY'], 3) for k, r in rows.items()}
out['busy_rho'] = dict(ours14=float(b14[0]), p14=float(b14[1]), all20=float(b20[0]), p20=float(b20[1]))
# 3. N7 vs N9
geo = ['normal_entropy', 'flat_share', 'big_face_share', 'GEO_DEFICIT']; paint = ['offhue_share', 'speckle_share', 'garish_share', 'regions_per_kface', 'seam_zigzag', 'PAINT_DEFICIT']
out['n7_vs_n9'] = {m: dict(n7=rows['valk_n7'][m], n9=rows['valk_n9'][m], real_band=band(m) if m in real[0] else None) for m in geo + paint}
out['n7_geo_better_than_n9'] = rows['valk_n7']['GEO_DEFICIT'] < rows['valk_n9']['GEO_DEFICIT']
out['n7_paint_flagged'] = bool(flags['valk_n7'])
c = json.loads((HERE / 'data/correlations.json').read_text())
out['loo'] = c['loo']
out['gates'] = {m: c['correlations'][m] for m in ('cleancheck_pass', 'splotch', 'sliver_share', 'faces', 'PAINT_DEFICIT', 'GEO_DEFICIT')}
(HERE / 'data/analysis.json').write_text(json.dumps(out, indent=1))
(HERE / 'data/panel-metrics.json').write_text(json.dumps(rows, indent=1))
print(json.dumps({k: v for k, v in out.items() if k not in ('busy', 'band_violations')}, indent=1))
print('busy', out['busy']); print('viol', viol)
