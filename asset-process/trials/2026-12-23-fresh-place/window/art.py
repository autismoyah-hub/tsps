"""The bell in its coat, seen from the front, in pixels from the middle of the picture (170 x 200). Every part that comes or goes is a model of its own."""
import math, random
from osrskit.drawn import Plate
from osrskit.colour import hsl as h
W, H = 170, 200
BRONZE, BRONZE_L, BRONZE_D = h(6, 4, 48), h(7, 4, 62), h(6, 4, 34)
CLAY = [h(5, 2, 58), h(5, 2, 52), h(5, 2, 62)]; CLAY_D = h(4, 2, 26); BRICK = [h(3, 3, 36), h(3, 3, 30)]; DARK = h(4, 2, 8); IRON = h(5, 1, 20)
# right half of the bell: (y, half width), crown to lip
BELL = [(-64, 14), (-56, 28), (-40, 33), (-10, 36), (24, 42), (46, 52), (60, 63), (68, 64)]
BANDS = {'crown': (-86, -30), 'waist': (-30, 24), 'lip': (24, 70)}
def bw(y):
    for (a, r), (b, s) in zip(BELL, BELL[1:]):
        if a <= y <= b: return r + (s - r) * (y - a) / (b - a)
    return BELL[0][1] if y < BELL[0][0] else BELL[-1][1]

def tone(c, d): return c + d                      # lightness is the low seven bits
def sag(x, r, deep=6):                             # how much lower a level line lies in its middle: the thing is round
    return deep * max(0, 1 - (x / max(r, 1)) ** 2)
COLS = (-1, -.86, -.64, -.36, -.06, .24, .54, .80, 1)
SHADE = (-16, -8, 0, 8, 10, 2, -8, -18)          # lit from the upper left, turning away at both sides

def brick():
    p = Plate(soft=True); rnd = random.Random(2); xs = [-82, -58, -30, 0, 28, 57, 82]
    for x0, x1 in zip(xs, xs[1:]):
        c = rnd.choice(BRICK); P = [(x0, 68 + sag(x0, 90, 8)), (x1, 68 + sag(x1, 90, 8)), (x1, 82 + sag(x1, 90, 8)), (x0, 82 + sag(x0, 90, 8))]
        p.block(P, c, edge=3, up=8, tip=3)
    return p

def rows(p, ys, half, col, z, rnd=None, jit=0.):
    """a round thing seen from the front, as bands of faces that sag in the middle and darken toward both sides"""
    grid = []
    for j, y in enumerate(ys):
        r = half(y)
        grid.append([(t * r + (rnd.uniform(-jit, jit) if rnd and 0 < i < 8 else 0), y + sag(t * r, r, 7 if y > -60 else 2) + (rnd.uniform(-jit, jit) if rnd and 0 < j < len(ys) - 1 else 0),
                      z + 16 * math.sqrt(max(0, 1 - t * t))) for i, t in enumerate(COLS)])
    V = [[p._v(*q) for q in row] for row in grid]
    for j in range(len(ys) - 1):
        for i in range(8):
            c = col(i, j)
            p.tri(V[j][i], V[j][i + 1], V[j + 1][i + 1], c); p.tri(V[j + 1][i + 1], V[j + 1][i], V[j][i], c)

def bell():
    p = Plate(soft=True)
    ys = [-64, -59, -52, -40, -26, -10, 8, 24, 36, 46, 54, 60, 68]
    rows(p, ys, bw, lambda i, j: tone(BRONZE_L if j in (2, 10) else BRONZE, SHADE[i] + (3 if (i + j) % 5 == 0 else 0)), 2)
    p.face([(-14, -63), (-8, -70), (8, -70), (14, -63)], BRONZE, z=22, tip=3)
    for x0, x1, d in ((-17, -8, 6), (8, 17, -10)): p.block([(x0, -84), (x1, -84), (x1, -66), (x0, -66)], tone(BRONZE, d), edge=3, up=8, z=16)
    p.block([(-20, -93), (20, -93), (17, -81), (-17, -81)], tone(BRONZE, 4), edge=3, up=8, z=20)
    return p

def half(y): return 12 if y < -92 else 27 if y < -82 else bw(y) + 12

def coat(band):
    p = Plate(soft=True); rnd = random.Random(len(band) * 7)
    ys = {'crown': [-97, -86, -74, -62, -52, -41, -30], 'waist': [-30, -17, -4, 10, 24], 'lip': [24, 36, 48, 59, 70]}[band]
    base = CLAY[0]
    rows(p, ys, half, lambda i, j: tone(base, SHADE[i] + rnd.choice((-4, -2, 0, 0, 3))), 24, rnd, 2.2)
    # flecks of straw and grit in the loam, and a lip of it where it has been daubed on
    for k in range(14):
        y = rnd.uniform(ys[0] + 4, ys[-1] - 4); x = rnd.uniform(-.8, .8) * half(y); yy = y + sag(x, half(y), 7)
        p.face([(x - rnd.uniform(3, 6), yy), (x, yy - 2), (x + rnd.uniform(3, 6), yy + 1), (x, yy + 2)], tone(base, rnd.choice((-14, -10, 9))), z=44)
    if band != 'crown':                            # the iron wire that binds this band
        y = -8 if band == 'waist' else 43; r = half(y) + 1
        for a, b in zip(COLS, COLS[1:]):
            x0, x1 = a * r, b * r; y0, y1 = y + sag(x0, r, 7) + a * 2, y + sag(x1, r, 7) + b * 2
            p.face([(x0, y0 - 2), (x1, y1 - 2), (x1, y1 + 2), (x0, y0 + 2)], IRON, z=46)
    return p

def fissure(p, way, wide, z):
    """a split: dark in it, a lit lip on its right side"""
    for i, ((x0, y0), (x1, y1)) in enumerate(zip(way, way[1:])):
        w0 = wide * (1 - i / len(way)); w1 = wide * (1 - (i + 1) / len(way))
        p.face([(x0 - w0, y0), (x0 + w0, y0), (x1 + w1 + .4, y1), (x1 - w1 - .4, y1)], DARK, z=z)
        p.face([(x0 + w0, y0), (x0 + w0 + 2.2, y0), (x1 + w1 + 2.2, y1), (x1 + w1 + .4, y1)], CLAY[0] + 16, z=z)

def crack(band):
    p = Plate(soft=True)
    W0 = {'crown': (-6, -84), 'waist': (12, -28), 'lip': (-20, 28)}[band]
    D = {'crown': [(0, 0), (8, 9), (3, 17), (10, 26), (6, 36), (9, 46)], 'waist': [(0, 0), (-9, 8), (-3, 17), (-12, 26), (-7, 37), (-10, 46)], 'lip': [(0, 0), (7, 7), (-1, 14), (6, 23), (0, 31), (3, 40)]}[band]
    way = [(W0[0] + x, W0[1] + y) for x, y in D]
    fissure(p, way, 3.6, 50)
    for k, d in ((1, -1), (3, 1)):
        x, y = way[k]; fissure(p, [(x, y), (x + 8 * d, y + 2), (x + 13 * d, y + 8), (x + 20 * d, y + 8)], 1.8, 50)
    return p

def shards(n, seed):
    p = Plate(soft=True); r = random.Random(seed)
    for i in range(n):
        x = r.choice((-1, 1)) * r.uniform(58, 80); y = r.uniform(62, 78); s = r.uniform(5, 10)
        p.block([(x - s, y), (x - s * .2, y - s * .8), (x + s, y - s * .1), (x + s * .4, y + s * .6)], r.choice(CLAY), edge=2, up=3, z=44 + i)
    return p

def flaw():
    p = Plate(soft=True)
    WAY = [(16, -20), (6, -4), (18, 12), (8, 28), (20, 46), (12, 68)]
    for i, ((x0, y0), (x1, y1)) in enumerate(zip(WAY, WAY[1:])):
        w = 1.2 + i * .7; p.face([(x0 - w, y0), (x0 + w, y0), (x1 + w + .5, y1), (x1 - w - .5, y1)], DARK, z=30); p.face([(x0 + w, y0), (x0 + w + 2, y0), (x1 + w + 2.5, y1), (x1 + w + .5, y1)], BRONZE_L + 14, z=30)
    return p

def make():
    brick().save('brick.bin'); bell().save('bell.bin'); flaw().save('flaw.bin')
    for b in BANDS: coat(b).save(f'coat_{b}.bin'); crack(b).save(f'crack_{b}.bin')
    shards(5, 1).save('shards1.bin'); shards(10, 2).save('shards2.bin'); shards(16, 3).save('shards3.bin')
