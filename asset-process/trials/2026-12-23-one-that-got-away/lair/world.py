"""The inn at the end of the pier. Room 31 x 31 tiles, he stands on its middle: his middle is 0,0 of everything drawn. The floor of the inn is 17 x 15 boards, tiles 7..23 by 8..22, a step above the sea."""
ROOM = 31; W, D = 8.5, 7.5; X0, X1, Y0, Y1 = 7, 23, 8, 22; UP = 40; SPAWN = (13, 13); C = 15.5
WET = 5; BOARDS = 4
def inn(x, y): return X0 <= x <= X1 and Y0 <= y <= Y1
def ground(x, y):
    """x, y in tiles from the middle: the height of a corner"""
    return UP if -W <= x <= W and -D <= y <= D else 0
import math
def out_of(x, y):
    """how far a corner (in tiles of the room) lies off the floor of the inn"""
    return math.hypot(max(X0-x, 0, x-X1-1), max(Y0-y, 0, y-Y1-1))
KX, KY = .62, .44          # the way the swell runs: from the south-west
def swell(x, y):
    d = out_of(x, y); k = max(0, min(1, (d-2.2)/3.5)); return k*(30*(1+math.sin(x*KX+y*KY+.8*math.sin(y*.21-x*.13)))+13*(1+math.sin(x*.31-y*.83+1.3)))
