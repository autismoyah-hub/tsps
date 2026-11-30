"""machine_judge.py: write the quantitative filter's own sheet for the blind pack and score it (UNTESTED, in-sample).
Rule (the only rule the panel supports): a build above the real-boss maximum on offhue_share or speckle_share is called
'Clearly below'; everything else 'Usable' (the filter has no evidence to rank further). geometry / paint 1..5 from the
GEO_DEFICIT / PAINT_DEFICIT quintiles of the panel. Real ringers are scored like any other model."""
import json, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
rows = json.loads((HERE / 'data/panel-metrics.json').read_text()); an = json.loads((HERE / 'data/analysis.json').read_text())
key = json.loads((HERE / 'blind_pack/SEALED_KEY.json').read_text())['key']
bands = an['disqualifier_bands']
def q5(m, v, invert=True):
    allv = np.array([r[m] for r in rows.values()]); p = (allv < v).mean()
    s = 5 - int(p * 5) if invert else 1 + int(p * 5)
    return int(min(5, max(1, s)))
sheet = {'judge': 'machine-filter (jagex_crispness, in-sample)', 'written_at': 'generated'}
for c, k in key.items():
    r = rows[k['subject']]
    flag = r['offhue_share'] > bands['offhue_share'][1] or r['speckle_share'] > bands['speckle_share'][1]
    sheet[c] = dict(tier='Clearly below' if flag else 'Usable', geometry=q5('GEO_DEFICIT', r['GEO_DEFICIT']),
                    paint=q5('PAINT_DEFICIT', r['PAINT_DEFICIT']), real_jagex='unsure', why='flagged' if flag else '')
(HERE / 'data/machine-sheet.json').write_text(json.dumps(sheet, indent=1))
sys.path.insert(0, str(HERE)); import score_blind as S
res = S.score(HERE / 'data/machine-sheet.json'); (HERE / 'data/machine-score.json').write_text(json.dumps(res, indent=1)); print(json.dumps(res, indent=1))
