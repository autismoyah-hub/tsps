"""The Gaffer's bulb, blown a size larger with every blow. Softly lit, with the dark outline of the game's round signs; pixels from the middle of a 64 x 64 picture. It stands in a place of its own at the left of the bar's box, and outgrows it."""
import math
from osrskit.drawn import Plate
from osrskit.colour import hsl as h
S = 60                                                                        # the bulb stands in the middle
BLACK = h(0, 0, 5); 
GLASS = [h(10, 0, 42), h(10, 0, 62)]; SHINE = h(30, 1, 112); DARK, DARK2 = h(4, 3, 14), h(3, 4, 22)
FIRE = [h(2, 7, 44), h(4, 7, 56), h(6, 7, 66), h(9, 6, 92)]
R = [0, 9, 12, 15, 18, 21.5, 25.5]


def ember(p):
    """What is left on the pipe when there is no glass: a drop of fire."""
    p.disc(0, 2, 6, BLACK, z=11, n=12); p.dome(0, 2, 5, [FIRE[1], FIRE[2], FIRE[3]], .8, z=12, n=12, rings=3)


def tongue(p, P, col, z): p.block(P, col, edge=2.2 if abs(P[0][0] - P[2][0]) > 6 else 1.2, up=3, z=z, tip=1)


def bulb(k, face=False):
    p = Plate(soft=True); r = R[k]
    if not r: ember(p); return p
    c = 0; w = r * .84; at = lambda x, y, q=1.: (c + x * w * q, y * w * q + w * .8 * (1 - q))
    p.disc(c, 0, r + 1.2, BLACK, z=0, n=18); p.dome(c, 0, r, [GLASS[0], GLASS[1], GLASS[1]], .8, z=1, n=20, rings=8, hole=.76); p.disc(c, 0, r * .8, DARK, z=2, n=16); p.disc(c, w * .25, r * .6, DARK2, z=2.5, n=12)
    for q, col, z in ((1, FIRE[0], 3), (.8, FIRE[1], 5), (.58, FIRE[2], 7)):
        tongue(p, [at(-.05, .8, q), at(-.62, .55, q), at(-.66, .05, q), at(-.5, -.5, q), at(-.26, -.05, q)], col, z); tongue(p, [at(.05, .8, q), at(.62, .5, q), at(.62, 0, q), at(.5, -.34, q), at(.26, -.02, q)], col, z); tongue(p, [at(-.5, .7, q), at(-.34, .1, q), at(.02, -.92, q), at(.32, .06, q), at(.5, .7, q), at(0, .84, q)], col, z + .6)
    p.dome(c, w * .48, w * .3, [FIRE[2], FIRE[3]], .5, z=10, n=10, rings=3)
    if face:                                                                  # somebody shows in it
        p.dome(c, 4, 12, [FIRE[1], FIRE[2], FIRE[2]], .5, z=11, n=12, rings=4); e = h(3, 4, 7)
        for s in (-1, 1): p.face([(c + s * 9, -2), (c + s * 2.6, 2), (c + s * 3.6, 5), (c + s * 8.6, 4)], e, z=19)
        p.face([(c - 7, 8), (c - 3, 9.4), (c + 3, 9.4), (c + 7, 8), (c + 4, 13), (c - 4, 13)], e, z=19)
    p.ring(c, 0, r * .60, r * .74, SHINE, z=20, n=4, a0=-1.25, a1=-.5, alpha=120)
    return p


def burst():
    p = Plate(soft=True); c = 0
    p.face([(c + q * math.sin(math.tau * i / 16), -q * math.cos(math.tau * i / 16)) for i, q in enumerate((19, 9, 15, 8, 11, 7, 14, 8, 18, 9, 15, 8, 21, 8, 14, 9))], BLACK, z=3); p.face([(c + q * math.sin(math.tau * i / 16), -q * math.cos(math.tau * i / 16)) for i, q in enumerate((17, 7, 13, 6, 9, 5, 12, 6, 16, 7, 13, 6, 19, 6, 12, 7))], [FIRE[1], FIRE[2]], z=4, tip=3); p.dome(c, 0, 7, [FIRE[2], FIRE[3]], .6, z=6, n=10, rings=3)
    for a, q, s, col in ((-1.5, 23, 8, 1), (-.9, 25, 7, 0), (-2.2, 24, 8, 1), (-.3, 22, 7, 0), (-2.8, 22, 7, 0), (.4, 25, 6, 1), (2.7, 25, 6, 1)):
        x, y = c + q * math.sin(a), -q * math.cos(a); d = (math.sin(a), -math.cos(a)); f = lambda g: [(x + d[0] * (s + g), y + d[1] * (s + g)), (x - d[1] * (s * .45 + g), y + d[0] * (s * .45 + g)), (x - d[0] * (s * .5 + g), y - d[1] * (s * .5 + g)), (x + d[1] * (s * .35 + g), y - d[0] * (s * .35 + g))]
        p.face(f(1), BLACK, z=7); p.face(f(0), GLASS[col], z=8, tip=2)
    return p


def cold():
    p = Plate(soft=True); r = R[3]; c = 0; p.disc(c, 0, r + 1.2, BLACK, z=0, n=18); p.dome(c, 0, r, [GLASS[0], GLASS[1], GLASS[1]], .8, z=1, n=20, rings=8, hole=.76); p.disc(c, 0, r * .8, h(0, 0, 16), z=2, n=16); p.ring(c, 0, r * .56, r * .72, SHINE, z=9, n=3, a0=-1.25, a1=-.5, alpha=130); return p


def make():
    for k in range(6): bulb(k).save(f'bulb{k}.bin')
    bulb(6, True).save('bulb6.bin'); burst().save('burst.bin'); cold().save('cold.bin')


if __name__ == '__main__': make()
