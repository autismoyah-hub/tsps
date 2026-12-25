"""python osrs.py run light.py : how far apart in light are he and the floor round him, from the four play cameras?"""
import numpy as np
from osrskit import scenery as S
R = S.Room('.'); R.d['players'] = []; s = R.scene(); V = ['behind', 'high', 'diagonal', 'side']
for v in V: R.aim(s, v, v, [1], 1)
with_ = S.run(s)
R2 = S.Room('.'); R2.d['players'] = []; R2.d['actors'] = []; s2 = R2.scene()
for v in V: R2.aim(s2, v, v, [1], 1)
bare = S.run(s2)
for v in V:
    a, b = (np.asarray(x[v][1], float) for x in (with_, bare)); diff = np.abs(a - b).sum(2) > 24
    L = lambda im: im @ [.299, .587, .114]; ys, xs = np.nonzero(diff); box = np.zeros(diff.shape, bool); box[ys.min():ys.max() + 1, xs.min():xs.max() + 1] = True
    print(f'{v:9s} him {np.median(L(a)[diff]):5.0f}   floor where he stands and round him {np.median(L(b)[box]):5.0f}')
