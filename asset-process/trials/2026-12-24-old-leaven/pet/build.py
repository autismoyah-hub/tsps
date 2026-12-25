"""Little Leaven: him, a tile wide. His stand is the boss's, the walk quicker; the item is the little loaf of his head."""
import shutil, pathlib
import numpy as np
from osrskit.model import Model
from osrskit import pets

shutil.copy('../boss/model.bin', 'model.bin')
m = Model.load('model.bin')
print('walk cycles', pets.quicker('../boss/clips/walk', 'clips/walk', .6))
g = {'__file__': str(pathlib.Path('../boss/build.py').resolve()), '__name__': 'b'}
exec(compile(open('../boss/build.py').read().split('\ndef save(')[0], 'build.py', 'exec'), g)
N = g['skeleton']().__class__
R = g['skeleton'](); s = g['build'](False); R.pins(s); nums = R.numbers()
q = pets.cut(m, [nums['head'], nums['jaw']], 0.5)
V = q.V.astype(float); c = (V.min(0) + V.max(0)) / 2
q.d['vertices'] = [[int(k) for k in v] for v in np.rint(V - c)]; q.save('item.bin')
