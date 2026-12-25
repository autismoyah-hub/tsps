"""python osrs.py run views.py OUT.png A B C : each blockout from the four play views and wide, boss and player in it."""
import sys
from osrskit import scenery as S, stage
rows, lab = [], []
V = ('behind', 'diagonal', 'side', 'wide')
for f in sys.argv[2:]:
    R = S.Room(f); s = R.scene()
    for v in V: R.aim(s, v, v, [1], 1)
    r = S.run(s); rows.append([r[v][1] for v in V]); lab.append(R.d['name'])
stage.grid(rows, sys.argv[1], lab, V); print(sys.argv[1])
