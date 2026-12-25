"""The field of the Unshorn. python osrs.py run build.py : ground.json, upper.json, ensemble.json (asleep), rising.json, awake.json, changes.json, pieces/ (the hill, the flock that lies against it, what the field becomes)."""
import json, math, random, shutil, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np
from osrskit import ground
from osrskit.asset import game
from osrskit.model import Model
from osrskit.effects import Fx
from osrskit.rig import Rig
from osrskit.sculpt import Skin
from osrskit.colour import hsl as hs
from world import *
T, U, L = ground.place(AT, 51); nm = game().names('obj'); G = game(); tau = math.tau
smooth = lambda a, b, v: (lambda u: u * u * (3 - 2 * u))(max(0., min(1., (v - a) / (b - a))))
rim = lambda x, y: (abs((x - 13.5) / 9.6) ** 4 + abs((y - 13.5) / 9.6) ** 4) ** .25          # 1 at the fence
for (x, y), t in T.items():          # the field inside the fence is made level, its edge and all beyond it are the donor's
    h = t.get('high') or 0; k = 1 - smooth(.80, 1.10, rim(x + C, y + C)); t['high'] = int(round((H * k + h * (1 - k)) / 8)) * 8
size = lambda i, r: (lambda s: s if r % 2 == 0 else s[::-1])(G.obj(i)['size'])
IN = lambda x, y: rim(x + .5, y + .5) < .99
rows, gone = [], []
for q in L:
    n = nm.get(q[0]) or ''; x, y = q[1] + C, q[2] + C; a, b = size(q[0], q[4]) if q[3] in (10, 11) else (1, 1)
    clear = q[3] in (10, 11) and IN(x, y) and ('tree' in n or 'xmas' in n or 'blue3' in n)                # one oak and what a quest put there: out, asleep and awake
    hill = SPAWN[0] <= x < SPAWN[0] + 5 and SPAWN[1] <= y < SPAWN[1] + 5
    (gone if clear or hill and q[3] != 22 else rows).append(q)
print(len(L), 'pieces of the donor,', len(gone), 'taken away', sorted({nm.get(q[0]) or '?' for q in gone if q[3] != 22}))
P = [dict(use=q[0], at=[q[1] + C, q[2] + C], rot=q[4], shape=q[3], **({'plane': 1} if q[5] else {})) for q in rows]
EMPTY = Model.new([(0, 0, 0), (2, 0, 0), (0, 0, 2)], [[0, 1, 2]], [0], [0, 0, 0], alpha=[255]); shutil.rmtree('pieces', ignore_errors=True)

# the game's own grass grows round its foot, thicker than elsewhere (nobody mows there), and three lumps of the chalk lie about in the field, so that it is not the only pale stone in it
rg_ = random.Random(8); HAVE = {tuple(p['at']) for p in P if p['shape'] == 22}
for x in range(SPAWN[0] - 1, SPAWN[0] + 6):
    for y in range(SPAWN[1] - 1, SPAWN[1] + 6):
        if (x, y) not in HAVE and not (SPAWN[0] < x < SPAWN[0] + 4 and SPAWN[1] < y < SPAWN[1] + 4) and rg_.random() < .8: P.append(dict(use=rg_.choice((4735, 4735, 4736, 4737, 4738)), at=[x, y], rot=rg_.randrange(4), shape=22))
# ---------------------------------------------------------------- the hill: he himself in his sleeping pose, one thing of five by five tiles; his head and legs under the wool are left out
Z = np.load(pathlib.Path('../boss/asleep.npz')); V, F, Cc, al, pr = Z['P'] * S, Z['F'], Z['C'], Z['alpha'], Z['pri']
show = (Z['part'] == 'wool') & (al < 200) & (V[F][:, :, 1].max(1) > -4); vs = sorted({int(v) for f in F[show] for v in f}); to = {v: k for k, v in enumerate(vs)}; Q = np.round(V[vs]); Q[:, 1] = np.maximum(Q[:, 1], -14)
FT, FF, FC = [], [], []; APR = [hs(14, 5, 19), hs(14, 5, 21), hs(14, 5, 18)]; ra = random.Random(3); N = 20; ANG = [tau * k / N for k in range(N)]; hor = np.hypot(Q[:, 0], Q[:, 2])
def reach_(a, lo=0, hi=90): d = np.array((math.cos(a), math.sin(a))); b = (Q[:, 1] >= lo) & (Q[:, 1] < hi); return float((Q[b][:, (0, 2)] @ d).max())
ring3 = [[(math.cos(a) * (reach_(a) + d + ra.uniform(-12, 12) + (22 * math.sin(3 * a + 1) + 16 * math.sin(5 * a) if i == 2 else 0)), h_ + (ra.uniform(-14, 18) + 46 * max(0, -math.sin(a)) ** 3 if i == 0 else 0), math.sin(a) * (reach_(a) + d + ra.uniform(-12, 12) + (22 * math.sin(3 * a + 1) + 16 * math.sin(5 * a) if i == 2 else 0))) for a in ANG] for i, (d, h_) in enumerate(((-30, 50), (4, 18), (24, -6)))]          # the field runs up against him: three rings of turf, unequal
base_n = len(Q); FT = [p for r_ in ring3 for p in r_]
for i in (0, 1):
    for k in range(N): k2 = (k + 1) % N; a_, b_, c_, d_ = (base_n + i * N + k, base_n + i * N + k2, base_n + (i + 1) * N + k2, base_n + (i + 1) * N + k); FF += [[a_, b_, c_], [a_, c_, d_]]; FC += [APR[(k * 3 + i) % 3]] * 2
Q = np.vstack([Q, np.round(np.array(FT))]); f0 = np.array(FF); nn = np.cross(Q[f0[:, 1]] - Q[f0[:, 0]], Q[f0[:, 2]] - Q[f0[:, 0]])[:, 1]; FF = [f if v < 0 else f[::-1] for f, v in zip(FF, nn)]; f1 = [[to[int(v)] for v in f] for f in F[show]]; t0 = f1[0]
m = Model.new([(int(a), int(-b), int(z)) for a, b, z in Q], f1 + FF, [int(c) for c in Cc[show]] + FC, [0] * len(Q), alpha=[0] * (len(f1) + len(FF)), priorities=[int(p) for p in pr[show]] + [0] * len(FF)); f = pathlib.Path('pieces/hill'); f.mkdir(parents=True); m.save(str(f / 'model.bin')); EMPTY.save(str(f / 'gone.bin'))
json.dump(dict(kind='object', name='White hill', size=[5, 5], shape=10, ambient=25, contrast=25, models=['model.bin'], peers=[], solid=True, states={'gone': {'models': ['gone.bin'], 'solid': False}}), open(f / 'asset.json', 'w')); print('the hill:', int(show.sum()), 'faces,', [int(v) for v in np.ptp(Q, 0)])
P.append(dict(use='pieces/hill', at=list(SPAWN), rot=0, shape=10))

# ---------------------------------------------------------------- the flock about it is the game's own (FLOCK in world.py, "flock" in fight.json): creatures, not pieces of the place. Three lumps of chalk lie between them
GO = []


def lump_(name, r_, seed):
    s = Skin(); q_ = random.Random(seed); s.part('stone', 'a'); lo = [s.v(math.sin(tau * k / 7) * r_ * q_.uniform(.85, 1.15), -6, math.cos(tau * k / 7) * r_ * q_.uniform(.7, 1.0), new=True) for k in range(7)]; hi = [s.v(math.sin(tau * k / 7 + .2) * r_ * .62, r_ * q_.uniform(.45, .7), math.cos(tau * k / 7 + .2) * r_ * .5, new=True) for k in range(7)]; t = s.v(4, r_ * .72, 0, new=True)
    for k in range(7): j = (k + 1) % 7; s.quad(lo[j], lo[k], hi[k], hi[j], hs(8, 1, 62 if k % 3 else 54)); s.tri(hi[j], hi[k], t, hs(13, 4, 24) if seed == 3 and k < 4 else hs(8, 1, 70))
    r = Rig('stone'); r.joint('a', None, (0, 0, 0)); m = s.finish(r.numbers()); f = pathlib.Path('pieces') / name; f.mkdir(parents=True); m.save(str(f / 'model.bin')); EMPTY.save(str(f / 'gone.bin')); json.dump(dict(kind='object', name='Chalk', size=[1, 1], shape=10, ambient=25, contrast=25, models=['model.bin'], peers=[], solid=True, states={'gone': {'models': ['gone.bin'], 'solid': False}}), open(f / 'asset.json', 'w')); return f.as_posix()
for n, r_, sd, at in (('sheepstone-a', 50, 3, (17, 17)), ('sheepstone-b', 30, 4, (18, 17)), ('sheepstone-c', 42, 5, (8, 9))): GO.append((n, 0, 0, 0, at, 0)); P.append(dict(use=lump_(n, r_, sd), at=list(at), rot=0, shape=10))          # they go when he gets up, with the flock
SHEEP = {q[4] for q in GO} | {q[1:] for q in FLOCK}; P = [p for p in P if not (tuple(p['at']) in SHEEP and isinstance(p['use'], int) and p['shape'] in (10, 11))]

# ---------------------------------------------------------------- what he makes of the field: his wool had grown into it, and the turf goes with him. Bare earth from wall to wall, wave by wave outward from where he gets up;
# round the edge the field lies rolled up like a carpet, and blocks of the chalk it lay on stand among the rolls. Asleep nothing of it is there
rm = random.Random(44); MUDS = [[hs(6, 3, a), hs(6, 3, a), hs(6, 3, b)] for a, b in ((26, 25), (27, 26), (28, 27), (29, 28), (30, 29))]; BED = [hs(8, 3, 50), hs(8, 3, 46), hs(8, 3, 43)]
CHALK = [hs(8, 1, 66), hs(8, 1, 56), hs(8, 1, 72)]; GRASS = [hs(13, 5, 28), hs(13, 5, 31), hs(12, 5, 29), hs(14, 5, 27)]; SOIL = [hs(6, 4, 27), hs(6, 4, 22), hs(6, 4, 18)]
CEN = (13.5, 13.5); ring_ = lambda a: 8.95 / (abs(math.cos(a)) ** 3.4 + abs(math.sin(a)) ** 3.4) ** (1 / 3.4) + .22 * math.sin(5 * a + 1) - .1          # just inside the fence, its corners rounded
in_ring = lambda x, y: math.hypot(x + .5 - CEN[0], y + .5 - CEN[1]) < ring_(math.atan2(y + .5 - CEN[1], x + .5 - CEN[0])) + .1
torn = [(x, y) for x in range(3, 24) for y in range(3, 24) if (x - C, y - C) in T and in_ring(x, y)]; inn = set(torn); cor = {}
tops = lambda x, y: [(T.get((x + i - C, y + j - C), {}).get('high') or 0) for i, j in ((0, 0), (1, 0), (1, 1), (0, 1))]
STAND = {}
for q in P:
    if isinstance(q['use'], int) and not q.get('plane') and tuple(q['at']) in inn and q['shape'] in (10, 11, 22): STAND.setdefault(tuple(q['at']), []).append(q)
def corner(i, j):
    if (i, j) not in cor:
        a_ = [(i - a, j - b) for a in (0, 1) for b in (0, 1) if (i - a, j - b) in inn]; mx = sum(a + .5 - i for a, b in a_) / max(1, len(a_)); mz = sum(b + .5 - j for a, b in a_) / max(1, len(a_)); k_ = {1: rm.uniform(56, 92), 2: rm.uniform(-10, 44), 3: rm.uniform(-60, -20)}.get(len(a_), 0)
        cor[i, j] = (i * 128 + mx * k_ + rm.uniform(-13, 13) * (k_ != 0), j * 128 + mz * k_ + rm.uniform(-13, 13) * (k_ != 0))
    return cor[i, j]
noise = lambda x, y: math.sin(x * .55 + 1.3) + math.sin(y * .6 + x * .25) + .7 * math.sin((x - y) * .9)
UPW = lambda f_: lambda a, b, c, col: f_.tri(a, b, c, col) if (f_.P[b][2] - f_.P[a][2]) * (f_.P[c][0] - f_.P[a][0]) - (f_.P[b][0] - f_.P[a][0]) * (f_.P[c][2] - f_.P[a][2]) > 0 else f_.tri(a, c, b, col)
def piece(name, f_, shape=22, ambient=25, contrast=20, title='Torn ground', size=1):
    g_ = Rig('torn'); g_.joint('floor', None, (0, 0, 0)); g_.clip('still', 4, {0: {}}, hold=[4]); f = pathlib.Path('pieces') / name; f.mkdir(parents=True)
    f_.finish(quiet=True).save(str(f / 'woken.bin')); EMPTY.save(str(f / 'model.bin')); json.dump(dict(kind='object', name=title, size=[size, size], shape=shape, ambient=ambient, contrast=contrast, models=['model.bin'], peers=[], solid=False, states={'woken': {'models': ['woken.bin']}}), open(f / 'asset.json', 'w')); return f.as_posix()
STONES = {(9, 9), (17, 8), (7, 14), (19, 16), (11, 19), (16, 20), (13, 6), (20, 11), (6, 18), (8, 6)}; STONES = {q for q in STONES if not any(p['shape'] == 22 for p in STAND.get(q, []))}
OVAL = [(13.5 + math.cos(tau * k / 18) * (2.25 + .22 * math.sin(k * 2.1 + 1)), 14.4 + math.sin(tau * k / 18) * (2.55 + .22 * math.sin(k * 1.7))) for k in range(18)]
def cut_to(poly, x, y):
    for ax, lim, sg in ((0, x, 1), (0, x + 1, -1), (1, y, 1), (1, y + 1, -1)):
        out = []
        for a, b in zip(poly, poly[1:] + poly[:1]):
            ia, ib = (a[ax] - lim) * sg >= 0, (b[ax] - lim) * sg >= 0
            if ia: out.append(a)
            if ia != ib: u = (lim - a[ax]) / (b[ax] - a[ax]); out.append((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u))
        poly = out
        if not poly: return []
    return poly
bed = lambda x, y: len(cut_to(OVAL, x, y)) > 2 and area(cut_to(OVAL, x, y)) > .04
def area(p): return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1]))) / 2
full = lambda x, y: all((x + a, y + b) in inn for a in (-1, 0, 1) for b in (-1, 0, 1)) and (x, y) not in STONES
wave = lambda x, y: 60 + 30 * min(4, max(0, int((math.hypot(x + .5 - 13.5, y + .5 - 14.5) - 1.2) / 2.0))); step_ = lambda x, y: (wave(x, y) - 60) // 30          # server ticks: outward from where he stands up
SQ = [(-64, -64), (0, -64), (64, -64), (64, 0), (64, 64), (0, 64), (-64, 64), (-64, 0)]
def plain(name, pal, v_):
    f_ = Fx(); f_.part('mud', 'floor'); up_ = UPW(f_); m_ = f_.v(rm.uniform(-26, 26), 2, rm.uniform(-26, 26)); o_ = [f_.v(a, 2, b) for a, b in SQ]; [up_(m_, o_[k], o_[(k + 1) % 8], pal[(k // 3 + v_) % 3]) for k in range(8)]; return piece(name, f_)
PLAIN = {}; DRAG = {}
def drag(name, k, diag, v_):
    """the ground the turf was dragged over: furrows that run from the edge toward him, a ridge of crumbs beside each, torn roots, a rag of his wool caught here and there"""
    f_ = Fx(); f_.part('mud', 'floor'); up_ = UPW(f_); pal = MUDS[k]; m_ = f_.v(rm.uniform(-26, 26), 2, rm.uniform(-26, 26)); o_ = [f_.v(a, 2, b) for a, b in SQ]; [up_(m_, o_[j], o_[(j + 1) % 8], pal[(j // 3 + v_) % 3]) for j in range(8)]
    d_ = np.array((1, 1)) / 2 ** .5 if diag else np.array((1., 0.)); n_ = np.array((-d_[1], d_[0]))
    def line(o, a, b, wa, wb, y, col, bend=0.):
        P_ = [d_ * t + n_ * (o + bend * math.sin((t - a) / max(1, b - a) * math.pi)) for t in (a, (a + b) / 2, b)]; W_ = (wa, max(wa, wb) * .9, wb)
        for p, q, u, v in zip(P_, P_[1:], W_, W_[1:]): c4 = [f_.v(*(lambda e: (float(max(-64, min(64, e[0]))), y, float(max(-64, min(64, e[1])))))(e)) for e in (p + n_ * u, q + n_ * v, q - n_ * v, p - n_ * u)]; up_(c4[0], c4[1], c4[2], col); up_(c4[0], c4[2], c4[3], col)
    long_ = 90 if diag else 64; base_ = (26, 27, 28, 29, 30)[k]
    rows_ = ((-30, -long_, long_ * .1, 5, 13), (8, -long_, long_, 14, 17), (34, -long_ * .1, long_, 9, 4)) if v_ == 0 else ((-14, -long_, long_, 17, 14), (26, -long_ * .3, long_ * .7, 4, 8))          # one broad scrape from edge to edge, so that it goes on in the next tile, and thin ones that begin and end anywhere
    for i, (o, a, b, w1, w2) in enumerate(rows_):
        be = rm.uniform(-7, 7); broad = w1 > 12; line(o, a, b, w1, w2, 4, hs(6, 3, base_ - (4 if broad else 6)), be); line(o + max(w1, w2) * 1.15, a + 14, b - 16, 3.5, 2.5, 5, hs(6, 3, base_ + 4), be)
    for _ in range(3): e = d_ * rm.uniform(-40, 40) + n_ * rm.uniform(-50, 50); t = rm.uniform(0, 6); q3 = [f_.v(e[0] + math.cos(t + a) * 7, 7, e[1] + math.sin(t + a) * 6) for a in (0, 2.2, 4.1)]; up_(*q3, hs(12, 4, 26) if rm.random() < .5 else hs(6, 3, 38))
    if v_ == 1:          # a rag of wool
        e = d_ * rm.uniform(-24, 24) + n_ * rm.uniform(-6, 8); f_.part('wool', 'floor'); rim_ = [f_.v(e[0] + math.cos(tau * j / 6) * rm.uniform(12, 23), 5, e[1] + math.sin(tau * j / 6) * rm.uniform(9, 17)) for j in range(6)]; top_ = f_.v(e[0], 17, e[1]); [up_(top_, rim_[j], rim_[(j + 1) % 6], hs(7, 1, 72 if j % 2 else 60)) for j in range(6)]
    return piece(name, f_)
def dragged(x, y):
    """-> (piece, how it is turned) for a tile of the open ground the turf was dragged over, else None"""
    dx, dy = x + .5 - 13.5, y + .5 - 14.5; r_ = math.hypot(dx, dy); q = random.Random(x * 131 + y * 17)
    if r_ < 3.3 or not full(x, y) or bed(x, y) or len(set(tops(x, y))) > 1 or q.random() > (.62 if q.random() < .5 + .5 * math.sin(math.atan2(dy, dx) * 5 + 1) else .10): return None          # in five or six swathes, not everywhere
    sec = round(math.atan2(dy, dx) / (math.pi / 4)) % 4; k = 1 if r_ < 5.4 else 2 if r_ < 7.2 else 4; v_ = q.random() < .22; n = f"drag-{k}{'d' if sec % 2 else 's'}{int(v_)}"
    if n not in DRAG: DRAG[n] = drag(n, k, sec % 2 == 1, int(v_))
    return DRAG[n], (0, 0, 1, 1)[sec]
def ground_piece(x, y):
    t4 = tops(x, y); lv = float(np.mean(t4)); v_ = max(0, min(2, int(1.5 + noise(x, y) * .75))); k_ = step_(x, y); b_ = area(cut_to(OVAL, x, y) or [(0, 0)]) > .995; pal = BED if b_ else MUDS[max(0, min(4, k_ + (v_ - 1) * (k_ % 2)))]
    if full(x, y) and len(set(t4)) == 1 and (b_ or not bed(x, y)):
        n = f"{'bed' if b_ else 'mud'}-{k_}{v_}"
        if n not in PLAIN: PLAIN[n] = plain(n, pal, v_)
        return PLAIN[n]
    f_ = Fx(); f_.part('mud', 'floor'); cx, cz = x * 128 + 64, y * 128 + 64; c4 = [corner(x + a, y + b) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))]; up_ = UPW(f_)
    def lie(a, b): u, w = max(0, min(1, (a - x * 128) / 128)), max(0, min(1, (b - y * 128) / 128)); return t4[0] * (1 - u) * (1 - w) + t4[1] * u * (1 - w) + t4[2] * u * w + t4[3] * (1 - u) * w - lv + 3
    pts = []
    for k in range(4):
        (a, b), (e, g_) = c4[k], c4[(k + 1) % 4]; nb = [(x, y - 1), (x + 1, y), (x, y + 1), (x - 1, y)][k]; sh_ = 0 if nb in inn else rm.uniform(-26, 22); pts += [(a, b), ((a + e) / 2 + (cx - (a + e) / 2) / 64 * sh_, (b + g_) / 2 + (cz - (b + g_) / 2) / 64 * sh_)]
    m_ = f_.v(0, max(0, (t4[0] + t4[2]) / 2 - lv, (t4[1] + t4[3]) / 2 - lv) + 3, 0); o_ = [f_.v(a - cx, lie(a, b), b - cz) for a, b in pts]; [up_(m_, o_[k], o_[(k + 1) % 8], pal[(k // 3 + x + y) % 3]) for k in range(8)]
    if bed(x, y):          # where he lay: the edge of it on this tile
        f_.part('bed', 'floor'); q_ = [f_.v((a - x - .5) * 128, 6, (b - y - .5) * 128) for a, b in cut_to(OVAL, x, y)]; [up_(q_[0], q_[k], q_[k + 1], BED[1]) for k in range(1, len(q_) - 1)]
    if (x, y) in STONES:          # a lump of the chalk
        f_.part('stone', 'floor'); a0 = rm.uniform(0, 6); q_ = [(30 * ((x * 7) % 3 - 1) + math.sin(a0 + tau * k / 5) * rm.uniform(22, 36), math.cos(a0 + tau * k / 5) * rm.uniform(18, 30)) for k in range(5)]; lo = [f_.v(a + 8, 0, b) for a, b in q_]; hi = [f_.v(a * .9 + 8, rm.uniform(9, 17), b * .9) for a, b in q_]
        [f_.quad(lo[k], lo[(k + 1) % 5], hi[(k + 1) % 5], hi[k], hs(7, 1, 40)) for k in range(5)]; [f_.quad(hi[k], hi[(k + 1) % 5], lo[(k + 1) % 5], lo[k], hs(7, 1, 40)) for k in range(5)]; m_ = f_.v(8, 14, 0); [up_(m_, hi[k], hi[(k + 1) % 5], CHALK[(x + y) % 2]) for k in range(5)]
    return piece(f'torn-{x}_{y}', f_)
# [x, y, shape, what the donor has there (a number of the game's, or null), its rotation, what comes in its place, at which cycle]
CHANGES = []
for x, y in torn:
    here_ = STAND.get((x, y), []); g = next((q for q in here_ if q['shape'] == 22), None); dg = dragged(x, y); n_ = dg[0] if dg else ground_piece(x, y); CHANGES.append([x, y, 22, g['use'] if g else None, dg[1] if dg else g.get('rot', 0) if g and n_ in PLAIN.values() else 0, n_, wave(x, y)])          # only a piece that is the same whichever way it lies may be turned with the grass it replaces
    if g and not dg and CHANGES[-1][4] != g.get('rot', 0):          # (a dragged tile lies the way it was dragged; the grass that comes back there may lie another way than before)
        CHANGES[-1][5] = [CHANGES[-1][5], g.get('rot', 0)]
    for q in here_:
        if q['shape'] != 22: CHANGES.append([x, y, q['shape'], q['use'], q.get('rot', 0), None, wave(x, y)])
for q in CHANGES:
    if isinstance(q[5], list):
        n, r_ = q[5]; q[4] = r_; f = pathlib.Path(n) / 'woken.bin'; m = Model.load(str(f)); c_, s_ = [(1, 0), (0, 1), (-1, 0), (0, -1)][r_ % 4]; V_ = m.V.copy(); X_, Z_ = m.V[:, 0].copy(), m.V[:, 2].copy(); V_[:, 0] = c_ * X_ - s_ * Z_; V_[:, 2] = s_ * X_ + c_ * Z_; m.d['vertices'] = [[int(a) for a in v] for v in V_.tolist()]; m.save(str(f)); q[5] = n
f_ = Fx(); f_.part('x', 'floor'); f_.tri(f_.v(0, 0, 0), f_.v(2, 0, 0), f_.v(0, 0, 2), 0); NOTHING = piece('nothing', f_); EMPTY.save('pieces/nothing/woken.bin')
json.dump(CHANGES, open('changes.json', 'w')); print(len(torn), 'tiles of one ground;', len({q[5] for q in CHANGES if q[5]}), 'pieces for them;', sum(q[5] is None for q in CHANGES), 'things of the donor go')

# ---------------------------------------------------------------- the edge: rolls of the field, one on another, green outside and earth in the coil; between them turf heaved up and blocks of chalk on end
a_, edge = 0., []; TAKEN = {(p['at'][0] + i, p['at'][1] + j) for p in P if p['shape'] in (10, 11) and not p.get('plane') and p['use'] != 'pieces/hill' for a, b in [size(p['use'], p.get('rot', 0)) if isinstance(p['use'], int) else (1, 1)] for i in range(a) for j in range(b)}
ground_ = lambda x, y: float(np.mean([(T.get((math.floor(x) - C + i, math.floor(y) - C + j), {}).get('high') or 0) for i in (0, 1) for j in (0, 1)]))
while a_ < tau - .03:
    w_ = rm.uniform(.80, 1.12); r0 = ring_(a_ + w_ / 10) + rm.uniform(-.12, .12); a = a_ + w_ / r0; a_ = a + w_ / r0; px, py = CEN[0] + math.cos(a) * r0, CEN[1] + math.sin(a) * r0; tx, ty = math.floor(px), math.floor(py)
    free = [(tx + i, ty + j) for i, j in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)) if (tx + i, ty + j) not in TAKEN]
    if not free: continue
    TAKEN.add(free[0]); edge.append((a, r0, w_, *free[0]))
EDGE_AT = {}
for n_, (a, r0, w_, tx, ty) in enumerate(edge):
    f_ = Fx(); n = np.array((math.cos(a), math.sin(a))); q = np.array((-n[1], n[0])); o = np.array(CEN) - (tx + .5, ty + .5); here = ground_(*(np.array(CEN) + n * r0)); base = ground_(tx + .5, ty + .5); south = max(0, min(1, (-math.sin(a) - .25) / .45))          # low where the camera looks in from
    def pt(r, s_, y): e = o + n * r + q * s_; return f_.v(float(e[0] * 128), float(y + here - base), float(e[1] * 128))
    f_.part('clod', 'floor'); kind = 'chalk' if n_ % 4 == 2 else 'roll'
    # under everything: the torn lip of the turf, so that the wall has a foot and no gap
    hh = rm.uniform(34, 60); w2 = w_ * 1.08; S_ = (-1, -.3, .4, 1); foot = [pt(r0 - .55 + rm.uniform(-.12, .08), s_ * w2, -10) for s_ in S_]; crest = [pt(r0 - .30 + rm.uniform(-.05, .05), s_ * w2, hh * (1 - .2 * s_ * s_)) for s_ in S_]; end = [pt(r0 + .75, s_ * w2, -30) for s_ in S_]
    for k in range(3): f_.quad(foot[k + 1], foot[k], crest[k], crest[k + 1], SOIL[(k + n_) % 2]); f_.quad(crest[k + 1], crest[k], end[k], end[k + 1], GRASS[(k + n_) % 4])
    def roll(r, s_, y, R_, half, yaw, open_):
        """a roll of turf lying along the edge: seven sides, grass outside, a coil of earth and green at its ends, a tongue of it not rolled up yet"""
        f_.part('roll', 'floor'); N = 8; c_, d_ = math.cos(yaw), math.sin(yaw); ph = rm.uniform(0, 1); at = lambda u, v, h: pt(r + v * c_ + u * d_, s_ + u * c_ - v * d_, y + h); rr_ = [R_ * rm.uniform(.93, 1.07) for _ in range(N)]
        E = [[at(e * half, math.cos(ph + tau * k / N) * rr_[k] / 128, R_ + math.sin(ph + tau * k / N) * rr_[k]) for k in range(N)] for e in (-1, 1)]
        for k in range(N):
            up = math.sin(ph + tau * (k + .5) / N); front = math.cos(ph + tau * (k + .5) / N) < -.2; col = GRASS[(k + n_) % 4] if up > -.1 else SOIL[1]; f_.quad(E[0][k], E[0][(k + 1) % N], E[1][(k + 1) % N], E[1][k], col); f_.quad(E[1][k], E[1][(k + 1) % N], E[0][(k + 1) % N], E[0][k], col)
        for e, L_ in ((-1, E[0]), (1, E[1])):          # the coil
            I = [at(e * half, math.cos(ph + tau * k / N) * R_ * (.62 - .02 * k) / 128, R_ + math.sin(ph + tau * k / N) * R_ * (.62 - .02 * k)) for k in range(N)]; J = [at(e * half, math.cos(ph + tau * k / N) * R_ * (.34 - .02 * k) / 128, R_ + math.sin(ph + tau * k / N) * R_ * (.34 - .02 * k)) for k in range(N)]; c0 = at(e * half, 0, R_)
            for k in range(N):
                k2 = (k + 1) % N; Q4 = [(L_[k], L_[k2], I[k2], I[k], SOIL[0]), (I[k], I[k2], J[k2], J[k], GRASS[k % 2] if k % 8 != 7 else SOIL[0])]
                for a1, b1, c1, d1, col in Q4: f_.quad(*((a1, b1, c1, d1) if e < 0 else (d1, c1, b1, a1)), col)
                f_.tri(*((J[k], J[k2], c0) if e < 0 else (c0, J[k2], J[k])), SOIL[2])
        if open_: f_.quad(at(-half, -R_ / 128 * .4, 8), at(half, -R_ / 128 * .4, 8), at(half * .94, -R_ / 128 * .4 - open_, 2), at(-half * .9, -R_ / 128 * .4 - open_ * 1.15, 2), SOIL[0]); f_.quad(at(-half * .9, -R_ / 128 * .4 - open_ * 1.15, 2), at(half * .94, -R_ / 128 * .4 - open_, 2), at(half, -R_ / 128 * .4, 8), at(-half, -R_ / 128 * .4, 8), SOIL[0])
    if kind == 'roll':
        R1 = rm.uniform(64, 82); half = w_ * rm.uniform(.84, .93); roll(r0 - .02, 0, 6, R1, half, rm.uniform(-.14, .14), rm.choice((0, .5, .7))); tall = rm.random() > .30 + .5 * south
        if tall: R2 = R1 * rm.uniform(.78, .92); roll(r0 + .14, rm.uniform(-.2, .2), 6 + R1 * 1.86, R2, half * rm.uniform(.74, .92), rm.uniform(-.22, .22), 0)
        if tall and rm.random() > .55 + .4 * south: roll(r0 + .2, rm.uniform(-.2, .2), 6 + R1 * 1.86 + R2 * 1.8, R2 * .82, half * rm.uniform(.62, .78), rm.uniform(-.3, .3), 0)
    else:          # chalk: a block on end and a smaller one leaning on it, broken tops, earth at the foot
        f_.part('slab', 'floor')
        for m0, (sx, wd, ht, dp, ot) in enumerate(((-.30, .62, rm.uniform(250, 350), .34, .10), (.52, .44, rm.uniform(140, 210), .30, -.12))):
            ht *= 1 - .5 * south; wd *= w_; tl = rm.uniform(-.12, .12); O_ = [(-1, -30), (1, -30), (.98, ht * .74), (.32, ht), (-.86, ht * .86)] if rm.random() < .5 else [(-1, -30), (1, -30), (.86, ht * .88), (-.3, ht), (-.98, ht * .70)]
            A1 = [pt(r0 - dp * .5 - .16 * (y > 0) * 0 + ot * y / 128, sx * w_ + s_ * wd + tl * y / 128, y) for s_, y in O_]; B1 = [pt(r0 + dp + ot * y / 128 * .6, sx * w_ + s_ * wd * .88 + tl * y / 128, y * .97) for s_, y in O_]; mid = pt(r0 - dp * .5 - .14, sx * w_ + rm.uniform(-.1, .1), ht * .52)
            for k in range(5): f_.tri(A1[(k + 1) % 5], A1[k], mid, CHALK[(0, 1, 0, 2, 1)[k]] if k else CHALK[1])
            [f_.quad(A1[k], A1[(k + 1) % 5], B1[(k + 1) % 5], B1[k], CHALK[2] if k in (2, 3) else CHALK[1]) for k in range(1, 5)]; [f_.tri(B1[0], B1[k], B1[k + 1], CHALK[1]) for k in (1, 2, 3)]
    EDGE_AT[f'pieces/edge{n_}'] = 210 if math.hypot(tx - 13, ty - 14) < 9.4 else 240
    P.append(dict(use=piece(f'edge{n_}', f_, shape=10, ambient=25, contrast=20, title='Rolled turf' if kind == 'roll' else 'Chalk'), at=[tx, ty], rot=0, shape=10))
print(len(edge), 'pieces of the edge')
dump = lambda D, n: json.dump([[x + C, y + C, t] for (x, y), t in D.items()], open(n, 'w')); dump(T, 'ground.json'); dump(U, 'upper.json')
own_ = lambda q: isinstance(q['use'], str) and ('edge' in q['use']); lies = lambda q: isinstance(q['use'], str) and ('hill' in q['use'] or 'sheep' in q['use'])
ROWS_ = sorted({(EDGE_AT[q['use']], q['use'], 'woken') for q in P if own_(q)}); gone_ = {(q[0], q[1], q[2]) for q in CHANGES if q[3] is not None}
base_ = dict(name='The white hill', room=[27, 27], land='land.py', floor_tiles=9, look_at=[13.5, 13.5], players=[dict(at=[13, 6], angle=1024)])
json.dump(dict(base_, pieces=P, spawn=[dict(use=n) for n in [NOTHING] + sorted({q[5] for q in CHANGES if q[5]})], when={'wake': [[0, 'pieces/hill', 'gone']] + [[0, 'pieces/' + q[0], 'gone'] for q in GO] + [list(q) for q in ROWS_]}), open('ensemble.json', 'w'))
rest = [q for q in P if not lies(q)]
json.dump(dict(base_, pieces=[dict(q, state='woken') if own_(q) else q for q in rest if not (isinstance(q['use'], int) and not q.get('plane') and (*q['at'], q['shape']) in gone_)] + [dict(use=q[5], at=[q[0], q[1]], rot=q[4], shape=22, state='woken') for q in CHANGES if q[5]]), open('awake.json', 'w'))
json.dump(dict(base_, when={'wake': [list(q) for q in ROWS_]}, pieces=rest), open('rising.json', 'w'))
print(len(P), 'pieces;', len(list(pathlib.Path('pieces').iterdir())), 'of ours')
