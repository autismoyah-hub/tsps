"""Ragna's light: a small stone cup with one flame, carried in both hands as the game carries the stone bowl (item 4704, stand 2040, walk 2041). Five of it: upright, and lying flat to the four sides (the wind's sign)."""
import numpy as np
from osrskit.gear import worn, up
from osrskit.model import Model
from osrskit.colour import hsl as h
STONE, STONE2, SOOT, F1, F2, F3 = h(6, 0, 46), h(6, 0, 36), h(5, 1, 10), h(5, 7, 80), h(8, 7, 100), h(9, 6, 115)
O = np.array([-15., 84, 0])
def ring(z, r, n=8, c=(0, 0), s=(1, 1)): return [(c[0] + r * s[0] * np.cos(np.pi * 2 * k / n), c[1] + r * s[1] * np.sin(np.pi * 2 * k / n), z) for k in range(n)]          # z: height as it is carried
def skin(rows, cols, tip=None, base=None):
    V, F, C = [p for r in rows for p in r], [], []; n = len(rows[0])
    for j in range(len(rows) - 1):
        for k in range(n): a, b, c, d = j * n + k, j * n + (k + 1) % n, (j + 1) * n + (k + 1) % n, (j + 1) * n + k; F += [(a, b, c), (a, c, d)]; C += [cols[j]] * 2
    if tip is not None: V.append(tip[0]); F += [((len(rows) - 1) * n + k, (len(rows) - 1) * n + (k + 1) % n, len(V) - 1) for k in range(n)]; C += [tip[1]] * n
    if base is not None: V.append(base[0]); F += [((k + 1) % n, k, len(V) - 1) for k in range(n)]; C += [base[1]] * n
    return V, F, C
def cup(): return skin([ring(-8, 5), ring(-2, 9), ring(5, 11), ring(5, 8), ring(1, 6)], [STONE2, STONE, STONE, SOOT], tip=((0, 0, 0), SOOT), base=((0, 0, -8), STONE2))
def flame(lean, big=1., hi=None):
    """lean (a, b): how far the tip is blown to the side; upright: none"""
    L = np.array(lean, float); f = np.linalg.norm(L); hi = hi or (46 * big if f == 0 else 15)
    rows = [ring(2, 6 * big, 6), ring(2 + hi * .3, 10 * big, 6, L * .12), ring(2 + hi * .62, 6.5 * big, 6, L * .5)]
    a = skin(rows, [F1, F2], tip=((*(L * 1.), 2 + hi), F1)); return a
def heart(lean): L = np.array(lean, float); hi = 20 if not L.any() else 8; return skin([ring(3, 4, 5), ring(3 + hi * .4, 8.2 if not L.any() else 6, 5, L * .15)], [F3], tip=((*(L * .55), 3 + hi + (2 if L.any() else 0)), F2))
def make(lean, hi=None):
    V, F, C = [], [], []
    for v, f, c in (cup(), flame(lean, hi=hi)): n = len(V); V += v; F += [(a + n, b + n, d + n) for a, b, d in f]; C += c
    # carried: height is minus back, the two sides are x and up
    P = [(O[0] + a, -(O[1] + b), -z) for a, b, z in V]; return Model.new(np.rint(P).astype(int).tolist(), [(a, c, b) for a, b, c in F], C, [50] * len(P), priority=10)
S = 52; H = .5
D = dict(xp=(1, 0), xm=(-1, 0), yp=(0, 1), ym=(0, -1)); make((0, 0)).save('up.bin')
for n, (a, b) in D.items(): make((S * a, S * b)).save(f'flat-{n}.bin'); make((20 * a, 20 * b), 36).save(f'lean-{n}.bin')          # flat: the gust is three ticks away; lean: out of the lee, but quiet
import json
from pathlib import Path
for f in sorted(Path('.').glob('*.bin')):
    q = Path('items') / f.stem; q.mkdir(parents=True, exist_ok=True); (q / 'asset.json').write_text(json.dumps(dict(name='Small light', kind='gear', slot='weapon', donor=4704, male=f'../../{f.name}', female=f'../../{f.name}', inventory=f'../../{f.name}', peers={}, icon=dict(zoom=700, angles=[1700, 0, 0], offset=[0, 0]))))
print(len(make((0, 0)).F), 'faces')
