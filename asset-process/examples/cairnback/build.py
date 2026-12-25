"""Cairnback: a mountain ram so old that travellers have built their summit cairn on its back.
Three tiles, own skeleton; idle, walk, attack (rear and butt), death. Run with `python kit/osrs.py build .`"""
import math
from osrskit.sculpt import Skin
from osrskit.rig import Rig, gait, carriage, strike, more, key
from osrskit.colour import hsl as h

HIDE, BACK, SHADE, DARK = h(5,3,27), h(5,3,34), h(5,3,19), h(5,2,11)
CREAM, CREAM2, FACE = h(7,2,68), h(6,2,55), h(5,3,17)
HORN, HORN2, BREAK = h(7,2,66), h(6,2,50), h(8,2,82)
ROCK, ROCK2, ROCK3, LICHEN = h(0,0,52), h(0,0,38), h(0,0,64), h(9,2,44)
RAG, RAG2, WOOD = h(0,6,42), h(0,6,30), h(5,3,30)
EYE, PUPIL, HOOF, NOSE = h(6,7,58), h(0,0,6), h(5,1,13), h(3,2,14)

HF, HUP = 20, 6                                          # head carried this much further forward and higher than first cut
L = 26                                                    # the whole body stands this much higher than the blockout
s = Skin(); s.glow('body', 0)                              # every face carries one face label, so that the whole beast can fade as it dies


def C(back, rows, label):
    return s.cut([(x, u + L, back) for x, u in rows], label)


# ---- trunk: ridge, upper, high side, widest, low side, belly, keel
s.part('body', 'chest')
T0 = C(-72,  [(0,194),(17,189),(38,172),(50,142),(45,106),(23,84),(0,77)], 'chest')
T1 = C(-48,  [(0,218),(23,212),(60,188),(78,146),(68,100),(33,68),(0,60)], 'chest')
T2 = C(-18,  [(0,228),(25,221),(64,192),(84,145),(71,97),(35,64),(0,56)], 'chest')
T3 = C(16,   [(0,210),(21,204),(46,178),(56,140),(52,100),(27,70),(0,64)], 'chest')
T4 = C(46,   [(0,197),(22,192),(54,170),(68,133),(61,93),(31,67),(0,63)], 'loin')
T5 = C(82,   [(0,188),(19,183),(39,165),(45,138),(39,110),(20,92),(0,88)], 'loin')
T6 = C(108,  [(0,196),(24,191),(56,171),(69,138),(58,104),(28,85),(0,81)], 'pelvis')
T7 = C(140,  [(0,184),(20,180),(48,162),(58,136),(48,108),(25,92),(0,88)], 'pelvis')
T8 = C(164,  [(0,166),(14,163),(29,150),(33,132),(27,115),(15,103),(0,99)], 'pelvis')
CAPE, CAPE2 = h(5,3,17), h(5,3,21)                       # the winter cape: neck and shoulder, ragged where it ends
cape = [CAPE, CAPE, CAPE2, CAPE2, SHADE, CREAM2]; hide = [DARK, HIDE, HIDE, HIDE, SHADE, CREAM2]; haunch = [DARK, BACK, BACK, HIDE, SHADE, SHADE]
brisket = [CAPE, CAPE, CAPE2, CAPE2, CREAM2, CREAM]
s.between(T0, T1, brisket)
s.between(T1, T2, cape, skip=(3,4))
for k in range(len(T2)):                                  # the cape ends in points: the diagonal of each strip divides the two paints
    m = min(k, len(T2) - 1 - k); j = (k + 1) % len(T2)
    if m in (3, 4): continue
    a, b = (cape[m], hide[m]) if m < 3 else (hide[m], hide[m])
    if (k % 2) ^ (k >= len(T2) // 2): s.tri(T2[k], T2[j], T3[j], a); s.tri(T2[k], T3[j], T3[k], b)
    else: s.tri(T2[k], T2[j], T3[k], a); s.tri(T2[j], T3[j], T3[k], b)
s.between(T3, T4, hide); s.between(T4, T5, hide)
s.between(T5, T6, hide, skip=(3,4)); s.between(T6, T7, haunch, skip=(3,4))
rump = [DARK, CREAM2, CREAM2, CREAM2, CREAM2, CREAM2]        # the white rump of a mountain sheep: the light shape behind
s.between(T7, T8, rump)
s.fan(T8, (0, 132 + L, 174), CREAM2)

# ---- tail: a short tuft
s.part('tail', 'tail')
t1 = s.ring((0, 158 + L, 170), 9, 7, 5, axis=(0,-.6,1)); t2 = s.ring((0, 144 + L, 188), 12, 9, 5, axis=(0,-1,.7), turn=36)
s.tube([t1, t2], HIDE, close=None); s.fan(t1, (0, 164 + L, 164), BACK); s.fan(t2, (0, 116 + L, 192), DARK)

# ---- neck: thick as the chest at the root, a cream ruff under it
s.part('neck', 'neck')
N1 = C(-98,  [(0,212),(13,208),(28,192),(35,166),(31,136),(18,117),(0,110)], 'neck')
N2 = C(-120, [(0,224),(13,220),(25,206),(29,186),(25,162),(15,146),(0,141)], 'neck2')
ruff = [CAPE, CAPE, CAPE2, CAPE2, SHADE, CREAM2]
s.between(T0, N1, ruff); s.between(N1, N2, ruff)

# ---- head
s.part('head', 'head')
HB = C(-136, [(0,236),(16,235),(29,222),(33,202),(28,178),(16,163),(0,158)], 'head')
HR = C(-156, [(0,232),(18,229),(36,215),(32,195),(23,180),(13,169),(0,165)], 'head')
HE = C(-171, [(0,221),(13,218),(22,207),(24,193),(20,177),(12,167),(0,164)], 'head')
HM = C(-190, [(0,208),(11,205),(17,195),(18,184),(16,170),(10,161),(0,158)], 'head')
HZ = C(-207, [(0,190),(10,187),(16,179),(17,168),(15,157),(9,151),(0,149)], 'head')
s.between(N2, HB, [CAPE, CAPE, CAPE2, CAPE2, SHADE, SHADE])
s.between(HB, HR, [CAPE, CAPE2, FACE, FACE, SHADE, SHADE])
s.between(HR, HE, [CREAM, BACK, FACE, FACE, SHADE, CREAM2], skip=(2,))
s.between(HE, HM, [CREAM, FACE, FACE, FACE, SHADE, SHADE])
s.between(HM, HZ, [CREAM, CREAM, CREAM2, CREAM, CREAM2, CREAM2])
s.fan(HZ, (0, 172 + L, -216), [NOSE, NOSE, CREAM2, CREAM2, CREAM2, CREAM2, CREAM2, CREAM2, CREAM2, CREAM2, NOSE, NOSE])
for q in (1, -1):
    # eye: two faces of the head's own skin, a slanted wedge under the brow
    s.part('eye', 'head'); o = s.opening(q, [HR, HE], 2)
    br = s.pts([(q*30, 209 + L, -160), (q*23, 204 + L, -169), (q*24, 196 + L, -168), (q*30, 199 + L, -159)])
    s.bridge(o, br, FACE)
    s.tri(br[0], br[1], br[2], EYE); s.tri(br[0], br[2], br[3], PUPIL)
    # nostril
    s.part('nostril', 'head')
    n = s.pts([(q*9, 175 + L, -214), (q*15, 172 + L, -209), (q*10, 165 + L, -212)]); s.tri(*n, PUPIL)
    # ear: a leaf sticking out under the curl
    s.part('ear', 'head')
    s.blade((q*28, 207 + L, -137), (q*60, 201 + L, -122), 10, (q*.3, .2, -1), HIDE, edge=DARK, thick=4)

# the lower jaw, its own piece under the muzzle
s.part('jaw', 'jaw')
j1 = s.ring((0, 160 + L, -156), 17, 9, 6, axis=(0,0,-1), turn=30); j2 = s.ring((0, 152 + L, -186), 12, 8, 6, axis=(0,0,-1), turn=30); j3 = s.ring((0, 149 + L, -206), 10, 6, 6, axis=(0,0,-1), turn=30)
s.tube([j1, j2, j3], [DARK, SHADE], close=None); s.cap(j1, DARK); s.cap(j3, CREAM2)

# beard: three hanging locks, blown a little to one side by the wind
s.part('beard', 'beard')
def lock(rows, col, tip):
    R = [s.cut([(x, u + L, b) for x, u, b in r]) for r in rows]
    for p, q in zip(R, R[1:]): s.between(p, q, col)
    s.fan(R[-1], (tip[0], tip[1] + L, tip[2]), col[-1])
lock([[(0,160,-200), (13,160,-182), (10,159,-164), (0,159,-158)],
      [(0,137,-196), (16,138,-180), (12,138,-164), (0,139,-158)],
      [(0,117,-186), (9,119,-174), (7,120,-164), (0,121,-160)]], [HIDE, SHADE, DARK], (3, 92, -172))
for q in (1, -1): s.blade((q*10, 140 + L, -174), (q*17, 100 + L, -160), 9, (q*.4, .2, -1), SHADE, thick=5)

# ruff: a ragged fringe from throat to brisket, each lock a wedge rooted along the keel, the longest at the chest
def tuft(part, lab, x0, x1, front, rear, tip, w, col, side):
    """front, rear: (up, back) of the root edge; x0, x1: how far out it sits there; tip: (x, up, back)."""
    s.part(part, lab)
    a1, a2 = s.v(x0 + w, front[0] + L, front[1], new=True), s.v(x0 - w, front[0] + L, front[1], new=True)
    b1, b2 = s.v(x1 + w, rear[0] + L, rear[1], new=True), s.v(x1 - w, rear[0] + L, rear[1], new=True)
    q = s.v(tip[0], tip[1] + L, tip[2], new=True)
    s.tri(a1, a2, q, col); s.tri(b1, q, b2, side); s.tri(a1, q, b1, side); s.tri(a2, b2, q, side); s.quad(a1, b1, b2, a2, side)


tuft('lockN', 'neck', 0, 0, (146, -114), (122, -96), (2, 92, -96), 11, CREAM, CREAM2)
tuft('lockN', 'neck', 0, 0, (126, -100), (100, -82), (-2, 62, -80), 12, CREAM2, CREAM)
tuft('lockC', 'chest', 0, 0, (104, -82), (80, -62), (3, 32, -60), 14, CREAM, CREAM2)
tuft('lockC', 'chest', 0, 0, (86, -68), (68, -44), (-2, 26, -36), 13, CREAM2, CREAM)
for q in (1, -1):
    tuft('lockL' if q > 0 else 'lockR', 'chest', q*22, q*30, (96, -70), (82, -50), (q*38, 46, -48), 7, CREAM2, SHADE)


# ---- horns: a full curl each side; the right one snapped on somebody's shield
def horn(q, path, sides=5):
    R = []
    for i, ((x, u, b), r) in enumerate(path):
        a = path[max(0, i-1)][0]; z = path[min(len(path)-1, i+1)][0]
        R.append(s.ring((q*x, u + L, b), r*.86, r*.86, sides, axis=(q*(z[0]-a[0]), z[1]-a[1], z[2]-a[2]), turn=18))
    return R


HP = [((27,224,-148), 17), ((48,245,-134), 19.5), ((68,238,-112), 18.5), ((85,207,-103), 16), ((86,174,-118), 13), ((87,163,-148), 9.5), ((104,178,-168), 6)]
s.part('horn', 'head')
R = horn(1, HP)
s.tube(R, [HORN, HORN2, HORN, HORN2, HORN, HORN2], close=None); s.fan(R[-1], (124, 198 + L, -168), HORN2); s.cap(R[0], HORN2)
R = horn(-1, HP[:4])
s.tube(R, [HORN, HORN2, HORN], close=None); s.cap(R[0], HORN2)
p = [s.P[i] for i in R[-1]]; c = [sum(a)/len(a) for a in zip(*p)]
s.move([R[-1][0]], x=-2, up=-16, back=6); s.move([R[-1][2]], up=-8, back=10)   # a jagged break
s.fan(R[-1], (c[0] - 2, c[1] - 7, c[2] + 6), BREAK)


# ---- legs
SIDES = [8, 7, 6, 6, 4, 5]                                # corners of each ring: many at the haunch, four at the shank


def leg(q, cuts, path, labels, ridge, names):
    s.part(names, labels[0]); o = s.opening(q, cuts, 3, 2)
    P = [((q*x, u, b), rx, ry) for i, (x, u, b, rx, ry) in enumerate(path)]

    def col(seg, k):
        side = math.cos(math.tau * k / SIDES[max(0, min(5, seg - 1))])
        if seg >= 5: return CREAM2                        # pale socks above the hooves
        if seg >= 2: return SHADE if side > -.3 else DARK  # dark stockings, so the legs part from the trunk at play size
        return HIDE if side > -.3 else SHADE
    R = s.limb(P, col, ridge=ridge, sides=SIDES, stagger=False, labels=labels, start=o, end=None, crest=.18, hollow=.08)
    x, u, b = path[-1][0], 0, path[-1][2]
    a = s.ring((q*x, 13, b - 3), 15, 18, 6, turn=30, label=labels[-1]); z = s.ring((q*x, 0, b - 5), 17, 21, 6, turn=30, label=labels[-1])
    s.bridge(R[-1], a, CREAM2); s.tube([a, z], HOOF, close=None); s.cap(z, DARK)


R_ = Rig('cairnback')
R_.joint('pelvis', None, (0, 150 + L, 112)); R_.joint('loin', 'pelvis', (0, 152 + L, 66)); R_.joint('chest', 'loin', (0, 152 + L, 30))
R_.joint('neck', 'chest', (0, 158 + L, -68)); R_.joint('neck2', 'neck', (0, 180 + L + HUP*.4, -102 - HF*.45)); R_.joint('head', 'neck2', (0, 196 + L + HUP, -132 - HF))
R_.joint('jaw', 'head', (0, 165 + L + HUP, -150 - HF)); R_.joint('beard', 'jaw', (0, 156 + L + HUP, -186 - HF)); R_.joint('tail', 'pelvis', (0, 162 + L, 162))
LEGS = []
for q, n in ((1, 'L'), (-1, 'R')):
    F, H = [f'F{n}{i}' for i in range(3)], [f'H{n}{i}' for i in range(3)]
    # (x, up, back, half width, half depth): only where the form changes
    leg(q, [T1, T2, T3], [(68, 118, -20, 23, 37), (65, 94, -27, 20, 27), (60, 74, -34, 12, 15), (60, 57, -39, 14, 18), (59, 39, -37, 10, 12), (59, 23, -38, 13, 15)],
        [F[0], F[0], F[0], F[1], F[1], F[2]], (0, 0, -1), 'foreleg')
    leg(q, [T5, T6, T7], [(60, 126, 108, 24, 42), (58, 104, 120, 20, 32), (54, 86, 139, 12, 17), (54, 67, 144, 12, 19), (53, 42, 134, 10, 12), (53, 23, 132, 13, 14)],
        [H[0], H[0], H[0], H[1], H[1], H[2]], (0, 0, 1), 'hindleg')
    R_.joint(F[0], 'chest', (q*60, 168, -18)); R_.joint(F[1], F[0], (q*59, 66, -38)); R_.joint(F[2], F[1], (q*59, 29, -37))
    R_.joint(H[0], 'pelvis', (q*54, 176, 108)); R_.joint(H[1], H[0], (q*54, 77, 142)); R_.joint(H[2], H[1], (q*53, 30, 133))
    LEGS += [(F, (q*59, 0, -41), None, -1), (H, (q*53, 0, 129), None, 1)]


# ---- the cairn: slabs a traveller could lift, each a stone of its own that can fall
def stone(name, c, rx, ru, rz, seed, col, top, n=6, under=None):
    s.part(name, name)
    j = lambda k, m: 1 + .2 * math.sin(seed * 12.9 + k * 4.7 + m * 2.3)
    rings = []
    for m, (fu, fr) in enumerate(((-1., .72), (-.45, 1.04), (.5, .98), (1., .66))):
        rings.append([s.v(c[0] + rx*fr*j(k, m)*math.cos(math.tau*k/n + seed + m*.12), c[1] + ru*fu + 2*math.sin(seed*3 + k*2.1)*(m > 1),
                          c[2] + rz*fr*j(k + 3, m)*math.sin(math.tau*k/n + seed + m*.12), new=True) for k in range(n)])
    s.tube(rings, [under or ROCK2, col, top], close=None); s.cap(rings[0], ROCK2); s.cap(rings[-1], top)


Y = L + 214
stone('stone1', (1, Y + 8, 18), 50, 16, 45, 1.0, ROCK, ROCK3)
stone('stone2', (-13, Y + 35, 26), 37, 13, 30, 2.3, ROCK2, ROCK, under=ROCK2)
stone('stone3', (9, Y + 59, 15), 31, 12, 22, 4.1, ROCK, ROCK3)
stone('stone4', (-5, Y + 83, 22), 14, 15, 17, 5.6, ROCK2, ROCK, n=5)
stone('stone5', (44, Y - 16, 40), 22, 13, 20, 3.3, ROCK2, LICHEN)
stone('stone6', (-46, Y - 18, 8), 20, 12, 22, 0.4, ROCK2, ROCK)
stone('stone7', (-24, Y - 6, 52), 18, 11, 17, 2.0, ROCK, ROCK3)

# the prayer staff and its torn rag, streaming back
s.part('staff', 'staff'); s.bar([(20, Y, 36), (30, Y + 58, 48), (37, Y + 122, 60)], 4, [WOOD, WOOD], n=4)
def sheet(part, lab, pts, col, col2):                      # a closed wedge: two flat open sheets get re-wound by finish() and vanish from one side
    s.part(part, lab)
    a, b = ([s.v(x + off, u, z, new=True) for x, u, z in pts] for off in (3, -3))
    n = len(pts)
    for i in range(1, n - 1): s.tri(a[0], a[i], a[i+1], col); s.tri(b[0], b[i+1], b[i], col2)
    for i in range(n): j = (i + 1) % n; s.tri(a[i], b[i], b[j], col2); s.tri(a[i], b[j], a[j], col2)


sheet('rag1', 'rag1', [(37, Y + 126, 60), (46, Y + 120, 104), (46, Y + 82, 98), (33, Y + 86, 55)], RAG, RAG2)
sheet('rag2', 'rag2', [(46, Y + 120, 104), (60, Y + 128, 160), (51, Y + 104, 132), (58, Y + 72, 154), (46, Y + 82, 98)], RAG, RAG2)

print('knit', s.knit(('body', 'neck', 'foreleg', 'hindleg'), 1.5))
s.grain(('body', 'neck'), along=(0, -.35, 1), share=.25, step=4, run=3, seed=11, only=(HIDE, BACK, CAPE, CAPE2))     # a few strokes of coat
s.shadow(108, 190, 8)
HC = (0, 196 + L, -132)
for i, lab in enumerate(s.L):
    x, u, b = s.P[i]
    if lab in ('head', 'jaw', 'beard'): s.move([i], x=x*.08, up=(u - HC[1])*.08 + HUP, back=(b - HC[2])*.08 - HF)
    elif lab == 'neck2': s.move([i], up=HUP*.6, back=-HF*.65)
    elif lab == 'neck': s.move([i], up=HUP*.2, back=-HF*.25)
R_.joint('stone1', 'chest', (0, Y, 20)); R_.joint('stone2', 'chest', (-6, Y + 22, 22)); R_.joint('stone3', 'chest', (4, Y + 48, 18)); R_.joint('stone4', 'chest', (-1, Y + 71, 21))
R_.joint('stone5', 'chest', (44, Y - 16, 40)); R_.joint('stone6', 'chest', (-46, Y - 18, 8)); R_.joint('stone7', 'chest', (-24, Y - 6, 52))
R_.joint('staff', 'chest', (20, Y, 36)); R_.joint('rag1', 'staff', (36, Y + 106, 58)); R_.joint('rag2', 'rag1', (46, Y + 101, 101))
R_.pins(s); m = s.finish(R_.numbers()).even(); m.save('model.bin')

# ---- motion
S, T = math.sin, math.tau


def flutter(t, per=20, amp=1.):
    u = T*t/per
    return {'rag1': (6*amp*S(u), 14*amp*S(u + .6), 0), 'rag2': (9*amp*S(u - 1.3), 26*amp*S(u - 1.1), 0)}


CYCLE, BACKUP = 48, 249                                   # the back's height, without horns and cairn
base = carriage(LEGS, BACKUP, 'heavy', between=['loin'], neck=['neck', 'neck2'], head='head', tail=['tail'], low=.045)


def walkbody(u):
    """The trunk of a real heavy walk, and on top of it what only this one has: beard, jaw, staff, and stones that rock later the higher they lie."""
    p = more(base(u), {'neck': (-3, 0, 0), 'neck2': (-1, 0, 0), 'beard': (14*S(2*T*u + 1), 0, 8*S(T*u)), 'jaw': (-1.5 - 1.5*S(2*T*u), 0, 0), 'staff': (3*S(2*T*u + 1.2), 0, 5*S(T*u + 1.1)),
                       'stone2': (0, 0, 1.5*S(T*u + .9)), 'stone3': (0, 0, 2.5*S(T*u + 1.3)), 'stone4': (2.5*S(2*T*u), 0, 4*S(T*u + 1.7))})
    p.update(flutter(u*CYCLE, CYCLE/2))
    return p


g = gait(R_, LEGS, CYCLE, 4.0, .6, 24, walkbody, tip=22, lead=4)
R_.sampled('walk', g, CYCLE, 3)
print('walk reach', round(g.reach, 3), 'half stance', round(g.half, 1))

REACH = {}


def stand(p, feet=None, name=''):
    for l, f, ph, b in LEGS:
        at = feet.get(l[0], f) if feet else f
        r = R_.plant(p, l, f, at, b); REACH[name] = max(REACH.get(name, 0), r)
    return p


def idle(t):
    u = t/120; br = S(T*u*2)
    look = key(t, (0, 0), (30, 0), (50, 1), (78, 1), (100, 0), (120, 0))
    snort = key(t, (0, 0), (84, 0), (90, 1), (100, 0), (120, 0))
    chew = max(0, S(T*u*8)) if 6 < t < 66 else 0
    p = {'pelvis.move': (0, -4 - .8*br, 0), 'chest.move': (0, 1.6*br, 0), 'chest': (.8*br, 0, 0), 'neck': (-2 + 2*S(T*u) - 5*snort, 10*look, 0), 'neck2': (1.5*S(T*u + .6), 9*look, 0),
         'head': (2*S(T*u*2 + .6) + 9*snort, 8*look, -5*look), 'jaw': (-6*chew - 9*snort, 0, 0), 'beard': (4*S(T*u*3), 0, 5*S(T*u*2)), 'tail': (10*max(0, S(T*u*4)), 16*S(T*u*3), 0),
         'staff': (1.2*S(T*u*2), 0, 1.2*S(T*u*3))}
    p.update(flutter(t, 24))
    return stand(p, name='idle')


R_.sampled('idle', idle, 120, 4)

# the attack: it draws back and down, rears as rams do, drops onto the horns a step ahead, stops dead, steps back
WAY_ = dict(kind='toss', k=1.1, flex=2.2)          # the great bull's own: he throws himself up in front, kicks out behind and lands on the horns (it was the bear's `maul` before, like five others)
A = strike(R_, LEGS, BACKUP, length=72, hit=40, **WAY_, between=['loin'], neck=['neck', 'neck2'], head='head', stand=idle(0), nod=.8)


def attack(t):
    k = lambda *pts: key(t, (0, 0), *pts, (A.length, 0)); g, o, h = A.gather, A.top, A.hit; p = A(t)
    more(p, {'neck': (k((o, -14), (h, -8)), 0, 0), 'head': (k((o, -22), (h, -10)), 0, 0), 'jaw': (k((g, 0), (o, -22), (h, 0), (h + 20, -10)), 0, 0),
             'beard': A.drag(t, 'head', period=20, much=.9), 'tail': A.drag(t, period=22), 'staff': A.drag(t, 'chest', period=10, much=.35)})
    # the cairn takes the blow late: the upper stones hop and clack back down
    for n, (d, up, sw) in (('stone2', (0, 5, -4)), ('stone3', (1, 11, 7)), ('stone4', (2, 22, -12))):
        hop = k((h + 1 + d*2, 0), (h + 5 + d*2, 1), (h + 9 + d*2, 0), (h + 12 + d*2, .25), (h + 15 + d*2, 0)); p[n] = (-sw*hop, 0, sw*hop); p[n + '.move'] = (0, up*hop, 0)
    p.update(flutter(t, 16, 1.3))
    return p


R_.clip('attack', A.length, {t: attack(t) for t in A.times}, hold=A.hold, ease='hold', priority=6)
print('attack: gathers', A.gather, 'top', A.top, 'hits', A.hit, 'reach', round(A.reach, 3), A.worst)

# the death: a bellow, a stagger, and the whole beast goes over on its side; the cairn it has carried all its life rolls off in front of it, and it fades.
import numpy as np
from osrskit.rig import fall
D = fall(R_, s, LEGS, [], BACKUP, 'side', side=1, length=150, pace=1.2, between=['loin'], neck=['neck', 'neck2'], head='head', tail=['tail'], stand=idle(0), also=['jaw', 'beard'])
# where the stones end up, on the side he falls to: (leaves at, x, back, turn). They turn mostly about the vertical, or the light baked into them reads black
T0 = D.down
FALL = {'stone4': (T0 - 9, 330, -46, (16, 140, -20)), 'stone3': (T0 - 7, 285, 36, (-12, 150, 14)), 'stone2': (T0 - 5, 262, 96, (10, -110, -16)), 'stone1': (T0 - 4, 238, -8, (4, 60, 10)),
        'stone6': (T0 - 6, 300, 120, (-14, 90, 0)), 'stone5': (T0 - 3, 226, 60, (8, -60, 8)), 'stone7': (T0 - 5, 262, 158, (6, 120, -8))}


def laid(j, at, back, turn):
    """Where joint j has to stand so that its stone lies on the floor there."""
    q = {}; R_.put(q, j, (at, 100, back), turn); return np.array((at, 100 - R_.low(q, s, [j]), back), float)


def death(t):
    k = lambda *q: key(t, (0, 0), *q); p = D(t); p.pop('staff', None)
    more(p, {'jaw': (k((D.up * .6, -28), (D.up + 5, -30), (D.down, -10), (D.rest, -6)), 0, 0), 'beard': (k((D.up, -24), (D.down - 4, 0)), 0, 0)})
    for n, (t0, x, z, turn) in FALL.items():
        if t <= t0: continue
        w = min(1, (t - t0) / 15); a = np.array(R_.world(D(t0), n)); b = laid(n, x, z, turn); hop = 5 * S(math.pi * min(1, max(0, (t - t0 - 15) / 7)))
        R_.put(p, n, tuple(np.array((a[0] + (b[0] - a[0]) * w, a[1] + (b[1] - a[1]) * w * w + 8 * S(math.pi * w) + hop, a[2] + (b[2] - a[2]) * w))), tuple(v * w for v in turn))
    t0 = T0 - 7                                                                 # the staff goes with them and lies flat, its rag beside it
    if t > t0:
        w = min(1, (t - t0) / 14); a = np.array(R_.world(D(t0), 'staff')); q = {}; R_.put(q, 'staff', (300, 100, -60), (0, 30, 86)); b = np.array((300., 101 - R_.low(q, s, ['staff']), -60.)); R_.put(p, 'staff', tuple(a * (1 - w) + b * w - np.array((0, (a[1] - b[1]) * (w * w - w), 0))), (0, 30 * w, 20 + 66 * w))
        p['rag1'] = (0, -10 * w, 0); p['rag2'] = (0, -20 * w, 0)
        for _ in range(3):
            lo = R_.low(p, s, ['staff', 'rag1', 'rag2'])
            if lo >= 0: break
            M = R_.frame(p, 'chest')[0]; p['staff.move'] = tuple(np.array(p['staff.move']) + M.T @ np.array((0, 1 - lo, 0)))
    p['body.fade'] = k((D.length - 36, 0), (D.length - 6, 1)); return p


R_.fade('body', [s.glows['body']])
R_.clip('death', D.length, {t: death(t) for t in D.times}, hold=D.hold, ease='hold', priority=10, loop_frames=1); print('death', D.up, D.down, D.rest, D.found)
R_.write('clips')
print('reach', {k: round(v, 3) for k, v in REACH.items()})
