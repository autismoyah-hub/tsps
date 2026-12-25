"""The Swab's mop: a pole, an iron collar, nine wet cords. Drawn along the shaft of the still hand; pole and collar go with the right fist (50), the cords with a joint of their own (161), so that they come late."""
import math, numpy as np
from osrskit.sculpt import Skin
from osrskit.colour import hsl as h
PO, PO2 = h(6,3,40), h(6,3,33); IR = h(0,0,22); C1, C2, C3 = h(8,1,76), h(8,1,68), h(8,1,55); DK = h(8,1,36)
AX = np.array((0., .1, -.995)); UP = np.array((0., .995, .1)); X = np.array((1., 0, 0)); FIST = np.array((-30.83, 96.33, .67))          # where the right fist closes in the still model
HEAD, BUTT = 104, -44                                                     # from the fist along the shaft: where the cords begin, where the pole ends
def make(fist=FIST, out='mop.bin'):
    at = lambda l, a=0, r=0: tuple(np.asarray(fist, float) + AX*l + (X*math.cos(a) + UP*math.sin(a))*r); s = Skin()
    s.part('pole'); s.bar([at(BUTT), at(20), at(HEAD)], 2.6, [PO,PO2], n=5, w2=2.3)
    s.part('iron'); s.bar([at(HEAD-9), at(HEAD-3), at(HEAD+3)], 4.6, [IR,IR], n=6, w2=6.5)
    s.part('cords')
    for k in range(11):          # long, limp, unequal; wet, so darker to the ends
        a = math.tau*(k+.3*(k % 2))/11; l = (50,43,54,46,52,41,55,45,49,47,53)[k]; r = (13,17,11,16,14,18,12,15,17,13,16)[k]; s.limb([(at(HEAD-1,a,4),3.6,3),(at(HEAD+l*.45,a+.15,r*.85),4.6,3.6),(at(HEAD+l,a+.35,r),1.6,1.6)], [(C1,C2,C1,C2,C2)[k % 5], C3 if k % 3 else C2], ridge=tuple(X*math.cos(a)+UP*math.sin(a)), sides=4, stagger=False)
    s.limb([(at(HEAD),5,5),(at(HEAD+22),10,10),(at(HEAD+44),2,2)], [C3,DK], ridge=(1,0,0), sides=5, stagger=False)
    m = s.finish({'pole': 50, 'iron': 50, 'cords': 161}); m.save(out); return s
if __name__ == '__main__': print(len(make().F))
