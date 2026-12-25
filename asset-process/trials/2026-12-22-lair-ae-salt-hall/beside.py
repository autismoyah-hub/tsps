"""python osrs.py run beside.py [OUT.png] [--views behind,diagonal,side,wide] [--zoom 1] : ours over real boss rooms, the same boss, the same player, the same cameras."""
import sys, json
from pathlib import Path
from osrskit import scenery as S, stage
a = sys.argv[1:]; opt = lambda k, d: a[a.index(k) + 1] if k in a else d
out = a[0] if a and not a[0].startswith('--') else 'beside.png'
V = opt('--views', 'behind,diagonal,side,wide').split(','); z = float(opt('--zoom', 1))
REAL = [('Eclipse Moon', (1488, 9632, 0)), ('Kephri', (3551, 5408, 0)), ('Nightmare', (3872, 9951, 3)), ('Sol Heredit', (1825, 3107, 0)), ('Zebak', (3930, 5408, 0))]
REAL = [r for r in REAL if r[0] in opt('--real', 'Eclipse Moon,Kephri,Nightmare').split(',')]
def row(R, at=None):
    s = R.scene()
    for v in V: R.aim(s, v, v, [1], z, at=at)
    r = S.run(s); return [r[v][1] for v in V]
rows = [row(S.Room('.')), row(S.Room('round2'))]; lab = ['NOW', 'LAST ROUND']
for name, at in REAL:
    f = Path('beside') / (name.split()[0].lower() + '.json')
    f.write_text(json.dumps(dict(name=name, room=[1, 1], at=list(at), pieces=[], look_at=[.5, .5], actors=[{'use': '../boss', 'at': [-2, -2], 'angle': 0}], players=[{'at': [0, -7], 'angle': 1024}])))
    R = S.Room(f); rows.append(row(R)); lab.append(name)
stage.grid(rows, out, lab, V, gap=3); print(out)
