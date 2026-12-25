"""Rimeglass, made again: an old tortoise, and the windows are his own: every scute of the shell is a pane of ice. He went to sleep in the yard of the frozen fortress when its lamps were still lit, and their light is under his shell yet.
Build: python <kit>/osrs.py build .   (x, up, back); he looks to minus back; +x is his own left. LOW = 1 in params.py: the second form."""
import math, os
import numpy as np
from osrskit.sculpt import Skin
from osrskit.colour import hsl as h
import rigdef
try: from params import LOW
except ImportError: LOW = 0
V = lambda *a: np.array(a, float)
SEAM = [h(37,3,18), h(37,3,23), h(36,3,29), h(36,3,36), h(36,3,43)]                                                  # between the panes: deep ice, no line
P = [h(37,3,28), h(37,3,36), h(36,3,44), h(35,3,52), h(35,2,62), h(34,1,74)]                        # a pane, from its shaded to its lit side
RIME, RIME2 = h(34,1,84), h(35,1,74)                                                    # where the frost has stayed
K0, K1, K2, K3, K4 = h(5,2,10), h(5,2,16), h(5,3,21), h(6,3,28), h(6,2,38)                # his hide
HO, HO2 = h(7,2,46), h(6,2,36)                                                           # horn: beak, nails, belly
MO, EY, DK = h(1,3,22), h(8,3,62), h(6,1,6)
L_ = [h(35,6,58), h(34,6,68), h(33,6,78), h(32,4,90)]                                     # the light under the ice
# the amber panes at half their light since 23 December: seen live, lit and unlit were nearly one
if LOW: P = [h(0,5,18), h(1,6,24), h(2,4,16), h(3,4,20), h(4,4,24), h(6,4,30)]; SEAM = [h(62,4,10), h(63,4,14), h(0,4,18), h(1,4,23), h(2,4,29)]; L_ = [h(3,7,48), h(5,7,56), h(6,7,66), h(8,7,80)]
R = rigdef.rig(); s = Skin(); s.glow('body', 0); up_ = s.__dict__.setdefault('_up', set())
# ---- the shell: a dome, highest over the shoulders, its rim flaring out over the legs, lifted before for the neck and behind for the tail
UU = [0,.12,.3,.5,.7,.88,1.]; HH = [348,418,474,486,446,362,288]; WW = [170,226,270,284,268,210,132]; RR = [214,176,150,146,152,176,204]
def dome(u, v, lift=0.):
    I = lambda A: float(np.interp(u, UU, A)); a = abs(v); t = math.radians(a * 90); sg = 1 if v > 0 else -1; x = math.sin(t) ** .84; c = math.cos(t) ** .72 if a < 1 else 0.; fl = max(0., (a - .74) / .26)
    p = V(sg * (I(WW) * x + 26 * fl), I(RR) + (I(HH) - I(RR)) * c, -268 + 552 * u + 14 * (u - .5) * a)
    if lift: n = V(sg * x, .5 + .55 * c, (u - .45) * .9); p = p + n / np.linalg.norm(n) * lift
    return p
VS, CS = [0,.21,.49,.77,1.], [0,.35,.655,1.]
panes = []
def scute(poly, tone, big=1., boss=(0, 0), rime=(), grp=2, wear=0., low=.52):
    """a pane of ice: a deep seam round it, a rounded step, then planes that rise to a boss off the middle; each side one tone, by where it lies on the dome"""
    c = np.mean(poly, 0); n = len(poly); m = dome(*c); lv = max(0, min(4, int((m[1] - 175) / 66 + tone * .6))); q_ = len(panes)
    o = [s.v(*dome(*p, 0)) for p in poly]
    if grp is None:                                                            # a plate of the rim: horn, no window in it
        # it has the making of the panes: a seam, a bevel, a plate; its lower edge is worn pale
        lo_ = max(range(n), key=lambda a: abs(poly[a][1] + poly[(a+1) % n][1])); P_ = [np.array(poly[(lo_ + k) % n]) for k in range(4)]; o = [o[(lo_ + k) % n] for k in range(4)]          # 0-1 the lower edge, 2-3 the upper
        i1 = [s.v(*dome(*(p + (c - p) * .15), 10), new=True) for p in P_]; h_ = [s.v(*dome(*((P_[a] * .55 + P_[b] * .45) + (c - P_[a]) * .10), 15), new=True) for a, b in ((0, 3), (1, 2))]
        for a in range(4): s.quad(o[a], o[(a + 1) % 4], i1[(a + 1) % 4], i1[a], (HO2, K1, K1, K1)[a])
        s.quad(i1[0], i1[1], h_[1], h_[0], K3); s.quad(h_[0], h_[1], i1[2], i1[3], K2)
        s.tri(i1[1], i1[2], h_[1], K1); s.tri(i1[3], i1[0], h_[0], K1)
        return
    b = c + np.array(boss) * np.ptp(np.array(poly), axis=0); z = [(.07, .16, .10, .20, .08, .13, .18)[(k * 3 + q_) % 7] for k in range(n)]; mids = [dome(*((np.array(poly[a]) + poly[(a+1) % n]) / 2)) for a in range(n)]; sill = int(np.argmin([x[1] for x in mids]))
    i1 = [s.v(*dome(*(np.array(p) + (c - p) * z[k]), 17 * big), new=True) for k, p in enumerate(poly)]; tp = [s.v(*dome(*(np.array(p) + (b - p) * (.56 + .10 * ((k * 2 + q_) % 3 - 1))), 30 * big), new=True) for k, p in enumerate(poly)]
    for a in range(n): j = (a + 1) % n; s.quad(o[a], o[j], i1[j], i1[a], SEAM[lv]); s.quad(i1[a], i1[j], tp[j], tp[a], P[lv + (0 if a == sill else 1)])
    pk = s.v(*dome(*b, 35 * big), new=True); s.fan(tp, pk, P[min(5, lv + 2)]); panes.append((i1, tp, pk, grp))
s.part('shell', 'shell')
lo, hi = .15, .25; W_ = lambda x: hi if x in CS[1:-1] else lo
MIDDLE = [(1, (.05,.05), 0), (2, (-.10,.06), 1), (1, (.08,-.05), 2), (0, (-.1,0), 3)]
for i in range(4):
    u0, u1 = VS[i], VS[i+1]; q = [x for x in CS[1:-1] if u0 < x < u1]; t_, b_, g_ = MIDDLE[i]; scute([(u0,-lo),(u0,lo)] + [(x,hi) for x in q] + [(u1,lo),(u1,-lo)] + [(x,-hi) for x in q[::-1]], t_, 1.55, b_, (), g_, 1., .44)
RIMV = .80
SIDE = {1: [(0,(-.06,.12)),(1,(.10,-.04)),(0,(-.08,.06))], -1: [(1,(.08,.03)),(0,(-.06,.10)),(0,(.06,-.05))]}
for sg in (1, -1):
    for i in range(3):
        u0, u1 = CS[i], CS[i+1]; a = [x for x in VS[1:-1] if u0 < x < u1]; Q = [(u0,W_(u0)*sg)] + [(x,lo*sg) for x in a] + [(u1,W_(u1)*sg),(u1,RIMV*sg),((u0+u1)/2,(RIMV-.03)*sg),(u0,RIMV*sg)]; t_, b_ = SIDE[sg][i]; scute(Q if sg > 0 else Q[::-1], t_, 1.05, b_, (), (0,1,3)[i] if i != 1 else (1 if sg > 0 else 2), 1., .56)
    M = [0,.175,.35,.5025,.655,.8275,1.]; w = lambda x: RIMV if x in CS else RIMV - .03; jag = (1.05,.97,1.03,.98,1.05,.97,1.03)
    for i in range(6): u0, u1 = M[i], M[i+1]; Q = [(u0,w(u0)*sg),(u1,w(u1)*sg),(u1,jag[i+1]*sg),(u0,jag[i]*sg)]; scute(Q if sg > 0 else Q[::-1], -1, .42, (.10 * (i % 3 - 1), .1 * sg), (), None)
# its lining: what is seen under the rim, and the arches before and behind
def under(vs, col):
    for (a, b), c in vs: s.quad(*[s.v(*p) for p in (a, b)] + [s.v(*p) for p in c], col)
for sg in (1, -1):
    U = [0,.175,.35,.5025,.655,.8275,1.]; rim = [V(*dome(u, (1.05,.97,1.03,.98,1.05,.97,1.03)[k]*sg, 0)) for k, u in enumerate(U)]; inn = [p * V(.88,1,.96) + V(0,26,0) for p in rim]
    for a, b, c, d in zip(rim, rim[1:], inn[1:], inn): s.quad(*[s.v(*p) for p in (a, b, c, d)], K0)
for u, dz in ((0, 26), (1., -26)):
    v_ = [-RIMV,-lo,lo,RIMV]; A = [V(*dome(u, v, 0)) for v in v_]; B = [p * V(.78,1,1) + V(0,-34 if abs(v) < .8 else 6,dz) for p, v in zip(A, v_)]
    for a, b, c, d in zip(A, A[1:], B[1:], B): s.quad(*[s.v(*p) for p in (a, b, c, d)], K0)
# ---- the trunk under it, the belly pale
s.part('body', 'shell'); rows = [(238,-262,104,70),(218,-190,188,86),(206,-70,216,96),(204,60,218,98),(210,170,196,88),(224,258,110,58)]; T = []
for u, b, rx, ry in rows: T.append([s.v(rx * math.copysign(abs(math.sin(a)) ** .8, math.sin(a)), u - ry * math.copysign(abs(math.cos(a)) ** .8, math.cos(a)), b) for a in [math.tau * (k + .5) / 10 for k in range(10)]])
for i, (a, b) in enumerate(zip(T, T[1:])): s.between(a, b, lambda k: HO2 if k in (0, 9) else K1 if k in (1, 8) else K0, both=False)
s.cap(T[0], K0); s.cap(T[-1], K1)
# ---- neck: folds of old skin; head: heavy, a beak, a brow of its own skin
s.part('neck'); NC = lambda i, k: K1 if k in (0,) else K2 if k in (1, 7) else HO2 if k in (2, 6) else HO
N = s.limb([((0,236,-222),122,84), ((0,244,-262),100,82,12), ((0,262,-318),74,70,9), ((0,292,-372),62,60,8), ((0,318,-416),58,54)], NC, sides=8, ridge=(0,1,0), stagger=False, labels=['shell','neck1','neck2','neck3','neck3'], end=None)
def sec(z, u, rx, top, bot, label='head', flat=.6, brow=0.): return s.cut([(0,u+top,z),(rx*flat,u+top*.9+brow,z),(rx,u+top*.2,z),(rx*.92,u-bot*.55,z),(rx*.5,u-bot,z),(0,u-bot,z)], label=label)
s.part('head'); H = [sec(-440,334,66,50,38), sec(-474,342,82,50,36,'head',.74,16), sec(-506,340,86,42,32,'head',.80,22), sec(-536,330,66,40,24,'head',.62), sec(-566,316,48,36,20,'head',.5), sec(-588,304,26,26,20,'head',.4)]
s.bridge(N[-1], H[0], K2)
def hc(i): return lambda k: (HO if k in (0,1,8,9) or i > 3 else HO2) if i > 2 else K1 if k in (0,9) else K2 if k in (1,8) else HO2 if k in (2,7) else MO if k in (4,5) else HO
for i, (a, b) in enumerate(zip(H, H[1:])): s.between(a, b, hc(i), both=False)
s.fan(H[-1], (0,280,-598), HO)
s.part('jaw', 'jaw'); Jn = [s.cut([(0,u+t,z),(rx*.8,u+t,z),(rx,u,z),(rx*.6,u-b,z),(0,u-b,z)], label='jaw') for z,u,rx,t,b in ((-452,300,62,10,26),(-500,292,66,10,28),(-544,282,50,10,22),(-572,276,26,8,12))]
for i, (a, b) in enumerate(zip(Jn, Jn[1:])): s.between(a, b, lambda k: MO if k in (0,7) else (HO2 if k in (1,6) else HO), both=False)
s.cap(Jn[0], K1); s.fan(Jn[-1], (0,274,-582), HO2)
for q in (1, -1):
    s.part('eye', 'head'); e = V(q*80,345,-512); o = V(q*.86,.18,-.48); o /= np.linalg.norm(o); a = np.cross(o, V(0,1,0)); a *= 1 if a[2] > 0 else -1; a /= np.linalg.norm(a); u_ = np.cross(a, o); u_ *= 1 if u_[1] > 0 else -1; at = lambda x, y: tuple(e + a*x + u_*y)
    s.decal([at(-19,-3),at(-6,-12),(at(12,-11)),at(19,2),at(6,11),at(-10,9)], K0, tuple(o), lift=3); s.decal([at(-11,-2),at(-3,-7),at(8,-6),at(12,2),at(3,7),at(-6,6)], EY, tuple(o), lift=5); s.decal([at(-3,-5),at(4,-5),at(5,4),at(-2,5)], DK, tuple(o), lift=7)
    s.part('nostril', 'head'); s.decal([(q*12,322,-588),(q*21,320,-582),(q*20,312,-586),(q*12,313,-592)], K0, (q*.3,.2,-1), 3)
# ---- legs: pillars that bow outward, big scales down the front, blunt nails
for q, n in ((1,'L'), (-1,'R')):
    for a, pts in (('F', [((q*120,214,-166),70,76), ((q*182,182,-166),66,72,9), ((q*212,140,-164),60,62,8), ((q*216,92,-178),51,55), ((q*214,44,-188),58,62), ((q*214,0,-190),70,76)]), ('H', [((q*118,208,162),68,78), ((q*180,178,154),66,74,9), ((q*210,138,146),60,64,8), ((q*214,92,162),51,55), ((q*212,44,174),58,62), ((q*212,0,172),70,76)])):
        s.part('leg'); lb = [a+n+'0', a+n+'0', a+n+'1', a+n+'1', a+n+'2', a+n+'2']
        s.limb(pts, lambda i, k: (K4 if i in (1, 3) else K3) if k == 0 else K2 if k in (1, 7) else K1 if k in (2, 6) else K0, sides=8, ridge=(q*.75,.1,-.65), stagger=False, labels=lb)
        s.part('nail', a+n+'2'); fz = -190 if a == 'F' else 172
        for g_ in (-54, -18, 18, 54):
            g = math.radians(g_ * q); c = V(q*213 + math.sin(g)*66, 19, fz - math.cos(g)*68); d = V(math.sin(g), 0, -math.cos(g)); s.fan(s.ring(tuple(c - d*14), 27, 22, 5, axis=tuple(d), turn=18), tuple(c + d*34 + V(0,-13,0)), HO)
s.part('tail'); tl = s.limb([((0,214,248),64,50), ((0,196,300),50,44,8), ((0,152,350),32,30,7), ((0,104,372),15,14)], lambda i, k: K3 if k == 0 else K2 if k in (1,6) else K1, sides=7, ridge=(0,.5,.8), stagger=False, labels=['tail1','tail1','tail2','tail2'], end=None); s.fan(tl[-1], (0,72,372), HO2)
# ---- the light: the same panes a hand's breadth of nothing over themselves, unseen until it comes on: four lights, from behind forward
for g in (3, 2, 1, 0):
    s.part('light', 'shell'); s.glow(f'l{g}', 250)
    for i1, tp, pk, gg in panes:
        if gg != g: continue
        n = len(i1); q = [V(*s.P[v]) for v in i1 + tp + [pk]]; c = np.mean(q, 0); nrm = c - V(0,190,c[2]*.8+4); nrm /= np.linalg.norm(nrm); v = [s.v(*(p + nrm * 2.6), new=True) for p in q]
        for a in range(n):
            j = (a + 1) % n
            for tr, col in (((v[a], v[j], v[n+j]), L_[0 if a % 2 else 1]), ((v[a], v[n+j], v[n+a]), L_[0 if a % 2 else 1]), ((v[n+a], v[n+j], v[2*n]), L_[3 if a % 2 else 2])):
                A = [V(*s.P[z]) for z in tr]; up_.add(len(s.F)); s.tri(*(tr if np.cross(A[1]-A[0], A[2]-A[0]) @ nrm > 0 else (tr[0], tr[2], tr[1])), col)
s.glow('body', 0)
s.graft('leg', onto=('body',)); s.graft('nail', onto=('body',)); s.graft('tail', onto=('body',)); s.graft('neck', onto=('body',))
s.grain(('leg', 'neck'), along=lambda p: (0, 1, 0), share=.25, step=3, only=[K1, K2, K0])
s.glow(None)
R.pins(s); m = s.finish(R.numbers()); m.save('model.bin'); print(len(s.F), 'faces')
if os.path.exists('clips.py'): import clips; clips.animate(R, s); R.write('clips')
