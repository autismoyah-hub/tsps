"""The Warden under the sand. HEAD: cage | bone | helm. WEAPON: cell | ball | catcher. clips.py makes the motion."""
import os, numpy as np
HEAD, WEAPON = os.environ.get('WARDEN_HEAD', 'cage'), os.environ.get('WARDEN_WEAPON', 'cell')
OUT = os.environ.get('WARDEN_OUT', 'model.bin')
exec(open('body.py').read())
R.pins(s)
for g_ in ('cellfire', 'fire'):
    if g_ in s.glows: R.fade(g_, [s.glows[g_]])
m = s.finish(R.numbers())
m.even(3, spare=[51, 53, 55, 57, 59])          # chosen by eye, 22 December: before-after.png
print(s.counts(), len(s.F))
m.save(OUT)
f = m.facts(); print({k: (int(v) if isinstance(v, (int, np.integer)) else v) for k, v in f.items() if k in ('tris', 'verts', 'height', 'width', 'length', 'lowest', 'colours', 'open_edges')})
if os.path.exists('clips.py') and OUT == 'model.bin': exec(open('clips.py').read())
