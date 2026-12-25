"""The skeleton of the Sand Warden: a robed trunk on two legs, two long arms, and four fingers a hand of two joints each."""
import math
from osrskit.rig import Rig
C = (0, 350, -262)                                                     # the middle of the cell his hands make
# finger: angle round the cell from the front (his left hand; the right is the mirror, a little shorter), length, thickness
FING = [(28, .94, 22), (61, 1.16, 27), (107, 1.02, 31), (150, .70, 34)]
LEN = {1: (1, 1, 1, 1), -1: (1.10, .92, 1.06, 1.02)}                     # the two hands are not alike
def ring(q, i, r, u): t = math.radians(FING[i][0]); return (C[0] + q * math.sin(t) * r, u, C[2] - math.cos(t) * r)
def rig():
    R = Rig('warden'); J = R.joint
    J('pelvis', None, (0,300,70)); J('waist', 'pelvis', (0,380,60)); J('chest', 'waist', (0,460,20)); J('neck', 'chest', (0,575,-60)); J('head', 'neck', (0,600,-92)); J('fire', 'chest', C); J('flame', 'fire', (0,350,-262))
    for q, n in ((1,'L'), (-1,'R')):
        J('sh'+n, 'chest', (q*150,520,-6)); J('arm'+n, 'chest', (q*150,520,-6)); J('fore'+n, 'arm'+n, (q*256,372,-44)); J('hand'+n, 'fore'+n, (q*172,262,-216))
        for i in range(4): J(f'f{i}{n}', 'hand'+n, ring(q, i, 84, 262)); J(f'g{i}{n}', f'f{i}{n}', ring(q, i, 124, 262 + 92 * FING[i][1] * LEN[q][i]))
        J('thigh'+n, 'pelvis', (q*84,284,60)); J('shin'+n, 'thigh'+n, (q*92,164,30)); J('foot'+n, 'shin'+n, (q*94,40,54)); J('skirt'+n, None, (q*60,0,72))
    return R
ARM = {n: ('arm'+n, 'fore'+n, 'hand'+n) for n in 'LR'}
LEGS = [(['thigh'+n, 'shin'+n, 'foot'+n], (q*94,0,20), None, -1) for q, n in ((1,'L'), (-1,'R'))]
