"""The great red mug, to be held as the game's own mug is held (model 29657): same hand, same height, a third larger."""
import math
from osrskit.sculpt import Skin
from osrskit.gear import lay_flat
from osrskit.colour import hsl as h
RED, REDD, REDL, WHITE, W2, TEA, DARK = h(0, 7, 26), h(0, 7, 17), h(0, 7, 34), h(8, 1, 104), h(8, 1, 84), h(4, 7, 26), h(4, 2, 8)
def mug(s, c, r, high, hand, n=10, label=50, mark=True):
    x, u, b = c; tau = math.tau; s.part('mug', label)
    ring = lambda k, q: s.pts([(x + r * q * math.cos(tau * (i + .5) / n), u + high * k, b + r * q * math.sin(tau * (i + .5) / n)) for i in range(n)])
    A = [ring(0, .88), ring(.08, .98), ring(.84, 1), ring(.86, 1.08), ring(1, 1.08), ring(1, .86), ring(.82, .84)]
    s.cap(A[0], REDD); s.tube(A, [REDD, RED, WHITE, WHITE, WHITE, W2], close=None); s.cap(A[6], TEA)
    s.paint('mug', lambda p, nn, k: k if k != RED else REDL if nn[2] < -.5 else REDD if nn[2] > .5 else RED)
    hx, hb = hand; p = lambda o, k: (x + hx * o * r, u + high * k, b + hb * o * r); q = r * .2
    s.limb([(p(.9, .76), q, q), (p(1.5, .78), q, q), (p(1.86, .5), q, q), (p(1.5, .2), q, q), (p(.9, .22), q, q)], RED, ridge=(0, 1, 0), sides=5, stagger=False)
    for a, w in ((2.4, 0), (.6, 1), (4.4, 0)): s.part('mug', label); s.limb([((x + r * .5 * math.cos(a), u + high * .83, b + r * .5 * math.sin(a)), .4, .4), ((x + r * .2 * math.cos(a + .8), u + high * .85, b + r * .2 * math.sin(a + .8)), 1.4, .9), ((x + r * .5 * math.cos(a + 1.6), u + high * .83, b + r * .5 * math.sin(a + 1.6)), .4, .4)], DARK, sides=4, stagger=False)
def make(): s = Skin(); mug(s, (-31, 74, -9), 9.5, 26, (0, 1)); return s.finish()
if __name__ == '__main__':
    for x in 'mf': make().save(f'weapon-{x}.bin')
    s = Skin(); mug(s, (0, 0, 0), 34, 90, (1, 0)); s.finish().save('weapon-i.bin'); print('mug done')
