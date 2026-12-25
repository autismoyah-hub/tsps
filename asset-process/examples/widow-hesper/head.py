"""Her chat-box head: the game's old woman head (103) under a sou'wester made at the chat head's own size. Writes head_hat.bin."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
from kitbits import *

from osrskit.asset import game
from osrskit.model import Model

s = Skin()
sowester(s, label=15, size=(4.35, 3.7, 3.9), at=(0, -142, 6), n=14, priority=6, crown=203, peak=3.6)
locks(s, 15, 43, 34, -38, -26, 16, part='locks', priority=3)
UP = 30                                      # the client centres a head by its height: this much higher puts mouth and chin inside the box


def raised(m):
    m.d['vertices'] = [[x, y - UP, z] for x, y, z in m.d['vertices']]; return m


raised(s.finish({'hat': 15, 'locks': 15}, quiet=True)).save(str(Path(__file__).resolve().parent / 'head_hat.bin'))

# the game's own old woman's head, her hair drawn in under the hat (the bun came through the crown)
m = game().model(103).copy()
V = m.V.copy(); hair = np.unique(m.F[m.C == 6798]); skin = np.unique(m.F[m.C != 6798])
for i in sorted(set(hair.tolist()) - set(skin.tolist())):
    x, u, b = V[i][0], -V[i][1], V[i][2]
    if u > 25: u = min(u, 62); b = min(b, 30); x = max(-36, min(36, x))         # all of it inside the crown
    V[i] = [x, -u, b]
m.d['vertices'] = [[int(round(float(c))) for c in v] for v in V]
# hollow cheeks and a line under each eye: one step darker on the skin the game drew
F = m.F; C = list(m.C.tolist()); V = m.V * [1, -1, 1]
for i, f in enumerate(F.tolist()):
    if C[i] != 4550: continue
    x, u, b = V[f].mean(0)
    if 14 < abs(x) < 36 and -24 < u < 4 and b < -8: C[i] = 4542
m.d['colors'] = [int(c) for c in C]
raised(m).save(str(Path(__file__).resolve().parent / 'head_base.bin'))
