"""The landing: a short crooked jetty of planks, toward +x (east)."""
import random
from osrskit.mass import Mass
from osrskit.colour import hsl as h
W, W2, P = h(5, 2, 36), h(5, 2, 30), h(5, 2, 22); p = Mass(2); r = random.Random(4)
for i in range(15): x = -300 + i * 41; p.part('plank'); u = 26 - i * .5 + 3 * ((i * 7) % 3 - 1); p.board((x, u, 6 * ((i * 5) % 3 - 1)), (36, 8, 176 + 10 * ((i * 3) % 4)), W if (i * 11) % 3 else W2, chamfer=1.5, turn=r.uniform(-3, 3)) if 'turn' in p.board.__code__.co_varnames else p.board((x, u, 6 * ((i * 5) % 3 - 1)), (36, 8, 176 + 10 * ((i * 3) % 4)), W if (i * 11) % 3 else W2, chamfer=1.5)
for x in (-250, -60, 130, 285):
    for s in (-1, 1): p.part('pile'); p.beam((x, -60, s * 76), (x + 4 * s, 52 if x > 100 else 40, s * 74), 17, 17, P, chamfer=2)
m = p.finish(); m.save('model.bin'); print(len(m.F), 'faces')
