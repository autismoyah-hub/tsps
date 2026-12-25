"""Marsh dragonfly: two tiles, plain. One green body in a skin, four clear wings, dark legs."""
import math, sys
sys.path.insert(0, '.')
from osrskit.sculpt import Skin
from osrskit.colour import hsl as h
import rig as RIG
H = RIG.H
G, G2, G3 = h(17,3,28), h(17,3,22), h(17,3,33); E, E2 = h(5,3,17), h(5,3,24); D = h(14,2,12); W, V = h(30,0,74), h(14,1,22)
s = Skin(); s.glow('body', 0)
def cut(z, w, top, bot, lab, lean=0, sq=.8): m = (top+bot)/2; return s.cut([(0,H+top,z-lean),(w*.62,H+m+(top-m)*sq,z-lean*.5),(w,H+m+(top-m)*.1,z),(w*.7,H+m-(m-bot)*.72,z+lean*.5),(0,H+bot,z+lean)], lab)
# ---- thorax: a hunched wedge, deep in front, high behind the wings
s.part('thorax', 'body')
A = [cut(-46,6,10,-3,'body'), cut(-39,16,16,-15,'body',7,.45), cut(-24,22,28,-24,'body',12,.6), cut(3,17,29,-14,'body',10,.42), cut(17,10,15,-4,'body',3)]
for a, b, c in zip(A, A[1:], ([G2,G,G,D],[G3,G,G2,D],[G,G3,D,G2],[D,G,D,D])): s.between(a, b, c)
# ---- abdomen: waist, a long even rod that swells before its end, blunt
B = [A[-1]]
for z, w, t, b, lab in ((28,10.5,15,-8,'ab1'),(52,7.6,14,-1,'ab1'),(57,8.8,15,-2.5,'ab2'),(86,7,13,-.5,'ab2'),(91,8.2,14.5,-2,'ab3'),(116,10.8,14,-4.5,'ab3'),(131,11.4,12.5,-4,'ab4'),(150,6,8,0,'ab4')): s.part('abdomen', lab); B.append(cut(z, w, t, b, lab, sq=.55))
for i, (a, b) in enumerate(zip(B, B[1:])): s.part('abdomen', 'ab1'); s.between(a, b, [[G,G,D,D],[G3,G,D,D],[D,D,D,D],[G,D,D,D],[D,D,D,D],[D,G2,D,D],[D,D,D,D],[D,D,D,D]][i])          # black, with what is left of the green running out along it
s.fan(B[-1], (0,H+4,157), D)
for q in (1,-1): s.part('claspers', 'ab4'); s.fan(s.ring((q*3,H+5,152),2.2,2.2,4,axis='back'), (q*6,H+3,168), D)
# ---- head: short face between two great eyes
s.part('head', 'head')
F = [s.ring((0,H+4,-46),5,6,6,axis='back',turn=90), s.ring((0,H+3,-53),13,11,6,axis='back',turn=90), s.ring((0,H-3,-65),10,9,6,axis='back',turn=90), s.ring((0,H-9,-70),5,5,6,axis='back',turn=90)]
s.tube(F, [G2,G,G3], close=None); s.cap(F[0], G2); s.fan(F[-1], (0,H-13,-71), D)
for q in (1,-1):
    s.part('eye', 'head'); r = [s.ring((q*6,H+7,-54),10,12,6,axis=(q*.8,.45,-.35)), s.ring((q*13,H+11,-57),10.5,13,6,axis=(q*.8,.45,-.35),turn=30), s.ring((q*18,H+13,-59),6,8,6,axis=(q*.8,.45,-.35))]
    s.tube(r, [E,E2], close=None); s.fan(r[-1], (q*20,H+14,-60), E2)
# ---- wings: each one flat pane with a dark front edge; narrow at the root, broadest two thirds out
def wing(q, name, root, pts, edge):
    s.part('wing', name); n0 = len(s.F); s.sheet([(q*x,H+u,z) for x, u, z in pts], W, W, lift=.4)
    for i in range(n0, len(s.F)): s.alpha[i] = 172

    s.part('vein', name); s.bar([(q*x,H+u,z) for x, u, z in edge], 2.2, V, n=3, w2=1)
for q, N in ((1,'L'),(-1,'R')):
    for nm, a in (('wf'+N, [(128,26.6,-38),(143,26.4,-36.5),(141,26.2,-31),(127,26.4,-32)]), ('wh'+N, [(120,21.4,6),(134,20.6,10),(131,20.6,15),(118,21.2,11)])): s.part('mark', nm); s.sheet([(q*x,H+u+1,z) for x, u, z in a], V, V, lift=.6)
    wing(q, 'wf'+N, None, [(10,20,-20),(52,25,-33),(108,27,-40),(150,26,-36),(161,25,-27),(149,24,-13),(133,23.6,-12),(108,23,-4),(60,21,-8),(12,18,-11)], [(9,20,-20),(52,25.6,-33.5),(108,27.6,-40.5),(151,26.6,-36)])
    wing(q, 'wh'+N, None, [(10,19,3),(54,22,-1),(104,22,3),(140,20,12),(147,19,23),(130,18,29),(112,17.6,40),(84,17,38),(46,17,37),(12,17,16)], [(9,19,3),(54,22.6,-1.5),(104,22.6,2.5),(141,20.6,11.5)])
    for i, (z, x, u, b, w, tip) in enumerate(((-34,15,-34,-58,3.2,-4),(-20,27,-46,-30,3.9,-7),(-5,24,-54,22,4.6,-3))):          # legs, drawn up like a basket
        s.part('leg', f'l{i}{N}'); s.limb([((q*7,H-14,z),w,w),((q*x,H-20-i*3,z*.45+b*.55-3),w*.95,w*1.1),((q*(x-6-i),H+u+6,b),w*.45,w*.5),((q*(x-11),H+u+tip,b-9+i*3),.8,.8)], [D], ridge=(0,0,-1), sides=4, stagger=False)
print('knit', s.knit(('thorax','abdomen'), .7))
R = RIG.rig()
if __name__ == '__main__': R.pins(s); m = s.finish(R.numbers()); m.save('model.bin'); print(len(s.F))
