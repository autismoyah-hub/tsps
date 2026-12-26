"""The giant's cow as she hangs on her rope in the wind, legs tucked. Places are (x, up, back); half a body on x >= 0, then its like, then the patches and a few points of one side."""
import os, sys
import numpy as np
from osrskit.pull import Skin, ring, A
from osrskit.colour import hsl
HERE = os.path.dirname(os.path.abspath(__file__))
HIDE, HIDE2, WHITE, WHITE2, PINK, PINK2, COLLAR, DARK = hsl(3, 4, 29), hsl(3, 4, 22), hsl(5, 1, 86), hsl(5, 1, 74), hsl(1, 2, 68), hsl(1, 2, 56), hsl(4, 7, 23), hsl(4, 5, 7)
JOINTS = ['cow', 'chead', 'cjaw', 'ctail', 'ctail2'] + ['c' + q + e for q in ('FL', 'FR', 'HL', 'HR') for e in ('', '1')]
unit = lambda v: A(v) / np.linalg.norm(v)
flat = lambda z, pts: [(x, y, z) for x, y in pts]

# ---------------------------------------------------------------- the trunk: c0 the ridge, c5 the keel
S3 = flat(-62, [(0, 101), (23, 99), (45, 82), (46, 54), (28, 38), (0, 32)])
S2 = flat(-36, [(0, 108), (25, 106), (48, 85), (47, 54), (27, 38), (0, 33)])
s = Skin(S3, S2, paint=HIDE, joint='cow'); W = {}
for f in s.F: s.names[f].add('barrel') if 'seam' not in s.names[f] else None


def grow(f, pts, name, paint=HIDE, joint='cow'):
    f = s.pull(f, to=pts, name=name, paint=paint, joint=joint)
    for i, w in enumerate(s.walls): W[name, i] = w
    return f


back = grow(s.far, [(0, 108, -8), (24, 106, -8), (46, 87, -7), (44, 57, -6), (24, 42, -8), (0, 38, -8)], 'haunch')
back = grow(back, [(0, 104, 9), (17, 103, 11), (34, 88, 16), (33, 61, 17), (18, 50, 10), (0, 48, 9)], 'rump')
front = grow(s.near, flat(-90, [(0, 98), (21, 95), (40, 80), (40, 56), (23, 39), (0, 34)]), 'shoulder')
C0 = [(0, 97, -105), (15, 94, -106), (27, 80, -110), (27, 58, -117), (14, 42, -122), (0, 38, -124)]
big = lambda pts, k, d: [(x * k, 70 + (y - 70) * k, z + d) for x, y, z in pts]
front = grow(front, C0, 'neck')
front = grow(front, big(C0, 1.10, 1), 'c_in', COLLAR)
front = grow(front, big(C0, 1.08, -7), 'collar', COLLAR)
front = grow(front, big(C0, .92, -7), 'c_out', HIDE2)
# the head
P1 = [(0, 106, -133), (13, 104, -134), (25, 89, -137), (23, 66, -137), (12, 54, -137), (0, 52, -137)]
P2 = [(0, 102, -149), (10, 101, -150), (24, 92, -149), (20, 68, -154), (11, 54, -156), (0, 51, -157)]
P3 = [(0, 87, -163), (8, 87, -163), (16, 81, -163), (15, 66, -165), (10, 53, -167), (0, 50, -168)]
P4 = [(0, 76, -171), (8, 76, -171), (14, 71, -171), (14, 61, -172), (9, 51, -173), (0, 48, -173)]
front = grow(front, P1, 'poll', HIDE, 'chead'); front = grow(front, P2, 'brow', HIDE, 'chead'); front = grow(front, P3, 'face', HIDE, 'chead'); front = grow(front, P4, 'muzzle', WHITE, 'chead')
for p in (P2, P3, P4):
    for q in p[4:]: s.L[s.pt(q)] = 'cjaw'
lo, hi = sorted(s.split(front, (14, 61, -172), s.add(s.edge((0, 60, -172), front), to=(0, 60, -170))), key=lambda f: s.centre(f)[1])
n = s.pull(hi, to=[(0, 75, -181), (9, 75, -180), (15, 69, -179), (12, 60, -181), (0, 59, -183)], name='nose', paint=PINK, joint='chead')
s.pull(lo, to=[(0, 58, -178), (11, 58, -177), (8, 50, -178), (0, 48, -179)], name='lip', paint=PINK2, joint='cjaw')
a, b = s.split(n, (3, 75, -180.7), (3, 59.3, -182.5)); o = max((a, b), key=lambda f: s.centre(f)[0])
s.pull(o, to=[(6, 73, -181.5), (12, 71, -180.5), (11, 66, -181), (7, 67, -182)], name='nostril', paint=PINK, joint='chead'); s.col[s['nostril.end']] = DARK
# paints of the head: a blaze down the middle, a white jaw
for k in (('brow', 0), ('face', 0), ('muzzle', 0), ('face', 3), ('face', 4), ('brow', 3), ('brow', 4)): s.col[W[k]] = WHITE
for k in (('brow', 4), ('face', 4), ('muzzle', 4), ('poll', 4)): s.col[W[k]] = WHITE2
# the eye: set into the side of the head, under a lid
Q = [A(q) for q in ((24, 92, -149), (16, 81, -163), (15, 66, -165), (20, 68, -154))]
E = lambda u, v, i=0: (Q[0] * (1 - u) + Q[1] * u) * (1 - v) + (Q[3] * (1 - u) + Q[2] * u) * v - A((i, 0, -i * .4))
e = s.pull(W['face', 2], to=[E(.1, .15, .3), E(.72, .1, .5), E(.66, .42, .6), E(.2, .5, .6)], name='socket', paint=HIDE, joint='chead')
s.dye([f for f in s.walls if s.centre(f)[1] > 84], HIDE2)
a, b = s.split(e, E(.3, .14, .4), E(.34, .49, .6)); s.dye([a, b], DARK); s.col[max((a, b), key=lambda f: s.centre(f)[2])] = WHITE
# ears
r = W['poll', 1]; r = s.pull(r, to=[(15, 100, -127), (22, 93, -129), (23, 88, -122), (17, 94, -120)], name='ear', paint=HIDE, joint='chead')
r = s.pull(r, to=[(24, 107, -113), (34, 100, -118), (35, 94, -110), (26, 98, -106)], name='ear'); s.tip(r, (42, 107, -86), name='ear')
s.dye([f for f in s.named('ear') if s.normal(f) @ unit((.6, -.3, -.7)) > .35], HIDE2)
# the knot under the collar, where the rope is tied
s.pull(W['collar', 4], to=[(0, 30, -123), (5, 31, -123), (5, 32, -130), (0, 31, -131)], name='knot', paint=COLLAR, joint='cow')

# ---------------------------------------------------------------- the tail
F = s.F[back]; t0, t1 = s.split(back, (17, 103, 11), (0, 90, 14), via=[(8, 93, 14)]); tail = max((t0, t1), key=lambda f: s.centre(f)[1]); s.col[t0 if tail == t1 else t1] = WHITE
tail = s.pull(tail, to=[(0, 103, 24), (6, 98, 23), (0, 93, 21)], joint='ctail', name='tail', paint=HIDE)
tail = s.pull(tail, to=[(0, 92, 50), (4, 89.5, 50), (0, 87, 50)], joint='ctail', name='tail')
tail = s.pull(tail, to=[(0, 91, 60), (5, 88, 60), (0, 85, 60)], joint='ctail2', name='tail')
tail = s.pull(tail, to=[(0, 93, 90), (15, 86, 88), (0, 79, 86)], joint='ctail2', name='tail')
a, b = s.split(tail, (0, 93, 90), (0, 79, 86), via=[(2, 86, 97)]); s.tip(max((a, b), key=lambda f: s.centre(f)[0]), (9, 85, 135), joint='ctail2', name='tail')
s.dye([f for f in s.named('tail') if s.normal(f)[1] < -.3], HIDE2)


# ---------------------------------------------------------------- the legs, folded back
def leg(f, j, rings, hoof):
    for i, (c, w, d, ax, lab, paint) in enumerate(rings): f = s.pull(f, to=ring(c, w, d, 5, ax, 90), joint=j + lab + '_l', name=j, paint=paint)
    f = s.pull(f, to=ring(*hoof[:3], 5, hoof[3], 90), joint=j + '1_l', name=j + 'hoof', paint=HIDE2); return f


leg(W['shoulder', 3], 'cF', [((38, 41, -78), 11, 13, (.15, -.8, .55), '', WHITE), ((41, 27, -66), 7.5, 8.5, (.05, -.55, .8), '', WHITE), ((41, 22, -56), 6.5, 7.5, (0, .25, .95), '1', WHITE),
                             ((41, 29, -37), 5.5, 6, (0, .5, .86), '1', HIDE), ((41, 30, -28), 5, 6, (0, -.5, .86), '1', WHITE), ((40, 17, -12), 4.5, 5, (0, -.75, .65), '1', WHITE)], ((40, 5, -2), 7, 7, (0, -.8, .6)))
leg(W['haunch', 3], 'cH', [((39, 43, -15), 10, 13, (.15, -.75, .6), '', WHITE), ((40, 32, -3), 7.5, 8, (0, -.15, 1), '', WHITE), ((40, 36, 4), 6.5, 7, (0, .65, .75), '1', WHITE),
                           ((40, 50, 14), 5.5, 6, (0, .5, .86), '1', WHITE), ((40, 49, 22), 5, 6, (0, -.6, .8), '1', WHITE), ((39, 29, 32), 4.5, 5, (0, -.9, .4), '1', WHITE)], ((39, 13, 39), 7, 7, (0, -.9, .4)))
for j in ('cF', 'cH'): s.dye([f for f in s.named(j) if s.col[f] == WHITE and s.normal(f)[1] < -.35], WHITE2)

# ---------------------------------------------------------------- patches: the rump white behind, one over the withers
for k in (('rump', 1),): s.col[W[k]] = WHITE
a, b = s.split(W['rump', 2], (46, 87, -7), (33, 61, 17)); s.col[max((a, b), key=lambda f: s.centre(f)[2])] = WHITE

s.mirror()
s.L = [('c' + q[1] + ('L' if q.endswith('_l') else 'R') + ('1' if '1' in q else '')) if q[-2:] in ('_l', '_r') else q for q in s.L]
wit = lambda x, y, z: s.at((x, y, z))
s.col[wit(11, 98, -76)] = WHITE; a, b = s.split(wit(-11, 98, -76), (0, 98, -90), (-23, 99, -62)); s.col[max((a, b), key=lambda f: s.centre(f)[0])] = WHITE
a, b = s.split(wit(31, 88, -76), (21, 95, -90), (45, 82, -62)); s.col[max((a, b), key=lambda f: s.centre(f)[2])] = WHITE
f = min(s.named('barrel'), key=lambda f: np.linalg.norm(s.centre(f) - A((35, 93, -49)))); a, b = s.split(f, (23, 99, -62), (47, 84, -43)); s.col[min((a, b), key=lambda f: s.centre(f)[2])] = WHITE
f = min(s.named('barrel'), key=lambda f: np.linalg.norm(s.centre(f) - A((46, 69, -49)))); a, b = s.split(f, (47, 84, -43), (45.5, 66, -62)); s.col[max((a, b), key=lambda f: s.centre(f)[1])] = WHITE
for q, by in (((-42, 107, -86), (-4, 7, 2)), ((-9, 85, 135), (-1, -9, -6)), ((-15, 86, 88), (2, -3, 4))): s.move(q, by=by)
for j, d in (('cFR', (0, 2, -7)), ('cHR', (0, 2, 6))):                        # the two sides do not fold their legs alike
    for i in {i for p in s.F.values() for i in p}:
        if s.L[i] == j + '1': s.P[i] += A(d) * min(1, max(0, (s.P[i][2] - (-60 if 'F' in j else 0)) / 40))

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'cow.bin'); print(s.through())
    V, T, C, L = s.save(out, JOINTS); print(len(T), 'faces', V.min(0), V.max(0), sorted(set(JOINTS) - set(L)))
