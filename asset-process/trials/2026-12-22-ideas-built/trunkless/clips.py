"""He walks as if the rest of him were there: hips and thighs nobody sees (`giant`) carry the two stone legs, two-bone reckoning from a hip 950 up. Every clip says only where those hips and the two feet are."""
import math, sys
sys.path.insert(0, '.')
import numpy as np
from osrskit.rig import more, key
import rig as RIG
from build import s
R = RIG.rig(); S, C, T = math.sin, math.cos, math.tau; X = RIG.X; ANK = RIG.ANK
SHIN, THIGH, HIP, HX = 400., 440., 944., 104.
def giant(hip, L, F, top=0., yaw=0.):
    """hip: (x, up, back) against standing. L, F (left, right foot): (x out, up, back, tip: + toes up, heel stays; - heel up on the toes, turn out). -> pose"""
    p = {}
    for q, N, (dx, up, dz, tip, out) in ((1,'L',L),(-1,'R',F)):
        a = math.radians(tip); r = 0.
        if tip < 0:                                                          # on the ball of the foot: the heel and the ankle go up, the toes stay flat
            lift = 128*S(-a); r = 128*(1-C(a)); p['toes'+N] = (-tip, 0, 0)
            fx, fu, fz = dx, up + lift + 10*(1-C(a)), dz - r - 10*S(-a)*0
        else: fx, fu, fz = dx, up + 60*S(a)*0 + 84*S(a)*.55, dz; p['toes'+N] = (key(tip,(0,0),(30,8)), 0, 0)
        p['foot'+N+'.move'] = (q*fx, fu, fz); p['foot'+N] = (tip, -q*out, 0)
        ank = np.array((q*(X+fx), fu + ANK*C(a), fz + 20 - ANK*S(-a)*-1*1.0 - 6)); h = np.array((q*HX + hip[0] + 0., HIP + hip[1], hip[2] + yaw*q))
        v = h - ank; d = min(float(np.linalg.norm(v)), SHIN + THIGH - 1); u = v/np.linalg.norm(v); c = (SHIN**2 + d*d - THIGH**2)/(2*SHIN*d); fwd = np.array((0,0,-1.)); fwd = fwd - u*(fwd@u); fwd /= np.linalg.norm(fwd)
        k = u*c + fwd*math.sqrt(max(0, 1-c*c)); pitch = math.degrees(math.atan2(k[2], k[1])); roll = math.degrees(math.asin(k[0]))
        p['shin'+N] = (pitch - tip, q*out*.6, -roll)
    return p
W = 84; ST = 128*W/30/4*.5*2/2
def walk(t):
    u = t/W; reach = 118.
    def foot(v):
        v %= 1; du = .62
        if v < du:
            w = v/du; z = -reach + 2*reach*w; tip = key(w,(0,16),(.12,0),(.68,0),(1,-34)); return (0, 0, z, tip, 4)
        w = (v-du)/(1-du); e = w*w*(3-2*w); z = reach - 2*reach*e; up = 92*S(math.pi*min(1,w*1.06))**1.2 if w < .94 else 0; return (6*S(math.pi*w), max(0,up), z, key(w,(0,-34),(.35,-16),(.75,18),(1,16)), 4)
    a, b = foot(u), foot(u+.5); side = 46*S(T*(u-.05)); bob = 16*C(2*T*(u-.31)) ; return giant((side, -34 + bob, -20), a, b, yaw=-34*C(T*u))
I = 200
def idle(t):
    x = key(t,(0,24),(70,30),(100,-24),(166,-30),(I,24)); L = key(t,(0,0),(96,0),(106,-11),(150,-12),(164,0),(I,0)); tr = key(t,(0,0),(30,0),(40,13),(50,2),(56,11),(66,0),(I,0))
    p = giant((x, -10 - 5*S(2*T*t/I), 10*S(T*t/I+1)), (0,0,0,L,6), (0,0,0,-9*key(t,(0,1),(8,.3),(14,0),(84,0),(110,0),(172,0),(190,1),(I,1)),6)); f = p['toesR']; p['toesR'] = (f[0]+tr, 0, 0); return p
N_ = 72
def attack(t):
    # sits back over the left leg, the right one is drawn up knee high, hangs, and comes down on you flat; the weight goes after it; grinds; steps back
    g, top, hit = 16, 30, 37
    up = key(t,(0,0),(g,96),(top,250),(top+3,238),(hit,0),(56,0),(62,58),(68,0),(N_,0)); z = key(t,(0,0),(g,46),(top,-120),(hit,-168),(54,-168),(63,-84),(68,0),(N_,0)); tip = key(t,(0,0),(6,-22),(g,-30),(top,26),(hit-1,14),(hit+1,0),(hit+5,0),(52,0),(56,-26),(66,10),(68,0),(N_,0))
    hx = key(t,(0,24),(g,74),(top,82),(hit,-10),(48,-44),(58,40),(N_,24)); hz = key(t,(0,0),(g,64),(top,86),(hit,-96),(hit+7,-118),(54,-76),(65,22),(N_,0)); hy = key(t,(0,-10),(g,-46),(top,14),(hit,-70),(hit+4,-128),(hit+8,-112),(hit+12,-122),(56,-40),(N_,-10))
    l = key(t,(0,0),(g,0),(top-4,-6),(top,-9),(hit,-12),(hit+8,-15),(56,-6),(62,0),(N_,0)); hop = key(t,(0,0),(hit,0),(hit+3,14),(hit+6,0),(N_,0)); grind = key(t,(0,0),(hit+6,0),(hit+10,16),(hit+15,-10),(56,0),(N_,0))
    return giant((hx,hy,hz), (0, hop, 0, l, 6), (key(t,(0,0),(top,-20),(hit,-34),(54,-34),(66,0),(N_,0)), max(0,up), z, tip, 6+grind))
M = 48
def defend(t):
    b = key(t,(0,0),(6,1),(13,.8),(28,-.2),(M,0)); up = key(t,(0,0),(5,0),(11,40),(17,0),(M,0)); z = key(t,(0,0),(5,0),(17,74),(28,74),(M,0)); up2 = key(t,(0,0),(29,0),(36,34),(43,0),(M,0))
    return giant((24 + 40*b, -10 - 46*key(t,(0,0),(7,.4),(18,1),(30,.2),(M,0)), 96*b), (0, 0, 0, key(t,(0,0),(6,22),(14,14),(22,-14),(32,0),(M,0)), 6), (0, up+up2, z, key(t,(0,-8),(6,16),(12,-20),(18,0),(30,-22),(42,8),(M,-8)), 6))
J = 96
def jump(t):
    # both knees bend; he goes up with both feet and comes down with both, further on; sinks in, comes up; walks the two steps back
    a, o, d = 22, 31, 52; fly = max(0., min(1., (t-o)/(d-o))); up = 300*4*fly*(1-fly)*(1 if o < t < d else 0); z = -190*key(t,(0,0),(o,0),(d,1),(66,1),(J,1),f=lambda e:e)
    bx = lambda t0: (key(t,(0,0),(t0,0),(t0+13,1),(J,1)), 56*key(t,(0,0),(t0,0),(t0+7,1),(t0+13,0),(J,0)))
    (r, ru), (l, lu) = bx(68), bx(81); tip = key(t,(0,0),(a,0),(o,-40),(o+5,-46),(o+13,20),(d-1,14),(d+1,0),(J,0))
    hy = key(t,(0,-10),(a,-190),(o,16),(o+3,-20),(o+10,-170),(d-2,-30),(d+5,-210),(d+16,-60),(J,-10)); hz = key(t,(0,0),(a,54),(o,-60),(o+9,30),(d,-10),(d+6,30),(d+16,0),(J,0))
    w = lambda k, n: key(t,(0,0),(n,0),(n+3,-18),(n+9,10),(n+13,0),(J,0)); mid = z*(1-(r+l)/2)
    hx = key(t,(0,24),(a,0),(66,0),(74,54),(82,-10),(88,-40),(J,24)); return giant((hx, hy+up, hz+mid), (0, up+lu, z*(1-l), tip + w(l,81), 6), (0, up+ru, z*(1-r), tip + w(r,68) , 6))
# ---- the fall: no hips now, each leg for itself
D = 190
def death(t):
    p = {}; e2 = lambda a, b: max(0., min(1., (t-a)/(b-a)))
    # left: struck, rocks back on its heel, forward, and over backwards and outwards, slow and then fast
    a = key(t,(0,0),(8,9),(20,-7),(30,2)) if t < 30 else 2 + 86*e2(30,62)**2.4; a += -6*key(t,(62,0),(67,1),(72,0),(75,.25),(78,0),(D,0)) if t > 62 else 0
    side = 24*e2(30,62)**2; p['footL'] = (a, 0, 0); p['shinL'] = (key(t,(0,0),(8,5),(20,-6),(30,0),(D,0)), 0, 0); p['toesL'] = (key(t,(0,0),(20,10),(30,0),(D,0)),0,0); p['footL'] = (a, -side, 0)
    p['footL.move'] = (0,0,0)
    # right: stands alone, turns on its heel a little as if looking, then forward; the crack opens as it strikes and the upper part rolls away
    b = key(t,(0,0),(9,7),(22,-9),(34,3),(60,3),(66,-3),(74,0),(88,0)) if t < 88 else -84*e2(88,124)**2.6; b += 4*key(t,(124,0),(129,1),(134,0),(D,0)) if t > 124 else 0
    p['footR'] = (0, 0, 0); f = min(0, b); p['shinR'] = (b if b > 0 else b*.36 if t < 88 else 0, 0, 0)
    if t >= 88: tip = -84*e2(88,124)**2.6 + (4*key(t,(124,0),(129,1),(134,0),(D,0)) if t > 124 else 0); more_ = -26*key(t,(0,0),(121,0),(131,1),(134,.9),(137,1),(D,1)); p['footR'] = (tip*.62 + more_*.4, 0, 0); p['shinR'] = (tip*.38 + more_*.6, 0, 0); p['toesR'] = (key(t,(0,0),(88,0),(108,40),(118,20),(D,16)), 0, 0)
    roll = 74*(1-(1-e2(125,158))**2); br = key(t,(0,0),(118,0),(126,1),(D,1)); p['topR'] = (-9*br, 0, 0)
    p['mid.move'] = (0,0,0); put(p, 'L', key(t,(0,0),(30,0),(62,34),(D,34)), key(t,(0,0),(30,0),(62,-20),(D,-20)), 7*key(t,(0,0),(62,0),(67,1),(72,0),(D,0)))
    put(p, 'R', key(t,(0,0),(D,0)), key(t,(0,0),(88,0),(124,60),(D,60)), 6*key(t,(0,0),(124,0),(129,1),(134,0),(D,0)))
    if t > 118: part(p, br, roll)
    p['stone.fade'] = key(t,(0,0),(D-24,0),(D-4,1)); return p
def put(p, N, x, z, hop):
    js = ['foot'+N,'shin'+N,'toes'+N]; p['foot'+N+'.move'] = (x,0,z); p['foot'+N+'.move'] = (x, hop - R.low(p, s, js), z)
def part(p, br, roll):
    """the broken-off end: slides on along the ground, turning over"""
    p['topR.move'] = (0,0,0); p['topR'] = (-9*br, roll, roll*.25); lo = R.low(p, s, 'topR'); M, _ = R.frame(p, 'shinR'); w = np.array((-roll*1.1, -lo, -roll*.9 - 16*br)); p['topR.move'] = tuple(float(x) for x in M.T @ w)
R.sampled('idle', idle, I, 5); R.sampled('walk', walk, W, 3)
R.clip('attack', N_, {t: attack(t) for t in range(N_+1)}, hold=[4,4,4,4,4,4,3,3,3,2,2,3,3,4,4,4,4,4,4,5], ease='hold', priority=6)
R.clip('defend', M, {t: defend(t) for t in range(M+1)}, hold=[3]*16, ease='hold', priority=5); R.clip('jump', J, {t: jump(t) for t in range(J+1)}, hold=[3]*32, ease='hold', priority=6)
H = [4]*8+[3]*10+[4]*7+[3]*15+[4]*7+[4]*6+[3]; assert sum(H) == D, sum(H); R.clip('death', D, {t: death(t) for t in range(D+1)}, hold=H, ease='hold', priority=10, loop_frames=1)
R.write('clips')
