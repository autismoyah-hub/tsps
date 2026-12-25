"""HIS WOOL STANDS ON END. The charge runs off him into the field: the ground goes dark blue and crackles on every tile that will be struck; close to him it is bare and dead. Then it goes off at whoever stands far.
Answer: come in close to him, where nothing crackles (six ticks)."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from lib import *
SAFE, FAR = 4.3, 8.4
IN_ = {(i, j) for i in range(-9, 10) for j in range(-9, 10) if math.hypot(i, j) <= SAFE}; OUT = [(i, j) for i in range(-9, 10) for j in range(-9, 10) if SAFE < math.hypot(i, j) <= FAR]
if __name__ == '__main__':
    rnd = random.Random(21); FAM = 6; corner = corners(IN_, rnd, 6)
    f, g = new('warning', *[(f'k{i}', (0, 0, 0)) for i in range(FAM)])
    # no line round the safe ground: when he lies down a white line means "inside is struck", and it must not mean two things. What will be struck lies under one dark blue sheet; close to him the ground is bare
    for i, (x, z) in enumerate(OUT):
        c = [corner(x + a, z + b) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))]; f.part('sheet', 'floor').glow(f'r{(x * 5 + z + (x * z) % 2) % 3}', 250); m = f.v(x * 128 + rnd.uniform(-20, 20), 5, z * 128 + rnd.uniform(-20, 20)); o = [f.v(a, 5, b) for a, b in c]; [up(f, m, o[k], o[(k + 1) % 4], NIGHT if (k + i) % 3 else NIGHT2) for k in range(4)]
    for i, (x, z) in enumerate(OUT):          # on each tile outside a small crooked spark that jumps
        k = rnd.randrange(FAM); f.part('spark', 'floor').glow(f's{k}', 250); a = rnd.uniform(0, tau); p = (x * 128 + rnd.uniform(-24, 24), z * 128 + rnd.uniform(-24, 24)); near = math.hypot(x, z) < 6.2
        for s in (1, -1):
            q, b, w = p, a if s > 0 else a + math.pi, 7 if near else 5
            for n in range(3): b += rnd.uniform(-.8, .8); L = rnd.uniform(20, 32) * (1 if near else .8); e = (q[0] + sin(b) * L, q[1] + cos(b) * L); strip(f, q, e, w, w * .6, 9, (ZAP, ZAP2, ZAP3)[n]); q, w = e, w * .6
        if near and rnd.random() < .5: f.part('up', 'floor').glow(f's{(k + 2) % FAM}', 250); fork(f, (p[0], 0, p[1]), (p[0] + rnd.uniform(-30, 30), rnd.uniform(40, 90), p[1] + rnd.uniform(-30, 30)), 6, (ZAP2, ZAP), 2, i, 12)
    def pose(t):
        p = {}; on = curve((0, .25), (60, .45), (150, .9), (188, 1))(t)
        for k in range(3): p[f'r{k}.fade'] = curve((0, 0), (4 + 5 * k, 0), (14 + 5 * k, -.55), (120, -.62), (186, -.8), (194, 0))(t)
        for k in range(FAM): p[f's{k}.fade'] = 0 if t < 8 + 3 * k or t > 188 else -1 if ((t // 3) * 7 + k * 5) % 11 < 3 + 6 * on else -.25
        return p
    finish(f, g, 'warning', pose, 195, 3)
    rnd = random.Random(4); GR = 7
    f, g = new('impact', *[(f'w{i}', (0, 200, 0)) for i in range(GR)])
    for k in range(GR):          # from the ends of his wool to the ground beyond the line
        f.part('arc', f'w{k}').glow(f'w{k}', 0)
        for q in range(3): a = tau * (k * 3 + q * 7.3) / (GR * 3) + rnd.uniform(-.1, .1); R = rnd.uniform(5.0, 7.6) * 128; f_ = (sin(a) * 210, rnd.uniform(180, 330), cos(a) * 210); m = (sin(a) * R * .62, rnd.uniform(240, 380), cos(a) * R * .62); e = (sin(a) * R, 0, cos(a) * R); fork(f, f_, m, 15, (ZAP2, ZAP), 3, k * 9 + q, 44); fork(f, m, e, 11, (ZAP, ZAP2, ZAP3), 3, k * 9 + q + 50, 40); [strip(f, (e[0], e[2]), (e[0] + sin(b) * 70, e[2] + cos(b) * 70), 10, 3, 6, ZAP2) for b in (a, a + 1.4, a - 1.5, a + 2.9)]
    def pose(t):
        return {f'w{k}.fade': 1 if t < k % 3 or t > 26 + k % 4 else (0 if ((t // 2) * 5 + k * 3) % 7 < 5 - t / 9 else .8) for k in range(GR)}
    finish(f, g, 'impact', pose, 32, 2)
    rnd = random.Random(6)
    f, g = new('bolt', ('z', (0, 0, 0)), ('star', (0, 0, 0)))
    for k in range(3): f.part('bolt', 'z').glow(f'z{k}', 0); fork(f, (rnd.uniform(-60, 60), 420, rnd.uniform(-60, 60)), (rnd.uniform(-10, 10), 70, rnd.uniform(-10, 10)), 19, (ZAP2, ZAP, ZAP2), 4, k + 3, 40); fork(f, (0, 90, 0), (sin(k * 2.1) * 90, 10, cos(k * 2.1) * 90), 12, (ZAP2, ZAP3), 2, k + 13, 20)
    f.part('star', 'star').glow('star', 30); [strip(f, (sin(a) * 14, cos(a) * 14), (sin(a) * rnd.uniform(60, 96), cos(a) * rnd.uniform(60, 96)), 12, 3, 5, rnd.choice((ZAP2, ZAP))) for a in [tau * k / 9 for k in range(9)]]
    def pose(t):
        p = {f'z{k}.fade': 1 if t > 22 else 0 if (t // 3 + k) % 3 != 1 else .85 for k in range(3)}; s = curve((0, .5), (6, 1.1), (30, 1.3))(t); p['star.scale'] = (s, 1, s); p['star.fade'] = curve((0, 0), (12, 0), (30, 1))(t); return p
    finish(f, g, 'bolt', pose, 32, 2)
