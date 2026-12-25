"""Sniglet: the giant at a quarter of his size, trap and all, with a shorter walk. His inventory picture is his head."""
import sys, pathlib, importlib.util
HERE = pathlib.Path(__file__).parent; BOSS = HERE.parent / 'boss'; sys.path.insert(0, str(BOSS))
import numpy as np
from osrskit import pets
spec = importlib.util.spec_from_file_location('boss_build', BOSS / 'build.py'); B = importlib.util.module_from_spec(spec); spec.loader.exec_module(B)
R, s, m = B.make(False); n = R.numbers(); m.save(str(HERE / 'model.bin'))
print('walk cycles', pets.quicker(str(BOSS / 'clips/walk'), str(HERE / 'clips/walk'), .6))
q = pets.cut(m, [n['head'], n['jaw']], 0.5); V = q.V.astype(float); c = (V.min(0) + V.max(0)) / 2
q.d['vertices'] = [[int(k) for k in v] for v in np.rint(V - c)]; q.save(str(HERE / 'item.bin'))
