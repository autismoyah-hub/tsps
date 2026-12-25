"""The pet: him, smaller, with his own bit of field on his back. His walk, quicker. The thing in the pack is his head. (After fresh3's pet and craft/creature.md, "Pets".)"""
import shutil, sys
import numpy as np
from osrskit import pets
from osrskit.model import Model
sys.path.insert(0, '../boss')
from rig_ram import rig
shutil.copy('../boss/model.bin', 'model.bin'); print('walk cycles', pets.quicker('../boss/clips/walk', 'clips/walk', .6))
m = Model.load('model.bin'); N = rig().numbers(); q = pets.cut(m, [N[k] for k in ('head', 'jaw', 'earL', 'earR')], .5); V = q.V.astype(float); c = (V.min(0) + V.max(0)) / 2; q.d['vertices'] = [[int(k) for k in v] for v in np.rint(V - c)]; q.save('item.bin'); print('item', len(q.F), 'faces')
