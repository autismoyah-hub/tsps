"""The weir otter: a plain animal, plain all through. One skin, two paints and a dark: long low body, broad flat head, thick
tail that tapers, short legs with webbed paws. Front is minus back. osrs.py build creature (clips: clips.py)."""
import math, sys, pathlib
HERE = pathlib.Path(__file__).parent; sys.path.insert(0, str(HERE))
from osrskit.sculpt import Skin
from osrskit.colour import hsl as h
from osrskit.rig import Rig

HIDE, HIDE_D, HIDE_DD = h(5, 3, 34), h(5, 3, 26), h(4, 3, 17)
HIDE_L = h(6, 3, 44)
PALE, PALE_D = h(7, 2, 78), h(7, 2, 64)
DARK, EYE, GLINT, NOSE, MOUTH = h(4, 2, 12), h(0, 0, 5), h(0, 0, 100), h(2, 2, 10), h(1, 5, 14)

LEGS = [(n, tuple(round(c * .72, 2) for c in f)) for n, f in [(('thighFL', 'shinFL', 'footFL'), (20, 0, -34)), (('thighFR', 'shinFR', 'footFR'), (-20, 0, -34)),
        (('thighBL', 'shinBL', 'footBL'), (23, 0, 40)), (('thighBR', 'shinBR', 'footBR'), (-23, 0, 40))]]


def skin():
    s = Skin()

    def cut(back, half): return s.cut([(x, up, back) for x, up in half])
    s.part('body', 'chest')
    # half sections from ridge to keel: neck root, shoulder, waist, loin, haunch, rump
    T = [cut(-44, [(0, 62), (11, 58), (16, 46), (11, 33), (0, 28)]),
         cut(-28, [(0, 60), (16, 55), (23, 40), (16, 23), (0, 18)]),
         cut(-6, [(0, 57), (15, 52), (21, 39), (15, 23), (0, 19)])]
    s.part('loin', 'loin')
    T += [cut(18, [(0, 62), (17, 56), (23, 41), (16, 23), (0, 18)])]
    s.part('hips', 'hips')
    T += [cut(40, [(0, 63), (18, 56), (25, 40), (18, 23), (0, 20)]),
          cut(58, [(0, 52), (11, 47), (15, 37), (10, 28), (0, 26)])]
    # a wet coat in clean bands that run the whole length: dark ridge, warm back, mid flank, pale underside
    bands = [[HIDE_D, HIDE_D, HIDE, PALE_D], [HIDE_D, HIDE_D, HIDE, PALE_D], [HIDE_D, HIDE_D, HIDE, HIDE_L], [HIDE_D, HIDE_D, HIDE, HIDE_L], [HIDE_D, HIDE_D, HIDE_D, HIDE]]
    for i in range(5):
        s.part(('body', 'body', 'loin', 'hips', 'hips')[i], ('chest', 'chest', 'loin', 'hips', 'hips')[i])
        s.between(T[i], T[i + 1], bands[i], skip=(2,) if i in (0, 3) else ())
    # the neck and the head: short thick neck, a flat broad skull, a blunt muzzle with whisker pads
    s.part('neck', 'neck')
    N = cut(-56, [(0, 70), (11, 66), (14, 55), (10, 43), (0, 38)])
    s.between(T[0], N, [HIDE_D, HIDE, PALE_D, PALE])
    s.part('head', 'head')
    H = [cut(-64, [(0, 78), (11, 76), (17, 63), (13, 50), (0, 47)]),
         cut(-76, [(0, 77), (12, 74), (18, 63), (13, 51), (0, 49)]),
         cut(-84, [(0, 69), (7, 68), (11, 62), (11, 52), (0, 50)]),
         cut(-93, [(0, 66), (6, 65), (10, 60), (8, 53), (0, 52)])]
    s.between(N, H[0], [HIDE_D, HIDE, PALE, PALE])
    s.between(H[0], H[1], [HIDE, HIDE, PALE_D, PALE])
    s.between(H[1], H[2], [HIDE_D, HIDE, PALE_D, PALE])
    s.between(H[2], H[3], [HIDE_L, PALE_D, PALE, MOUTH])
    s.cap(H[3], PALE_D)
    # the nose pad, the eyes, the whisker lines
    n = [s.v(x, u, -94, 'head', new=True) for x, u in ((-6, 66), (6, 66), (4, 60), (-4, 60))]
    s.tri(n[0], n[1], n[2], NOSE); s.tri(n[0], n[2], n[3], NOSE)
    for q in (1, -1):
        e = [s.v(q * x, u, b, 'head', new=True) for x, u, b in ((12, 72, -83), (16.5, 70, -78), (15, 65, -80), (11, 67, -85))]
        e = e if q > 0 else e[::-1]; s.tri(e[0], e[1], e[2], EYE); s.tri(e[0], e[2], e[3], EYE)
    # under jaw
    s.part('jaw', 'jaw')
    jc = lambda b, w, top, bot: [s.v(x, u, b, 'jaw') for x, u in ((-w, top), (w, top), (w * .7, bot), (-w * .7, bot))]
    J = [jc(-68, 11, 50, 44), jc(-80, 9, 51, 45), jc(-89, 6, 51, 47)]
    for a, b in zip(J, J[1:]):
        for k, c in enumerate((MOUTH, PALE, PALE_D, PALE)): j = (k + 1) % 4; s.tri(a[k], a[j], b[j], c); s.tri(a[k], b[j], b[k], c)
    s.cap(J[-1], PALE); s.cap(list(reversed(J[0])), PALE_D)
    # small round ears
    s.part('ear', 'head')
    for q in (1, -1):
        s.sheet([(q * 12, 76, -68), (q * 17, 84, -67), (q * 21, 82, -64), (q * 20, 73, -63)], HIDE_D, back=HIDE_D, lift=2)
    # the tail: thick at the root, down to the ground, thin at the end
    for q in (1,):
        s.part('tail1', 'tail1')
        s.limb([((0, 42, 48), 17, 15), ((0, 29, 84), 12, 10), ((0, 14, 112), 8, 6), ((0, 7, 140), 5, 4), ((0, 6, 166), 2, 2)],
               lambda seg, k: HIDE_D if k < 2 else HIDE, ridge=(0, 1, 0), sides=7, stagger=False, labels=['tail1', 'tail1', 'tail2', 'tail3', 'tail3'])
    # legs: short, set under the body, webbed paws
    for q, nn in ((1, 'L'), (-1, 'R')):
        for cuts, back, hind, pre in ((T[0:2], -34, False, 'F'), (T[3:5], 40, True, 'B')):
            n3 = (f'thigh{pre}{nn}', f'shin{pre}{nn}', f'foot{pre}{nn}')
            s.part('leg' + pre + nn, n3[0])
            s.leg('paw', (q * 17, 34, back + (2 if hind else 0)), (q * (23 if hind else 20), 0, back), start=s.opening(q, cuts, 2), hind=hind, thick=1.9,
                  col=HIDE_D, foot=HIDE_DD, sole=DARK, toes=(-22, 0, 22), labels=n3)
    return s


K = .72          # drawn large, where the numbers are easy, then brought to an otter's size beside a player (190)


def small(s, R):
    s.P[:] = [tuple(round(c * K) for c in p) for p in s.P]
    for j in R.J.values(): j['pivot'] = tuple(c * K for c in j['pivot'])


def skeleton():
    R = Rig('otter'); J = R.joint
    J('hips', None, (0, 44, 36)); J('loin', 'hips', (0, 46, 14)); J('chest', 'loin', (0, 44, -12)); J('neck', 'chest', (0, 50, -44)); J('head', 'neck', (0, 62, -60)); J('jaw', 'head', (0, 50, -66))
    J('tail1', 'hips', (0, 42, 54)); J('tail2', 'tail1', (0, 20, 100)); J('tail3', 'tail2', (0, 8, 138))
    for q, n in ((1, 'L'), (-1, 'R')):
        J('thighF' + n, 'chest', (q * 17, 34, -30)); J('shinF' + n, 'thighF' + n, (q * 20, 20, -23)); J('footF' + n, 'shinF' + n, (q * 20, 7, -34))
        J('thighB' + n, 'hips', (q * 17, 36, 40)); J('shinB' + n, 'thighB' + n, (q * 22, 20, 32)); J('footB' + n, 'shinB' + n, (q * 23, 7, 42))
    return R


if __name__ == '__main__':
    s = skin(); R = skeleton(); small(s, R); R.pins(s); m = s.finish(R.numbers()).even(2); m.save(str(HERE / 'model.bin')); print(len(s.F), 'triangles')
    if (HERE / 'clips.py').exists():
        import clips; clips.make(R, s)
