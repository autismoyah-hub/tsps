"""The gather in flight, again: ONE skin of molten glass. The nose is where it is thick; behind, the same skin is torn into strips of unequal length that lick and let go. No ball, no cones, no beads."""
import math, random
from osrskit.effects import Fx
from osrskit.rig import Rig
from osrskit.colour import hsl as h
R = random.Random(12); tau = math.tau
HOT, GOLD, MID, DEEP, DARK, CRUST = h(9, 7, 92), h(7, 7, 74), h(6, 7, 56), h(4, 7, 40), h(3, 6, 27), h(3, 4, 14)
N, Z = 13, (-58, -46, -30, -12, 8, 28, 48, 68, 90, 114, 140, 170)
WIDE = (9, 21, 27, 33, 38, 40, 39, 36, 34, 31, 29, 27)          # thickest behind the nose: a rag in the wind, no head
END = [8, 4, 10, 6, 11, 5, 7, 3, 9, 6, 11, 4, 7]          # how many rings each strip of the skin reaches
bump = [[1 + R.uniform(-.30, .30) for _ in range(N)] for _ in Z]; lean = [(8 * math.sin(i * .8), 6 * math.sin(i * .6 + 1)) for i in range(len(Z))]
f, g = Fx(), Rig('projectile'); g.joint('all', None, (0, 0, 0)); C = 5
for c in range(C): g.joint(f's{c}', 'all' if c == 0 else f's{c - 1}', (0, 0, (-20, 14, 50, 90, 140)[c]))
of = lambda i: f's{min(C - 1, (0, 0, 0, 0, 1, 1, 2, 2, 3, 3, 4, 4)[i])}'
def at(i, k, q=0.): a = tau * (k + q + .35 * math.sin(i * .7)) / N; r = WIDE[i] * bump[i][k % N] * (1 if q == 0 else 1.02); return lean[i][0] + r * math.sin(a), lean[i][1] + r * .92 * math.cos(a), Z[i]
f.apart = True; V = {}
for i in range(len(Z)):
    f.part('skin', of(i))
    for k in range(N): V[i, k] = f.v(*at(i, k))
nose = (f.part('skin', 's0'), f.v(3, -9, -64))[1]; f.apart = False
LICK = [R.uniform(-1.4, 1.4) for _ in range(N)]
def paint(i, k):          # each lick of it keeps a tone from end to end; the hot is a streak inside, never the front
    x = LICK[k % N] + i * .22 + R.uniform(-.5, .5); return GOLD if x < -.3 else MID if x < 1.1 else DEEP if x < 2.3 else DARK
f.glow('skin', 0)
for k in range(N):
    j = (k + 1) % N; [f.tri(*q, (MID, DEEP, GOLD)[k % 3]) for q in ((nose, V[0, k], V[0, j]), (nose, V[0, j], V[0, k]))]
    for i in range(END[k]):
        f.part('skin', of(i)); a, b, c, d = V[i, k], V[i, j], V[i + 1, j], V[i + 1, k]; col = HOT if 3 <= i <= 6 and k % N in (2, 8) else paint(i, k)
        if i == END[k] - 1:          # the strip runs out in a point, now at one side, now at the other
            t = R.choice((c, d)); [f.tri(*q, col) for q in ((a, b, t), (a, t, b))]
        else:
            for q in (((a, b, c), (a, c, d)) if (i + k) % 2 else ((a, b, d), (b, c, d))): f.tri(*q, col); i > 2 and f.tri(q[0], q[2], q[1], DEEP)
def pose(t):
    u = t / 30; p = {'all': (0, 0, 14 * math.sin(tau * u))}
    for c in range(C):
        w = tau * (u * (1 if c < 2 else 2) - c * .23); p[f's{c}'] = ((2 + 5 * c) * math.sin(w), (2 + 6 * c) * math.cos(w * 1 + .7), 5 * c * math.sin(w + 1)); p[f's{c}.scale'] = (1 + .16 * math.sin(w + 2), 1 + .16 * math.cos(w), 1 + (.05 + .07 * c) * math.sin(w))
    return p
if __name__ == '__main__': g.sampled('projectile', pose, 30, 2, loop=True); m = f.done(g); m.save('projectile.bin'); g.write('clips/projectile'); print(len(m.F))
