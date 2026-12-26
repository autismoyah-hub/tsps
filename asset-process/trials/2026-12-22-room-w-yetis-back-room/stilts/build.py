"""Two stilts that end in great feet, leant against the back wall: what makes the tracks."""
import sys; sys.path.insert(0, '..')
from parts import *
from osrskit.scenery import Piece
p = Piece()
for s, lean, sp in ((-1, 0, -9), (1, 14, 4)):
    x = s * 31; p.part('pole%d' % s)
    p.beam((x, 20, 0), (x + sp, 232 - lean, 46), 12, 12, WOOD if s < 0 else WOOD2)
    p.beam((x + sp * .28 + (-s) * 2, 80, 12), (x + sp * .28 + (-s) * 17, 82, 12), 10, 8, WOOD3)      # the step
    p.beam((x + sp * .55 - 9, 138, 25), (x + sp * .55 + 9, 138, 25), 9, 17, LACE)                        # the strap that goes round the shin
    p.part('foot%d' % s)                                                                               # sole, instep, ankle
    p.solid([[(x - 22, 0, -42), (x + 22, 0, -42), (x + 19, 0, 16), (x - 19, 0, 16)], [(x - 27, 12, -45), (x + 27, 12, -45), (x + 22, 12, 17), (x - 22, 12, 17)],
             [(x - 16, 31, -20), (x + 16, 31, -20), (x + 17, 31, 13), (x - 17, 31, 13)], [(x - 11, 50, -5), (x + 11, 50, -5), (x + 11, 50, 13), (x - 11, 50, 13)]], [SKIN2, SKIN, SKIN])
    for k, d in enumerate((-17, 0, 17)):
        p.beam((x + d, 10, -40), (x + d * 1.3, 8, -64 + abs(d) * .4), 16, 15, SKIN, taper=.65)
    p.part('shag%d' % s)
    for k in range(5):
        a = math.tau * k / 5; c, d = math.cos(a), math.sin(a)
        tuft(p, (x + c * 11, 52, 4 + d * 9), (x + c * 32, 20, 2 + d * 30), 23, HIDE if k % 2 else HIDE2)
p.finish().save('model.bin')
