import math
from osrskit.sculpt import Skin
from osrskit.rig import Rig, gait, carriage, strike, more, key, fall
from osrskit.colour import hsl as h
HIDE, BACK, DARK, MANE, SEDGE, SEDGE2, SNOUT, TUSK, EYE, HOOF, MUD, MUD2, FACE = h(4,3,23), h(4,3,29), h(4,3,15), h(3,2,8), h(13,4,27), h(12,4,38), h(2,3,32), h(8,2,82), h(6,7,60), h(5,1,12), h(8,2,33), h(8,2,42), h(5,2,37)
s = Skin()
def C(back, rows, label): return s.cut([(x, u, back + (r[0] if r else 0)) for x, u, *r in rows], label)
s.part('body', 'chest')
#        ridge     upper      shoulder    side      low       belly    keel
N0 = C(-84, [(0,128),(11,126),(24,114),(29,94),(24,70),(10,54),(0,50)], 'neck')
N1 = C(-66, [(0,139),(13,135),(29,118,2),(35,92),(30,63),(13,46),(0,41)], 'chest')
S1 = C(-46, [(0,150),(14,145),(35,128,2),(46,98),(42,64),(16,43),(0,38)], 'chest')
S2 = C(-14, [(0,152),(14,147),(35,127,-3),(47,95),(43,60),(16,40),(0,36)], 'chest')
V1 = C(4,   [(0,146),(13,141),(27,121,3),(35,94),(33,64),(15,42),(0,37)], 'loin')
M  = C(28,  [(0,135),(14,131),(31,113),(41,86),(36,57),(16,40),(0,36)], 'loin')
V2 = C(48,  [(0,130),(13,126),(27,110,-2),(33,86),(27,61),(12,49),(0,47)], 'hip')
H1 = C(62,  [(0,130),(14,126),(33,111,-3),(39,88),(32,64),(12,54),(0,53)], 'hip')
H2 = C(92,  [(0,121),(13,118),(32,105),(38,84),(29,64),(10,60),(0,60)], 'hip')
R  = C(110, [(0,108),(9,105),(19,96),(22,82),(16,72),(6,68),(0,67)], 'hip')
side = [BACK, BACK, HIDE, HIDE, DARK, DARK]; belly = [BACK, BACK, HIDE, HIDE, MUD, MUD]
def crest(a, b, up, lean, c1, c2):
    n = len(a); m = [(s.P[a[0]][i] + s.P[b[0]][i]) / 2 for i in range(3)]; p = s.v(0, m[1] + up, m[2] + lean, s.L[a[0]])
    for q in (1, n - 1): s.tri(a[0], a[q], p, c1); s.tri(a[q], b[q], p, c2 if q == 1 else c1); s.tri(b[q], b[0], p, c1)
for a, b, k, up, c in ((N0,N1,(),14,side),(N1,S1,(),20,side),(S1,S2,(3,4),24,side),(S2,V1,(),20,belly),(V1,M,(),15,belly),(M,V2,(),10,belly)):
    s.between(a, b, c, skip=(0,) + k); crest(a, b, up, 9, MANE, SEDGE if up > 14 else MANE)
s.between(V2, H1, side); s.between(H1, H2, side, skip=(3, 4)); s.between(H2, R, side)
s.part('tail', 'tail'); t = s.ring((0,95,114), 6, 7, 6, axis=(0,1,-.6), label='hip'); s.bridge(R, t, HIDE)
t2 = s.ring((0,79,122), 4, 4, 6, axis=(0,1,-.35)); t3 = s.ring((0,60,124), 3, 3, 6); t4 = s.ring((0,49,123), 6, 5, 6)
s.tube([t, t2, t3, t4], [HIDE, DARK, MANE], close=None); s.fan(t4, (0,32,125), MANE)
# sedge tufts: open blades rooted in the skin along the mane
s.part('sedge', 'chest')
for x, u, b, hgt, ln, c in ((8,150,-40,30,10,SEDGE2),(-9,151,-28,34,14,SEDGE),(7,150,-12,30,16,SEDGE),(-8,146,2,26,14,SEDGE2),(6,140,16,20,12,SEDGE)):
    base = s.pts([(x-4,u-5,b-4),(x+4,u-5,b-4),(x,u-5,b+6)]); s.fan(base, (x*1.6, u+hgt, b+ln), c)
s.part('head', 'head')
B = C(-103, [(0,121),(10,120),(21,110,2),(27,95),(24,76,3),(10,58),(0,54)], 'head')
E = C(-121, [(0,111),(8,110),(16,102),(20,89),(19,72),(9,59),(0,56)], 'head')
Z = C(-141, [(0,97),(6,96),(11,90),(13,81),(12,70),(6,60),(0,58)], 'head')
O = C(-157, [(0,92),(6,91),(10,85),(11,78),(9,70),(4,64),(0,63)], 'head')
D = C(-161, [(0,95),(8,94),(13,87),(14,78),(11,68),(5,62),(0,61)], 'head')
s.between(N0, B, [BACK, BACK, HIDE, HIDE, DARK, DARK], skip=(1,)); s.between(B, E, [BACK, BACK, HIDE, FACE, FACE, DARK], skip=(2,))
s.between(E, Z, [BACK, BACK, FACE, FACE, MANE, DARK]); s.between(Z, O, [HIDE, FACE, FACE, FACE, MANE, DARK]); s.between(O, D, SNOUT)
s.fan(D, (0,79,-162), [SNOUT, SNOUT, MANE, SNOUT, SNOUT, SNOUT, SNOUT, SNOUT, SNOUT, MANE, SNOUT, SNOUT])
for q in (1, -1):
    s.part('ear', 'head'); o = s.opening(q, [N0, B], 1)
    e = s.pts([(q*15,130,-90),(q*27,122,-86),(q*28,117,-96),(q*16,124,-100)]); s.bridge(o, e, HIDE); s.fan(e, (q*42,141,-76), [HIDE, SNOUT, DARK, HIDE])
    s.part('eye', 'head'); o = s.opening(q, [B, E], 2)
    br = s.pts([(q*22,107,-107),(q*18,102,-117),(q*20,96,-116),(q*24,99,-108)]); s.bridge(o, br, [HIDE, BACK, FACE, HIDE])
    m = s.pts([(q*21,104,-110),(q*20,99,-115)]); s.tri(br[0], br[1], br[2], EYE); s.tri(br[0], br[2], br[3], MANE)
    s.part('tusk', 'head'); a = s.ring((q*12,68,-139), 5, 5, 5, axis=(q*.8,.3,-.3)); b = s.ring((q*22,75,-146), 4, 4, 5, axis=(q*.3,1,-.2)); s.bridge(a, b, TUSK); s.cap(a, TUSK); s.fan(b, (q*23,101,-140), TUSK)
def leg(q, cuts, rows, hoof_b, names):
    s.part(names[0], names[0]); o = s.opening(q, cuts, 3, 2)
    r = [s.ring((q*x, u, b), rx, ry, 8, turn=22.5, label=names[j]) for x, u, b, rx, ry, j in rows]
    s.bridge(o, r[0], HIDE); s.tube(r, [HIDE, DARK, MUD, MUD, MUD], close=None)
    x = rows[-1][0]; a = s.ring((q*x, 9, hoof_b), 9, 10, 8, turn=22.5, label=names[2]); z = s.ring((q*x, 0, hoof_b - 4), 10, 12, 8, turn=22.5, label=names[2])
    s.bridge(r[-1], a, MUD); s.tube([a, z], HOOF)
R_ = Rig('sedgeback')          # 22 December, evening: a loin between hip and chest, so that the back can bend; the shape of the model is untouched
R_.joint('hip', None, (0,90,66)); R_.joint('loin', 'hip', (0,92,40)); R_.joint('chest', 'loin', (0,96,-4)); R_.joint('neck', 'chest', (0,96,-68)); R_.joint('head', 'neck', (0,96,-94)); R_.joint('tail', 'hip', (0,94,115))
legs = []
for q, n in ((1, 'L'), (-1, 'R')):
    f, b = [f'F{n}{i}' for i in range(3)], [f'H{n}{i}' for i in range(3)]
    leg(q, [S1, S2], [(41,58,-31,10,15,0),(35,49,-30,10,14,0),(33,33,-34,8,9,1),(33,19,-32,6,7,1)], -34, f)
    leg(q, [H1, H2], [(37,64,77,10,17,0),(34,53,68,11,16,0),(32,34,92,7,9,1),(32,19,88,6,7,1)], 85, b)
    R_.joint(f[0], 'chest', (q*36,88,-30)); R_.joint(f[1], f[0], (q*34,42,-27)); R_.joint(f[2], f[1], (q*33,13,-33))
    R_.joint(b[0], 'hip', (q*34,86,76)); R_.joint(b[1], b[0], (q*33,43,80)); R_.joint(b[2], b[1], (q*32,13,87))
    legs += [(f, (q*33,0,-38), None, -1), (b, (q*32,0,81), None, 1)]
s.shadow(66, 124, 4)
R_.pins(s); m = s.finish(R_.numbers()); m.save('model.bin')
S = math.sin; T = math.tau
BACKUP = 130                                             # the back's height, without the bristles
base = carriage(legs, BACKUP, 'heavy', pelvis='hip', neck=['neck'], head='head', tail=['tail'], low=.04)
g = gait(R_, legs, 32, 3.6, .58, 14, lambda u: more(base(u), {'neck': (-5, 0, 0)})); R_.sampled('walk', g, 32, 2); print('reach', round(g.reach, 3), 'half stance', g.half)
def stand(t, extra=lambda t: {}):
    p = dict(extra(t))
    for l, f, _, b in legs: R_.plant(p, l, f, f, b)
    return p
def idle(t):
    u = t/120; br = S(T*u*2)
    return {'chest.move': (0, .8*br, 0), 'hip.move': (0, -.8 - .6*br, 0), 'neck': (-7 + 3*S(T*u), 5*S(T*u+1) , 0), 'head': (3*S(T*u*2+.6), 3*S(T*u+1.5), 0), 'tail': (0, 14*S(T*u*2), 0)}
R_.sampled('idle', lambda t: stand(t, idle), 120, 6)
WAY_ = dict(kind='ram', k=.9, flex=1.8)          # a young bull's: up in front, head to one side, and through with the tusks (it was the bear's `maul` before)
A = strike(R_, legs, BACKUP, length=60, hit=36, pelvis='hip', between=['loin'], **WAY_, stand=stand(0, idle), neck=['neck'], head='head', tail=['tail'])          # it sinks, comes up off its fore feet, throws itself forward and tosses the tusks; steps back
def att(t):
    k = lambda *q: key(t, (0, 0), *q, (A.length, 0)); g, o, h = A.gather, A.top, A.hit
    return more(A(t), {'neck': (k((o - 6, -8), (h - 4, -14), (h + 1, 18), (h + 9, 2)), k((o, 14), (h - 3, 16), (h + 3, -20), (h + 10, 4)), 0), 'head': (k((o - 6, -12), (h - 4, -16), (h + 2, 24), (h + 10, -6)), k((o, 10), (h - 2, 12), (h + 4, -18), (h + 11, 8)), k((o, 8), (h - 2, 14), (h + 4, -20), (h + 12, 8)))})
R_.clip('attack', A.length, {t: att(t) for t in A.times}, hold=A.hold, ease='hold', priority=6); print('attack: hits', A.hit, 'reach', round(A.reach, 3), A.worst)
# the death: head up, a stagger, and over on its flank like the boar it is (no fade: the skin has no face labels for it)
D = fall(R_, s, legs, [], BACKUP, 'side', side=1, pelvis='hip', neck=['neck'], head='head', tail=['tail'], stand=stand(0, idle))
R_.clip('death', D.length, {t: D(t) for t in D.times}, hold=D.hold, ease='hold', priority=10, loop_frames=1); print('death', D.up, D.down, D.rest, D.found)
from osrskit.onto import strut          # 22 December, evening: a real walker's hips, chest and head under the walk; the feet on the floor as they were
print(strut(R_, s, 'walk', 'bear', BACKUP, pelvis='hip', between=['loin'], neck=['neck'], head='head', limbs=[l[0] for l in legs], k=1.3, flex=1.6, lift=1.8, hang=dict(tail=12)))
R_.write('clips')
