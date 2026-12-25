"""Longbeard: a very old dwarf of whom a nose, two boots and the beard are left. The beard is the body: nine locks from crown to floor; its two long moustache ends, bound in gold, are what he has for arms."""
import sys, math, numpy as np; sys.path.insert(0, '.')
from osrskit.sculpt import Skin
from osrskit.colour import hsl as h
import rig as RIG
sin, cos, rad = math.sin, math.cos, math.radians
W1, W2, W3, W4, W5 = h(8,0,68), h(8,0,62), h(8,0,54), h(8,0,45), h(7,1,24)          # an old man's white, down to the shade between the locks
NO, NO2, NO3 = h(2,4,46), h(1,4,38), h(1,4,28); BO, BO2, SO, IR, IR2 = h(5,4,24), h(5,4,18), h(5,2,9), h(6,0,41), h(6,0,31); G, G2 = h(7,6,56), h(6,6,38); TR = h(25,2,18); CU = h(6,3,38); SL = h(6,3,33)
H5 = h(8,0,44); H1, H2, H3, H4 = h(8,0,47), h(8,0,41), h(8,0,35), h(8,0,26)          # the hair of his head is still iron grey; beard, moustache and brows are white
s = Skin(); s.glow('body', 0)
# locks: (centre, half width) in degrees from straight ahead, unequal; between two of them a furrow
LK = [(0,21),(40,17),(78,20),(119,19),(158,18),(199,21),(241,19),(281,18),(320,20)]; EDGE = [LK[k][0]+LK[k][1] for k in range(9)]
def ring(u, w, f, b, d, lab, tw=0, lean=0):
    out = []
    for k, (c, hw) in enumerate(LK):
        for a, kk in ((c + tw*(1 if k % 2 else -.6), 1 + d*(.35 if k % 3 else .6)), (EDGE[k] + tw*.4, 1 - d)):
            t = rad(a); x, z = w*sin(t)*kk, -(f if cos(t) > 0 else b)*cos(t)*kk; out.append(s.v(x, u + (5 if k % 2 else -4)*(kk > 1) + 3*(k % 3 == 1), z + lean, lab))
    return out
s.part('beard')
R_ = [ring(296,23,22,24,.04,'head'), ring(277,43,46,46,.05,'head',2), ring(246,51,62,58,.06,'head',4), ring(208,86,66,72,.10,'b1',6), ring(166,95,74,80,.12,'b2',2), ring(120,92,84,80,.14,'b3',-3), ring(76,100,91,86,.17,'b4',2), ring(36,111,98,93,.19,'b5',7)]          # a head, shoulders, a belly: a heap with nobody in it was a dome
base = [(W1,W2),(W2,W3),(W1,W2),(W2,W3),(W1,W3),(W2,W3),(W1,W2),(W2,W3),(W1,W2)]          # one tone a side of a lock, from top to bottom: changed on the way it is a chequer
def tone(k, i): return h(8,0,((47,46,44,42,39,36,33) if 3 <= k <= 14 else (62,61,60,58,56,53,49))[i])          # tones go DOWN the hair, not across it: a tone a strip is a curtain; a real coat is one calm sheet, ragged at its edge
for i, (A, B) in enumerate(zip(R_, R_[1:])): s.between(A, B, lambda k: tone(k, i), both=False)
s.fan(R_[0], (2,304,2), [H1,H2])
H = R_[-1]; TIP = [(26,104,1.0),(14,100,1.05),(3,116,1.1),(21,104,1.12),(2,112,1.05),(17,96,1.1),(3,114,1.08),(24,106,1.12),(8,103,1.05)]
for k in range(9):                                                              # every lock ends in its own point
    c = LK[k][0] + (6 if k % 2 else -5); u, r, _ = TIP[k]; a, m, b = H[2*k-1], H[2*k], H[2*k+1]; t = rad(c); p = s.v(r*1.02*sin(t), u, -(r*.96 if cos(t) > 0 else r*.92)*cos(t), 'b5')
    bb = (h(8,0,30),)*2 if 2 <= k <= 7 else (h(8,0,46),)*2; s.tri(a, m, p, bb[k % 2]); s.tri(m, b, p, bb[k % 2]); q = [s.v(*[v*.97 if i != 1 else v+1 for i, v in enumerate(s.P[j])], 'b5', new=True) for j in (a, b, p)]; s.tri(q[1], q[0], q[2], W5)
s.part('inside'); rim = [s.v(*[v*.96 if i != 1 else v+2 for i, v in enumerate(s.P[j])], 'b5', new=True) for j in H]; mid = s.v(0,96,0,'b4',new=True)          # closes him from below; which way it looks is said here: turned by chance it looked up, and on his back one saw through him
for i in range(len(rim)):
    a, b = rim[i-1], rim[i]; P0, P1, P2 = (s.P[j] for j in (a,b,mid)); w = (P1[2]-P0[2])*(P2[0]-P0[0]) - (P1[0]-P0[0])*(P2[2]-P0[2]); s.tri(a, b, mid, W5) if w < 0 else s.tri(a, mid, b, W5); s.__dict__.setdefault('_up', set()).add(len(s.F)-1)
# ---- the hair of the head: a shorter fall over it, sides and back, that ends in the middle of him
s.part('mane'); AN = [58,69,97,106,121,139,167,178,188,213,238,246,259,288,302]; MR = []
for u, w, dp, lab, dd in ((291,33,32,'head',.02),(271,51,53,'head',.02),(241,60,64,'head',.03),(209,93,80,'b1',.055),(168,101,90,'b2',.08)):
    MR.append([s.v(w*sin(rad(a))*(1+dd*(.6 if k % 2 else -1)), u + (4 if k % 2 else -3) + (k*7 % 5) - 2, -dp*cos(rad(a))*(1+dd*(.6 if k % 2 else -1)), lab) for k, a in enumerate(AN)])
MI = [[s.v(*(s.P[i][0]*.96, s.P[i][1]-1, s.P[i][2]*.96), s.L[i], new=True) for i in r] for r in MR[2:]]
for A, B, c in zip(MR, MR[1:], (h(8,0,48),h(8,0,47),h(8,0,45),h(8,0,43))):
    for k in range(14): s.quad(A[k], B[k], B[k+1], A[k+1], c)
for A, B in zip(MI, MI[1:]):
    for k in range(14): s.quad(A[k+1], B[k+1], B[k], A[k], H4)
for j, k in enumerate(range(0,14,2)):
    a = AN[k+1] + (5 if j % 2 else -4); u = (148,104,158,88,140,96,152)[j]; q = 1.13; T = [s.v(100*q*sin(rad(a))*f, u, -93*q*cos(rad(a))*f, 'b3', new=f < 1) for f in (1,.97)]
    s.tri(MR[-1][k], T[0], MR[-1][k+1], h(8,0,40)); s.tri(MR[-1][k+1], T[0], MR[-1][k+2], h(8,0,40)); s.tri(MI[-1][k+1], T[1], MI[-1][k], H4); s.tri(MI[-1][k+2], T[1], MI[-1][k+1], H4)
# two broad locks that lie over it at the back; five narrow ones were slivers
for a0, a1, u0, u1, w, c, e in ((150,139,262,92,30,H5,H5),(221,211,252,70,32,H5,H5)):
    pt = lambda a, u, r: (r*sin(rad(a)), u, -r*.95*cos(rad(a))); m = .5; s.part('mane'); L = []
    for f, wd, lift in ((0,.45,1),(.35,1,8),(.7,.8,13)):
        a = a0+(a1-a0)*f; u = u0+(u1-u0)*f; r = float(np.interp(-u, [-291,-272,-240,-204,-168,-120,-76], [34,54,64,90,99,101,109])) + lift; lab = 'head' if u > 225 else 'b1' if u > 186 else 'b2' if u > 140 else 'b3'; da = math.degrees(w*wd/r); L.append([s.v(*pt(a-da,u,r-9), lab), s.v(*pt(a,u+3,r+3), lab), s.v(*pt(a+da,u,r-9), lab)])
    r = float(np.interp(-u1, [-291,-168,-120,-76], [34,101,108,112])) + 16; tp = s.v(*pt(a1,u1,r), 'b2' if u1 > 140 else 'b3' if u1 > 100 else 'b4')
    for A, B in zip(L, L[1:]): s.quad(A[0], B[0], B[1], A[1], e); s.quad(A[1], B[1], B[2], A[2], c)
    s.tri(L[-1][0], tp, L[-1][1], h(8,0,41)); s.tri(L[-1][1], tp, L[-1][2], h(8,0,41))
# ---- the beard proper, a second fall from under the nose down the front
s.part('front')
F = []
for u, w, z, d, lab in ((214,20,-82,9,'b1'),(196,38,-84,15,'b1'),(160,46,-93,17,'b2'),(118,48,-103,18,'b3'),(76,42,-111,17,'b4'),(40,29,-117,13,'b5')): F.append([s.v(x*w, u+y, z+zz*d, lab) for x, y, zz in ((-1,3,1),(-.62,0,-.35),(-.3,-3,.05),(.04,2,-.8),(.4,-2,-.1),(.7,1,-.45),(1,4,1))])
for i, (A, B) in enumerate(zip(F, F[1:])):
    for k in range(6): s.quad(A[k+1], A[k], B[k], B[k+1], h(8,0,(68,66,64,61,57)[i]))
for (a, b, c), p, col in (((0,1,2),(-20,12,-116),(h(8,0,53),)*2),((2,3,4),(3,3,-124),(h(8,0,53),)*2),((4,5,6),(22,16,-114),(h(8,0,53),)*2)): p = s.v(*p, 'b5'); s.tri(F[-1][b], F[-1][a], p, col[0]); s.tri(F[-1][c], F[-1][b], p, col[1])
# ---- nose: a potato
s.part('nose'); RN = [s.ring(c, rx, ry, 8, axis=ax, across=(1,0,0), turn=90) for c, rx, ry, ax in (((0,244,-66),10,9,(0,-1,-.6)),((0,235,-84),15,13,(0,-1,-.7)),((1,224,-99),25,19,(0,-1,-.6)),((1,209,-107),29,23,(0,-1,-.2)),((0,196,-105),21,18,(0,-1,.2)),((0,190,-101),10,10,(0,-1,.3)))]
for a, b, c in zip(RN, RN[1:], (NO2,NO,NO,NO,NO2)): s.between(a, b, c, both=False)
s.cap(RN[-1], NO3)
for q in (1,-1): r = [s.ring((q*17,217,-92),7,8,6,axis=(q*.3,-1,-.3),across=(1,0,0)), s.ring((q*26,208,-96),11,12,6,axis=(q*.2,-1,-.1),across=(1,0,0)), s.ring((q*22,197,-96),7,8,6,axis=(0,-1,0),across=(1,0,0))]; s.between(r[0], r[1], NO, both=False); s.between(r[1], r[2], NO2, both=False); s.cap(r[2], NO3)
for q, N in ((1,'L'),(-1,'R')):
    s.part('hollow','head'); s.decal([(q*4,246,-70),(q*22,251,-66),(q*48,246,-56),(q*47,226,-60),(q*20,220,-74),(q*4,226,-76)], h(4,3,38), (q*.4,0,-1), lift=5); s.decal([(q*17,243,-72),(q*34,241,-67),(q*32,237,-68),(q*19,238,-73)], h(0,0,5), (q*.4,0,-1), lift=7)
    s.part('brow','brow'+N); s.limb([((q*1,243,-80),7,9),((q*28,259,-84),11,12),((q*54,256,-76),11,11),((q*76,240,-62),7,7),((q*86,220,-54),1.5,1.5)], [W1,W1,W2,W3], ridge=(0,1,-.3), sides=6, stagger=False); s.blade((q*34,254,-88),(q*44,234,-88),6,(0,0,-1),W2,W3,thick=2); s.blade((q*52,252,-82),(q*66,226,-74),6,(0,0,-1),W2,W3,thick=2)
    # ---- moustache: the arm
    A, B, C = 'arm'+N, 'fore'+N, 'hand'+N; s.part('tache',A)
    s.limb([((q*4,195,-86),9,11),((q*24,199,-103),20,18),((q*43,187,-103),21,18),((q*56,166,-97),16,14)], lambda i, k: [W1,W1,W2,W3,W3,W2,W1][k % 7], ridge=(q*.5,1,-.6), sides=7, labels=['b1',A,A,B], stagger=True)          # from under the nose and down over the beard: hung at his sides they were arms without hands
    PL = [(57,170,-96,15),(62,153,-94,16.5),(60,137,-92,14),(66,121,-93,15.5),(65,105,-94,13),(71,90,-96,14),(70,76,-98,12),(73,64,-100,9.5)]          # plaited: one skin, the strands told by paint and a small swing left and right; knots one over the other were a string of beads
    s.limb([((q*x,u,z),w,w*.8) for x,u,z,w in PL], lambda i, k: W1 if (k + 2*i) % 6 < 3 else W3 if (k + 2*i) % 6 == 5 else W2, ridge=(q*.5,.4,-.8), sides=6, labels=[B,B,B,B,B,B,C,C], stagger=True)
    s.part('clasp',C); s.bar([(q*73,69,-100),(q*73,61,-100),(q*74,50,-101),(q*74,43,-101)], 12, [G,G2,G], n=7)
    s.part('tuft',C); s.limb([((q*74,48,-101),9,9),((q*77,34,-105),15,13),((q*76,20,-108),12,11),((q*73,1,-113),2,2)], lambda i, k: [W1,W2,W3,W3,W2,W1][k % 6], ridge=(q,0,-.3), sides=6, stagger=True)          # one brush: with two points more beside it, it was a hand
    # ---- boots, too big for anybody
    s.part('leg','knee'+N); s.limb([((q*42,96,4),17,18),((q*44,56,-4),15,16),((q*46,34,2),14,15)], [TR,TR], ridge=(0,0,-1), sides=6, labels=['hip'+N,'knee'+N,'foot'+N], stagger=False)
    s.part('boot','foot'+N); s.limb([((q*46,60,2),23,24),((q*46,57,2),29,30),((q*46,45,2),30,31),((q*46,42,2),22,24),((q*46,28,2),20,22)], [CU,CU,BO2,BO], ridge=(0,0,-1), sides=8, stagger=False)
    P = [[(q*(46+q*0+x*k), u, z) for x, u in Q] for k, z, Q in ((1,24,[(-15,0),(-18,8),(-11,34),(0,38),(11,34),(18,8),(15,0)]),(1,-14,[(-20,0),(-24,8),(-15,44),(0,50),(15,44),(24,8),(20,0)]),(1,-58,[(-23,0),(-27,9),(-17,32),(0,37),(17,32),(27,9),(23,0)]),(1,-96,[(-28,0),(-30,20),(-20,37),(0,43),(20,37),(30,20),(28,0)]),(1,-126,[(-22,6),(-24,20),(-16,35),(0,41),(16,35),(24,20),(22,6)]))]
    P = [[(x + q*(-z)*.1*(z < 0), u, z) for x, u, z in r] for r in P]; V = [s.pts(r) for r in P]
    for i, (a, b) in enumerate(zip(V, V[1:])): s.between(a, b, lambda k: SO if k == 6 else SL if k in (0,5) and i < 3 else ([BO,BO,BO2] if i < 3 else [IR,IR,IR2])[min(k, 5-k) % 3], both=False)
    s.fan(V[0], (q*46,14,34), BO2); s.fan(V[-1], (q*(46+14),24,-143), IR)
    s.part('strap','foot'+N); s.limb([((q*(46-22),14,-40),4,6),((q*(46-16),38,-36),4,6),((q*50,45,-35),4,6),((q*(46+20),38,-36),4,6),((q*(46+29),14,-40),4,6)], [BO2]*4, ridge=(0,0,-1), sides=4, stagger=False); s.decal([(q*50-8,38,-48),(q*50+8,38,-48),(q*50+8,49,-38),(q*50-8,49,-38)], G, (0,.7,-1), lift=3)
R = RIG.rig()
if __name__ == '__main__': R.pins(s); m = s.finish(R.numbers()); m.save('model.bin'); print(len(s.F))
