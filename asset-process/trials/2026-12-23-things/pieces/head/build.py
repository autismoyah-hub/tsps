"""The first head. Before the Gaffer blew himself the one he wears he blew this; it sagged, and he left it on a lump of slag in his hall. It has been cold for a long time, and it still looks at whoever comes in."""
import math
from osrskit.mass import Mass
from osrskit.colour import hsl as h
S = [h(40, 1, 17), h(40, 1, 25), h(6, 2, 20)]; BR, BR2, BRD = h(7, 4, 30), h(8, 4, 42), h(6, 3, 18)
G = [h(30, 2, 46), h(30, 2, 58), h(31, 2, 72)]; SOOT, SOOT2, ASH, ASH2 = h(5, 1, 7), h(5, 2, 20), h(6, 1, 26), h(6, 1, 42)
p = Mass(8); p.part('slag')
p.body((0, 0, 4), [(0, 62), (12, 66), (30, 58), (50, 47), (64, 40), (70, 30)], 13, lambda j, k: S[2] if k in (4, 5, 9) and j < 2 else S[0 if j < 2 else 1], 4, lambda j, k: 1 + .09 * math.sin(k * 2.3 + j * .9))
p.part('collar'); p.body((0, 62, 4), [(0, 27), (3, 33), (13, 32), (18, 27), (16, 21)], 12, lambda j, k: BR2 if j == 1 else BR if j < 3 else BRD, .8, lean=(3, 0), top=BRD)
p.part('glass'); N = 24
rows = [(76, 22), (80, 33), (88, 44), (98, 54), (110, 62), (124, 68), (138, 70), (152, 67), (165, 61), (177, 51), (187, 38), (194, 22), (197, 9)]
u = lambda j: j / (len(rows) - 1)
def sag(j, k):                                                               # it has run down on his left: a jowl, and the crown gone soft
    w = math.tau * k / N; side = max(0, math.sin(w - .5)); return 1 + side * .32 * math.sin(math.pi * min(1, u(j) * 1.7)) * (u(j) < .59) - .08 * max(0, -math.sin(w)) * (j > 4)
def fall(j, k): w = math.tau * k / N; return -max(0, math.sin(w - .5)) * 20 * math.sin(math.pi * min(1, .15 + u(j) * .8))
n0 = len(p.F); R = p.body((6, 0, 2), rows, N, lambda j, k: G[0] if j < 2 else G[2] if j >= 8 else G[1], 1., sag, lean=(12, -4), rise=fall, top=G[2])
for i in range(n0, len(p.F)): p.alpha[i] = 60
burnt = lambda P: p.patch(R, P, SOOT, SOOT2)
oval = lambda k, j, rk, rj, lean=0., n=11: [(k + rk * math.sin(math.tau * i / n) + lean * math.cos(math.tau * i / n), j + rj * math.cos(math.tau * i / n)) for i in range(n)]
p.part('face', priority=2); burnt(oval(-3.0, 7.9, 1.35, 1.25)); burnt(oval(2.6, 7.0, 1.2, 1.75, .35))
low = [(-2.4, 5.1), (-1.0, 4.7), (.6, 4.0), (2.2, 3.1), (3.4, 2.6)]; burnt([(k, j + .55 * w) for (k, j), w in zip(low, (.6, 1, 1.1, 1, .7))] + [(k, j - .5 * w) for (k, j), w in zip(low[::-1], (.7, 1, 1.1, 1, .6))])          # the mouth has slipped with the rest
p.part('drip'); p.body((62, 38, -10), [(0, 4), (7, 8), (18, 9), (34, 6), (52, 5)], 7, G[1], .8, lean=(-4, 4))
p.part('wick'); p.body((6, 76, 4), [(0, 16), (16, 24), (38, 21), (58, 13), (74, 9), (90, 3)], 8, lambda j, k: ASH2 if j > 2 else ASH, 2.5, lean=(-14, 6))          # what is left of the fire
m = p.finish(); m.save('model.bin'); print(len(m.F), 'faces')
