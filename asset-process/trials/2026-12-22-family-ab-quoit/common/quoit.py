"""The Quoit: a moor beast whose tail grows forward into its own shoulders and closes into a ring; in the old ones two
scythes of horn come out of the shoulders where the ring went in. ONE builder, ONE skeleton (same joints, same labels) for
young, grown and old; each form is a table of numbers. Author space: (x, up, back); the front is -back."""
import math
import numpy as np
from osrskit.sculpt import Skin
from osrskit.rig import Rig
from osrskit.colour import hsl as h

# ------------------------------------------------------------------ forms
# trunk rows: (back, ridge, keel, half width). Nine rows in every form: neck root, front of shoulder, shoulder, back of
# shoulder, valley, loin, front of haunch, back of haunch, rump.
GROWN = dict(
    trunk=[(-92, 136, 80, 28), (-74, 154, 58, 46), (-50, 163, 46, 57), (-22, 148, 46, 49), (8, 122, 58, 35), (38, 112, 63, 31), (62, 115, 57, 41), (86, 110, 58, 41), (108, 96, 72, 21)],
    # head sections: back, then 7 (x, up) from ridge to keel. skull, poll, brow, eye, muzzle, nose
    head=[(-104, [(0, 138), (16, 136), (28, 126), (32, 110), (28, 94), (16, 83), (0, 79)]),
          (-121, [(0, 143), (20, 141), (35, 129), (37, 110), (31, 94), (17, 83), (0, 80)]),
          (-139, [(0, 134), (19, 138), (33, 126), (32, 107), (26, 94), (14, 87), (0, 85)]),
          (-150, [(0, 126), (12, 124), (22, 115), (27, 103), (23, 94), (13, 88), (0, 86)]),
          (-168, [(0, 121), (11, 119), (17, 112), (19, 102), (18, 93), (10, 89), (0, 88)]),
          (-183, [(0, 117), (10, 115), (15, 108), (16, 100), (14, 93), (8, 90), (0, 89)])],
    nose=(103, -191),
    jaw=[((0, 79, -112), 24, 10), ((0, 76, -145), 17, 9), ((0, 76, -170), 11, 6)],
    tusk=[((15, 78, -167), 6), ((22, 92, -176), 4.5), ((21, 108, -171), 1)],
    ear=[(45, 143, -108), (55, 162, -94), 17],
    # ring: (x, up, back), half depth, half width, joint
    ring=[((0, 104, 92), 23, 31, 'tail1'), ((24, 134, 112), 19, 27, 'tail1'), ((36, 172, 106), 16, 25, 'tail2'), ((30, 210, 76), 14, 23, 'tail2'),
          ((8, 228, 34), 13, 22, 'tail3'), ((-18, 223, -6), 13, 22, 'tail3'), ((-33, 198, -38), 14, 24, 'tail4'), ((-22, 172, -46), 17, 29, 'tail4'), ((0, 148, -40), 22, 34, 'chest')],
    ring_from=(7, 8), ring_to=(2, 3),
    scythe=[((43, 156, -62), 14, 14), ((55, 174, -78), 10, 10), ((59, 179, -103), 1, 1)],        # the nubs where the old one's scythes will come
    front=[((34, 110, -50), 20, 29), ((44, 82, -46), 16, 22), ((45, 60, -40), 11, 13), ((44, 40, -47), 11, 14), ((43, 19, -55), 9, 10)],
    hind=[((32, 92, 70), 21, 29), ((43, 62, 54), 14, 21), ((40, 40, 72), 9, 12), ((39, 29, 83), 8, 10), ((40, 12, 72), 7.5, 9.5)],
    paw=(14, 19), claw=9,
)

OLD = dict(
    trunk=[(-94, 144, 74, 34), (-76, 170, 48, 60), (-52, 188, 36, 71), (-22, 168, 38, 60), (8, 130, 52, 40), (38, 112, 62, 33), (62, 118, 54, 45), (86, 112, 56, 45), (108, 96, 72, 23)],
    head=[(-104, [(0, 140), (18, 139), (32, 128), (37, 110), (32, 92), (19, 79), (0, 75)]),
          (-121, [(0, 146), (23, 145), (41, 131), (43, 110), (36, 92), (20, 79), (0, 76)]),
          (-139, [(0, 135), (23, 142), (40, 129), (38, 107), (30, 93), (16, 85), (0, 83)]),
          (-151, [(0, 126), (14, 125), (26, 117), (31, 104), (27, 93), (15, 86), (0, 84)]),
          (-171, [(0, 121), (13, 120), (21, 113), (23, 102), (21, 92), (12, 87), (0, 86)]),
          (-188, [(0, 117), (12, 115), (18, 108), (19, 99), (17, 91), (9, 88), (0, 87)])],
    nose=(102, -197),
    jaw=[((0, 75, -112), 29, 12), ((0, 72, -147), 22, 11), ((0, 72, -176), 14, 7)],
    tusk=[((19, 74, -171), 8), ((30, 93, -183), 6), ((30, 119, -175), 1)],
    ear=[(54, 144, -108), (70, 158, -90), 18],
    ring=[((0, 106, 92), 26, 35, 'tail1'), ((29, 144, 122), 20, 29, 'tail1'), ((43, 196, 116), 16, 27, 'tail2'), ((36, 246, 82), 13, 24, 'tail2'),
          ((10, 270, 32), 12, 23, 'tail3'), ((-22, 264, -16), 13, 24, 'tail3'), ((-41, 232, -50), 15, 27, 'tail4'), ((-28, 196, -58), 20, 33, 'tail4'), ((0, 166, -46), 28, 42, 'chest')],
    ring_from=(7, 8), ring_to=(2, 3),
    scythe=[((50, 166, -62), 18, 18), ((86, 196, -84), 14, 15), ((114, 194, -124), 11, 13), ((118, 166, -168), 8, 11), ((104, 130, -198), 5, 8), ((84, 92, -208), 1, 1)],
    front=[((40, 116, -50), 26, 37), ((49, 86, -46), 20, 28), ((47, 60, -40), 13, 16), ((46, 40, -47), 14, 18), ((45, 19, -55), 11, 13)],
    hind=[((35, 94, 70), 24, 33), ((45, 62, 54), 17, 25), ((41, 40, 72), 11, 15), ((40, 29, 83), 9, 12), ((41, 12, 72), 9, 11)],
    paw=(17, 23), claw=12,
)

# the young: shorter in the leg, a head as long as half its body, the tail still free
YOUNG = dict(
    trunk=[(-28, 62, 33, 13), (-20, 68, 24, 21), (-10, 70, 20, 25), (1, 66, 21, 22), (12, 60, 26, 18), (21, 58, 27, 18), (30, 60, 25, 21), (40, 57, 27, 20), (48, 49, 35, 10)],
    head=[(-34, [(0, 70), (10, 69), (17, 63), (20, 53), (17, 44), (10, 38), (0, 36)]),
          (-44, [(0, 76), (13, 74), (23, 66), (25, 53), (20, 43), (11, 37), (0, 35)]),
          (-55, [(0, 69), (13, 72), (22, 64), (21, 51), (17, 43), (9, 39), (0, 38)]),
          (-61, [(0, 63), (8, 61), (14, 55), (18, 48), (15, 43), (9, 40), (0, 39)]),
          (-70, [(0, 57), (6, 56), (10, 52), (11, 47), (10, 43), (6, 41), (0, 40)]),
          (-77, [(0, 54), (5, 53), (8, 50), (8, 46), (7, 43), (4, 42), (0, 41)])],
    nose=(48, -81),
    jaw=[((0, 36, -40), 15, 6), ((0, 36, -58), 10, 5), ((0, 37, -70), 6, 3.5)],
    tusk=[((7, 36, -68), 2.6), ((10, 41, -71), 2), ((10, 46, -69), .6)],
    ear=[(30, 81, -37), (37, 91, -32), 19],
    ring=[((0, 55, 41), 10, 13, 'tail1'), ((0, 70, 57), 8, 11, 'tail1'), ((2, 89, 59), 7, 10, 'tail2'), ((4, 106, 46), 6, 10, 'tail2'),
          ((5, 114, 26), 6, 10, 'tail3'), ((4, 110, 8), 5, 9, 'tail4'), ((2, 100, -1), 4, 6, 'tail4'), ((0, 89, -2), 1, 1, 'tail5')],
    ring_from=(7, 8), ring_to=None,
    scythe=None,
    front=[((15, 47, -16), 10, 13), ((20, 36, -16), 8, 10), ((21, 26, -14), 6, 7), ((20, 18, -18), 6, 7.5), ((20, 9, -21), 5, 5.5)],
    hind=[((14, 45, 32), 10, 13), ((20, 33, 27), 7, 9), ((19, 22, 36), 4.5, 5.5), ((19, 16, 41), 4.5, 5), ((19, 7, 36), 4, 4.5)],
    paw=(8, 11), claw=0,
)

for _k in ('front', 'hind'):
    OLD[_k] = [(g[0], a, b) for g, (_, a, b) in zip(GROWN[_k], OLD[_k])]

FORMS = dict(young=YOUNG, grown=GROWN, old=OLD)


def palette(form):
    p = dict(HIDE=h(4, 4, 32), HIDE2=h(4, 4, 37), DARK=h(3, 3, 19), BELLY=h(7, 3, 62), BELLY2=h(7, 3, 55), PALE=h(7, 3, 68),
             HORN=h(8, 2, 74), HORN2=h(8, 2, 58), EYE=h(8, 7, 70), PUPIL=h(0, 0, 6), NOSE=h(2, 2, 13), MOUTH=h(1, 4, 14), SOCK=h(3, 3, 22), MANE=h(7, 2, 60), MANE2=h(7, 2, 50), CLAW=h(7, 2, 46))
    if form == 'young': p.update(HIDE=h(4, 4, 38), HIDE2=h(4, 4, 44), DARK=h(3, 4, 25), SOCK=h(3, 4, 28), BELLY=h(7, 3, 68), BELLY2=h(7, 3, 61))
    if form == 'old': p.update(HIDE=h(4, 2, 25), HIDE2=h(4, 2, 30), DARK=h(3, 2, 14), SOCK=h(3, 2, 17), BELLY=h(7, 2, 56), BELLY2=h(7, 2, 49), MANE=h(7, 1, 66), MANE2=h(7, 1, 54))
    return type('P', (), p)


# ------------------------------------------------------------------ skeleton
def skeleton(form):
    F = FORMS[form]; B = GROWN if form == 'old' else F; t = B['trunk']; hd = B['head']; R = Rig('quoit')
    mid = lambda i: (t[i][1] + t[i][2]) / 2
    R.joint('pelvis', None, (0, mid(7), t[7][0] - 12))
    R.joint('loin', 'pelvis', (0, mid(5) + 4, t[5][0] - 2))
    R.joint('chest', 'loin', (0, mid(4) + 6, t[4][0] - 8))
    R.joint('neck', 'chest', (0, (hd[0][1][0][1] + hd[0][1][6][1]) / 2, t[0][0] + 4))
    R.joint('head', 'neck', (0, (hd[0][1][0][1] + hd[0][1][6][1]) / 2, hd[0][0] - 4))
    j = B['jaw'][0][0]; R.joint('jaw', 'head', (0, j[1] + 5, j[2] - (2 if form == 'young' else 6)))
    for q, n in ((1, 'L'), (-1, 'R')):
        e = B['ear'][0]; R.joint('ear' + n, 'head', (q * e[0] * .7, e[1] - (e[1] - hd[1][1][1][1]) * .9, e[2] - 6))
    ring = F['ring']; first = {}
    for p, *_, joint in ring: first.setdefault(joint, p)
    par = 'pelvis'
    for i in range(1, 6):
        n = f'tail{i}'
        if n in first:
            prev = [r for r in ring if r[3] == f'tail{i - 1}']
            piv = first[n] if not prev else tuple((a + b) / 2 for a, b in zip(prev[-1][0], first[n]))
        else: piv = ring[-1][0]
        R.joint(n, par, piv); par = n
    for q, n in ((1, 'L'), (-1, 'R')):
        s = F['scythe'][0][0] if F['scythe'] else (t[2][3] * .7, t[2][1] - 8, t[2][0])
        R.joint('scythe' + n, 'chest', (q * s[0], s[1], s[2]))
    legs = []
    for q, n in ((1, 'L'), (-1, 'R')):
        f, b = B['front'], B['hind']
        FR = [f'F{n}{i}' for i in range(3)]; HR = [f'H{n}{i}' for i in range(3)]
        R.joint(FR[0], 'chest', (q * f[0][0][0], f[0][0][1], f[0][0][2])); R.joint(FR[1], FR[0], (q * f[2][0][0], f[2][0][1], f[2][0][2])); R.joint(FR[2], FR[1], (q * f[4][0][0], f[4][0][1] - 1, f[4][0][2]))
        R.joint(HR[0], 'pelvis', (q * b[0][0][0], b[0][0][1] + 4, b[0][0][2])); R.joint(HR[1], HR[0], (q * b[3][0][0], b[3][0][1], b[3][0][2])); R.joint(HR[2], HR[1], (q * b[4][0][0], b[4][0][1], b[4][0][2]))
        legs += [(FR, (q * (f[4][0][0] + 1), 0, f[4][0][2] - B['paw'][1] * .3), None, 1), (HR, (q * (b[4][0][0] + 0), 0, b[4][0][2] - B['paw'][1] * .3), None, 1)]
    return R, legs


# ------------------------------------------------------------------ skin
def build(form):
    F = FORMS[form]; c = palette(form); s = Skin(); s.glow('body', 0); young = form == 'young'
    T = F['trunk']

    def section(row, label):
        back, top, bot, w = row; H = top - bot
        return s.cut([(0, top, back), (w * (.36 if not young else .45), top - .06 * H, back), (w * .84, top - .23 * H, back), (w, bot + .48 * H, back),
                      (w * .83, bot + .22 * H, back), (w * .46, bot + .05 * H, back), (0, bot, back)], label)

    lab = ['chest', 'chest', 'chest', 'chest', 'chest', 'loin', 'pelvis', 'pelvis', 'pelvis']
    s.part('body', 'chest')
    C = [section(r, l) for r, l in zip(T, lab)]
    n = len(C[0])
    trunk = [c.DARK, c.HIDE, c.HIDE, c.HIDE2, c.BELLY2, c.BELLY]
    chest = [c.DARK, c.HIDE, c.HIDE, c.HIDE2, c.BELLY, c.BELLY]
    for i in range(8):
        col = chest if i < 3 else trunk
        skip = ()
        if i in (1, 2): skip = (3, 4)                       # front leg
        if i in (5, 6): skip = (3, 4)                       # hind leg
        if i == F['ring_from'][0]: skip = skip + (0,)
        if F['ring_to'] and i == F['ring_to'][0]: skip = skip + (0,)
        if F['scythe'] and i == 1: skip = skip + (1,)
        s.between(C[i], C[i + 1], col, skip=skip)
    back = T[8]
    s.fan(C[8], (0, back[2] + (back[1] - back[2]) * .55, back[0] + (6 if young else 12)), [c.HIDE, c.HIDE, c.HIDE, c.HIDE2, c.BELLY2, c.BELLY2, c.BELLY2, c.BELLY2, c.HIDE2, c.HIDE, c.HIDE, c.HIDE])

    def top_loop(i, k):
        A, B = C[i], C[i + 1]
        return [A[n - 1], A[0], A[1], B[1], B[0], B[n - 1]]

    # ---- the ring (the tail)
    s.part('tail', 'tail1')
    path = F['ring']; P = [np.array(r[0], float) for r in path]
    centre = np.mean(P, axis=0); centre[0] = 0
    rings = []
    for i, (p, d, w, joint) in enumerate(path):
        t = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]; t /= np.linalg.norm(t)
        o = P[i] - centre; o[0] = 0; o -= t * (o @ t); o /= max(1e-9, np.linalg.norm(o))
        a = np.cross(t, o); a /= np.linalg.norm(a)
        if a[0] < 0: a = -a
        if d <= 1.5:
            rings.append(tuple(P[i])); continue
        ring = []
        for k in range(8):
            u = math.tau * k / 8
            ring.append(s.v(*(P[i] + o * d * math.cos(u) * (1.3 if k == 0 else .9 if k in (1, 7) else 1) + a * w * math.sin(u) * (.86 if k in (1, 7) else 1)), label=joint, new=False))
        rings.append(ring)
    outer = [c.BELLY, c.HIDE2, c.HIDE, c.DARK, c.DARK, c.HIDE, c.HIDE2, c.BELLY]
    if form == 'old': outer = [c.MANE, c.BELLY2, c.HIDE, c.DARK, c.DARK, c.HIDE, c.BELLY2, c.MANE]
    s.bridge(top_loop(F['ring_from'][0], 0), rings[0], c.HIDE)
    for i in range(len(rings) - 1):
        A, B = rings[i], rings[i + 1]
        if isinstance(B, tuple):
            s.fan(A, s.v(*B, label='tail5'), c.HORN2); break
        s.part('tail', 'tail1')
        for k in range(8):
            j = (k + 1) % 8
            s.quad(A[k], A[j], B[j], B[k], outer[k], k % 2)
    if F['ring_to']:
        s.bridge(rings[-1], top_loop(F['ring_to'][0], 0), c.HIDE)

    # ---- the head
    s.part('neck', 'head')
    H = []
    for bk, prof in F['head']:
        H.append(s.cut([(x, u, bk) for x, u in prof], 'head'))
    ruff = [c.DARK, c.HIDE, c.HIDE, c.HIDE2, c.BELLY, c.BELLY]
    s.part('neck', 'neck'); s.between(C[0], H[0], ruff)
    s.part('head', 'head')
    face = [c.HIDE, c.DARK, c.DARK, c.HIDE2, c.BELLY2, c.BELLY]
    s.between(H[0], H[1], [c.DARK, c.HIDE, c.HIDE, c.HIDE2, c.BELLY, c.BELLY], skip=(1,))                   # ears come out of strip 1
    s.between(H[1], H[2], [c.DARK, c.HIDE, c.HIDE, c.HIDE2, c.BELLY2, c.BELLY])
    s.between(H[2], H[3], face, skip=(2,))                                                                  # eyes
    s.between(H[3], H[4], [c.PALE, c.HIDE2, c.HIDE, c.HIDE2, c.BELLY, c.MOUTH])
    s.between(H[4], H[5], [c.PALE, c.HIDE2, c.HIDE2, c.BELLY, c.BELLY, c.MOUTH])
    ny, nb = F['nose']
    s.fan(H[5], (0, ny, nb), [c.NOSE, c.NOSE, c.HIDE2, c.BELLY, c.BELLY2, c.MOUTH, c.MOUTH, c.BELLY2, c.BELLY, c.HIDE2, c.NOSE, c.NOSE])
    k = 1.0 if not young else .55
    for q in (1, -1):
        # eye: two faces set into the head under the brow
        s.part('eye', 'head'); o = s.opening(q, [H[2], H[3]], 2)
        b0, b1 = F['head'][2], F['head'][3]
        br = (b0[1][2][0], b0[1][2][1]); wd = (b0[1][3][0], b0[1][3][1]); er = (b1[1][2][0], b1[1][2][1]); ew = (b1[1][3][0], b1[1][3][1])
        z0, z1 = b0[0], b1[0]; dz = z1 - z0
        def on(u, v, sink):
            top = [br[0] + (er[0] - br[0]) * u, br[1] + (er[1] - br[1]) * u]; low = [wd[0] + (ew[0] - wd[0]) * u, wd[1] + (ew[1] - wd[1]) * u]
            return (q * (top[0] + (low[0] - top[0]) * v - sink), top[1] + (low[1] - top[1]) * v, z0 + dz * u)
        sink = 3.5 * k
        ring = s.pts([on(.10, .06, sink), on(1.02, .18, sink * .4), on(.90, .66, sink * .5), on(.14, .56, sink)] if not young else [on(-.12, -.02, sink), on(1.12, .06, sink * .4), on(.96, .86, sink * .5), on(.04, .80, sink)])
        s.bridge(o, ring, c.HIDE if young else c.DARK)
        s.tri(ring[0], ring[1], ring[2], c.EYE); s.tri(ring[0], ring[2], ring[3], c.PUPIL)
        # nostril
        s.part('nostril', 'head')
        h4, h5 = F['head'][4], F['head'][5]
        x, u = h5[1][2]
        s.decal([(q * x * .45, u + 5 * k, nb + 6 * k), (q * x * .95, u + 1 * k, h5[0] - 1), (q * x * .45, u - 3 * k, nb + 4 * k)], c.PUPIL, (q * .4, .3, -1), lift=1.0 * k)
        # ear: drawn out of the skull
        s.part('ear', 'ear' + ('L' if q > 0 else 'R'))
        o = s.opening(q, [H[0], H[1]], 1)
        e1, e2, w = F['ear']
        root = np.mean([s.P[i] for i in o], axis=0)
        r1 = s.ring(tuple(root * .4 + np.array((q * e1[0], e1[1], e1[2])) * .6), w * (.5 if not young else .22), w * .95, 4, axis=(q * .7, .75, .25), turn=0, label='ear' + ('L' if q > 0 else 'R'))
        s.bridge(o, r1, c.HIDE)
        s.fan(r1, (q * e2[0], e2[1], e2[2]), [c.HIDE, c.HIDE2, c.DARK, c.BELLY2] if q > 0 else [c.DARK, c.BELLY2, c.HIDE, c.HIDE2])

    # ---- lower jaw and tusks
    s.part('jaw', 'jaw')
    J = []
    for p, wx, hy in F['jaw']:
        x0, y0, z0 = p
        J.append(s.cut([(0, y0 + hy * .55, z0), (wx * .75, y0 + hy * .8, z0), (wx, y0, z0), (wx * .6, y0 - hy, z0), (0, y0 - hy * 1.15, z0)], 'jaw'))
    for a, b in zip(J, J[1:]):
        s.between(a, b, [c.MOUTH, c.HIDE2, c.HIDE, c.BELLY])
    s.cap(J[0], c.MOUTH)
    lp = F['jaw'][-1]
    s.fan(J[-1], (0, lp[0][1] + 3, lp[0][2] - 9 * (1.0 if not young else .5)), [c.MOUTH, c.HIDE2, c.HIDE, c.BELLY, c.BELLY, c.HIDE, c.HIDE2, c.MOUTH])
    for q in (1, -1):
        s.part('tusk', 'jaw')
        tp = F['tusk']
        s.limb([((q * p[0], p[1], p[2]), r, r) for p, r in tp[:-1]] + [((q * tp[-1][0][0], tp[-1][0][1], tp[-1][0][2]), tp[-1][1], tp[-1][1])], c.HORN, ridge=(0, 0, -1), sides=4, stagger=False, labels=['jaw'] * len(tp))

    # ---- shoulder scythes (nubs on the grown)
    if F['scythe']:
        sc = F['scythe']
        for q, nm in ((1, 'scytheL'), (-1, 'scytheR')):
            s.part('scythe', nm); o = s.opening(q, [C[1], C[2]], 1)
            pts = [((q * p[0], p[1], p[2]), a, b) for p, a, b in sc[:-1]]
            col = (lambda seg, k: c.HIDE2 if k == 0 else c.HIDE) if form == 'grown' else (lambda seg, k: c.HIDE if seg < 1 else (c.HORN if (k == 0 or seg >= len(sc) - 2) else c.HORN2))
            rr = s.limb(pts, col, ridge=(q, .5, 0), sides=5, stagger=False, labels=['chest'] + [nm] * (len(pts) - 1), start=o, end=None, crest=.3, hollow=.1)
            tip = sc[-1][0]
            s.fan(rr[-1], s.v(q * tip[0], tip[1], tip[2], label=nm), c.SOCK if form == 'grown' else c.HORN)

    # ---- legs
    cl = F['claw']
    def leg(q, cuts, rows, names, ridge, hind):
        s.part('leg', names[0]); o = s.opening(q, cuts, 3, 2)
        pts = [((q * p[0], p[1], p[2]), a, b) for p, a, b in rows]
        labels = [names[0], names[0], names[0], names[1], names[2]] if not hind else [names[0], names[0], names[0], names[1], names[2]]
        def col(seg, k):
            side = math.cos(math.tau * k / 6)
            if seg >= 3: return c.SOCK
            return c.HIDE2 if side > .4 else c.HIDE
        R = s.limb(pts, col, ridge=ridge, sides=[7, 7, 6, 6, 6], stagger=False, labels=labels, start=o, end=None, crest=.2, hollow=.08)
        x, _, z = rows[-1][0]; pw, pl = F['paw']; f = names[2]
        a = s.ring((q * x, pl * .52, z - pl * .2), pw * .92, pl * .84, 8, turn=22.5, label=f)
        z0 = s.ring((q * x, 0, z - pl * .3), pw, pl, 8, turn=22.5, label=f)
        s.bridge(R[-1], a, c.SOCK); s.tube([a, z0], c.SOCK, close=None); s.cap(z0, c.NOSE)
        if cl:
            front = sorted(range(8), key=lambda j: s.P[z0[j]][2] + s.P[z0[(j + 1) % 8]][2])[:3]
            for j in front:
                m = (np.array(s.P[z0[j]], float) + np.array(s.P[z0[(j + 1) % 8]], float)) / 2
                out = m - np.array((q * x, 0, z - pl * .3)); out[1] = 0; out /= np.linalg.norm(out)
                s.spike(tuple(m), tuple(m + out * cl * .45 + np.array((0, 1, -cl * .75))), c.CLAW, side=c.CLAW, part='leg')

    names = lambda p, q: [f'{p}{"L" if q > 0 else "R"}{i}' for i in range(3)]
    for q in (1, -1):
        leg(q, [C[1], C[2], C[3]], F['front'], names('F', q), (0, 0, 1), False)
        leg(q, [C[5], C[6], C[7]], F['hind'], names('H', q), (0, 0, 1), True)

    # ---- the hair of the tail tip: at the end of the free tail on the young; on the grown and old it stands round the
    # join at the shoulders, where the tip grew in
    ends = [r for r in rings if not isinstance(r, tuple)]
    ring = ends[-1] if young else ends[-2]
    col, edge = (c.DARK, c.SOCK) if not (form == 'old') else (c.HIDE2, c.SOCK)
    size = dict(young=10, grown=24, old=22)[form]
    mids = [(np.array(s.P[ring[k]], float) + np.array(s.P[ring[(k + 1) % 8]], float)) / 2 for k in range(8)]
    mid = np.mean([s.P[v] for v in ring], axis=0)
    for k, long in (((0, 1.0), (2, .7), (4, .9), (5, .8), (7, .65)) if young else (((2, 1.35), (5, 1.0)) if form == 'grown' else ((0, .7), (2, 1.35), (5, 1.0), (7, .55)))):
        out = mids[k] - mid; out /= np.linalg.norm(out)
        along = np.array((0, -.95, .25)) if young else np.array((0, -.35, -.9))
        s.spike(tuple(mids[k]), tuple(mids[k] + (out * size * .55 + along * size) * long), col, side=col, part='tail')
    if form == 'old':
        s.part('mane', 'chest')
        s.hem([(0, 82, -100), (0, 68, -92), (0, 50, -82), (0, 40, -68), (0, 37, -50)], (0, -1, -.25), [20, 30, 24, 32, 18], c.MANE, c.MANE2, out=2, thick=4, label='chest')
    if form == 'old':
        # age: the ring's outer edge and the spine break out in blunt horn
        for i, long in ((1, 17), (2, 24), (3, 26), (4, 22), (5, 16)):
            A, B = rings[i], rings[i + 1]
            at = (np.array(s.P[A[0]], float) + np.array(s.P[B[0]], float)) / 2
            mid = np.mean([s.P[v] for v in A + B], axis=0); out = at - mid; out[0] = 0; out /= np.linalg.norm(out)
            t = np.array(s.P[B[0]], float) - np.array(s.P[A[0]], float); t /= np.linalg.norm(t)
            for k in (0,):
                s.spike(tuple(at), tuple(at + out * long - t * long * .45), c.HORN, side=c.HORN2, part='tail')
        for i, long in ((3, 20), (4, 24), (5, 20), (6, 15)):
            a, b = np.array(s.P[C[i][0]], float), np.array(s.P[C[i + 1][0]], float)
            s.spike(tuple((a + b) / 2), tuple((a + b) / 2 + np.array((0, long, long * .8))), c.DARK, side=c.SOCK, part='body')
    if form == 'old':
        s.grain(('body',), along=(0, -.3, 1), share=.1, step=4, seed=4, only=[c.HIDE, c.HIDE2])
    R, legs = skeleton(form)
    R.fade('body', [s.glows['body']])
    R.pins(s)
    return s, R, legs


def save(form, folder):
    import clips
    s, R, legs = build(form)
    m = s.finish(R.numbers())
    m.even(3, hold=[(2, 2, 13)]).flecks()          # flecks: three of five judges named grey triangles in the cream band. chosen by eye, 22 December: before-after.png
    m.save(folder / 'model.bin')
    clips.make(form, R, s, legs)
    # 22 December, evening: a real walker's hips, chest and head laid under the walk (osrskit.onto.strut); the feet on the floor as they were
    from osrskit.onto import strut
    if form in ('grown', 'old'):
        print(strut(R, s, 'walk', 'lynx' if form == 'grown' else 'drake', 112, between=['loin'], neck=['neck'], head='head', limbs=[l[0] for l in legs], k=1.2, flex=1.4, lift=1.8, hang=dict(earL=12, earR=12, jaw=14)))
        for t, p in R.clips['walk']['keys'].items(): clips.close_ring(R, FORMS[form], p)
    R.write(folder / 'clips')
    return s, R, legs, m
