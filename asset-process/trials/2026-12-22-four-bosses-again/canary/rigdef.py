"""The skeleton of the Last Canary: a bird on two legs; each wing an arm of three parts, and every flight feather a joint of its own."""
import math
from osrskit.rig import Rig
QA = [(38, .90), (68, 1.0), (98, 1.04), (128, .94), (156, .80)]                    # flight feathers: angle from the front, length
HOLD = ['w3', 'w2', 'w2', 'w1', 'w1']                                              # the part of the arm each one stands in
ARM = [(128, 180, 556), (98, 252, 566), (62, 266, 524), (36, 250, 470)]            # the arm: angle, radius, height
CB = 22                                                                            # the cage's middle
def at(q, a, r, u): t = math.radians(a); r *= .87 if r > 20 else 1; u -= max(0, 140 - a) * .52 if u > 20 else 0; return (q * math.sin(t) * r, u, -math.cos(t) * r + CB)
def root(q, i): a, l = QA[i]; r = [246, 258, 250, 204, 150][i]; u = [462, 512, 548, 548, 500][i]; return at(q, a, r, u)
def rig():
    R = Rig('canary'); J = R.joint
    J('hip', None, (0,320,84)); J('chest', 'hip', (0,400,40)); J('sac', 'chest', (0,440,-60)); J('neck', 'chest', (0,520,-40)); J('head', 'neck', (0,590,-70)); J('jaw', 'head', (0,618,-150)); J('tail', 'hip', (0,262,150))
    for i in range(3): J(f't{i}', 'tail', ((i-1)*40,240,166))
    for q, n in ((1,'L'), (-1,'R')):
        J('w1'+n, 'chest', (q*84,488,24)); J('w2'+n, 'w1'+n, at(q, *ARM[1])); J('w3'+n, 'w2'+n, at(q, *ARM[2]))
        for i in range(5): J(f'q{i}{n}', HOLD[i]+n, root(q, i))
        J('T'+n, 'hip', (q*66,286,76)); J('S'+n, 'T'+n, (q*84,168,96)); J('F'+n, 'S'+n, (q*86,34,40))
    return R
LEGS = [(['T'+n, 'S'+n, 'F'+n], (q*86,0,24), None, 1) for q, n in ((1,'L'), (-1,'R'))]
