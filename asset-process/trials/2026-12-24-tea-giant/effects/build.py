"""All of them, steeped and with milk. osrs.py run effects/build.py -> effects/NAME and effects/NAME-milk."""
import sys, os, pathlib; HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
from lib import *
PEER = dict(warning=[2335, 1447, 3416], impact=[3255, 1600, 1556], projectile=[3254, 2489, 1580], leaves=[2335, 1447, 3416], leaves2=[2335, 1447, 3416], scald=[3255, 1600, 1556], milk=[3255, 1600, 1556])
OUTLINE = [(x, y) for y in range(-9, -1) for x in range(-10, 11) if abs(x) <= -y + 1]          # the tiles before him that are drenched: from his middle, as he faces south


def fling(C):
    f, g = new('projectile', ('ball', (0, 0, 0)), ('tail', (0, 0, 0))); rnd = random.Random(2)
    f.part('ball', 'ball'); blob(f, (0, 0, 0), 62, [C['mid'], C['lit'], C['thin']], rnd, n=8)
    for k in range(3): blob(f, ((-34, 30, 4)[k], (24, -18, 40)[k], (30, 44, 62)[k]), (17, 14, 19)[k], [C['mid'], C['lit'], C['thin']], rnd, n=5)
    curl(f, (6, 30, -22), 44, 9, 20, (C['leaf'], C['leaf2'])); curl(f, (-24, -8, 34), 38, 8, 110, (C['leaf'], C['leaf2']))
    f.part('tail', 'tail').glow('steam', 176)
    for k in range(3): blob(f, ((8, -14, 6)[k], 18 + 10 * k, 84 + 44 * k), (26, 20, 13)[k], [C['steam']], rnd, n=5)
    finish(f, g, 'projectile', lambda t: {'ball': (t * 12, 0, t * 6), 'tail.scale': (1, 1 + .15 * sin(t * .4), 1)}, 30, 2, loop=True)
    f, g = new('impact', ('crown', (0, 60, 0)), *[(f'd{k}', (0, 70, 0)) for k in range(9)], ('steam', (0, 90, 0))); rnd = random.Random(5)
    f.part('crown', 'crown').glow('tea'); spout(f, (0, 50, -8), 62, 130, [C['mid'], C['lit'], C['thin']], rnd, n=9)
    for k in range(9): f.part(f'd{k}', f'd{k}').glow('tea'); blob(f, (0, 80, 0), rnd.uniform(9, 17), [C['mid'], C['lit'], C['thin']], rnd, n=5) if k % 3 else curl(f, (0, 80, 0), 42, 9, 40 * k, (C['leaf'], C['leaf2']))
    f.part('steam', 'steam').glow('steam', 176)
    for k in range(5): blob(f, (38 * sin(tau * k / 5), 110 + 12 * (k % 2), 38 * cos(tau * k / 5)), rnd.uniform(24, 34), [C['steam']], rnd, n=5)
    def pose(t):
        p = {'crown.scale': (curve((0, .3), (5, 1), (30, 1.4))(t), curve((0, .2), (6, 1.1), (14, .8), (30, .15))(t), curve((0, .3), (5, 1), (30, 1.4))(t))}
        for k in range(9): a = tau * k / 9; p[f'd{k}.move'] = (sin(a) * 5.4 * t, max(-66, 7.5 * t - .42 * t * t), cos(a) * 5.4 * t); p[f'd{k}'] = (t * 14, 0, t * 9)
        s = curve((0, .4), (12, 1), (42, 1.5))(t); p['steam.scale'] = (s, s, s); p['steam.move'] = (0, 1.8 * t, 0); p['steam.fade'] = curve((14, 0), (41, 1))(t); p['tea.fade'] = curve((24, 0), (38, 1))(t); return p
    finish(f, g, 'impact', pose, 42)


def dregs(C):
    """one tile: leaves come down through the air as they do in a cup, and lie in a wet stain; then the tile boils over"""
    for name, seed in (('leaves', 1), ('leaves2', 4)):
        rnd = random.Random(seed); N = 6; f, g = new(name, ('stain', (0, 0, 0)), *[(f'l{k}', (0, 8, 0)) for k in range(N)]); f.part('stain', 'stain').glow('stain'); pool(f, 0, 0, 74, [C['mid'], C['dark']], rnd, n=11)
        spots = [(rnd.uniform(-34, 34), rnd.uniform(-34, 34), rnd.uniform(0, 360)) for _ in range(N)]
        for k, (x, z, d) in enumerate(spots): f.part(f'l{k}', f'l{k}'); curl(f, (x, 7, z), rnd.uniform(58, 78), rnd.uniform(11, 15), d, (C['leaf'], C['leaf2']), lift=13)
        def pose(t, N=N):
            p = {'stain.scale': (curve((0, .55), (24, 1), (180, 1.06))(t),) * 3, 'stain.fade': curve((0, .2), (9, 0), (150, 0))(t)}; p['stain.scale'] = (p['stain.scale'][0], 1, p['stain.scale'][0])
            for k in range(N):
                e = 26 + 5 * k; u = max(0, 1 - t / e); p[f'l{k}.move'] = (46 * sin(t * .16 + k * 2) * u, 250 * u ** 1.3, 46 * cos(t * .16 + k * 2) * u); p[f'l{k}'] = (30 * sin(t * .3 + k) * u, 240 * u, 40 * cos(t * .23 + k) * u)
                if t > 120: p[f'l{k}.move'] = (rnd.uniform(-2, 2), abs(sin(t * .6 + k)) * 7 * (t - 120) / 30, 0)          # they begin to tremble
            return p
        finish(f, g, name, pose, 180, 3)
    f, g = new('scald', ('jet', (0, 0, 0)), ('pool', (0, 0, 0)), *[(f'd{k}', (0, 40, 0)) for k in range(4)], ('steam', (0, 60, 0))); rnd = random.Random(7)
    f.part('pool', 'pool').glow('tea'); pool(f, 0, 0, 76, [C['lit'], C['mid']], rnd, n=11, y=6); f.part('jet', 'jet').glow('tea'); spout(f, (0, 0, 0), 60, 235, [C['mid'], C['lit'], C['thin']], rnd, n=7)
    for k in range(4): f.part(f'd{k}', f'd{k}').glow('tea'); curl(f, (0, 40, 0), 50, 11, 90 * k, (C['leaf'], C['leaf2']))
    f.part('steam', 'steam').glow('steam', 176)
    for k in range(3): blob(f, (30 * sin(tau * k / 3), 90 + 40 * k, 30 * cos(tau * k / 3)), 36 - 5 * k, [C['steam']], rnd, n=5)
    def pose(t):
        s = curve((0, .5), (6, 1.05), (30, 1.2))(t); p = {'jet.scale': (s, curve((0, .06), (6, 1.15), (14, 1), (34, .08))(t), s), 'pool.scale': (curve((0, 1), (8, 1.08), (48, 1))(t), 1, curve((0, 1), (8, 1.08), (48, 1))(t))}
        for k in range(4): a = tau * k / 4 + .6; p[f'd{k}.move'] = (sin(a) * 2.6 * t, max(-34, 11 * t - .42 * t * t), cos(a) * 2.6 * t); p[f'd{k}'] = (t * 16, 0, t * 8)
        q = curve((0, .3), (10, 1), (48, 1.7))(t); p['steam.scale'] = (q, q, q); p['steam.move'] = (0, 3.0 * t, 0); p['steam.fade'] = curve((16, 0), (46, 1))(t); p['tea.fade'] = curve((30, 0), (46, 1))(t); return p
    finish(f, g, 'scald', pose, 48)


def drink(C):
    """the great one. The warning lies on every tile before him that will be drenched; then the mouthful goes over them, outward"""
    IN = set(OUTLINE); rnd = random.Random(11); cor = {}
    def corner(i, j):
        if (i, j) not in cor:
            out = sum((i - a, j - b) not in IN for a in (0, 1) for b in (0, 1)); q = rnd.uniform(4, 20) if out else 0; mx, mz = (0, -5.5); x, z = (i - .5) * 128, (j - .5) * 128; d = math.hypot(x - mx * 128, z - mz * 128) or 1; cor[i, j] = (x - q * (x - mx * 128) / d + (0 if out else rnd.uniform(-8, 8)), z - q * (z - mz * 128) / d + (0 if out else rnd.uniform(-8, 8)))
        return cor[i, j]
    rows = sorted({y for _, y in OUTLINE}, reverse=True)
    f, g = new('warning', *[(f'r{-y}', (0, 0, 0)) for y in rows], *[(f's{k}', (0, 0, 0)) for k in range(7)])
    for x, y in OUTLINE:
        f.part(f'r{-y}', f'r{-y}').glow(f'g{-y}', 40); a = [f.v(corner(x + i, y + j)[0], 5, corner(x + i, y + j)[1]) for i, j in ((0, 0), (1, 0), (1, 1), (0, 1))]; edge = any((x + i, y + j) not in IN for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))); c = C['dark'] if edge else C['mid']; up(f, a[0], a[1], a[2], c); up(f, a[0], a[2], a[3], c)
        if edge:          # a bright wet rim
            for (i, j), (p0, p1) in {(1, 0): ((1, 0), (1, 1)), (-1, 0): ((0, 1), (0, 0)), (0, 1): ((1, 1), (0, 1)), (0, -1): ((0, 0), (1, 0))}.items():
                if (x + i, y + j) in IN: continue
                A, B = corner(x + p0[0], y + p0[1]), corner(x + p1[0], y + p1[1]); w = 13; q = [f.v(A[0], 8, A[1]), f.v(B[0], 8, B[1]), f.v(B[0] - i * w, 8, B[1] - j * w), f.v(A[0] - i * w, 8, A[1] - j * w)]; up(f, q[0], q[1], q[2], C['thin']); up(f, q[0], q[2], q[3], C['thin'])
    for k in range(7):          # leaves drift outward in it: which way it will go
        f.part(f's{k}', f's{k}'); a = (k - 3) * .2; curl(f, (0, 9, -190), 92, 18, 90 + math.degrees(a), (C['leaf'], C['leaf2']), lift=14)
    def pose(t):
        p = {}
        for i, y in enumerate(rows): p[f'g{-y}.fade'] = curve((0, 1), (4 + 4 * i, 1), (14 + 4 * i, 0), (240, 0))(t)
        for k in range(7): a = (k - 3) * .2; u = ((t * 1.0 + k * 31) % 120) / 120; d = 90 + 760 * u; p[f's{k}'] = (0, 0, 0); p[f's{k}.move'] = (d * sin(a) * 1.2, 0, -d * cos(a)); s = min(1, u * 6, (1 - u) * 6) if t > 20 else .02; p[f's{k}.scale'] = (max(.02, s),) * 3
        return p
    finish(f, g, 'warning', pose, 240, 4)
    NJ = 18; f, g = new('impact', *[(f'j{k}', (0, 0, 0)) for k in range(NJ)], *[(f'w{-y}', (0, 0, y * 128)) for y in rows], *[(f'm{k}', (0, 0, 0)) for k in range(4)], ('mist', (0, 505, -120))); rnd = random.Random(3)
    shots = []
    for k in range(NJ):          # a mouthful in the air: handfuls of drops, each drawn out along its flight; they leave his mouth as he sweeps his head across
        f.part(f'j{k}', f'j{k}').glow(f'j{k % 3}'); a0 = (-1 + 2 * ((k * 7) % NJ) / (NJ - 1)) * .86; shots.append((a0, rnd.uniform(18, 34), rnd.uniform(-1, 3.5), .55 * ((k * 7) % NJ) + rnd.uniform(0, 3)))
        for q in range(5):
            r = rnd.uniform(13, 30); x, y_, z = (q - 2) * 46 + rnd.uniform(-20, 20), 505 + rnd.uniform(-46, 46), -120 + rnd.uniform(-90, 60) + k * .01; a = a0 + (q - 2) * .07; d = (sin(a), -.25, -cos(a)); L = r * rnd.uniform(1.8, 3.4); s = (cos(a), 0, sin(a))
            A, B = f.v(x + d[0] * L * .7, y_ + d[1] * L * .7, z + d[2] * L * .7), f.v(x - d[0] * L, y_ - d[1] * L, z - d[2] * L); R = [f.v(x + s[0] * r, y_, z + s[2] * r), f.v(x, y_ + r * .9, z), f.v(x - s[0] * r, y_, z - s[2] * r), f.v(x, y_ - r * .9, z)]
            for e in range(4): l = (e + 1) % 4; c = (C['thin'], C['thin'], C['mid'], C['lit'])[e]; f.tri(R[e], R[l], A, c); f.tri(R[l], R[e], B, c)
    f.part('mist', 'mist').glow('steam', 176)
    for k in range(6): blob(f, (90 * (k - 2.5) + rnd.uniform(-20, 20), 470 + rnd.uniform(-40, 40), -260 - 60 * (2.5 - abs(k - 2.5))), rnd.uniform(48, 70), [C['steam']], rnd, n=6)
    for y in rows:          # where it lands: a sheet of tea that runs outward over the boards, torn in front, with a splash here and there
        f.part(f'w{-y}', f'w{-y}').glow(f'w{-y}', 40); xs = [x for x, q in OUTLINE if q == y]; hw = len(xs) / 2; n = max(6, len(xs) + 1); X = [(-hw + 2 * hw * i / n) * 128 for i in range(n + 1)]
        A = [f.v(x, 6, y * 128 + 90) for x in X]; B = [f.v(x, 11, y * 128 - 4 + rnd.uniform(-20, 20)) for x in X]; D = [f.v(x + rnd.uniform(-20, 20), 8, y * 128 - rnd.uniform(30, 92)) for x in X]
        for i in range(n): c = (C['mid'], C['lit'], C['mid'])[i % 3]; up(f, A[i], A[i + 1], B[i + 1], c); up(f, A[i], B[i + 1], B[i], c); up(f, B[i], B[i + 1], D[i + 1], C['lit']); up(f, B[i], D[i + 1], D[i], C['thin'] if i % 2 else C['lit'])
        for x in xs[(-y) % 2::2]: spout(f, (x * 128 + rnd.uniform(-44, 44), 0, y * 128 + rnd.uniform(-44, 44)), rnd.uniform(20, 38), rnd.uniform(60, 130), [C['mid'], C['lit'], C['thin']], rnd, n=5)
    for k in range(4): f.part(f'm{k}', f'm{k}').glow('steam', 176); [blob(f, (rnd.uniform(-1, 1) * (150 + 170 * k), 70, -(330 + 240 * k) + rnd.uniform(-60, 60)), rnd.uniform(50, 80), [C['steam']], rnd, n=6) for _ in range(3)]
    def pose(t):
        p = {}
        for k, (a, v, u, t0) in enumerate(shots):
            w = max(0, t - t0); h_ = u * w - .46 * w * w; p[f'j{k}.move'] = (sin(a) * v * w, max(-500, h_), -cos(a) * v * w); s = .02 if w <= 0 else min(1, .4 + w / 6) if h_ > -500 else max(.02, 1 - (w - 30) / 14); p[f'j{k}.scale'] = (1, 1, 1) if s == 1 else (s, s, s)
        s = curve((0, .3), (14, 1), (60, 1.5))(t); p['mist.scale'] = (s, s, s); p['mist.move'] = (0, t * .9, -5 * t)
        for i, y in enumerate(rows): t0 = 9 + 2.8 * i; p[f'w{-y}.scale'] = (1, curve((0, .02), (t0, .1), (t0 + 6, 1.2), (t0 + 16, .5), (t0 + 28, .1), (90, .1))(t), 1); p[f'w{-y}.move'] = (0, 0, -1.2 * max(0, t - t0)); p[f'w{-y}.fade'] = curve((0, 1), (t0, 1), (t0 + 3, 0), (t0 + 22, 0), (t0 + 36, 1), (90, 1))(t)
        for k in range(4): t0 = 10 + 8 * k; s = curve((0, .1), (t0, .1), (t0 + 14, 1), (84, 1.5))(t); p[f'm{k}.scale'] = (1, s, 1); p[f'm{k}.move'] = (0, max(0, t - t0) * 2.2, 0)
        p['steam.fade'] = curve((0, 1), (5, .2), (20, 0), (40, .1), (80, 1))(t); return p
    finish(f, g, 'impact', pose, 84)


def milk(C):
    """at half health: a jugful goes into his great mug and up over the rim"""
    W, W2, W3 = h(8, 1, 120), h(8, 1, 106), h(8, 1, 88); f, g = new('milk', ('fall', (0, 900, 0)), ('ring', (0, 290, 0)), *[(f'd{k}', (0, 300, 0)) for k in range(12)], ('pool', (0, 0, 0))); rnd = random.Random(1); f.part('fall', 'fall').glow('fall'); n = 8
    rows = [(960, 14), (820, 30), (700, 26), (600, 44)]; V = [[f.v(-10 + r * sin(tau * k / n), y, 20 + r * cos(tau * k / n)) for k in range(n)] for y, r in rows]
    for j in range(3):
        for k in range(n): l = (k + 1) % n; f.quad(V[j + 1][k], V[j + 1][l], V[j][l], V[j][k], (W, W2, W)[(j + k) % 3])
    f.part('ring', 'ring').glow('ring'); spout(f, (0, 290, 0), 150, 210, [W3, W2, W], rnd, n=14)
    for k in range(12): f.part(f'd{k}', f'd{k}').glow('ring'); blob(f, (0, 300, 0), rnd.uniform(14, 26), [W3, W2, W], rnd, n=5)
    f.part('pool', 'pool').glow('pool'); pool(f, 0, 0, 260, [W, W2], rnd, n=16)
    def pose(t):
        p = {'fall.scale': (1, curve((0, .05), (12, 1), (46, 1), (60, .9))(t), 1), 'fall.fade': curve((0, .3), (6, 0), (44, 0), (58, 1))(t), 'ring.scale': (curve((0, .6), (14, .6), (26, 1.05), (80, 1.25))(t), curve((0, .02), (14, .02), (24, 1.2), (40, .9), (76, .05))(t), curve((0, .6), (14, .6), (26, 1.05), (80, 1.25))(t))}
        for k in range(12): a = tau * k / 12; u = max(0, t - 16); p[f'd{k}.move'] = (sin(a) * (110 + 3.4 * u), max(-290, 9 * u - .28 * u * u), cos(a) * (110 + 3.4 * u))
        p['ring.fade'] = curve((0, 1), (13, 1), (15, 0), (62, 0), (84, 1))(t); p['pool.scale'] = (curve((0, .1), (24, .1), (60, 1), (120, 1.05))(t), 1, curve((0, .1), (24, .1), (60, 1), (120, 1.05))(t)); p['pool.fade'] = curve((0, 1), (24, .5), (32, 0), (92, 0), (119, 1))(t); return p
    finish(f, g, 'milk', pose, 120)


PLAY = dict(fling=dict(seq=[['fling_warn', 0], ['fling', 120]], **{'from': 560}, ahead=230, release=129, land=165, slope=8, aim_up=100, distance=6, play=[['impact', 165]], dist=2600), dregs=dict(seq=[['dregs_warn', 0], ['dregs', 180]], distance=5, play=[['leaves', 0], ['scald', 186]], dist=2600),
            drink=dict(seq=[['drink_warn', 0], ['drink', 240]], distance=6, area=True, play=[['warning', 0, 'caster'], ['impact', 243, 'caster']], dist=3000), milk=dict(seq=[['half', 0]], distance=5, area=True, play=[['milk', 0, 'caster']], dist=2800))
want = sys.argv[1:]
for name, make in (('fling', fling), ('dregs', dregs), ('drink', drink), ('milk', milk)):
    if want and name not in want: continue
    for C, suf in ((STEEP, ''), (MILKY, '-milk')):
        if name == 'milk' and suf: continue
        d = HERE / (name + suf); shutil.rmtree(d, ignore_errors=True); d.mkdir(); os.chdir(d); make(C); parts = {}
        for b in sorted(d.glob('*.bin')): n = b.stem; parts[n] = dict(model=b.name, clip=f'clips/{n}/{n}', ambient=40, contrast=20 if n in ('warning', 'leaves', 'leaves2') else 30, peers=PEER[n], **({'flight': True} if n == 'projectile' else {}), **({'area': True} if name in ('drink', 'milk') else {}))
        a = dict(PLAY[name], caster='../../boss' + ('/low' if suf else '')); (d / 'asset.json').write_text(json.dumps(dict(name='Tannin ' + name + suf, kind='effect', build='../build.py', parts=parts, attack=a), indent=1))
