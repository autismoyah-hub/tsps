"""Three shapes for the dipping machine, 200 to 400 faces, three paints. Run by osrs build _blockout/a (b, c)."""
import math, os, sys
from pathlib import Path
from osrskit.scenery import Piece
from osrskit.colour import hsl as h
OAK, DARK, TALLOW = h(6,3,34), h(6,3,22), h(8,2,76)
def candles(p, y, z, x0, x1, n, l=34, r=5.5):
    for i in range(n):
        x = x0 + (x1 - x0) * i / (n - 1); p.turned((x, y - l, z), [(0, r), (l, r * .5)], TALLOW, n=4)
which = Path.cwd().name; p = Piece(); p.part('all')
if which == 'a':                                     # a mill wheel of candles, its lowest rod in the trough
    for s in (-1, 1):
        x = s * 44; P = [(x, 126 + 74 * math.sin(math.tau * k / 8), 74 * math.cos(math.tau * k / 8)) for k in range(8)]
        for k in range(8): p.beam(P[k], P[(k + 1) % 8], 7, 9, OAK, up=(1, 0, 0))
        for k in range(4): p.beam(P[k], P[k + 4], 5, 6, OAK, up=(1, 0, 0))
        for t in (-1, 1): p.beam((s * 60, 0, t * 58), (s * 56, 132, t * 4), 9, 11, DARK)
    p.beam((-68, 126, 0), (68, 126, 0), 10, 10, DARK)
    for k in range(8): y, z = 126 + 74 * math.sin(math.tau * k / 8), 74 * math.cos(math.tau * k / 8); p.beam((-46, y, z), (46, y, z), 5, 5, DARK); candles(p, y - 2, z, -32, 32, 5)
    p.board((0, 0, 0), (84, 40, 96), DARK, taper=1.1, top=h(8,2,64))
if which == 'b':                                     # a merry-go-round of hanging plates
    p.beam((0, 0, 0), (0, 190, 0), 16, 16, OAK); p.board((0, 0, 0), (70, 10, 70), DARK)
    for k in range(4):
        a = math.tau * k / 4; x, z = 82 * math.sin(a), -82 * math.cos(a); p.beam((0, 168, 0), (x, 168, z), 10, 10, OAK); p.beam((x, 118, z), (x, 196, z), 6, 6, DARK); p.turned((x, 114, z), [(0, 27), (6, 27)], OAK, n=8)
        for j in range(6): b = math.tau * j / 6; p.turned((x + 18 * math.cos(b), 78, z + 18 * math.sin(b)), [(0, 5.5), (36, 3)], TALLOW, n=4)
    p.turned((0, 0, -82), [(0, 30), (52, 36)], DARK, n=8, close=(True, h(8,2,64)))
if which == 'c':                                     # a well sweep: a stone on one end, a rack of candles on the other
    p.beam((0, 0, 30), (0, 140, 30), 16, 18, OAK); p.board((0, 0, 30), (80, 10, 40), DARK); p.beam((0, 112, 116), (0, 176, -92), 12, 12, OAK); p.turned((0, 74, 104), [(0, 14), (30, 18), (40, 10)], h(0,0,40), n=6)
    p.beam((0, 128, -84), (0, 172, -88), 4, 4, DARK); p.board((0, 120, -84), (96, 7, 44), OAK)
    for z in (-98, -70): candles(p, 120, z, -38, 38, 5, 42, 6)
    p.board((0, 0, -84), (108, 46, 60), DARK, taper=1.1, top=h(8,2,64))
m = p.finish(); m.save('model.bin')
