"""w1_tables.py: markdown tables for KRAGOX-BOSS-AUTOPSY.md / REPORT.md from data/*.json -> data/tables.md"""
import json
from pathlib import Path
HERE = Path(__file__).resolve().parent
M = json.loads((HERE / 'data/measure.json').read_text()); I = json.loads((HERE / 'data/image.json').read_text())
A = json.loads((HERE / 'data/alpha-sample.json').read_text()); RP = json.loads((HERE / 'data/ramps.json').read_text())
P = json.loads((HERE / 'proof/measure.json').read_text()); N = json.loads((HERE / 'data/norms.json').read_text())
keys = ['kragox', 'vaelgor2', 'kaelith2', 'kaelith3', 'kaelith4', 'vorkath', 'araxxor', 'sol', 'yama', 'verzik3']
rows = [('verdict / year', lambda k: M[k].get('verdict') or str(M[k]['year'])),
        ('triangles', lambda k: M[k]['faces']), ('paint colours', lambda k: M[k]['n_col']),
        ('tones / family', lambda k: f"{M[k]['tones_per_fam']:.1f}"), ('longest family ramp (tones)', lambda k: M[k]['tones_max']),
        ('median L step', lambda k: f"{M[k]['step_median']:.1f}"), ('micro-tonal boundary share', lambda k: f"{M[k]['boundary_micro_share']:.2f}"),
        ('bold boundary share (dL>=20)', lambda k: f"{M[k]['boundary_bold_share']:.2f}"),
        ('painted L<=15 / 16-32 / 33-55 / 56-80 / >80 %', lambda k: ' / '.join(f"{M[k][f'val_{b}'] * 100:.0f}" for b in ['deep<=15', 'dark16-32', 'mid33-55', 'light56-80', 'hot>80'])),
        ('mean sat / loud (s>=4) %', lambda k: f"{M[k]['sat_mean']:.1f} / {M[k]['sat_loud_share'] * 100:.0f}"),
        ('top-2 hue distance (steps) / clash mass', lambda k: f"{M[k].get('hue_dist_top2', '-')} / {M[k]['clash_mass']:.2f}"),
        ('crease density / crisp 35-75 density', lambda k: f"{M[k]['crease_density']:.0f} / {M[k]['crisp_density']:.0f}"),
        ('hi-freq relief (x1000 diag) / units', lambda k: f"{M[k]['relief2'] * 1000:.1f} / {M[k]['relief2_u']:.1f}"),
        ('seam area % / width u / drop L', lambda k: f"{M[k]['seam_area_share'] * 100:.1f} / {M[k]['seam_width_median']:.1f} / {M[k]['seam_drop_mean']:.0f}"),
        ('ridge dL / crevice dL', lambda k: f"{M[k]['ridge_dL']:+.0f} / {M[k]['crevice_dL']:+.0f}"),
        ('ramp coherence (Moran) / light-bake r_up', lambda k: f"{RP[k].get('moran', float('nan')):.2f} / {RP[k].get('r_up', float('nan')):+.2f}"),
        ('soft / glass / faint alpha area %', lambda k: ' / '.join(f"{A[k][b + '_area'] * 100:.0f}" for b in ('soft', 'glass', 'faint'))),
        ('image: paint/geometry detail ratio', lambda k: f"{I[k]['unlit']['detail'] / max(I[k]['grey']['detail'], 1e-6):.2f}"),
        ('image: lit L*<15 pixel share %', lambda k: f"{I[k]['lit']['Lstar_0_15'] * 100:.0f}")]
out = ['| metric | ' + ' | '.join(M[k]['label'].replace('OURS ', '') for k in keys) + ' |', '|---|' + '---|' * len(keys)]
for nm, f in rows:
    out.append(f'| {nm} | ' + ' | '.join(str(f(k)) for k in keys) + ' |')
b = N['boss']
out.append(f"| real boss p10 / p50 / p90 (colours) | {b['n_col']['p10']:.0f} / {b['n_col']['p50']:.0f} / {b['n_col']['p90']:.0f} | micro {b['boundary_micro_share']['p10']:.2f} / {b['boundary_micro_share']['p50']:.2f} / {b['boundary_micro_share']['p90']:.2f} | step {b['step_median']['p10']:.1f} / {b['step_median']['p50']:.1f} / {b['step_median']['p90']:.1f} | deep {b['val_deep<=15']['p10'] * 100:.0f} / {b['val_deep<=15']['p50'] * 100:.0f} / {b['val_deep<=15']['p90'] * 100:.0f}% | clash p90 {b['clash_mass']['p90']:.2f} |" + ' |' * 5)
out.append('\n### proof variants\n')
out.append('| variant | colours | tones/fam | step | micro | bold | deep % | mean sat | img 3x hf | img 1x hf |')
out.append('|---|---|---|---|---|---|---|---|---|---|')
for k, v in P.items():
    out.append(f"| {k} | {v['n_col']} | {v['tones_per_fam']:.1f} | {v['step_median']:.0f} | {v['boundary_micro_share']:.2f} | {v['boundary_bold_share']:.2f} | "
               f"{v['val_deep<=15'] * 100:.0f} | {v['sat_mean']:.2f} | {v['img3_hf']:.2f} | {v['img1_hf']:.2f} |")
(HERE / 'data/tables.md').write_text('\n'.join(out) + '\n')
print('\n'.join(out))
