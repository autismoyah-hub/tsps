"""Tallwater Ford: a river's bed without its river. Tiles of the room, (0, 0) its south-west tile. The bed runs from the north-west to the south-east and is cut by the edge at both ends."""
import math
W, H = 26, 20
BED, WATER = 80, 80 + 104                                       # the bed's height, and the water's: where the hog's legs, the hull and the landing's posts are dark
def n1(x, y, s=0): return math.sin(x*1.27 + s)*math.cos(y*1.61 - s*.7)*.5 + math.sin(x*.53 - y*.71 + s*1.9)*.5
def fbm(x, y, s=0): return .6*n1(x, y, s) + .3*n1(x*2.1, y*2.1, s + 3) + .1*n1(x*4.3, y*4.3, s + 7)
def course(x): return 10.6 - .36*(x - 13) + 2.0*math.sin(x*.24 + .3)
def shore(x, y):
    """> 0 on land: tiles from the foot of the bank."""
    d = (y - course(x))/math.hypot(1, .5); half = 4.3 + .7*math.sin(x*.31 + 1); return abs(d) - half + .5*n1(x*.6, y*.6, 2)
def high(x, y):
    d = shore(x, y)
    if d <= 0: return BED + 10*n1(x*.5, y*.5, 5)*min(1, -d/2)                    # the bed is level where they stand
    t = min(1, d/(4.2 if y < course(x) else 2.2)); t = t*t*(3 - 2*t); return BED + 122*t + min(1, d/4)*(26*fbm(x*.17, y*.2, 11) + 18) + (6*max(0, d - 4) if y > course(x) else 0)
def pool(x, y):
    """> 0 outside the last water: it lies in the deepest place, no wider than a boat is long."""
    a, b = x - 20.6, y - 6.4; a, b = a*.94 + b*.34, b*.94 - a*.34; return math.hypot(a/3.1, b/1.35) - 1
