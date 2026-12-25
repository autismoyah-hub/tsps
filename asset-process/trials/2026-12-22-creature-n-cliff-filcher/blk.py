"""Step 3: four blockouts that differ in shape. Three paints: hide, pale, gold."""
import json, math, os
from osrskit.sculpt import Skin
from osrskit.colour import hsl as h

HIDE, HIDE2, PALE, GOLD = h(43, 2, 24), h(43, 2, 18), h(6, 1, 82), h(8, 7, 56)
EYE = h(3, 7, 58)


def tube(s, part, path, col, n=6, ridge=(0, 0, -1), start=True):
    s.part(part)
    R = s.limb(path, col, sides=n, stagger=False, crest=0, hollow=0, ridge=ridge)
    if start:
        s.cap(R[0], col if not isinstance(col, list) else col[0])
    return R


def head(s, c, k=1.0, tilt=0.0):
    """Long narrow thief's head: c = the poll (x, up, back)."""
    x, u, b = c
    s.part('head')
    def sec(dz, rows):
        return s.cut([(xx*k, u + yy*k + tilt*dz*k, b + dz*k) for xx, yy in rows])
    A = sec(10, [(0, 16), (12, 12), (15, 0), (10, -12), (0, -14)])
    B = sec(-8, [(0, 22), (20, 14), (22, 0), (14, -15), (0, -18)])
    C = sec(-26, [(0, 14), (15, 9), (15, -2), (10, -12), (0, -14)])
    D = sec(-56, [(0, 3), (6, 1), (7, -5), (5, -10), (0, -11)])
    s.between(A, B, [HIDE, HIDE, HIDE2, PALE])
    s.between(B, C, [PALE, HIDE2, PALE, PALE])
    s.between(C, D, [HIDE, PALE, PALE, PALE])
    s.cap(A, HIDE); s.fan(D, (x, u + (-4 + tilt*-62)*k, b - 62*k), HIDE2)
    for q in (1, -1):
        tube(s, 'ear', [((x + q*14*k, u + 12*k, b - 2*k), 9*k, 7*k), ((x + q*30*k, u + 40*k, b + 6*k), 6*k, 3*k), ((x + q*38*k, u + 62*k, b + 16*k), 1, 1)], HIDE, n=4)
        # eye: a slanted wedge
        s.part('eye')
        s.decal([(x + q*19*k, u + 8*k, b - 12*k), (x + q*17*k, u + 3*k, b - 26*k), (x + q*21*k, u - 1*k, b - 14*k)], EYE, (q, .2, -.4), lift=3)


def crown(s, c, r=24, hi=18, n=8):
    x, u, b = c
    s.part('loot')
    ring = lambda rr, y: [s.v(x + rr*math.cos(math.tau*i/n), y, b + rr*math.sin(math.tau*i/n)) for i in range(n)]
    a, t = ring(r*.9, u), ring(r, u + hi)
    ai, ti = ring(r*.6, u + 1), ring(r*.7, u + hi - 1)
    for i in range(n):
        j = (i + 1) % n
        s.quad(a[i], a[j], t[j], t[i], GOLD); s.quad(ai[j], ai[i], ti[i], ti[j], GOLD)
        s.quad(a[j], a[i], ai[i], ai[j], GOLD); s.quad(t[i], t[j], ti[j], ti[i], GOLD)
    for i in range(0, n, 2):
        ang = math.tau*(i + .5)/n
        tip = s.v(x + r*1.1*math.cos(ang), u + hi + 20, b + r*1.1*math.sin(ang))
        j = (i + 1) % n
        for f in ((t[i], t[j]), (t[j], ti[j]), (ti[j], ti[i]), (ti[i], t[i])):
            s.tri(f[0], f[1], tip, GOLD)


def goblet(s, c):
    x, u, b = c
    tube(s, 'loot', [((x, u, b), 16, 16), ((x, u + 4, b), 5, 5), ((x, u + 20, b), 5, 5), ((x, u + 30, b), 17, 17), ((x, u + 52, b), 23, 23)], GOLD, n=6)


def gem(s, c, r=26):
    x, u, b = c
    s.part('loot')
    ring = s.ring((x, u + r, b), r*.8, r*.8, 6)
    s.fan(ring, (x, u + r*2.1, b), GOLD); s.fan(ring[::-1], (x, u - r*.1, b), GOLD)


def hand(s, wrist, d, holding):
    """A man's hand on the end of the tail: palm up, fingers curled up round the loot."""
    x, u, b = wrist
    dx, dz = d
    p = lambda f, up, side=0: (x + dz*side + dx*f, u + up, b - dx*side + dz*f)
    tube(s, 'hand', [(p(0, 0), 8, 8), (p(14, 0), 19, 8), (p(32, 2), 22, 7)], PALE, n=6)
    for side in (-15, 0, 15):
        tube(s, 'hand', [(p(30, 2, side), 6, 6), (p(52, 8, side*1.3), 6, 6), (p(58, 30, side*1.35), 4, 4), (p(52, 46, side*1.2), 1, 1)], PALE, n=4)
    tube(s, 'hand', [(p(12, 0, 17), 6, 6), (p(20, 10, 34), 5, 5), (p(30, 28, 32), 1, 1)], PALE, n=4)
    {'crown': crown, 'goblet': goblet, 'gem': gem}[holding](s, p(32, 9))


def paws(s, at, part='leg', w=10, col=None):
    x, u, b = at
    s.part(part)
    for o in (-.9, 0, .9):
        tube(s, part, [((x + o*w*.6, u + 7, b), 5, 6), ((x + o*w*1.5, u + 4, b - 18), 4, 4), ((x + o*w*1.9, 1, b - 30), 1, 1)], col or HIDE2, n=4)


def beast_quad():
    s = Skin()
    tube(s, 'body', [((0, 126, -66), 26, 34), ((0, 130, -36), 34, 44), ((0, 126, 6), 24, 30), ((0, 125, 44), 20, 24), ((0, 130, 72), 28, 32), ((0, 126, 96), 14, 18)], [HIDE]*5, n=8, ridge=(0, 1, 0))
    tube(s, 'neck', [((0, 132, -58), 22, 28), ((0, 165, -86), 13, 17), ((0, 188, -100), 11, 13)], [HIDE, HIDE], n=6)
    head(s, (0, 192, -108), 1.15)
    for q in (1, -1):
        tube(s, 'leg', [((q*30, 128, -44), 14, 22), ((q*38, 88, -34), 9, 13), ((q*38, 52, -50), 6, 8), ((q*38, 14, -56), 5, 6)], [HIDE, HIDE, HIDE2], n=5)
        paws(s, (q*38, 0, -54))
        tube(s, 'leg', [((q*24, 128, 68), 14, 26), ((q*36, 86, 50), 9, 14), ((q*36, 46, 96), 6, 8), ((q*36, 12, 82), 5, 6)], [HIDE, HIDE, HIDE2], n=5)
        paws(s, (q*36, 0, 84))
    tube(s, 'tail', [((0, 128, 90), 13, 13), ((8, 150, 138), 10, 10), ((16, 210, 140), 9, 9), ((24, 250, 96), 8, 8), ((28, 252, 52), 7, 7)], [HIDE]*4, n=5, ridge=(0, 1, 0))
    hand(s, (28, 250, 54), (0, -1), 'crown')
    return s


def beast_runner():
    s = Skin()
    tube(s, 'body', [((0, 156, -44), 24, 32), ((0, 150, -18), 32, 38), ((0, 136, 14), 24, 28), ((0, 130, 40), 26, 28), ((0, 130, 62), 14, 16)], [HIDE]*4, n=8, ridge=(0, 1, 0))
    tube(s, 'neck', [((0, 160, -38), 18, 22), ((0, 196, -58), 11, 13), ((0, 214, -76), 10, 11)], [HIDE, HIDE], n=6)
    head(s, (0, 220, -86), 1.15)
    for q in (1, -1):
        tube(s, 'leg', [((q*24, 134, 32), 15, 26), ((q*36, 90, 2), 9, 13), ((q*36, 44, 50), 6, 8), ((q*36, 12, 30), 5, 6)], [HIDE, HIDE, HIDE2], n=5)
        paws(s, (q*36, 0, 32), w=13)
        tube(s, 'arm', [((q*28, 156, -36), 10, 12), ((q*46, 118, -20), 7, 8), ((q*40, 100, -62), 5, 6), ((q*36, 92, -78), 4, 5)], [HIDE, HIDE, HIDE2], n=4)
        paws(s, (q*36, 86, -74), part='arm', w=8, col=PALE)
    tube(s, 'tail', [((0, 130, 58), 14, 14), ((6, 128, 120), 11, 11), ((14, 180, 160), 9, 9), ((22, 252, 138), 8, 8), ((26, 270, 80), 7, 7)], [HIDE]*4, n=5, ridge=(0, 1, 0))
    hand(s, (26, 268, 82), (0, -1), 'goblet')
    return s


def beast_ape():
    s = Skin()
    tube(s, 'body', [((0, 96, 46), 18, 20), ((0, 106, 30), 26, 30), ((0, 122, 6), 20, 24), ((0, 146, -16), 40, 40), ((0, 160, -34), 30, 28)], [HIDE]*4, n=8, ridge=(0, 1, 1))
    head(s, (0, 186, -52), 1.2, tilt=.15)
    for q in (1, -1):
        tube(s, 'arm', [((q*40, 154, -22), 15, 18), ((q*70, 94, -8), 9, 11), ((q*62, 36, -54), 9, 10), ((q*60, 12, -66), 8, 8)], [HIDE, HIDE, HIDE2], n=5)
        paws(s, (q*60, 0, -66), part='arm', w=12, col=PALE)
        tube(s, 'leg', [((q*20, 106, 32), 14, 22), ((q*46, 66, 0), 10, 13), ((q*40, 30, 54), 6, 8), ((q*40, 10, 40), 5, 6)], [HIDE, HIDE, HIDE2], n=5)
        paws(s, (q*40, 0, 40))
    tube(s, 'tail', [((0, 100, 48), 12, 12), ((8, 80, 112), 10, 10), ((18, 148, 148), 9, 9), ((28, 226, 112), 8, 8), ((32, 244, 56), 7, 7)], [HIDE]*4, n=5, ridge=(0, 1, 0))
    hand(s, (32, 242, 58), (0, -1), 'crown')
    return s


def beast_gecko():
    s = Skin()
    tube(s, 'body', [((0, 66, -70), 24, 20), ((0, 68, -38), 34, 30), ((0, 62, 6), 26, 22), ((0, 64, 48), 30, 26), ((0, 62, 80), 16, 16)], [HIDE]*4, n=8, ridge=(0, 1, 0))
    tube(s, 'neck', [((0, 68, -62), 20, 20), ((0, 92, -98), 14, 14)], [HIDE], n=6)
    head(s, (0, 102, -102), 1.25)
    for q in (1, -1):
        for b0, b1 in ((-44, -74), (56, 78)):
            tube(s, 'leg', [((q*26, 66, b0), 14, 16), ((q*76, 76, (b0+b1)/2), 9, 10), ((q*92, 14, b1), 6, 7)], [HIDE, HIDE2], n=5)
            paws(s, (q*92, 0, b1), w=14)
    tube(s, 'tail', [((0, 64, 76), 16, 16), ((6, 60, 138), 12, 12), ((14, 130, 170), 10, 10), ((22, 196, 134), 9, 9), ((26, 204, 76), 8, 8)], [HIDE]*4, n=5, ridge=(0, 1, 0))
    hand(s, (26, 202, 78), (0, -1), 'gem')
    return s


for name, f in (('blk-a', beast_quad), ('blk-b', beast_runner), ('blk-c', beast_ape), ('blk-d', beast_gecko)):
    s = f()
    s.shadow(62, 110, 10)
    os.makedirs(name, exist_ok=True)
    m = s.finish(quiet=True)
    m.save(name + '/model.bin')
    json.dump({"name": name, "kind": "creature", "size": 2, "ambient": 20, "contrast": 25, "models": ["model.bin"], "peers": [14857, 15765, 417], "clips": {}}, open(name + '/asset.json', 'w'))
    print(name, len(s.F))
