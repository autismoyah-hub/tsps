"""The One That Got Away: a pike, out of the water and holding itself up on its breast fins. One skin from the gills to the root of the tail, pale bars cut into it; the head by itself: a duck's bill, a lower jaw that stands out, three old hooks in its lip."""
import math, sys, os, random, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from osrskit.sculpt import Skin
from osrskit.colour import hsl as h
import spine as SP
from spine import P0, F0, N, SN
BIG = bool(globals().get('BIG', os.environ.get('BIG')))                                  # the second form: longer in the jaw, more teeth
BK, BK2, FL, FL2, BAR, LO, LO2, BE = h(35,3,16), h(35,3,21), h(34,2,28), h(34,1,38), h(34,1,50), h(34,0,62), h(34,1,50), h(10,1,74); FI, FI2, FI0, FIR = h(3,6,32), h(2,6,24), h(6,5,29), h(3,6,26); MO, TO, TE = h(1,4,20), h(1,4,34), h(8,1,82); YE, K, LID, LID2 = h(7,6,46), h(0,0,4), h(36,3,12), h(34,2,34); IR = h(0,0,40); LI = h(8,1,66)
s = (globals().get('SKIN') or Skin)(); s.glow('b0', 0)
PART = {**dict.fromkeys(('head','jaw','gillL','gillR','line','cargo'),0), **dict.fromkeys(('neck','c2','pecL','pecR','pecbL','pecbR'),1), **dict.fromkeys(('c1','root'),2), **dict.fromkeys(('t1','t2','pelL','pelR','dorsal','anal'),3), **dict.fromkeys(('t3','t4','tail2'),4)}
def at(i, f, x, u, z=0.):
    """a point beside the back: i joint, f how far on to the next (0..1), x to its left, u up, z back"""
    c = P0[i]*(1-f) + (P0[i+1] if i+1 < len(P0) else SN)*f; j = min(i+1, 8); F = F0[i]*(1-f) + F0[j]*f; F /= np.linalg.norm(F, axis=0); return tuple(c + F @ np.array((x, u, z)))
HALF = lambda w, a, b: [(0,a),(w*.42,a*.92),(w*.86,a*.52),(w,a*.02),(w*.9,-b*.5),(w*.5,-b*.92),(0,-b)]          # ridge, shoulder, flank, middle, belly edge, belly, keel
HW = [(0,.0,19,37,37),(0,.6,24,43,43),(1,.2,32,51,49),(1,.7,42,60,58),(2,.2,53,68,67),(2,.65,63,76,76),(3,.1,70,81,83),(3,.55,75,85,89),(4,.05,77,87,93),(4,.5,76,86,93),(5,.0,73,83,90),(5,.5,69,79,86),(6,.0,64,73,78),(6,.5,60,68,72),(6,.86,58,64,65)]          # joint, how far on, half width, up, down
def size_at(p):
    X = [i+f for i, f, *_ in HW]; w, a, b = [float(np.interp(p, X, [r[n] for r in HW])) for n in (2,3,4)]; g = lambda c, s: math.exp(-((p-c)/s)**2)
    return w+15*g(3.95,.62)+7*g(5.05,.4), a+7*g(4.3,.9)-5*g(5.55,.35), b+34*g(3.85,.7)+9*g(5.0,.35)          # not a pipe: the belly hangs with all it has swallowed, and there is a lump before that
# the bars: where along the back (joint and part), how wide, from which row to which; each a leaf, pointed at both ends, that leans forward as it goes down
BARS = [(1.10,12,1,5),(1.86,17,1,5),(2.66,21,1,5),(3.48,23,1,5),(4.30,22,1,5),(5.10,19,1,5),(5.88,14,1,5)]
LAB = lambda i, f: N[i] if f < .5 else N[i+1]
s.part('body'); R_ = []; ROWS_ = [BK, BK2, FL, FL2, LO2, BE]; SL = .30
def ring_at(p, half=0., side=0, r0=0, r1=6):
    """a section through the back at p; for the edge of a bar it swells by `half` units between the rows r0 and r1 (side -1 behind, 1 before)"""
    i = min(int(p), 8); f = p-i; w, a, b = size_at(p); H = HALF(w, a, b); n = len(H); sl = SL*min(1, p/1.2)*min(1, (6.86-p)/.9)
    def z(k, u): q = (k-r0)/(r1-r0) if r1 > r0 else 0; return sl*u - side*(half*math.sin(math.pi*max(0,min(1,q)))**.8 + 1.6)
    jr = random.Random(int(p*1000)); ja = [0]+[jr.uniform(-2.5,2.5) for _ in range(n-2)]+[0]; jw = [1]+[1+jr.uniform(-.035,.05) for _ in range(n-2)]+[1]; H = [(x*jw[k], u*(jw[k] if k < 2 else 1)) for k, (x, u) in enumerate(H)]; z0 = z; z = lambda k, u: z0(k, u)+ja[k]          # no two sections alike
    L = LAB(i, f); return [s.v(*at(i, f, x, u, z(k, u)), L) for k, (x, u) in enumerate(H)] + [s.v(*at(i, f, -x, u, z(k, u)), L) for k, (x, u) in list(enumerate(H))[-2:0:-1]]
LST = [(0.,None),(.5,None)]+[(q[0], q) for q in BARS]+[(6.58,None),(6.86,None)]; mids = []
for (p, q), (p2, q2) in zip(LST, LST[1:]):
    if q: R_.append((ring_at(p, q[1], -1, q[2], q[3]), None)); R_.append((ring_at(p, q[1], 1, q[2], q[3]), q))
    else: R_.append((ring_at(p), None))
    if q and q2 and p2-p > .44: R_.append((ring_at((p+p2)/2), None))
R_.append((ring_at(6.86), None))
for (a, _), (b, q) in zip(R_, R_[1:]): s.between(b, a, [(BAR if n < 4 else LO) if q and q[2] <= n < q[3] and not os.environ.get('PLAIN') else c for n, c in enumerate(ROWS_)])
R_ = [r for r, _ in R_]
s.cap(R_[0], FL)
# ---- head: seen from above a shovel, from the side a wedge
s.part('head'); J = 1.03 if BIG else 1.
hd = lambda z, Q, l='head': [s.v(x, u, z, l) for x, u in Q] + [s.v(-x, u, z, l) for x, u in Q[-2:0:-1]]
G = hd(-150,[(0,300),(26,297),(50,278),(58,246),(54,214),(30,186),(0,178)],'neck')
H1 = hd(-176,[(0,306),(27,303),(47,288),(55,258),(50,234),(26,230),(0,229)]); H2 = hd(-206,[(0,302),(25,301),(41,292),(50,264),(46,240),(24,236),(0,235)]); H3 = hd(-238,[(0,288),(22,287),(35,280),(44,260),(42,243),(22,240),(0,240)])
H4 = hd(-272*J+26*(J>1),[(0,275),(20,274),(33,268),(40,256),(38,244),(20,242),(0,242)]); H5 = hd(-308*J+30*(J>1),[(0,268),(19,267),(33,262),(38,254),(36,246),(18,244),(0,244)]); H6 = hd(-332*J+32*(J>1),[(0,262),(15,261),(26,258),(30,253),(28,248),(15,246),(0,246)])
s.between(R_[-1], G, [BK,BK2,FL,FL2,LO2,BE]); s.between(G, H1, [BK,BK2,FL,FL2,MO,MO], skip=(4,5)); s.between(H1, H2, [BK,BK2,FL,FL2,MO,MO], skip=(1,2)); s.between(H2, H3, [BK,BK2,FL,FL2,MO,MO]); s.between(H3, H4, [BK,BK2,FL,FL2,MO,MO]); s.between(H4, H5, [BK2,FL,FL2,LO2,MO,MO]); s.between(H5, H6, [FL,FL2,LO2,LO,MO,MO]); s.cap(H6, FL)
s.part('jaw'); jd = lambda z, Q: hd(z, Q, 'jaw'); z6 = -346*J+34*(J>1)
J0 = jd(-168,[(0,226),(24,227),(47,229),(52,214),(44,196),(24,184),(0,180)]); J1 = jd(-206,[(0,224),(23,226),(45,230),(49,216),(40,199),(21,190),(0,187)]); J2 = jd(-252,[(0,224),(21,226),(41,231),(44,218),(35,205),(18,198),(0,196)]); J3 = jd(-300*J+28*(J>1),[(0,227),(20,229),(39,234),(41,222),(32,210),(17,204),(0,203)]); J4 = jd(z6,[(0,236),(15,237),(29,241),(31,232),(24,221),(13,216),(0,215)])
for a, b in zip((J0,J1,J2,J3),(J1,J2,J3,J4)): s.between(a, b, [MO,MO,FL,LO,BE,BE])
s.part('throat'); T0 = [s.v(*(np.array(s.P[J0[i]])+(0,.4,-1.)), 'jaw', new=True) for i in (4,5,6,7,8)]; [s.quad(G[i], G[i+1], T0[i-3], T0[i-4], c, 0) for i, c in zip((4,5,6,7), (LO,BE,BE,LO))]; s.part('jaw'); s.cap(J0[::-1], MO); s.cap(J4, LO); s.part('tongue','jaw'); s.limb([((0,228,-190),17,7),((0,230,-240),18,6),((0,232,-296),11,3)], [TO,TO], ridge=(0,1,0), sides=6, stagger=False)
def fan(roots, tips, lab, name='fin', cut=(0,.24,.66,1.), cols=None, ray=2.6, notch=.12):
    """rays from the roots to the tips; the skin between two rays is notched, and in three bands: the body's own green, the fin's brown, its dark edge"""
    s.part(name, lab); cols = cols or (FI0,FI,FI2); A = [np.array(r, float) for r in roots]; B = [np.array(r, float) for r in tips]; fr_ = random.Random(name+str(len(roots))+str(lab)); B = [a_+(b_-a_)*(fr_.uniform(.84,1.1) if 0 < i_ < len(B)-1 and b_[1] > 12 else 1) for i_, (a_, b_) in enumerate(zip(A, B))]; torn = fr_.randrange(1, len(A)-2) if len(A) > 4 else -1; P = lambda k, u: A[k]*(1-u)+B[k]*u
    for k in range(len(A)-1):
        for j, (u0, u1) in enumerate(zip(cut, cut[1:])):
            q = [tuple(P(k,u0)), tuple(P(k,u1))] + ([tuple((P(k,1)+P(k+1,1))/2*(1-(.42 if k == torn else notch))+(A[k]+A[k+1])/2*(.42 if k == torn else notch))] if j == 2 else []) + [tuple(P(k+1,u1)), tuple(P(k+1,u0))]; s.sheet(q, cols[j], cols[j])
    for k in range(len(A)): s.bar([tuple(P(k,0)), tuple(P(k,.5)), tuple(P(k,.97))], ray, FIR, n=3, w2=ray*.45)
s.part('teeth'); 
for q in (1,-1):
    for z, x, l, up in ((-330,24,20,0),(-300,35,13,0),(-270,37,19,0),(-242,41,12,0),(-216,45,15,0)) + (((-316,31,16,0),(-256,39,16,0)) if BIG else ()): zz = z*J+30*(J>1) if z < -250 else z; s.fan(s.ring((q*x,247,zz),4.6,4.6,4,label='head'), (q*(x-2),247-l,zz+3), TE)
    for z, x, l in ((-336,24,24),(-306,35,17),(-276,38,27),(-248,40,14),(-224,43,20)) + (((-322,30,18),(-262,39,18)) if BIG else ()): zz = z*J+30*(J>1) if z < -250 else z; s.fan(s.ring((q*x,232,zz),4.8,4.8,4,label='jaw'), (q*(x-1),232+l,zz+4), TE)
    # eye: high on the head, looking up and out
    s.part('eye','head'); o = s.opening(q, [H1,H2], 1, 2); ax = (q,.52,-.16); C_ = np.array((q*47.5,281,-191.)); N_ = np.array(ax)/np.linalg.norm(ax); lid = s.ring(tuple(C_+N_*2), 19.5, 17.5, 10, axis=ax, label='head'); s.bridge(o, lid, FL); rim_ = s.ring(tuple(C_+N_*6.5), 16, 14.4, 10, axis=ax, label='head'); s.bridge(lid, rim_, LID); s.fan(rim_, tuple(C_+N_*9.5), YE)
    pu = [C_+N_*9.8+np.cross(N_,(0,1,0))/np.linalg.norm(np.cross(N_,(0,1,0)))*7.6*math.sin(math.tau*i/7)+np.cross(np.cross(N_,(0,1,0)),N_)*8.2*math.cos(math.tau*i/7) for i in range(7)]; s.decal([tuple(v) for v in pu], K, ax, lift=.6)
    S = 'L' if q > 0 else 'R'
    # gill cover: a plate that opens at its back edge
    s.part('gill','gill'+S); GX = 1.05; g = [(q*50-3,300,-164),(q*66*GX-4,280,-126),(q*74*GX-5,240,-98),(q*67*GX-5,196,-108),(q*44-4,168,-140),(q*50-2,206,-184),(q*57-2,252,-184)]; c = s.v(q*70-3,242,-150); s.fan([s.v(*p) for p in g], c, [FL2,LO2,LO2,LO,LO,FL2,FL]); gi = [s.v(p[0]-q*3,p[1],p[2]+1,new=True) for p in g]; s.fan(gi[::-1], (q*58-4,243,-148), h(1,6,22)); s.part('gillred','neck'); s.decal([(q*54-5,282,-132),(q*62-6,262,-112),(q*65-6,236,-100),(q*60-6,206,-108),(q*50-6,190,-126),(q*52-3,236,-150)], h(1,6,26), (q,0,.3), lift=2.5)
    # breast fins: what it stands on
    s.part('pec','pec'+S); s.limb([((q*40-6,142,-78),25,48),((q*60-6,118,-87),21,43),((q*77-4,97,-96),15,36),((q*87-4,80,-101),9,28)], [FL2,FL2,LO2], ridge=(q,.4,0), sides=7, labels=['c2','pec'+S,'pec'+S,'pecb'+S], stagger=False)
    tip = [(q*96-4,5,-196),(q*118-4,2,-184),(q*140-4,2,-160),(q*152-4,2,-128),(q*150-4,2,-96),(q*132-4,3,-66),(q*108-4,6,-48)]; tip = [tip[i] for i in (0,1,2,4,5,6)]; r0, r1 = np.array((q*76-4,116,-134.)), np.array((q*72-4,112,-62.)); fan([tuple(r0*(1-k/5)+r1*k/5+np.array((q*7*math.sin(math.pi*k/5),-26*math.sin(math.pi*k/5),0))) for k in range(6)], tip, 'pecb'+S, 'pecfan', cols=(FI0,FI,FI2), ray=2.4)
    fan([at(4,.2,q*44,-56), at(3,.95,q*50,-58), at(3,.7,q*50,-56)], [at(4,.12,q*92,-80,6), at(3,.8,q*108,-84,12), at(3,.45,q*90,-82,18)], 'pel'+S, 'pel', cols=(FI0,FI,FI2), ray=2.2)
# ---- fins behind: back and vent fins stand opposite each other, far back, as a pike's do
def sail(K):
    '''the spines along its back, each on the piece of the back it stands on, and the skin between them, which bends with it. K: (where along the back, how high, how far its tip lies back)'''
    s.part('sail'); E = []
    for p, hi, bk in K:
        i = min(int(p), 8); f = p-i; a = size_at(p)[1] if p < 6.86 else 66; L = LAB(i, f); r = [np.array(at(i, f, 0, a-7+(hi+7)*u, bk*u**1.3)) for u in (0,.3,.68,1.)]; E.append((r, L)); w = 4.2; ax_ = [s.v(*(r[0]+np.array((dx,0,dz))), L, new=True) for dx, dz in ((w,0),(0,-w),(-w,0),(0,w))]; m_ = [s.v(*(r[2]+np.array((dx,0,dz))), L, new=True) for dx, dz in ((w*.6,0),(0,-w*.6),(-w*.6,0),(0,w*.6))]; s.between(ax_, m_, FIR, both=False); s.fan(m_, tuple(r[3]+(r[3]-r[2])*.32), FIR)
    for (a, la), (b, lb) in zip(E, E[1:]):
        for j, c in enumerate((FI0,FI,FI2)):
            q = [(a[j],la),(a[j+1],la),(b[j+1],lb),(b[j],lb)]
            if j == 2: q = [(a[2],la),(a[3],la),(((a[3]+b[3])/2*.62+(a[2]+b[2])/2*.38),la),(b[3],lb),(b[2],lb)]
            for order in (1,-1): I = [s.v(*v, l, new=True) for v, l in q[::order]]; n0 = len(s.F); [s.tri(I[0], I[m], I[m+1], c) for m in range(1, len(I)-1)]; s.__dict__.setdefault('_up', set()).update(range(n0, len(s.F)))
S_ = 1.3 if BIG else 1.
sail([(6.55,34*S_,26),(6.15,78*S_,40),(5.7,112*S_,50),(5.2,124*S_,58),(4.65,118*S_,60),(4.1,104*S_,58),(3.55,84*S_,52),(3.05,58*S_,40)] if not BIG else [(6.6,40*S_,26),(6.25,84*S_,40),(5.9,116*S_,50),(5.5,132*S_,58),(5.05,136*S_,60),(4.6,128*S_,60),(4.15,116*S_,58),(3.7,98*S_,54),(3.25,76*S_,46),(2.9,50*S_,36)])
fan([at(2,.95,0,72),at(2,.66,0,72),at(2,.36,0,66),at(2,.06,0,60),at(1,.72,0,56)], [at(2,.86,0,112),at(2,.46,0,136),at(2,.06,0,142),at(1,.55,0,132),at(1,.2,0,106)], 'dorsal')
fan([at(2,.7,0,-70),at(2,.4,0,-68),at(2,.1,0,-60),at(1,.8,0,-54)], [at(2,.6,8,-84,6),at(2,.15,14,-90,8),at(1,.7,14,-90,10),at(1,.35,10,-82,10)], 'anal', cols=(FI0,FI,FI2))
u_ = [36,22,8,-8,-22,-36]; fan([at(0,.14,0,u) for u in u_], [at(0,0,x,u*(1.55 if BIG else 1.36),z*(1.5 if BIG else 1.34)) for x, u, z in ((0,112,78),(0,80,96),(5,30,74),(5,-24,72),(0,-66,94),(0,-94,78))], 't4', cols=(FI0,FI,FI2), ray=2.8, cut=(0,.2,.6,1.))
# ---- what others left in it
def hook(x, u, z, k=1.):
    q = 1 if x > 0 else -1; s.part('hook','jaw'); s.bar([(x+q*2,u+13*k,z),(x+q*10*k,u+3*k,z),(x+q*13*k,u-17*k,z+2),(x+q*6*k,u-29*k,z+3),(x-q*3*k,u-27*k,z+3),(x-q*6*k,u-15*k,z+3)], 3.2*k, IR, n=4, w2=1.6*k)
Z_ = lambda z: z*J+28*(J>1) if z < -280 else z
def tackle(x, u, z, long, top, r=12):
    '''somebody's line, and somebody's float on it'''
    s.part('line','line'); s.bar([(x,u,z),(x+3,u-long*.5,z+3),(x,u-long,z)], 1.6, LI, n=3); c = np.array((x, u-long-r, z)); s.part('float','line'); N_ = 7; Rg = [s.ring(tuple(c+(0,r*y*1.25,0)), r*w, r*w, N_, label='line') for y, w in ((-.62,.66),(0.,1.),(.12,1.),(.7,.62))]
    s.between(Rg[0], Rg[1], h(8,1,84), both=False); s.between(Rg[1], Rg[2], h(0,6,30), both=False); s.between(Rg[2], Rg[3], top, both=False); s.fan(Rg[3], tuple(c+(0,r*1.25,0)), top); s.fan(Rg[0][::-1], tuple(c-(0,r*1.1,0)), h(8,1,84)); s.bar([tuple(c+(0,r*1.2,0)),tuple(c+(0,r*1.9,0))], 2, h(0,0,14), n=4)
hook(40,226,Z_(-304),1.35); tackle(54,206,Z_(-301),70,h(1,6,40),14)
if BIG: hook(-42,222,-268,1.5); hook(-31,216,Z_(-324),1.1); tackle(-57,200,-265,96,h(7,6,52),12)
s.part('lump','cargo'); c_ = np.array((0,240,-250.)); r_ = [[s.v(*(c_+(46*math.sin(math.pi*j/5)*math.sin(math.tau*k/9), 46*math.cos(math.pi*j/5), 46*math.sin(math.pi*j/5)*math.cos(math.tau*k/9))), 'cargo') for k in range(9)] for j in range(1,5)]; s.fan(r_[0], tuple(c_+(0,46,0)), LO2); [s.between(a_, b_, LO2 if j_ < 1 else BE, both=False) for j_, (a_, b_) in enumerate(zip(r_, r_[1:]))]; s.fan(r_[-1][::-1], tuple(c_-(0,46,0)), BE)          # it has swallowed something: seen only as it comes up
s.knit(('body',), 1.2)
R = SP.rig()
if __name__ == '__main__':
    import json, clips
    for n in ('b1','b2','b3','b4'): s.glow(n, 0)
    s.glow()
    for i, f in enumerate(s.F): s._glowed[i] = 1 + min(PART.get(s.L[v], 0) for v in f)          # five pieces from the head to the tail that go out one after another, down the hole
    R.pins(s); clips.animate(R, s); m = s.finish(R.numbers()); m.save(os.environ.get('OUT', 'model.bin')); print(len(s.F), 'faces')
    d = json.load(open('asset.json')); d['clips'] = {n: 'clips/'+n for n in clips.NAMES}; json.dump(d, open('asset.json','w'), indent=0)
