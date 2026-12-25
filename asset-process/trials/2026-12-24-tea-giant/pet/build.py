"""Little Tannin: him, a tile wide, his stand the boss's own, his walk quicker. The item is he without his arms, looking out of his mug."""
import shutil, pathlib, sys
import numpy as np
from osrskit.model import Model
from osrskit import pets
sys.path.insert(0, str(pathlib.Path('../boss').resolve()))
import importlib.util
shutil.copy('../boss/model.bin', 'model.bin'); m = Model.load('model.bin'); print('walk cycles', pets.quicker('../boss/clips/walk', 'clips/walk', .7))
sp = importlib.util.spec_from_file_location('bossbuild', '../boss/build.py'); here = pathlib.Path.cwd(); b = importlib.util.module_from_spec(sp); sp.loader.exec_module(b); import os; os.chdir(here)
nums = b.rig().numbers(); q = pets.cut(m, [nums[j] for j in ('pelvis', 'waist', 'chest', 'neck', 'head', 'jaw', 'cheek', 'thighL', 'shinL', 'footL', 'thighR', 'shinR', 'footR')], .5)
V = q.V.astype(float); c = (V.min(0) + V.max(0)) / 2; q.d['vertices'] = [[int(k) for k in v] for v in np.rint(V - c)]; q.save('item.bin')
