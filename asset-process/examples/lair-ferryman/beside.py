"""python osrs.py run beside.py [OUT] : ours over the five real boss rooms of craft/room.md, the same boss, player and cameras -> beside.png"""
import sys, json
from pathlib import Path
D = Path(__file__).resolve().parent
from osrskit import scenery, stage
V = ('behind', 'diagonal', 'side', 'wide'); rows, lab = [], []
R = scenery.Room(D); s = R.scene(); [R.aim(s, v, v, (1,), 1) for v in V]; r = scenery.run(s); rows.append([r[v][1] for v in V]); lab.append('OURS')
for n, x, y, z in (('Eclipse Moon', 1488, 9632, 0), ('Kephri', 3551, 5408, 0), ('Nightmare', 3872, 9951, 3), ('Sol', 1825, 3107, 0), ('Zebak', 3930, 5408, 0)):
    f = D / 'scratch/_real.json'; f.parent.mkdir(exist_ok=True); f.write_text(json.dumps(dict(name=n, room=[27, 27], at=[x - 13, y - 13, z], pieces=[], look_at=[13.5, 13.5], actors=[{'use': str(D / 'ferryman'), 'at': [11, 11], 'angle': 0}], players=[{'at': [13, 8], 'angle': 1024}])))
    R = scenery.Room(f); s = R.scene(); [R.aim(s, v, v, (1,), 1) for v in V]; r = scenery.run(s); rows.append([r[v][1] for v in V]); lab.append('REAL\n' + n)
stage.grid(rows, Path(sys.argv[1]) if len(sys.argv) > 1 else D / 'beside.png', lab, V); print('beside.png')
