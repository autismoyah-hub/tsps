"""panel_metrics.py: every jagex_crispness metric on the 20-subject panel + native-arena render metrics, then Spearman rho of
each metric against the owner tier (Real/Strong 3, Close 2, Usable 1, Clearly below 0, Rework -1). UNTESTED.
usage: python -I -B panel_metrics.py      -> data/panel-metrics.json, data/correlations.json, data/correlations.md

Two populations are reported, because they answer different questions:
  ALL20  the 6 real bosses (tier 3) + 14 of ours. Real bosses can be told apart by anything Jagex-specific, so a high rho
         here may only mean "[quoted words withheld]", not "the owner will grade it higher".
  OURS14 only our 14 owner-graded bosses: the question the filter must answer (which of OUR builds will the owner rate higher).
Pre-registered composites (fixed in this file BEFORE the correlations were first computed, 2026-11-29; signs from the
hypotheses in the brief, each metric z-scored against the 6 real bosses so 0 = Jagex-typical, positive = worse):
  PAINT_DEFICIT = mean(+seam_zigzag, +seam_inflation, +speckle_share, +crumple_share, +shading_noise, +offhue_share)
  GEO_DEFICIT   = mean(-normal_entropy, +flat_share, +big_face_share)
Anything else with a high |rho| was found AFTER looking and is labelled post hoc; with 14 points and ~45 metrics, several
|rho| near 0.5 are expected by chance alone, so the leave-one-out test in the report is the honest number.
"""
import sys, json, math
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.stats import spearmanr
sys.path.insert(0, str(Path(__file__).resolve().parent))
import q1lib as Q
import jagex_crispness as J

N = Q.R / 'native'
PAINT = [('seam_zigzag', 1), ('seam_inflation', 1), ('speckle_share', 1), ('crumple_share', 1), ('shading_noise', 1), ('offhue_share', 1)]
GEO = [('normal_entropy', -1), ('flat_share', 1), ('big_face_share', 1)]
GATES = ['cleancheck_pass', 'splotch', 'sliver_share', 'faces']


def measure_all():
    rows = {}
    for k, s in Q.SUBJ.items():
        r = J.analyse(Q.mesh_def(k))
        for view in ('hero550', 'head600'):
            img = np.asarray(Image.open(N / f'{k}-{view}.png').convert('RGB'))
            mask = np.asarray(Image.open(Q.FR / f'{k}-{view}-mask.png')).astype(bool)
            r.update(J.image_metrics(img, mask, prefix=f"a{view[:4]}_"))
        r.update(key=k, label=s['label'], group=s['group'], verdict=s['verdict'], tier=s['tier'])
        rows[k] = r; print(k, s['verdict'], {m: round(r[m], 3) for m, _ in PAINT + GEO}, flush=True)
    return rows


def composites(rows):
    real = [r for r in rows.values() if r['group'] == 'real']
    for name, spec in (('PAINT_DEFICIT', PAINT), ('GEO_DEFICIT', GEO)):
        for r in rows.values():
            zs = []
            for m, sgn in spec:
                v = np.array([x[m] for x in real]); sd = v.std() or 1e-9
                zs.append(sgn * (r[m] - v.mean()) / sd)
            r[name] = float(np.mean(zs))


def corr(rows):
    metrics = [m for m, v in next(iter(rows.values())).items() if isinstance(v, (int, float)) and not isinstance(v, bool) and m not in ('tier', 'height')]
    out = {}
    for pop in ('ALL20', 'OURS14'):
        rs = [r for r in rows.values() if pop == 'ALL20' or r['group'] == 'ours']
        t = np.array([r['tier'] for r in rs], float)
        for m in metrics:
            x = np.array([r[m] for r in rs], float); ok = np.isfinite(x)
            if ok.sum() < 5 or np.ptp(x[ok]) == 0: rho, p = float('nan'), float('nan')
            else: rho, p = spearmanr(x[ok], t[ok])
            out.setdefault(m, {})[pop] = dict(rho=float(rho), p=float(p))
    return out


def loo(rows, metrics_pool, pop='OURS14', k=3):
    """honest post-hoc test: for each held-out boss, pick the k metrics with the highest |rho| on the OTHER 13, z-score them on
    those 13, sign by their rho, sum -> score; rank the held-out boss's score among the 13 + itself. Returns rho of the
    held-out scores against tier."""
    rs = [r for r in rows.values() if pop == 'ALL20' or r['group'] == 'ours']
    held = []
    for i, r in enumerate(rs):
        tr = [x for j, x in enumerate(rs) if j != i]; t = np.array([x['tier'] for x in tr], float)
        sc = []
        for m in metrics_pool:
            x = np.array([y[m] for y in tr], float)
            if not np.isfinite(x).all() or np.ptp(x) == 0: continue
            rho = spearmanr(x, t)[0]
            if np.isfinite(rho): sc.append((abs(rho), m, np.sign(rho), x.mean(), x.std() or 1e-9))
        sc.sort(reverse=True); pick = sc[:k]
        held.append(sum(sg * (r[m] - mu) / sd for _, m, sg, mu, sd in pick))
    t = np.array([r['tier'] for r in rs], float)
    return float(spearmanr(held, t)[0]), held


def main():
    rows = measure_all(); composites(rows)
    (Q.DATA / 'panel-metrics.json').write_text(json.dumps(rows, indent=1))
    c = corr(rows)
    pool = [m for m in c if m not in ('PAINT_DEFICIT', 'GEO_DEFICIT') and all(np.isfinite(r[m]) for r in rows.values())]
    l3, held3 = loo(rows, pool, 'OURS14', 3); l1, _ = loo(rows, pool, 'OURS14', 1)
    l3a, _ = loo(rows, pool, 'ALL20', 3)
    res = dict(correlations=c, loo=dict(ours14_top3=l3, ours14_top1=l1, all20_top3=l3a))
    (Q.DATA / 'correlations.json').write_text(json.dumps(res, indent=1))
    lines = ['| metric | rho ALL20 | p | rho OURS14 | p |', '|---|---|---|---|---|']
    for m, v in sorted(c.items(), key=lambda kv: -abs(np.nan_to_num(kv[1]['OURS14']['rho']))):
        lines.append(f"| {m} | {v['ALL20']['rho']:+.2f} | {v['ALL20']['p']:.3f} | {v['OURS14']['rho']:+.2f} | {v['OURS14']['p']:.3f} |")
    lines.append(f"\nLeave-one-out (OURS14, top-3 metrics re-selected per fold): rho {l3:+.2f}; top-1: {l1:+.2f}; ALL20 top-3: {l3a:+.2f}")
    (Q.DATA / 'correlations.md').write_text('\n'.join(lines))
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
