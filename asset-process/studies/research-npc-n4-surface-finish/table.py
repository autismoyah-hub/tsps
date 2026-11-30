"""table.py: print census.json as a compact table (inspection helper)."""
import json, sys
from pathlib import Path
D = json.loads((Path(__file__).resolve().parent / 'data' / (sys.argv[1] if len(sys.argv) > 1 else 'census.json')).read_text())
S = D['subjects'] if 'subjects' in D else D
cols = sys.argv[2].split(',') if len(sys.argv) > 2 else ['flat_area_share', 'bevel_strip_area_share', 'concave35_len_share', 'convex35_len_share', 'sharp35_len_share', 'border_len_ratio',
        'L_p10', 'L_p50', 'L_p90', 'dark_dead12_share', 'dark25_share', 'S_dark', 'S_lite', 'corr_L_sun', 'wm_corr_sun', 'wm_corr_side', 'wm_corr_up', 'wm_corr_height', 'wm_corr_cavity']
def g(a, c):
    for part in c.split('.'):
        a = a.get(part, float('nan')) if isinstance(a, dict) else float('nan')
    return a
print('%-11s' % 'key' + ''.join('%9s' % c[-9:] for c in cols))
for k, a in S.items():
    print('%-11s' % k[:11] + ''.join(('%9.3f' % g(a, c)) if isinstance(g(a, c), float) else '%9s' % str(g(a, c))[:9] for c in cols))
