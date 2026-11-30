"""score_blind.py: score one blind judge's sheet against the sealed key (A-035 acceptance bar). UNTESTED.
usage: python -I -B score_blind.py SHEET.json [SHEET2.json ...]
SHEET.json (written BEFORE opening SEALED_KEY.json; see blind_pack/JUDGE-INSTRUCTIONS.md):
  {"judge": "Astra", "written_at": "ISO time",
   "candidate-01": {"tier": "Usable", "geometry": 1..5, "paint": 1..5, "real_jagex": "yes|no|unsure", "why": "..."}, ...}
Reports per sheet: Spearman rho of tier against owner truth (all 16, and our 14 alone), exact-tier agreement, the
false-Strong count (Strong called on any Clearly below / Rework boss), the Valkyrion check (geometry N7 > N9 AND paint
N7 <= 2), and whether the two real ringers were called real. The A-035 bar: rho >= 0.80 (our 14), 0 false Strong, N7 check."""
import sys, json
from pathlib import Path
from scipy.stats import spearmanr
HERE = Path(__file__).resolve().parent
TIER = {'Real': 3, 'Strong': 3, 'Close': 2, 'Usable': 1, 'Clearly below': 0, 'Rework': -1}


def score(sheet):
    key = json.loads((HERE / 'blind_pack/SEALED_KEY.json').read_text())['key']
    j = json.loads(Path(sheet).read_text())
    pred, truth, ours_p, ours_t, false_strong, exact = [], [], [], [], [], 0
    for c, k in key.items():
        a = j.get(c)
        if not a or a.get('tier') not in TIER: raise SystemExit(f'{sheet}: {c} has no valid tier')
        p, t = TIER[a['tier']], k['tier']
        pred.append(p); truth.append(t); exact += int(p == t)
        if k['group'] == 'ours': ours_p.append(p); ours_t.append(t)
        if a['tier'] == 'Strong' and t <= 0: false_strong.append((c, k['label']))
    by = {k['subject']: j[c] for c, k in key.items()}
    n7, n9 = by['valk_n7'], by['valk_n9']
    valk = dict(geometry_n7_gt_n9=n7.get('geometry', 0) > n9.get('geometry', 0), paint_n7_le_2=n7.get('paint', 5) <= 2)
    ringers = {key_c['label']: by[key_c['subject']].get('real_jagex') for key_c in key.values() if key_c['group'] == 'real'}
    r16 = spearmanr(pred, truth)[0]; r14 = spearmanr(ours_p, ours_t)[0]
    r14 = float(r14) if r14 == r14 else float('nan')
    ok = bool(r14 >= 0.80 and not false_strong and all(valk.values()))
    return dict(judge=j.get('judge', Path(sheet).stem), rho_all16=round(float(r16), 3), rho_ours14=round(float(r14), 3),
                exact_tier=f'{exact}/16', false_strong=false_strong, valkyrion=valk, ringers_called_real=ringers,
                meets_A035_bar=ok)


if __name__ == '__main__':
    for s in sys.argv[1:]:
        print(json.dumps(score(s), indent=1))
