"""The four nets as one thing (one object number): the pieces beside this folder, set where island.py had them. Origin: the tile (57, 46)."""
import json, numpy as np
from osrskit.model import Model
H = json.load(open('heights.json')); L = []
for n, x, y in (('net-scarf', 57, 46), ('net-hats', 56, 43), ('net', 57, 49), ('net-hats', 55, 40)):
    m = Model.load(f'../{n}/model.bin'); V = np.array(m.V); V[:, 0] += (x - 57) * 128; V[:, 2] += (y + 1 - 46) * 128; V[:, 1] -= H[f'{x},{y}'] - H['57,46']; m.V = V; L.append(m)
m = Model.combine(L); m.save('model.bin'); print(len(m.F), 'faces', np.array(m.V).min(0), np.array(m.V).max(0))
