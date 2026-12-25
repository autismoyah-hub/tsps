"""The three forms side by side at their own game sizes, for one picture: the young (two of them: it comes in groups), the grown, the old.
Offsets are in world units; a player is about 190 high and a tile 128."""
import json
from pathlib import Path
import numpy as np
from osrskit.model import Model
here = Path(__file__).resolve().parent
parts = []
for name, x, back in (('young', 330, -60), ('young', 390, 90), ('grown', 70, 0), ('old', -360, 0)):
    d = here.parent / name
    sc = json.loads((d / 'asset.json').read_text())['scale'][0] / 128
    m = Model.load(d / 'model.bin').copy()
    V = np.array(m.d['vertices'], float).reshape(-1, 3) * sc + np.array((x, 0, back))
    m.d['vertices'] = np.rint(V).astype(int).tolist() if not isinstance(m.d['vertices'][0], (int, float)) else np.rint(V).astype(int).ravel().tolist()
    parts.append(m)
M = Model.combine(parts)
M.save(here / 'model.bin')
print('faces', len(M.F))
