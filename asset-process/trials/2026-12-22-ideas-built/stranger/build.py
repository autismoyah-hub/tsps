"""The Tall Stranger: the game's goblin at his own height, on stilts, in a coat made for somebody tall. One dark field, green head and hands, two pale poles."""
import math, sys
sys.path.insert(0, '.')
from osrskit.sculpt import Skin
from osrskit.colour import hsl as h
import rig as RIG
C, C2, C3 = h(6,1,21), h(6,1,16), h(6,1,27)             # coat
G, G2, G3 = h(11,5,37), h(11,5,30), h(11,5,42)          # goblin
W, W2, W3 = h(7,2,46), h(6,2,34), h(6,1,40); K = h(0,0,5); E = h(0,0,96)
s = Skin(); s.glow('skin', 0)
# ---- coat: level sections, front to back; (height, half width, front, back, how much the folds stand out)
def sec(u, w, f, b, fold, lab):
    P = [(0,f*(1.04)), (w*.40,f*(1-.10*fold)), (w*.80,f*(.72+.22*fold)), (w*(1-.10*fold),f*.02), (w*(.82+.12*fold),b*.62), (w*.42,b*(1-.12*fold)), (0,b*(1+.05*fold))]
    ids = [s.v(x, u[k] if isinstance(u, (list, tuple)) else u, z, lab(k, 1)) for k, (x, z) in enumerate(P)]; return ids + [s.v(-x, u[k] if isinstance(u, (list, tuple)) else u, z, lab(k, -1)) for k, (x, z) in list(enumerate(P))[-2:0:-1]]
low = lambda k, q: ('cf' if k < 3 else 'cb') + ('L' if q > 0 else 'R')
s.part('coat')
A = [sec([264,265,267,269,270,271,271],15,-15,12,0,lambda k,q:'neck'), sec([252,254,257,258,258,259,260],13,-13,12,0,lambda k,q:'chest'), sec([247,249,251,252,252,253,253],27,-15,17,0,lambda k,q:'chest'), sec(230,26,-22,20,0,lambda k,q:'chest'), sec([206,206,208,209,209,208,207],20,-17,15,0,lambda k,q:'chest'),
     sec([188,187,186,184,184,185,186],24,-19,18,.4,lambda k,q:'pelvis'), sec([152,149,146,143,146,148,145],30,-23,25,1,low), sec([124,104,98,108,100,106,97],38,-30,33,1,low)]
cols = [[C2,C3,C3,C3,C2,C2],[C,C,C,C,C,C],[C,C,C,C,C,C],[C,C,C,C2,C,C],[C,C2,C,C,C2,C],[C,C2,C,C,C2,C],[C,C2,C,C,C2,C]]
for a, b, c in zip(A, A[1:], cols): s.between(a, b, c)
# a turned collar
s.part('coat','chest')
for q in (1,-1):
    a, b, c, d = s.v(q*3,254,-17), s.v(q*17,262,-9), s.v(q*20,247,-19), s.v(q*7,236,-25); s.quad(a,b,c,d,C3) if q < 0 else s.quad(a,d,c,b,C3); s.quad(a,b,c,d,C2) if q > 0 else s.quad(a,d,c,b,C2)
# the cape of a great-coat: a second layer from the collar over the shoulders, open in front; its sides go with the arms
CP = []
for u, w, f, b, side in ((257,17,-14,15,'chest'),(240,34,-20,22,'chest'),(214,45,-27,29,'arm')):
    r = []
    for x, y, z in ((.13,-3,f),(.55,1,f*.93),(.95,2,f*.42),(1.03,0,b*.25),(.72,-3,b*.85),(0,-5,b),(-.72,-3,b*.85),(-1.03,0,b*.25),(-.95,2,f*.42),(-.55,1,f*.93),(-.13,-3,f)): r.append(s.v(x*w, u+y, z, ('arm'+('L' if x > 0 else 'R')) if side == 'arm' and abs(x) > .8 else 'chest'))
    CP.append(r)
s.part('cape','chest')
for a, b, cc in zip(CP, CP[1:], (C3, C3)):
    for i in range(10): s.quad(a[i], b[i], b[i+1], a[i+1], C if i in (4,5) else cc); 
Z = [s.v(*(s.P[i][0]*.97, s.P[i][1]+1, s.P[i][2]*.95), s.L[i], new=True) for i in CP[2]]
Y = [s.v(*(s.P[i][0]*.95, s.P[i][1]+1, s.P[i][2]*.93), s.L[i], new=True) for i in CP[1]]
for i in range(10): s.quad(CP[2][i+1], CP[2][i], Z[i], Z[i+1], C2); s.quad(Z[i+1], Z[i], Y[i], Y[i+1], C2)          # and its inside, or a lifted arm shows only the hem, a wire in the air
s.part('lining'); s.fan(A[-1][::-1], (0,165,0), K); s.P and s.relabel([len(s.P)-1], 'pelvis')
# ---- sleeves, hands
for q, N in ((1,'L'),(-1,'R')):
    s.part('sleeve','arm'+N); L = lambda *n: [x+N for x in n]
    s.limb([((q*17,249,-1),10,11),((q*28,240,1),9.5,10.5),((q*41,223,2),8,8.5),((q*50,206,-3),9.5,10),((q*54,193,-8),11,12)], [C,C,C,C2], ridge=(0,.3,1), sides=6, labels=L('arm','arm','fore','fore','fore'), stagger=True)
    s.part('hand','hand'+N); s.limb([((q*53,197,-7),5,5.5),((q*56,183,-12),7,7.5),((q*57,173,-17),6,6.5)], [G,G], ridge=(q,0,.2), sides=5, stagger=False)
    for k, (dz, l) in enumerate(((-5,11),(0,14),(5,11))): s.limb([((q*(57-k*.5),175,-17+dz),3,2.6),((q*(57-k),175-l*.6,-21+dz*1.15),2.6,2.3),((q*(53-k),175-l*1.2,-25+dz*1.2),1.2,1.2)], [G,G2], ridge=(q,0,.2), sides=4, stagger=False)
    s.limb([((q*53,186,-14),2.5,3),((q*48,177,-25),1.5,1.5)], [G2], ridge=(q,0,.2), sides=4, stagger=False)
    # stilts: a pole that is straight, thicker at the foot
    s.part('stilt','st'+N); s.bar([(q*13,192,0),(q*17,128,-1),(q*(19 if q > 0 else 20.5),76,1),(q*22.5,30,-3),(q*23,0,-3)], 5, [K,W,W,W2], n=4, w2=6.2); s.bar([(q*(19.5 if q > 0 else 20.5),70,1),(q*(20.5 if q > 0 else 21),58,-1)], 7.2, [W3], n=4)          # two poles, square cut, sawn off flat; a binding; no foot of any kind: with a shoe they were legs          # dark inside the coat: pinholes in the skin show what is behind
# ---- head: level sections from the jaw to the crown
def hd(u, P, lab='head', d=0): return s.pts([(x, 260+(u[k] if isinstance(u,(list,tuple)) else u), z) for k,(x,z) in enumerate(P)], lab) + s.pts([(-x, 260+(u[k] if isinstance(u,(list,tuple)) else u), z) for k,(x,z) in list(enumerate(P))[-2:0:-1]], lab)
s.part('neck','neck'); nk = s.ring((0,256,-1), 13, 13, 6, label='neck'); n2 = s.ring((0,272,-7), 11, 11.5, 6, label='head'); s.between(nk, n2, G2)
s.part('head'); H = [hd([3,2,5,9,10,11], [(0,-35),(5,-33),(9,-21),(12,-8),(8,-1),(0,1)]), hd([10,10,13,17,18,18], [(0,-37),(6,-33),(12,-22),(15,-9),(11,4),(0,7)]), hd([15,16,19,22,24,24], [(0,-34),(5,-30),(13,-23),(16,-10),(12,6),(0,10)]),
    hd([22,22,23,26,29,30], [(0,-36),(4,-32),(12,-26),(17,-11),(13,7),(0,12)]), hd([28,28,28,31,34,35], [(0,-39),(7,-38),(16,-28),(17,-10),(13,7),(0,12)]), hd([39,39,38,39,40,41], [(0,-32),(8,-30),(14,-21),(14,-8),(10,4),(0,8)])]
hc = [[G,G,G,G2,G2],[G2,G,G,G2,G2],[G,G,G,G2,G2],[G2,G2,G2,G2,G2],[G,G,G,G,G2]]
for a, b, c in zip(H, H[1:], hc): s.between(a, b, c)
s.fan(H[0][::-1], (0,263,-16), G2); s.fan(H[-1], (0,305,-12), [G3,G3,G,G,G,G,G,G,G3,G3])
s.part('nose','head'); s.limb([((0,281,-34),4,5),((0,278,-43),4.5,4.5),((0,271,-51),1.5,1.5)], [G,G], ridge=(0,1,0), sides=5, stagger=False)
for q, N in ((1,'L'),(-1,'R')):
    s.part('eye','head'); s.decal([(q*5,284,-34),(q*9,287,-32),(q*13,286,-28),(q*9,282,-31)], E, (q*.5,.1,-1), lift=2)
    s.part('ear','ear'+N); s.limb([((q*14,281,-9),4,8),((q*24,290,-5),3,8.5),((q*37,304,3),.8,1.5)], [G,G2], ridge=(-q*.6,1,0), sides=4, stagger=False)
R = RIG.rig(); R.pins(s); m = s.finish(R.numbers()); m.save('model.bin'); print(len(s.F))
