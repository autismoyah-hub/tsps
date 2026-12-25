"""The Old Crossing's river. python osrs.py run build.py : ground.json, upper.json, ensemble.json, pieces/ (the sleeper, cut into tiles; what is left of him)."""
import json, math, random, shutil, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np
from osrskit import ground
from osrskit.asset import game
from osrskit.model import Model
from world import *
T, U, L = ground.place(AT, 51); nm = game().names('obj'); G = game()
wet = {(x + i, y + j) for (x, y), t in T.items() if t.get('over') == WATER and not t.get('shape') for i in (0, 1) for j in (0, 1)}
edge = {(x + i, y + j) for (x, y), t in T.items() if t.get('over') == WATER for i in (0, 1) for j in (0, 1)}
smooth = lambda a, b, v: (lambda u: u * u * (3 - 2 * u))(max(0., min(1., (v - a) / (b - a))))
W = np.array(sorted(wet | edge), float)
for (x, y), t in T.items():
    h = t.get('high') or 0; X_, Y_ = x + C, y + C
    if (x, y) in wet or (x, y) in edge: t['high'] = 0; continue
    d = float(np.hypot(W[:, 0] - x, W[:, 1] - y).min()); f = math.hypot(X_ - FIGHT[0], Y_ - FIGHT[1]); lane = min(math.hypot(X_ - 13, Y_ - 18), math.hypot(X_ - 13, Y_ - 26))
    k = max(1 - smooth(RAD + .8, RAD + 6, f), 1 - smooth(3.0, 6.0, lane)); base = max(h, H * min(1, d / 1.4) ** .7); up = H if d >= 1.45 or abs(X_ - 13) < 1.5 or lane < 3.6 and Y_ <= 18 or lane < 3.6 and Y_ >= 25 else H * (.42 + .5 * random.Random(X_ * 97 + Y_).random())          # a bank that crumbles, no drawn line
    t['high'] = int(round((up * k + base * (1 - k)) / 8)) * 8
for x in (12, 13, 14): T[x - C, 24 - C]['high'] = H                                                    # the north bank reaches out to his feet: earth, not water
for x in (11, 12, 13, 14): t = T[x - C, 23 - C]; t.pop('over', None); t.pop('shape', None); t.pop('turn', None); t['under'] = 62
for x in (12, 13):
    for y in (18, 19, 24): T[x - C, y - C].update(over=80, shape=0, turn=0)
for x in (12, 13, 14): T[x - C, 19 - C]['high'] = H
own = lambda q: 11 <= q[1] + C <= 14 and 18 <= q[2] + C <= 25 and nm.get(q[0]) in ('brew_pier_rail', 'fishing_contest_post', 'pier_hillskew')
size = lambda i, r: (lambda s: s if r % 2 == 0 else s[::-1])(G.obj(i)['size'])


def near(i, x, y, sh, r, k):
    a, b = size(i, r) if sh in (10, 11) else (1, 1); return min(math.hypot(x + p + .5 + C - FIGHT[0], y + q + .5 + C - FIGHT[1]) for p in range(a) for q in range(b))


STORY = ('tent', 'crate', 'sack', 'basket', 'stool', 'table', 'poorbed', 'pink', 'fishing')          # somebody's camp: another story
rows, gone = [], []
for q in L:
    n = nm.get(q[0]) or ''; keep = not own(q) and not any(w in n for w in STORY)
    if keep and q[3] != 22 and near(*q) < RAD + .4: keep = False                                       # the meadow is cleared, its edge is the donor's
    if keep and q[3] != 22 and 9 < q[1] + C < 17 and 17 < q[2] + C < 28 and nm.get(q[0]) != 'fai_varrock_fence' and 'tree' not in n: keep = False
    (rows if keep else gone).append(q)
print(len(L), 'pieces of the donor,', len(gone), 'taken away'); print(sorted({nm.get(q[0]) or '?' for q in gone if q[3] != 22}))
P = [dict(use=q[0], at=[q[1] + C, q[2] + C], rot=q[4], shape=q[3], **({'plane': 1} if q[5] else {})) for q in rows]
# what the game's own rivers have at a crossing and this one lacked: rushes in two or three stands of unequal size, a stone or two in the water, worn soil where feet come off the bridge
rr = random.Random(12); flat = lambda x, y: T.get((x - C, y - C), {}); river = [(x + C, y + C) for (x, y), t in T.items() if t.get('over') == WATER and not t.get('shape')]; shore = [q for q in river if any(flat(q[0] + a, q[1] + b).get('over') != WATER for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
busy = {tuple(p['at']) for p in P if p['shape'] in (10, 11)} | {(x, y) for x in range(10, 16) for y in range(18, 26)}
for cx, cy, n, r in ((8.5, 19.5, 6, 2.2), (17.5, 23.5, 9, 2.6), (20, 21, 3, 1.4), (3, 11, 5, 2.4), (24, 29, 7, 3.2), (-6, 5, 6, 3)):
    near_ = sorted((q for q in shore if math.hypot(q[0] - cx, q[1] - cy) < r * 1.6 and q not in busy), key=lambda q: math.hypot(q[0] - cx, q[1] - cy) + rr.uniform(0, 1.6))[:n]
    for q in near_: busy.add(q); P.append(dict(use=rr.choice((1162, 1162, 5541, 5542)), at=list(q), rot=rr.randrange(4), shape=10))
for q in ((8, 17), (18, 22), (22, 27)):
    if q in river and q not in busy: P.append(dict(use=5605 if q[0] < 20 else 22348, at=list(q), rot=rr.randrange(4), shape=10)); busy.add(q)
for x, y, i in ((11, 18, 4736), (14, 18, 4737), (12, 25, 3614), (14, 17, 4735), (11, 17, 4736), (15, 25, 14776), (11, 25, 14775), (13, 18, 3614)):
    if not any(p['shape'] == 22 and tuple(p['at']) == (x, y) and not p.get('plane') for p in P): P.append(dict(use=i, at=[x, y], rot=rr.randrange(4), shape=22))
for k in [k for k, t in U.items() if t.get('over') == 60]: U.pop(k)                                      # its planks

# ---------------------------------------------------------------- the sleeper: the boss himself in his sleeping pose, cut into tiles; each tile's piece carries the faces round it unseen, so the light runs across the cuts
Z = np.load(pathlib.Path('../boss/asleep.npz')); V, F, Cc, al, pr = Z['P'].copy(), Z['F'], Z['C'], Z['alpha'], Z['pri']
sx, sy, sz = ((SPAWN[0] + 2.5) * 128, H, (SPAWN[1] + 2.5) * 128); V += (sx, sy, sz)                      # room units, up from the water
mid = V[F].mean(1); show = (al != 255) & (al < 200) & (V[F][:, :, 1].max(1) > -4)
gh = lambda x, y: T.get((math.floor(x) - C, math.floor(y) - C), {}).get('high', 0)
hidden = np.array([min(gh(p[0] / 128, p[2] / 128), gh(p[0] / 128 + 1, p[2] / 128), gh(p[0] / 128, p[2] / 128 + 1), gh(p[0] / 128 + 1, p[2] / 128 + 1)) > p[1] + 40 for p in mid]); show &= ~hidden & (Z['part'] != 'head')
EMPTY = Model.new([(0, 0, 0), (2, 0, 0), (0, 0, 2)], [[0, 1, 2]], [0], [0, 0, 0], alpha=[255]); shutil.rmtree('pieces', ignore_errors=True); of = {}
for i in np.flatnonzero(show): x, y = int(mid[i][0] // 128), int(mid[i][2] // 128); of.setdefault((min(max(x, 11), 14), min(max(y, 19), 24)), []).append(int(i))
touch = {}; [touch.setdefault(int(v), set()).add(i) for i, f in enumerate(F) for v in f]; tot = 0
high = lambda x, y: H if (x, y) else 0
for (x, y), I in sorted(of.items()):
    ring = sorted({j for i in I for v in F[i] for j in touch[int(v)]} - set(I)); A = I + ring; vs = sorted({int(v) for i in A for v in F[i]}); to = {v: k for k, v in enumerate(vs)}
    c = np.array(((x + .5) * 128, H, (y + .5) * 128)); Q = np.round(V[vs] - c); Vg = [(int(a), int(-b), int(z)) for a, b, z in Q]
    m = Model.new(Vg, [[to[int(v)] for v in F[i]] for i in A], [int(Cc[i]) for i in A], [0] * len(vs), alpha=[0] * len(I) + [255] * len(ring), priorities=[int(pr[i]) for i in A]); f = pathlib.Path('pieces') / f'sleeper-{x}_{y}'; f.mkdir(parents=True); m.save(str(f / 'model.bin'))
    EMPTY.save(str(f / 'gone.bin')); json.dump(dict(kind='object', name='Old bridge', size=[1, 1], shape=22, ambient=25, contrast=25, models=['model.bin'], peers=[], solid=False, states={'gone': {'models': ['gone.bin'], 'solid': True}}), open(f / 'asset.json', 'w')); tot += len(I); P.append(dict(use=f.as_posix(), at=[x, y], rot=0, shape=22, plane=1))
# ---------------------------------------------------------------- what he leaves when he gets up: the bank torn open where his hands and knees came over it, the river standing in the holes, a few of his stones. Unseen until then
from osrskit.effects import Fx
from osrskit.rig import Rig
from osrskit.colour import hsl as hs
# He makes his own arena: from where he comes over the bank the meadow breaks open outward from him, wave by wave, until the whole ground of the fight is bare mud, and round its edge the turf
# stands up in clods, a few slabs of his road among them; the river is the fourth side, and where the path went there is a gap. Asleep nothing of it is there (what real open-air boss places have and the meadow had not:
# one bare ground, an edge of one repeated thing)
rm = random.Random(44); MUDS = [[hs(7, 3, a), hs(7, 3, a), hs(7, 3, b)] for a, b in ((29, 28), (30, 29), (31, 30), (32, 31), (33, 32))]
WATER_ = [hs(37, 2, 36), hs(37, 2, 30)]; STONE_ = [hs(8, 1, 48), hs(8, 1, 40), hs(8, 1, 53)]; TURF_ = [hs(14, 5, 23), hs(13, 5, 25), hs(15, 4, 22), hs(12, 5, 23)]; SOIL = [hs(6, 4, 24), hs(6, 4, 20), hs(6, 4, 17)]
flat_ = lambda x, y: all((T.get((x + i - C, y + j - C), {}).get('high') or 0) == H for i in (0, 1) for j in (0, 1)) and T[x - C, y - C].get('over') != WATER
far_ = lambda x, y: math.hypot(x + .5 - FIGHT[0], y + .5 - FIGHT[1])
rim_ = lambda a: RAD + .35 + .75 * (1 + math.sin(3 * a + .8)) * .5 + .5 * (1 + math.sin(7 * a + 2.1)) * .5          # no circle drawn with a compass; never nearer than the fight needs
CEN = (14.0, 13.0); ring_ = lambda a: 12.8 - 1.6 * math.cos(a) + .8 * math.sin(a) - .4 * math.cos(2 * a) + .35 * math.sin(5 * a + 1)          # the wall: over the river to its far banks, so that it closes behind him; near on the side of the path
in_ring = lambda x, y: math.hypot(x + .5 - CEN[0], y + .5 - CEN[1]) < ring_(math.atan2(y + .5 - CEN[1], x + .5 - CEN[0])) + .1
way_ = lambda x, y: math.atan2(y + .5 - FIGHT[1], x + .5 - FIGHT[0])
shape_ = lambda x, y: math.hypot((x - 13.0) / 3.6, (y - 16.6) / 2.9) + .22 * math.sin(x * 2.3 + y * 1.1) + .16 * math.sin(y * 3.1 - x) < 1
torn = [(x, y) for x in range(-4, 31) for y in range(-3, 31) if (x - C, y - C) in T and in_ring(x, y)]; inn = set(torn); cor = {}          # one ground from wall to wall: meadow, path, bank and the bed of the river, which runs dry behind the slabs that stand in it
tops = lambda x, y: [(T.get((x + i - C, y + j - C), {}).get('high') or 0) for i, j in ((0, 0), (1, 0), (1, 1), (0, 1))]
STAND = {}          # what the donor has on those tiles, by tile and shape: the game's own grass, bushes, rushes, a piece of fence. It gives way, and comes back when he sleeps
for q in P:
    if isinstance(q['use'], int) and not q.get('plane') and tuple(q['at']) in inn: STAND.setdefault(tuple(q['at']), []).append(q)
def corner(i, j):
    if (i, j) not in cor:          # an outer corner is rounded off toward its tile, an inner one filled: no tile's edge is left to be seen
        a_ = [(i - a, j - b) for a in (0, 1) for b in (0, 1) if (i - a, j - b) in inn]; mx = sum(a + .5 - i for a, b in a_) / max(1, len(a_)); mz = sum(b + .5 - j for a, b in a_) / max(1, len(a_)); k_ = {1: rm.uniform(56, 92), 2: rm.uniform(-10, 44), 3: rm.uniform(-60, -20)}.get(len(a_), 0)
        cor[i, j] = (i * 128 + mx * k_ + rm.uniform(-13, 13) * (k_ != 0), j * 128 + mz * k_ + rm.uniform(-13, 13) * (k_ != 0))
    return cor[i, j]
noise = lambda x, y: math.sin(x * .55 + 1.3) + math.sin(y * .6 + x * .25) + .7 * math.sin((x - y) * .9)
UPW = lambda f_: lambda a, b, c, col: f_.tri(a, b, c, col) if (f_.P[b][2] - f_.P[a][2]) * (f_.P[c][0] - f_.P[a][0]) - (f_.P[b][0] - f_.P[a][0]) * (f_.P[c][2] - f_.P[a][2]) > 0 else f_.tri(a, c, b, col)
def piece(name, f_, shape=22, ambient=25, contrast=20, title='Torn ground', size=1):
    g_ = Rig('torn'); g_.joint('floor', None, (0, 0, 0)); g_.clip('still', 4, {0: {}}, hold=[4]); f = pathlib.Path('pieces') / name; f.mkdir(parents=True)
    f_.finish(quiet=True).save(str(f / 'woken.bin')); EMPTY.save(str(f / 'model.bin')); json.dump(dict(kind='object', name=title, size=[size, size], shape=shape, ambient=ambient, contrast=contrast, models=['model.bin'], peers=[], solid=False, states={'woken': {'models': ['woken.bin']}}), open(f / 'asset.json', 'w')); return f.as_posix()
HOLES, STONES = {(11, 16), (14, 15), (15, 17)}, {(10, 15), (12, 17), (13, 14), (16, 16), (19, 12), (9, 9), (20, 6), (13, 4), (6, 16), (3, 12), (17, 21)}
STONES = {q for q in STONES if not any(p['shape'] == 22 for p in STAND.get(q, []))}
BEDS = [[hs(7, 3, a), hs(7, 3, a), hs(7, 3, b)] for a, b in ((23, 22), (24, 23), (25, 24))]; full = lambda x, y: all((x + a, y + b) in inn for a in (-1, 0, 1) for b in (-1, 0, 1)) and (x, y) not in HOLES and (x, y) not in STONES; pools = [q for q in torn if full(*q) and max(tops(*q)) == 0]; rm.shuffle(pools); POOL = set(pools[:9])
wave = lambda x, y: 120 + 30 * min(4, max(0, int((math.hypot(x + .5 - 13.5, y + .5 - 17.5) - 1.6) / 3.1))); step_ = lambda x, y: (wave(x, y) - 120) // 30          # server ticks: outward from where he stands
SQ = [(-64, -64), (0, -64), (64, -64), (64, 0), (64, 64), (0, 64), (-64, 64), (-64, 0)]
def plain(name, pal, v_):
    f_ = Fx(); f_.part('mud', 'floor'); up_ = UPW(f_); m_ = f_.v(rm.uniform(-26, 26), 2, rm.uniform(-26, 26)); o_ = [f_.v(a, 2, b) for a, b in SQ]; [up_(m_, o_[k], o_[(k + 1) % 8], pal[(k // 3 + v_) % 3]) for k in range(8)]; return piece(name, f_)
PLAIN = {}
def ground_piece(x, y):
    t4 = tops(x, y); lv = float(np.mean(t4)); v_ = max(0, min(2, int(1.5 + noise(x, y) * .75))); k_ = step_(x, y)
    if full(x, y) and (x, y) not in POOL and len(set(t4)) == 1:          # flat, with mud all round it: shared by many tiles
        n = f'mud-{k_}{v_}' if lv == H else f'bed-{k_}{v_}' if lv == 0 else f'mud-{k_}{v_}'
        if n not in PLAIN: PLAIN[n] = plain(n, BEDS[v_] if n[0] == 'b' else MUDS[max(0, min(4, k_ + (v_ - 1) * (k_ % 2)))], v_)
        return PLAIN[n]
    f_ = Fx(); f_.part('mud', 'floor'); cx, cz = x * 128 + 64, y * 128 + 64; c4 = [corner(x + a, y + b) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))]; up_ = UPW(f_); MUD = MUDS[k_] if lv > 120 else MUDS[0] if lv > 50 else BEDS[v_]
    def lie(a, b): u, w = max(0, min(1, (a - x * 128) / 128)), max(0, min(1, (b - y * 128) / 128)); return t4[0] * (1 - u) * (1 - w) + t4[1] * u * (1 - w) + t4[2] * u * w + t4[3] * (1 - u) * w - lv + 3
    pts = []
    for k in range(4):
        (a, b), (e, g_) = c4[k], c4[(k + 1) % 4]; nb = [(x, y - 1), (x + 1, y), (x, y + 1), (x - 1, y)][k]; sh_ = 0 if nb in inn else rm.uniform(-26, 22); pts += [(a, b), ((a + e) / 2 + (cx - (a + e) / 2) / 64 * sh_, (b + g_) / 2 + (cz - (b + g_) / 2) / 64 * sh_)]
    m_ = f_.v(0, max(0, (t4[0] + t4[2]) / 2 - lv, (t4[1] + t4[3]) / 2 - lv) + 3, 0); o_ = [f_.v(a - cx, lie(a, b), b - cz) for a, b in pts]; [up_(m_, o_[k], o_[(k + 1) % 8], MUD[(k // 3 + x + y) % 3]) for k in range(8)]
    if (x, y) in HOLES or (x, y) in POOL:          # the river in the holes his hands and a knee made, and what is left of it in its bed
        f_.part('water', 'floor'); ox, oz = rm.uniform(-20, 20), rm.uniform(-20, 20); w_ = [f_.v(ox + math.sin(a) * r_ * 1.25, 6, oz + math.cos(a) * r_ * .8) for a, r_ in [(math.tau * k / 7, rm.uniform(40, 66)) for k in range(7)]]; m_ = f_.v(ox, 6, oz); [up_(m_, w_[k], w_[(k + 1) % 7], WATER_[k % 3 == 0]) for k in range(7)]
    if (x, y) in STONES:
        f_.part('stone', 'floor'); a0 = rm.uniform(0, 6); q_ = [(30 * ((x * 7) % 3 - 1) + math.sin(a0 + math.tau * k / 5) * rm.uniform(24, 40), math.cos(a0 + math.tau * k / 5) * rm.uniform(18, 30)) for k in range(5)]; b_ = [f_.v(a + 8, 0, b) for a, b in q_]; t_ = [f_.v(a * .9 + 8, rm.uniform(9, 17), b * .9) for a, b in q_]; col = rm.choice(STONE_)
        [f_.quad(b_[k], b_[(k + 1) % 5], t_[(k + 1) % 5], t_[k], hs(7, 1, 28)) for k in range(5)]; [f_.quad(t_[k], t_[(k + 1) % 5], b_[(k + 1) % 5], b_[k], hs(7, 1, 28)) for k in range(5)]; m_ = f_.v(8, 14, 0); [up_(m_, t_[k], t_[(k + 1) % 5], col) for k in range(5)]
    return piece(f'torn-{x}_{y}', f_)
# [x, y, shape, what the donor has there (a number of the game's, or null), its rotation, what comes in its place, at which cycle]: read by export/make_fight.py and film.py. The room asleep holds none of it
CHANGES = []
for x, y in torn:
    here_ = STAND.get((x, y), []); g = next((q for q in here_ if q['shape'] == 22), None); CHANGES.append([x, y, 22, g['use'] if g else None, g.get('rot', 0) if g and full(x, y) and len(set(tops(x, y))) == 1 else 0, ground_piece(x, y), wave(x, y)])
    if g and CHANGES[-1][4] != g.get('rot', 0): CHANGES[-1][5] = [CHANGES[-1][5], g.get('rot', 0)]          # a piece cut for this tile must not be turned with the grass: it is made turned back
    for q in here_:
        if q['shape'] != 22: CHANGES.append([x, y, q['shape'], q['use'], q.get('rot', 0), None, wave(x, y)])
for q in CHANGES:
    if isinstance(q[5], list):
        n, r_ = q[5]; q[4] = r_; f = pathlib.Path(n) / 'woken.bin'; m = Model.load(str(f)); c_, s_ = [(1, 0), (0, 1), (-1, 0), (0, -1)][r_ % 4]; V_ = m.V.copy(); X_, Z_ = m.V[:, 0].copy(), m.V[:, 2].copy(); V_[:, 0] = c_ * X_ - s_ * Z_; V_[:, 2] = s_ * X_ + c_ * Z_; m.d['vertices'] = [[int(a) for a in v] for v in V_.tolist()]; m.save(str(f)); q[5] = n
f_ = Fx(); f_.part('x', 'floor'); f_.tri(f_.v(0, 0, 0), f_.v(2, 0, 0), f_.v(0, 0, 2), 0); NOTHING = piece('nothing', f_); EMPTY.save('pieces/nothing/woken.bin')
json.dump(CHANGES, open('changes.json', 'w')); print(len(torn), 'tiles of one ground;', len({q[5] for q in CHANGES if q[5]}), 'pieces for them;', sum(q[5] is None for q in CHANGES), 'things of the donor go')
# ---------------------------------------------------------------- the edge: turf heaved up in clods, broken earth toward the fight, grass on their backs; some of his slabs stand among them
a_, clods = 0., []; TAKEN = {tuple(p['at']) for p in P if p['shape'] != 22 and not p.get('plane')}
TREES = [(p['at'][0] + size(p['use'], p.get('rot', 0))[0] / 2, p['at'][1] + size(p['use'], p.get('rot', 0))[1] / 2) for p in P if p['shape'] == 10 and isinstance(p['use'], int) and 'tree' in (nm.get(p['use']) or '')]
ground_ = lambda x, y: float(np.mean([(T.get((math.floor(x) - C + i, math.floor(y) - C + j), {}).get('high') or 0) for i in (0, 1) for j in (0, 1)]))
while a_ < math.tau:
    w_ = rm.uniform(.62, .84); r0 = ring_(a_ + w_ / 13) + rm.uniform(-.25, .25); a = a_ + w_ / r0; a_ = a + w_ / r0 + rm.uniform(-.004, .012); px, py = CEN[0] + math.cos(a) * r0, CEN[1] + math.sin(a) * r0; tx, ty = math.floor(px), math.floor(py)
    if any(math.hypot(px - u, py - v) < .7 for u, v in TREES) or math.hypot(px - 25.2, py - 14.6) < 1.3 or abs(px - 13) < 1.2 and py > 20: continue          # a tree stands there already; the two gaps where the road went
    free = [(tx + i, ty + j) for i, j in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)) if (tx + i, ty + j) not in TAKEN]          # its own tile: two things on one tile hide each other when one changes
    if not free: continue
    TAKEN.add(free[0]); clods.append((a, r0, w_, *free[0]))
EDGE_AT = {}
for n_, (a, r0, w_, tx, ty) in enumerate(clods):          # a slab of the old road, torn up on end, and the turf heaved up at its foot; in the river the slab alone
    f_ = Fx(); n = np.array((math.cos(a), math.sin(a))); q = np.array((-n[1], n[0])); o = np.array(CEN) - (tx + .5, ty + .5); here = ground_(*(np.array(CEN) + n * r0)); base = ground_(tx + .5, ty + .5); wet_ = here < 60
    def pt(r, s, y): e = o + n * r + q * s; return f_.v(float(e[0] * 128), float(y + here - base), float(e[1] * 128))
    if not wet_:
        f_.part('clod', 'floor'); hh = rm.uniform(56, 120); d_ = rm.uniform(.9, 1.35); w2 = w_ * rm.uniform(1.05, 1.3); S_ = (-1, -.35, .4, 1); foot = [pt(r0 - .42 + rm.uniform(-.14, .06), s * w2, -12) for s in S_]; mid_ = [pt(r0 - .3 + rm.uniform(-.05, .06), s * w2 * .97, hh * .5 * (1 - .22 * abs(s)) + rm.uniform(-6, 6)) for s in S_]; crest = [pt(r0 - .18 + rm.uniform(-.05, .05), s * w2 * .94, hh * (1 - .34 * s * s) + rm.uniform(-9, 9)) for s in S_]
        back = [pt(r0 - .1 + d_ * .55, s * w2, hh * .52 * (1 - .3 * abs(s))) for s in S_]; end = [pt(r0 + d_, s * w2 * 1.05, -40) for s in S_]; tf, tf2 = TURF_[(n_ * 5) % 4], TURF_[(n_ * 5 + 1) % 4]
        for k in range(3): f_.quad(foot[k + 1], foot[k], mid_[k], mid_[k + 1], SOIL[1 + (k + n_) % 2]); f_.quad(mid_[k + 1], mid_[k], crest[k], crest[k + 1], SOIL[(k + n_) % 2]); f_.quad(crest[k + 1], crest[k], back[k], back[k + 1], tf if k != 1 else tf2); f_.quad(back[k + 1], back[k], end[k], end[k + 1], tf2 if k != 1 else tf)
        for A_, sgn in ((0, 1), (3, -1)): L_ = [foot[A_], mid_[A_], crest[A_], back[A_], end[A_]]; [f_.tri(L_[0], *((L_[k], L_[k + 1]) if sgn < 0 else (L_[k + 1], L_[k])), SOIL[2]) for k in (1, 2, 3)]
    f_.part('slab', 'floor'); sh = (rm.choice((250, 300, 350, 430)) * rm.uniform(.92, 1.08)) * (1 - .45 * max(0, min(1, (-math.sin(a) - .25) / .4))) + (150 if wet_ else 0);          # low on the side the camera looks in from
    sw, st_ = w_ * rm.uniform(.86, .98), rm.uniform(.2, .28); tl = rm.uniform(-.16, .16); yw = rm.uniform(-.3, .3); ot = rm.uniform(-.06, .22); rag = [rm.uniform(-.06, .06) for _ in range(5)]
    lay_ = lambda t, s, y: pt(r0 + s * math.sin(yw) + t * math.cos(yw) + ot * y / 128, s * math.cos(yw) - t * math.sin(yw) + tl * y / 128, y); O_ = [(-sw, -40), (sw, -40), (sw * (.98 + rag[0]), sh * (.7 + 2 * rag[1])), (sw * (.3 + 3 * rag[2]), sh * (.95 + rag[2])), (-sw * (1 + rag[3]), sh)]          # a slab with a corner broken off, no gravestone
    if rm.random() < .5: O_ = [(-u, v) for u, v in (O_[1], O_[0], O_[4], O_[3], O_[2])]
    A1 = [lay_(0, *u) for u in O_]; B1 = [lay_(st_, *u) for u in O_]; col = STONE_[(n_ * 2) % 3]; [f_.tri(A1[0], A1[k + 1], A1[k], col) for k in (1, 2, 3)]; [f_.tri(B1[0], B1[k], B1[k + 1], STONE_[1]) for k in (1, 2, 3)]; [f_.quad(A1[k], A1[(k + 1) % 5], B1[(k + 1) % 5], B1[k], hs(8, 1, 34)) for k in range(5)]
    EDGE_AT[f'pieces/torn-edge{n_}'] = 210 if math.hypot(tx - 13, ty - 17) < 10.5 else 240;          # with his roar, the near ones a tick before the rest
    P.append(dict(use=piece(f'torn-edge{n_}', f_, shape=10, ambient=25, contrast=20, title='Torn road'), at=[tx, ty], rot=0, shape=10))
print(len(clods), 'slabs round the edge')
print(len(of), 'tiles of him,', tot, 'faces')
DECK = {(x, y) for x in (11, 12, 13, 14) for y in range(19, 25)}
for x in range(11, 16):
    for y in range(19, 26): U[x - C, y - C] = dict(high=max(0, H - (T.get((x - C, y - C), {}).get('high') or 0)), **({'flags': 2} if (x, y) in DECK else {}))          # counted from the ground below it
dump = lambda D, n: json.dump([[x + C, y + C, t] for (x, y), t in D.items()], open(n, 'w'))
dump(T, 'ground.json'); dump(U, 'upper.json')
own_ = lambda q: isinstance(q['use'], str) and 'torn' in q['use']; ROWS_ = sorted({(EDGE_AT[q['use']], q['use'], 'woken') for q in P if own_(q)}); gone_ = {(q[0], q[1], q[2]) for q in CHANGES if q[3] is not None}
json.dump(dict(name='The Old Crossing', room=[27, 27], land='land.py', floor_tiles=9, look_at=[13.5, 17.5], pieces=P, spawn=[dict(use=n) for n in [NOTHING] + sorted({q[5] for q in CHANGES if q[5]})], when={'wake': [[0, 'pieces/sleeper*', 'gone']] + [list(q) for q in ROWS_]}, players=[dict(at=[13, 9], angle=1024)]), open('ensemble.json', 'w'))
d = json.load(open('ensemble.json')); d.pop('when'); d.pop('spawn'); rest = [q for q in d['pieces'] if 'sleeper' not in str(q['use'])]
json.dump(dict(d, pieces=[dict(q, state='woken') if own_(q) else q for q in rest if not (isinstance(q['use'], int) and not q.get('plane') and (*q['at'], q['shape']) in gone_)] + [dict(use=q[5], at=[q[0], q[1]], rot=q[4], shape=22, state='woken') for q in CHANGES if q[5]]), open('awake.json', 'w'))
json.dump(dict(d, when={'wake': [list(q) for q in ROWS_]}, pieces=rest), open('rising.json', 'w'))          # the same place when he has got up; film.py puts in what gives way
print(len(P), 'pieces;', len(list(pathlib.Path('pieces').iterdir())), 'of ours')
