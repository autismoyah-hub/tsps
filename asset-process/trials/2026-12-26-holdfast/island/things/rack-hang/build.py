"""The fish rack in the minute without wind: the four cod hang straight down."""
import numpy as np, runpy, os, shutil
src = open('../rack/build.py', encoding='utf8').read().replace("m.save('model.bin')", "pass"); d = {}; exec(compile(src, 'rack', 'exec'), d); m = d['m']; BEAM, Z = d['BEAM'], d['Z']
V = np.array(m.V, float); F = np.array(m.F); who = np.array(d['p'].part_of); U = -V[:, 1]; B = V[:, 2]
fish = np.zeros(len(V), bool); fish[np.unique(F[np.isin(who, ('fish', 'tails', 'eyes'))])] = True; tie = np.zeros(len(V), bool); tie[np.unique(F[who == 'ties'])] = True; fish |= tie & (B < Z - 20)
o = np.array([BEAM - 14, Z - 14]); u, b = U - o[0], B - o[1]; nu, nb = o[0] + b, o[1] - u * .9 + 8; V[fish, 1] = -nu[fish]; V[fish, 2] = nb[fish]; m.V = V; m.save('model.bin'); print(len(m.F), 'faces, lowest', nu[fish].min())
