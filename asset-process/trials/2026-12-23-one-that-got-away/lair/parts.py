"""The inn: walls that are the game's own timber wall, put together to panels that can fall; hearth, table, pier, sill."""
import math, random, sys, os; from pathlib import Path; import numpy as np
HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parent / 'boss')]
from osrskit.asset import game; from osrskit.colour import hsl as h, split; from osrskit.rig import Rig, key, rot, ease; from osrskit.lair import Lair, Flow
from world import *
T = 128; g = game()
OAK, OAK2, OAKL, IRON, BRASS, SOOT, STONE, STONE2, STONE3 = h(5,4,24), h(5,4,18), h(6,4,33), h(0,0,24), h(7,6,52), h(5,1,8), h(8,1,40), h(8,1,33), h(7,1,47)
def turn(v, r):
    for _ in range(r % 4): v = (v[2], v[1], -v[0])          # a quarter clockwise seen from above: west goes to north
    return v
def body(i, shape=None):
    o = g.obj(i); S = o.get('shapes'); m = g.model(o['models'][S.index(shape)] if S and shape in S else o['models'][0]).recolour(o.get('recolor') or []); z = o.get('scale') or [128]*3; return m, z
def borrow(p, i, at, r=0, shape=None, label=None, off=(0,0,0), tone=0):
    """A piece of the game's own put into ours: at (x, up, back) of the middle of its tile, r quarters; off: moved before the turn. tone: so much darker."""
    m, z = body(i, shape); V = [turn((v[0]*z[0]/128+off[0], -v[1]*z[1]/128+off[1], v[2]*z[2]/128+off[2]), r) for v in m.V]; I = [p.v(at[0]+v[0], at[1]+v[1], at[2]+v[2], label, new=True) for v in V]; k0 = len(p.F); keep = p._flat; al = m.d.get('alpha'); fl = m.d.get('render_types')
    for n, (a, b, c) in enumerate(m.F):
        col = int(m.C[n])
        if tone: hh, ss, ll = (int(q) for q in split(col)); col = h(hh, ss, max(4, round(ll*tone)))
        if al is not None and al[n] > 250: continue
        p._flat = int(fl[n]) & 1 if fl is not None else 0; p.tri(I[a], I[c], I[b], col, int(al[n]) if al is not None else 0)
    p._flat = keep; p.__dict__.setdefault('_up', set()).update(range(k0, len(p.F)))
SIDE = {'W': 0, 'N': 1, 'E': 2, 'S': 3}; OUT = {'W': (-1,0), 'N': (0,1), 'E': (1,0), 'S': (0,-1)}
def wall(p, side, tiles, what, label='w'):
    """what: one letter a tile. t timber, b white stone, w window, f/F the stuffed swordfish (its two halves), o ship's wheel, n net, d the door"""
    r = SIDE[side]
    for n, c in zip(tiles, what):
        x, z = {'W': ((X0-15)*T, (n-15)*T), 'E': ((X1-15)*T, (n-15)*T), 'N': ((n-15)*T, (Y1-15)*T), 'S': ((n-15)*T, (Y0-15)*T)}[side]; at = (x, UP, z)
        borrow(p, 9473 if c == 'b' else 1535 if c == 'd' else 1602, at, r, 0, label, tone=.78 if c != 'd' else 1)
        if c == 'w': borrow(p, 1827, at, r, 4, label, (16,0,0), .9); borrow(p, 1826, (at[0]+OUT[side][0]*T, UP, at[2]+OUT[side][1]*T), r+2, 4, label, (0,0,0), .9)
        for q, i in dict(f=964, F=965, o=967, n=969).items():
            if c == q: borrow(p, i, at, r, 4, label, (17,0,0))
def post(p, x, z, label='w', high=244): p.part('post', label); p.board((x, UP, z), (26, high, 26), OAK2, chamfer=3)
def fallen(side, deg, sink=0.):
    """the matrix that leans a wall outward by so many degrees about its foot"""
    a = math.radians(deg); ox, oz = OUT[side]; k = np.array((oz*1., 0, -ox*1.)); K = np.array(((0,-k[2],k[1]),(k[2],0,-k[0]),(-k[1],k[0],0))); return np.eye(3)+math.sin(a)*K+(1-math.cos(a))*K@K
def wallrig(name, side, pivot, seed=0, stays=False, wait=0):
    """stands; falling: it creaks, leans, goes over like a card and lies on the sea; adrift: the sea takes it. stays: it is still to be seen, a way off; the others go under. wait: so many cycles later than the first wall (they are all changed at once: a live client shows only one change, `craft/server.md`)"""
    R = Rig(name); R.joint('w', None, pivot); P = np.array(pivot, float); ox, oz = OUT[side]; out = np.array((ox,0,oz), float); al = np.array((oz,0,-ox), float); q_ = random.Random(seed); FAR, SIDEW, TURNED = (q_.uniform(330,470) if stays else 210), q_.uniform(-70,70), q_.uniform(-24,24)
    def at(deg, dn=0., off=0., yaw=0., along=0., fade=0.): p = {'sunk.fade': fade}; R.put(p, 'w', P + (0,-dn,0) + out*off + al*along, rot(0, yaw, 0) @ fallen(side, deg)); return p
    def fall(t):
        d = key(t, (0,0), (10,3), (16,1.5), (22,5)) if t < 22 else 5 + 85*min(1, (t-22)/26)**2.1; b = key(t, (48,0), (54,4.5), (62,0), (68,1.4), (74,0)) if t > 48 else 0; dn = key(t, (40,0), (50,UP+6), (58,UP-8), (74,UP-2)); return at(d-b, dn, key(t,(44,0),(90,30)))
    R.clip('falling', 90+wait, {t+wait*(t > 0): fall(t) for t in range(0, 90, 2)}, hold=[2+wait]+[2]*44, ease='hold', loop_frames=1, sound=[(50+wait, 3969, 15, 7)]); ph = seed*1.7
    def drift(t):
        k = 1-(1-min(1,t/300))**2; w = min(1,t/40); return at(90-1.6*w*math.sin(math.tau*t/150+ph), UP-2+3*w*math.sin(math.tau*t/150+ph+.8)+(0 if stays else 14*key(t,(120,0),(280,1))), 30+(FAR-30)*k, TURNED*k, SIDEW*k, 0 if stays else key(t,(130,0),(280,1)))
    R.clip('adrift', 450, {t: drift(t) for t in range(0, 450, 5)}, hold=[5]*90, ease='hold', loop_frames=30 if stays else 1); R.sampled('stand', lambda t: at(0), 60, 60); stays and R.sampled('away', lambda t: drift(440), 60, 60); return R
# ---------------------------------------------------------------- the hearth, and over it the board with nothing on it
def hearth(p, x=0., z=(Y1-15.5+1)*T):
    """x: its middle; z: the wall's inner face"""
    zf = z-78; u = UP; rnd = random.Random(4)
    p.part('stone')
    def course(x0, x1, y0, y1, z0, n, paints):
        w = (x1-x0)/n
        for k in range(n): p.board((x0+w*(k+.5), y0, z0), (w-3, y1-y0-3, 78+rnd.choice((0,3,5))), rnd.choice(paints), chamfer=4)
    P = (STONE, STONE2, STONE3, STONE)
    p.board((x, u, z-34), (330, 250, 60), h(8,1,22))
    for k, y in enumerate(range(0, 120, 30)):
        for q in (-1, 1): course(*sorted((x+q*165, x+q*88)), u+y, u+y+30, z-40, 1 if k % 2 else 2, P)
    course(x-165, x+165, u+120, u+150, z-40, 5, P); p.part('mantel'); p.board((x, u+150, z-48), (372, 16, 104), OAK, chamfer=4)
    for k, y in enumerate(range(166, 256, 30)): p.part('stone'); s = 150-k*6; course(x-s, x+s, u+y, u+y+30, z-36, 4 if k % 2 else 5, P)
    p.part('stone'); p.board((x, u+256, z-36), (284, 14, 92), STONE2, chamfer=4)
    p.part('soot'); p.board((x, u+2, zf+34), (172, 116, 8), SOOT); p.board((x, u, z-66), (240, 8, 110), STONE2, chamfer=3)
    p.part('logs')
    for a, b, r in (((-52,14,-6),(50,18,6),9), ((-44,16,10),(40,30,-12),8), ((-30,34,4),(46,20,14),7)): p.rope([(x+a[0],u+a[1],zf+10+a[2]), (x+b[0],u+b[1],zf+10+b[2])], r, OAK2, n=6)
def plaque(p, x=0., z=0., u=0., label=None, k=1.):
    """the trophy board: oak, a rope edge, a brass plate with nothing on it, and two pegs for a fish"""
    p.part('board', label); R = [(-150,0),(-134,34),(-96,48),(96,48),(134,34),(150,0),(134,-34),(96,-48),(-96,-48),(-134,-34)]
    def ring(s, d): return [(x+a*s*k, u+b*s*k, z-d*k) for a, b in R]
    p.solid([ring(1.,0), ring(1.,8), ring(.95,14), ring(.88,14), ring(.85,10)], [OAK2, OAKL, OAKL, OAK2], top=OAK, bottom=OAK2)
    p.part('brass', label); p.board((x, u-38*k, z-13*k), (74*k, 15*k, 5*k), BRASS, chamfer=1.5)
    for q in (-1,1): p.part('peg', label); p.rope([(x+q*64*k,u+12*k,z-9*k),(x+q*64*k,u+8*k,z-24*k),(x+q*64*k,u+15*k,z-27*k)], 3*k, IRON)
def flames(p, R, x, z, u):
    """five tongues, one behind another, that lick at their own pace"""
    for i, (dx, dz, w, hi) in enumerate(((-34,0,26,58),(-8,6,34,84),(24,2,28,66),(8,-8,22,44),(-24,-8,18,36))):
        n = f'f{i}'; R.joint(n, None, (x+dx,u,z+dz)); p.part('flame', n)
        for j, (s, c, d) in enumerate(((1.,h(3,7,46),0),(.62,h(6,7,62),-2),(.32,h(9,6,84),-4))):
            b, m, t = hi*s, w*s, (x+dx, u+hi*s, z+dz+d); P_ = [(x+dx-m*.5,u,z+dz+d),(x+dx-m*.62,u+b*.34,z+dz+d),(x+dx-m*.2,u+b*.7,z+dz+d),t,(x+dx+m*.34,u+b*.62,z+dz+d),(x+dx+m*.6,u+b*.28,z+dz+d),(x+dx+m*.46,u,z+dz+d)]; I = p.pts(P_); k0 = len(p.F)
            for a in range(1, 6): p.tri(I[0], I[a], I[a+1], c, 40); p.tri(I[0], I[a+1], I[a], c, 40)
            p.__dict__.setdefault('_up', set()).update(range(k0, len(p.F)))
def sill(p):
    """the edge of the floor: a beam round it, and the heads of the piles it stands on"""
    a, b = W*T, D*T
    for q in (-1,1):
        for k in range(-3, 3): p.part('sill'); p.beam(((k*.999)*a/3, UP-6, q*(b+13)), ((k+1)*a/3, UP-6, q*(b+13)), 24, 22, OAK2 if k % 2 else OAK, chamfer=3); p.beam((q*(a+13), UP-6, k*b/3), (q*(a+13), UP-6, (k+1)*b/3), 24, 22, OAK if k % 2 else OAK2, chamfer=3)
    for x, z in [(k*a/4, q*(b+30)) for k in range(-4,5) for q in (-1,1)] + [(q*(a+30), k*b/3) for k in range(-2,3) for q in (-1,1)]: p.part('pile'); p.turned((x,-10,z), [(0,17),(UP+6,17),(UP+12,13)], [OAK2, OAKL], n=7)
def pier(p, x, z0, n, label='w'):
    rnd = random.Random(9)
    for k in range(n*3): z = z0-(k+.5)*T/3; p.part('plank', label); p.board((x+rnd.uniform(-5,5), UP-10, z), (250+rnd.uniform(-12,12), 9, 38), rnd.choice((OAK,OAKL,OAK2)), chamfer=2, turn=rnd.uniform(-1.6,1.6))
    for q in (-1,1): p.part('beam', label); p.beam((x+q*96,UP-20,z0),(x+q*96,UP-20,z0-n*T),16,18,OAK2)

FOAM, FOAM2, SEA_, SEA2_ = h(34,1,84), h(34,1,62), h(36,3,26), h(36,3,36)
def crest(p, R, n=9, long=5.2, seed=0, period=180):
    """one sea that gets up, breaks along its top and goes under again. Drawn along x; it runs toward +z"""
    rnd = random.Random(seed); R.joint('c', None, (0,0,0)); xs = [(-.5+i/(n-1))*long*T for i in range(n)]; hi = [math.sin(math.pi*i/(n-1))**.8*(1+rnd.uniform(-.15,.15)) for i in range(n)]
    p.part('sea','c').glow('sea', 40); G = [[(x, 2, -70-20*q) for x, q in zip(xs, hi)], [(x, 26*q+2, -26) for x, q in zip(xs, hi)], [(x, 44*q+3, 6+8*q) for x, q in zip(xs, hi)], [(x, 30*q+2, 26+12*q) for x, q in zip(xs, hi)], [(x, 2, 40+10*q) for x, q in zip(xs, hi)]]
    p.skin(G, lambda i, k: (SEA_,SEA2_,FOAM2,SEA_)[i]); p.part('foam','c').glow('foam', 20)
    p.skin([[(x+rnd.uniform(-8,8), 46*q+4, 2+8*q-rnd.uniform(4,12)) for x, q in zip(xs[1:-1], hi[1:-1])], [(x+rnd.uniform(-8,8), 36*q+7, 24+12*q) for x, q in zip(xs[1:-1], hi[1:-1])], [(x+rnd.uniform(-10,10), 6, 44+rnd.uniform(6,34)) for x, q in zip(xs[1:-1], hi[1:-1])]], lambda i, k: (FOAM,FOAM2)[(i+k) % 2])
    def at(t): u = t/period; s = key(u,(0,.05),(.3,.7),(.5,1.15),(.62,1.),(.8,.35),(1,.05)); return {'c.scale': (.7+.3*key(u,(0,0),(.5,1),(1,1)), s, 1), 'c.move': (0, 0, -120+250*u), 'sea.fade': key(u,(0,1),(.2,.1),(.7,.1),(.95,1)), 'foam.fade': key(u,(0,1),(.32,1),(.48,0),(.7,.2),(.92,1))}
    R.sampled('run', at, period, 5)
def burst(p, rad=196., wide=1.04, empty=False):
    """the floor has given way: board by board along the grain, each broken where it broke, its end sprung up; between them it goes down to the black water under the inn"""
    rnd = random.Random(12); rows = []; z = -rad-6
    while z < rad+6: q = math.sqrt(max(.10, 1-((z+16)/(rad+22))**2)); rows.append((z+16, -q*rad*wide*rnd.uniform(.86,1.18), q*rad*wide*rnd.uniform(.86,1.18))); z += 32
    P = lambda x, y, z: (x, UP+y, z); p.part('dark', priority=0); rim = []
    for z, l, r in rows: rim += [(l, z-15), (l, z+15)]
    for z, l, r in rows[::-1]: rim += [(r, z+15), (r, z-15)]
    p.pane([P(x,1.2,z) for x, z in rim], h(4,2,4)); DEEP = 1.8          # (a floor in this client hides what lies under it: water drawn at 74 below was not seen. So it is black to the edge, and the water stands in the middle of the black)
    p.part('water', priority=1); near = lambda q: [P(x*q,DEEP+(1-q)*4,z*q) for x, z in rim]; p.pane(near(.93), h(36,3,12)); p.pane(near(.87), h(35,3,21)); p.pane(near(.74), h(35,3,27)); p.pane(near(.5), h(35,2,32))
    for k in range(26 if empty else 22):          # light on the water, more of it near the edge, where one sees it round him
        a_ = math.tau*k/22+rnd.uniform(-.1,.1); q = rnd.uniform(.5,.86) if k < 22 else rnd.uniform(.1,.4); x, z_ = q*rad*wide*math.sin(a_), q*rad*math.cos(a_); L_ = rnd.uniform(12,34); p.pane([P(x-L_,DEEP+2.6,z_),P(x,DEEP+2.6,z_+4.5),P(x+L_,DEEP+2.6,z_-1),P(x,DEEP+2.6,z_-3.5)], h(34,2,rnd.choice((44,52,62))))
    p.part('board', priority=4); C_ = (h(5,4,15),h(5,4,18),h(5,4,22),h(4,4,13))
    for i, (z, l, r) in enumerate(rows):
        for s, e in ((-1,l),(1,r)):
            L_ = rnd.uniform(60,140); hi = rnd.choice((8,16,28,42,58)); c = rnd.choice(C_); x0, x1 = e-s*rnd.uniform(-4,30), e+s*L_; tilt = rnd.uniform(-7,7)
            v = [[(x0-s*rnd.uniform(0,16), UP+hi+4+tilt*.4, z-14), (x0+s*rnd.uniform(0,22), UP+hi+4-tilt*.4, z+14), (x1, UP+5, z+14), (x1, UP+5, z-14)]]; v.insert(0, [(x, y-5.5, z_) for x, y, z_ in v[0]]); p.solid(v, c, top=lighter_(c, 5), bottom=c)
            if rnd.random() < .35: x = e+s*rnd.uniform(10,50); p.beam((x,UP+3,z-rnd.uniform(6,16)),(x-s*rnd.uniform(30,60),UP+rnd.uniform(14,46),z+rnd.uniform(-20,20)),12,5,lighter_(c,9),taper=.3)
    for s, (z, l, r) in ((-1,rows[0]),(1,rows[-1])):          # across the grain the boards split along their length
        x = l+6
        while x < r-16: L_ = rnd.uniform(40,100); z_ = z+s*rnd.uniform(22,38); w = rnd.uniform(14,26); hi = rnd.choice((3,5,9,14)); c = rnd.choice(C_); v = [[(x,UP+hi+3,z_-w/2),(x+L_,UP+rnd.uniform(3,9),z_-w/2+rnd.uniform(-7,7)),(x+L_*rnd.uniform(.8,1),UP+rnd.uniform(3,8),z_+w/2),(x+rnd.uniform(2,16),UP+hi+3,z_+w/2)]]; v.insert(0, [(a_, b_-5, c_) for a_, b_, c_ in v[0]]); p.solid(v, c, top=lighter_(c,5), bottom=c); x += L_*rnd.uniform(.7,1.05)



def upright(p, rad=196., wide=1.04, n=15, seed=4, k_=1.):
    """boards torn loose that stand up out of the edge: thick, split at the end, pale where they broke"""
    rnd = random.Random(seed); PALE = (h(7,3,46), h(7,3,40), h(6,3,50))
    for k in range(n):
        a = math.tau*(k+.5)/n+rnd.uniform(-.3,.3)
        if min(abs((math.degrees(a)-g+180) % 360-180) for g in (-46,47,-139,133)) < 24: continue
        r = rad*rnd.uniform(.98,1.1); base = np.array((r*wide*math.sin(a), UP-4, r*math.cos(a))); steep = math.radians(rnd.uniform(34,68)); L_ = rnd.choice((60,85,120,170,225))*rnd.uniform(.85,1.1)*k_; b_ = a+rnd.uniform(-.5,.5); d = np.array((math.sin(b_)*math.cos(steep), math.sin(steep), math.cos(b_)*math.cos(steep))); s_ = np.array((math.cos(b_),0,-math.sin(b_))); n_ = np.cross(s_, d); w, th = rnd.choice((9,14,19,25)), 6.; c = rnd.choice((h(5,4,20),h(5,4,24),h(5,4,17),h(4,4,22)))
        sec = lambda t_, q, sh=0.: [tuple(base+d*(L_*t_)+s_*(w*q*x+sh)+n_*(th*y)) for x, y in ((-1,-1),(1,-1),(1,1),(-1,1))]; p.part('stand', priority=5); p.solid([sec(0,1), sec(.72,1), sec(.76,.98)], [c, lighter_(c,4)], bottom=False, top=PALE[0])
        for q, u, sh in ((.42,1.05,-w*.5),(.3,.92,w*.45),(.2,1.12,w*.05)): p.solid([sec(.74,q,sh), sec(u,q*.25,sh*rnd.uniform(.8,1.3))], rnd.choice(PALE), bottom=False)


def heaved(p, rad, wide=1.05, seed=3, up=1.):
    """whole pieces of the floor, boards still side by side, pushed up from below: they hang on their outer edge and their broken inner ends stand in the air. At the corners, where nobody stands to fight"""
    rnd = random.Random(seed); C_ = (h(4,4,18),h(4,4,21),h(4,4,16),h(4,4,23)); PALE = (h(7,3,46), h(7,3,40), h(6,3,50))
    for a, n, tilt in ((-46,5,40),(47,4,30),(-139,4,26),(133,6,46)):
        a = math.radians(a); d = np.array((math.sin(a),0,math.cos(a))); s_ = np.array((math.cos(a),0,-math.sin(a))); tl = math.radians(tilt*up); hinge = d*np.array((rad*wide,1,rad))*1.30+(0,UP+2,0); into = -d*math.cos(tl)+np.array((0,math.sin(tl),0)); n_ = d*math.sin(tl)+np.array((0,math.cos(tl),0)); w = 21.; p.part('heaved', priority=5)
        for k in range(n):
            x = (k-(n-1)/2)*w*2; L_ = rnd.uniform(.62,1.12)*(150 if n > 4 else 125)*(1-.12*abs(k-(n-1)/2)); c = C_[(k*3+n) % 4]; o = -rnd.uniform(0,16)
            sec = lambda q, e0=0., e1=0., m=1.: [tuple(hinge+s_*(x+(w-.8)*sx*m)+into*(q+(e0 if sx < 0 else e1))+n_*(sy*5.5)) for sx, sy in ((-1,-1),(1,-1),(1,1),(-1,1))]
            e = rnd.uniform(-12,12); p.solid([sec(o), sec(L_,-e,e)], [c], bottom=False, top=PALE[k % 3])
            for u in (-.45,.4): q = rnd.uniform(14,38); b0 = hinge+s_*(x+w*u)+into*(L_-6); p.beam(tuple(b0), tuple(b0+into*q+s_*rnd.uniform(-5,5)), rnd.uniform(11,17), 7, PALE[(k+1) % 3], taper=.2)
        c0 = hinge+into*62-n_*13; p.beam(tuple(c0-s_*(n*w+8)), tuple(c0+s_*(n*w-6)), 14, 12, h(5,4,12))


def churn(p, R, rad=150., n=9, period=90):
    """where he comes through the water works: arcs of foam that open round him, one after another, and drops that jump"""
    rnd = random.Random(8); FO = (h(34,1,82), h(34,1,64), h(35,2,50))
    for k in range(n):
        a0 = math.tau*k/n+rnd.uniform(-.2,.2); w = rnd.uniform(.32,.6); r = rad*rnd.uniform(.62,.92); c = (r*math.sin(a0), UP+3.4, r*math.cos(a0)); R.joint(f'a{k}', None, c); p.part('foam', f'a{k}').glow(f'a{k}', 30); m = 6
        ring = lambda q, j: (r*q*math.sin(a0-w/2+w*j/(m-1)), UP+3.4+(q-1)*8, r*q*math.cos(a0-w/2+w*j/(m-1)))
        th = [.012+.05*math.sin(math.pi*j/(m-1)) for j in range(m)]; I = p.pts([ring(1-th[j], j) for j in range(m)]); O_ = p.pts([ring(1+th[j]*1.5, j) for j in range(m)]); k0 = len(p.F)
        for j in range(m-1): p.tri(I[j], I[j+1], O_[j+1], FO[(j+k) % 2]); p.tri(I[j], O_[j+1], O_[j], FO[(j+k) % 2])
        p._look(k0, None, np.array((0,-1e5,0)))
        if k % 2 == 0: R.joint(f'd{k}', None, (c[0]*1.1, UP+6, c[2]*1.1)); p.part('drop', f'd{k}').glow('drop', 30); x, y, z = c[0]*1.1, UP+6, c[2]*1.1; q = rnd.uniform(4,7); V_ = p.pts([(x-q,y,z-q*.6),(x+q,y,z-q*.4),(x,y,z+q),(x,y+q*2.2,z)]); [p.tri(V_[i],V_[j],V_[l],FO[0]) or p.tri(V_[i],V_[l],V_[j],FO[0]) for i, j, l in ((0,1,3),(1,2,3),(2,0,3))]
    def at(t):
        q = {}
        for k in range(n):
            u = ((t/period)+k*.37) % 1; s = .8+.5*u; q[f'a{k}.scale'] = (s, 1, s); b = math.tau*k/n; q[f'a{k}.move'] = (22*u*math.sin(b), 0, 22*u*math.cos(b)); q[f'a{k}.fade'] = key(u,(0,1),(.18,0),(.55,.1),(1,1))
            if k % 2 == 0: v = ((t/period)+k*.23) % 1; j_ = max(0, 1-abs(v-.3)/.3); q[f'd{k}.move'] = (16*v*math.sin(b), 74*4*(v/.6)*(1-v/.6)*.25*4*.35 if v < .6 else -20, 16*v*math.cos(b)); q[f'd{k}.scale'] = (1,1,1) if v < .6 else (.03,.03,.03)
        return q
    R.sampled('work', at, period, 3)


def lighter_(c, d): hh, ss, ll = (int(v) for v in split(c)); return h(hh, ss, max(2, min(120, ll+d)))
def stumps(p, side):
    """where the wall stood: the feet of its posts, torn off, and boards that hang out over the sea"""
    rnd = random.Random(side); L_ = (W if side in 'NS' else D)*T; o = OUT[side]; P = lambda s, d, y: (s, UP+y, o[1]*(D*T+d)) if side in 'NS' else (o[0]*(W*T+d), UP+y, s); s = -L_+20
    while s < L_-10:
        p.part('stump'); hh = rnd.choice((18,30,44,70,104)); q = P(s, -8, 0); p.solid([[(q[0]+dx*(1 if j == 0 else rnd.uniform(.3,1)), q[1]+(0 if j == 0 else hh*rnd.uniform(.65,1.2)), q[2]+dz*(1 if j == 0 else rnd.uniform(.3,1))) for dx, dz in ((-11,-11),(11,-11),(11,11),(-11,11))] for j in (0,1)], [OAK2, OAKL], top=h(7,4,46), bottom=False)
        if rnd.random() < .75: s2 = s+rnd.uniform(18,46); a, b = P(s2,-26,1), P(s2+rnd.uniform(-14,14),rnd.uniform(26,78),rnd.uniform(-10,2)); p.part('board'); p.beam(a, b, rnd.uniform(18,28), 7, rnd.choice((OAK,OAK2,OAKL)), chamfer=1.5, taper=rnd.uniform(.4,.9))
        if rnd.random() < .4: c = P(s+40,-10,0); p.part('plaster'); p.solid([[(c[0]+r_*dx, c[1]+y, c[2]+r_*dz) for dx, dz in ((-1,-.7),(.8,-1),(1,.8),(-.7,1))] for r_, y in ((rnd.uniform(9,16),0),(rnd.uniform(4,9),rnd.uniform(6,12)))], h(8,1,64), bottom=False)
        s += rnd.uniform(46,92)
