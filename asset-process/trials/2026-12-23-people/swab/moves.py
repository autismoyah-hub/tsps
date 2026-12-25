"""The Swab. Idle: two strokes with the mop, a look at you, on. Walk: the game's own legs (819), the mop pushed ahead over the floor. Attack: the game's great maul blow (7516), the whole of it, feet and hips and all, begun and ended on the wet floor; the cords come late."""
import math, numpy as np
from osrskit.player import Player
from osrskit.rig import key, more, between
from build import AX, UP, FIST, HEAD
R = Player(figure='.', name='swab'); R.shaft, R.edge = AX, UP; S, T = math.sin, math.tau; A = R.pose(808); feet = R.soles(A); n_ = lambda v: np.asarray(v, float)/np.linalg.norm(v)
C0, PIV = FIST + AX*HEAD, np.array(R.J['heldL']['pivot'], float)
def turn(a, b):
    a, b = n_(a), n_(b); v = np.cross(a, b); c = float(a@b); K = np.array(((0,-v[2],v[1]),(v[2],0,-v[0]),(-v[1],v[0],0))); return np.eye(3) + K + K@K/(1+max(c, -.98))
CORD = R.V[R.L == 161]
def along(p): return R.frame(p, 'heldR')[0] @ AX
def cords(p, way):                                          # the cords hang from the collar their own way
    M, t = R.frame(p, 'heldR'); C = M @ C0 + t; a = M @ AX; d = n_(way); c = float(a@d)
    if c < math.cos(math.radians(80)): d = n_(a*math.cos(math.radians(80)) + n_(d - a*c)*math.sin(math.radians(80)))
    for _ in range(12):                                      # laid on the floor, not through it
        Q = turn(a, d) @ M; low = min((Q @ (q - C0) + C)[1] for q in CORD)
        if low > -1: break
        d = n_(d + np.array((0, .09, 0)))
    R.put(p, 'heldL', C + Q @ (PIV - C0), Q); return p
def mop(p, C, tilt, left=-40):                              # collar at C, the pole leaning by tilt: a direction from the head up to the hands
    d = -n_(tilt); r = R.grip(p, tuple(np.array(C, float) - d*HEAD), tuple(d), (0,.4,-1), left=left, pole=(-1,-.5,.25), poleL=(1,-.35,.3), under=True); return r
L = 288
def stroke(t):                                              # -> x of the collar, how it goes
    x = key(t, (0,-16),(30,26),(62,-34),(94,26),(122,-16),(L,-16)); return x, key(t+3, (0,-16),(30,26),(62,-34),(94,26),(122,-16),(L,-16)) - key(t-3, (0,-16),(30,26),(62,-34),(94,26),(122,-16),(L,-16))
def idle(t):
    x, v = stroke(t); k = lambda *q: key(t, *q); up = k((122,0),(142,1),(214,1),(238,0)); b = S(T*t/65); p = dict(A)
    more(p, {'torso': (-15+9*up+.8*b, -x*.32*(1-up), -x*.10), 'head': (9-8*up, x*.2*(1-up) + up*k((142,14),(170,14),(182,-16),(206,-16),(214,0)), 0)})
    mop(p, (x-2, 13, -78 + abs(x)*.25), (-x*.004-.02, .92, .36+.03*up)); return cords(p, (-v*.05, -.42, -.75))
hold = [6]*20 + [10]*2 + [8]*6 + [6]*4 + [8]*6 + [6]*4 + [4]; hold[-1] = L - sum(hold[:-1]); assert hold[-1] == 4
ts = [sum(hold[:i]) for i in range(len(hold))]; R.clip('idle', L, {t: idle(t) for t in ts}, loop=True, hold=hold, ease='hold')
K = R.keys(819); WL = sum(h for _, h, _ in K)
def step(c, q):
    p = dict(q); w = S(T*c/WL); more(p, {'torso': (-13,0,0), 'head': (8,0,0)}); mop(p, (-2+7*w, 13, -80+3*S(2*T*c/WL)), (.02,.92,.37)); return cords(p, (-.25*S(T*(c-6)/WL), -.38, .55))          # pushed: the cords trail back under it
R.clip('walk', WL, {c: step(c, q) for c, _, q in K}, loop=True, hold=[h for _, h, _ in K], ease='hold')
# ---- the blow: every key of the real one; only what is in the hand is ours
MAN = Player(21003); Q = MAN.keys(7516); E = sum(h for _, h, _ in Q); P0 = idle(0); D0 = along(P0); N = len(Q); P, D = [], []
for i, (c, h, q) in enumerate(Q):
    a = MAN.frame(q, 'heldR')[0] @ MAN.shaft; p = R.pose(7516, i, held=False); p['heldR'] = p['heldL'] = (0.,0.,0.); w = key(c, (0,1),(12,0),(E-16,0),(E,1))
    if w > 0: p = between(p, {**P0}, w)
    side = 4*w*(1-w); d = n_(a*(1-w) + D0*w + np.array((-1.,.1,.2))*side*.9) if w > 0 else a          # from the floor it comes round by his right side, not through him
    R.aim(p, 'heldR', AX, d); f = R.world(p, 'heldR'); C = f + d*HEAD
    if C[1] < 11:                                           # the head stays on the floor, not in it
        y = (11 - f[1])/HEAD; g = math.sqrt(max(0, 1-y*y)); o = n_((d[0],0,d[2])); d = np.array((o[0]*g, y, o[2]*g)); R.aim(p, 'heldR', AX, d)
    P.append(p); D.append(d); print(i, c, h, 'collar', [round(v) for v in R.world(p,'heldR')+d*HEAD], round(w,2))
for i, p in enumerate(P):
    late = D[max(0, i-1)]; low = max(0, 1 - (R.world(p,'heldR')+D[i]*HEAD)[1]/34); fl = n_((D[i][0], 0, D[i][2]-.01)); way = n_(D[i] + 1.1*(late-D[i])*(1-low)); way = way*(1-low) + (fl*.9 + np.array((0,-.32,0)))*low; cords(p, way if 0 < i < N-1 else (0,-.42,-.75) if i == 0 else way)
R.clip('attack', E, {c: p for (c, h, _), p in zip(Q, P)}, hold=[h for _, h, _ in Q], ease='hold', priority=6)
# ---- killed: the game's own clip, the mop kept in the hand and its cords hanging from it
def carry(name, seq, prio, late=22, **k):
    Z = R.keys(seq); L_ = sum(h for _, h, _ in Z); out = {}
    for c, h, q in Z:
        p = dict(q); p['heldL'] = (0.,0.,0.); p.pop('heldL.move', None); d = along(p); w = key(c, (0,.95),(late,0))          # out of how he stands, leaning on the mop: at once in the game's own first key he jumped three quarters of his height (23 December)
        if w > 0: g = n_(d*(1-w) + D0*w + np.array((-1.,.1,.2))*3.6*w*(1-w)); p = between(p, {**P0, 'heldL': (0.,0.,0.)}, w); p.pop('heldL.move', None); R.aim(p, 'heldR', AX, g); d = g
        f = R.world(p, 'heldR'); C = f + d*HEAD
        if C[1] < 9 or (f - d*44)[1] < 3:                    # neither end of the pole in the floor
            y = max((9-f[1])/HEAD, min(d[1], (f[1]-3)/44)); g = math.sqrt(max(0, 1-y*y)); o = n_((d[0]+1e-3, 0, d[2])); d = np.array((o[0]*g, y, o[2]*g)); R.aim(p, 'heldR', AX, d)
        low = max(0, 1-(f+d*HEAD)[1]/60); out[c] = cords(p, n_(np.array((0,-1.,0))*(1-low) + n_((d[0], -.1, d[2]))*low + .4*d))
    R.clip(name, L_, out, hold=[h for _, h, _ in Z], ease='hold', priority=prio, **k)
def flinch(t, L_):                                   # 23 December: the game's staff block (420) began 63 in the hundred of his height away from how he stands and the pole went through him. His own now: from the mop, a start back, the pole jerked up between you and him, and down on the wet floor again
    c = key(t, (0,.3),(4,.75),(8,1),(16,.94),(46,.8),(61,.5),(91,.12),(L_,0)); late = key(t, (0,.05),(4,.45),(12,1),(46,.75),(61,.55),(91,.2),(L_,0)); p = more(dict(A), {'torso': (-15 + 24*c, 5.1 - 15*c, 1.6 + 5*c), 'head': (9 - 14*late, -3.2 + 12*late, 6*late)})
    mop(p, (-18 - 7*c, 13 + 30*c, -74 + 14*c), (.044 + .34*c, .92, .36 - .16*c)); return cords(p, (.25*c, -.42 - .5*c, -.75 + .55*late))
Z = R.keys(420); L_ = sum(h for _, h, _ in Z); H_ = [h for _, h, _ in Z]; print('420', H_)
R.clip('defend', L_, {c: flinch(c, L_) for c, _, _ in Z}, hold=H_, ease='hold', priority=5); carry('death', 836, 10, loop_frames=1); R.write('clips')
