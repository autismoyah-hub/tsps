"""What lies under the river. Asleep there is nothing to see: his room is a cave of the game. At his special two hoods of wet hide heave out of the bend, one after the other, seven tiles apart, and their lids part:
the river is the back of a far greater ray. At his death they narrow, stop twice, close and go down."""
import math
from osrskit.effects import Fx, curve
from osrskit.rig import Rig
from osrskit.colour import hsl as h
tau = math.tau; rad = math.radians
HIDE = [h(29, 2, 11), h(29, 2, 14), h(28, 2, 18), h(27, 2, 22), h(26, 2, 27)]; LID, LIDD, LASH = h(27, 2, 20), h(28, 2, 15), h(30, 1, 5)          # his own back's colour, wet
IRIS = [h(8, 7, 72), h(7, 7, 62), h(6, 7, 46), h(5, 6, 28), h(3, 5, 14)]; PUPIL = h(0, 1, 3)
f, g = Fx(), Rig('eyes'); g.joint('still', None, (0, 0, 0)); LS = [-78, -56, -38, -23, -10, 10, 23, 38, 56, 78]; ES = [-66, -46, -30, -14, 0, 14, 30, 46, 66]
def eye(n, x, b, R, yaw):
    """a dome R wide at the water; the ball sits in its front, looking at whoever stands at the landing (the camera's side) and a little up"""
    c, s = math.cos(rad(yaw)), math.sin(rad(yaw)); W = lambda p, u, q: (x + p * c - q * s, 2 + u, b + p * s + q * c); g.joint(n, 'still', W(0, 0, 0)); er = R * .56; E = (0, R * .40, -R * .40); tilt = rad(24)
    sph = lambda l, e, r: W(E[0] + r * math.sin(rad(l)) * math.cos(rad(e)), E[1] + r * (math.sin(rad(e)) * math.cos(tilt) + math.cos(rad(e)) * math.cos(rad(l)) * math.sin(tilt)), E[2] - r * (math.cos(rad(e)) * math.cos(rad(l)) * math.cos(tilt) - math.sin(rad(e)) * math.sin(tilt)))
    f.glow(None); f.part('hood', n); m = 14; rows = [(1.16, 0), (1.0, .10), (.90, .30), (.74, .52), (.52, .70), (.26, .80)]; f.apart = False
    ring = [[W(R * q * math.sin(tau * i / m), R * u, R * q * math.cos(tau * i / m) * .94 + R * .10 * u) for i in range(m)] for q, u in rows]; f.solid(ring, lambda k, i: HIDE[min(4, k + (i % 3 == 1))], bottom=False, top=HIDE[4])
    f.part('ball', n, priority=1); f.apart = True; G = [[f.v(*sph(l, e, er)) for l in LS] for e in ES]; f.apart = False
    for i in range(len(ES) - 1):
        for k in range(len(LS) - 1):
            l, e = (LS[k] + LS[k + 1]) / 2, (ES[i] + ES[i + 1]) / 2; r = math.hypot(l, e); col = PUPIL if abs(l) < 8 and abs(e) < 40 else IRIS[0] if r < 22 else IRIS[1] if r < 36 else IRIS[2] if r < 50 else IRIS[3] if r < 62 else IRIS[4]; f.quad(G[i][k], G[i + 1][k], G[i + 1][k + 1], G[i][k + 1], col)
    for sg, w in ((1, 'up'), (-1, 'lo')):          # lids: two shells that turn about the line through the corners of the eye
        j = w + n; g.joint(j, n, W(*E)); f.part('lid', j, priority=2); L2 = list(range(-84, 85, 24)); E2 = [0, 8, 30, 54, 76]; f.apart = True; H = [[f.v(*sph(l, sg * e - 6 * math.cos(rad(l)), er * (1.13 if e == 8 else 1.07))) for l in L2] for e in E2]; f.apart = False
        for i in range(len(E2) - 1):
            for k in range(len(L2) - 1): q = (H[i][k], H[i + 1][k], H[i + 1][k + 1], H[i][k + 1]); f.quad(*(q if sg > 0 else q[::-1]), (LASH, LID, LIDD, LID)[i])
    return n
eye('w', -256, -384, 215, 18); eye('e', 330, 320, 190, -2)
def pose(up, o, late=(0, 0)):
    p = {}
    for n, k in zip('we', late):
        y = max(0., min(1.06, up - k)); q = max(0., min(1., o - k)); p[n + '.scale'] = (max(.02, min(1, .55 + .5 * y)), max(.02, y), max(.02, min(1, .55 + .5 * y))) if y > .03 else (.02, .02, .02); p[n + '.move'] = (0, 0 if y > .03 else -30, 0); p['up' + n] = (58 * q, 0, 0); p['lo' + n] = (-40 * q, 0, 0)
    return p
g.clip('asleep', 400, {0: pose(0, 0)}, True, [400], 'hold')
rise = curve((0, 0), (8, .30), (16, .34), (30, .90), (40, 1.05), (50, 1.0)); op = curve((0, 0), (30, 0), (38, .20), (44, .14), (58, 1.0), (66, .94)); late = lambda t: (0, max(0, .6 - t / 60))
g.clip('open', 160, {**{t: pose(rise(t), op(t), late(t)) for t in range(0, 70, 2)}, 70: pose(1, .94)}, False, [2] * 35 + [90], 'hold', loop_frames=1)
cl = curve((0, .94), (40, .55), (70, .60), (150, .20), (175, .24), (215, 0), (240, 0)); dn = curve((0, 1), (215, 1), (300, .1), (310, 0))
g.clip('shut', 400, {**{t: pose(dn(t), cl(t)) for t in range(0, 315, 5)}, 315: pose(0, 0)}, False, [5] * 63 + [85], 'hold', loop_frames=1)
if __name__ == '__main__': m = f.done(g); m.save('model.bin'); g.write('clips')
