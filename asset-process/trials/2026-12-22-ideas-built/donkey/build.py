"""Donkey: a plain grey donkey, two tiles. A new skin on the game's own hoofed skeleton (1472: unicorn, alpaca, antelopes); its attack is ours."""
import math
import numpy as np
from osrskit.sculpt import Skin
from osrskit import skeleton
import sys; sys.path.insert(0, ".")
from osrskit.colour import hsl as h

G, G2, G3 = h(6,0,48), h(6,0,42), h(6,0,36)              # the grey, its shaded side, its dark
PALE, PALE2 = h(7,0,74), h(7,0,66)                       # muzzle and belly
DARK, HOOF, K = h(6,0,14), h(6,1,17), h(0,0,5)
s = Skin()
def S(rows, label): return s.cut(rows, label)
# ---- trunk: ridge, back, high side, widest, low side, keel; the front section leans with the neck
s.part('body', 37)
T0 = S([(0,167,-60),(11,160,-64),(21,139,-74),(20,114,-84),(10,98,-88),(0,93,-87)], 37)
T1 = S([(0,166,-44),(13,161,-45),(28,141,-52),(29,112,-57),(15,88,-60),(0,81,-60)], 37)
T2 = S([(0,157,-21),(14,153,-21),(27,137,-22),(31,111,-24),(19,85,-26),(0,76,-26)], 36)
T3 = S([(0,152,4),(14,149,4),(30,132,3),(35,106,2),(22,79,1),(0,71,1)], 50)
T4 = S([(0,154,36),(13,151,36),(28,136,35),(31,111,33),(18,86,31),(0,80,31)], 57)
T5 = S([(0,161,62),(15,157,62),(30,141,63),(30,117,64),(15,99,64),(0,94,64)], 83)
T6 = S([(0,155,86),(13,151,87),(25,137,88),(25,117,89),(12,102,89),(0,98,89)], 83)
T7 = S([(0,144,100),(8,141,101),(15,130,103),(15,117,103),(7,106,101),(0,103,100)], 85)
side = [G, G, G, G, G2]
s.between(T0, T1, [G3, G, G, G, PALE2], skip=(2,3)); s.between(T1, T2, [G3, G, G, G, PALE], skip=(2,3))
s.between(T2, T3, [G2, G, G, PALE2, PALE]); s.between(T3, T4, [G2, G, G, PALE2, PALE])          # the belly, as wide as a real one's
s.between(T4, T5, [G2, G, G, G, PALE], skip=(2,3)); s.between(T5, T6, [G2, G, G, G, PALE], skip=(2,3)); s.between(T6, T7, [G3, G, G2, G2, PALE2]); s.fan(T7, (0,124,107), G)
# ---- neck, with the short stiff mane standing on its ridge
s.part('neck', 33)
N1 = S([(0,186,-70),(4,178,-73),(13,162,-83),(13,145,-93),(7,131,-99),(0,127,-100)], 33)
N2 = S([(0,205,-85),(4,197,-87),(11,184,-96),(11,168,-105),(6,157,-109),(0,154,-110)], 33)
s.between(T0, N1, [DARK, G, G, G, G]); s.between(N1, N2, [DARK, G, G, G, G])
# ---- head: long and heavy, seen down its own length
O, A, U = np.array((0,199.,-97)), np.array((0,-.61,-.79)), np.array((0,.79,-.61))
def H(t, w, top, bot, label=30): return s.cut([(x*w,) + tuple((O + A*t + U*y)[1:]) for x, y in ((0,top),(.62,top*.92),(1,top*.1),(.86,bot*.55),(.42,bot),(0,bot))], label)
FO, CH, LID, BR, NO, LIP, IN = h(6,1,37), h(6,0,53), h(6,0,20), h(6,0,41), h(6,0,60), h(6,1,24), h(6,1,58)          # forehead, cheek, lids, bridge of the nose, round the nostrils, the mouth, inside of the ear
def HD(t, P, label=30): return s.cut([(x,) + tuple((O + A*t + U*y)[1:]) for x, y in P], label)
s.part('head', 30)
H0 = HD(3, [(0,14),(8.5,12.5),(13.5,3),(13,-10),(9,-21),(0,-23)]); H1 = HD(17, [(0,14.5),(11,12.8),(15.5,4),(17.5,-11),(11,-25),(0,-28)]); H2 = HD(26, [(0,13.5),(14,12),(14.2,5),(16,-10),(10,-22),(0,-24)]); H3 = HD(36, [(0,11.5),(11,10),(11.2,4),(12.5,-8),(8.5,-15),(0,-16)])
H4 = HD(53, [(0,9.5),(6.5,8),(8.8,2),(9.4,-6),(7.6,-10),(0,-10)]); H5 = HD(69, [(0,9.5),(8,8),(12,1.5),(11.5,-5),(9,-9),(0,-9)], 25); H6 = HD(81, [(0,6.5),(7,5.5),(10.5,.5),(10.5,-5),(8,-9.5),(0,-9.5)], 25)
s.between(N2, H0, [DARK, G, G, G, G]); s.between(H0, H1, [FO, G, G, CH, G2]); s.between(H1, H2, [FO, G2, CH, CH, G2]); s.between(H2, H3, [FO, G, CH, G, G2], skip=(1,)); s.between(H3, H4, [BR, G, G, G, LIP]); s.between(H4, H5, [BR, NO, PALE2, PALE2, LIP]); s.between(H5, H6, [PALE2, PALE, PALE, PALE2, LIP]); s.fan(H6, tuple(O + A*88 - U*1.5), lambda k: PALE if k in (0,1,8,9) else PALE2) if False else s.fan(H6, tuple(O + A*88 - U*1.5), PALE2)
s.part('jaw', 25); J = [HD(33, [(0,-15),(8,-15.5),(8.4,-19),(4,-22.5),(0,-23)]), HD(57, [(0,-10.5),(6.6,-11),(7.4,-14.5),(4,-17.5),(0,-18)], 25), HD(76, [(0,-10),(7,-10.5),(7.6,-14.5),(4,-17.5),(0,-18)], 25)]
s.fan(J[0][::-1], tuple(O + A*29 - U*18), G2); s.between(J[0], J[1], [LIP, G2, G2, G3]); s.between(J[1], J[2], [LIP, NO, PALE2, G3]); s.fan(J[2], tuple(O + A*84 - U*13), PALE2)
for q in (1, -1):
    s.part('eye', 30); o = s.opening(q, [H2, H3], 1); c = [O + A*t + U*y for t, y in ((27.5,10.2),(34.5,8.6),(34,5.2),(28,5.8))]; e = s.pts([(q*x, p[1], p[2]) for x, p in zip((11.6,9.6,9.8,11.9), c)])
    s.bridge(o, e, LID); s.quad(*e, K); p = O + A*31 + U*4.4; s.part('lid', 30); s.decal([(q*14.4, *(O + A*26 + U*4.6)[1:]), (q*11.6, *(O + A*36 + U*3.6)[1:]), (q*12.4, *(O + A*34 + U*.6)[1:]), (q*14.9, *(O + A*27 + U*1.2)[1:])], PALE, (q,.1,-.3), lift=.8)
    s.part('nose', 25); s.decal([(q*8.4, *(O + A*75 + U*5.6)[1:]), (q*11, *(O + A*73 + U*2)[1:]), (q*10.4, *(O + A*78.5 + U*.6)[1:]), (q*8.2, *(O + A*80 + U*3.6)[1:])], K, (q*.8, .25, -.7), lift=1)
    lab = 23 if q > 0 else 28; s.part('ear', lab)
    s.limb([((q*8,208,-96),6.5,5), ((q*15,226,-92),11.5,5), ((q*23,250,-88),10,4), ((q*29,276,-87),1.5,1)], lambda i, k: DARK if i > 2 else IN if k in (0, 3) else G2, ridge=(-q*.2,0,-1), sides=4, stagger=False, crest=-.45, end='cap')
# ---- legs: a slim shank of four sides, knee and hock that stand out, small upright hooves
def leg(q, cuts, top, foot, L, hind):
    by = (lambda u: L[0] if u > .97 else L[1] if u > .86 else L[2] if u > .45 else L[3] if u > .13 else L[4]) if not hind else (lambda u: L[0] if u > .9 else L[1] if u > .6 else L[2] if u > .44 else L[3] if u > .13 else L[4])
    s.part('leg', L[0]); s.leg('hoof', (q*top[0],top[1],top[2]), (q*foot[0],0,foot[1]), start=s.opening(q, cuts, 2, 2), hind=hind, bends=(.54,.17) if hind else (.51,.17), thick=1.25, col=G, back=G2, foot=HOOF, sole=K, labels=by)
for q, F, H_ in ((1, (8,6,5,3,1), (64,64,63,61,59)), (-1, (17,15,14,12,10), (71,71,70,68,66))):
    leg(q, [T0,T1,T2], (21,98,-55), (15.5,-60), F, False); leg(q, [T4,T5,T6], (22,102,66), (19,80), H_, True)
# ---- tail: a thin rope with a tuft
s.part('tail', 81); s.limb([((0,148,99),5,5),((0,140,110),4,4),((0,118,117),3,3),((0,94,120),3.4,3.4),((0,78,123),6,5),((0,52,127),1,1)], [G2,G2,G2,DARK,DARK], ridge=(0,0,1), sides=4, stagger=False, labels=[81,78,76,74,74,73])
skeleton.pins(s, 2837)
import rig as RIG; R = RIG.rig(); R.pins(s)
print('knit', s.knit(('body','neck','leg'), 1.4))
m = s.finish(R.numbers()); skeleton.face_labels(m, 2837); m.save('model.bin'); print(len(s.F))
