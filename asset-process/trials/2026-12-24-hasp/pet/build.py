"""Staple: him, a tile high, one hand behind him against a door that is not there. The item is the upper half of him."""
import sys; sys.path.insert(0, '../boss')
import numpy as np
from osrskit.model import Model
from osrskit import pets
import build as B, clips
clips.OFF = np.zeros(3); R, s, m = B.make(False); n = R.numbers(); m.save('model.bin'); clips.make(R, s, ['pet_walk', 'pet_idle'])
q = pets.cut(m, [n['head'], n['chest']], .5); V = q.V.astype(float); c = (V.min(0) + V.max(0)) / 2; q.d['vertices'] = [[int(k) for k in v] for v in np.rint(V - c)]; q.save('item.bin')
