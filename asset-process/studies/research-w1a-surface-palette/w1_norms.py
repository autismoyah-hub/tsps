"""w1_norms.py: class distributions (p10/p50/p90) of every scalar audit metric over the REAL subjects -> data/norms.json
(all years) and data/norms-2020.json (released 2020-2025 only), plus a printed table with our builds placed in it.
usage: python -I -B w1_norms.py [metric ...]
"""
import json, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
M = json.loads((HERE / 'data/measure.json').read_text())
CLS = ['boss', 'armour', 'weapon', 'scenery']


def scalar_keys():
    ks = set()
    for r in M.values():
        for k, v in r.items():
            if isinstance(v, (int, float)) and not isinstance(v, bool) and k not in ('year',):
                ks.add(k)
    return sorted(ks)


def norms(min_year=0):
    out = {}
    for c in CLS:
        rs = [r for r in M.values() if r['cls'] == c and r['grp'] == 'real' and r['year'] >= min_year]
        out[c] = {'n': len(rs)}
        for k in scalar_keys():
            v = np.array([r[k] for r in rs if isinstance(r.get(k), (int, float)) and r.get(k) == r.get(k)], float)
            if len(v):
                out[c][k] = dict(p10=float(np.percentile(v, 10)), p50=float(np.percentile(v, 50)),
                                 p90=float(np.percentile(v, 90)), min=float(v.min()), max=float(v.max()), n=int(len(v)))
    return out


if __name__ == '__main__':
    N = norms(); N20 = norms(2020)
    (HERE / 'data/norms.json').write_text(json.dumps(N, indent=1))
    (HERE / 'data/norms-2020.json').write_text(json.dumps(N20, indent=1))
    keys = sys.argv[1:] or ['n_col', 'n_col95', 'n_fam', 'tones_per_fam', 'tones_max', 'ramp_mean', 'step_median',
                            'n_hue_fam', 'sat_mean', 'sat_loud_share', 'sat_zero_share', 'val_deep<=15', 'val_dark16-32',
                            'val_mid33-55', 'val_light56-80', 'val_hot>80', 'shown_std', 'crease_density', 'crisp_density',
                            'fold_crisp', 'colour_boundary_density', 'boundary_dL_median', 'boundary_micro_share',
                            'boundary_bold_share', 'crease_painted_share', 'crevice_dL', 'ridge_dL', 'seam_area_share',
                            'seam_drop_mean', 'seam_recess_mean', 'relief2', 'relief8', 'relief_hi_share',
                            'normal_variation', 'sliver_share', 'flat_share', 'tri_area_p90_p10', 'faces',
                            'textured_area', 'translucent_area']
    for c in CLS:
        ours = [r for r in M.values() if r['cls'] == c and r['grp'] in ('win', 'weak')]
        print(f"\n=== {c}: real n={N[c]['n']} (2020+: {N20[c]['n']}) | ours: " + ', '.join(r['key'] for r in ours))
        print(f"{'metric':26s} {'p10':>7s} {'p50':>7s} {'p90':>7s} | {'20p50':>7s} | " + ' '.join(f"{r['key'][:9]:>9s}" for r in ours))
        for k in keys:
            if k not in N[c]:
                continue
            n = N[c][k]; n2 = N20[c].get(k, {}).get('p50', float('nan'))
            vals = []
            for r in ours:
                v = r.get(k)
                if not isinstance(v, (int, float)) or v != v:
                    vals.append(f"{'-':>9s}"); continue
                fl = '<' if v < n['p10'] else ('>' if v > n['p90'] else ' ')
                vals.append(f"{v:8.3f}{fl}")
            print(f"{k:26s} {n['p10']:7.3f} {n['p50']:7.3f} {n['p90']:7.3f} | {n2:7.3f} | " + ' '.join(vals))
