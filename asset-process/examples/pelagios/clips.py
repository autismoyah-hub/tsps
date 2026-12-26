from types import SimpleNamespace
from osrskit.rig import carriage, strike, more
sn, T = math.sin, math.tau; BODY = SimpleNamespace(P=S.v, L=S.joint)            # for R.low: what is on each joint
FEET = {l[0]: (l, f, b) for l, f, _, b in legs}
def stand(p, off={}, who=('FL0', 'FR0', 'HL0', 'HR0')):
    """Every foot stays where it rests, moved by off[foot] (x, up, back) and tipped by an optional fourth number."""
    for n in who: l, f, b = FEET[n]; o = off.get(n, (0, 0, 0)); R.plant(p, l, tuple(a + c for a, c in zip(f, o)) if 0 else f, tuple(a + c for a, c in zip(f, o)), b, tip=o[3] if len(o) > 3 else 0)
    return p
def damp(t, t0, amp, per, life): return 0 if t < t0 else amp * math.exp(-(t - t0) / life) * sn(T * (t - t0) / per)

def lay(p):
    """The tail lies along the floor, neither in it nor over it."""
    for j in ('tail1', 'tail2', 'tail3'):
        for _ in range(24):
            lo = R.low(p, BODY, [j])
            if 0 <= lo <= 8: break
            a, b, c = p[j]; p[j] = (a - 2.8 if lo < 0 else a + 2.8, b, c)
    return p

# walk and idle: slow and heavy, the lamps and the tail come late
BACK, CY = 430, 64
base = carriage(legs, BACK, 'heavy', pelvis='hip', between=['loin'], neck=['neck'], head='head', tail=['tail1', 'tail2', 'tail3'], duty=.62, low=.05)
def body(u): return more(base(u), {'jaw': (-4-4*sn(2*T*u+1), 0, 0), 'lureL': (10*sn(2*T*u+.6), 0, 7*sn(T*u)), 'lureR': (10*sn(2*T*u+1), 0, 7*sn(T*u))})
g = gait(R, legs, CY, 4.0, .62, 44, body); R.sampled('walk', g, CY, 4)
def idle(t):
    u = t / 100; return stand({'hip.move': (0, -2-3*sn(T*u), 0), 'chest': (1.2*sn(T*u), 0, 0), 'neck': (1.8*sn(T*u-.7), 3*sn(T*u), 0), 'head': (2*sn(T*u-1.2), 2*sn(T*u-.4), 0), 'jaw': (-6-6*sn(T*u-1), 0, 0), 'lureL': (8*sn(T*u-1.6), 0, 6*sn(T*u)), 'lureR': (8*sn(T*u-2), 0, 6*sn(T*u+.5)),
        'tail1': (0, 6*sn(T*u), 0), 'tail2': (0, 8*sn(T*u-.8), 0), 'tail3': (0, 9*sn(T*u-1.6), 0)})
R.sampled('idle', idle, 100, 5)

def action(name, f, holds, **k): t, K = 0, {}; [K.__setitem__(sum(holds[:i]), f(sum(holds[:i]))) for i in range(len(holds))]; R.clip(name, sum(holds), K, False, holds, 'hold', **k)
A = strike(R, legs, BACK, 'rear', 100, .45, pelvis='hip', between=['loin'], stand=idle(0), k=.85, paws=(.8, -.1, 45))
# slam: rears, both fists come down at cycle 45. 90 cycles
def slam(t):
    p = A(t); more(p, {'neck': (key(t, (0, 0), (18, 6), (32, -14), (42, -18), (47, 10), (58, 6), (100, 0)), 0, 0), 'head': (key(t, (0, 0), (18, 8), (32, 0), (42, 2), (48, 6), (100, 0)), 0, 0)})
    p.update({'jaw': (key(t, (0, -6), (20, -8), (42, -30), (52, -24), (66, -8), (100, -6)), 0, 0), 'tail1': (key(t, (0, 0), (36, -14), (50, 18), (70, 4), (100, 0)), 0, 0), 'tail2': (key(t, (0, 0), (40, -12), (54, 22), (74, 2), (100, 0)), 0, 0), 'tail3': (key(t, (0, 0), (42, -8), (58, 20), (78, 0), (100, 0)), 0, 0)})
    for n, w in (('lureL', 0), ('lureR', 2)): p[n] = (key(t, (0, 0), (34 + w, -22), (42 + w, -26), (48 + w, 40), (100, 0)) + damp(t, 50 + w, 26, 16, 14), 0, 0)
    return p
action('attack', slam, A.hold)
# bite: the neck draws in, then the whole body goes forward and the jaw shuts at cycle 33. 75 cycles
def bite(t):
    f = key(t, (0, 0), (12, -.5), (27, -1), (31, 1), (42, .9), (75, 0))
    p = {'hip.move': (0, key(t, (0, 0), (26, -30), (31, -26), (42, -24), (75, 0)), -62*max(f, 0) - 40*min(f, 0)), 'hip': (key(t, (0, 0), (26, 4), (31, -7), (75, 0)), 0, 0), 'chest': (key(t, (0, 0), (26, 6), (31, -6), (75, 0)), 0, 0),
         'neck': (key(t, (0, 0), (26, 16), (31, -8), (42, -4), (75, 0)), damp(t, 34, 12, 14, 16), 0), 'head': (key(t, (0, 0), (26, 14), (31, 4), (75, 0)), damp(t, 34, 14, 14, 16), damp(t, 34, 10, 14, 16)), 'jaw': (key(t, (0, -6), (18, -12), (27, -44), (31, -46), (33, 9), (50, 8), (75, -6)), 0, 0),
         'tail1': (0, key(t, (0, 0), (26, 14), (36, -12), (75, 0)), 0), 'tail2': (0, key(t, (0, 0), (28, 14), (40, -16), (75, 0)), 0), 'tail3': (0, key(t, (0, 0), (30, 14), (44, -20), (75, 0)), 0)}
    for n in ('lureL', 'lureR'): p[n] = (key(t, (0, 0), (27, 24), (32, -34), (75, 0)) + damp(t, 33, 24, 15, 14), 0, 0)
    return stand(p)
action('attack2', bite, [4, 4, 4, 5, 5, 5, 4, 2, 3, 3, 3, 4, 4, 5, 5, 5, 5, 5])
# call of the lamps: rises, jaw wide, the two lights swing round before its face; the special's warning, four game ticks
def call(t):
    e = key(t, (0, 0), (30, 1), (92, 1), (120, 0)); sh = sn(T*t/9) * key(t, (0, 0), (38, 0), (46, 1), (84, 1), (94, 0))
    p = {'hip.move': (0, -34*e, 22*e), 'hip': (9*e, 0, 0), 'loin': (6*e, 0, 0), 'chest': (9*e, 1.5*sh, 2*sh), 'neck': (7*e, 2*sh, 0), 'head': (6*e, 2.5*sh, 3*sh), 'jaw': (key(t, (0, -6), (30, -14), (44, -46), (88, -46), (104, -8), (120, -6)) + 2*sh, 0, 0),
         'tail1': (12*e, 8*sn(T*t/40)*e, 0), 'tail2': (14*e, 12*sn(T*t/40-.8)*e, 0), 'tail3': (12*e, 16*sn(T*t/40-1.6)*e, 0)}
    for q, n in ((1, 'lureL'), (-1, 'lureR')): p[n] = (24*e*sn(T*t/30 + (0 if q > 0 else math.pi)) + 14*e, 0, 26*e*math.cos(T*t/30 + (0 if q > 0 else math.pi)))
    for j in ('tail1', 'tail2', 'tail3'):
        while R.low(p, BODY, [j]) < 0: a, b, c = p[j]; p[j] = (a - 1.4, b, c)
    return stand(p)
action('call', call, [4]*30)
# death: a blow, the arms give, the chest meets the floor, then the hips, a small rebound, the head rolls and the lamps go still
def death(t):
    k = key; dn = k(t, (0, 0), (10, .04), (24, .1), (44, .86), (50, 1), (56, .955), (64, 1), (160, 1)); hp = k(t, (0, 0), (30, .1), (52, .4), (70, 1), (76, .97), (82, 1), (160, 1)); jolt = k(t, (0, 0), (5, 1), (22, .3), (36, 0))
    p = {'hip.move': (0, -128*hp - 18*dn, 22*jolt - 24*dn), 'hip': (14*jolt - 17*dn*(1 - hp) - 4*hp, 0, 5*hp), 'loin': (6*jolt - 5*dn, 0, 0), 'chest': (10*jolt - 11*dn*(1-hp) - 3*hp, 0, -5*hp), 'neck': (20*jolt - 2*dn, 14*k(t, (0, 0), (50, 0), (84, 1)), 0), 'head': (16*jolt + 4*dn, 10*k(t, (0, 0), (56, 0), (90, 1)), 16*k(t, (0, 0), (50, 0), (88, 1))),
         'jaw': (-34*jolt - 12*k(t, (0, 0), (60, 0), (96, 1)) - 4, 0, 0), 'tail1': (k(t, (0, 0), (40, 16), (78, 2), (160, 2)), 10*hp, 0), 'tail2': (k(t, (0, 0), (44, 18), (86, 4), (160, 4)), 14*hp, 0), 'tail3': (k(t, (0, 0), (48, 16), (92, 6), (160, 6)), 18*hp, 0)}
    for n, w in (('lureL', 0), ('lureR', 4)): p[n] = (30*jolt - 18*dn + damp(t, 50 + w, 26, 20, 26), 0, (12 if w else -12)*dn)
    stand(p, {'FL0': (72*dn, 0, -34*dn), 'FR0': (-86*dn, 0, 10*dn), 'HL0': (40*hp, 0, -30*hp), 'HR0': (-46*hp, 0, 16*hp)})
    for _ in range(40):                                                        # the trunk comes down exactly onto the floor
        lo = R.low(p, BODY, ['hip', 'loin', 'chest', 'neck', 'head', 'jaw']); 
        if lo >= 1 or dn < .5: break
        x, u, b = p['hip.move']; p['hip.move'] = (x, u - lo + 1.5, b); stand(p, {'FL0': (72*dn, 0, -34*dn), 'FR0': (-86*dn, 0, 10*dn), 'HL0': (40*hp, 0, -30*hp), 'HR0': (-46*hp, 0, 16*hp)})
    if dn >= .5: lay(p)
    return p
action('death', death, [3, 3, 4, 5, 5, 5, 5, 4, 3, 3, 3, 3, 4, 4, 4, 4, 4, 4, 4, 4, 5, 5, 6, 6, 60], loop_frames=1)
print('walk reach', round(g.reach, 3)); R.write('clips', weighted=True)
