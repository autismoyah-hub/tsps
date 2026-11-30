"""n2_measure.py [KEY..]: anatomy.measure on every subject, posed in its stand frame 0, opaque form faces, regions from
regions_n2.json -> data/measure/KEY.json.  Private (cache-derived)."""
import sys, pathlib, time; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np
import n2lib as N, n2anat as A
OUT = N.DATA / 'measure'; OUT.mkdir(exist_ok=True)
for k in sys.argv[1:] or list(N.SUBJECTS):
    t = time.time()
    p = N.posed(k); ff = N.form_faces(k); _, fr = N.regions(k)
    keep = ff & (fr != 'other')
    r = A.measure(p['V'], p['F'][keep], fr[keep], N.SUBJECTS[k]['fam'])
    r.update(key=k, label=N.SUBJECTS[k]['label'], src=N.SUBJECTS[k]['src'], verdict=N.SUBJECTS[k].get('verdict', 'REAL'),
             faces_all=int(len(p['F'])), faces_form=int(ff.sum()), faces_other=int((ff & (fr == 'other')).sum()))
    N.jdump(OUT / f'{k}.json', r)
    print(k, f'{time.time() - t:.1f}s', flush=True)
