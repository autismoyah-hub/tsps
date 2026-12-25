"""The lock-up of the Sand Warden, on the floor: the shadows of his two hands come in from either side of your tile, finger after finger, and shut round it on the last cycle of the four ticks.
Then his real hands are there (lockup_hit, blow at 4) and sand goes up between their fingers. Lies on the player's tile; the caster looks to negative back."""
import math
from osrskit.effects import Fx, curve
from osrskit.rig import Rig
from osrskit.colour import hsl as h
S, C, TAU = math.sin, math.cos, math.tau
SOOT, RIM, HOT = h(2,4,6), h(5,7,46), h(7,7,64)
f, g = Fx(), Rig('mark'); g.joint('floor', None, (0, 0, 0))
# a hand seen from above, its fingers toward the tile: a small palm, four long unequal fingers with a joint in each. The two outer ones are the bars of the cage: they go round the three by three tiles that are struck and meet those of the other hand
FING = [(-54, .86, 15), (-19, 1.08, 17), (16, 1.0, 17), (50, .78, 15)]
def strip(P, W, col, y, grow):
    """a tapering band through P, half as wide as W at each point; grow makes the outline"""
    L, R_ = [], []
    for i, (x, z) in enumerate(P):
        a, b = P[max(0, i - 1)], P[min(len(P) - 1, i + 1)]; dx, dz = b[0] - a[0], b[1] - a[1]; l = math.hypot(dx, dz) or 1; w = W[i] + grow; e = grow if i == len(P) - 1 else 0
        x, z = x + dx / l * e, z + dz / l * e; L.append((x - dz / l * w, z + dx / l * w)); R_.append((x + dz / l * w, z - dx / l * w))
    for i in range(len(P) - 1): f.mark([L[i], L[i+1], R_[i+1], R_[i]], col, y)
PX = 128                                                                              # the middle of the palm, when shut
for q, n in ((1, 'l'), (-1, 'r')):
    dz = 9 * q; g.joint('h' + n, 'floor', (q * PX, 0, dz))
    for i, (a, l, w) in enumerate(FING):
        t = math.radians(a); d = (-q * C(t), S(t)); r0 = (q * (PX + 14), dz + math.copysign(34, a)) if i in (0, 3) else (q * PX + d[0] * 30, dz + d[1] * 34); j = f'f{i}{n}'; g.joint(j, 'h' + n, (r0[0], 0, r0[1])); s1 = math.copysign(7, a)
        z_ = math.copysign(1, a); outer = i in (0, 3); P = [(q * (PX + 14), dz + z_ * 34), (q * 130, z_ * 90), (q * 106, z_ * 122), (q * 48, z_ * 130), (q * -10, z_ * 127)] if outer else [r0, (r0[0] + d[0] * 44 * l, r0[1] + d[1] * 44 * l + s1), (r0[0] + d[0] * 56 * l, r0[1] + d[1] * 54 * l + s1 * .8), (r0[0] + d[0] * 96 * l - q * 6, r0[1] + d[1] * 80 * l - s1 * .6)]
        for col, y, grow, name in ((RIM, 5 + i, 6, 'rim'), (SOOT, 19 + i, 0, 'dark')): f.part('finger', j).glow(name, 250); strip(P, (w * .8, w, w, w * .9, w * .45) if outer else (w * .8, w * .84, w, w * .42), col, y, grow)
    for col, y, grow, name in ((RIM, 3, 6, 'rim'), (SOOT, 17, 0, 'dark')):
        f.part('palm', 'h' + n).glow(name, 250); f.mark([(q * PX + (46 + grow) * C(TAU * k / 10) * (1 if q * C(TAU * k / 10) < 0 else .86), dz + (44 + grow) * S(TAU * k / 10)) for k in range(10)], col, y)
        strip([(q * (PX + 26), dz), (q * (PX + 66), dz + 5)], (25, 21), col, y - 1, grow)       # the wrist
SPR = 1; T = 120; gap = curve((0, 104), (30, 84), (90, 50), (120, 0), ease='linear')
def pose(t):
    beat = max(0, S(TAU * t / 30)) * 6; p = {'dark.fade': -curve((0, 0), (12, .62), (90, .8), (120, 1))(t), 'rim.fade': -min(1, t / 9)}
    for q, n in ((1, 'l'), (-1, 'r')):
        p['h' + n + '.move'] = (q * (gap(t) + beat * (t < 112)), 0, 0)
        for i, (a, l, w) in enumerate(FING):                                                 # open while they come, shut one after another at the end
            o = curve((0, 1), (78 + 6 * i, 1), (100 + 6 * i, 0))(t); p[f'f{i}{n}.scale'] = (1 + .10 * o, 1, 1); p[f'f{i}{n}'] = (0, -SPR * q * (1 if a > 0 else -1) * 20 * o, 0) if i in (0, 3) else (0, SPR * q * (1 if a > 0 else -1) * 15 * (1 - o), 0)
    return p
g.sampled('mark', pose, T, 3, loop=False); g.longer('mark', 149); m = f.done(g); m.save('mark.bin'); g.write('clips/mark')

# ---- cell: the hands come down (play it 4 cycles into lockup_hit). They are the cell; this is only what they drive out from under them: sand between the fingers, a low ring, 40 cycles
D1, D2, D3, D4 = h(6,2,74), h(6,3,60), h(6,3,44), h(5,3,30)
f, g = Fx(), Rig('cell'); g.joint('floor', None, (0, 0, 0)); g.joint('ring', 'floor', (0, 0, 0)); puffs, bits = [], []
f.part('ring', 'ring').glow('ring', 40); wob = lambda k: 1 + .06 * S(k * 2.3) + .04 * S(k * 3.7); f.disc(128, 150, D3, 22, y=5, wobble=wob); f.disc(150, 176, D2, 22, y=9, wobble=wob)
for k in range(11):
    a = TAU * (k + .23 * S(k * 2.7)) / 11; hi = (92, 60, 118, 74, 104)[k * 3 % 5]; r = 126; x, z = r * S(a), r * C(a); j = f'p{k}'; g.joint(j, 'floor', (x, 0, z))
    f.part('dust', j).glow('dust'); f.tongue((x, 0, z), (x + S(a) * hi * .8, hi, z + C(a) * hi * .8), 26, [D4, D3, D1], n=4, bend=(-S(a) * 14, 12, -C(a) * 14), belly=.45); puffs.append((j, k))
for k in range(9): a = TAU * k / 9 + .3; j = f'b{k}'; g.joint(j, 'floor', (120 * S(a), 10, 120 * C(a))); f.part('bit', j).glow('bit'); f.blob((120 * S(a), 10, 120 * C(a)), 13 if k % 3 else 19, [D4, D3, D2], n=4); bits.append((j, a, 2.6 + k * 7 % 5 * .7, 5. + k * 5 % 4))
T = 40; up = curve((0, .55), (3, 1.05), (8, 1.1), (20, .7), (40, .08)); wide = curve((0, .8), (6, 1), (40, 1.5)); run = curve((0, .8), (16, 1.4), (38, 1.7), ease='out')
def pose2(t):
    p = {'ring.fade': curve((8, 0), (28, 1))(t), 'ring.scale': (run(t), 1, run(t)), 'dust.fade': curve((14, 0), (36, 1))(t), 'bit.fade': curve((26, 0), (37, 1))(t)}
    for j, i in puffs: u = max(0, t - i % 3); p[j + '.scale'] = (wide(u), max(.05, up(u)), wide(u))
    for j, a, v, w in bits: p[j + '.move'] = (v * t * S(a), max(-6, w * t - .24 * t * t), v * t * C(a)); p[j] = (t * 11, 0, t * 7)
    return p
g.sampled('cell', pose2, T, 2, loop=False); m = f.done(g); m.save('cell.bin'); g.write('clips/cell')
