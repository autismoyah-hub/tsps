"""The ferryman's quant: the pole he pushed the ferry with. Its iron shoe is a duck's foot, so that it does not sink in the mud; the wood is black as far as it stood in the river.
Outline read off paint/quant-1.png in its pixels, hand at (0, 0, 0), foot up, toes toward the front (-back); held as the Merfolk trident is held."""
import numpy as np
from osrskit.gear import bind_like, lay_flat
from osrskit.sculpt import Skin
from osrskit.colour import hsl
REF, K, HAND, X0 = 21649, 200 / 1158, 684, 627
IRON, IRON2, DARK, CLAW = hsl(7, 0, 45), hsl(7, 0, 38), hsl(7, 0, 28), hsl(7, 0, 72)
WET, WET2, ASH, ASH2, END = hsl(5, 2, 17), hsl(5, 2, 14), hsl(8, 2, 60), hsl(8, 2, 54), hsl(8, 2, 48)

# name: pixel x, pixel y, half thickness. The outline, from the ankle's left side round over the three toes and the spur to its right side
O = [('A', 603, 318, 4.4), ('B', 598, 291, 3.4), ('C', 578, 276, 2.4), ('D', 438, 234, 1.4), ('E', 401, 206, .8), ('F', 415, 185, .8), ('G', 455, 181, 1.6), ('H', 484, 180, 1), ('J', 507, 146, 1), ('K', 502, 121, 1.6),
     ('L', 494, 97, .8), ('M', 506, 84, .8), ('N', 538, 97, 1.6), ('P', 572, 111, 1), ('Q', 606, 102, 1), ('R', 617, 74, 1.6), ('S', 625, 47, .8), ('T', 647, 53, .8), ('U', 660, 77, 1.6), ('V', 662, 121, 1.6),
     ('W', 655, 205, 2.4), ('X', 662, 243, 2.4), ('Y', 700, 242, 1.4), ('Z', 700, 262, 1.4), ('a', 672, 272, 2.4), ('b', 653, 291, 3.4), ('c', 651, 318, 4.4)]
IN = [('hub', 627, 262, 5.6), ('m1', 447, 207, 3.4), ('m2', 520, 109, 3.4), ('m3', 638, 75, 3.4), ('v1', 556, 214, 1.6), ('v2', 600, 164, 1.6)]
FACE = [('hub', 'm1', 'G'), ('hub', 'G', 'v1'), ('v1', 'G', 'H'), ('v1', 'H', 'J'), ('v1', 'J', 'K'), ('v1', 'K', 'hub'), ('hub', 'K', 'm2'), ('hub', 'm2', 'N'), ('hub', 'N', 'v2'), ('v2', 'N', 'P'), ('v2', 'P', 'Q'), ('v2', 'Q', 'R'),
        ('v2', 'R', 'hub'), ('hub', 'R', 'm3'), ('hub', 'm3', 'U'), ('hub', 'U', 'V'), ('hub', 'V', 'W'), ('hub', 'W', 'X'), ('hub', 'X', 'a'), ('X', 'Y', 'a'), ('Y', 'Z', 'a'), ('hub', 'a', 'b'), ('hub', 'b', 'c'), ('hub', 'c', 'A'), ('hub', 'A', 'B'),
        ('hub', 'B', 'C'), ('hub', 'C', 'D'), ('hub', 'D', 'm1')]
CLAWS = [('m1', 'D', 'E'), ('m1', 'E', 'F'), ('m1', 'F', 'G'), ('m2', 'K', 'L'), ('m2', 'L', 'M'), ('m2', 'M', 'N'), ('m3', 'R', 'S'), ('m3', 'S', 'T'), ('m3', 'T', 'U')]
WEB = {'v1', 'v2'}


def crisp(m, least=30):
    """Every edge sharper than `least` degrees breaks the light (from the kit's trial `foothold`)."""
    F = m.F; V = np.array(m.V, float); n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); n /= np.maximum(1e-9, np.linalg.norm(n, axis=1))[:, None]; up = list(range(len(F))); own = {}
    def root(i):
        while up[i] != i: i = up[i]
        return i
    for i, f in enumerate(F):
        for a, b in ((0, 1), (1, 2), (2, 0)):
            e = tuple(sorted((int(f[a]), int(f[b])))); j = own.setdefault(e, i)
            if j != i and n[i] @ n[j] > np.cos(np.radians(least)): up[root(i)] = root(j)
    at, G = {}, []
    for i, f in enumerate(F): G.append([at.setdefault((root(i), int(v)), len(at)) for v in f])
    m = m.copy(); m.d['faces'] = G; m.d['vertices'] = [m.d['vertices'][v] for _, v in at]; L = m.d['vertex_skins']; m.d['vertex_skins'] = [L[v] for _, v in at] if L else L; return m


def make(wood=3.7, cut=0, head=1.22, fist=None):
    """wood: half the pole's width; cut: so much shorter; head: so much larger foot; fist: where the pole is cut away under the hand (worn only)."""
    s = Skin(); s.part('foot', 50); base = (HAND - 318)*K; P = {}
    def at(px, py): return (HAND - py - 318*0)*K, (px - X0)*K
    for n, px, py, t in O + IN:
        u, b = at(px, py); u = (u - base)*head + base - cut; b *= head
        P[n] = [s.v(q*max(1, t*head*1.05), u, b) for q in (1, -1)]
    for f, claw in [(f, 0) for f in FACE] + [(f, 1) for f in CLAWS]:
        for q in (0, 1): s.tri(*[P[n][q] for n in f], CLAW if claw else IRON2 if set(f) & WEB else IRON)
    names = [o[0] for o in O]; claws = set('DE EF FG KL LM MN RS ST TU'.split())
    for a, b in zip(names, names[1:]): s.quad(P[a][0], P[b][0], P[b][1], P[a][1], CLAW if a + b in claws else DARK)
    ring = lambda u, r: s.ring((0, u, 0), r, r, 8, turn=22.5)
    c0, c1, c2 = ring(base - cut - 1, 5.6), ring(base - cut - 5, 5.6), ring(base - cut - 6, wood)
    s.bridge([P['A'][0], P['c'][0], P['c'][1], P['A'][1]], c0, IRON); s.tube([c0, c1, c2], [IRON2, DARK], close=None)
    s.part('pole', 50); line = ring((HAND - 577)*K - cut, wood); end = ring((HAND - 1158)*K, wood)
    s.between(c2, line, lambda k: WET if k % 4 < 2 else WET2, both=False); grain = lambda k: ASH if k % 4 < 2 else ASH2
    if fist: a, b = ring(fist[1], wood), ring(fist[0], wood); s.between(line, a, grain, both=False); s.cap(a, END); s.cap(b, END); s.between(b, end, grain, both=False)
    else: s.between(line, end, grain, both=False)
    s.part('shoe', 50); e = [ring((HAND - 1160)*K, wood + 1.2), ring((HAND - 1198)*K, wood + 1.2), ring((HAND - 1205)*K, wood - .5)]
    s.between(end, e[0], DARK, both=False); s.tube(e, [IRON, IRON2], close=None); s.cap(e[-1], DARK)
    return crisp(s.finish())


if __name__ == '__main__':
    m = make(fist=(-2.5, 2.5)); print(len(m.F), 'faces')
    for x in 'mf': bind_like(m, REF, (0, 0, 0), x, axes=((0, 1, 0), (0, 0, -1))).save(f'weapon-{x}.bin')
    lay_flat(make(wood=6, cut=34, head=1.6)).save('weapon-i.bin')
