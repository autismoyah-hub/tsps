"""Nan Latch's front door: three planks, two ledges, two strap hinges, a ring to knock with, and the ropes she carries it by. One model on the chest's label (8). The outside of the door looks out behind her."""
import math
from osrskit.sculpt import Skin
from osrskit.colour import hsl as h
P1, P2, P3, E1 = h(37,3,40), h(37,3,36), h(37,3,42), h(37,3,27); W, W2, W3 = h(8,1,58), h(8,1,52), h(8,1,44); IR, IR2 = h(0,0,24), h(0,0,17); RO, RO2 = h(8,2,66), h(8,2,56); BR = h(7,5,48)
s = Skin(); Z0, Z1 = 19, 26                                                 # inside, outside of the planks
def slab(x0, x1, u0, u1, z0, z1, out, side, inn, slope=0, part='door'):
    """a board: u1 at x0, u1+slope at x1"""
    s.part(part); A = [s.v(x, u, z, new=True) for x, u, z in ((x0,u0,z0),(x1,u0,z0),(x1,u1+slope,z0),(x0,u1,z0),(x0,u0,z1),(x1,u0,z1),(x1,u1+slope,z1),(x0,u1,z1))]
    for (a,b,c,d), col in (((0,1,2,3),inn),((5,4,7,6),out),((4,0,3,7),side),((1,5,6,2),side),((3,2,6,7),side),((4,5,1,0),side)): s.quad(A[a],A[b],A[c],A[d],col)
slab(-30,-10, 68,184, Z0,Z1, P1,E1,W, 3); slab(-10,10, 65,188, Z0,Z1, P2,E1,W2, -1); slab(10,30, 68,186, Z0,Z1, P3,E1,W, -4)          # unequal; no higher than her own crown and no wider than her elbows: life size it was found by its size alone
for u, d in ((164,1),(90,-1)): slab(-27,27, u-7,u+7, Z0-4,Z0+1, W2,W3,W3, d)                 # the ledges, on the inside
for u in (165,90): slab(-31,6, u-4,u+4, Z1,Z1+3, IR,IR2,IR2, -1, 'iron')          # strap hinges
s.part('iron'); r = [(20+7*math.sin(math.tau*k/7), 126+7*math.cos(math.tau*k/7), Z1+4) for k in range(7)]; q = [s.ring(p, 1.8, 1.8, 4, axis=(math.cos(math.tau*k/7), -math.sin(math.tau*k/7), 0), across=(0,0,1)) for k, p in enumerate(r)]
for k in range(7): s.between(q[k], q[(k+1) % 7], [BR,BR,IR,IR], both=False)          # the ring: she knocks with it
slab(17,23, 131,137, Z1,Z1+4, BR,IR2,IR2, 0, 'iron')
s.part('rope')
for q in (1,-1):                                                                       # over the shoulder, down the breast, back under the arm
    pts = [(q*17,172,Z0-3),(q*15,168,7),(q*12,161,-3),(q*12,151,-14),(q*13,138,-13),(q*18,128,-6),(q*21,126,8),(q*18,112,Z0-3)]
    s.limb([(p,4.6,2.6) for p in pts], lambda i, k: RO if i % 2 else RO2, ridge=(q*.2,0,-1), sides=4, stagger=False)
s.limb([((x,u,z),4.4,2.4) for x,u,z in ((-14,146,-15),(0,144,-17),(14,146,-15))], [RO,RO2], ridge=(0,0,-1), sides=4, stagger=False)          # tied across the breast: what holds it must be seen from the front
for u in (152,108): slab(-32,32, u-3,u+3, Z1,Z1+3, RO,RO2,RO2, 0, 'rope')                 # and round the door: seen from behind
if __name__ == '__main__': m = s.finish({n: 8 for n in ('door','iron','rope')}); m.save('door.bin'); print(len(s.F))
