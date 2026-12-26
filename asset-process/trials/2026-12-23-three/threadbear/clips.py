"""Nothing holds it up but itself: it stands on two flat fore paws, the rest trails. It rears up like a page, all claws, and falls on you full length."""
import sys, math, numpy as np; sys.path.insert(0, '.')
from osrskit.rig import more, key
import rig as RIG
from build import s
R = RIG.rig(); S, C, T = math.sin, math.cos, math.tau; LINKS = ('pelvis','mid','loin','chest','neck','head'); SPINE = ['mid','loin','chest','neck']
FP, HP = (146,8,-104), (142,8,146)
def pose(a, fore, hind=((0,0,0,0),(0,0,0,0)), z=0., y=0., yaw=(0,0,0,0,0,0), roll=0., jaw=-8., ears=0., x=0., rump=0., pole=(.7,1,.1), lift=True):
    """a: turns of the six links, + is up in front. fore, hind: each paw (out, up, back, tip) from where it rests."""
    p = {j: (v, w, 0) for j, v, w in zip(LINKS, a, yaw)}; p['chest'] = (a[3], yaw[3], roll); p['pelvis.move'] = (x, y, z); p['jaw'] = (jaw, 0, 0); p['rump'] = (rump - a[0], 0, 0)
    if lift: p['pelvis.move'] = (x, y + max(0, 3 - R.low(p, s, ['pelvis','mid','loin','chest'])), z)
    for q, N, f, h in ((1,'L',fore[0],hind[0]),(-1,'R',fore[1],hind[1])):
        for A, F, w, pl in (('F',FP,f,pole),('H',HP,h,(.3,1,0))):
            at = (q*(F[0]+w[0]), F[1]+w[1], F[2]+w[2]); arm = tuple(f'{A}{N}{k}' for k in (0,1,2))
            if A == 'H':                                          # laid by the least turn: `reach` rolled the hind flaps onto their edge, 25 units into the floor
                piv = [np.array(R.J[j]['pivot'], float) for j in arm]; S0 = R.world(p, arm[0]); v = np.array(at) - S0; k = np.linalg.norm(piv[1]-piv[0])/(np.linalg.norm(piv[1]-piv[0])+np.linalg.norm(piv[2]-piv[1])); E = S0 + v*k; E[1] = max(E[1], 9) + max(0, 92 - np.linalg.norm(v))*.45
                R.aim(p, arm[0], piv[1]-piv[0], E-S0); R.put(p, arm[1], E); R.aim(p, arm[1], piv[2]-piv[1], np.array(at)-E)
            else: R.reach(p, arm, at, pole=(q*pl[0],pl[1],pl[2]))
            R.put(p, arm[2], at, (w[3], 0, 0))
        p['ear'+N] = (0, 0, -q*ears)
    lo = R.low(p, s, ['head','jaw']); up = max(0, 2-lo); p['neck.move'] = (0, up, 0) if up else (0, 0, 0)
    return p
I = 180; ST = (-2, 8, 18, 14, -12, -20)
def idle(t):
    b = S(T*t/90); y = key(t,(0,0),(40,0),(50,18),(86,14),(98,-12),(136,-10),(148,0),(I,0)); d = [ST[0], ST[1]+1.2*b, ST[2]+1.6*b, ST[3]+1.2*S(T*t/90-.5), ST[4]-.8*b, ST[5]-1.4*b]; w = .5*S(T*t/90-1.6)
    return pose(d, ((-14,0,-14,0),(-14,0,-14,0)), z=0, yaw=(0,0,y*.15,y*.2,y*.35,y*.6), roll=y*.12, jaw=-9-3*b, ears=6*key(t,(0,0),(96,0),(99,1),(104,0),(I,0)), rump=2*w)
W = 40
def walk(t):
    u = t/W; du = .6; half = 4.0*W*du/2
    def foot(v, up):
        v %= 1
        if v < du: return (0, 0, -half + 2*half*v/du, 0)
        w = (v-du)/(1-du); e = w*w*(3-2*w); return (-10*S(math.pi*w), up*S(math.pi*w), half - 2*half*e, 26*S(math.pi*w))
    f = [foot(u, 34), foot(u+.5, 34)]; h = [foot(u+.58, 22), foot(u+.08, 22)]; c2 = lambda o: C(2*T*(u-o)); sw = S(T*(u-.05))
    F = [(-30+a, b, c*.8-10, d) for a, b, c, d in f]; H = [(a, b, c*.8+0, d) for a, b, c, d in h]
    F = [(a, b, c/.8 if False else c, d) for a, b, c, d in F]
    F = [(-14+g[0], g[1], g[2]-12, g[3]) for g in f]; H = [(g[0]-4, g[1], g[2]-6, g[3]) for g in h]
    # a hump runs through the hide from behind to the front, once for each pair of paws
    hump = lambda o: 9*C(2*T*(u-o)); a = (-7+hump(.0), 6-hump(.0)*1.4+hump(.12), 17+hump(.24), 15+hump(.34)*.6, -13-hump(.36)*.7, -18-hump(.44)*.6)
    return pose(a, F, H, y=3+3*c2(.1), yaw=(-9*sw, 5*sw, 7*sw, 6*sw, -5*sw, -5*sw), roll=6*sw, x=5*sw, jaw=-10-4*c2(.3), rump=8*S(2*T*u))
def curve(t, *k): return tuple(key(t, *[(c, v[i]) for c, v in k]) for i in range(len(k[0][1])))
A_ = 70; UP = (6, 34, 36, 28, -30, -44)
def attack(t):
    # drawn together and low; up like a page, claws out; down on you full length, and the blow runs back through the hide; bites and shakes; drags itself home paw by paw
    i0 = ST; a = curve(t, (0,i0),(8,(-4,8,-12,-4,6,10)),(14,(2,20,20,18,-14,-20)),(20,UP),(28,(10,40,38,30,-16,-30)),(34,(0,2,-3,-2,4,-6)),(38,(-6,20,-8,-2,2,2)),(42,(12,-10,2,4,2,6)),(47,(2,24,-12,-10,0,4)),(54,(8,46,-18,-40,-2,14)),(60,(2,18,14,2,-10,-14)),(65,(-4,6,22,18,-14,-22)),(A_,i0))
    z = key(t,(0,0),(8,30),(20,14),(28,2),(34,-86),(40,-94),(47,-80),(54,-46),(62,-14),(A_,0)); R0 = (-14,0,-14,0); HIT = (-10,0,-118,0)
    def paw(o, away, b): return curve(t, (0,R0),(8,(2,0,16,0)),(13+o,(-6,44+o*8,10,44)),(20+o,(-26-o*3,142+o*7,30,82+o*4)),(26+o,(-34+o*7,166-o*14,-14+o*8,104-o*8)),(34-(2 if o else 0),HIT),(away,HIT),(away+4,(-18,30,-62,26)),(away+8,b),(A_,R0))
    def hind(o, away): return curve(t, (0,(0,0,0,0)),(28,(0,0,0,0)),(34,(0,14,-64,-10)),(38+o,(0,4,-84,0)),(42+o,(0,38,-84,-34)),(46+o,(0,0,-84,0)),(away,(0,0,-84,0)),(away+4,(0,20,-38,20)),(away+8,(0,0,0,0)),(A_,(0,0,0,0)))
    sh = key(t,(0,0),(36,0),(39,13),(43,-13),(47,10),(51,0),(A_,0))
    return pose(a, (paw(0,46,R0), paw(4,51,R0)), (hind(0,52), hind(2,57)), z=z, jaw=key(t,(0,-9),(8,-4),(20,-34),(30,-42),(34,-4),(48,-3),(58,-10),(A_,-9)), yaw=(key(t,(0,0),(50,0),(55,7),(62,-5),(A_,0)),0,key(t,(0,0),(50,0),(55,-6),(62,5),(A_,0)),key(t,(0,0),(20,8),(34,-4),(A_,0)),sh*.5,sh), roll=key(t,(0,0),(20,-13),(28,12),(34,0),(A_,0)), ears=key(t,(0,0),(8,-20),(34,14),(A_,0)), rump=key(t,(0,0),(34,0),(38,8),(43,-34),(48,6),(52,0),(A_,0)), pole=(.7,1,key(t,(0,.1),(8,.1),(20,.6),(34,.1),(A_,.1))))
M = 40
def defend(t):
    k = lambda *q: key(t,(0,0),*q,(M,0)); a = [i+j for i, j in zip(ST, (k((6,-6),(14,3)), k((6,16),(14,-8),(22,4)), k((5,14),(13,-14),(22,3)), k((4,12),(12,-16),(22,4)), k((4,18),(12,-8)), k((4,22),(12,-12),(20,4))))]
    f = (k((4,0),(8,-22),(20,-10)), k((6,34),(13,0)), k((6,34),(13,22),(24,22),(32,0)), k((6,40),(13,0))); return pose(a, ((-14+f[0],f[1],-14+f[2],f[3]),(-14+f[0]*.6,k((8,22),(15,0)),-14+f[2]*.8,k((8,26),(15,0)))), z=k((6,20),(20,12)), yaw=(0,0,k((6,8)),k((6,10)),k((6,8)),k((7,12))), jaw=-9+k((5,-20)), ears=k((5,-24)), rump=k((8,-16),(16,6)))
D = 124
def death(t):
    a = curve(t,(0,ST),(10,(2,20,28,24,-6,14)),(17,(4,24,30,26,6,22)),(29,(0,0,-1,-1,2,4)),(33,(0,6,2,2,2,10)),(38,(0,0,0,0,0,-1)),(D,(0,0,0,0,0,-1)))
    f = curve(t,(0,(-14,0,-14,0)),(6,(-14,0,-14,0)),(17,(-10,104,20,60)),(29,(0,0,0,0)),(D,(0,0,0,0))); g = curve(max(0,t-1.5),(0,(-14,0,-14,0)),(6,(-14,0,-14,0)),(17,(-6,92,26,60)),(30,(2,0,4,0)),(D,(2,0,4,0)))
    p = pose(a, (f, g), z=key(t,(0,0),(17,16),(29,-14),(D,-14)), jaw=key(t,(0,-9),(12,-30),(30,-30),(36,-6),(D,-6)), yaw=(0,0,0,key(t,(0,0),(17,-8),(29,0),(D,0)),0,key(t,(0,0),(17,14),(33,6),(D,6))), ears=key(t,(0,0),(10,-26),(38,-10),(D,-10)), rump=key(t,(0,0),(28,0),(32,-22),(38,0),(D,0)))
    return more(p, {'body.fade': key(t,(D-34,0),(D-4,1))})
R.sampled('idle', idle, I, 5); R.sampled('walk', walk, W, 2)
def clip(n, f, L, hold, **k): t = [0]; [t.append(t[-1]+x) for x in hold]; assert t[-1] == L, (n, t[-1]); R.clip(n, L, {x: f(x) for x in t}, hold=hold, ease='hold', **k)
clip('attack', attack, A_, [4,4,3,3,3,3,4,4,2,2,2,2,2,2,2,3,2,3,2,2,4,3,3,3,3], priority=6); clip('defend', defend, M, [2]*20, priority=5)
clip('death', death, D, [3,3,4,4,3,3,2,2,2,3,2,2,2,3,4,8,19,19,4,4,4,4,4,4,4,4,2,2], priority=10, loop_frames=1); R.write('clips')
