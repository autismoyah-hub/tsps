"""census.py (Study 1): the N4 surface audit of 15 real modern bosses, 9 more real bosses for the bands, and our
Kragox [Strong] / Vaelgor v3 / Kaelith v5, on the client's own assembled rest mesh; plus a header (ambient /
contrast as stored) census of 39 boss-class NPCs; plus picture measures from native hero renders.  UNTESTED."""
import sys; sys.dont_write_bytecode = True
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import n4lib as N

out = {}
for k in N.STUDY + N.OURS3 + N.EXTRA_REAL:
    m = N.client_mesh(k)
    hf, how = N.head_faces(k, m)
    a = N.audit(m, hf)
    a['head_method'] = how
    im = N.tile(k, 1750, 110, target=400, out=440)
    a['image_hero'] = N.image_metrics(im)
    im2 = N.tile(k, 1536, 64, target=400, out=440)
    a['image_side'] = N.image_metrics(im2)
    a['label'] = N.label(k); a['verdict'] = N.verdict(k); a['group'] = N.W.SUBJ[k]['grp']
    a['year'] = N.W.SUBJ[k].get('year'); a['arch'] = N.W.SUBJ[k]['arch']
    out[k] = a
    print(k, a['faces'], a['models'], 'split', a['split_verts'], 'flat', round(a['flat_area_share'], 3),
          'amb/con', a['ambient'], a['contrast_stored'], 'glow70', round(a['glow70_area_share'], 3), flush=True)
hdr = {}
for k, i, lab, y, arch in N.W.REAL:
    d = N.W.npcdef(i); hdr[str(i)] = dict(label=lab, year=y, ambient=int(d.get('ambient', 0)), contrast=int(d.get('contrast', 0)),
                                            models=len(d['models'].split('|')))
for i, lab in N.HEADER_EXTRA.items():
    d = N.W.npcdef(i); hdr[str(i)] = dict(label=lab, year=None, ambient=int(d.get('ambient', 0)), contrast=int(d.get('contrast', 0)),
                                            models=len(d['models'].split('|')))
N.jdump(N.DATA / 'census.json', dict(subjects=out, headers=hdr))
print('headers', {v['label']: (v['ambient'], v['contrast']) for v in hdr.values()})
