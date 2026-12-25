"""Nan Latch: bent under the door, a hand on each rope. Now and then she knocks on it, listens, and is satisfied. Her walk is the game's own (819), bent, her hands on the ropes."""
import numpy as np, math
from osrskit.player import Player
from osrskit.rig import key, more
R = Player(figure='.', name='latch'); S, T = math.sin, math.tau; A = R.pose(808); feet = R.soles(A); BEND = -20
HOLD = {'R': (-14, 146, -20), 'L': (14, 146, -20)}                         # on the still body: the rope before each shoulder
def arms(p, right=None):
    for s in 'RL': R.touch(p, s, 'torso', HOLD[s], pole=((-1 if s == 'R' else 1)*.9, -1, .15))
    if right is not None: at, w = right; M, t = R.frame(p, 'torso'); a = R.fist(p, 'R'); R.reach(p, ('shoulderR','elbowR','handR'), tuple(np.array(a)*(1-w) + (M @ np.array(at, float) + t)*w), (-1, .2*w-.8*(1-w), .1))
    return p
def bent(p, d=0., yaw=0., roll=0., down=0., head=(0,0,0)): return more(p, {'torso': (BEND+d, yaw, roll), 'head': (-(BEND+d)*.62+head[0], head[1], head[2])})
L = 330
def idle(t):
    b = S(T*t/75); k = lambda *q: key(t, *q); up = k((110,0),(128,1),(176,1),(196,0)); kn = sum(max(0, 1-abs(t-c)/5) for c in (138,150,162)); li = k((166,0),(182,1),(232,1),(250,0)); hitch = k((20,0),(28,1),(34,-.3),(42,0))
    p = bent(dict(A), 1.2*b + 7*hitch, -5*up - 3*li, 2*li, .6*b - 4*hitch, (-3*b + 3*li + 5*k((236,0),(242,1),(250,0),(256,1),(264,0)), -26*up*(1-li) - 34*li, 8*li))
    return arms(p, ((-31, 164, 10+7*kn), up) if up > 0 else None)
hold = [10]*2 + [4]*6 + [11]*6 + [4]*31 + [6]*5 + [4]*8 + [10]*3 + [4]; ts = [sum(hold[:i]) for i in range(len(hold))]; print(sum(hold))
assert sum(hold) == L; R.clip('idle', L, {t: idle(t) for t in ts}, loop=True, hold=hold, ease='hold')
K = R.keys(819)
def step(c, h, q): p = dict(q); w = {j: q[j] for j in q}; more(p, {'torso': (BEND, 0, 0), 'head': (-BEND*.62, 0, 0)}); return arms(p)
R.clip('walk', sum(h for _, h, _ in K), {c: step(c, h, q) for c, h, q in K}, loop=True, hold=[h for _, h, _ in K], ease='hold'); R.write('clips')
