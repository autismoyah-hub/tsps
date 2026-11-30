"""n2_segcheck.py: agreement of the n2seg template with the hand regions on every subject -> data/seg-agreement.json."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np
import n2lib as N, n2seg as S
out = {}
for k, s in N.SUBJECTS.items():
    p = N.posed(k); ff = N.form_faces(k); _, fr = N.regions(k)
    keep = ff & (fr != 'other')
    Ra = S.template(p['V'], p['F'][keep], s['fam'])
    tot, per = S.agreement(fr[keep], Ra)
    out[k] = dict(fam=s['fam'], agreement=tot, per_region=per)
    print(f"{k:10s} {s['fam']:8s} {tot:.2f}  " + ' '.join(f'{r}:{v:.2f}' for r, v in per.items()))
for fam in N.FAMS:
    v = [out[k]['agreement'] for k in N.FAMS[fam]]
    out['_' + fam] = dict(median=float(np.median(v)), min=float(min(v)), max=float(max(v)))
    print(fam, 'median', round(float(np.median(v)), 2))
N.jdump(N.DATA / 'seg-agreement.json', out)
