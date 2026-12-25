"""The arch: seven stones that can be pulled, the wall round them, the river under them; and the heap when it has come down. Pixels from the middle of the picture (344 x 196)."""
import math, random
from osrskit.drawn import Plate
from osrskit.colour import hsl as h
W, H, CY, RI, RO, N = 344, 196, 98, 92, 162, 7                                  # the arch stands on the lower edge
STONE = [h(8, 1, 74), h(8, 1, 80), h(7, 1, 70), h(8, 1, 88), h(8, 1, 77), h(7, 1, 72), h(8, 1, 82)]
WALL = [h(8, 1, 52), h(8, 1, 47), h(7, 1, 56), h(8, 1, 50)]; NICHE = [h(6, 3, 26), h(6, 3, 22), h(6, 3, 30), h(6, 3, 24), h(6, 3, 18), h(6, 3, 20)]; HOLE, HOLE2 = h(7, 2, 13), h(7, 2, 9); MOSS = [h(13, 3, 42), h(14, 3, 34)]; WATER = [h(38, 2, 40), h(38, 2, 34), h(37, 2, 46), h(38, 2, 30)]
A = [math.pi * (i / N - .5) for i in range(N + 1)]                             # from the west foot over the crown to the east foot, 0 is up
at = lambda r, a: (r * math.sin(a), CY - r * math.cos(a))


def wedge(i, gap=1.5):
    """The outline of stone i; the keystone (3) is longer at both ends."""
    a, b = A[i], A[i + 1]; ri, ro = (RI - 8, RO + 12) if i == 3 else (RI, RO); d = gap / RI; m = (a + b) / 2
    return [at(ri, a + d), at(ro, a + d * .6), at(ro + (3 if i != 3 else 0), m), at(ro, b - d * .6), at(ri, b - d), at(ri - 1, m)]


def middle(i): a = (A[i] + A[i + 1]) / 2; return at((RI + RO) / 2 + (2 if i == 3 else 0), a)


def ground(p, fallen=False):
    """River, wall and road."""
    rnd = random.Random(4); y0 = CY - 34
    L, R, T = -W / 2, W / 2, -H / 2
    p.face([(L, T), (R, T), (R, H / 2), (L, H / 2)], h(37, 1, 34), z=-9)                                                                                       # evening over the far bank
    p.face([(L, y0 - 46), (-96, y0 - 60), (-20, y0 - 44), (70, y0 - 64), (R, y0 - 48), (R, y0 + 4), (L, y0 + 4)], [h(16, 2, 26), h(15, 2, 30), h(16, 2, 24), h(15, 2, 28)], z=-8)
    p.face([(L, y0 - 20), (-60, y0 - 27), (10, y0 - 19), (84, y0 - 28), (R, y0 - 18), (R, y0 + 4), (L, y0 + 4)], [h(12, 4, 28), h(12, 4, 24), h(12, 4, 32), h(12, 4, 26)], z=-7)
    for k in range(7):                                                          # the river, long flat pieces
        y = y0 + k * 5; x = -RI + 2
        while x < RI: n = rnd.uniform(18, 46); p.face([(x, y), (min(x + n, RI), y + rnd.uniform(-1, 1)), (min(x + n + 5, RI + 2), y + 6), (x + 3, y + 6)], rnd.choice(WATER), z=-4); x += n
    if fallen: return
    for sd in (-1, 1): p.face([(sd * W / 2, T), (0, T), (0, CY - RO - 14)] + [at(RO - 4, sd * a) for a in (.35, .7, 1.05, 1.4)] + [(sd * (RO - 4), H / 2), (sd * W / 2, H / 2)], h(7, 1, 30), z=-1)          # mortar
    rows = [-H / 2 + 26, -H / 2 + 50, -H / 2 + 75, -H / 2 + 101, -H / 2 + 128, -H / 2 + 156, H / 2]
    for j, (a, b) in enumerate(zip(rows, rows[1:])):                            # the wall in courses, on both sides of the arch
        for sd in (-1, 1):
            x = W / 2; m = (a + b) / 2; q = (RO - 6) ** 2 - (CY - m) ** 2; stop = math.sqrt(q) if q > 0 else 0
            while x > stop: n = rnd.uniform(26, 46); e = max(x - n, stop - 8); p.block([(sd * x, a), (sd * e, a + rnd.uniform(-1, 1)), (sd * e, b), (sd * x, b)], rnd.choice(WALL), edge=2, up=2, z=0); x = e
    x = -W / 2                                                                  # the road on top: worn slabs, end on
    while x < W / 2 - 4:
        n = min(rnd.uniform(34, 56), W / 2 - x); d = rnd.uniform(0, 4); p.block([(x, -H / 2 + d), (x + n, -H / 2 + d + rnd.uniform(-1, 1)), (x + n, -H / 2 + 26), (x, -H / 2 + 26)], rnd.choice(STONE), edge=3, up=4, z=6); x += n


def make():
    p = Plate(); ground(p)
    for i in range(N): p.face(wedge(i, 0), HOLE2, z=6); p.face(wedge(i, 4), NICHE[-i % 6:] + NICHE[:-i % 6], z=7, tip=-3)          # the hole behind each stone
    p.save('wall.bin')
    for i in range(N):
        rnd = random.Random(i); q = Plate(); P = [(x + rnd.uniform(-1.2, 1.2), y + rnd.uniform(-1.2, 1.2)) for x, y in wedge(i)]; c = STONE[i] if i != 3 else h(8, 1, 96); q.block(P, c, edge=5, up=6, z=8, tip=1.2)
        if i in (0, 5, 6): m = middle(i); q.face([(m[0] - 20, m[1] + 17), (m[0] - 8, m[1] + 9), (m[0] + 6, m[1] + 14), (m[0] + 15, m[1] + 24), (m[0] - 10, m[1] + 25)], MOSS, z=15)
        if i == 3: x, y = middle(3); q.face([(x + 9, y - 27), (x + 12, y - 26), (x + 5, y - 9), (x + 9, y + 1), (x + 3, y - 8)], HOLE, z=16)          # the crack; the one that is his drop
        q.save(f'stone{i}.bin')
    p = Plate(); ground(p, True); rnd = random.Random(8)                         # it has come down
    for sd in (-1, 1):
        for j, b in enumerate((H / 2 - 28, H / 2 - 54, H / 2 - 80)): w = (54, 40, 22)[j]; p.block([(sd * W / 2, b), (sd * (W / 2 - w), b + 3), (sd * (W / 2 - w - 6), b + 28), (sd * W / 2, b + 28)], WALL[j], edge=3, up=3)
    for k, (x, y, r, t) in enumerate(((-92, 62, 27, .3), (96, 66, 28, -.4), (-48, 74, 30, 1.2), (50, 70, 29, .8), (2, 66, 31, .1), (-24, 40, 25, .6), (28, 36, 26, -.5))):
        c, s = math.cos(t), math.sin(t); P = [(x + u * c - v * s, y + u * s + v * c) for u, v in ((-r, -r * .6), (r * .7, -r * .75), (r, r * .5), (-r * .6, r * .7))]; p.block(P, STONE[k], edge=5, up=6, z=2 + 2 * k, tip=1)
    p.save('fallen.bin')


if __name__ == '__main__': make()
