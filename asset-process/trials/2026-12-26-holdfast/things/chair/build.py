"""A hooded chair for a windy island: a low plain wooden box, and from its back and both sides one tall thick shell of bound straw that bends over into a hood. After picture.png.
The straw lies in courses one on the other: they are cut in the form (crest, furrow), never painted."""
import random, sys
from osrskit.mass import Mass
from osrskit.colour import hsl as h
STRAW, RIM, IN, WOOD, SEAT = h(7, 3, 44), h(6, 4, 29), h(7, 4, 15), h(5, 3, 25), h(5, 3, 33)
FRONT, BACK, FURROW, COURSE = -42, 40, 2.8, 19
OUT = [(51, 0), (52, 143), (39, 171), (15, 190)]                                         # half the arch from the floor to the crown, outside and inside, read off the painting
INN = [(36, 0), (36, 139), (28, 158), (12, 171)]
INB = [(33, 0), (33, 104), (25, 117), (10, 125)]                                         # inside at the back: the hollow comes down there, as painted
r = random.Random(4); p = Mass(4)


def courses(way):
    """[(x, up, nx, nup, furrow?)] over half the arch: a crest on every corner of it, a furrow between two crests."""
    o = []
    for i, ((x0, u0), (x1, u1)) in enumerate(zip(way, way[1:])):
        L = ((x1 - x0) ** 2 + (u1 - u0) ** 2) ** .5; n = max(1, round(L / COURSE)); nx, nu = (u1 - u0) / L, -(x1 - x0) / L; at = [k / (2 * n) for k in range(2 * n)]
        for k, t in enumerate(at):
            s = t + (r.uniform(-.12, .12) / n if 0 < k and i == 0 else 0); o.append((x0 + (x1 - x0) * s, u0 + (u1 - u0) * s, nx, nu, k % 2))
    return o + [(*way[-1], 0, 1, 0)]


HALF = courses(OUT)
def arch(back, inset=0., drop=0., deep=1., furrow=FURROW, slack=0.):
    """The outer arch at a depth: drawn in by `inset`, its upper part let down by `drop`."""
    H = []
    for x, u, nx, nu, f in HALF:
        q = inset + f * furrow; d = drop * max(0, (u - 100) / 90); H.append((max(3, x - nx * q), u - nu * q - d + (r.uniform(-slack, slack) if nx > .9 else 0) if u else 0, back - f * deep))
    crown = [(0, 190 - inset - furrow - drop, back - deep)]
    return [p.v(*q) for q in H] + [p.v(*q) for q in crown] + [p.v(-x, u, b) for x, u, b in reversed(H)]


def inner(way, back): return [p.v(x, u, back) for x, u in way] + [p.v(-x, u, back) for x, u in reversed(way)]


def stitch(A, B, col):
    """Skin between two open lines of any counts, by the share of the way along each."""
    def share(L):
        s = [0.]
        for a, b in zip(L, L[1:]): s.append(s[-1] + sum((i - j) ** 2 for i, j in zip(p.P[a], p.P[b])) ** .5)
        return [x / (s[-1] or 1) for x in s]
    s, t = share(A), share(B); i = j = 0
    while i < len(A) - 1 or j < len(B) - 1:
        if j == len(B) - 1 or i < len(A) - 1 and s[i + 1] + s[i] <= t[j + 1] + t[j]: p.tri(A[i], A[i + 1], B[j], col); i += 1
        else: p.tri(A[i], B[j + 1], B[j], col); j += 1


p.part('straw')
lip = arch(FRONT, 2, furrow=0, deep=0); a = arch(FRONT + 4, deep=0); k = arch(0, -.6, 1, slack=1.6); b = arch(BACK - 9, 0, 5, slack=.8); c = arch(BACK - 1, 8, 9)
for x, y in ((a, k), (k, b), (b, c)): p.between(x, y, STRAW, skip=(len(x) - 1,), both=False)
n = len(c); m = n // 2; mid = [p.v(0, p.P[c[i]][1], p.P[c[i]][2] + 3) for i in range(m)]           # the back, bellied a little, its courses running round from the sides
for i in range(m - 1): p.quad(c[i], c[i + 1], mid[i + 1], mid[i], STRAW); p.quad(mid[i], mid[i + 1], c[n - 2 - i], c[n - 1 - i], STRAW)
p.tri(c[m - 1], c[m], mid[-1], STRAW); p.tri(mid[-1], c[m], c[m + 1], STRAW)
p.between(lip, a, RIM, skip=(len(a) - 1,), both=False)
bi = inner(INB, BACK - 14); fj = inner([(x + 1, u + (1 if u > 150 else 0)) for x, u in INN], FRONT)
fi = inner(INN, FRONT + 2); stitch(lip, fj, RIM); p.between(fj, fi, RIM, skip=(7,), both=False)
p.between(fi, bi, IN, skip=(7,), both=False); p.cap(bi, IN)
stitch([lip[0], a[0], k[0], b[0], c[0], mid[0], c[-1], b[-1], k[-1], a[-1], lip[-1]], [fj[0], fi[0], bi[0], bi[-1], fi[-1], fj[-1]], IN)      # the foot, never seen

p.part('box'); p.board((0, 0, -6), (74, 47, 68), WOOD, chamfer=2, top=SEAT)
m = p.finish(); m.save('model.bin'); print(len(m.F), 'faces')
