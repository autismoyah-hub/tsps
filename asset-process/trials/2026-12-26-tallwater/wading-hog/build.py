"""The wading hog: skin from body.py, its own skeleton, idle, walk, attack. `osrs.py build` runs this. ATTACK=paw|toss|.. in the environment tries another real blow."""
import math, os
from body import *
from osrskit.rig import Rig, gait, carriage, strike, more, key
from osrskit.onto import strut

R = Rig('wadinghog'); J = lambda n, p, x, u, b: R.joint(n, p, (x, u + UP, b))
J('pelvis', None, 0, 152, 66); J('loin', 'pelvis', 0, 156, 36); J('chest', 'loin', 0, 156, 6); J('neck', 'chest', 0, 162, -50); J('head', 'neck', 0, 160, -74); J('tail', 'pelvis', 0, 178, 84)
LEGS = []
for q, S in ((1, 'L'), (-1, 'R')):
    J('ear' + S, 'head', q*11, 178, -80)
    for n, up, P, foot, bend in (('F' + S, 'chest', ((23, 178, -24), (23, 74, -28), (23, 17, -26)), -31, -1), ('H' + S, 'pelvis', ((23, 180, 58), (23, 72, 83), (23, 17, 67)), 61, 1)):
        js = [n + str(i) for i in range(3)]
        for i, (j, (x, u, b)) in enumerate(zip(js, P)): R.joint(j, js[i - 1] if i else up, (q*x, u, b))
        LEGS.append((js, (q*23, 0, foot), None, bend))

# drawn on straight legs; it rests on bent ones, so that it can step
rest = {'pelvis.move': (0, -7, 0)}
for l, f, _, b in LEGS: R.plant(rest, l, f, f, b)
R.bake(s, rest); R.pins(s)
m = s.finish(R.numbers()).even(1); m.save('model.bin'); print(len(s.F), 'faces')

BACK_, CY = 220, 44; S_, T = math.sin, math.tau
base = carriage(LEGS, BACK_, 'heavy', between=['loin'], neck=['neck'], head='head', tail=['tail'], low=.03)


def trunk(u): return more(base(u), earL=(5*S_(2*T*u - 1.4), 0, 4*S_(T*u - .8)), earR=(5*S_(2*T*u - 1.7), 0, 4*S_(T*u - .8)), tail=(0, 14*S_(T*u), 0))


# legs this long meet under the belly: in the walk the fore feet go a little ahead and in, the hind feet back and out
WALK = [(js, (f[0] + (1 if f[0] > 0 else -1)*(4 if js[0][0] == 'H' else -4), 0, f[2] + (6 if js[0][0] == 'H' else -6)), a, b) for js, f, a, b in LEGS]
g = gait(R, WALK, CY, 4.0, .58, 20, trunk, tip=16); R.sampled('walk', g, CY, 4); print('walk reach', round(g.reach, 3))
strut(R, s, 'walk', 'lynx', BACK_, between=['loin'], neck=['neck'], head='head', limbs=[l[0] for l in LEGS], k=.6)

OFF = {'FL': (1, 0, -15), 'FR': (0, 0, 7), 'HL': (0, 0, 9), 'HR': (-1, 0, -12)}      # no doll: one foot of each pair ahead, the weight on one side
N = 120


def idle(t):
    a = T*t/N; br = S_(2*a); look = key(t, (0, 0), (26, 0), (42, 1), (74, 1), (92, 0), (120, 0)); fl = key(t, (0, 0), (72, 0), (76, 1), (82, -.4), (88, .3), (96, 0), (120, 0)); sniff = max(0, S_(T*t/15)) if 44 < t < 74 else 0
    p = {'pelvis.move': (-3 + .8*S_(a), -3 - .9*br, 0), 'pelvis': (0, -2, 1.2), 'loin': (.3*br, 1, 0), 'chest': (.6*br, 2, -.6), 'chest.move': (0, 1.2*br, 0),
         'neck': (-2 + 1.5*S_(a) - 5*look, 5 + 5*look, 0), 'head': (-2 + 2*S_(a + .6) + 3*sniff - 4*look, 5 + 7*look, 2 - 5*look),
         'earL': (3*S_(2*a - 1) + 24*fl, 0, 0), 'earR': (3*S_(2*a - 1.3), 0, 0), 'tail': (6*S_(3*a), 14*S_(2*a), 0)}
    for l, f, _, b in LEGS: R.plant(p, l, f, tuple(x + y for x, y in zip(f, OFF[l[0][:2]])), b)
    return p


R.sampled('idle', idle, N, 5)
A = strike(R, LEGS, BACK_, os.environ.get('ATTACK', 'paw'), between=['loin'], neck=['neck'], head='head', tail=['tail'], stand=idle(0), stance=[OFF[l[0][0][:2]] for l in LEGS], k=float(os.environ.get('K', 1)))


def attack(t): return more(A(t), earL=A.drag(t, 'head', period=14), earR=A.drag(t, 'head', period=16))


R.clip('attack', A.length, {t: attack(t) for t in A.times}, hold=A.hold, ease='hold', priority=6)
print('attack', A.length, 'gathers', A.gather, 'top', A.top, 'hits', A.hit, 'reach', round(A.reach, 3), getattr(A, 'worst', ''))
R.write('clips')
