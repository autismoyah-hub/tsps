"""Grey crane: one tile, one grey, black where the long feathers end. It is nearly all leg and neck: nothing else can hide what a leg is."""
import sys; sys.path.insert(0, '.')
from osrskit.sculpt import Skin
from osrskit.colour import hsl as h
import rig as RIG
A, B, C = h(24,0,50), h(24,0,41), h(24,0,60); BK, BK2 = h(24,0,11), h(24,0,17); L, L2, H_, K = h(10,1,24), h(10,1,17), h(8,2,46), h(0,0,3)          # grey, its shade, its light; flight feathers; legs, toes, bill, eye
s = Skin(); s.glow('body', 0)
cut = lambda z, P, lab: s.cut([(x, u, z) for x, u in P], lab)
s.part('body')
T = [cut(-31,[(0,130),(8,126),(12,116),(6,107),(0,105)],'body'), cut(-15,[(0,137),(13,131),(19,115),(9,97),(0,92)],'body'), cut(8,[(0,136),(15,131),(21,113),(11,91),(0,86)],'body'), cut(30,[(0,128),(12,124),(16,111),(8,96),(0,93)],'body'), cut(47,[(0,119),(8,116),(10,109),(5,102),(0,101)],'body')]
s.between(T[0], T[1], [A,A,A,B]); s.between(T[1], T[2], [A,A,A,B], skip=(3,)); s.between(T[2], T[3], [A,A,A,B], skip=(3,)); s.between(T[3], T[4], [A,A,B,B]); s.part('tail','tail'); s.fan(T[4], (0,104,72), BK)
# neck: an S of few long pieces, the throat paler
s.part('neck'); s.limb([((0,120,-36),6.5,8.5),((0,137,-46),4.6,5.4),((0,158,-43),3.8,4.4),((0,176,-37),3.8,4.2),((0,189,-41),4.4,5)], lambda i, k: C if k == 0 else A, ridge=(0,0,-1), sides=4, stagger=False, labels=['n1','n1','n2','n3','n3'], start=T[0][::-1])
WH, CK, BR, GA, BD, RED = h(24,0,84), h(24,0,68), h(24,0,34), h(3,3,26), h(8,2,30), h(2,4,28)          # brow and cheek, throat, crown's edge, gape, ridge of the bill, the bare skin before the eye
s.part('head','head'); Hd = [cut(-37,[(0,197),(4,195.5),(5.4,191),(4,186),(0,183)],'head'), cut(-43,[(0,200),(5,198),(6.4,193.4),(5.4,188),(0,184.5)],'head'), cut(-49,[(0,199),(5.4,197),(5.6,192.6),(5,187.6),(0,185)],'head'), cut(-55,[(0,195),(3.6,193.4),(4.2,190.6),(3.4,187.4),(0,186)],'head')]
s.fan(Hd[0][::-1], (0,190,-33), A); s.between(Hd[0], Hd[1], [BK,BR,WH,CK]); s.between(Hd[1], Hd[2], [BK,BK2,WH,CK], skip=(1,)); s.between(Hd[2], Hd[3], [BK,RED,WH,CK])
s.part('bill','bill'); U_ = s.cut([(0,193.6,-57),(2.6,192,-57),(3,190,-57),(0,189.6,-57)],'bill'); U2 = s.cut([(0,190.4,-72),(1.5,189.4,-72),(1.6,188,-72),(0,187.8,-72)],'bill'); s.between(U_, U2, [BD,H_,GA]); s.fan(U2, (0,184.6,-90), BD); W_ = s.cut([(0,189.4,-56),(2.6,189.4,-56),(2.2,187.4,-56),(0,186.8,-56)],'bill'); s.between(W_, s.cut([(0,187.6,-72),(1.4,187.6,-72),(1.2,186.2,-72),(0,186,-72)],'bill'), [GA,H_,BD]); s.fan(s.cut([(0,187.6,-72),(1.4,187.6,-72),(1.2,186.2,-72),(0,186,-72)],'bill'), (0,184,-87), H_)
for q, N in ((1,'L'),(-1,'R')):
    s.part('eye','head'); o = s.opening(q, [Hd[1], Hd[2]], 1); e = s.pts([(q*5,197,-44.5),(q*4.7,196.4,-47.6),(q*5.2,193.8,-47.8),(q*5.7,194,-44.5)], 'head'); s.bridge(o, e, h(8,5,38)); s.quad(*e, K)
    # folded wing in three layers: shoulder, coverts with a scalloped edge, and the long feathers one over the other
    s.part('wing','w'+N); X_ = lambda x, u, z, l='w': s.v(q*x, u, z, l+N, new=True); I = {}; inn = lambda i: I.setdefault(i, s.v(s.P[i][0]-q*1.2, s.P[i][1], s.P[i][2], s.L[i], new=True))
    def tri(a, b, c, col): s.tri(*((a, c, b) if q > 0 else (a, b, c)), col); a, b, c = map(inn, (a, b, c)); s.tri(*((a, b, c) if q > 0 else (a, c, b)), B)          # the inside in the body's own shade: a dark one drew a line round the wing
    a = [X_(7,134,-20), X_(14.5,122,-24), X_(13,106,-12)]; b = [X_(11.5,137.5,-5), X_(23,121,-6), X_(18.5,102,-1)]; c = [X_(11.5,133.5,15), X_(20.5,120,14), X_(20,106,13)]; d_ = [X_(21,98,4), X_(19.5,97,15)]
    for (p, r), k in (((a, b), 0), ((b, c), 1)):
        for m in (0, 1): col = ((C, A), (A, B))[k][m]; tri(p[m], p[m+1], r[m+1], col); tri(p[m], r[m+1], r[m], C if (k, m) == (1, 0) else col)
    tri(a[2], d_[0], b[2], B); tri(b[2], d_[0], c[2], B); tri(d_[0], d_[1], c[2], B)
    s.part('feathers','t'+N)
    for (x, u, z), (x2, u2, z2), w, col, ed in (((17,126,14),(6,109,62),8,A,BR), ((19,118,12),(8,103,66),8,B,BK2), ((19,110,10),(9,97,68),7.5,BK2,BK), ((18,103,8),(10,92,58),7,BK2,BK)): s.blade((q*x,u,z), (q*x2,u2,z2), w, (q,.25,.1), col, edge=ed, thick=1.5, belly=.5)
    s.part('leg',f'{N}0'); s.leg('bird', (q*RIG.X,98,6), (q*RIG.X,0,0), start=s.opening(q, [T[1],T[2],T[3]], 3), thick=.62, col=C, back=A, skin=L, foot=L2, sole=L2, labels=lambda u, N=N: f'{N}0' if u > .52 else f'{N}1' if u > .1 else f'{N}2')
R = RIG.rig()
if __name__ == '__main__': R.pins(s); m = s.finish(R.numbers()); m.save('model.bin'); print(len(s.F))
