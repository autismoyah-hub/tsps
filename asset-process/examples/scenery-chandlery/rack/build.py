"""The drying horse: two trestle ends, three rods between them, candles hung in a curtain, a drip board below. States: full, picked."""
import sys
sys.path.insert(0, '..')
from palette import *; from parts import candle
from osrskit.scenery import Piece
RODS = [(0, 150, 50, 7), (-34, 86, 56, 7), (34, 86, 56, 7)]     # back, up, candle length, how many
def horse(full):
    p = Piece(); p.part('ends')
    for s in (-1, 1):
        for t in (-1, 1): p.beam((s * 106, 0, t * 54), (s * 100, 160, t * 4), 11, 14, OAK2, chamfer=2, taper=.85, ends=END, level=True)
        p.beam((s * 103, 40, -40), (s * 103, 40, 40), 7, 10, OAK2, ends=END)
    p.part('board'); p.board((0, 7, 0), (204, 6, 78), OAKD, chamfer=2, top=OAK2)
    p.part('rods')
    for z, y, l, n in RODS: p.beam((-112, y, z), (112, y, z), 7, 7, OAKL, ends=END)
    p.part('candles')
    for i, (z, y, l, n) in enumerate(RODS):
        for k in range(n):
            if not full and (i, k) not in ((0, 5), (0, 6), (1, 1), (2, 0)): continue
            candle(p, -81 + 162 * k / (n - 1), y - 2, z, l, 8.5)
    p.part('drips')
    for x, z, r in ((-62, -20, 13), (-14, 14, 17), (48, -8, 15), (78, 20, 9)): p.turned((x, 12, z), [(0, r), (3, r * .6)], TALLOW2, n=6)
    return p.finish()
horse(True).save('full.bin'); horse(False).save('picked.bin')
