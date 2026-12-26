"""shoot.py still | film [zoom]: the five on Holdfast. Three shots: all of them in the gale; the Cowherd hauls her down; they walk."""
import sys, json
from pathlib import Path
from osrskit.scenery import Room, run
from osrskit.asset import Asset
from osrskit import stage
COW = '../' + open('cow.txt').read().strip(); T = 'attack' if 'crude' not in COW else 'haul'
def room(change=None):
    R = Room('ensemble.json'); A = R.d['actors']
    for a in A:
        if a['use'].split('/')[-1] in ('crude', 'cowherd', 'cowherd2', 'cowherd-b'): a['use'] = COW; a['clip'] = 'idle'
    if change: change(R, A)
    return R
def cow(A): return next(a for a in A if a['use'] == COW)
if sys.argv[1] == 'still':
    R = room(); s = R.scene(); R.aim(s, 'a', (1985, 262), [int(sys.argv[2]) if len(sys.argv) > 2 else 125], 2.5, dist=1000, at=(17.4, 11.8)); r = run(s); r['a'][min(r['a'])].save('five.png'); print(r['a'][min(r['a'])].size)
else:
    z = float(sys.argv[2]) if len(sys.argv) > 2 else 1.5; F = []
    R = room(); s = R.scene(); R.aim(s, 'f', (1985, 262), range(0, 260, 2), z, dist=1000, at=(17.4, 11.8)); r = run(s); F += [r['f'][k] for k in sorted(r['f'])]
    ids = {}
    def two(R, A):
        nid, c = Asset(R.dir / COW).place(R.o)[:2]; ids.update(c)
    R = room(two); s = R.scene(); n = [i for i, a in enumerate(R.d['actors']) if a['use'] == COW][0]; L = [i for i, l in enumerate(s.lines) if l.startswith('npc ')]; q = s.lines[L[n]].split(' seq=')[0]; s.lines[L[n]] = q + f' seq={ids["idle"]}@0 seq={ids[T]}@30 seq={ids["idle"]}@90 seq={ids[T]}@150'
    c = cow(R.d['actors'])['at']; R.aim(s, 'f', (1940, 215), range(0, 216, 2), z, dist=920, at=(c[0] + 2.8, c[1] + 2.4)); r = run(s); F += [r['f'][k] for k in sorted(r['f'])]
    def three(R, A):
        R.d['actors'] = [a for a in A if a['use'] != COW]
        for a, at in zip(R.d['actors'], ([11, 14], [21, 9], [20, 8], [22, 12])): a['at'] = at; a['clip'] = None
    R = room(three); s = R.scene(); K = 0
    for i, a in enumerate(R.d['actors']):
        x, y = a['at']; d = 1 if 'alpaca' in a['use'] else -1
        for k in range(1, 11): s.add(f'walk n{i + 1} {R.x + x + d * k} {R.y + y} {(k - 1) * 30} 1')
    R.aim(s, 'f', (1985, 262), range(0, 260, 2), z, dist=900, at=(16.6, 10.6)); r = run(s); F += [r['f'][k] for k in sorted(r['f'])]
    stage.film(F, 'film.webp', 2); F[0].save('film-first.png'); W = [F[i] for i in (20, 60, 100, 140, 160, 175, 185, 200, 235, 275, 315, 355)]; w, h = W[0].size
    from PIL import Image
    S = Image.new('RGB', (4 * w // 2, 3 * h // 2)); [S.paste(f.resize((w // 2, h // 2)), (i % 4 * (w // 2), i // 4 * (h // 2))) for i, f in enumerate(W)]; S.save('film-strip.png'); print(len(F), 'frames', F[0].size)
