"""The Downcast: a giant thrown down the shaft head first, who has walked on his hands ever since. His feet are what he hits with.
Five tiles, own skeleton. Build: python <kit>/osrs.py build .   (rigdef.py the skeleton, clips.py the motion)
Author space (x, up, back); he looks to negative back, upside down; +x is the side of his RIGHT arm for him, called L here."""
import math, os
import numpy as np
from osrskit.sculpt import Skin
from osrskit.colour import hsl as h
import rigdef
V3 = lambda *a: np.array(a, float)
S, SL, SD, SX = h(12,1,54), h(12,1,61), h(12,1,45), h(12,1,37)           # hide: pale, salt-cured
HA = h(13,2,22)                                                          # the dark of the hands he walks on
TR, TL, TD, TX = h(1,5,22), h(1,5,27), h(1,5,16), h(1,5,10)              # trousers
SO = h(9,1,56); EAR = h(3,2,26)
BE = h(5,3,13); HR, HRD = h(5,2,13), h(5,2,8)
DK, EY, EYD, MO, TOO, NAIL = h(14,2,8), h(8,7,64), h(6,7,48), h(0,5,13), h(8,2,72), h(8,2,64)
R = rigdef.rig(); s = Skin(); s.glow('body', 0)
def loop(c, A, B, n=14, p=2.2, turn=0., f=None, label=None):
    c, A, B = (np.array(x, float) for x in (c, A, B)); out = []
    for k in range(n):
        t = math.tau * (k + turn) / n; x, y = math.cos(t), math.sin(t); r = (abs(x) ** p + abs(y) ** p) ** (-1 / p); o = np.array(f(x, y) if f else (0, 0, 0), float); out.append(s.v(*(c + A * x * r + B * y * r + o), label=label))
    return out
def level(u, b, rx, rz, tilt=0., n=14, p=2.2, f=None, label=None): t = math.radians(tilt); return loop((0, u, b), (rx, 0, 0), (0, rz * math.sin(t), rz * math.cos(t)), n, p, .5, f, label)

# ---- the trunk, from the neck at the bottom to the seat at the top. k 0..13; y > 0 is his back
s.part('body', 'chest')
pec = lambda o, w=0: (lambda x, y: (0, 0, -o * max(0, -y) * (1 - .55 * math.exp(-(x / .22) ** 2)) + w * max(0, y) * (1 - 1.5 * math.exp(-(x / .28) ** 2))))      # two breasts with a cleft
belly = lambda o, d: (lambda x, y: (0, -d * max(0, -y), -o * max(0, -y) ** 1.5))                     # it sags toward the chest
T = [level(176, -64, 58, 50, 0), level(206, -52, 118, 78, 0), level(240, -34, 158, 90, -6, f=pec(8, 10)), level(280, -18, 154, 90, -8, f=pec(16, 22)), level(303, -10, 132, 88, -8, f=pec(4, 2))]
s.part('body', 'belly'); T += [level(318, -4, 122, 88, -10, f=belly(14, 6)), level(348, 6, 118, 86, -12, f=belly(26, 12)), level(388, 22, 100, 78, -14, f=belly(8, 4))]
s.part('body', 'hips'); T += [level(408, 30, 97, 76, -14), level(424, 36, 102, 80, -14), level(462, 48, 108, 84, -10), level(498, 56, 88, 70, -4)]
C = [SX, S, S, S, S, SD, S, S, BE, TR, TR]; parts = ['chest'] * 4 + ['belly'] * 3 + ['hips'] * 4
for i, (a, b) in enumerate(zip(T, T[1:])): s.between(a, b, C[i], both=False)
s.fan(T[0], (0, 170, -64), SX); s.fan(T[-1], (0, 508, 58), TR)
def paint(c, n, o):
    x, u, b = c; ax = abs(x)
    if o in (TR, BE, SX): return None
    if n[2] > .15:                                                       # the back: a dark channel, two shoulder blades, loins
        if ax < 22: return SD
        return SL if 225 < u < 300 and ax < 110 else S
    if 240 < u < 298 and ax < 118: return SL                             # breasts
    if 300 < u < 320: return SD
    if u > 320 and ax < 78: return SL if u < 372 else S
    return S if ax < 125 else SD
s.paint('body', paint)

# ---- the arms he walks on
def tones(crest, side, under, n): return lambda k: crest if min(k, n - k) == 0 else side if min(k, n - k) < n / 2 - .3 else under
for q, sd in ((1, 'L'), (-1, 'R')):
    s.part('arm', 'arm' + sd)
    P = [((q*112,252,-28), 62, 76), ((q*160,226,-28), 66, 74, 9), ((q*190,184,-22), 46, 50), ((q*208,148,-28), 40, 43), ((q*216,130,-35), 47, 51), ((q*226,98,-54), 59, 59, 7), ((q*224,56,-83), 38, 40, 5), ((q*222,34,-95), 40, 42), ((q*222,19,-104), 53, 46), ((q*222,5,-104), 54, 50)]
    lab = ['sh'+sd] + ['arm'+sd] * 3 + ['fore'+sd] * 3 + ['hand'+sd] * 3
    col = [tones(SL, S, SD, 7), tones(SL, S, SD, 7), tones(SL, S, SD, 7), tones(S, SD, SD, 6), tones(TL, TR, TD, 6), tones(TR, TD, TX, 6), tones(SX, SX, HA, 6), tones(HA, HA, HA, 6), tones(HA, HA, HA, 6), tones(HA, HA, HA, 6)]
    s.limb(P, lambda i, k: col[min(i, 9)](k), ridge=(q, .1, -.2), sides=[7, 7, 7, 6, 6, 6, 6, 6, 6, 6], stagger=False, labels=lab)
    def digit(p, d, L, r):
        p, d = V3(*p), V3(*d); d /= np.linalg.norm(d); a = s.ring(tuple(p), r, r * .85, 4, axis=tuple(d), turn=45); b = s.ring(tuple(p + d * L * .48 + V3(0, 5, 0)), r * .86, r * .78, 4, axis=tuple(d + V3(0, -.5, 0)), turn=45); s.tube([a, b], HA, close=None); s.cap(a, HA); s.fan(b, tuple(V3(*(p + d * L)) * (1, 0, 1) + V3(0, 1, 0)), NAIL)
    s.part('finger', 'hand' + sd)
    for a, L in ((-42, 80), (-14, 94), (14, 92), (42, 76)): t = math.radians(a); digit((q*222 + math.sin(t) * 40, 15, -104 - math.cos(t) * 34), (math.sin(t), 0, -math.cos(t)), L, 14)
    digit((q*180, 17, -90), (-q * 1., 0, -.5), 58, 14)

# ---- the legs go up and apart; what is left of his trousers, then bare shins and feet
for q, sd in ((1, 'L'), (-1, 'R')):
    s.part('leg', 'thigh' + sd)
    P = [((q*48,474,54), 48, 62), ((q*86,528,46), 53, 64), ((q*134,592,24), 44, 50), ((q*152,618,14), 41, 46), ((q*157,642,16), 41, 46), ((q*162,686,36), 43, 46), ((q*163,704,44), 37, 41), ((q*164,738,56), 25, 27), ((q*164,756,62), 28, 34)]
    lab = ['hips'] + ['thigh'+sd] * 2 + ['shin'+sd] * 5 + ['foot'+sd]; lab[3] = 'thigh' + sd
    col = [tones(TL, TR, TD, 7), tones(TL, TR, TD, 7), tones(TL, TR, TD, 7), tones(TD, TD, TX, 6), tones(TL, TR, TD, 6), tones(TR, TD, TX, 6), tones(S, S, SD, 6), tones(S, S, SD, 6), tones(S, S, SD, 6)]
    r = s.limb(P, lambda i, k: col[min(i, 8)](k), ridge=(0, 0, -1), sides=[7, 7, 7, 6, 6, 6, 6, 6, 6], stagger=False, labels=lab)
    s.part('hem', 'shin' + sd); _c = np.mean([s.P[i] for i in r[6]], 0); s.hem([tuple(_c + (V3(*s.P[i]) - _c) * 1.02 - V3(0, 7, 0)) for i in r[6]], (0, 1, .12), [37, 25, 45, 29, 41, 23], TD, TX, loop=True, notch=.4)
    s.part('foot', 'foot' + sd); f = s.limb([((q*164,744,66), 30, 32), ((q*164,782,64), 36, 42), ((q*165,800,20), 42, 22), ((q*167,798,-28), 47, 17)], lambda i, k: [S, SO if k in (0, 1, 5) else S, SO if k in (0, 1, 5) else S, SL][min(i, 3)], ridge=(0, 1, 0), sides=6, stagger=False, labels=['foot'+sd] * 4)
    for i, (dx, L, w) in enumerate(((-34, 40, 15), (-9, 34, 11), (12, 31, 11), (32, 26, 10))):
        p = V3(q * (167 + dx), 797, -26); a = s.ring(tuple(p), w, w * .8, 4, axis=(0, 0, -1), turn=45); b = s.ring(tuple(p + V3(0, 1, -L * .6)), w * .92, w * .75, 4, axis=(0, -.2, -1), turn=45); s.tube([a, b], SL, close=None); s.cap(a, SL); s.fan(b, tuple(p + V3(0, -3, -L - 6)), NAIL)

# ---- the head hangs: chin up, crown down. Level rings from the throat to the crown
s.part('head', 'head')
H = [level(204, -84, 48, 48, 0, 12), level(188, -112, 68, 62, 10, 12), level(160, -126, 78, 74, 6, 12), level(124, -128, 82, 78, 0, 12), level(92, -122, 80, 76, -4, 12), level(62, -112, 66, 66, -6, 12), level(44, -106, 40, 42, 0, 12)]
hair = lambda i: (lambda k: HR if (k < 6 or k in (6, 11)) and i >= 2 or i >= 4 else SD if i == 0 else S)        # k 0..5 is the back of the head
for i, (a, b) in enumerate(zip(H, H[1:])): s.between(a, b, hair(i), both=False)
s.fan(H[-1], (0, 38, -106), HRD); s.cap(H[0], SD)
s.part('brow', 'head'); s.limb([((-64,104,-176), 14, 15), ((-34,96,-202), 17, 15), ((0,104,-206), 14, 12), ((34,96,-202), 17, 15), ((64,104,-176), 14, 15)], S, sides=5, stagger=False, ridge=(0, 0, -1)); 
s.part('nose', 'head'); s.limb([((0,112,-204), 15, 15), ((0,134,-222), 22, 22), ((0,154,-222), 25, 20)], lambda i, k: SL if k == 0 else S, ridge=(0, 0, -1), sides=6, stagger=False)
s.part('mouth', 'head'); [s.decal([(q*4,158,-244), (q*13,158,-241), (q*11,167,-238), (q*4,167,-240)], DK, (0, .5, -1), lift=2) for q in (1, -1)]
s.part('jaw', 'jaw'); _j = s.limb([((-70,176,-134), 16, 18), ((-52,184,-176), 19, 18), ((0,190,-198), 20, 20), ((52,184,-176), 19, 18), ((70,176,-134), 16, 18)], lambda i, k: SL if k in (0, 1) else S, sides=5, stagger=False, ridge=(0, 0, -1)); s.cap(_j[0], S)
s.part('mouth', 'head'); s.decal([(-52,164,-188), (0,166,-203), (52,164,-188), (52,176,-184), (0,180,-199), (-52,176,-184)], MO, (0, 0, -1), lift=3)
s.part('teeth', 'jaw'); s.teeth([(54,176,-184), (0,181,-206), (-54,176,-184)], (0, -1, -.12), [13, 26, 11, 12, 11, 26, 13], TOO, wide=.32)
s.part('eye', 'head')
for q in (1, -1):
    e = V3(q * 37, 120, -198); f = (q * .42, .05, -1)
    s.decal([tuple(e + V3(q * x, y, z)) for x, y, z in ((-21,-4,-6), (4,-16,-3), (27,-6,12), (22,12,10), (-6,14,-3))], DK, f, lift=2)
    s.decal([tuple(e + V3(q * x, y, z)) for x, y, z in ((-14,-1,-5), (3,-9,-2), (20,-2,9), (4,9,0))], EY, f, lift=4)
    s.part('ear', 'head'); a = s.ring((q*78, 132, -112), 12, 20, 5, axis=(q, .1, .3), across=(0, 0, 1)); s.cap(a, S); s.fan(a, (q*118, 116, -92), [S, EAR, EAR, S, SX]); s.part('eye', 'head')
# cheekbones and a step under the eye
for q in (1, -1): s.part('brow', 'head'); s.limb([((q*30,142,-198), 13, 12), ((q*58,140,-182), 17, 15), ((q*76,134,-140), 12, 14)], lambda i, k: SL if k == 0 else S, ridge=(0, -.3, -1), sides=5, stagger=False)
GROW = 1.1; O_ = V3(0, 186, -104)
for i, p in enumerate(s.P):
    if s.L[i] in ('head', 'jaw'): s.move(i, *(np.round(O_ + (V3(*p) - O_) * GROW + V3(0, 9, 0)) - V3(*p)))
# hair that has swept the floor for years
s.part('hair', 'hair'); s.hem([(s.P[i][0] * .9, s.P[i][1] + 7, -112 + (s.P[i][2] + 112) * .9) for i in H[-2]], lambda p: (p[0] * .004, -1, (p[2] + 112) * .004), [38, 28, 42, 32, 44, 30, 40, 34, 28, 38, 32, 42], HR, HRD, loop=True, notch=.6)
for i, p in enumerate(s.P):
    if s.L[i] == 'hair' and p[1] > 55: s.L[i] = 'head'               # its root stays on the skull
if os.environ.get('BLOCK') != '1': s.graft('arm', 'leg', onto=('body',)); s.graft('finger', onto=('body', 'arm', 'leg')); s.graft('foot', onto=('body', 'arm', 'leg')); s.graft('ear', 'nose', 'brow', onto=('head',))
s.grain('body', along=lambda p: (p[0] * .01, .4, 0) if p[1] > 310 else (1, .3, 0), share=.3, step=4, only=[S, SL, SD]); s.grain('arm', along=lambda p: (0, 1, 0), share=.3, step=4, only=[S, SL, SD, TR, TL]); s.grain('head', along=lambda p: (0, 1, 0), share=.2, step=4, only=[S]); s.grain('leg', along=lambda p: (1 if p[0] > 0 else -1, 1.6, 0), share=.25, step=3, only=[TR, TL, TD])
s.glow(None)
R.pins(s); m = s.finish(R.numbers()); m.save('model.bin'); print(len(s.F), 'faces')
if os.path.exists('clips.py'): import clips; clips.animate(R, s); R.write('clips')
