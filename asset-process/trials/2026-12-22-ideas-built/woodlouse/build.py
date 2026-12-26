"""Giant woodlouse: one tile, slate black, plain. One welded skin: each plate's hind edge stands out over the next. Own skeleton."""
import math, sys
sys.path.insert(0, '.')
from osrskit.sculpt import Skin
from osrskit.colour import hsl as h
import rig as RIG
A, B, C = h(40,0,24), h(40,0,18), h(40,0,31)            # plate, its skirt, its worn hind edge
U, L, K = h(6,1,28), h(6,1,30), h(0,0,4); L2, L3 = h(6,1,22), h(6,1,16); M = [h(8,0,33), h(8,0,29), h(8,0,36)]          # the pale margin of the skirt                # belly, legs, eye
s = Skin(); s.glow('body', 0)
# plates from head to tail: front (back), hind (back), half width, height, how far the corner of the skirt trails
P = [('head',-70,-52,24,29,0), ('s1',-54,-30,38,41,-9), ('s2',-34,-7,46,49,-2), ('s3',-11,17,49,52,5), ('s4',13,36,45,47,12), ('s5',33,55,37,38,17), ('t1',53,68,26,26,13), ('t2',66,80,14,17,3)]
def ring(z, w, u, f, trail, lab, hind):
    """half a plate's edge: ridge, shoulder, flank, corner of the skirt, belly side, keel"""
    k = 1.07 if hind else .9
    return s.cut([(0,u*k,z),(w*.5*k,u*.9*k,z+trail*.15),(w*.88*k,u*.55*k,z+trail*.5),(w*1.06*k,15 if hind else 17,z+trail*(1 if hind else .2)),(w*.62,11,z),(0,9,z)], lab)
R0 = None
for i, (n, a, b, w, u, t) in enumerate(P):
    s.part('head' if n == 'head' else 'plate', n); w0 = w if i == 0 else (w + P[i-1][3]) / 2; u0 = u if i == 0 else (u + P[i-1][4]) / 2
    f = ring(a, w0*(.72 if i == 0 else 1), u0*(.72 if i == 0 else 1), 0, t, n, False); r = ring(b, w, u, 0, t, n, True)
    if R0 is None: s.fan(f, (0,15,a-8), [B,B,h(7,0,27),h(7,0,24),U,U,h(7,0,24),h(7,0,27),B,B])
    else: s.between(R0, f, [C, C, B, B, U])
    s.between(f, r, [A, A, M[i % 3], B, U]) if i else s.between(f, r, [A, A, B, B, U]); R0 = r
s.fan(R0, (0,12,90), [A,A,B,U,U,U,U,B,A,A])
for q in (1, -1):
    N = 'L' if q > 0 else 'R'
    EY, EY2, FR, PL = h(40,1,9), h(40,1,17), h(7,0,27), h(7,1,40)          # eye, its lit facets, the front of the head, the mouth feelers
    s.part('eye', 'head'); r = s.ring((q*20.5,21.5,-61), 5, 5, 6, axis=(q*.85,.35,-.4)); r2 = s.ring((q*22.8,22.6,-62), 3.2, 3.2, 6, axis=(q*.85,.35,-.4)); s.between(*((r, r2) if q > 0 else (r, r2)), lambda k: EY2 if k in (0,1,5) else EY, both=False); s.fan(r2, (q*23.8,23.2,-62.4), EY2)
    s.part('brow', 'head'); s.blade((q*9,27,-66), (q*22,28,-54), 4.5, (q*.4,.8,-.4), C, edge=B, thick=2)
    s.part('mouth', 'head'); s.limb([((q*5,13,-74),3.2,3),((q*7,9,-80),2.4,2.2),((q*3.5,6,-85),1,1)], [PL, FR], ridge=(0,0,-1), sides=4, stagger=False); s.limb([((q*11,13,-71),2.4,2.2),((q*14,7,-77),1.8,1.6),((q*12,3,-82),.8,.8)], [FR, PL], ridge=(0,0,-1), sides=4, stagger=False)
    s.part('base', 'an'+N); s.limb([((q*8,17,-68),5,5),((q*13,23,-75),4.4,4.4)], [B], ridge=(0,1,0), sides=5, stagger=False)
    s.part('feeler', 'an'+N); s.limb([((q*10,18,-70),3.6,3.6),((q*19,35,-86),2.8,2.8),((q*25,39,-92),3.2,3.2)], [A,A,A], ridge=(0,1,0), sides=4, stagger=False)
    s.part('feeler', 'am'+N); s.limb([((q*23,36,-89),3.4,3.4),((q*38,30,-110),2.3,2.3),((q*50,13,-121),1,1)], [A,B,B], ridge=(0,1,0), sides=4, stagger=False)
    for i, n in enumerate(RIG.SEG):                      # seven pairs: out from under the skirt, a knee, down
        z, x, lean = RIG.FOOT[i]; s.part('leg', f'l{i}{N}')
        k = (3,-1,2,0,5)[i]
        s.leg('insect', (q*(x-37),15,z), (q*(x-9),22+k,z+lean*.45), (q*(x+2),0,z+lean), hind=i > 2, thick=(1.9,1.6,1.6,1.75,2.0)[i], col=L, back=L2, foot=L3, sole=L3, labels=f'l{i}{N}')
    s.part('tail', 't2'); s.bar([(q*8,14,73),(q*12,11,93),(q*14,8,105)], 3.8, [A,B], w2=1)
print('knit', s.knit(('plate',), .8))
R = RIG.rig(); R.pins(s); m = s.finish(R.numbers()); m.save('model.bin'); print(len(s.F)); assert s.glows['body'] == 1
