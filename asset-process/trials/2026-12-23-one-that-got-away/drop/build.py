"""The Empty Trophy Board: what hung over the hearth of the Last Cast, with a brass plate on which nothing stands and two pegs that hold nothing; two straps nailed to its back. One object, one joke.
Drawn flat (u along it, v across, w out of the face), then hung on the arm as the Dragonfire shield hangs."""
import math, random, numpy as np
from osrskit.sculpt import Skin
from osrskit.colour import hsl as h
REF = 11283; OAK, OAK2, OAKL, BRASS, BRASS2, IRON, LEA = h(5,4,30), h(5,4,20), h(6,4,40), h(7,6,58), h(7,6,42), h(0,0,30), h(5,3,18)
A = math.radians(24); L, X, O = np.array((0,math.sin(A),-math.cos(A))), np.array((0,math.cos(A),math.sin(A))), np.array((1.,0,0)); C0 = np.array((34.,105.,-1.)); s = Skin(); P = lambda u, v, w: tuple(C0+L*u+X*v+O*w)
OUT = [(-54,0),(-48,15),(-35,22),(-12,20),(12,20),(35,22),(48,15),(54,0),(48,-15),(35,-22),(12,-20),(-12,-20),(-35,-22),(-48,-15)]; n = len(OUT)
s.part('board', 161, priority=10); ring = lambda k, w: [s.v(*P(u*k,v*k,w)) for u, v in OUT]
K = [ring(.96,-3), ring(1.,-1), ring(1.,5), ring(.95,8), ring(.86,8), ring(.82,5.5)]; s.cap(K[0], OAK2); s.cap(K[-1], h(4,4,17))
for i, (a, b) in enumerate(zip(K, K[1:])): s.between(a, b, [OAK2,OAK2,OAKL,OAKL,OAK2][i], both=False)
s.part('plate', 161, priority=11)
def slab(u, v, w, du, dv, dw, c, c2):
    a = [s.v(*P(u+x*du,v+y*dv,w)) for x, y in ((-1,-1),(1,-1),(1,1),(-1,1))]; b = [s.v(*P(u+x*(du-1),v+y*(dv-1),w+dw)) for x, y in ((-1,-1),(1,-1),(1,1),(-1,1))]; s.between(a, b, c2, both=False); s.cap(b, c)
slab(0,-11,5.5,20,5,2.2,BRASS,BRASS2); [slab(q*17,-11,7.6,1.3,1.3,1.2,IRON,IRON) for q in (-1,1)]
s.part('peg', 161, priority=11)
for q in (-1,1): s.bar([P(q*20,5,5),P(q*20,3.5,11),P(q*20,6.5,13)], 1.7, IRON, n=5)
s.part('strap', 161, priority=10)
for u in (-15,15):
    a = s.pts([P(u-4,-13,-3.5),P(u-4,0,-9),P(u-4,13,-3.5)]); b = s.pts([P(u+4,-13,-3.5),P(u+4,0,-9),P(u+4,13,-3.5)]); [(s.quad(a[k],a[k+1],b[k+1],b[k],LEA), s.quad(b[k],b[k+1],a[k+1],a[k],LEA)) for k in (0,1)]
from osrskit.gear import lay
m = s.finish(); [m.save(f'shield-{x}.bin') for x in 'mf']; lay(m, REF).save('shield-i.bin'); print(len(s.F), 'faces')
