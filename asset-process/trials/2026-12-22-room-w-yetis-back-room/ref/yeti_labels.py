import numpy as np
from osrskit.scenery import game
m = game().model(3001); V, F, L = m.V, m.F, m.L
for l in sorted(set(L)):
    P = V[L == l]; print(l, len(P), P.min(0).round(), P.max(0).round())
print('all', V.min(0), V.max(0), sorted(set(m.C)))
