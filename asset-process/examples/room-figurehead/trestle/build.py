"""The work in hand, on two horses: a whole log with the beast still inside it, and the same log with the beast half out."""
import math, sys
sys.path.insert(0, '..')
from palette import *
from parts import swept
from heads import Frame, dragon_head, dragon_neck
from osrskit.scenery import Piece


def horses(p, xs=(-72, 72)):
    p.part('horses')
    for x in xs:
        p.beam((x, 46, -50), (x, 46, 50), 18, 16, OAK, chamfer=2, ends=END)
        for s in (-1, 1):
            for t in (-1, 1): p.beam((x + s * 20, 0, t * 52), (x + s * 5, 44, t * 34), 13, 13, OAKD, level=True)


def log(p, a, b, r0, r1, col=BARK, col2=BARKD, end=PALE, up=86):
    """a log along x from a to b, ten-sided, its ends pale with a darker heart"""
    p.part('log')
    def ring(x, r, k=1.): return [(x, up + r * k * math.sin(math.tau * i / 10 + .3), r * k * math.cos(math.tau * i / 10 + .3)) for i in range(10)]
    mid = (a + b) / 2
    p.solid([ring(a, r0), ring(mid, (r0 + r1) / 2, 1.05), ring(b, r1)], lambda band, i: col if (i + band) % 3 else col2, bottom=end, top=end)
    for x, r, s in ((a, r0, -1), (b, r1, 1)):
        p.solid([ring(x + s, r, .5), ring(x + s * 3, r, .5)], PALE2)


def rough():
    p = Piece(); horses(p)
    log(p, -116, 116, 36, 32)
    p.part('chalk')                                        # the carver's lines: where the head will be
    p.board((-72, 120.5, 0), (4, 2, 38), BONE); p.board((-46, 121, 4), (40, 2, 3), BONE); p.board((-92, 119, 4), (4, 2, 30), BONE)
    p.part('adze')                                         # left standing in the wood
    p.beam((40, 118, 0), (64, 182, -8), 9, 9, OAKL, ends=END)
    p.board((38, 116, 0), (26, 10, 14), IRONL, chamfer=2); p.beam((30, 120, 0), (18, 108, 0), 4, 20, IRON)
    return p.finish()


def carved():
    p = Piece(); horses(p, (4, 84))
    log(p, -18, 118, 36, 32)
    p.part('neck')
    F = Frame(p, (-18, 86, 0), 180)                        # forward runs out of the log's end, toward -x
    dragon_neck(F, [(0, -2, -8), (0, 4, 18), (0, 26, 36), (0, 56, 38), (0, 74, 44)], [33, 29, 23, 18, 17], PALE, PALE2, PALE, crest=PALE2)
    p.part('head')
    dragon_head(Frame(p, (-57, 164, 0), 180, 1.18), PALE, PALE2, PALE2, PALE2, eye=BARKD, mouth=BARK, teeth=BONE, hl=.8, gape=1.7)
    p.part('chalk'); p.board((48, 120.5, 2), (4, 2, 38), BONE); p.board((76, 120, 0), (32, 2, 3), BONE)
    p.part('mallet'); p.turned((84, 119, -2), [(0, 12), (20, 14), (23, 10)], OAK, n=8, axis=(0, 1, 0))
    p.beam((84, 130, -2), (112, 124, 14), 8, 8, OAKL, ends=END)
    return p.finish()


rough().save('rough.bin'); carved().save('carved.bin')
