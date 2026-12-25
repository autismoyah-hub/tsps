"""Pebble: him, a tile wide and still a child: a large head, walking in his sleep behind whoever took him along. His item is his sleeping head."""
import sys, pathlib; sys.path.insert(0, '../boss')
import numpy as np
from osrskit.model import Model
from osrskit import pets
import build as B
R, s, m = B.make(False); n = R.numbers(); m.save('model.bin')
print('walk cycles', pets.quicker('../boss/clips/walk', 'clips/walk', .6))
q = pets.cut(m, [n['head'], n['jaw'], n['earL'], n['earR']], 0.5); V = q.V.astype(float); c = (V.min(0) + V.max(0)) / 2; q.d['vertices'] = [[int(k) for k in v] for v in np.rint(V - c)]; q.save('item.bin')
