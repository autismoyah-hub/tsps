"""Nobody can stand still on stilts: he sways and puts a pole right. Legs without knees: the hips lift to let a pole through. He kicks. The fall is the long one: stiff, all of a piece, backwards."""
import math, sys
sys.path.insert(0, '.')
from osrskit.rig import more, key
import rig as RIG
from build import s
R = RIG.rig(); S, C, T = math.sin, math.cos, math.tau; L = RIG.HIP
STL = ['stL','stR']
def coat(p, late=None, k=.75):
    """each quarter of the coat goes with the pole that pushes it from inside; the others hang"""
    for N in 'LR':
        a = p.get('st'+N, (0,0,0)); b = p.get('pelvis', (0,0,0)); f, r = a[0]-b[0], a[2]-b[2]; e = late or (0,0)
        p['cf'+N] = (k*max(f,0) + .25*min(f,0) + e[0], 0, .7*r + e[1]); p['cb'+N] = (k*min(f,0) + .25*max(f,0) + e[0], 0, .7*r + e[1])
    return p
def stand(p, x=0., z=0., hop=0.):
    """the lower pole's end on the ground"""
    p['body.move'] = (x, 0, z); p['body.move'] = (x, hop - R.low(p, s, STL), z); return p
def arms(p, out, swing=0, bend=20, d=0):
    for q, N in ((1,'L'),(-1,'R')): p['arm'+N] = (q*swing - 6, 0, -q*(out + q*d)); p['fore'+N] = (-bend - .5*max(0, -q*swing), 0, q*out*.25); p['hand'+N] = (-6, 0, -q*8)
    return p
I = 150
def idle(t):
    # leans out over one side, the pole on the other side comes up and is set down a little further; and back
    lean = key(t,(0,1.5),(40,-4.5),(47,-5),(55,1),(66,-1),(108,4),(114,4.6),(122,0),(I,1.5)); fore = key(t,(0,0),(30,2.5),(60,-1.5),(90,-3),(117,2),(I,0))
    up = lambda a: key(t,(0,0),(a,0),(a+5,1),(a+11,0),(I,0)); r, l = up(43), up(110)
    p = {'body': (fore, 0, lean), 'pelvis': (0, 0, -lean*.4), 'chest': (-fore*1.2 - 3, key(t,(0,0),(36,0),(50,8),(80,4),(108,-6),(I,0)), -lean*1.3), 'neck': (4,0,0), 'head': (2 + 3*S(T*t/75), key(t,(0,0),(14,0),(20,20),(38,18),(44,0),(76,0),(82,-26),(104,-22),(112,0),(I,0)), lean*.8)}
    k = key(t,(0,-1),(43,-1),(54,2),(110,2),(121,-1),(I,-1)); p['stL'] = (-9*l, 0, k + 7*l); p['stR'] = (-9*r, 0, k - 7*r)
    arms(p, 12 + 26*(l+r) + 3*S(T*t/50), 3*S(T*t/75), 24, d=lean*2.6); 
    for q, N in ((1,'L'),(-1,'R')): p['ear'+N] = (0, 0, q*key((t+20*q)%I,(0,0),(60,0),(63,14),(68,0),(I,0)))
    return stand(coat(p, (-fore*1.5, -lean*.8)))
W = 48; A = 15.5
def walk(t):
    u = (t/W) % 1; p = {}
    def leg(v):
        v %= 1
        if v < .54: return (.27 - v)/.27, 0.                                 # on the ground: back at an even speed (1 before him .. -1 behind)
        w = (v-.54)/.46; return -1 + 2*(w*w*(3-2*w)), S(math.pi*w)
    out = {}
    for q, N, o in ((1,'L',0),(-1,'R',.5)):
        a, up = leg(u+o); ang = math.degrees(math.asin(a*S(math.radians(A)))); p['st'+N] = (ang, 0, q*(1.5 + 6*up)); out[N] = (a, up)
    lift = out['R'][1] - out['L'][1]; roll = lift*7.5                        # over the standing pole, so that the other clears the ground
    turn = (out['L'][0] - out['R'][0])*7
    p['body'] = (0,0,roll); p['pelvis'] = (-3, -turn, -roll*.2); p['chest'] = (-5 + 3*S(2*T*u+.5), turn*1.9, -roll*1.1); p['neck'] = (3,0,0); p['head'] = (3 - 3*S(2*T*u+.2), -turn*.9, roll*.35)
    sw = (out['R'][0] - out['L'][0])*10; arms(p, 22, sw, 30, d=-roll*1.4)
    late = (leg(u-.08)[0] - leg(u+.42)[0])*3; return stand(coat(p, (4+late, -roll*.7)), x=-roll*.9)
N_ = 62
def attack(t):
    # weight over one pole, the other goes far back; he falls towards you and the pole comes through; hops to find himself again
    g, top, hit = 13, 24, 31
    k = key(t,(0,0),(g,-20),(top,-42),(hit-3,18),(hit,68),(hit+5,54),(hit+11,62),(45,14),(50,0),(N_,0))
    b = key(t,(0,0),(g,-8),(top,-13),(hit,13),(hit+6,17),(44,-6),(52,3),(N_,0)); r = key(t,(0,0),(g,-8),(top,-9),(hit+8,-8),(46,-3),(51,4),(N_,0))
    p = {'body': (b, key(t,(0,0),(g,14),(top,20),(hit,-22),(hit+7,-26),(46,-4),(N_,0)), r), 'stL': (k - b*.0, 0, key(t,(0,0),(g,7),(top,4),(hit,-3),(46,8),(51,0),(N_,0))), 'stR': (key(t,(0,0),(g,4),(top,9),(hit,-10),(hit+8,-12),(46,6),(N_,0)), 0, r*-.4)}
    p['pelvis'] = (key(t,(0,0),(top,-10),(hit,14),(40,10),(50,-6),(N_,0)), 0, -r*.5); p['chest'] = (key(t,(0,0),(g,10),(top,22),(hit,-26),(hit+7,-14),(46,18),(N_,0)), key(t,(0,0),(g,-18),(top,-30),(hit,34),(hit+8,24),(48,0),(N_,0)), -r*1.4)
    p['neck'] = (key(t,(0,0),(top,-8),(hit,16),(48,-4),(N_,0)),0,0); p['head'] = (key(t,(0,0),(top,-14),(hit,20),(hit+7,2),(48,-8),(N_,0)), key(t,(0,0),(g,10),(top,16),(hit,-14),(N_,0)), r*.6)
    w = key(t,(0,0),(g,.6),(top,1),(hit,.5),(hit+4,1),(44,.8),(N_,0)); sp = key(t,(0,0),(g,-50),(top,-86),(hit,72),(hit+8,58),(46,-30),(53,20),(N_,0))
    p['armL'] = (-6 + sp*.9, 0, -(12+62*w)); p['armR'] = (-6 - sp*.9, 0, 12+66*w); p['foreL'] = (-24-20*w, 0, 4); p['foreR'] = (-24-20*w, 0, -4); p['handL'] = (0,0,-14*w); p['handR'] = (0,0,14*w)
    for q, NN in ((1,'L'),(-1,'R')): p['ear'+NN] = (0, key(t,(0,0),(top,0),(hit,q*26),(hit+8,-q*10),(N_,0)), 0)
    hop = key(t,(0,0),(hit+7,0),(hit+11,8),(hit+15,0),(47,0),(50,5),(54,0),(N_,0)); return stand(coat(p, (key(t,(0,0),(top,9),(hit+3,-12),(46,8),(N_,0)), 0), .85), z=key(t,(0,0),(g,16),(top,20),(hit,-26),(hit+8,-20),(47,-6),(N_,0)), hop=hop)
# ---- his poles by osrskit.pegs (22 December, night): the one he stands on is nailed to its spot; the one in the air is pulled up into the coat, where a knee would bend, so it clears the ground
from osrskit.pegs import Pegs
PEG = Pegs(R, s, {'stL': (23,0,-3), 'stR': (-23,0,-3)}, root='body', slide=30)
def poles(p, L, Rr, wl, wr, late):
    """L, Rr: where the two ends are (x, up, back); wl, wr: how much of him each carries"""
    x, y, z = p.get('body.move', (0,0,0)); p['body.move'] = (x, 0, z); PEG.settle(p, {'stL': (L, wl), 'stR': (Rr, wr)}); [PEG.point(p, j, at, 1.) for j, at in (('stL', L), ('stR', Rr)) if at is not None]; return coat(p, *late)
walk0, attack0 = walk, attack
HALF = 4*W*.54/2
def walk(t):
    u = (t/W) % 1; p = walk0(t); at = {}; w = {}
    for q, N, o in ((1,'L',0),(-1,'R',.5)):
        v = (u+o) % 1; x = q*23
        if v < .54: at[N] = (x, 0, -3 - HALF + 2*HALF*v/.54); w[N] = min(1, .15 + v/.05, .15 + (.54-v)/.05)
        else: e = (v-.54)/.46; g = e*e*(3-2*e); at[N] = (x + q*9*S(math.pi*e), 22*S(math.pi*e)**.8, -3 + HALF - 2*HALF*g); w[N] = 0
    lean = p['body']; p['body'] = (lean[0] + 1.5*S(2*T*u+1), 0, lean[2]*1.15); p['head'] = (p['head'][0] - 5*S(2*T*u-.4), p['head'][1], p['head'][2])
    return poles(p, at['L'], at['R'], w['L'], w['R'], ((4 - 4*S(2*T*u-.6), -lean[2]*.7),))
def attack(t):
    p = attack0(t); up = lambda a, b, h: h*S(math.pi*min(1, max(0, (t-a)/(b-a))))
    r = (-23 + key(t,(0,0),(39,0),(44,-5),(50,-5),(56,0),(N_,0)), up(39,44,14) + up(50,56,14), -3 + key(t,(0,0),(39,0),(44,-34),(50,-34),(56,0),(N_,0)))
    wl = key(t,(0,1),(4,0),(43,0),(48,1),(N_,1)); wr = key(t,(0,1),(39,1),(40,.0),(44,1),(49,1),(50,0),(55,0),(57,1),(N_,1))
    own = PEG.R.frame(p, 'stL'); tip = own[0] @ PEG.rest['stL'] + own[1]; k = key(t,(0,1),(5,0),(44,0),(48,1),(N_,1)); stand_ = (23, up(56,61,9), -3 + key(t,(0,0),(47,-12),(56,-12),(61,0),(N_,0)))
    l = tuple(float(a*(1-k) + b*k) for a, b in zip(tip, stand_)); l = (l[0], max(0., l[1]), l[2]); free = p['stL']
    p = poles(p, l, r, wl if k > 0 else 0, wr if wr > 0 or wl > 0 else .01, ((key(t,(0,0),(24,9),(34,-12),(46,8),(N_,0)), 0), .85))
    if k == 0: p['stL'] = free; p['stL.move'] = (0,0,0); coat(p, (key(t,(0,0),(24,9),(34,-12),(46,8),(N_,0)), 0), .85)
    return p
M = 48
def defend(t):
    b = key(t,(0,0),(6,13),(14,10),(24,-5),(34,3),(M,0)); r = key(t,(0,0),(7,-7),(20,5),(32,-2),(M,0)); p = {'body': (b, key(t,(0,0),(6,16),(20,-6),(M,0)), r), 'pelvis': (-b*.5,0,-r*.4), 'chest': (key(t,(0,0),(4,24),(12,-14),(24,12),(M,0)), key(t,(0,0),(6,-22),(20,10),(M,0)), -r*1.2), 'neck': (key(t,(0,0),(5,18),(14,-8),(M,0)),0,0), 'head': (key(t,(0,0),(5,20),(14,-10),(26,4),(M,0)), 0, r)}
    p['stL'] = (key(t,(0,0),(8,-24),(15,-10),(24,-2),(M,0)), 0, key(t,(0,0),(8,6),(16,0),(M,0))); p['stR'] = (key(t,(0,0),(8,14),(15,12),(22,-16),(29,-2),(M,0)), 0, key(t,(0,0),(16,0),(22,-7),(29,0),(M,0)))
    w = key(t,(0,0),(7,1),(26,.8),(M,0)); a = key(t,(0,0),(40,540),(M,540)); 
    for q, N in ((1,'L'),(-1,'R')): p['arm'+N] = (-6 + 48*w*S(math.radians(a+90*q)), 0, -q*(12+58*w + 20*w*C(math.radians(a+90*q)))); p['fore'+N] = (-24-10*w,0,0); p['ear'+N] = (0,q*18*key(t,(0,0),(5,1),(12,-.5),(20,0),(M,0)),0)
    return stand(coat(p, (key(t,(0,0),(8,-10),(18,8),(M,0)),0)), z=key(t,(0,0),(8,20),(15,24),(24,13),(30,8),(M,0)), hop=key(t,(0,0),(3,0),(8,9),(13,0),(M,0)))
# ---- the fall
D = 172; F0, F1 = 62, 100                                                    # begins to go, is down
def death(t):
    # struck; one pole back, one forward, arms round and round; for a moment he has it; then over backwards like a cut tree, straight as a board
    if t <= F0: b = key(t,(0,0),(7,9),(18,-8),(30,6),(40,-4),(54,1.5),(F0,5))
    else: x = min(1,(t-F0)/(F1-F0)); b = 5 + 85*x**2.5
    b += 0 if t < F1 else -7*key(t,(F1,0),(F1+5,1),(F1+10,0),(F1+13,.25),(F1+16,0),(D,0))
    stiff = key(t,(0,0),(F0-10,0),(F0+4,1),(D,1)); fl = key(t,(0,0),(F1-1,0),(F1+3,1),(F1+9,.2),(F1+14,.5),(D,.4)); r = key(t,(0,0),(7,5),(18,-7),(30,6),(44,-3),(F0,0),(D,0))
    p = {'body': (b, 0, r), 'pelvis': (key(t,(0,0),(8,-10),(20,9),(32,-6),(50,0),(D,0)),0,-r*.6), 'chest': (key(t,(0,0),(7,26),(18,-20),(30,16),(42,-8),(F0,0),(F1,-5),(F1+4,3),(D,2)), key(t,(0,0),(18,-14),(32,14),(50,0),(D,0)), -r*1.3)}
    p['neck'] = (key(t,(0,0),(7,14),(20,-10),(50,0),(F0+20,-22),(F1,-26),(F1+3,8),(F1+8,-8),(F1+14,2),(D,2)),0,0); p['head'] = (key(t,(0,0),(7,16),(20,-8),(50,0),(F0+20,-12),(F1,-14),(F1+3,10),(F1+14,4),(D,4)), key(t,(0,0),(F0-14,0),(F0-10,24),(F0-4,-20),(F0+3,0),(F1+14,0),(F1+30,20),(D,20)), 0)
    step = lambda a, k: key(t,(0,0),(a,0),(a+7,k),(a+13,k*.4),(F0-6,0),(D,0)); kick = key(t,(0,0),(F1,0),(F1+5,15),(F1+10,1),(F1+13,5),(F1+17,0),(D,0))
    p['stL'] = (step(3,-26) + step(26,22) + kick - 3*stiff, 0, 2*stiff + key(t,(0,0),(10,7),(24,0),(D,0))); p['stR'] = (step(14,26) + step(34,-14) + kick*.7 - 3*stiff, 0, -2*stiff - key(t,(0,0),(14,0),(21,8),(32,0),(D,0)))
    w = key(t,(0,0),(8,1),(F0-12,.9),(F0,.15),(F1-12,.1),(F1,1.1),(F1+8,1.0),(D,1.05)); a = key(t,(0,0),(F0-8,900),(D,900),f=lambda e:e)
    for q, N in ((1,'L'),(-1,'R')):
        c = math.radians(a + (90 if q > 0 else -90)); wh = w*(1-stiff); p['arm'+N] = (-6*(1-stiff) + 58*wh*S(c), 0, -q*(12+58*w + 24*wh*C(c))); p['fore'+N] = (-24*(1-stiff) - 14*wh - 10*stiff*(1-fl), 0, 0); p['hand'+N] = (key(t,(0,0),(F1,0),(F1+4,-24),(F1+9,10),(F1+14,0),(D,0)), 0, -q*8); p['ear'+N] = (key(t,(0,0),(F0+10,0),(F1-4,-34),(F1+4,14),(D,0)), 0, 0)
    coat(p, (key(t,(0,0),(8,-8),(20,8),(34,-6),(F0,0),(F1-6,-13),(F1+6,3),(D,3)), 0)); foot = 26*S(math.radians(max(0,b)))*0
    p['body.move'] = (0,0,0); y = R.low(p, s); p['body.move'] = (0, -y + (0 if t < F1 else 9*key(t,(F1,0),(F1+5,1),(F1+10,0),(D,0))), key(t,(0,0),(8,10),(22,2),(34,8),(F0,4),(F1,-60),(F1+10,-66),(D,-66))); p['skin.fade'] = key(t,(0,0),(D-22,0),(D-4,1)); return p
R.sampled('idle', idle, I, 3); R.sampled('walk', walk, W, 2)
R.clip('attack', N_, {t: attack(t) for t in range(N_+1)}, hold=[3,3,3,4,4,4,3,2,2,3,2,3,3,4,4,3,3,4,5], ease='hold', priority=6)
R.clip('defend', M, {t: defend(t) for t in range(M+1)}, hold=[3]*16, ease='hold', priority=5)
H = [3]*32+[2]*10+[4]*14; assert sum(H) == D, sum(H)
R.clip('death', D, {t: death(t) for t in range(D+1)}, hold=H, ease='hold', priority=10, loop_frames=1)
R.write('clips')
