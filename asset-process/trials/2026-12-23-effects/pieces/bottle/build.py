"""THE BOTTLE. He gathers a gob before his bulb, and what leaves him is half a bottle already: still hot, its neck still soft, end over end. It breaks on you into the pieces it is made of.
One thing in flight, as the game throws things; the hit is the same thing in pieces, a flash and a breath of smoke."""
import math, random
from osrskit.effects import Fx, curve
from osrskit.fxstock import *
from osrskit.rig import Rig
from osrskit.colour import hsl as h
sin, cos, tau = math.sin, math.cos, math.tau
DEEP, MID, GOLD, HOT = h(4, 7, 40), h(5, 7, 53), h(6, 7, 58), h(9, 6, 88); SMOKE = h(5, 1, 26)          # it cools from the foot; the lip has just left the iron
# along the bottle, foot to lip: (height, radius)
BODY = [(-46, 10), (-48, 24), (-44, 29), (-20, 31), (4, 30), (18, 24), (26, 13)]
NECK = [(12, 12), (28, 12.5), (38, 9.5), (54, 9), (57, 13), (63, 13), (63, 6)]          # its root stands inside the shoulder: it may bend and no gap opens


def save(f, g, name, pose, T, hold, loop=False): g.sampled(name, pose, T, hold, loop=loop); m = f.done(g); m.save(name + '.bin'); g.write('clips/' + name)


# ---- in flight
f, g = Fx(), Rig('projectile'); g.joint('floor', None, (0, 0, 0)); g.joint('bottle', 'floor', (0, 0, 0)); g.joint('neck', 'bottle', (0, 22, 0)); g.joint('lip', 'neck', (0, 44, 0))
f.part('body', 'bottle'); f.turned((0, 0, 0), BODY, [MID, DEEP, MID, MID, GOLD, GOLD], n=12, close=(MID, False))
f.part('neck', 'neck'); f.turned((0, 0, 0), NECK[:4], GOLD, n=9, close=(False, False)); f.part('lip', 'lip'); f.turned((0, 0, 0), NECK[3:], HOT, n=9, close=(False, HOT))
C = 30          # once over in the time of one tick
def fly(t): u = t / C; return {'bottle': (-360 * u, 0, 14 * sin(tau * u)), 'neck': (16 * sin(tau * u + .6), 0, 9 * cos(tau * u)), 'lip': (14 * sin(tau * u), 0, 0)}
save(f, g, 'projectile', fly, C, 2, True)

# ---- the hit: on the player, at the breast. One thing happens: it breaks. Foot and neck stay whole, three great pieces of the belly, small ones between; all fall, lie, and go out one after the other
Y = 122; T = 50; rnd = random.Random(12); f, g = Fx(), Rig('impact'); g.joint('floor', None, (0, 0, 0)); bits = []
def bit(name, prof, a0, a1, col, n=3, v=(2, 3.4), up=(1, 4), low=6):
    m = tau * (a0 + a1) / 2; r = sum(q[1] for q in prof) / len(prof) * (a1 - a0 < .9); y = sum(q[0] for q in prof) / len(prof); c = (r * sin(m), Y + y, r * cos(m)); g.joint(name, 'floor', c); f.part(name, name).glow('late' if len(bits) % 2 else 'soon'); shell(f, [(Y + a, b) for a, b in prof], a0, a1, col, n=n, thick=5, inner=HOT, edge=HOT)
    s = rnd.uniform(*v); w = m + rnd.uniform(-.35, .35); bits.append((name, (s * sin(w), rnd.uniform(*up), s * cos(w)), [rnd.uniform(-16, 16) for _ in range(3)], c[1], low))
bit('foot', [(-48, 9), (-47, 25), (-30, 31)], 0, 1, DEEP, n=9, v=(2.6, 2.6), up=(2.2, 2.2), low=12); bit('neck', [(26, 13), (38, 9.5), (55, 9), (63, 13)], .02, .98, GOLD, n=7, v=(3., 3.), up=(7, 7), low=10)
for k, (a0, a1) in enumerate(((.03, .30), (.36, .60), (.68, .97))): bit(f'big{k}', [(-26, 31), (-4, 31), (20, 22)], a0, a1, [MID, GOLD], n=4, v=(3.0, 4.6), up=(3, 5.4))
for k in range(8):
    a = k / 8 + rnd.uniform(-.04, .04); h0 = rnd.uniform(-30, 14); l = rnd.uniform(7, 13); bit(f'bit{k}', [(h0, 31), (h0 + l, 30)], a, a + rnd.uniform(.05, .09), GOLD if k % 3 else HOT, n=1, v=(3.5, 7), up=(3, 8.5), low=4)
def burst(t):
    p = {'soon.fade': curve((30, 0), (42, 1))(t), 'late.fade': curve((38, 0), (48, 1))(t)}
    for n, (vx, vy, vz), (a, b, c), y, low in bits:
        end = (vy + math.sqrt(vy * vy + 4 * .34 * (y - low))) / .68; q = min(t + 1.5, end); s = 1 + .35 * min(1, (t + 1.5 - q) / 6)          # where it has come down it slides on a little and lies
        p[n + '.move'] = (vx * q * s, vy * q - .34 * q * q, vz * q * s); flat = min(1, q / end); p[n] = (a * q * (1 - flat ** 4) + 90 * flat ** 4 * (n[0] in 'nb' and n != 'foot'), b * q, c * q * (1 - flat ** 4))
    return p
save(f, g, 'impact', burst, T, 2)
