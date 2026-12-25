"""Old Dabb tells it with his hands: how long it was is how far they are apart. Every gesture begins and ends in his stand; between them his hands go on telling it."""
import numpy as np, math, json
from osrskit.player import Player
from osrskit.rig import key, more
R = Player(figure='fig', name='dabb'); S, T = math.sin, math.tau; A = R.pose(808); feet = R.soles(A); FR, FL = np.array(R.fist(A,'R')), np.array(R.fist(A,'L'))
def hands(p, r, l, w=1., pr=(-1,-.5,.3), pl=(1,-.5,.3)):
    """each fist from where it hangs (w 0) to a place in the world (w 1)"""
    for s, to, q, h in (('R',r,pr,FR),('L',l,pl,FL)):
        if to is not None: a = np.array(R.fist(p, s)); R.reach(p, (f'shoulder{s}',f'elbow{s}',f'hand{s}'), tuple(a*(1-w)+np.array(to, float)*w), q)
    return p
def lean(torso=(0,0,0), head=(0,0,0)): p = more(dict(A), {'torso': torso, 'head': head}); return p
def idle(t):          # he goes on telling it, to whoever listens
    a = S(T*t/90); b = S(T*t/45+.6); u = .5+.5*S(T*t/180-1); return hands(lean((-3+1.5*a, 6*S(T*t/180), 1.5*b), (4*b, 10*S(T*t/180+.5), 0)), (-24-6*u+3*b, 122+12*u+4*a, -30-6*u), (24+8*u-3*a, 118+14*u+4*b, -32-4*u))
R.sampled('idle', idle, 180, 4); R.sampled('walk', idle, 180, 4)
def once(name, f, L, prio=6): R.clip(name, L, {t: f(t) for t in range(0, L, 3)}, hold=[3]*(L//3), ease='hold', priority=prio)
def apart(name, d, up, back, L=120, tilt=0., shake=2.):
    """so big: the hands go together, and then as far apart as it was"""
    def f(t):
        k = key(t,(0,0),(10,.0),(24,1.12),(30,1),(L-22,1),(L-6,0)); g = key(t,(0,0),(9,1),(16,1),(24,0)); w = shake*S(t*.55)*k*(1 if t > 30 else 0); p = lean((tilt*k-6*g, 0, 0), (6*k-8*g, 12*S(t*.09)*k, 0)); I = idle(t % 180); r0, l0 = np.array(R.fist(I,'R')), np.array(R.fist(I,'L')); b = 1-max(k,g) if max(k,g) < 1 else 0
        r = np.array((-12-(d/2-12)*k, 120+(up-120)*k+w, -44+(back+44)*k)); l = np.array((12+(d/2-12)*k, 120+(up-120)*k-w, -44+(back+44)*k)); return hands(p, r*(1-b)+r0*b, l*(1-b)+l0*b)
    once(name, f, L)
apart('small', 40, 128, -46); apart('mid', 104, 134, -34, tilt=2); apart('wide', 190, 176, -6, L=150, tilt=9, shake=5)
def point(t):          # there!
    k = key(t,(0,0),(14,1.1),(20,1),(90,1),(112,0)); j = 5*S(t*.5)*k; I = idle(t % 180); r0, l0 = np.array(R.fist(I,'R')), np.array(R.fist(I,'L')); p = lean((-10*k, 14*k, 0), (4*k, -8*k, 0)); return hands(p, r0*(1-k)+np.array((-20,148+j,-66))*k, l0*(1-k)+np.array((34,112,-6))*k)
once('point', point, 120)
def jump(t):          # up it went, and down
    u = key(t,(8,0),(34,1)); d = key(t,(52,0),(70,1)); e = key(t,(0,0),(10,1),(96,1),(114,0)); a = math.pi*(.02+.62*u+.30*d); r = np.array((-26+4*u, 118+72*S(a), -26-40*(1-math.cos(a))/2)); I = idle(t % 180); r0, l0 = np.array(R.fist(I,'R')), np.array(R.fist(I,'L')); p = lean((8*u*(1-d)-14*d*e, 0, 0), (18*u*(1-d)-10*d*e, 0, 0)); return hands(p, r0*(1-e)+r*e, l0*(1-e)+np.array((30,120,-24))*e)
once('jump', jump, 120)
def hold(t):          # there was a sea running
    e = key(t,(0,0),(14,1),(150,1),(174,0)); s = S(t*.13)*e; I = idle(t % 180); r0, l0 = np.array(R.fist(I,'R')), np.array(R.fist(I,'L')); p = lean((-8*e+5*s, 0, 13*s), (-4*e, 0, -9*s)); return hands(p, r0*(1-e)+np.array((-62,150+16*s,-10))*e, l0*(1-e)+np.array((62,150-16*s,-10))*e)
once('hold', hold, 180)
def gone(t):          # and then the line broke: the hands fall
    e = key(t,(0,0),(20,1),(150,1),(176,0)); I = idle(t % 180); r0, l0 = np.array(R.fist(I,'R')), np.array(R.fist(I,'L')); p = lean((-9*e, 0, 0), (-16*e, 14*S(t*.12)*e*key(t,(40,0),(60,1)), 0)); return hands(p, r0*(1-e)+(FR+(2,2,-4))*e, l0*(1-e)+(FL+(-2,2,-4))*e)
once('gone', gone, 180)
R.write('clips'); d = json.load(open('asset.json')); d['clips'] = {n: 'clips/'+n for n in R.clips}; json.dump(d, open('asset.json','w'), indent=0)
