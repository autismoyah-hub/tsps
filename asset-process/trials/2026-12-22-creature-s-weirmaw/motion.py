"""How the Weirmaw moves. The mouth is the face: it breathes, gulps, slams and at last falls shut."""
import math
from osrskit.rig import footfalls, carriage, strike, more, key
S, TAU = math.sin, math.tau
BACKUP = 262                                              # the back's height, without its knobs
STANCE = {'FL0': (0,0,-26), 'FR0': (0,0,12), 'HL0': (0,0,14), 'HR0': (0,0,-12)}      # where the feet stand in the idle, from the rest point

def mouth(p, up=0, down=0, gorge=(0, 0, 0)):
    """up, down: how far the upper lip rises and the lower drops (degrees; minus shuts). Half of it in the brow, so that the skin rolls and does not fold."""
    return more(p, {'browU': (up*.42, 0, 0), 'lipU': (up*.58, 0, 0), 'browD': (-down*.42, 0, 0), 'lipD': (-down*.58, 0, 0), 'gorge.move': gorge})

def make(R, LEGS, s):
    R.fade('body', [s.glows['body']]); reach = {}
    def stand(p, off=None, name=''):
        for l, f, ph, b in LEGS:
            o = (off or STANCE).get(l[0], (0, 0, 0)); r = R.plant(p, l, f, tuple(a + c for a, c in zip(f, o)), b); reach[name] = max(reach.get(name, 0), round(r, 3))
        return p
    # ---- idle: a slow bellows, the lower lip a little behind the upper, the gill bars drawn back with each breath; once a round it gulps
    N = 112
    def idle(t):
        u = t / N; br = S(TAU*u*2); late = S(TAU*u*2 - .9)
        g = key(t, (0, 0), (68, 0), (74, 1), (80, .85), (90, -.12), (98, 0), (N, 0)); look = key(t, (0, 0), (16, 0), (28, 1), (50, 1), (62, 0), (N, 0))
        p = {'pelvis.move': (0, -17 - 1.5*br, 0), 'pelvis': (1, 0, 0), 'chest.move': (0, 2.2*br, 0), 'chest': (-1 + 1.2*br - 4*g, 4 + 5*look, 1.5*look), 'loin': (0, 2*look, 0), 'tail': (3*late, 7*S(TAU*u) - 5*look, 0)}
        mouth(p, 3 + 4*br - 26*g, 3 + 4*late - 22*g, (0, 0, 3*br + 9*g)); return stand(p, name='idle')
    R.sampled('idle', idle, N, 4)
    # ---- walk
    CYC = 44; base = carriage(LEGS, BACKUP, 'heavy', between=['loin'], tail=['tail'], low=.07, side=.06, roll=6, bob=.075, nod=15, shoulders=13, hips=8)
    def trunk(u):
        p = base(u); return mouth(p, -2 + 6*S(2*TAU*u - 1.2), -8 + 7*S(2*TAU*u - 2.0), (0, 2*S(2*TAU*u), 0))
    # the kit's gait with one thing more: a lead for each pair of legs. The hind feet stand further back, or the thigh folds into the shin and the knee turns inside out
    half = 4.0*128/104*CYC*.6/2; far = 0; W = footfalls(LEGS)
    def g(t):
        nonlocal far; u = (t/CYC) % 1; pose = dict(trunk(u))
        for l, f, ph, b in W:
            w = (u + ph) % 1; lead = 20 if l[0][0] == 'H' else -4
            if w < .6: back, up, tip = -half + 2*half*w/.6, 0, 0
            else: q = (w - .6)/.4; e = q*q*(3 - 2*q); back, up = half - 2*half*e, 24*S(math.pi*q)**.8; tip = -14*S(math.pi*min(1, q*1.6)) if q < .62 else 7*S(math.pi*(q - .62)/.38)
            far = max(far, R.plant(pose, l, f, (f[0], f[1] + up, f[2] + back + lead), b, tip=tip))
        return pose
    R.sampled('walk', g, CYC, 4); print('walk reach', round(far, 3))
    # ---- attack: sinks back with the mouth wide, shoots out, shuts on you, swallows with the lips closed, opens again
    A = strike(R, LEGS, BACKUP, 'hop', length=66, between=['loin'], stand=idle(0), stance=[STANCE[l[0][0]] for l in LEGS], k=.62, tail=['tail'])
    def lift(p, gap=0):                                    # nothing of the lower lip goes into the floor
        lo = R.low(p, s, ['lipD', 'browD', 'chest'])
        if lo < gap: v = p['chest']; p['chest'] = (v[0] - (lo - gap)*.33, *v[1:])
        return p
    def attack(t):
        k = lambda *q: key(t, (0, 0), *q, (A.length, 0)); G, o, H = A.gather, A.top, A.hit; p = A(t)
        up = k((G, 26), (o, 30), (H, -66), (H + 6, -60), (H + 12, -67), (H + 20, -56), (H + 32, 6)); dn = k((G, 12), (o, 16), (H, -50), (H + 12, -52), (H + 20, -42), (H + 32, 5))
        mouth(p, up, dn, (0, 0, k((G, 10), (H, -10), (H + 8, 10), (H + 14, -4), (H + 22, 12), (H + 32, 0)))); return lift(more(p, {'chest': (0, 0, k((H, 0), (H + 6, 7), (H + 13, -7), (H + 20, 3)))}))
    R.clip('attack', A.length, {t: attack(t) for t in A.times}, hold=A.hold, ease='hold', priority=6); print('attack hits', A.hit, 'reach', round(A.reach, 3), A.worst)
    # ---- being hit: the lips snap to, the fore end is thrown up and aside, one fore foot comes back
    DN = 48
    def hit(t):
        w = key(t, (0, 0), (6, 1), (11, 1.05), (20, .55), (DN, 0)); p = {j: tuple(v) for j, v in idle(0).items()}
        more(p, {'pelvis.move': (-16*w, -10*w, 58*w), 'pelvis': (7*w, 0, 3*w), 'loin': (6*w, -4*w, 0), 'chest': (9*w, -9*w, -7*w), 'tail': (-18*w, 10*w, 0)})
        m = key(t, (0, 0), (5, 1), (13, 1), (18, -.35), (30, .1), (DN, 0)); mouth(p, -40*m, -34*m, (0, 0, 10*m)); f = key(t, (0, 0), (3, 0), (9, 1), (24, 1), (34, 0), (DN, 0)); lift = key(t, (0, 0), (3, 0), (6, 26), (9, 0), (24, 0), (29, 22), (34, 0), (DN, 0))
        return stand(p, {**STANCE, 'FL0': (0, lift, -26 + 62*f)}, 'hit')
    T = [0, 3, 6, 9, 13, 17, 21, 25, 29, 33, 37, 41, 45]; R.clip('hit', DN, {t: hit(t) for t in T}, hold=[b - a for a, b in zip(T, T[1:] + [DN])], ease='hold', priority=6)
    # ---- death: it gapes at the sky, the fore legs go from under it, the belly comes down, the mouth falls shut like an empty sack; then it fades
    DL = 132; TR = ['pelvis', 'loin', 'chest', 'browD', 'lipD', 'lipU', 'tail']
    K0 = idle(0); K1 = mouth({'pelvis.move': (0, -6, 26), 'pelvis': (12, 0, 0), 'loin': (6, 0, 0), 'chest': (10, 6, 4), 'tail': (-22, 0, 0)}, 26, 14); stand(K1)
    K2 = mouth({'pelvis': (-7, 0, 2), 'loin': (-3, 0, 0), 'chest': (-3, 4, 3), 'tail': (10, 0, 0)}, 12, -4); K2['pelvis.move'] = (0, -R.low(K2, s, TR) - 2, -10)
    for l, f, ph, b in LEGS: o = STANCE[l[0]]; R.plant(K2, l, f, (f[0], 0, f[2] + o[2] + (-22 if l[0][0] == 'F' else 0)), b)
    K3 = mouth({'pelvis': (0, 0, 8), 'loin': (0, 0, 2), 'chest': (1, 8, 3), 'tail': (4, 14, 0)}, -52, -22); K3['pelvis.move'] = (6, -R.low(K3, s, TR) - 3, -12); 
    for l, f, ph, b in LEGS:                                # flung out: the fore legs ahead beside the jaw, the hind legs behind, one of each further than its fellow
        fore = l[0][0] == 'F'; left = l[0][1] == 'L'; R.plant(K3, l, f, (f[0], 0, f[2] + (-58 if fore else 74) + (14 if left else -8)), b, tip=0 if fore else -8)
        K3[l[0]] = (K3[l[0]][0], 0, (-12 if left else 12) if fore else (-16 if left else 16)); lo = R.low(K3, s, l); v = K3[l[0]]
        for _ in range(60):
            if abs(R.low(K3, s, l) - 1) <= 1.5: break
            v = K3[l[0]]; q = 1 if left else -1; K3[l[0]] = (v[0], 0, v[2] - q*(1 if R.low(K3, s, l) < 0 else -1))
    mix = lambda a, b, w: {k: tuple(x + (y - x)*w for x, y in zip(a.get(k, (0, 0, 0)), b.get(k, (0, 0, 0)))) for k in set(a) | set(b)}
    H = [3]*4 + [2]*10 + [3]*9 + [4]*6; H += [5]*((DL - sum(H)) // 5); H[-1] += DL - sum(H); T = [sum(H[:i]) for i in range(len(H))]
    def death(t):
        p = mix(K0, K1, key(t, (0, 0), (8, 1.06), (12, 1))) if t <= 14 else mix(K1, K2, key(t, (14, 0), (17, .15), (26, 1.05), (30, 1))) if t <= 32 else mix(K2, K3, key(t, (32, 0), (40, .3), (52, 1.04), (58, 1)))
        lo = R.low(p, s, TR + [a for l in LEGS for a in l[0]])
        if lo < -3: v = p['pelvis.move']; p['pelvis.move'] = (v[0], v[1] - lo - 3, v[2])
        p['body.fade'] = key(t, (0, 0), (92, 0), (T[-1], 1)); return p
    R.clip('death', DL, {t: death(t) for t in T}, hold=H, ease='hold', priority=10, loop_frames=1)
    print('reach', reach, 'rest low', {j: round(R.low(K3, s, [j])) for j in ('lipD', 'lipU', 'chest', 'pelvis', 'FL2', 'HL2')})
    R.pins(s); m = s.finish(R.numbers()); m.save('model.bin'); R.write('clips')
