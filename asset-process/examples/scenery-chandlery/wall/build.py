"""The chandlery's wall: rubble footing, a sill beam, limewashed panel between posts, a wall plate. One tile; corner and window from the same parts."""
import sys
sys.path.insert(0, '..')
from palette import *
from osrskit.scenery import Piece
LIME, STONE, STONE2 = h(6,2,41), h(6,1,36), h(6,1,31)                    # plaster gone brown with tallow smoke: the candles must be the pale thing here
def wall(window=False, brace=1):
    p = Piece(); p.part('footing')
    for z, w, c, u in ((-40, 48, STONE, 34), (8, 48, STONE2, 36), (48, 32, STONE, 33)): p.board((-56, 0, z), (20, u, w), c, chamfer=3)
    p.part('panel'); p.board((-56, 32, 0), (12, 198, 128), LIME)
    p.part('frame'); p.board((-56, 34, 0), (18, 14, 128), OAK2, chamfer=2); p.board((-56, 222, 0), (20, 16, 128), OAK2, chamfer=2, top=OAKD)
    p.board((-56, 48, -58), (17, 174, 12), OAK, chamfer=0)
    if brace and not window: p.beam((-56, 50, -46 * brace), (-56, 222, 40 * brace), 17, 11, OAK, up=(1, 0, 0), roll=90)
    if window:
        for x, a, b, c in ((-49, 104, 176, h(38,3,40)), (-63, 104, 176, h(38,3,40))): p.board((x, a, 4), (3, b - a, 52), c)
        for z in (-24, 32): p.board((-56, 98, z), (20, 84, 8), OAK)
        for y in (96, 176): p.board((-56, y, 4), (22, 9, 72), OAKL if y < 100 else OAK, chamfer=2)
        p.board((-56, 105, 4), (18, 71, 4), OAKD); p.board((-56, 138, 4), (18, 4, 50), OAKD)
    return p.finish()
wall(brace=0).save('wall.bin'); wall().save('brace.bin'); wall(brace=-1).save('brace2.bin'); wall(True).save('window.bin')
