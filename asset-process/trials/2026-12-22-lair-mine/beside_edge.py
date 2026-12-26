"""python osrs.py run beside_edge.py [OUT.png] : the player's eye at the edge, ours over three real boss rooms, the same boss in the middle and the same camera.
Columns: standing south looking in, west looking in, south looking out, west looking out. The camera is where the game has it, on the player."""
import sys, json
from pathlib import Path
from osrskit import scenery as S, stage
out = sys.argv[1] if len(sys.argv) > 1 else 'edge-beside.png'
REAL = [('Eclipse Moon', (1488, 9632, 0)), ('Kephri', (3551, 5408, 0)), ('Nightmare', (3872, 9951, 3)), ('Sol Heredit', (1825, 3107, 0))]
SHOTS = [('south, looking in', 0, -6, 0, 0), ('west, looking in', -6, 0, 0, 1), ('south, looking out', 0, -6, 0, 0), ('west, looking out', -6, 0, 0, 1)]


def row(path, mid, look):
    """One room: a player on each of the two spots in turn (a render each, so that only one player stands in any picture)."""
    got = []
    for name, dx, dy, _, i in SHOTS:
        R = S.Room(path); x, y = int(mid[0] + dx), int(mid[1] + dy); R.d['players'] = [{'at': [x, y], 'angle': 1024 if i == 0 else 1536}]; s = R.scene()
        yaw = {0: 0, 1: 1536}[i] if name.endswith(' in') else {0: 1024, 1: 512}[i]
        R.aim(s, 'v', (yaw, 256), [60], 1, at=(x + .5, y + .5)); got.append(S.run(s)['v'][60])
    return got


Path('beside').mkdir(exist_ok=True); rows = [row('.', (10, 10), None)]; lab = ['OURS']
for name, at in REAL:
    f = Path('beside') / (name.split()[0].lower() + '-edge.json')
    f.write_text(json.dumps(dict(name=name, room=[1, 1], at=list(at), pieces=[], look_at=[.5, .5], actors=[{'use': '../boss', 'at': [-2, -2], 'angle': 0}], players=[])))
    rows.append(row(f, (0, 0), None)); lab.append(name)
stage.grid(rows, out, lab, [s[0] for s in SHOTS], gap=3); print(out)
