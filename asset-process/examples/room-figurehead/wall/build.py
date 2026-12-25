"""The shed's wall: a stone footing, weathered harbour boards lapped like a hull, tarred posts and a plate. One tile;
corner, porthole, knee and rope coil from the same parts."""
import math, sys
sys.path.insert(0, '..')
from palette import *
from parts import swept, arc
from osrskit.scenery import Piece
from osrskit.colour import hsl as h
BOARD, BOARD2, BOARD3 = h(29, 1, 29), h(30, 1, 27), h(28, 1, 31)
STONE, STONE2 = h(8, 1, 32), h(8, 1, 27)
GLASS, GLASS2 = h(34, 3, 52), h(36, 3, 42)
SEAM = h(30, 1, 16)


def strake(p, lo, hi, col, z0=-64, z1=64):
    """a lapped board: its foot stands proud of the head of the one below"""
    ring = lambda z: [(-64, lo, z), (-46.5, lo, z), (-51, hi, z), (-64, hi, z)]
    p.solid([ring(z0), ring(z1)], col)


def wall(kind=None):
    p = Piece(); p.part('footing')
    for z, w, c, u in ((-42, 44, STONE, 28), (2, 44, STONE2, 30), (44, 40, STONE, 27)):
        p.board((-55.5, 0, z), (19, u, w), c, chamfer=3)
    p.part('boards')
    p.coursed(28, 208, 7, 1, [h(29, 1, 23), BOARD2, BOARD, BOARD3], h(30, 1, 13), mix=.35, seed={None: 1, 'knee': 2, 'porthole': 3, 'coil': 4}[kind], thick=14)
    p.part('plate', flat=False); p.board((-55, 209, 0), (18, 17, 128), OAKD, chamfer=2, top=TAR2); p.board((-55, 226, 0), (20, 12, 128), OAK, chamfer=2, top=OAKL)
    p.part('post'); p.board((-54, 26, -58), (19, 184, 12), TAR2, chamfer=3)
    if kind == 'knee':
        p.part('knee')
        swept(p, [(-42, 24, 2), (-43, 90, 0), (-44, 150, 8), (-45, 188, 26), (-45, 208, 52)], [(5, 8), (4, 7), (4, 7), (4, 8), (3, 9)], OAKD, side=(1, 0, 0))
    if kind == 'porthole':
        p.part('porthole')
        ring = lambda x, r: [(x, 132 + r * math.sin(math.tau * k / 8 + math.pi / 8), 4 + r * math.cos(math.tau * k / 8 + math.pi / 8)) for k in range(8)]
        p.solid([ring(-67, 34), ring(-44, 34), ring(-42, 30), ring(-42, 23), ring(-46, 23)], [GOLDD, GOLDD, GOLD2, OAKD], top=False, bottom=False)
        p.solid([ring(-66, 23), ring(-45.5, 23)], [GLASS], bottom=GLASS2, top=GLASS)
        p.board((-44.5, 130, 4), (2, 4, 46), OAKD); p.board((-44.5, 109, 4), (2, 46, 4), OAKD)
    if kind == 'coil':
        p.part('coil'); p.beam((-50, 160, 6), (-36, 164, 6), 8, 8, OAKL, ends=END)
        for x, r, c in ((-45, 25, ROPE), (-43, 21, ROPE2)):
            path = [(x, 140 + r * 1.15 * math.cos(math.tau * k / 9), 6 + r * math.sin(math.tau * k / 9)) for k in range(10)]
            p.rope(path, 4.5, c)
        p.rope([(-43, 162, 6), (-43, 118, 6)], 5, ROPE2); p.rope([(-44, 120, 22), (-44, 74, 28)], 4, ROPE)
    return p.finish(quiet=True)


wall().save('wall.bin'); wall('knee').save('knee.bin'); wall('porthole').save('porthole.bin'); wall('coil').save('coil.bin')
