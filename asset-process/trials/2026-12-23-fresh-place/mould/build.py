"""The bell mould in its pit ring. A great bell stands mouth down on a ring of brick; over it the clay coat it was cast in, held by two iron hoops.
Struck off from the crown down: whole -> crown bare -> waist bare -> bare bell (or cracked, if struck wrong)."""
import math
from osrskit.mass import Mass
from osrskit.colour import hsl as h
N = 11                      # few sides, as a thing daubed by hand
LOAF = lambda j, k: 1 + .075 * math.sin(k * 2.3 + 1.1) + .05 * math.sin(k * 1.3 + j * 1.9) - (.09 if k == 4 and 2 <= j <= 4 else 0)
CLAY, CLAY2, CLAY_IN = h(5, 2, 48), h(5, 2, 38), h(4, 2, 22)
BRONZE, BRONZE2, LIP, SHADE = h(6, 4, 36), h(6, 4, 29), h(7, 4, 48), h(5, 3, 16)
BRICK, BRICK2, IRON = h(3, 3, 30), h(3, 3, 22), h(5, 1, 12)

def ring(p):
    p.part('ring', 'ring')
    p.body((0, 0, 0), [(0, 108), (20, 106), (26, 98), (26, 70)], 12, lambda j, k: BRICK2 if j == 0 else BRICK if j == 1 else CLAY_IN, .8, top=SHADE)

# the bell: (height, radius), foot to crown
BELL = [(26, 84), (36, 86), (46, 74), (66, 62), (96, 55), (126, 52), (144, 48), (156, 38), (162, 22)]
def bell(p, crack=False):
    p.part('bell', 'bell')
    def col(j, k):
        if j <= 1: return LIP
        if j in (2,): return BRONZE2
        if j == 5: return LIP
        return BRONZE
    R = p.body((0, 0, 0), BELL, N, col, 0.0, top=BRONZE2)
    # the canons: the loop it will hang by
    for s in (-1, 1):
        p.beam((s * 20, 160, 0), (s * 18, 190, 0), 13, 17, BRONZE2, chamfer=3)
    p.beam((-24, 188, 0), (24, 188, 0), 14, 18, BRONZE, chamfer=4)
    if crack:
        way = [((8, 36, -86), 9), ((-4, 56, -68), 7), ((10, 78, -59), 6), ((-2, 100, -55), 5), ((6, 120, -53), 3)]
        p.crack(way, h(4, 2, 6), (0, .2, -1), lift=2.5)

COAT = [(26, 100), (40, 103), (66, 84), (96, 74), (126, 71), (150, 66), (172, 54), (188, 30), (206, 18), (214, 22)]
def rad(y):
    for (a, r), (b, s) in zip(COAT, COAT[1:]):
        if a <= y <= b: return r + (s - r) * (y - a) / (b - a)
    return COAT[-1][1]

def coat(p, top, seed):
    """the clay up to height `top`, broken off in a jagged edge"""
    p.part('coat', 'coat')
    jag = [(math.sin(k * 2.7 + seed) * 11 + math.sin(k * 5.1 + 2 * seed) * 7) for k in range(N)]
    whole = top >= 214
    rows = [(y, r) for y, r in COAT if y < top - 14] if not whole else list(COAT)
    if not whole:
        rows += [(top, rad(top)), (top - 2, rad(top) - 11), (30, rad(30) - 11)]
    n = len(rows) - (0 if whole else 1)
    def rise(j, k): return 0 if whole or j < n - 2 or j >= n else jag[k]
    def col(j, k):
        if not whole and j >= n - 3 and j == n - 2: return CLAY_IN
        if j == 0: return CLAY2
        if whole and j >= 7: return CLAY2
        return CLAY
    p.body((0, 0, 0), rows, N, col, 2.5, lambda j, k: LOAF(j, k) if whole or j < n - 1 else 1 + .075 * math.sin(k * 2.3 + 1.1), rise=rise, top=CLAY_IN if whole else False, lean=(9, 0))
    if whole:                                    # the pouring cup the bronze went in by, and the two vents
        p.part('cup', 'coat'); p.body((0, 212, 0), [(0, 16), (12, 22), (18, 26), (18, 16), (12, 12)], 10, lambda j, k: CLAY2 if j < 3 else CLAY_IN, 0.0, bottom=False, top=CLAY_IN)
        for s in (-1, 1): p.beam((s * 34, 178, 0), (s * 46, 212, 0), 12, 12, CLAY, chamfer=2, ends=CLAY_IN)
    for y, tip in ((64, 7), (132, -11)):
        if y < top - 20:
            p.part('hoop', 'coat')
            p.body((0, 0, 0), [(y - 3, rad(y - 3) - 3), (y - 2, rad(y - 3) * 1.08), (y + 3, rad(y + 3) * 1.08), (y + 4, rad(y + 4) - 3), (y - 3, rad(y - 3) - 3)], N, IRON, 0.0,
                   lambda j, k: LOAF(2, k), rise=lambda j, k: tip * math.sin(k * math.tau / N + .6), bottom=False, top=False)
    if top > 100:                                # the wet foot, patched with darker loam where it cracked in the drying
        p.part('patch', 'coat')
        p.lump((-52, 56, -66), (26, 30, 12), 7, CLAY2); p.lump((66, 44, -40), (14, 22, 20), 6, CLAY2)

def shards(p, count, seed):
    import random
    r = random.Random(seed); p.part('shards', 'ring')
    for i in range(count):
        a = r.uniform(math.pi * .55, math.pi * 1.45) if i % 3 else r.uniform(0, math.tau)
        d = r.uniform(101, 109); s = r.uniform(9, 17)
        p.lump((d * math.sin(a), s * .35, d * math.cos(a)), (s, s * .5, s * .8), 5, CLAY if i % 2 else CLAY2)

def make(name, top, debris, crack=False):
    p = Mass(5); ring(p)
    bell(p, crack)
    if top: coat(p, top, 1.3 if top > 100 else 2.9)
    if debris: shards(p, debris, debris)
    from osrskit.rig import Rig
    g = Rig('mould'); g.joint('ring', None, (0, 0, 0)); g.joint('bell', 'ring', (0, 26, 0)); g.joint('coat', 'ring', (0, 26, 0))
    m = p.finish(g.numbers()); m.save(name + '.bin'); print(name, len(m.F))

make('model', 214, 0)
make('crown', 138, 5)
make('waist', 82, 11)
make('bare', 0, 16)
make('cracked', 0, 16, True)
