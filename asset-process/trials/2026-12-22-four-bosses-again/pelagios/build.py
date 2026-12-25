"""Pelagios: a giant clam that got up. His two shells are his back and his jaws; two lamp eyes look out from between them.
Five tiles, own skeleton. Build: python <kit>/osrs.py build .   (rigdef.py the skeleton, clips.py the motion)
Author space (x, up, back); he looks to negative back; +x is his own left."""
import math, os
import numpy as np
from osrskit.sculpt import Skin
from osrskit.colour import hsl as h
import rigdef
V3 = lambda *a: np.array(a, float)

# ---- paints: two big fields, the shell and the flesh
SH, SHL, SHD, SHX = h(62,2,34), h(62,2,42), h(62,2,25), h(62,2,17); SHP = h(63,2,49); WO, WOM, WOD = h(5,1,54), h(4,1,45), h(62,1,33)          # the shell: crest of a fold, its lit side, its valley
_S = os.environ.get('SHELL_')
if _S: a_, b_, c_ = map(int, _S.split(',')); SH, SHL, SHD, SHX = h(a_,b_,c_), h(a_,b_,c_+8), h(a_,b_,c_-11), h(a_,b_,c_-17)
WE, WEL, WED = h(10,2,30), h(10,2,36), h(10,2,22)                       # the old part of it, by the hinge, grown green
T, TL, TD, TX = h(35,4,24), h(35,4,30), h(35,4,18), h(35,4,12)          # hide
ML, M, MD = h(31,5,33), h(33,5,23), h(34,4,14)                          # the mantle: lip, flesh, depth
MO = h(0,5,12); CL, CLD = h(8,2,58), h(8,2,44)
LA, LAL, PU = h(7,7,58), h(8,7,72), h(4,4,6)

R = rigdef.rig(); s = Skin(); s.glow('body', 0)

# ---- a valve: a closed shell; seven deep folds run from its beak, high at the back by the hinge, to the lip, which they bend up and down
HINGE = V3(0, 372, 214); FOLDS = 7
def rim():
    """points round the lip: (angle from the front, fold 1 crest .. 0 valley)"""
    P = []; W = [36, 50, 38, 56, 44, 34, 46]; a = -152; E = [.8, 1., .85, 1.12, 1., .8, .95]
    for k in range(FOLDS): w = W[k]; P += [(a + w * .25, E[k]), (a + w * .72, E[k] * .96)] + ([(a + w, .12 if k in (1, 4) else 0.)] if k < FOLDS - 1 else []); a += w
    return P + [(162, .4), (180, .5), (-162, .4)]
RIM = rim(); N = len(RIM)
ROWS = [(1., 0.), (.965, .27), (.885, .53), (.845, .61), (.70, .88), (.46, 1.03), (.22, 1.0)]                           # share of the way from the beak to the lip, share of the height
def valve(part, label, sg, rx, rz, H, lipw, ang):
    s.part(part, label); C = HINGE + V3(0, 6 * sg, -rz * .95); a = math.radians(ang); O = []; A = C + V3(0, sg * H * .80, rz * .72)
    turn = lambda p: HINGE + V3(p[0], (p[1]-HINGE[1]) * math.cos(a) - (p[2]-HINGE[2]) * math.sin(a), (p[2]-HINGE[2]) * math.cos(a) + (p[1]-HINGE[1]) * math.sin(a))
    F = [f if sg > 0 else 1 - f for _, f in RIM]; NICK = {4: (.88, 26), 5: (.9, 20), 13: (.92, -16), 17: (.88, 20)} if sg > 0 else {8: (.9, 16), 14: (.88, 20)}
    for j, (r, y) in enumerate(ROWS):
        q = []
        for (deg, f0), f in zip(RIM, F):
            t = math.radians(deg); fr = .3 + .7 * max(0., math.cos(t / 2)); o = C + V3(math.sin(t) * rx, 0, -math.cos(t) * rz * (1 if abs(deg) < 100 else .97)); amp = (f - .5) * 2 * fr * min(1, r * 1.35)
            p = V3(A[0], C[1], A[2]) * (1 - r) + V3(o[0], C[1], o[2]) * r; out = (o - C) / np.linalg.norm(o - C)
            p = p + V3(0, sg * H * y, 0) + out * amp * 22 + V3(0, sg * amp * (0, 10, 20, 22, 27, 24, 10)[j], 0)
            if j == 0: p[1] += (f0 - .5) * 2 * lipw * fr
            if j < 2 and len(q) in NICK: c_, u_ = NICK[len(q)]; p = V3(C[0], p[1] + u_, C[2]) + (p - V3(C[0], p[1], C[2])) * (c_ if j == 0 else (1 + c_) / 2)
            if j in (0, 1, 2): p = p + out * 9                             # the last year's growth stands out in a ledge
            q.append(s.v(*turn(p)))
        O.append(q)
    def col(i):
        def f(k):
            u, v = F[k], F[(k + 1) % N]; top = u > .7 and v > .7; low = u < .3 or v < .3
            if i == 2: return SH if top else SHX if low else SHD
            if i < 2: return SHP if top else SHD if low else SH
            if i >= 5: return WO if top else WOD if low else WOM      # the beak is the oldest part: bleached and worn
            if i == 4 and k in (3, 4, 9, 10, 15) and sg > 0: return WOM if top else WOD
            return SHL if top else SHD if low else SH
        return f
    for i in range(len(O) - 1): s.between(O[i], O[i + 1], col(i), both=False)
    s.fan(O[-1], tuple(turn(A + V3(0, sg * 10, 6))), col(6))
    # inside: the lip of the mantle, thick and bright, then the flesh, then the dark
    L = np.array([s.P[i] for i in O[0]], float); c0 = L.mean(0); n = V3(0, math.cos(a), math.sin(a)) * sg
    s.part('mantle', label); m1 = [s.v(*(c0 + (x - c0) * .91 - n * 12)) for x in L]; m2 = [s.v(*(c0 + (x - c0) * .72 + n * 2)) for x in L]; m3 = [s.v(*(c0 + (x - c0 - n * ((x - c0) @ n)) * .54 + n * H * .30)) for x in L]
    s.between(O[0], m1, ML, both=False); s.between(m1, m2, ML, both=False); s.between(m2, m3, M, both=False)
    s.part('maw', label); s.fan(m3, tuple(c0 + n * H * .46), MO if sg < 0 else MD)
    return O, m2, c0, n
UP = valve('upper', 'upper', 1, 286, 262, 206, 34, 27)
LO = valve('lower', 'chest', -1, 276, 258, 140, 34, -8)

# ---- the lamps: two eyes on stalks that stand in the lower mantle
for q, sd in ((1, 'L'), (-1, 'R')):
    b = V3(q * 112, 316, -130); e = b + V3(q * 8, 142, -40)
    s.part('stalk', 'stalk' + sd); s.limb([(tuple(b), 46, 44), (tuple(b + V3(q * 6, 56, -16)), 27, 27), (tuple(e - V3(0, 34, -6)), 24, 24)], [M, ML], sides=6, stagger=False, ridge=(0, 0, -1), end=None)
    s.part('lamp', 'lamp' + sd); ring = lambda u, r, dz=0: s.ring(tuple(e + V3(0, u, dz)), r, r, 8, turn=22.5)
    Rr = [ring(-40, 28), ring(-24, 46), ring(18, 50), ring(42, 32)]
    for k in range(8):
        x = s.P[Rr[2][k]][0] * q - e[0] * q; s.move(Rr[2][k], up=.34 * x if s.P[Rr[2][k]][2] < e[2] + 25 else 0)
    s.tube(Rr[:2], M, close=None); s.fan(Rr[0], tuple(e - V3(0, 46, 0)), M); s.fan(Rr[3], tuple(e + V3(0, 47, 4)), M); s.between(Rr[2], Rr[3], lambda k: M, both=False)
    front = lambda k: k in (0, 1, 2)                                    # the faces of the ring that look ahead
    s.between(Rr[1], Rr[2], lambda k: LAL if k == 1 else LA if front(k) else M, both=False)
    s.part('pupil', 'lamp' + sd); s.decal([tuple(e + V3(*p)) for p in ((-8, 16, -45), (8, 16, -45), (9, -22, -41), (-9, -22, -41))], PU, (0, .05, -1), lift=3)

# ---- arms and legs, drawn out of the under side of the lower shell
def tones(crest, side, under, n):
    return lambda k: crest if min(k, n - k) == 0 else side if min(k, n - k) < n / 2 - .3 else under
def fingers(at, xs, L, r, col, claw, spread=.25):
    for i, dx in enumerate(xs):
        p = V3(at[0] + dx, at[1], at[2] + abs(dx) * .12); d = V3(dx * spread / 20, 0, -1); a = s.ring(tuple(p), r, r * .9, 4, axis=tuple(d), turn=45); b = s.ring(tuple(p + d * L * .5 + V3(0, 3, 0)), r * .84, r * .8, 4, axis=tuple(d + V3(0, -.5, 0)), turn=45)
        s.tube([a, b], col, close=None); s.cap(a, col); s.fan(b, tuple(p + d * L + V3(0, -at[1] + 1, 0)), claw)
for q, sd in ((1, 'L'), (-1, 'R')):
    s.part('arm', 'FL0' if q > 0 else 'FR0'); j = lambda i: f'F{sd}{i}'
    P = [((q*158,262,-66), 66, 70), ((q*220,246,-86), 66, 74, 9), ((q*246,186,-92), 41, 45), ((q*250,166,-98), 42, 46), ((q*246,112,-132), 55, 56, 8), ((q*236,52,-172), 32, 34), ((q*236,24,-190), 46, 44), ((q*236,7,-190), 50, 46)]
    s.limb(P, lambda i, k: [tones(TL, T, TD, 7), tones(TL, T, TD, 7), tones(T, TD, TX, 6), tones(TL, T, TD, 6), tones(T, TD, TD, 6), tones(TD, TD, TX, 6), tones(TD, TD, TX, 6)][min(i, 6)](k), ridge=(q, 0, -.3), sides=[7, 7, 6, 6, 6, 6, 6, 6], stagger=False, labels=[j(0)] * 3 + [j(1)] * 3 + [j(2)] * 2)
    s.part('claw', j(2)); fingers((q*236, 17, -218), (-34, 0, 34), 62, 16, TD, CL)
    s.part('leg', 'HL0' if q > 0 else 'HR0'); j = lambda i: f'H{sd}{i}'
    P = [((q*100,272,132), 58, 70), ((q*152,240,124), 60, 76), ((q*182,168,92), 36, 40), ((q*184,148,92), 35, 39), ((q*180,96,138), 30, 32), ((q*178,58,160), 26, 26), ((q*180,24,130), 34, 37), ((q*180,7,130), 40, 44)]
    s.limb(P, lambda i, k: [tones(TL, T, TD, 7), tones(TL, T, TD, 7), tones(T, TD, TX, 6), tones(T, TD, TD, 6), tones(T, TD, TD, 5), tones(TD, TD, TX, 5), tones(TD, TD, TX, 5)][min(i, 6)](k), ridge=(q * .3, 0, -1), sides=[7, 7, 6, 6, 5, 5, 5, 5], stagger=False, labels=[j(0)] * 3 + [j(1)] * 3 + [j(2)] * 2)
    s.part('claw', j(2)); fingers((q*180, 15, 100), (-24, 4, 30), 46, 14, TD, CL)
if os.environ.get('BLOCK') != '1': s.graft('arm', 'leg', onto=('lower', 'mantle', 'maw')); s.graft('claw', onto=('lower', 'mantle', 'maw', 'arm', 'leg')); s.graft('stalk', onto=('lower', 'mantle', 'maw', 'arm', 'leg'))
AP = V3(0, 520, 180)
s.grain('upper', along=lambda p: V3(*p) - AP, share=.3, step=4, only=[SH, SHL, SHD, SHP, WO, WOM]); s.grain(('arm', 'leg'), along=lambda p: (0, 1, 0), share=.25, step=3, only=[T, TL, TD]); s.grain('mantle', along=lambda p: (p[0], 0, p[2]), share=.2, step=3, only=[ML, M])
s.glow(None)
R.pins(s); m = s.finish(R.numbers()); m.save('model.bin'); print(len(s.F), 'faces')
if os.path.exists('clips.py'): import clips; clips.animate(R, s); R.write('clips')
