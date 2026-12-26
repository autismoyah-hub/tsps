"""How the pike moves, out of the water: everything hangs on where the nine pieces of its back point (spine.lay). Its warnings are a pike's own: before it strikes it draws back into an S and is dead still.
Warnings are clips of their own, whole ticks long (30 cycles); the blow lands 8 cycles into the clip after it."""
import math, numpy as np, os
from osrskit.rig import key, more, rot, ease
import spine as SP
from spine import A0, P0, N
sin, cos, tau = math.sin, math.cos, math.tau
A0 = np.array(A0); A0[:4,1] = (-16,-12,-2,6); DIP = -38          # how deep he lies in the hole he has made: his belly in the water, the tail over the broken edge
BIG = bool(os.environ.get('BIG')); SMALL = 148/208          # the sizes of the two definitions
def mix(t, *K):
    """angle lists through time, eased"""
    if t <= K[0][0]: return np.array(K[0][1], float)
    for (a, x), (b, y) in zip(K, K[1:]):
        if t <= b: w = ease((t-a)/(b-a)); return np.array(x, float)*(1-w)+np.array(y, float)*w
    return np.array(K[-1][1], float)
def D(yaw, pitch): return np.stack((yaw, pitch), 1).astype(float)
#          t4  t3  t2  t1 root  c1  c2 neck head
COIL = D([-70,-44, 14, 66, 96, 84, 14,-52,  0], [-16,-12, -2,  5, 12, 18, 22, 14, -5])          # drawn back into an S along the floor, the head low before its own shoulders
LONG = D([-10,  4, 12, 14,  8,  4,  0,  0,  0], [ 4,  8, 10, 12, 14, 14,  8,  2, -4])          # shot out along the floor
GULP = D([-41,  2, 37, 46, 28, 12, -2, -6,  0], [-14,-10,  0, 11, 34, 62, 80, 78, 34])          # head up, throat full
TALL = D([-70,-40,-20, -8,  0,  0,  0,  0,  0], [ 4, 24, 60, 82, 90, 90, 88, 84, 60])          # it stands on its tail
LEAN = D([-60,-30,-12, -4,  0,  0,  0,  0,  0], [ 6, 20, 44, 60, 66, 66, 64, 60, 40])
FLAT = D([ -4,  0,  2,  2,  0,  0,  0,  0,  0], [ 0,  0,  1,  1,  0,  0,  0,  0, -2])          # full length on the boards
LOWB = D([-34,  0, 30, 40, 26, 12,  0, -6,  0], [-58,-54,-38,-18, -4,  2,  8, 12, -4])          # chin down, tail up: it beats the boards
LOWD = D([-34,  0, 30, 40, 26, 12,  0, -6,  0], [-16,-10, -4,  2,  4,  8, 14, 16, -2])
FOOT = {'L': np.array((88.,52,-104)), 'R': np.array((-96.,52,-104))}
TABLE = .5/(148/128)          # as long as the table: 380 units
def flops(t, k): A = np.zeros((9,2)); A[0:4,1] = -40*k*max(0,sin(t*.42)); A[7:,1] = 14*k*max(0,sin(t*.42+2)); return A
def animate(R, s, write=True, dip=DIP):
    animate.dip = dip
    R.skin = s; J = R.J; parts = ['b0','b1','b2','b3','b4']; [R.fade(n, [k+1]) for k, n in enumerate(parts)]
    def fins(p, plant=1., foot=None, spread=0., flap=0.):
        """the breast fins: planted where they stand (plant 1), or carried along with the body, spread and flapping"""
        for q, S in ((1,'L'),(-1,'R')):
            c, b = np.array(J['pec'+S]['pivot'], float), np.array(J['pecb'+S]['pivot'], float); at = R.world(p, 'pec'+S); M = R.frame(p, 'c2')[0]; w = (foot or FOOT)[S]
            v0 = (b-c)/np.linalg.norm(b-c); free = M @ rot(0,0,q*(-30*spread+flap)) @ v0; to = np.array(w) - at; L = np.linalg.norm(to); v = to/L*plant + free*(1-plant); v /= np.linalg.norm(v)
            a = np.cross(v0, v); c_ = float(v0@v); K = np.array(((0,-a[2],a[1]),(a[2],0,-a[0]),(-a[1],a[0],0))); Q = np.eye(3)+K+K@K/(1+c_) if c_ > -.98 else np.eye(3)
            R.put(p, 'pec'+S, at, Q); e = at + v*(L*plant + np.linalg.norm(b-c)*(1-plant)); R.put(p, 'pecb'+S, e, np.eye(3)*plant + Q*(1-plant) if plant in (0,1) else ortho(np.eye(3)*plant+Q*(1-plant)))
    def ortho(M): u, _, v = np.linalg.svd(M); return u@v
    class S: rec, force, A = False, None, None
    PER = np.array((30,26,21,16,11,8,7,7,10.)); DMP = np.array((.27,.3,.34,.42,.6,.75,.8,.75,.42))          # how each piece of the back follows what it is told: the tail late and with an after-swing, the front at once
    def springs(f, L, settle=14):
        """the angles of f(0..L), run through the springs; they are at rest when it begins, and brought back to what was asked in the last cycles"""
        S.rec = True; T = [];
        for t in range(L): f(t); T.append(S.A)
        S.rec = False; T = np.array(T); x, v = T[0].copy(), np.zeros((9,2)); om = (tau/PER)[:,None]; out = []
        for i, y in enumerate(T):
            for _ in range(2): v += (om*om*(y-x) - 2*DMP[:,None]*om*v)*.5; x = x + v*.5
            w = min(1, (L-1-i)/settle) if settle else 1; out.append(y + (x-y)*w)
        return out
    def told(f, X): 
        def g(t): S.force = X[min(int(t), len(X)-1)]; p = f(t); S.force = None; return p
        return g
    def pair(warn, blow, W, L, name, prio=7, W_=None):
        """the warning and the blow as one movement, cut in two where the server changes clips"""
        X = springs(lambda t: warn(t) if t < W else blow(t-W), W+L); every_ = list(range(0, W, 3)); fine_ = [*range(0, 18, 2), *range(18, L, 3)]; a, b = told(warn, X), told(blow, X[W:])
        R.clip(name+'_warn', W, {t: a(t) for t in every_}, hold=[3]*len(every_), ease='hold', priority=prio); R.clip(name, L, {t: b(t) for t in fine_}, hold=[n-m for m, n in zip(fine_, fine_[1:]+[L])], ease='hold', priority=prio)
    def steps(t, *K, lift=36):
        """a fin set down again: K (from, to, z before, z after); in between it stands"""
        z, y = K[0][2], 0
        for a, b, z0, z1 in K:
            if t >= a: w = ease(min(1,(t-a)/(b-a))); z = z0+(z1-z0)*w; y = lift*sin(math.pi*min(1,(t-a)/(b-a)))
        return np.array((0, y, z))
    THROAT = [((0,-74),'c1'),((0,-76),'c2'),((0,-66),'neck'),((0,-20),'head')]
    def cargo(p, u):
        """what comes up its throat: a lump under the skin, u from 0 (the breast) to 1 (the root of the tongue)"""
        p['cargo.scale'] = (.02,)*3
        if u is None or not 0 <= u <= 1: return
        k = min(2.999, u*3); i = int(k); f = k-i; Q = [];
        for (o, j) in THROAT[i:i+2]: M, tt = R.frame(p, j); Q.append(M @ (np.array(J[j]['pivot'], float)+SP.F0[N.index(j)][:,1]*o[1]) + tt)
        M = R.frame(p, THROAT[i][1])[0]; R.put(p, 'cargo', Q[0]*(1-f)+Q[1]*f, M); s_ = 1.2*sin(math.pi*min(1,u*1.15+.06))**.5 if u < .82 else max(.02,(1-u)*4); p['cargo.scale'] = (s_, s_*.8, s_)
    LOW = N + ['jaw','tail2','dorsal','anal']
    def body(A, root=(0,0,0), lift=None, jaw=0., gill=0., plant=1., tail=0., wag=0., spread=0., flap=0., foot=None, dors=0., free=None, roll=None, line=(0,0,0), fade=None, size=1., pad=None, lump=None):
        """A: the nine angles. root: how far its middle is off its place. lift: None = lies on the floor by its own weight; a number = that far off it."""
        pad = animate.dip if pad is None else pad
        if S.rec: S.A = np.array(A, float).copy(); return {}
        A = np.array(A if S.force is None else S.force, float).copy(); A[0,0] += wag; A[1,0] += wag*.6; A[2,0] += wag*.3; P = P0[4] + np.array(root, float)
        p = SP.lay(R, A, P=P, floor=(pad if lift is None else pad+lift), skin=s, roll=roll) if free is None else SP.lay(R, A, P=P, roll=roll)
        p['tail2'] = (0, tail, 0); p['jaw'] = (-jaw, 0, 0); p['gillL'] = (0, -gill, 0); p['gillR'] = (0, gill, 0); p['dorsal'] = (dors, 0, 0); p['anal'] = (dors*.4, 0, 0); fins(p, plant, foot, spread, flap); R.plumb(p, 'line', line)
        cargo(p, lump)
        if size != 1: p['base.scale'] = (size,)*3
        if fade:
            for n, v in zip(parts, fade): p[n+'.fade'] = v
        return p
    def still(t): u = t/150; b = sin(tau*u); return b, sin(tau*u-1.1)
    # ---------------------------------------------------------------- it gasps: jaw and gill plates open and shut, twice as long shut as open
    def gasp(t, per=50., k=1.): x = (t % per)/per; return k*(key(x, (0,0), (.18,1), (.34,.85), (.56,0), (1,0)))
    def breathe(t):
        b, c = still(t); A = A0.copy(); A[:,1] += np.array([0,0,0,0,1.2,2.2,2.6,2,0])*b; A[:,0] += np.array([0,0,1,2,2,2,2,3,5])*c; return A
    def idle(t):
        b, c = still(t); g = gasp(t); fl = key(t, (92,0), (102,1), (108,-.35), (116,0)) if 92 < t < 116 else 0; return body(breathe(t), jaw=4+13*g, gill=3+15*gasp(t-7), wag=9*sin(tau*t/75), tail=8*sin(tau*t/75-1), dors=3*c+12*fl, line=(6*c, 0, 7*b))
    R.sampled('idle', idle, 150, 3); R.sampled('walk', idle, 150, 3)
    I0 = idle(0); start = breathe(0); once = lambda name, f, T, L, prio=7, **kw: R.clip(name, L, {t: f(t) for t in T}, hold=[b-a for a, b in zip(T, T[1:]+[L])], ease='hold', priority=prio, **kw)
    every = lambda L, h=3: list(range(0, L, h))
    fine = lambda L, n=18: [*range(0, n, 2), *range(n, L, 3)]
    # ---------------------------------------------------------------- the snap
    FWD = (0,0,-96)
    def snap_warn(t):
        k = key(t, (0,0), (26,1.12), (34,1), (120,1)); A = start*(1-k)+COIL*k; sh = .5*sin(t*1.3)*(1 if t > 90 else 0)
        A[5:,0] += sh*1.5; return body(A, root=(0,0,64*k), jaw=4*(1-k)+1*k, gill=3*(1-k), dors=-20*k, wag=(5*sin(t*.42) if t > 40 else 0), foot={'L': FOOT['L']+(6*k,0,40*k), 'R': FOOT['R']-(6*k,0,-40*k)}, line=(12*sin(t*.18)*max(0,1-t/70),0,0))
    def snap(t):
        A = mix(t, (0,COIL), (7,LONG), (24,LONG), (50,(LONG+start)/2+D([0]*9,[0,0,0,0,4,8,10,8,6])), (70,start), (84,start)); sk = key(t, (11,0), (15,1), (26,1), (38,0)) if 11 < t < 38 else 0; A[7:,0] += 30*sk*sin((t-11)*.72); A[5:7,0] += 16*sk*sin((t-13)*.72); A[2:5,0] -= 10*sk*sin((t-15)*.72)
        rec = key(t,(8,0),(12,1),(20,0)) if 8 < t < 20 else 0; A[0:3,1] -= 30*rec; A[8,1] -= 14*rec
        z = key(t, (0,64), (7,-200), (12,-186), (28,-190), (46,-96), (54,-84), (72,0)); far = -178; fl = steps(t, (0,6,40,far), (32,42,far,-66), (54,64,-66,0)); fr = steps(t, (0,6,40,far), (42,52,far,0)); air = 1-key(t,(0,1),(3,0)) if t < 8 else 0
        A[0:3,0] += np.array([44,30,14])*(key(t,(0,0),(5,-1),(15,1.2),(26,-.5),(38,0)) if t < 38 else 0); hop = key(t,(1,0),(4,44),(8,0)) if t < 8 else key(t,(36,0),(42,20),(48,0),(58,0),(63,16),(68,0)) if t > 36 else 9*abs(sk*sin((t-11)*.72))
        return body(A, pad=hop+key(t,(0,dip),(4,0),(44,0),(70,dip)), root=(0,0,z), jaw=key(t,(0,1),(5,52),(8,46),(10,0),(15,0),(19,22),(22,0),(60,1),(84,4)), gill=key(t,(0,0),(6,34),(12,4),(20,20),(30,4),(84,3)), plant=1-air, spread=1, dors=-20+34*key(t,(0,0),(9,1),(30,1),(60,.6)), foot={'L': FOOT['L']+fl, 'R': FOOT['R']+fr}, line=(-60*key(t,(0,0),(6,1),(16,-.8),(28,.5),(40,-.2),(56,0)),0,34*sk*sin((t-16)*.72)))
    pair(snap_warn, snap, 120, 84, 'snap')
    def attack(t):
        k = key(t, (0,0), (22,1), (30,1)) if t < 30 else 0; A = start*(1-.75*k)+COIL*.75*k if t < 30 else mix(t, (30,start*.25+COIL*.75), (38,LONG*.7+start*.3), (46,LONG*.7+start*.3), (90,start)); z = key(t, (0,0), (22,44), (30,44), (38,-96), (48,-96), (88,0))
        return body(A, root=(0,0,z), jaw=key(t,(0,4),(22,1),(30,2),(36,38),(41,1),(70,1),(90,4)), gill=key(t,(0,3),(20,0),(36,22),(50,3)), dors=-14*k, foot={q: v+(0,0,z*.6) for q, v in FOOT.items()}, line=(-26*key(t,(28,0),(38,1),(52,-.5),(72,0)),0,0))
    X_ = springs(attack, 96); once('attack', told(attack, X_), every(96), 96, prio=6)
    # ---------------------------------------------------------------- it brings up what it swallowed
    HEAVE = (28,56,84)
    def spit_warn(t):
        k = key(t, (0,0), (22,1), (120,1)); A = start*(1-k)+GULP*k; n = sum(key(t,(a,0),(a+9,1),(a+22,0)) for a in HEAVE); A[1:4,1] += 7*n; A[5:8,1] -= 14*n; A[8,1] += 22*n; A[7:,0] += 6*n*sin(t); up = (t-30)/84
        return body(A, root=(0,0,26*k-26*n), jaw=4+6*k+24*n, gill=3+20*k+28*n, dors=26*k, wag=8*sin(t*.2)*k, line=(10*sin(t*.2),0,14*n), lump=.30*sum(key(t,(a,0),(a+14,1)) for a in HEAVE) if t > 26 else None)
    def spit(t):
        OUT = (LONG+start)/2+D([0]*9,[0,0,0,0,-4,-10,-16,-18,-6]); A = mix(t, (0,GULP+D([0]*9,[0,0,0,0,0,6,10,8,10])), (8,OUT), (16,OUT), (44,start+D([0]*9,[0,0,0,0,2,6,8,6,4])), (64,start), (78,start)); z = key(t,(0,40),(7,-86),(18,34),(28,26),(44,8),(66,0)); hop = key(t,(8,0),(13,30),(18,0)) if 8 < t < 18 else 0; A[0:3,0] += np.array([40,26,12])*(key(t,(6,0),(14,1),(26,-.5),(38,0)) if 6 < t < 38 else 0); rec = key(t,(8,0),(13,1),(24,0)) if 8 < t < 24 else 0; A[7:,1] += 16*rec; A[0:3,1] -= 26*rec
        fl = steps(t, (0,6,0,-60), (9,18,-60,30), (40,52,30,0)); fr = steps(t, (0,7,0,-60), (10,19,-60,24), (52,64,24,0)); return body(A, pad=hop+dip, root=(0,0,z), jaw=key(t,(0,14),(6,56),(18,50),(26,8),(34,16),(42,2),(78,4)), gill=key(t,(0,30),(8,44),(24,10),(34,22),(78,3)), dors=26*key(t,(0,1),(60,0)), foot={'L': FOOT['L']+fl, 'R': FOOT['R']+fr}, line=(-60*key(t,(0,0),(8,1),(18,-.7),(30,.4),(44,0)),0,0), lump=.92 if t < 5 else None)
    pair(spit_warn, spit, 120, 78, 'spit')
    # ---------------------------------------------------------------- it stands on its tail, and falls full length
    TOP = np.array(P0[4]) ; Z1 = -170
    def fall_warn(t):
        A = mix(t, (0,start), (18,LOWD), (52,TALL), (148,TALL), (180,LEAN)); w = key(t,(46,0),(64,1),(140,1),(154,0)) if 46 < t < 154 else 0; A[2:,0] += 0; A[1:4,1] += 5*w*sin(t*.22); A[4:,1] += 4*w*sin(t*.22+.8); k = key(t,(14,0),(50,1),(180,1)); r = [0,0,0]+[6*w*sin(t*.16)]*6
        return body(A, pad=key(t,(0,dip),(16,dip),(50,0)), root=(-46*k, 0, 100*k), jaw=4+26*key(t,(40,0),(60,1),(150,.6),(180,1)), gill=3+14*w, plant=1-key(t,(16,0),(28,1)), spread=1, flap=16*w*sin(t*.5), wag=16*w*sin(t*.22), dors=20*k, roll=r, line=(14*sin(t*.25),0,10*sin(t*.21)))
    def fall(t):
        A = mix(t, (0,LEAN), (8,FLAT), (52,FLAT), (78,start*.5+FLAT*.5+D([0]*9,[0,0,0,0,6,14,18,14,6])), (104,start), (120,start)); b = key(t,(8,0),(13,1),(20,0),(28,.0),(35,1.1),(42,0),(47,.3),(52,0)) if 8 < t < 52 else 0; A[6:,1] += 17*b; A[:3,1] -= 34*b; A[6:,0] += 9*b*sin(t*.3); z = key(t,(0,100),(8,Z1),(54,Z1),(104,0)); x = key(t,(0,-46),(8,-46),(54,-46),(104,0)); k = key(t,(56,0),(66,1)); fl = steps(t,(56,66,Z1,Z1*.8),(74,84,Z1*.8,-60),(94,104,-60,0)); fr = steps(t,(64,74,Z1,-90),(84,94,-90,0))
        A[0:3,0] += np.array([36,22,10])*(key(t,(8,0),(16,1),(30,-1),(42,.6),(54,0)) if 8 < t < 54 else 0); return body(A, pad=key(t,(28,0),(35,26),(42,0)) if 28 < t < 42 else key(t,(8,0),(12,12),(17,0)) if 8 < t < 17 else key(t,(62,0),(100,dip)), root=(x,0,z), jaw=key(t,(0,30),(8,18),(20,30),(40,10),(90,4)), gill=key(t,(0,17),(8,34),(40,14),(90,3)), plant=k, spread=1.2, flap=26*b, dors=20*(1-k), foot={'L': FOOT['L']+fl, 'R': FOOT['R']+fr}, line=(0,0,30*b))
    pair(fall_warn, fall, 180, 120, 'fall')
    # ---------------------------------------------------------------- it beats the boards with its tail until the sea answers
    BEAT = (30, 66, 102, 138)
    def swell_warn(t):
        k = key(t,(0,0),(16,1),(180,1)); up = 0.
        for a, n in zip(BEAT, (.62,.76,.9,1.)):
            if a-20 <= t <= a+14: up = max(up, n*key(t,(a-20,0),(a-5,1),(a,0),(a+4,.16),(a+14,0)))
        if t > 154: up = key(t,(154,0),(174,1.2))
        B = LOWD*(1-up)+LOWB*up; A = start*(1-k)+B*k; A[6:,1] -= 9*up*k; A[4:7,1] += 5*up*k; return body(A, root=(0,0,-20*k-16*up*k), jaw=4+10*k*gasp(t,36), gill=3+14*k*gasp(t-5,36), dors=30*up, foot={'L': FOOT['L']+(26*k,-14*k,0), 'R': FOOT['R']+(-26*k,-14*k,0)}, line=(0,0,12*sin(t*.35)*k))
    def swell(t):
        up = key(t,(0,1.2),(7,0),(12,.2),(20,0)); B = LOWD*(1-up)+LOWB*up; k = key(t,(24,1),(76,0)); A = start*(1-k)+B*k; return body(A, root=(0,0,-20*k), jaw=4+30*key(t,(4,0),(12,1),(40,0)), gill=3+20*key(t,(4,0),(12,1),(40,0)), dors=36*k*key(t,(0,1),(30,0)), foot={'L': FOOT['L']+(26*k,-14*k,0), 'R': FOOT['R']+(-26*k,-14*k,0)}, line=(0,0,20*sin(t*.4)*k))
    pair(swell_warn, swell, 180, 84, 'swell')
    def block(t):
        w = key(t,(0,0),(6,1),(14,.7),(30,-.12),(48,0)); A = start.copy(); A[4:8,0] -= 12*w; A[8,0] += 26*w; A[8,1] -= 14*w; A[5:8,1] -= 8*w; return body(A, root=(12*w,0,24*w), jaw=4+16*w, gill=3+18*w, dors=-16*w, line=(18*w,0,10*w))
    X_ = springs(block, 48); once('block', told(block, X_), every(48), 48, prio=5)
    # ---------------------------------------------------------------- bigger. It grows by jerks, each a gulp of air: small, larger, too large, right
    def grow(t, K):
        """K: (time, size) of each jerk; a jerk takes 8 cycles, goes a tenth too far and comes back"""
        v = K[0][1]
        for (a, _), (b, n), o in zip(K, K[1:], [K[0]]+K[1:]):
            if t >= b: v = o[1] + (n-o[1])*key(t,(b,0),(b+7,1.14),(b+14,.96),(b+20,1))
        return v
    def swellup(t, B): return sum(key(t,(b-12,0),(b+4,1),(b+20,0)) if b-12 < t < b+20 else 0 for b in B)
    def half(t):
        B = (36,76); g = swellup(t, B); r = key(t,(96,0),(108,1),(134,.9),(150,0)) if t > 96 else 0; A = start.copy()*(1-.8*r)+GULP*.8*r; A[4:8,1] += 8*g; A[7:,0] += 13*r*sin(t*.5); return body(A, jaw=4+22*g+40*r, gill=3+30*g+24*r, dors=20*g+24*r, wag=18*r*sin(t*.4), size=grow(t, [(0,SMALL),(36,.84),(76,1.)]), line=(0,0,16*r*sin(t*.5)))
    X_ = springs(half, 156); once('half', told(half, X_), every(156), 156, prio=9)
    def wake(t):
        """two ticks it is still the thing on the table (lair/build.py, `over`): here it is not to be seen. Then the table is not there any more, and it grows by jerks"""
        B = (84,138); g = swellup(t, B); r = key(t,(168,0),(182,1),(214,.9),(236,0)) if t > 168 else 0; thr = key(t,(0,1),(60,1),(150,.4),(168,0)); lay_ = key(t,(60,0),(140,1)); A = (LOWD*(1-lay_)+start*lay_)*(1-.8*r)+GULP*.8*r
        A[0:4,1] -= 40*thr*max(0,sin(t*.42)); A[4:8,1] += 10*g; A[7:,1] += 14*thr*max(0,sin(t*.42+2)); A[7:,0] += 13*r*sin(t*.5); return body(A, jaw=4+22*g+44*r+8*thr, gill=3+30*g+24*r, dors=20*g+24*r, wag=20*thr*sin(t*.42)+18*r*sin(t*.4), pad=key(t,(80,0),(92,dip*1.5),(104,dip*.85),(114,dip)), size=grow(t, [(0,TABLE),(84,.74),(138,1.)]), line=(0,0,16*r*sin(t*.5)), fade=(1,)*5 if t < 58 else (0,)*5)
    once('wake', wake, every(240), 240, prio=9)
    animate.body, animate.start = body, start
    animate.flop = lambda t, thr=1.: body(LOWD + D([0]*9,[16,10,4,0,0,0,0,0,0]) + flops(t, thr), pad=0, jaw=6+10*thr*max(0,sin(t*.3)), gill=6+12*max(0,sin(t*.3-1)), wag=20*thr*sin(t*.42), dors=14*thr*max(0,sin(t*.42)), foot={'L': FOOT['L']+(26,-14,0), 'R': FOOT['R']+(-26,-14,0)}, fade=(0,)*5)
    # ---------------------------------------------------------------- it gets away: a coil, a leap over its own hole, and down through the boards head first, piece by piece
    Q0 = SP.Q0; S_ = np.r_[0, np.cumsum(SP.LEN)]; TOT = S_[-1]
    a = np.linspace(0, 1, 40); arc = [np.array((30*(1-u), 90+560*math.sin(math.pi*min(1,u*.98+.02))**.8 if u < 1 else 0, 120-180*u)) for u in a]; arc += [np.array((0,-d,-60.)) for d in range(20, 900, 20)]
    arc = np.array(arc); AS = np.r_[0, np.cumsum(np.linalg.norm(np.diff(arc, axis=0), axis=1))]; along = lambda d: np.array([np.interp(d, AS, arc[:,k]) for k in range(3)])
    def death(t):
        if t < 78:
            k = key(t,(0,0),(20,.5),(34,.35),(74,1)); A = start*(1-k)+COIL*k; w = key(t,(0,0),(8,1),(26,0)); A[7:,0] += 20*w*sin(t*.6); return body(A, root=(0,0,50*k), jaw=4+34*w, gill=3+22*w, dors=-16*k, foot={q: v+(0,0,36*k) for q, v in FOOT.items()}, fade=(0,)*5)
        d = key(t,(78,0),(162,1),f=lambda x: x**1.12)*(TOT+AS[39]+90); e = ease(min(1,(t-78)/16)); X = [along(max(0,d-(TOT-q))) + (np.zeros(3) if d > TOT-q else (Q0[i]-P0[4])*0) for i, q in enumerate(S_)]
        X = np.array(X)
        for i, q in enumerate(S_):          # what has not left the ground yet trails behind the start of the arc
            o = d-(TOT-q)
            if o < 0: X[i] = arc[0] + np.array((60*min(1,-o/300), max(-60, o*.2), -o*.92))
        V = np.diff(X, axis=0); A = SP.angles(V)
        fr = [SP.frame(v, np.cross((1.,0,0), v)) for v in SP.tang([v if np.linalg.norm(v) > 1 else np.array((0,-1.,0)) for v in V])]          # its back is on the outside of the leap
        pX, pF = SP.pose(COIL, 4, P0[4]+(0,dip,50)); p = {}
        for i in (4,3,2,1,0,5,6,7,8): M = fr[i]@SP.F0[i].T; M0 = pF[i]@SP.F0[i].T; R.put(p, N[i], pX[i]*(1-e)+X[i]*e, ortho(M0*(1-e)+M*e))
        p['jaw'] = (-key(t,(78,3),(100,30),(130,8)),0,0); p['dorsal'] = (24,0,0); fins(p, 0., None, 1.3, 14*sin(t*.7)); R.plumb(p, 'line'); hid = [key(X[i][1], (-46,1), (-6,0)) for i in (8,6,4,2,0)]
        for n, v in zip(parts, hid): p[n+'.fade'] = v
        return p
    once('death', death, every(174), 174, prio=10, loop_frames=1)
    if write: R.write('clips')
NAMES = ['idle','walk','attack','snap_warn','snap','spit_warn','spit','fall_warn','fall','swell_warn','swell','block','half','wake','death']
