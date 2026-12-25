"""python osrs.py run floors3.py TAG : ours from high and wide -> scratch/f_TAG_{high,wide}.png ; TAG=real renders the five real rooms; TAG=board stacks them."""
import sys, json
from pathlib import Path
from PIL import Image
from osrskit import scenery as S, stage
V = ('high', 'wide'); tag = sys.argv[1]; D = Path('scratch')
REAL = [('Eclipse Moon', (1488, 9632, 0)), ('Kephri', (3551, 5408, 0)), ('Nightmare', (3872, 9951, 3)), ('Sol Heredit', (1825, 3107, 0)), ('Zebak', (3930, 5408, 0))]


def row(R):
    s = R.scene(); [R.aim(s, v, v, [1], 1) for v in V]; r = S.run(s); return [r[v][1] for v in V]


if tag == 'real':
    Path('beside').mkdir(exist_ok=True)
    for name, at in REAL:
        f = Path('beside') / (name.split()[0].lower() + '.json')
        f.write_text(json.dumps(dict(name=name, room=[1, 1], at=list(at), pieces=[], look_at=[.5, .5], actors=[{'use': '../boss', 'at': [-2, -2], 'angle': 0}], players=[{'at': [0, -7], 'angle': 1024}])))
        for v, im in zip(V, row(S.Room(f))): im.save(D / f'f_{name.split()[0]}_{v}.png')
elif tag == 'board':
    names = sys.argv[3].split(',')
    rows = [[Image.open(D / f'f_{n}_{v}.png') for v in V] for n in names]; stage.grid(rows, sys.argv[2], names, V, gap=3)
else:
    for v, im in zip(V, row(S.Room('.'))): im.save(D / f'f_{tag}_{v}.png')
print(tag)
