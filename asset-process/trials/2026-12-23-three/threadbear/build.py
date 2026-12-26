"""Threadbear: a bearskin rug, flat as a plate, with its head on. Hide above, blue felt below and round the edge; nothing in it."""
import sys, math; sys.path.insert(0, '.')
from osrskit.sculpt import Skin
from osrskit.colour import hsl as h
import rig as RIG
A, B, C, D = h(5,3,21), h(5,3,25), h(5,3,17), h(4,3,12)          # hide, worn, spine, dark
F, F2, F3 = h(37,3,30), h(37,3,23), h(37,3,17); M, TO, K, T = h(0,5,21), h(1,4,34), h(0,0,4), h(8,2,76); Y = h(7,7,54); L, L2 = h(6,3,34), h(5,3,29); N = h(0,0,7)
s = Skin(); s.glow('body', 0)
# ---- outline of the hide: half, from the neck round to the tail: (x, z), joint
O = [((30,-100),'neck'),((46,-86),'chest'),((62,-84),'chest'),((108,-108),'FL1'),((142,-122),'FL2'),((166,-122),'FL2'),((172,-104),'FL2'),((152,-88),'FL2'),((122,-66),'FL1'),((92,-38),'chest'),((80,-6),'loin'),((84,36),'mid'),((88,72),'pelvis'),((112,96),'HL1'),((144,122),'HL2'),((168,140),'HL2'),((166,160),'HL2'),((142,166),'HL2'),((108,150),'HL1'),((76,136),'pelvis'),((40,140),'rump'),((14,150),'rump'),((10,170),'rump'),((0,176),'rump')]
# inner line: where the pelt is thick: it follows the outline, nearer the middle
I = [((18,-92),'neck'),((28,-76),'chest'),((52,-66),'chest'),((102,-92),'FL1'),((140,-109),'FL2'),((157,-112),'FL2'),((158,-108),'FL2'),((146,-98),'FL2'),((114,-80),'FL1'),((70,-38),'chest'),((56,-6),'loin'),((60,36),'mid'),((66,74),'pelvis'),((106,108),'HL1'),((140,136),'HL2'),((156,147),'HL2'),((156,152),'HL2'),((141,152),'HL2'),((110,134),'HL1'),((68,116),'pelvis'),((34,122),'rump'),((8,136),'rump'),((5,160),'rump'),((0,164),'rump')]
flip = lambda n, q: n if q > 0 else n.replace('L','R') if n[0] in 'FH' and len(n) == 3 else n
TOP, IN = 11, 15
s.part('hide'); E, G, U, E2 = {}, {}, {}, {}
for q in (1,-1):
    E[q] = [s.v(q*x, 8, z, flip(n,q)) for (x, z), n in O]; G[q] = [s.v(q*x, IN + (2 if k % 3 else 0), z, flip(n,q)) for k, ((x, z), n) in enumerate(I)]; U[q] = [s.v(q*x, 3, z, flip(n,q)) for (x, z), n in I]
    r = lambda k, p: s.v(q*(O[k][0][0]*p), 5, O[k][0][1]+(4 if O[k][0][1] > 0 else -4)*(p > 1), flip(O[k][1],q))
# the spine: a low ridge in links
SP = [s.v(0, u, z, n) for z, u, n in ((-96,24,'neck'),(-72,22,'chest'),(-40,20,'chest'),(-4,19,'loin'),(36,19,'mid'),(76,20,'pelvis'),(112,18,'pelvis'),(136,16,'rump'),(164,13,'rump'))]
SU = [s.v(0, 3, z, n) for z, n in ((-96,'neck'),(-72,'chest'),(-40,'chest'),(-4,'loin'),(36,'mid'),(76,'pelvis'),(112,'pelvis'),(136,'rump'),(164,'rump'))]
rib = [0,1,2,9,10,11,12,19,20,21,22,23]; row = {0:0,1:1,2:1,9:2,10:3,11:4,12:5,19:6,20:7,21:7,22:8,23:8}
def tri(a, b, c, col, up):
    P = [s.P[i] for i in (a,b,c)]; w = (P[1][2]-P[0][2])*(P[2][0]-P[0][0]) - (P[1][0]-P[0][0])*(P[2][2]-P[0][2]); s.tri(a, b, c, col) if (w > 0) == up else s.tri(a, c, b, col)
WD = (12,15,18,14,16,19,15,9,3)
SM = {q: [s.v(q*w, s.P[i][1]-1, s.P[i][2]+(3 if k % 2 else -3), s.L[i]) for k, (i, w) in enumerate(zip(SP, WD))] for q in (1,-1)}
for q in (1,-1):
    for a, b in zip(range(8), range(1,9)): tri(SP[a], SP[b], SM[q][a], C, True); tri(SP[b], SM[q][b], SM[q][a], C, True)
    e, g, u = E[q], G[q], U[q]; n = len(e)
    for k in range(n-1):                                                    # fur edge above, felt below
        c = [B, A, A, B, A][k % 5] if k not in (4,5,14,15,16) else B
        tri(e[k], e[k+1], g[k], c, True); tri(e[k+1], g[k+1], g[k], c, True); tri(e[k], e[k+1], u[k], F2, False); tri(e[k+1], u[k+1], u[k], F2, False)
    for a, b in zip(rib, rib[1:]):                                          # from the ridge out to the inner line
        ra, rb = row[a], row[b]
        if b == a+1 or True:
            for S, W, up, cc in ((SM[q], g, True, (A, A)), (SU, u, False, (F2, F2))):
                if ra != rb: tri(S[ra], S[rb], W[a], cc[0], up); tri(S[rb], W[b], W[a], cc[1], up)
                else: tri(S[ra], W[b], W[a], cc[0], up)
    for path in ((2,3,4,5,6,7,8,9),(12,13,14,15,16,17,18,19)):              # the flaps' own middle
        a, b = 0, len(path)-1
        for W, up, c0 in ((g, True, A), (u, False, F2)):
            lo, hi, sd = 0, len(path)-1, 0
            while hi-lo > 1:
                if sd: tri(W[path[lo]], W[path[hi-1]], W[path[hi]], c0, up); hi -= 1
                else: tri(W[path[lo]], W[path[lo+1]], W[path[hi]], c0, up); lo += 1
                sd ^= 1
    # felt border: a scalloped edge, wider than the hide
    s.part('felt'); 
    rim = [(o, n_) for o, n_ in O if n_ in ('chest','loin','mid','pelvis','rump') or n_[1:] in ('L1',)]
    for a, b in ((9,10),(10,11),(11,12),(18,19),(19,20),(20,21)):          # pinked, as the edge of felt is: two even teeth a side, no torn flaps
        (xa, za), na = O[a]; (xb, zb), nb = O[b]; dx, dz = zb-za, -(xb-xa); l = math.hypot(dx, dz); dx, dz = dx/l, dz/l
        if (dx*((xa+xb)/2-20) + dz*((za+zb)/2-20)) < 0: dx, dz = -dx, -dz
        at = lambda f: ((I[a][0][0]*.7+O[a][0][0]*.3)*(1-f)+(I[b][0][0]*.7+O[b][0][0]*.3)*f, (I[a][0][1]*.7+O[a][0][1]*.3)*(1-f)+(I[b][0][1]*.7+O[b][0][1]*.3)*f); ed = lambda f, w: ((xa+(xb-xa)*f)+dx*w, (za+(zb-za)*f)+dz*w)
        for f in (0,.5):
            lab = flip(na if f == 0 else nb, q); lm = [flip(na,q), lab, flip(nb,q)]; i0, i1 = at(f), at(f+.5); o0, om, o1 = ed(f,7), ed(f+.25,15), ed(f+.5,7); L0, L1 = (flip(na,q), flip(na,q)) if f == 0 else (flip(na,q), flip(nb,q))
            i = [s.v(q*i0[0],7,i0[1],L0), s.v(q*o0[0],5,o0[1],L0), s.v(q*om[0],4,om[1],lab), s.v(q*o1[0],5,o1[1],L1), s.v(q*i1[0],7,i1[1],L1)]
            for up in (True, False):
                jj = i if up else [s.v(*s.P[x], s.L[x], new=True) for x in i]
                for x, y in ((1,2),(2,3),(3,4)):
                    P0, P1, P2_ = (s.P[jj[n]] for n in (0,x,y)); ny = (P1[2]-P0[2])*(P2_[0]-P0[0]) - (P1[0]-P0[0])*(P2_[2]-P0[2]); keep = (ny >= 0) == up          # which way it looks is said here: `finish` turns a flat open piece by chance, and once the whole border was gone
                    s.tri(jj[0], jj[x] if keep else jj[y], jj[y] if keep else jj[x], F if up else F3); s.__dict__.setdefault('_up', set()).add(len(s.F)-1)
    s.part('claw')
    for z0, z1, x0, lab in ((-122,-104,168,'FL2'),(142,164,166,'HL2')):
        for d in (0,1,2):
            z = z0 + (z1-z0)*d/2; c = s.ring((q*(x0-2-(3 if d == 1 else 0)*0), 9, z), 3, 3, 4, axis='x', label=flip(lab,q)); s.fan(c, (q*(x0+17), 3, z + (-7 if z0 < 0 else 7)), T)
    s.part('hide')
# ---- head: the one thing that is stuffed. Broad skull, a short square muzzle, open mouth
s.part('head'); NN = [0]; LE = ((3,2,-3,-2,2,2),(-3,1,3,1,-2,-3))
def cut(z, Q, lab='head', k=1.): NN[0] += 1; return s.cut([(x, u, z+k*d) for (x, u), d in zip(Q, LE[NN[0] % 2])], lab)
s.part('neck'); H0 = cut(-76,[(0,17),(22,15),(42,12),(47,8),(26,4),(0,3)],'neck',0); s.part('head')
H = [cut(-108,[(0,64),(23,61),(47,44),(52,23),(29,12),(0,10)]), cut(-128,[(0,79),(23,77),(49,59),(56,35),(33,20),(0,19)]), cut(-147,[(0,77),(20,75),(39,60),(49,38),(30,25),(0,25)]), cut(-158,[(0,64),(15,62),(26,53),(32,38),(24,28),(0,28)]), cut(-175,[(0,57),(16,56),(26,48),(31,36),(22,29),(0,29)]), cut(-187,[(0,55),(14,54),(22,46),(25,37),(17,31),(0,31)])]
s.between(H0, H[0], [C,A,B,A,F2]); s.between(H[0], H[1], [C,A,B,A,D]); s.between(H[1], H[2], [A,A,B,B,M]); s.between(H[2], H[3], [A,A,L2,L2,M]); s.between(H[3], H[4], [L2,L,L,L,M]); s.between(H[4], H[5], [L,L,L,L,M]); s.fan(H[5], (0,44,-191), L); s.fan(H0[::-1], (0,12,-66), A)
s.part('jaw'); J = [cut(z, Q, 'jaw', .3) for z, Q in ((-116,[(0,20),(22,21),(34,24),(33,14),(16,6),(0,5)]), (-148,[(0,18),(18,19),(29,22),(28,13),(14,6),(0,5)]), (-178,[(0,18),(12,19),(21,22),(20,14),(11,8),(0,8)]))]
for a, b in zip(J, J[1:]): s.between(a, b, [M, M, L2, A, A])
s.fan(J[-1], (0,14,-186), L2); s.fan(J[0][::-1], (0,14,-110), A); s.part('tongue','jaw'); s.limb([((0,20,-130),12,4),((0,23,-160),11,4),((0,21,-180),9,3)], [TO,TO], ridge=(0,1,0), sides=6, stagger=False)
for q, S in ((1,'L'),(-1,'R')):
    s.part('teeth','head')
    for x, z, l in ((19,-182,15),(26,-169,8),(29,-158,8)): s.fan(s.ring((q*x,33,z),3.2,3.2,4), (q*x,33-l,z-1), T)
    s.part('teeth','jaw')
    for x, z, l in ((15,-172,13),(22,-157,7)): s.fan(s.ring((q*x,20,z),3,3,4), (q*(x+1),20+l,z-1), T)
    s.part('eye','head'); s.decal([(q*17,60,-160),(q*22,64,-157),(q*28,62,-153),(q*24,57,-157)], Y, (q*.55,.25,-1), lift=2); s.decal([(q*20,60,-159),(q*22,63,-158),(q*25,62,-156),(q*23,58,-158)], K, (q*.55,.25,-1), lift=4); s.decal([(q*12,62,-161),(q*21,71,-155),(q*34,67,-148),(q*29,62,-153),(q*22,65,-158)], D, (q*.5,.6,-1), lift=3.5)
    s.part('ear','ear'+S); s.limb([((q*42,58,-122),14,8),((q*52,71,-119),16,7),((q*56,82,-117),11,4)], lambda i, k: L2 if k in (0,1) and i < 2 else A, ridge=(q*.2,0,-1), sides=6, stagger=False)
s.part('nose','head'); s.limb([((0,54,-184),11,6),((0,50,-194),14,8),((0,43,-196),7,3)], [N,N], ridge=(0,1,0), sides=6, stagger=False)
R = RIG.rig()
if __name__ == '__main__': R.pins(s); m = s.finish(R.numbers()); m.save('model.bin'); print(len(s.F))
