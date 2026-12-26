"""python tests/test_kit.py      Quick proof that the kit works here. The first group needs no game files; the second reads the real cache
and draws two pictures in the client (about 40 s)."""
import os, re, sys, tempfile, unittest
from pathlib import Path
KIT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(KIT)); sys.dont_write_bytecode = True
import numpy as np
from osrskit import config
from osrskit.sculpt import Skin
from osrskit.rig import Rig, gait
from osrskit.model import Model
from osrskit.asset import read_clip
from osrskit.codec import animlib as A


def beast():
    s = Skin(); s.part('body', 'hip')
    a, b, c = (s.cut([(0, 120, z), (25, 110, z), (30, 80, z), (0, 60, z)]) for z in (-60, 0, 60))
    s.between(a, b, 100, skip=(1,)); s.between(b, c, 100, skip=(1,)); s.fan(a, (0, 90, -90), 200); s.fan(c, (0, 95, 90), 300)
    r = Rig('beast'); r.joint('hip', None, (0, 90, 0)); legs = []
    for q in (1, -1):
        for cuts, z, n in (([a, b], -30, 'F'), ([b, c], 30, 'H')):
            j = [f'{n}{q}{i}' for i in range(3)]; s.part(j[0], j[0])
            o = s.opening(q, cuts, 1); k = [s.ring((q * 32, u, z), 8, 9, 6, label=j[i]) for u, i in ((60, 0), (34, 1), (10, 2), (0, 2))]
            s.bridge(o, k[0], 100); s.tube(k, 100)
            r.joint(j[0], 'hip', (q * 32, 75, z)); r.joint(j[1], j[0], (q * 32, 36, z + 3)); r.joint(j[2], j[1], (q * 32, 10, z))
            legs.append((j, (q * 32, 0, z), .5 * (q > 0) + .25 * (n == 'F'), 1))
    return s, r, legs


def with_a_chest():
    """The same beast with hips and shoulders that turn apart, and no footfalls given."""
    s, q, legs = beast(); r = Rig('b'); r.joint('hip', None, (0, 90, 30)); r.joint('chest', 'hip', (0, 90, 0)); s.L[:] = ['chest' if l == 'hip' and p[2] < 0 else l for l, p in zip(s.L, s.P)]
    for j, d in list(q.J.items())[1:]: r.joint(j, 'chest' if d['parent'] == 'hip' and j[0] == 'F' else d['parent'], d['pivot'])
    return s, r, [(l, f, None, b) for l, f, _, b in legs]


def man():
    """Two legs and two arms as boxes: (skin, rig, legs, arms)."""
    from types import SimpleNamespace
    r = Rig('man'); r.joint('hip', None, (0, 150, 0)); r.joint('chest', 'hip', (0, 180, 0)); r.joint('head', 'chest', (0, 260, 0)); P, L, legs, arms = [], [], [], []
    def box(j, x, u, z, a, b, c): P.extend((x + i * a, u + k * b, z + l * c) for i in (-1, 1) for k in (-1, 1) for l in (-1, 1)); L.extend([j] * 8)
    box('hip', 0, 155, 0, 30, 15, 16); box('chest', 0, 215, 0, 40, 40, 20); box('head', 0, 285, -4, 18, 22, 18)
    for q, n in ((1, 'L'), (-1, 'R')):
        for j, up, at in (('th', 'hip', (22, 146, 0)), ('sh', 'th' + n, (24, 82, -6)), ('ft', 'sh' + n, (24, 14, 0)), ('arm', 'chest', (52, 240, 0)), ('fore', 'arm' + n, (58, 182, 8)), ('hand', 'fore' + n, (58, 130, 0))): r.joint(j + n, up, (q * at[0], *at[1:]))
        box('th' + n, q * 23, 114, -3, 9, 28, 9); box('sh' + n, q * 24, 48, -3, 7, 30, 7); box('ft' + n, q * 24, 8, -10, 8, 8, 20); box('arm' + n, q * 55, 211, 4, 8, 26, 8); box('fore' + n, q * 58, 156, 4, 7, 24, 7); box('hand' + n, q * 58, 118, 0, 9, 11, 9)
        legs.append((('th' + n, 'sh' + n, 'ft' + n), (q * 24, 0, -4), None, -1)); arms.append(('arm' + n, 'fore' + n, 'hand' + n))
    return SimpleNamespace(P=P, L=L, F=[]), r, legs, arms


class Offline(unittest.TestCase):
    def test_skin_is_one_closed_piece(self):
        s, r, _ = beast(); self.assertEqual(s.faults(), []); f = s.finish(quiet=True).facts()
        self.assertEqual((f['shells'], f['open_edges'], f['bad_edges']), (1, 0, 0))

    def test_model_file_reads_back(self):
        s, r, _ = beast(); s.shadow(50, 90); r.pins(s); m = s.finish(r.numbers(), quiet=True); n = Model.decode(m.encode())
        self.assertTrue((m.V == n.V).all() and (m.F == n.F).all() and (m.L == n.L).all()); self.assertEqual(int((m.drawn() & ~m.solid()).sum()), 28)

    def test_faces_look_outward(self):
        m = beast()[0].finish(quiet=True); V, F = m.V, m.F; n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
        self.assertGreater(float((n * (V[F].mean(1) - V.mean(0))).sum(1).mean()), 0)

    def test_planted_feet_and_angle_signs(self):
        s, r, legs = beast(); r.pins(s); m = s.finish(r.numbers(), quiet=True); g = gait(r, legs, 32, 3.5, .6, 10); r.sampled('walk', g, 32, 2)
        r.clip('nod', 6, {0: {'F10': (30, 0, 0)}, 3: {}}, hold=3, ease='hold')
        with tempfile.TemporaryDirectory() as t:
            r.write(t); k = read_clip(Path(t) / 'walk'); self.assertEqual(sum(k['lengths']), 32); L = m.L; foot = np.flatnonzero((L == r.numbers()['F12']) & (m.V[:, 1] == 0))
            P = [m.posed(*x) for x in k['frames']]; z = np.array([p[foot, 2].mean() for p in P]); y = np.array([-p[foot, 1].max() for p in P]); down = y < 3
            v = [(z[i + 1] - z[i]) / 2 for i in range(len(z) - 1) if down[i] and down[i + 1]]
            self.assertAlmostEqual(float(np.median(v)), 3.5, delta=.6)
            p = m.posed(*read_clip(Path(t) / 'nod')['frames'][0]); self.assertLess(p[foot, 2].mean(), m.V[foot, 2].mean() - 10, 'pitch + swings a leg forward')

    def test_a_walk_falls_as_real_ones_do(self):
        """Phases left None: the fore foot leaves the floor .42 of a stride after the hind foot of its side, and the hip goes back with its foot."""
        from osrskit.rig import carriage, FORE_LAG; from osrskit import check
        s, r, legs = with_a_chest(); r.pins(s); m = s.finish(r.numbers(), quiet=True); body = carriage(legs, 120, pelvis='hip', low=.12); g = gait(r, legs, 40, 2.5, .6, 10, body); r.sampled('walk', g, 40, 2)
        with tempfile.TemporaryDirectory() as t:
            r.write(t); self.assertAlmostEqual(check.footfall(m, read_clip(Path(t) / 'walk')), FORE_LAG, delta=.03)
        p = g(.6 * 40); a, b = (r.world(p, 'hip', (x, 90, 30))[2] for x in (30, -30)); self.assertGreater(a, b, 'the left hind foot is behind now, so the left hip is'); self.assertLessEqual(g.reach, 1.03)

    def test_carriage_takes_two_four_and_six_legs(self):
        from osrskit.rig import carriage, footfalls
        leg = lambda x, z: (['a', 'b', 'c'], (x, 0, z), None, 1); six = [leg(x, z) for z in (-50, 0, 50) for x in (30, -30)]; f = {(l[1][0] > 0, l[1][2]): l[2] for l in footfalls(six)}
        self.assertEqual((f[True, 50], f[False, 0], f[True, -50]), (0, 0, 0)); self.assertEqual((f[False, 50], f[True, 0], f[False, -50]), (.5, .5, .5))
        for legs, kind in ((six, 'heavy'), (six[:2] + six[4:], 'light'), (six[:2], 'biped')): a, b = (carriage(legs, 100, kind)(u) for u in (0, 1)); [self.assertAlmostEqual(x, y) for j in a for x, y in zip(a[j], b[j])]

    def test_an_attack_goes_the_way_of_a_real_one(self):
        """Every way in moves.json, on two legs and on four, both sides: starts and ends in the stand, reaches, stays out of the floor, is seen in eight moments and bends."""
        from osrskit.rig import blow, strike; from osrskit.follow import MOVES; from osrskit.moments import shown
        for kind, S in MOVES.items():
            self.assertEqual({len(S['pelvis']), len(S['chest']), *map(len, S['feet'].values())}, {len(S['hold'])}, kind)
            for side in (1, -1):
                if S['legs'] == 4: s, r, legs = with_a_chest(); r.pins(s); stand = {'hip.move': (0, -6, 0)}
                else: s, r, legs, arms = man(); stand = {'hip.move': (0, -4, 0), 'chest': (-2, 0, 0)}
                [r.plant(stand, l, f, f, b) for l, f, _, b in legs]; T = 60 + 12 * (S['legs'] == 2); how = dict(side=side, length=T, hit=T // 2, pelvis='hip', stand=stand, flex=1.4)
                a = strike(r, legs, 120, kind, **how) if S['legs'] == 4 else blow(r, s, legs, arms, 240, kind, neck=['head'], **how); K = {t: a(t) for t in a.times}
                self.assertEqual((sum(a.hold), a.length, a.times[0]), (T, T, 0), kind); self.assertLessEqual(max(a.hold), 9, kind); self.assertLess(abs(a.hit - T // 2), 4, kind); self.assertLess(a.gather, a.length)
                for end in (K[0], a(T)):
                    for j in r.J: self.assertLess(np.linalg.norm(r.world(end, j) - r.world(stand, j)), 4, f'{kind}: {j} at the ends')
                self.assertGreater(min(r.low(p, s, ['chest', 'hip']) for p in K.values()), -1, f'{kind}: the body is over the floor'); self.assertLess(a.reach, 1.2 if S['legs'] == 4 else 1.3, kind)
                if S['legs'] == 2: continue
                m = s.finish(r.numbers(), quiet=True); r.clips = {}; r.clip('attack', T, K, hold=a.hold, ease='hold')
                with tempfile.TemporaryDirectory() as t: r.write(t); e = shown(m, read_clip(Path(t) / 'attack'))
                self.assertGreater(e['step'], .05, kind); self.assertGreater(e['bend'], .05, kind)
        with self.assertRaises(AssertionError): strike(r, legs, 120, 'maul', pelvis='nobody')

    def test_legs_that_cannot_bend(self):
        """Two stiff legs under a body: their points stand where they are asked to, they stay as long as they are, and the body goes where they let it."""
        from types import SimpleNamespace; from osrskit.pegs import Pegs; from osrskit.rig import strike
        r = Rig('stilts'); r.joint('body', None, (0, 200, 0)); P, L = [], []
        for q, n in ((1, 'L'), (-1, 'R')): r.joint('peg' + n, 'body', (q * 20, 200, 0)); P += [(q * 20 + a, u, b) for a in (-3, 3) for b in (-3, 3) for u in (200, 0)]; L += ['peg' + n] * 8
        P += [(x, u, z) for x in (-30, 30) for u in (190, 260) for z in (-20, 20)]; L += ['body'] * 8; skin = SimpleNamespace(P=P, L=L); w = Pegs(r, skin, {'pegL': (20, 0, 0), 'pegR': (-20, 0, 0)}, root='body'); at = {'pegL': (24, 0, -70), 'pegR': (-20, 0, 60)}
        p = w.stand({}, at); [self.assertLess(np.linalg.norm(r.world(p, j, w.rest[j]) - at[j]), 1.5, j) for j in at]; [self.assertAlmostEqual(np.linalg.norm(r.world(p, j, w.rest[j]) - r.world(p, j)), 200, delta=.5) for j in at]
        self.assertLess(p['body.move'][1], -8, 'a wide stride lowers the hips'); self.assertLess(w.miss['pegL'], 1.5); hung = w.stand({'body': (0, 0, 6)}, {'pegL': (20, 0, 0), 'pegR': ((-20, 0, 0), 0)}); self.assertGreater(w.clear(hung)['pegR'], 2, 'rolled over one, the other is clear of the ground')
        deep = Pegs(r, skin, {'pegL': (20, 0, 0)}, root='body', slide=40); q = deep.stand({'body.move': (0, -30, 0)}, {'pegL': ((20, -25, 0), 1)}); self.assertGreater(r.low(q, skin, ['pegL']), -4, 'it slides up into its socket')
        s, rig, legs = with_a_chest(); hind = [l for l in legs if l[1][2] > 0]; rig.pins(s); tip = {'F10': (32, 0, -30), 'F-10': (-32, 0, -30)}; peg = Pegs(rig, s, tip, root='hip', slide=20)
        a = strike(rig, hind, 120, 'swipe', pelvis='hip', names=['HL', 'HR'], pegs=(peg, {'FL': 'F10', 'FR': 'F-10'}), k=.5); [self.assertLess(np.linalg.norm(rig.world(a(0), j, v) - v), 2) for j, v in tip.items()]; self.assertGreater(max(rig.world(a(t), 'F10', tip['F10'])[1] for t in a.times), 15, 'and one goes up in the blow')

    def test_a_real_way_under_keys_of_your_own(self):
        from osrskit.onto import onto, when
        self.assertEqual((when(0, 30, 45, 90, 120, 200), when(120, 30, 45, 90, 120, 200), when(200, 30, 45, 90, 120, 200)), (0, 45, 90)); self.assertTrue(20 < when(80, 30, 45, 90, 120, 200) <= 30, 'it waits near the top')
        s, r, legs, arms = man(); r.clip('warn', 90, {0: {}, 30: {'chest': (20, 0, 0)}, 60: {'chest': (22, 0, 0)}}, hold=30, ease='hold'); r.clip('slam', 60, {0: {'chest': (-30, 0, 0)}, 30: {}}, hold=30, ease='hold'); old = {n: {t: dict(p) for t, p in r.clips[n]['keys'].items()} for n in ('warn', 'slam')}
        got = onto(r, s, ['warn', 'slam'], 'slam', 90, 240, pelvis='hip', head='head', limbs=[l[0] for l in legs] + arms, k=.6, hang={'head': 20} if False else None, step=0)
        self.assertEqual((got['end'], [list(r.clips[n]['keys']) for n in old]), (150, [list(old[n]) for n in old])); p, q = old['warn'][60], r.clips['warn']['keys'][60]; self.assertGreater(np.linalg.norm(r.world(q, 'head') - r.world(p, 'head')), 8, 'the body moves')
        for n in old:
            for t in old[n]:
                for l, *_ in legs: self.assertLess(np.linalg.norm(r.world(r.clips[n]['keys'][t], l[2]) - r.world(old[n][t], l[2])), 3, 'the feet stand where they stood')

    def test_steps_stand_between_moves(self):
        from osrskit.pegs import steps
        f = steps((10, 0, 5), (4, 10, (20, -30), 40), (20, 30, (10, 5), 20)); self.assertEqual([tuple(f(c)) for c in (0, 4, 10, 15, 30, 60)], [(10, 0, 5), (10, 0, 5), (20, 0, -30), (20, 0, -30), (10, 0, 5), (10, 0, 5)]); self.assertAlmostEqual(f(7)[1], 40)

    def test_springs_come_behind_and_bend(self):
        import math; from osrskit.springs import spring; from osrskit.rig import key
        x = np.zeros((200, 1)); x[40:] = 1; y = spring(x, 8, .1, settle=0); self.assertEqual(float(np.abs(y[:40]).max()), 0); late = np.array([[math.sin(math.tau * t / 100)] for t in range(100)]); z = spring(late, 6, .1, loop=True); self.assertLess(abs(int(z.argmax()) - int(late.argmax()) - 6), 3, 'so many cycles late'); self.assertTrue(1.05 < y.max() < 1.16, 'past it by a tenth'); self.assertLess(abs(z[0] - 2 * z[-1] + z[-2])[0], .02, 'a loop closes')
        s, r, legs = with_a_chest(); r.joint('head', 'chest', (0, 95, -60)); r.pins(s); feet = [l[0] for l in legs]; turn = lambda p, j: r.frame(p, j)[0]
        def pose(t): p = {'hip': (key(t, (0, 0), (30, 9), (40, -8), (90, 0)), 0, 0), 'chest': (key(t, (0, 0), (30, 12), (40, -14), (90, 0)), 0, 0)}; [r.plant(p, l, f, f, b) for l, f, _, b in legs]; return p
        r.clip('warn', 30, {t: pose(t) for t in range(0, 30, 3)}, hold=3, ease='hold'); r.clip('hit', 60, {t: pose(30 + t) for t in range(0, 60, 3)}, hold=3, ease='hold'); old = {n: {t: dict(p) for t, p in r.clips[n]['keys'].items()} for n in ('warn', 'hit')}
        got = r.follow(['warn', 'hit'], ['hip', 'chest', 'head'], lag=4, bend={'chest': 1.6}, hit=39, feet=feet, skin=s, over=.1); a, b = (float(x) for x in got['turns_against_the_hips']['chest'].split(' -> ')); self.assertGreater(b, a + 1, got)
        for n in old:
            self.assertEqual((list(r.clips[n]['keys']), r.clips[n]['length']), (list(old[n]), 30 if n == 'warn' else 60), 'keys and lengths')
            for t, p in old[n].items():
                q = r.clips[n]['keys'][t]; [self.assertLess(np.linalg.norm(r.world(q, l[2]) - r.world(p, l[2])), 2.5, 'feet stand') for l in feet]; self.assertLess(np.abs(turn(q, 'hip') - turn(p, 'hip')).max(), 1e-6, 'the hips lead')
        told = {n: {t: dict(p) for t, p in old[n].items()} for n in old}; [r.clips[n].__setitem__('keys', told[n]) for n in told]; r.follow(['warn', 'hit'], ['hip', 'chest', 'head'], lag=6, over=.02, hit=39, feet=feet, skin=s); at = lambda K, t: turn(K['hit'][t], 'head'); K = {n: r.clips[n]['keys'] for n in old}
        off = lambda t: np.degrees(np.arccos(min(1, (np.trace(at(K, t) @ at(old, t).T) - 1) / 2))); self.assertLess(off(9), 8, 'on time for the blow'); self.assertGreater(max(off(t) for t in range(15, 33, 3)), 1, 'late after it'); self.assertLess(off(57), 1, 'home at the end')

    def test_what_a_player_would_see_wrong(self):
        """A head in the ground, a hole, skin pulled out, a piece that parts, and a clip in which nothing is wrong: seen from the play camera, with names; what is meant is left out."""
        from osrskit import health; from osrskit.seen import Skin
        import json, copy; from osrskit.sculpt import Skin as Sculpt; s = Sculpt(); s.part('trunk', 'body'); ring = lambda z, r, l: s.ring((0, 40, z), r, r, 8, axis='back', label=l); A = [ring(z, 40, 'body') for z in (90, 40, -10, -50)]; [s.between(a, b, 100) for a, b in zip(A, A[1:])]; s.fan(A[0], (0, 40, 100), 100)
        n = ring(-90, 24, 'head'); s.between(A[-1], n, 200); h = ring(-140, 30, 'head'); s.between(n, h, 300); s.fan(h, (0, 38, -170), 300); s.part('hat', 'hat'); b = [s.ring((0, u - 50, -110), 14, 14, 6, label='hat') for u in (112, 140)]; s.between(b[0], b[1], 400); s.fan(b[1], (0, 100, -110), 400); s.fan(b[0], (0, 58, -110), 400)
        r = Rig('b'); r.joint('body', None, (0, 40, 0)); r.joint('head', 'body', (0, 40, -60)); r.joint('hat', 'head', (0, 62, -110)); r.pins(s); m = s.finish(r.numbers()); P = dict(idle={}, attack={'head': (-75, 0, 0), 'head.move': (0, -20, 0)}, fling={'hat.move': (0, 90, -40)}, tear={'head.move': (0, 0, -260)}, away={'body.move': (0, 0, -200)}); gone = P['away']
        with tempfile.TemporaryDirectory() as t:
            t = Path(t); [r.clip(c, 30, {0: {}, 10: p, 20: p}, hold=10, ease='hold') for c, p in P.items()]; r.clip('death', 30, {0: gone, 10: gone, 20: gone}, hold=10, ease='hold'); P['death'] = gone; r.write(t / 'clips'); m.save(t / 'model.bin'); d = dict(name='X', kind='creature', size=1, scale=[128, 128], models=['model.bin'], peers=[], clips={c: f'clips/{c}' for c in P}); (t / 'asset.json').write_text(json.dumps(d))
            L = health.look(t); got = {(x['clip'], x['what']): x for x in L}; self.assertNotIn('idle', {c for c, _ in got}, L); self.assertIn(('attack', 'lost'), got); self.assertIn('head', got['attack', 'lost']['line']); self.assertGreater(got['attack', 'lost']['bad'], 3); self.assertIn(('fling', 'apart'), got); self.assertIn('hat', got['fling', 'apart']['line']); self.assertIn(('tear', 'drawn'), got); self.assertIn(('death', 'snaps'), got, 'a death comes out of the idle, not out of the clip that ends there')
            self.assertEqual([x['bad'] for x in L], sorted((x['bad'] for x in L), reverse=True), 'the worst first')
            (t / 'asset.json').write_text(json.dumps({**d, 'meant': {'attack': 'lost', '*': 'apart'}})); self.assertFalse({('attack', 'lost'), ('fling', 'apart')} & {(x['clip'], x['what']) for x in health.look(t)}, 'what is meant')
        self.assertLess(Skin(m).look()['inside']['share'], .005); cut = copy.deepcopy(m); n_ = len(m.d['faces']); [cut.d.__setitem__(k, v[14:]) for k, v in m.d.items() if isinstance(v, list) and len(v) == n_]; self.assertGreater(Skin(cut).look()['inside']['share'], .02, 'one looks into it')

    def test_what_digs_in_is_laid_on_the_floor(self):
        from osrskit.onto import dry
        s, r, legs, arms = man(); fore = arms[0]; low = lambda p, j: r.low(p, s, [j]); hung = {fore[0]: (0, 0, 0), 'hip.move': (0, -.8 * r.low({}, s, [fore[2]]) - 40, 0)}
        self.assertLess(low(hung, fore[2]), -9, 'the hand is in the floor'); feet = [r.world(hung, l[2]) for l, *_ in legs]; p = dry(r, s, dict(hung), {}, ['hip', 'chest', 'head'] + [j for l, *_ in legs for j in l]); self.assertGreater(low(p, fore[2]), -10)
        self.assertEqual(p['hip.move'], hung['hip.move'], 'only the piece is turned'); [self.assertLess(np.linalg.norm(r.world(p, l[2]) - f), .01) for (l, *_), f in zip(legs, feet)]; self.assertEqual(dry(r, s, {}, {}, ['hip']), {}, 'nothing to do')

    def test_what_hangs_on_comes_late_and_rests(self):
        from osrskit.rig import strike
        s, r, legs = with_a_chest(); r.pins(s); a = strike(r, legs, 120, 'maul', pelvis='hip'); D = np.array([a.drag(t, 'chest', period=20) for t in range(a.length + 1)]); self.assertEqual(tuple(D[-1]), (0, 0, 0)); self.assertGreater(np.abs(D).max(), 10); self.assertLess(np.abs(D).max(), 48.1)
        self.assertNotEqual(a.drag(20, 'chest', 1, 20), a.drag(20, 'chest', 0, 20), 'a chain')

    def test_eight_moments_tell_a_block_from_a_body(self):
        from osrskit.moments import shown, moments
        self.assertEqual((moments(60)[0], moments(60)[-1], len(moments(60))), (0, 59, 8)); s, r, legs = with_a_chest(); r.pins(s); m = s.finish(r.numbers(), quiet=True)
        for name, pose in (('block', {'hip': (40, 0, 0)}), ('bent', {'hip': (40, 0, 0), 'chest': (-60, 30, 0)})): r.clip(name, 60, {0: {}, 20: pose, 40: {}}, ease='hold', hold=20)
        with tempfile.TemporaryDirectory() as t: r.write(t); block, bent = (shown(m, read_clip(Path(t) / n)) for n in ('block', 'bent'))
        self.assertLess(block['bend'], .02); self.assertGreater(bent['bend'], .08); self.assertGreaterEqual(block['alike'], 4, 'it pops up once')

    def test_a_death_on_two_legs_folds_where_it_stood(self):
        from osrskit.rig import fall, FALLS
        for kind in FALLS:
            s, r, legs, arms = man(); d = fall(r, s, legs, arms, 240, kind, pelvis='hip', neck=['head'], length=130); K = [d(t) for t in d.times]; self.assertEqual(sum(d.hold), 130)
            self.assertGreater(min(r.low(p, s) for p in K), -4); self.assertGreater(r.world(d(d.arch), 'handL')[1], r.world({}, 'handL')[1] + 80, 'arms up'); self.assertGreater(r.world(d(d.arch), 'head')[2], 5, 'bent back')
            end = d(d.length - 1); self.assertLess(r.world(end, 'chest')[1], 110)
            if kind == 'back': self.assertGreater(r.world(end, 'head')[2], r.world(end, 'hip')[2] + 60, 'over backward'); continue
            self.assertLess(abs(r.world(end, 'hip')[2]), 60, 'in his own footprint'); hip, chest = (next(t for t in d.times if r.world(d(t), j)[1] < r.world({}, j)[1] * .75) for j in ('hip', 'chest')); self.assertLessEqual(hip, chest, 'the hips drop first')

    def test_a_beast_goes_down_in_its_own_way(self):
        from osrskit.rig import fall; from osrskit.down import DOWNS
        for kind in DOWNS:
            s, r, legs = with_a_chest(); stand = {'hip.move': (0, -3, 0)}; [r.plant(stand, l, f, f, b) for l, f, _, b in legs]; d = fall(r, s, legs, [], 120, kind, side=-1, pelvis='hip', stand=stand, length=120, rounds=300); K = {t: d(t) for t in d.times}
            self.assertEqual((sum(d.hold), K[0]), (120, stand)); self.assertGreater(min(r.low(p, s) for p in K.values()), -3, f'{kind}: nothing under the floor'); self.assertLess(max(r.low(p, s) for p in K.values()), 6, f'{kind}: nor in the air')
            self.assertGreater(r.frame(d(d.up), 'chest')[0][1, 2] * -1, .1, f'{kind}: the front goes up first'); end = d(d.length - 1); self.assertLess(r.world(end, 'chest')[1], 75, kind); top = r.frame(end, 'chest')[0] @ (0, 1, 0); self.assertLess(top[1], .4 if kind in ('side', 'back') else 2)
            if kind == 'side': self.assertLess(top[0], -.8, 'on the side that was asked for')
            leg, foot, *_ = max(legs, key=lambda l: l[1][2]); self.assertLess(np.linalg.norm(r.world(d(6), leg[2], foot) - r.world(stand, leg[2], foot)), 4, 'the feet stand until it falls'); a, b = (r.world(d(t), 'hip')[1] for t in (0, d.down)); self.assertLess(b, a * .85)

    def test_lay_finds_the_floor_without_tearing(self):
        from osrskit.down import Body, course, grounded, lay, mirrored
        self.assertEqual([mirrored(j) for j in ('armL', 'wing2L', 'FL0', 'tail')], ['armR', 'wing2R', 'FR0', None])
        s, r, legs = with_a_chest(); B = Body(r, s); p = {'hip': (0, 0, 80)}; before = B.points(grounded(r, s, dict(p), 'hip', B))[:, 1].mean(); found = lay(r, p, s, {'hip': (6, 0, 14), 'chest': (10, 10, 10), **{j: (30, 10, 30) for l in legs for j in l[0][:2]}}, root='hip', rounds=500, body=B); y = B.points(p)[:, 1]
        self.assertAlmostEqual(float(y.min()), 0, places=1); self.assertLessEqual(y.mean(), before); self.assertLess(found['stretch'], .3); self.assertGreater(p['hip'][2], 60, 'near the guess')
        f = course(r, s, [(0, {}), (10, {'hip.move': (0, 20, 0)}), (20, p, 'fall'), (40, p)], 'hip', late={'chest': 3}, body=B); self.assertGreater(min(B.points(f(t))[:, 1].min() for t in range(0, 41, 2)), -1); self.assertLess(np.abs(B.points(f(40)) - B.points(p)).max(), .1)

    def test_a_cast_gathers_lets_go_and_stays(self):
        from osrskit.rig import cast, CASTS
        for kind, S in CASTS.items():
            if S['legs'] == 4: s, r, legs = with_a_chest(); arms = []; b, look = 120, lambda p: r.world(p, 'chest', (0, 90, -90))
            else: s, r, legs, arms = man(); b, look = 240, lambda p: r.world(p, 'handL')
            stand = {}; [r.plant(stand, l, f, f, q) for l, f, _, q in legs]; c = cast(r, s, legs, arms, b, kind, pelvis='hip', stand=stand, shake=0); self.assertEqual((sum(c.hold), c(0), c(c.length)), (c.length, stand, stand)); mid = (c.out + c.until) // 2
            self.assertGreater(np.linalg.norm(look(c(c.out)) - look(c(c.gather))), 12, f'{kind}: out is not where it gathered'); self.assertLess(np.linalg.norm(look(c(c.out)) - look(c(mid))), 8, f'{kind}: and there it stays'); self.assertGreater(min(r.low(c(t), s) for t in c.times), -4, kind)
            leg, foot, *_ = max(legs, key=lambda l: l[1][2]); self.assertLess(max(np.linalg.norm(r.world(c(t), leg[2], foot) - r.world(stand, leg[2], foot)) for t in c.times), 6, f'{kind}: the feet stand')

    def test_a_strike_carries_the_body_and_the_feet(self):
        from osrskit.rig import strike, more; from osrskit import check
        for kind in ('leap', 'rear', 'lunge'):
            s, r, legs = with_a_chest(); r.pins(s); m = s.finish(r.numbers(), quiet=True); stand = {'hip.move': (0, -6, 0)}; a = strike(r, legs, 120, kind, pelvis='hip', stand=stand); self.assertEqual(sum(a.hold), a.length); self.assertIn(a.hit, a.times)
            self.assertEqual(a(0)['hip.move'], (0, -6, 0)); [self.assertAlmostEqual(x, y, places=6) for x, y in zip(a(0)['hip.move'], a(a.length)['hip.move'])]
            r.clip('attack', a.length, {t: more(a(t)) for t in a.times}, hold=a.hold, ease='hold')
            with tempfile.TemporaryDirectory() as t: r.write(t); c = check.carried(m, read_clip(Path(t) / 'attack'))
            self.assertEqual(c['kind'], 'four'); self.assertGreater(c['body'], check.CARRIED['four']['body'][2] + .05, kind); self.assertGreater(c['feet'], .3, kind)

    def test_weighted_and_classic_agree(self):
        """The same poses through both of the game's systems put a rigid part in the same place."""
        from osrskit.asset import read_clip
        s, R, _ = beast(); R.pins(s); m = s.finish(R.numbers(), quiet=True); w = m.copy(); R.soften(w, 0); self.assertTrue(all(sum(x[1] for x in v) == 255 for v in w.d['bone_weights']))
        R.clip('turn', 6, {0: {}, 3: {next(iter(R.J)): (20, 10, 5), list(R.J)[2]: (-25, 0, 0)}}, False, 3, 'hold'); w2 = type(m).decode(w.encode()); self.assertEqual([list(map(tuple, v)) for v in w2.d['bone_weights']], [list(map(tuple, v)) for v in w.d['bone_weights']])
        with tempfile.TemporaryDirectory() as t:
            R.write(Path(t) / 'c'); R.write(Path(t) / 'w', weighted=True)
            a, b = (x.posed(*read_clip(Path(t) / d / 'turn')['frames'][1]) for x, d in ((m, 'c'), (w, 'w')))
        self.assertLess(np.abs(a - b).max(), 5, 'classic rounds its angles to 1.4 degrees, so a few units apart is right'); self.assertGreater(np.abs(a - m.V).max(), 15)

    def test_joints_set_in_the_world(self):
        from osrskit.rig import Rig, rot
        R = Rig('x'); R.joint('a', None, (0, 50, 0)); R.joint('b', 'a', (0, 80, -40)); R.joint('c', 'b', (10, 90, -60)); [R.joint(f'k{i}', None, (0, 100 - 20 * i, 0)) for i in range(4)]
        p = {'a': (20, 10, 5), 'b': (-30, 40, 0), 'a.move': (3, 4, 5)}; R.put(p, 'c', (50, 0, 20), (10, 20, 30)); self.assertLess(np.abs(R.world(p, 'c') - (50, 0, 20)).max(), 1e-6); self.assertLess(np.abs(R.frame(p, 'c')[0] - rot(10, 20, 30)).max(), 1e-9)
        R.hang(p, ['k0', 'k1', 'k2', 'k3'], (60, 20, 30), 'b'); self.assertLess(np.abs(R.world(p, 'k3') - (60, 20, 30)).max(), 1e-6)

    def test_hand_made_parts_are_whole(self):
        from osrskit.sculpt import Skin
        s = Skin(); s.part('a', 'a'); s.bar([(0, 0, 0), (0, 30, 5), (10, 60, 0)], 5, 100); s.cube((60, 20, 0), 10, (1, 2, 3)); s.link((0, 150, 0), (0, 1, 0), (1, 0, 0), 5); self.assertEqual(s.faults(), []); s.part('b'); s.blade((0, 80, 0), (0, 80, 50), 8, (0, 1, 0), 9); self.assertIn("{'b': 4}", s.faults()[0], 'only its root is open: that end sits in the skin')
        s.teeth([(100, 0, 0), (130, 0, 0)], (0, 1, 0), [10, 20, 10], 7); s.cup((200, 0, 0), (0, 1, 0), 20, 10, (3, 4), 5); self.assertEqual(s.finish(quiet=True).facts()['bad_edges'], 0)

    def test_a_leg_by_name_is_a_real_leg(self):
        from osrskit import legread, legs
        up = [(20, 100, 0), (20, 0, 0)]; out = [(8, 40, 0), (60, 75, -8), (88, 0, -12)]
        for kind, hind in legs.LEG:
            way = out if kind in ('insect', 'claw') else up; s = Skin(); s.part('a', 'x'); R = s.leg(kind, *way, hind=bool(hind), col=5000, back=5001, foot=5002, sole=5003, labels=('thigh', 'shank', 'foot'))
            n = len(s.F); s.cap(R[0], 5000); self.assertEqual(s.faults(), [], (kind, hind)); self.assertLess(n, 105); self.assertGreaterEqual(min(p[1] for p in s.P), 0); self.assertEqual({'thigh', 'shank', 'foot'}, set(s.L)); self.assertTrue({5000, 5002} <= set(s.C))
            V = np.array(s.P, float); F = np.array(s.F); c = []                    # cuts square across the shank
            for h in (.25, .3, .35, .4):
                q = [x for x in legread.plane(V, F, np.array([0, h * (100 if way is up else 75), 0]), np.array([0, 1., 0])) if len(x[2]) > 2]
                if q: c.append(legread.shape(max(q, key=lambda x: x[1])[2], q[0][0], np.array([0, 1., 0])))
            self.assertLessEqual(np.median([x['corners'] for x in c]), 6, (kind, hind)); self.assertGreater(np.median([x['two'] for x in c]), .3, (kind, hind))
            t = Skin(); t.part('a', 'x'); t.leg(kind, *[(-x, u, b) for x, u, b in way], hind=bool(hind), col=5000, back=5001, foot=5002, sole=5003, labels=('thigh', 'shank', 'foot'))
            self.assertEqual(sorted((-x, u, b) for x, u, b in t.P), sorted(s.P[:len(t.P)]), (kind, hind))                                                                                                        # left is right in a glass

    def test_a_paw_with_nails(self):
        s = Skin(); s.part('a', 'x'); R = s.leg('paw', (20, 100, 0), (20, 0, 0), toes=(-14, 0, 14), col=5000, sole=5003, labels='leg'); s.cap(R[0], 5000); self.assertEqual(s.faults(), []); t = Skin(); t.part('a', 'x'); t.leg('paw', (20, 100, 0), (20, 0, 0), col=5000, sole=5003, labels='leg')
        self.assertEqual(len(s.F) - len(t.F) - (len(R[0]) - 2), 12); self.assertLess(min(p[2] for p in s.P), min(p[2] for p in t.P)); self.assertGreaterEqual(min(p[1] for p in s.P), 0)

    def test_a_mass_under_the_hide_leaves_no_hole(self):
        s = Skin(); s.part('b', 'x'); C = [s.cut([(0, 60, z), (20, 50, z), (26, 30, z), (14, 10, z), (0, 5, z)]) for z in (-40, 0, 40)]; [s.between(a, b, 100) for a, b in zip(C, C[1:])]; s.cap(C[0][::-1], 100); s.cap(C[-1], 100); n = len(s.F)
        for skip in (0, 2): v = s.mass((26, 30, 0), 4, 2, .6, skip=skip)
        self.assertEqual(s.faults(), []); self.assertGreater(len(s.F), n); self.assertGreater(s.P[v][0], 29); self.assertEqual(s.finish(quiet=True).facts()['open_edges'], 0)

    def test_a_leg_grows_out_of_the_body(self):
        s, *_ = beast(); s = Skin(); s.part('body', 'hip'); a, b = (s.cut([(0, 120, z), (25, 110, z), (30, 80, z), (0, 60, z)]) for z in (-30, 30)); s.between(a, b, 100, skip=(1,)); s.cap(a[::-1], 100); s.cap(b, 100)
        [s.leg('hoof', (q * 24, 75, 0), (q * 24, 0, 0), start=s.opening(q, [a, b], 1), col=100, labels='leg') for q in (1, -1)]
        self.assertEqual(s.faults(), []); f = s.finish(quiet=True).facts(); self.assertEqual((f['shells'], f['open_edges'], f['bad_edges']), (1, 0, 0))

    def test_a_limb_is_one_closed_skin(self):
        s = Skin(); s.part('a', 1); R = s.limb([((0, 90, 0), 12, 12), ((0, 60, 2), 15, 14), ((0, 40, 0), 8, 8), ((0, 5, 0), 9, 12)], lambda i, k: 100 + k); s.cap(R[0], 100); self.assertEqual(s.faults(), [])
        z = sorted(s.P[i][2] for i in R[2]); self.assertEqual(z[0], -8); self.assertGreater(z[1] - z[0], 2, 'one crest stands out toward the ridge')

    def test_a_limb_is_as_wide_as_you_said(self):
        """Width is what the front sees and depth what the side sees, wherever the ridge lies and however many sides it has."""
        for ridge in ((0, 0, -1), (1, 0, 0), (.6, 0, -.8)):
            for sides in (4, 5, 6, 8):
                s = Skin(); s.part('a', 1); R = s.limb([((40, 90, 0), 9, 20), ((40, 50, 0), 12, 24), ((40, 10, 0), 7, 15)], 100, ridge=ridge, sides=sides)
                for r, (w, d) in zip(R, ((9, 20), (12, 24), (7, 15))): p = np.array([s.P[i] for i in r], float); self.assertLess(np.abs(np.ptp(p, axis=0)[[0, 2]] - (2 * w, 2 * d)).max(), 1.6, (ridge, sides))

    def test_the_other_arm_is_a_mirror(self):
        s = Skin(); s.part('a', 1); [s.limb([((q * 40, 90, 0), 9, 20, 6), ((q * 44, 50, 0), 12, 24), ((q * 46, 10, 0), 7, 15)], lambda i, k: 100 + k, ridge=(q, 0, -.4)) for q in (1, -1)]
        face = lambda i, q: (tuple(sorted((q * s.P[v][0], *s.P[v][1:]) for v in s.F[i])), s.C[i]); n = len(s.F) // 2; self.assertEqual({c for _, c in map(lambda i: face(i, 1), range(n))}, {c for _, c in map(lambda i: face(i, -1), range(n, 2 * n))})
        mid = lambda i, q: (round(q * sum(s.P[v][0] for v in s.F[i]) / 3), s.C[i]); self.assertGreater(len({mid(i, 1) for i in range(n)} & {mid(i, -1) for i in range(n, 2 * n)}), .7 * len({mid(i, 1) for i in range(n)}), 'the paint lies on the same planes left and right')

    def test_a_ledge_and_fewer_sides_leave_no_hole(self):
        s = Skin(); s.part('a', 1); R = s.limb([((20, 90, 0), 12, 14, 7), ((20, 60, 2), 15, 14), ((20, 40, 0), 8, 8, 4), ((20, 5, 0), 7, 7)], lambda i, k: 5000 + i, sides=[8, 6, 4, 4]); s.cap(R[0], 100); self.assertEqual(s.faults(), []); self.assertEqual([len(r) for r in R], [8, 8, 6, 4, 4, 4]); self.assertIn(5000 - 6, s.C)

    def test_ring_says_which_way_is_across(self):
        s = Skin(); wide = lambda a: np.ptp([s.P[i][2] for i in s.ring((0, 50, 0), 30, 10, 12, axis=(1, a, 0), across=(0, 0, 1))]); self.assertEqual((wide(-.1), wide(-1)), (60, 60))

    def test_what_grows_out_of_the_skin_stays_one_piece(self):
        s, _, _ = beast(); a = len(s.F); s.spike((15, 116, 0), (15, 140, 5)); self.assertEqual(len(s.F), a + 2); s.slit((25, 110, 0), (30, 80, 0), 6, 7); self.assertEqual((len(s.F), s.C.count(7)), (a + 6, 2))
        o = s.hole((-28, 100, 0), 5); s.limb([((-36, 108, 0), 5, 5), ((-50, 130, 0), 3, 3)], 9, start=o); self.assertEqual(s.faults(), []); f = s.finish(quiet=True).facts(); self.assertEqual((f['shells'], f['open_edges'], f['bad_edges']), (1, 0, 0))

    def test_knit_breaks_the_lattice_and_keeps_the_form(self):
        from osrskit.check import hand
        s = Skin(); s.glow('body', 0); s.part('b', 1); A = [s.cut([(0, 60, z), (20, 50, z), (26, 30, z), (12, 6, z), (0, 2, z)]) for z in range(0, 200, 25)]; [s.between(a, b, 5000 if i < 5 else 6000) for i, (a, b) in enumerate(zip(A, A[1:]))]; s.cap(A[0], 5000); s.cap(A[-1], 6000)
        before = s.finish(quiet=True); saved = s.knit('b', 1.5); m = s.finish(quiet=True); self.assertGreater(saved, 20); self.assertEqual(s.faults()[:1] if 'belong' not in ''.join(s.faults()) else [], []); f = m.facts(); self.assertEqual((f['open_edges'], f['bad_edges']), (0, 0)); self.assertEqual(len(m.d['face_skins']), len(m.F)); self.assertTrue(all(m.d['face_skins']))
        self.assertEqual((np.ptp(m.V, axis=0) == np.ptp(before.V, axis=0)).all(), True); self.assertLess(hand(m)['ringed'], hand(before)['ringed']); P = {tuple(v) for v in m.V[np.unique(m.F)].tolist()}; self.assertEqual(P, {(-x, y, z) for x, y, z in P}, 'both sides alike'); self.assertEqual({5000, 6000}, set(m.C.tolist()))

    def test_a_coursed_wall_meets_its_neighbour(self):
        from osrskit.scenery import Piece
        p = Piece(); p.part('foot'); p.coursed(0, 232, 6, 2, [100, 104, 108], 90); p.part('post'); p.board((-50, 0, 0), (10, 200, 10), 50); m = p.finish(quiet=True); V, P = m.V, np.array(m.d['priorities']); C = m.C
        self.assertEqual((V[:, 2].min(), V[:, 2].max()), (-64, 64)); self.assertTrue((P[C == 90] == 0).all() and (P[C != 90] == 1).all(), 'the core lies under all else')
        c = V[m.F].mean(1); w = C != 90; ends = [sorted({(round(-V[f][:, 1].mean() / 39), int(x)) for f, x, y in zip(m.F, C, w) if y and x != 50 and (V[f][:, 2] == z).sum() == 2}) for z in (-64, 64)]
        self.assertEqual({k for _, k in ends[0]}, {k for _, k in ends[1]}, 'a block that runs over the edge keeps its paint'); self.assertLess(len(m.F), 460)

    def test_a_lair_is_cut_into_pieces_that_meet(self):
        from osrskit.lair import Lair, at
        with tempfile.TemporaryDirectory() as d:
            L = Lair(21, lambda x, y: 128 if x * x + y * y < 60 else 0, out=d); p = L.piece()
            for a in range(0, 360, 15):
                for r in (3, 8): p.plate([at(a, r, 128), at(a + 14, r, 128), at(a + 14, r + 1, 128), at(a, r + 1, 128)], 9, 100)
            n = len(p.F); L.scatter(p, 'floor', cell=4); q = L.piece(); q.stone((0, 0, 1400), (0, 300, 1400), 90, 90, up=(0, 0, -1)); L.put(q, 'post', rots=(0, 1, 2, 3))
            back = []
            for w in L.rows:
                m = Model.load(Path(w['use']) / 'model.bin')
                if 'floor' in w['use']:                                                     # every stone lies where it was drawn, seen from above
                    x, y = w['at']; V = m.V + ((x + .5 - 10.5) * 128, 0, (y + .5 - 10.5) * 128); back.append(len(m.F)); r = np.hypot(V[:, 0], V[:, 2]) / 128
                    self.assertTrue(((r > 2.8) & (r < 9.2)).all()); f = m.F; k = np.cross(m.V[f[:, 1]] - m.V[f[:, 0]], m.V[f[:, 2]] - m.V[f[:, 0]])[:, 1]; self.assertGreater((np.abs(k) > 1000).sum(), 0); self.assertEqual(len(set(np.sign(k[np.abs(k) > 1000]))), 1)
            g = Rig('lid'); g.joint('lid', None, (0, 200, 1500)); g.clip('open', 6, {0: {'lid.scale': (1, 1, 1)}, 3: {'lid.scale': (1, .2, .2)}}, hold=3, loop_frames=1); f = L.flow(); f.part('lid', 'lid'); f.plate([(-50, 150, 1500), (50, 150, 1500), (50, 200, 1500), (-50, 200, 1500)], 8, 100, out=(0, 0, -1))
            L.put(f, 'eye', rig=g, idle=None, states={'open': 'open'}); from osrskit.scenery import variants; still, opened = [a for _, a in variants(Path(d) / 'eye')]; self.assertEqual(still.d['clips'], {}); self.assertEqual(sum(opened.clip('idle')['lengths']), 6)          # a state that plays a clip, a rest that plays none
            self.assertEqual(sum(back), n); starts = [tuple(w['at']) for w in L.rows]; self.assertEqual(len(starts), len(set(starts)))
    def test_strokes_are_small_and_even_on_both_sides(self):
        s = Skin(); s.part('b', 1); A = [s.cut([(0, 60, z), (20, 50, z), (26, 30, z), (12, 6, z), (0, 2, z)]) for z in range(0, 200, 25)]; [s.between(a, b, 5000, turn=0) for a, b in zip(A, A[1:])]; n = s.grain('b', share=.4, step=4)
        self.assertGreater(n, 10); self.assertLessEqual({abs(c - 5000) for c in s.C}, {0, 4})

    def test_shoulder_shares_the_turn_and_a_lamp_hangs_straight(self):
        from osrskit.rig import Rig, rot
        R = Rig('x'); R.joint('chest', None, (0, 100, 0)); R.joint('S', 'chest', (20, 100, 0)); R.joint('U', 'S', (20, 100, 0)); R.joint('lamp', 'chest', (0, 140, 30))
        p = {'U': (0, 0, 80), 'chest': (40, 25, 10)}; R.share(p, 'U', 'S'); self.assertAlmostEqual(np.degrees(np.arccos((np.trace(rot(*p['S'])) - 1) / 2)), 40, 3)
        at = R.world(p, 'lamp'); R.plumb(p, 'lamp', (5, 0, 0)); self.assertLess(np.abs(R.world(p, 'lamp') - at).max(), 1e-6); up = R.frame(p, 'lamp')[0] @ [0, 1, 0]; self.assertAlmostEqual(np.degrees(np.arccos(up[1])), 5, 3)

    def test_a_club_points_where_it_should_and_a_bell_has_a_lip(self):
        from osrskit.rig import Rig
        R = Rig('x'); R.joint('chest', None, (0, 100, 0)); R.joint('club', 'chest', (30, 80, -10)); p = {'chest': (20, 40, 10)}
        for want in ((0, 1, 0), (1, .2, -1), (0, -1, 0)): R.aim(p, 'club', (0, -1, 0), want); self.assertLess(np.abs(R.frame(p, 'club')[0] @ [0, -1, 0] - np.array(want) / np.linalg.norm(want)).max(), 1e-6)
        s = Skin(); s.part('bell', 1); s.bridge(s.ring((0, 50, 0), 30, 30, 8), s.ring((0, 50, 0), 24, 24, 8), 100); self.assertEqual(len(s.F), 16)

    def test_halving_is_whole_and_leaves_what_it_is_told(self):
        s, _, _ = beast(); s.shadow(50, 90); of = lambda part: [(f, c) for f, c, p in zip(s.F, s.C, s.part_of) if p == part]; disc = of('shadow')
        longest = lambda: max(np.linalg.norm(np.subtract(s.P[f[k]], s.P[f[k - 1]])) for f, p in zip(s.F, s.part_of) for k in range(3) if p == 'body'); was, n = longest(), len(s.F); added = s.halve(40)
        self.assertGreater(added, 0); self.assertEqual(len(s.F), n + added); self.assertEqual(s.faults(), []); self.assertEqual(of('shadow'), disc); self.assertLess(longest(), was)
        f = s.finish(quiet=True).facts(); self.assertEqual((f['shells'], f['open_edges'], f['bad_edges']), (1, 0, 0))
        s, _, _ = beast(); body = of('body'); self.assertGreater(s.halve(20, spare=('body',)), 0); self.assertEqual(of('body'), body); self.assertEqual(s.faults(), [])

    def test_zoom_and_places_say_what_they_take(self):
        from osrskit.look import place
        from osrskit.options import split
        with self.assertRaisesRegex(SystemExit, 'from 1 to 8'): split(['x', '--zoom', '9'], ('zoom',))
        self.assertEqual(split(['x', '--zoom=2.5'], ('zoom',))[1], {'zoom': '2.5'}); self.assertEqual(place('3028,3217,0'), (3028, 3217, 0)); self.assertEqual(len(place('grass')), 3)
        with self.assertRaisesRegex(SystemExit, 'arena.*quay'): place('moor')

    def test_a_bare_model_is_a_blockout(self):
        from osrskit import bare as B
        s, _, _ = beast(); s.shadow(50, 90); [s.halve(10) for _ in range(2)]; s.C = [(i % 7) * 100 for i in range(len(s.F))]; m = s.finish(quiet=True); self.assertGreater(int(m.solid().sum()), B.FACES * 2)
        b = B.bare(m, m.V + (0, -12, 0)); self.assertLessEqual(len(b.F), B.FACES * 1.05); self.assertLessEqual(len(set(b.C.tolist())), 3); self.assertEqual(int(b.V[:, 1].max()), 0, 'it stands on the floor'); self.assertTrue(b.solid().all(), 'no disc')

    def test_a_fold_is_named_with_its_joint_and_key(self):
        from osrskit import check
        s, r, _ = beast(); r.pins(s); m = s.finish(r.numbers(), quiet=True); r.clip('kneel', 9, {0: {}, 3: {'F11': (170, 0, 0)}, 6: {}}, ease='hold')
        with tempfile.TemporaryDirectory() as t: r.write(t); got = check.motion(m, read_clip(Path(t) / 'kneel'))
        at = got['folded_at']; self.assertGreater(got['folded_over'], 0); self.assertGreater(at['key'], 0); self.assertTrue(any(r.numbers()['F11'] in labels for labels, _ in at['labels']), at)

    def test_a_fold_that_cannot_be_seen_is_not_counted(self):
        """The same closing knee: on large faces it counts, on splinters it does not."""
        from osrskit import check
        got = []
        for size in (1, .12):
            s, r, _ = beast(); s.P = [tuple(int(round(v * size)) for v in p) for p in s.P]; [j.__setitem__('at', tuple(np.array(j['at']) * size)) for j in r.J.values() if 'at' in j]; m = s.finish({n: i + 1 for i, n in enumerate(dict.fromkeys(s.L))}, quiet=True); F = m.F; V = m.V.astype(float); q = V.copy(); up = V[:, 1] > -30 * size
            q[up, 2] = 2 * V[up, 2].mean() - q[up, 2]; q[up, 1] = -60 * size - q[up, 1]; class_ = type('M', (), dict(F=m.F, V=m.V, L=m.L, solid=m.solid, posed=lambda self, f, b: q.astype(int)))(); got.append(check.motion(class_, dict(frames=[(None, None)], lengths=[1])))
        self.assertGreater(got[0]['folded_over'], 0); self.assertEqual(got[1]['folded_over'], 0)

    def test_a_company_is_dealt_like_cards(self):
        from osrskit import kinds as K
        from collections import Counter
        pool = {'a': [1, 2], 'b': [3], 'c': [4], 'd': [5], 'e': [6], 'f': [7, 8]}; D = K.deal(pool, range(1, 25), 'x'); fam = {w: f for f, W in pool.items() for w in W}; n = Counter(w for _, pick, _, _ in D for w in pick)
        self.assertLessEqual(max(n.values()) - min(n.values()), 1, 'every real one as often as every other'); self.assertEqual(D[:3], K.deal(pool, range(1, 4), 'x'), 'the same seeds, the same sheets')
        for _, pick, at, c in D: self.assertEqual(len({fam[w] for w in pick + [c]}), 4, 'two of one family'); self.assertIn(at, range(4))

    def test_words_are_exchanged_and_nothing_else(self):
        from osrskit import kinds as K
        a, b, c = K.reworded([dict(text='<col=ff0000>Health</col>: 34 / 60'), dict(text='HEALTH'), dict(model=5)])
        self.assertRegex(a['text'], r'^<col=ff0000>[A-Z][a-z]+</col>: 34 / 60$'); self.assertNotIn('Health', a['text']); self.assertEqual(b['text'].lower(), a['text'][12:].split('<')[0].lower()); self.assertEqual(c, dict(model=5))

    def test_every_company_is_large_enough(self):
        from osrskit import kinds as K
        self.assertEqual(set(K.OF), set(K.KINDS)); self.assertLessEqual(set(K.OF.values()), set(K.COMPANY))
        for name, pool in K.COMPANY.items(): self.assertGreaterEqual(len(pool), 5, name); K.deal(pool, range(1, 9), name)

    def test_a_leg_that_cannot_reach_is_named(self):
        """Too far on the floor: a FAULT with leg and clip. A paw in the air may be aimed anywhere. The wrong sign of `bend` is told from the way the leg rests."""
        import contextlib, io
        def said(to, bend, mid=8):
            r = Rig('t'); r.joint('hip', None, (0, 100, 0)); r.joint('a', 'hip', (10, 90, 0)); r.joint('b', 'a', (10, 48, mid)); r.joint('c', 'b', (10, 8, 0)); p = {}; r.plant(p, ('a', 'b', 'c'), (10, 0, 0), to, bend); r.clip('stamp', 10, {0: p, 9: p}); o = io.StringIO()
            with contextlib.redirect_stdout(o): r.limbs()
            return o.getvalue()
        self.assertEqual(said((10, 0, 4), 1), ''); self.assertRegex(said((10, 0, 120), 1), 'FAULT leg a: asked in stamp'); self.assertEqual(said((10, 90, 140), 1), ''); self.assertRegex(said((10, 0, 4), -1), r'FAULT leg a: b points backward .*bend=1'); self.assertRegex(said((10, 0, 120), 1, 1), 'BENT')

    def test_the_page_of_calls_is_whole(self):
        """Every name on it is in the code; what a film may say is what the renderer reads."""
        from osrskit import calls, stage
        t = calls.page(); [self.assertIn(w, t) for w in ('R.plant(', 'cast(rig', 's.limb(', 'f.disc(', 'aspot ACTOR')]
        src = KIT.parents[1] / 'tools/client-build/rust-client/examples/stage.rs'
        if src.exists(): rs = src.read_text(encoding='utf8'); self.assertEqual([l.split()[0] for l in stage.LINES.strip().splitlines() if f'"{l.split()[0]}" =>' not in rs], [])

    def test_nothing_of_the_kit_empties_the_scratch_folder(self):
        """The game's cache may lie in it: doctor says so, tidy leaves it, and whatever it does not know."""
        import time; from unittest import mock
        with tempfile.TemporaryDirectory() as t:
            t = Path(t); real = config.path
            for f in ('cache239/main_file_cache.dat2', 'overlays/abc/done', 'overlays/new/done', 'cells/x.png', 'shot_1/scene.txt', 'mine/notes.md', 'lineup4_2.npz'): (t / f).parent.mkdir(parents=True, exist_ok=True); (t / f).write_text('x')
            old = time.time() - 7200; [os.utime(p, (old, old)) for p in [*t.rglob('*')] if 'new' not in p.parts]
            with mock.patch.object(config, 'path', lambda k: t if k == 'scratch' else t / 'cache239' if k == 'cache239' else real(k)): self.assertEqual([k for k, _ in config.inside()], ['cache239']); config.tidy()
            self.assertEqual(sorted(p.relative_to(t).as_posix() for p in t.rglob('*') if p.is_file()), ['cache239/main_file_cache.dat2', 'lineup4_2.npz', 'mine/notes.md', 'overlays/new/done'])

    def test_a_frozen_copy_stays_as_it_was(self):
        import subprocess
        subprocess.run([sys.executable, '-c', 'import osrskit.options'], cwd=KIT, env={k: v for k, v in os.environ.items() if k != 'PYTHONDONTWRITEBYTECODE'}, check=True); self.assertFalse(list((KIT / 'osrskit').glob('__pycache__/__init__*')))

    def test_a_folder_says_whether_it_is_a_lair(self):
        import json; from unittest import mock; from osrskit import cli, kinds, lineup
        with tempfile.TemporaryDirectory() as t, mock.patch.object(kinds, 'line') as lair, mock.patch.object(lineup, 'make') as room:
            f = Path(t) / 'ensemble.json'; f.write_text(json.dumps(dict(land='land.py', pieces=[]))); cli.main(['lineup', t, 'x']); self.assertEqual(lair.call_args[0][5], 'lair'); room.assert_not_called()
            f.write_text(json.dumps(dict(land='land.py', walls=dict(use=1), pieces=[]))); cli.main(['lineup', t, 'x']); room.assert_called_once()

    def test_he_changes_with_a_clip_of_his_own(self):
        """fight.json "half": played once between two attacks, striking nobody; without it the fight is as it was; a film's moments are found."""
        import copy, shutil; from osrskit import encounter as N, fightfilm as Q
        tick = lambda n, do, **k: dict(tick=n, do=do, **k)
        f = dict(name='Two', idea='', boss=dict(size=3, level=50, hitpoints=100, forms=[{'from': 1, 'npc': 50300}, {'from': .5, 'npc': 50301}], clips={n: dict(seq=i, cycles=60) for i, n in enumerate(('hit', 'bristle', 'death'), 1)}, death='death'), order=['hit'], rest=2, respawn=20, death=dict(ticks=4), graphics={},
                 place=dict(spawn=[20, 20], arrive=[22, 15], leave=[22, 10], stands=[[20, 20]], floor=dict(middle=[21, 21], radius=9)), attacks=dict(hit=dict(style='melee', max=9, pray='melee', answered=0, who='one', tell='', ticks=5, timeline=[tick(0, 'anim', clip='hit'), tick(4, 'damage', where='target')])))
        self.assertEqual(N.lacks(f), []); self.assertEqual(N.idle_clips(f), ['bristle']); g = copy.deepcopy(f); g['half'] = dict(clip='bristle', ticks=3); self.assertEqual(N.lacks(g), []); self.assertEqual(N.idle_clips(g), []); g['half']['ticks'] = 1; self.assertEqual([p for p, _ in N.lacks(g)], ['half.ticks']); g['half']['ticks'] = 3
        if not shutil.which('node'): self.skipTest('no node')
        a, b = Q.record(f, 'wrong', False)['rows'], Q.record(g, 'wrong', False)['rows']; plays = lambda R: [r['c'] for r in R if r['do'] == 'anim' and r.get('seq') == 2]
        self.assertEqual(plays(a), []); self.assertEqual(len(plays(b)), 1); form = next(r['c'] for r in b if r['do'] == 'form'); self.assertEqual(plays(b)[0], form); self.assertFalse([r for r in b if r['do'] == 'hit' and r['who'] == 'p' and form <= r['c'] < form + 90])
        self.assertTrue([r for r in b if r['do'] == 'hit' and r['who'] == 'p' and r['damage']]); self.assertFalse([r for r in Q.record(g, 'right', False)['rows'] if r['do'] == 'hit' and r['who'] == 'p' and r['damage']]); m = Q.moments(dict(rows=b), [(0, 50300), (form, 50301)], b[-1]['c']); self.assertIn(form + 45, m); self.assertGreaterEqual(len(m), 6)

    def test_his_second_half_waits_for_a_hand(self):
        """fight.json "half": {"hand": ..}: his health stops just above the half until the visitor does it; then he changes, "wears" ticks after the clip has begun; `lacks` names what is not said."""
        import copy, shutil; from osrskit import encounter as N, fightfilm as Q
        tick = lambda n, do, **k: dict(tick=n, do=do, **k)
        f = dict(name='Two', idea='', boss=dict(size=3, level=50, hitpoints=100, forms=[{'from': 1, 'npc': 50300}, {'from': .5, 'npc': 50301}], clips={n: dict(seq=i, cycles=60) for i, n in enumerate(('hit', 'bristle', 'death'), 1)}, death='death'), order=['hit'], rest=2, respawn=20, death=dict(ticks=4), graphics={},
                 place=dict(spawn=[20, 20], arrive=[22, 15], leave=[22, 10], stands=[[20, 20]], floor=dict(middle=[21, 21], radius=9)), attacks=dict(hit=dict(style='melee', max=9, pray='melee', answered=0, who='one', tell='', ticks=5, timeline=[tick(0, 'anim', clip='hit'), tick(4, 'damage', where='target')])),
                 half=dict(clip='bristle', ticks=3, wears=2, hand=dict(on=700, seq=99, at=[26, 24], ticks=2, tell='It closes again.')))
        self.assertEqual(N.lacks(f), []); g = copy.deepcopy(f); del g['half']['hand']['at'], g['half']['hand']['tell']; self.assertEqual([p for p, _ in N.lacks(g)], ['half.hand.at', 'half.hand.tell'])
        if not shutil.which('node'): self.skipTest('no node')
        for how in ('right', 'wrong'):
            R = Q.record(f, how, False)['rows']; does = next(r['c'] for r in R if r['do'] == 'anim' and r['who'] == 'p' and r['seq'] == 99); clip = [r['c'] for r in R if r['do'] == 'anim' and r['who'] == 'n' and r['seq'] == 2]; form = next(r['c'] for r in R if r['do'] == 'form')
            self.assertEqual(clip, [does + 60]); self.assertEqual(form, clip[0] + 60); self.assertTrue([r for r in R if r['do'] == 'say' and r['text'] == 'It closes again.' and r['c'] < does]); self.assertEqual({r['left'] for r in R if r['do'] == 'health' and r['who'] == 'n' and 0 < r['c'] < does}, {51})

    def test_nobody_kills_him_before_the_hand(self):
        """fight.json "half": {"hand": ..} with two visitors: whatever they strike in one tick, he dies in his second form only; "arrow" hangs over the thing for both until one does it; he turns to whoever does it, also from beyond the floor; and the next fight begins anew."""
        import json, shutil, subprocess
        if not shutil.which('node'): self.skipTest('no node')
        tick = lambda n, do, **k: dict(tick=n, do=do, **k)
        f = dict(name='Two', idea='', key='two', boss=dict(size=3, level=50, hitpoints=100, forms=[{'from': 1, 'npc': 50300}, {'from': .5, 'npc': 50301}], clips={n: dict(seq=i, cycles=60) for i, n in enumerate(('hit', 'bristle', 'death'), 1)}, death='death'), order=['hit'], rest=2, respawn=20, death=dict(ticks=4), graphics={},
                 place=dict(spawn=[20, 20], arrive=[22, 15], leave=[22, 10], stands=[[20, 20]], floor=dict(middle=[21, 21], radius=9)), attacks=dict(hit=dict(style='melee', max=9, pray='melee', answered=0, who='one', tell='', ticks=5, timeline=[tick(0, 'anim', clip='hit'), tick(4, 'damage', where='target')])),
                 half=dict(clip='bristle', ticks=3, hand=dict(on=700, seq=99, at=[27, 27], face=[27, 28], ticks=2, tell='It closes again.', early='Not yet!', arrow=100)))
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / 'f.json').write_text(json.dumps(f)); r = subprocess.run(['node', str(KIT / 'tests/hand.cjs'), str(Path(t) / 'f.json')], capture_output=True, text=True); o = json.loads(r.stdout)
        self.assertEqual(o, dict(early='Not yet!', killed=False, left=51, arrows=[True, True], told=2, looks='B', cleared=[False, False], face=[60, 60], form=50301, after=50, anew=[100, -1], again=51, alone=[50301, 50, False], dies=True), r.stderr)

    def test_he_gets_up_in_the_body_he_lay_in(self):
        """fight.json "asleep": {"wears": n}: the creature he slept as gets up, and n ticks later he is himself; not later than his first blow."""
        import json, shutil; from osrskit import encounter as N, fightfilm as Q
        if not shutil.which('node'): self.skipTest('no node')
        tick = lambda n, do, **k: dict(tick=n, do=do, **k)
        f = dict(name='Two', idea='', boss=dict(size=3, level=50, hitpoints=100, forms=[{'from': 1, 'npc': 50300}], clips={n: dict(seq=i, cycles=60) for i, n in enumerate(('hit', 'rise', 'death'), 1)}, death='death'), order=['hit'], rest=2, respawn=20, death=dict(ticks=4), graphics={},
                 place=dict(spawn=[20, 20], arrive=[22, 15], leave=[22, 10], stands=[[20, 20]], floor=dict(middle=[21, 21], radius=9)), attacks=dict(hit=dict(style='melee', max=9, pray='melee', answered=0, who='one', tell='', ticks=5, timeline=[tick(0, 'anim', clip='hit'), tick(4, 'damage', where='target')])),
                 asleep=dict(npc=50302, wears=4, ticks=5, clear=2, face=[21, 14], timeline=[tick(0, 'anim', clip='rise')]))
        self.assertEqual(N.lacks(f), []); g = json.loads(json.dumps(f)); g['asleep']['wears'] = 6; self.assertEqual([p for p, _ in N.lacks(g)], ['asleep.wears'])
        R = Q.record(f, 'right', False)['rows']; up = next(r['c'] for r in R if r['do'] == 'anim' and r.get('seq') == 2); own = next(r['c'] for r in R if r['do'] == 'form' and r['c'] >= up); hit = next(r['c'] for r in R if r['do'] == 'anim' and r.get('seq') == 1); self.assertEqual(own, up + 120); self.assertGreater(hit, own)

    def test_he_is_let_finish_his_tea(self):
        """fight.json "asleep": {"peace": {"ticks", "say"}}: so long after he is woken nobody can strike him, and whoever tries reads why, not at every tick."""
        import json, shutil, subprocess; from osrskit import encounter as N
        if not shutil.which('node'): self.skipTest('no node')
        tick = lambda n, do, **k: dict(tick=n, do=do, **k)
        f = dict(name='Two', idea='', key='two', boss=dict(size=3, level=50, hitpoints=100, forms=[{'from': 1, 'npc': 50300}, {'from': .5, 'npc': 50301}], clips={n: dict(seq=i, cycles=60) for i, n in enumerate(('hit', 'bristle', 'death'), 1)}, death='death'), order=['hit'], rest=2, respawn=20, death=dict(ticks=4), graphics={},
                 place=dict(spawn=[20, 20], arrive=[22, 15], leave=[22, 10], stands=[[20, 20]], floor=dict(middle=[21, 21], radius=9)), attacks=dict(hit=dict(style='melee', max=9, pray='melee', answered=0, who='one', tell='', ticks=5, timeline=[tick(0, 'anim', clip='hit'), tick(4, 'damage', where='target')])),
                 asleep=dict(npc=50302, ticks=8, clear=2, face=[21, 14], act=dict(seq=88, ticks=2, on=600), peace=dict(ticks=6, say='Let him finish his tea.'), timeline=[]), half=dict(clip='bristle', ticks=3, hand=dict(on=700, seq=99, at=[27, 27], face=[27, 28], ticks=2, tell='It closes again.')))
        self.assertEqual(N.lacks(f), []); g = json.loads(json.dumps(f)); del g['asleep']['peace']['say']; self.assertEqual([p for p, _ in N.lacks(g)], ['asleep.peace'])
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / 'f.json').write_text(json.dumps(f)); r = subprocess.run(['node', str(KIT / 'tests/hand.cjs'), str(Path(t) / 'f.json')], capture_output=True, text=True); o = json.loads(r.stdout or '{}')
        self.assertEqual(o, dict(woken=-1, first=[False, False], still=False, then=True, told=1), r.stderr)

    def test_what_is_done_by_hand_has_a_place(self):
        """fight.json "asleep": {"act": {"on", "at", "face"}} and "half": {"hand": {"at", "face"}}: the visitor goes to that tile and looks that way before they do it, and comes round to the front afterwards; without "at" they do it from where they stand."""
        import copy, shutil; from osrskit import encounter as N, fightfilm as Q
        if not shutil.which('node'): self.skipTest('no node')
        tick = lambda n, do, **k: dict(tick=n, do=do, **k)
        f = dict(name='Two', idea='', boss=dict(size=3, level=50, hitpoints=100, forms=[{'from': 1, 'npc': 50300}, {'from': .5, 'npc': 50301}], clips={n: dict(seq=i, cycles=60) for i, n in enumerate(('hit', 'bristle', 'death'), 1)}, death='death'), order=['hit'], rest=2, respawn=20, death=dict(ticks=4), graphics={},
                 place=dict(spawn=[20, 20], arrive=[21, 14], leave=[22, 10], stands=[[20, 20]], floor=dict(middle=[21, 21], radius=9)), attacks=dict(hit=dict(style='melee', max=9, pray='melee', answered=0, who='one', tell='', ticks=5, timeline=[tick(0, 'anim', clip='hit'), tick(4, 'damage', where='target')])),
                 asleep=dict(npc=50302, ticks=3, clear=2, face=[21, 14], act=dict(seq=88, ticks=2, on=600, at=[21, 26], face=[21, 28]), timeline=[]), half=dict(clip='bristle', ticks=3, hand=dict(on=700, seq=99, at=[27, 24], face=[29, 24], ticks=2, tell='It closes again.')))
        self.assertEqual(N.lacks(f), [])

        def does(f, seq):          # where they stand, and which way they look, as they do it
            at, angle = f['place']['arrive'], None
            for r in Q.record(f, 'right', False)['rows']:
                if r.get('who') != 'p': continue
                if r['do'] == 'step': at = r['at']
                if r['do'] == 'face': angle = r['angle']
                if r['do'] == 'anim' and r['seq'] == seq: return at, angle
        self.assertEqual(does(f, 88), ([21, 26], 1024)); self.assertEqual(does(f, 99), ([27, 24], 1536)); g = copy.deepcopy(f); del g['asleep']['act']['at']; self.assertNotEqual(does(g, 88)[0], [21, 26])
        R = [r for r in Q.record(f, 'right', False)['rows'] if r['do'] == 'step' and r['who'] == 'p']; k = next(i for i, r in enumerate(R) if r['at'] == [21, 26]); self.assertTrue(any(r['at'][1] < 21 for r in R[k:k + 9]), 'he is seen from behind for the whole film')

    def test_a_cloth_over_two_joints_keeps_both_sides(self):
        """Two faces laid back to back by hand can end up looking the same way: `faults` says so. `sheet` with a label for every corner bends and keeps both."""
        from osrskit.sculpt import Skin; from osrskit.colour import hsl
        A, B = [(0, 0, 0), (10, 0, 2), (12, 10, 0), (0, 11, 3)], ['chest', 'chest', 'belly', 'belly']; s = Skin(); s.part('cloth'); s.sheet(A, hsl(8, 1, 90), hsl(8, 1, 60), labels=B); self.assertEqual({s.L[v] for f in s.F for v in f}, {'chest', 'belly'}); self.assertFalse([q for q in s.faults() if 'both sides' in q])
        m = s.finish(quiet=True); V = m.V.astype(float); n = [np.cross(V[b] - V[a], V[c] - V[a]) for a, b, c in m.F]; self.assertEqual(sorted(int(np.sign(q[2])) for q in n), [-1, -1, 1, 1])
        with self.assertRaises(AssertionError): s.sheet(A, 5, labels=B[:3])
        rnd, named = np.random.default_rng(3), 0          # by hand: what comes of it hangs on the last digit, so many are tried, and the fault must be named exactly when the finished model has lost a side
        for _ in range(60):
            q = [tuple(p) for p in rnd.uniform(-50, 50, (3, 3)).round(3).tolist()]; s = Skin(); s.part('rag'); [s.tri(*[s.v(*p, new=True) for p in w], 5) for w in (q, q[::-1])]
            m = s.finish(quiet=True); V = m.V.astype(float); n = [np.cross(V[b] - V[a], V[c] - V[a]) for a, b, c in m.F]; said = any('both sides' in w for w in s.faults()); self.assertEqual(said, bool(n[0] @ n[1] > 0)); named += said
        self.assertTrue(0 < named < 60, named)

    def test_a_form_has_graphics_of_its_own(self):
        """"forms": [.., {"graphics": {"gob": "gob-low"}}]: the other graphic while he wears that form, on the ground, on the visitor, in the air, turned and in a field; an attack that began before ends as it began; a file without it draws as ever."""
        import copy, shutil; from osrskit import encounter as N, fightfilm as Q
        tick = lambda n, do, **k: dict(tick=n, do=do, **k); ids = dict(mark=(7, 17), gob=(8, 18), hit=(9, 19), seep=(10, 20), arrow=(30, 40), same=(11, 11)); turned = lambda n: dict(id=n, turned=[n, n + 1, n + 2, n + 3])
        rows = [tick(0, 'anim', clip='hit'), tick(0, 'mark', **{'as': 'T'}), tick(0, 'graphic', graphic='mark', at='T'), tick(0, 'graphic', graphic='arrow', at='T'), tick(1, 'graphic', graphic='same', at='boss'), tick(1, 'graphic', graphic=['seep'], at=dict(field=[[0, 0], [1, 0]], of='T')),
                tick(2, 'projectile', graphic='gob', up=200, to_up=80, ahead=60, flight=20), tick(3, 'graphic', graphic='hit', at='target'), tick(4, 'damage', where='target')]
        f = dict(name='Two', idea='', boss=dict(size=3, level=50, hitpoints=100, forms=[{'from': 1, 'npc': 50300}, {'from': .5, 'npc': 50301}], clips={n: dict(seq=i, cycles=60) for i, n in enumerate(('hit', 'death'), 1)}, death='death'), order=['hit'], rest=2, respawn=20, death=dict(ticks=4),
                 graphics={**{n: turned(a) if n == 'arrow' else dict(id=a) for n, (a, _) in ids.items()}, **{n + '-low': turned(b) if n == 'arrow' else dict(id=b) for n, (_, b) in ids.items() if n != 'same'}},
                 place=dict(spawn=[20, 20], arrive=[22, 15], leave=[22, 10], stands=[[20, 20]], floor=dict(middle=[21, 21], radius=9)), attacks=dict(hit=dict(style='magic', max=9, pray='magic', answered=0, who='one', tell='', ticks=5, timeline=rows)))
        g = copy.deepcopy(f); g['boss']['forms'][1]['graphics'] = {n: n + '-low' for n in ids if n != 'same'}; self.assertEqual((N.lacks(f), N.lacks(g)), ([], [])); bad = copy.deepcopy(g); bad['boss']['forms'][1]['graphics'].update(gob='nowhere'); self.assertEqual([p for p, _ in N.lacks(bad)], ['boss.forms.1.graphics.gob'])
        if not shutil.which('node'): self.skipTest('no node')
        a, b = (Q.record(q, 'wrong', False)['rows'] for q in (f, g)); form = next(r['c'] for r in b if r['do'] == 'form'); seen = lambda R, late: {r['spot'] for r in R if 'spot' in r and (r['c'] >= form) == late}
        first, second = ({v[i] for n, v in ids.items() if n != 'arrow'} for i in (0, 1)); self.assertTrue(first <= seen(b, False)); self.assertFalse(seen(b, False) & (second - first)); self.assertTrue(second <= seen(b, True)); self.assertFalse(seen(b, True) & (first - second)); self.assertEqual({n // 10 for n in seen(b, False) if n >= 30}, {3}); self.assertEqual({n // 10 for n in seen(b, True) if n >= 30}, {4})
        plain = lambda R: [{k: v for k, v in r.items() if k != 'spot'} for r in R]; self.assertEqual(plain(a), plain(b)); self.assertFalse((seen(a, False) | seen(a, True)) & (second - first))

    def test_he_turns_before_he_strikes(self):
        """"place": {"walks", "turns"}: no attack begins within two ticks of a step of his; without "turns" it may, as ever."""
        import copy, shutil; from osrskit import encounter as N, fightfilm as Q
        tick = lambda n, do, **k: dict(tick=n, do=do, **k)
        f = dict(name='Walker', idea='', boss=dict(size=3, level=50, hitpoints=100, forms=[{'from': 1, 'npc': 50300}], clips={n: dict(seq=i, cycles=60) for i, n in enumerate(('hit', 'death'), 1)}, death='death'), order=['hit'], rest=2, respawn=20, death=dict(ticks=4), graphics={},
                 place=dict(spawn=[20, 20], arrive=[26, 12], leave=[26, 10], stands=[[x, y] for x in range(14, 28) for y in range(14, 28)], floor=dict(middle=[21, 21], radius=12), walks=True), attacks=dict(hit=dict(style='melee', max=9, pray='melee', answered=0, who='one', tell='', reach=1, ticks=5, timeline=[tick(0, 'anim', clip='hit'), tick(4, 'damage', where='target')])))
        g = copy.deepcopy(f); g['place']['turns'] = True; self.assertEqual((N.lacks(f), N.lacks(g)), ([], []))
        if not shutil.which('node'): self.skipTest('no node')
        def least(q): R = Q.record(q, 'right', False)['rows']; steps = [r['c'] for r in R if r['do'] == 'step' and r['who'] == 'n']; begun = [r['c'] for r in R if r['do'] == 'attack']; self.assertTrue(steps and begun); return min(min((b - s for s in steps if s <= b), default=999) for b in begun)
        self.assertLess(least(f), 90); self.assertGreaterEqual(least(g), 90)

    def test_a_failed_build_is_not_taken_for_a_good_one(self):
        """What the last good build made stays, but it is marked: every load says so, export refuses; the next build that goes through takes the mark away. A skeleton that is refused leaves no old clips."""
        import contextlib, io, json; from osrskit import export as X; from osrskit.asset import Asset, stale_build
        with tempfile.TemporaryDirectory() as t:
            t = Path(t); (t / 'asset.json').write_text(json.dumps(dict(name='b', build='build.py', models=['model.bin'], clips={}, kind='gear'))); (t / 'build.py').write_text('raise ValueError("293 groups")'); o = io.StringIO()
            with contextlib.redirect_stdout(o), self.assertRaisesRegex(SystemExit, 'BUILD FAILED.*293 groups'): Asset(t).build()
            self.assertIn('293 groups', stale_build(t))
            with contextlib.redirect_stdout(o): Asset(t)
            self.assertIn('OLD: the last build', o.getvalue()); self.assertRaisesRegex(SystemExit, 'FAILED', X.main, str(t), str(t / 'out')); (t / 'build.py').write_text('print(1)')
            with contextlib.redirect_stdout(o): Asset(t).build()
            self.assertIsNone(stale_build(t)); r = Rig('t'); r.joint('hip', None, (0, 9, 0)); r.clip('stamp', 6, {0: {}, 3: {'hip': (5, 0, 0)}}); (t / 'clips/stamp').mkdir(parents=True); (t / 'clips/stamp/seq.dat').write_bytes(b'old'); r._skeleton = lambda *a: 'too many groups'
            with contextlib.redirect_stdout(o), self.assertRaises(SystemExit): r.write(t / 'clips')
            self.assertFalse((t / 'clips/stamp').exists())

    def test_two_graphics_on_one_actor_wipe_each_other_out(self):
        from osrskit import encounter as N
        g = lambda t, n, at='boss', **k: dict(tick=t, do='graphic', graphic=n, at=at, **k); f = lambda *rows: dict(attacks=dict(roar=dict(timeline=list(rows))))
        self.assertEqual(N.wipes(f(g(0, 'warn'), g(4, 'burst', {'boss': [2, 2]}))), []); self.assertEqual(N.wipes(f(g(0, 'warn'), g(4, 'burst', 'target'))), []); w = N.wipes(f(g(0, 'warn'), g(4, 'burst'))); self.assertEqual([p for p, _ in w], ['attacks.roar.timeline.1']); self.assertIn("takes 'warn' away", w[0][1])
        self.assertEqual(len(N.wipes(f(g(2, 'b', 'struck'), g(0, 'a', 'target')))), 1)

    def test_he_goes_on_looking(self):
        """A film tells an actor again and again whom he looks at, from the last word on, and not while he goes his own way."""
        from osrskit import fightfilm as Q
        R = [dict(c=0, do='step', who='n', at=[1, 1]), dict(c=0, do='face', who='n', angle=192), dict(c=30, do='step', who='n', at=[1, 2]), dict(c=60, do='face', who='n', angle=7), dict(c=90, do='end')]; L = Q.looking(R)
        self.assertEqual({a for _, c, a in L if c < 30}, {192}); self.assertFalse([c for _, c, _ in L if 30 <= c <= 60]); self.assertEqual({a for _, c, a in L if c > 60}, {7}); self.assertGreaterEqual(len([c for _, c, _ in L if c > 60]), 4)

    def test_a_lock_hangs_on_the_skin(self):
        """`shag`: one face on an edge that has two; the skin is whole, faces outward and keeps its winding; one paint or three for a tongue."""
        s, r, _ = beast(); base = len(s.F); before = s._oriented(); ring = [i for i, (x, u, z) in enumerate(s.P) if x == 25 and u == 110]; tips = s.shag(ring, [30, 0, 20], 77)
        self.assertEqual(len(tips), 1); self.assertEqual(len(s.F), base + 1); self.assertEqual(s._oriented()[:base], before); self.assertFalse([x for x in s.faults() if 'shared by' in x]); a, b, c = (np.array(s.P[i], float) for i in s.F[-1]); self.assertGreater(np.cross(b - a, c - a)[0], 0); self.assertLess(s.P[tips[0]][1], 85)
        s.shag(ring, [30], 77, lining=9); self.assertEqual(len(s.F), base + 5)
        from osrskit.effects import three
        self.assertEqual((three(5), three([5]), three([5, 6]), three((5, 6, 7))), ([5] * 3, [5] * 3, [5, 6, 6], [5, 6, 7]))

    def test_how_far_it_is_to_come_in(self):
        """{"beyond": r}: the steps from the farthest tile to the safe ground round him, not through him; a wall that shuts somebody out is 99."""
        from osrskit.lair import inside
        G = {(x, y) for x in range(21) for y in range(21)}; d = inside([(8, 8), (0, 0)], G, 5, 4.); self.assertEqual(d[8, 8], 8); self.assertGreater(d[0, 0], d[8, 8]); self.assertEqual(inside([(8, 8)], G - {(1, y) for y in range(21)}, 5, 4.)[8, 8], 99)

    def test_an_attack_can_belong_to_one_form(self):
        """"above"/"below" on an attack leave it out of the other form's round, and the film waits for the late ones."""
        import shutil; from osrskit import encounter as N, fightfilm as Q
        if not shutil.which('node'): self.skipTest('no node')
        tick = lambda n, do, **k: dict(tick=n, do=do, **k); hit = lambda c, **k: dict(style='melee', max=9, pray='melee', answered=0, who='one', tell='', ticks=5, timeline=[tick(0, 'anim', clip=c), tick(4, 'damage', where='target')], **k)
        f = dict(name='Two', idea='', boss=dict(size=3, level=50, hitpoints=100, forms=[{'from': 1, 'npc': 50300}, {'from': .5, 'npc': 50301}], clips={n: dict(seq=i, cycles=60) for i, n in enumerate(('hit', 'wool', 'bare', 'death'), 1)}, death='death'), order=['hit', 'wool', 'bare'], rest=2, respawn=20, death=dict(ticks=4), graphics={},
                 place=dict(spawn=[20, 20], arrive=[22, 12], leave=[22, 10], stands=[[x, y] for x in range(14, 26) for y in range(14, 26)], floor=dict(middle=[21, 21], radius=9), walks=True), attacks=dict(hit=hit('hit'), wool=hit('wool', above=.5), bare=hit('bare', below=.5)))
        self.assertEqual(N.lacks(f), []); R = Q.record(f, 'right', False)['rows']; form = next(r['c'] for r in R if r['do'] == 'form' and r['npc'] == 50301); at = {n: [r['c'] for r in R if r['do'] == 'attack' and r['name'] == n] for n in ('hit', 'wool', 'bare')}
        self.assertTrue(at['wool'] and at['bare'] and max(at['wool']) < form <= min(at['bare']), at)

    def test_many_tiles_with_one_number_all_change_and_a_sleeper_waits(self):
        """Three tiles with the same thing on them become the same other thing: each of them, not the first (the plugin kept its book by the thing's number); a sleeper with "near" sleeps on until somebody is beside him, and lies the way "face" says."""
        import shutil; from osrskit import encounter as N, fightfilm as Q
        if not shutil.which('node'): self.skipTest('no node')
        tick = lambda n, do, **k: dict(tick=n, do=do, **k)
        f = dict(name='Hill', idea='', boss=dict(size=3, level=50, hitpoints=100, forms=[{'from': 1, 'npc': 50300}], clips={n: dict(seq=i, cycles=60) for i, n in enumerate(('hit', 'wake', 'death'), 1)}, death='death'), order=['hit'], rest=2, respawn=20, death=dict(ticks=4), graphics={},
                 place=dict(spawn=[20, 20], arrive=[29, 12], leave=[22, 10], stands=[[20, 20]], floor=dict(middle=[21, 21], radius=12)), asleep=dict(npc=50302, ticks=3, clear=1, near=1, face=[21, 5], timeline=[tick(0, 'anim', clip='wake'), tick(0, 'scene', scene='wake')]),
                 when=dict(wake=[[30, 4735, 60001, x, 15, 22, 0, False] for x in (17, 18, 19)]), attacks=dict(hit=dict(style='melee', max=9, pray='melee', answered=0, who='one', tell='', ticks=5, timeline=[tick(0, 'anim', clip='hit'), tick(4, 'damage', where='target')])))
        f['asleep']['act'] = dict(seq=893, ticks=4, tell='You shear the hill.', then='It is wool.')
        self.assertEqual(N.lacks(f), []); R = Q.record(f, 'right', False)['rows']; act = [r['c'] for r in R if r['do'] == 'anim' and r['who'] == 'p' and r['seq'] == 893]; self.assertEqual(len(act), 1); self.assertEqual(next(r['c'] for r in R if r['do'] == 'form' and r['npc'] == 50300) - act[0], 120)          # done to him once, four ticks before he gets up
        self.assertEqual(sorted(r['at'][0] for r in R if r['do'] == 'thing' and r['id'] == 60001), [17, 18, 19]); up = next(r['c'] for r in R if r['do'] == 'anim' and r['seq'] == 2)
        at = [r['at'] for r in R if r['do'] == 'step' and r['who'] == 'p' and r['c'] <= up][-1]; gap = max(20 - at[0], at[0] - 22, 20 - at[1], at[1] - 22); self.assertLessEqual(gap, 1); self.assertEqual(next(r['angle'] for r in R if r['do'] == 'face' and r['who'] == 'n'), 0)

    def test_a_sleeper_who_is_told_of_comes_when_the_story_is_told(self):
        """"talk": every line waits for a click and may change the room and move the teller; the sleeper comes at the last click and not before. Who walks off in the middle has heard nothing: the room goes back. A row "say" is a line over a head."""
        import json, shutil, subprocess; from osrskit import encounter as N, fightfilm as Q
        if not shutil.which('node'): self.skipTest('no node')
        tick = lambda n, do, **k: dict(tick=n, do=do, **k)
        f = dict(key='fish', name='Fish', idea='', boss=dict(size=3, level=50, hitpoints=100, forms=[{'from': 1, 'npc': 300}], clips={n: dict(seq=i, cycles=60) for i, n in enumerate(('hit', 'wake', 'death'), 1)}, death='death'), order=['hit'], rest=2, respawn=20, death=dict(ticks=4), graphics={},
                 place=dict(spawn=[20, 20], arrive=[29, 12], leave=[22, 10], stands=[[20, 20]], floor=dict(middle=[21, 21], radius=12)), when=dict(small=[[0, 700, 701, 21, 21, 10, 0, False]], wake=[[0, 700, 702, 21, 21, 10, 0, False]]),
                 others=dict(dabb=dict(npc=310, name='Dabb', at=[25, 25], face=[21, 21], clips=dict(wide=dict(seq=40, cycles=90)))),
                 attacks=dict(hit=dict(style='melee', max=9, pray='melee', answered=0, who='one', tell='', ticks=5, timeline=[tick(0, 'anim', clip='hit'), tick(0, 'say', who='dabb', text='Like a door!', clip='wide'), tick(4, 'damage', where='target')])),
                 asleep=dict(npc=302, ticks=3, timeline=[tick(0, 'scene', scene='wake'), tick(0, 'anim', clip='wake')], talk={'with': 'dabb', 'lines': [dict(by='dabb', text='As long as my arm.', scene='small', clip='wide'), dict(by='you', text='Is that all?'), dict(by='dabb', text='It filled the room.')]}))
        self.assertEqual(N.lacks(f), []); bad = json.loads(json.dumps(f)); bad['asleep']['talk']['lines'][0]['scene'] = 'huge'; bad['asleep']['talk']['lines'][1]['by'] = 'somebody'; bad['attacks']['hit']['timeline'][1]['who'] = 'nan'
        self.assertEqual({p for p, _ in N.lacks(bad)}, {'asleep.talk.lines.0.scene', 'asleep.talk.lines.1', 'attacks.hit.timeline.1.who'})
        R = Q.record(f, 'right', False)['rows']; box = [r for r in R if r['do'] == 'box']; self.assertEqual([r.get('text') for r in box][:4], ['As long as my arm.', 'Is that all?', 'It filled the room.', None]); up = next(r['c'] for r in R if r['do'] == 'form' and r['npc'] == 300)
        self.assertTrue(box[2]['c'] < box[3]['c'] <= up <= box[3]['c'] + 60); self.assertEqual([r['id'] for r in R if r['do'] == 'thing'][:2], [701, 702]); self.assertFalse([r for r in R if r['do'] == 'hit' and r['c'] < up])
        self.assertIn('Like a door!', [r['text'] for r in R if r['do'] == 'over' and r['who'] == 'o:dabb']); self.assertIn(('o:dabb', 40), [(r['who'], r['seq']) for r in R if r['do'] == 'anim'])
        js = """const fs=require('fs'),os=require('os'),path=require('path'),d=fs.mkdtempSync(path.join(os.tmpdir(),'talk-'));fs.mkdirSync(path.join(d,'data/encounters'),{recursive:true});fs.copyFileSync(process.argv[1],path.join(d,'p.js'));fs.writeFileSync(path.join(d,'data/encounters/x.json'),process.argv[2]);
const any=()=>new Proxy(function(){},{get:(t,k)=>k===Symbol.toPrimitive?()=>0:any(),apply:()=>any(),construct:()=>any()});let task,talk,open;const things=[],npcs=[];class L{constructor(x,y){this.x=x;this.y=y}getX(){return this.x}getY(){return this.y}}
const book={L:[],at:-1,own:undefined,getOwner(){return this.L[this.at]?this.own:undefined},reset(){this.L=[];this.at=-1},startDialogues(c,o){this.L=c.L;this.own=o;this.show(0)},advance(){this.show(this.at+1)},show(i){this.at=i;const q=this.L[i];if(q&&q.go)q.go.execute()}};
const body=(o)=>new Proxy(o,{get:(t,k)=>k in t?t[k]:any()}),me=body({getLocation:()=>new L(25,24),getHitpoints:()=>99,isRegistered:()=>true,sendMessage(){},getDialogueManager:()=>book});class D{constructor(i,...a){this.i=i}}
const core=new Proxy({Location:L,DialogueChainBuilder:class{constructor(){this.L=[]}add(...q){this.L.push(...q);return this}},NpcDialogue:D,PlayerDialogue:D,ActionDialogue:class{constructor(i,go){this.go=go}},GameObject:class{constructor(id){this.id=id}},ObjectManager:{register:(o)=>things.push(o.id)},CombatMethod:class{},CombatType:{MELEE:0},Task:class{constructor(){}},NpcDefinition:{forId:()=>({})},Animation:class{},World:{getPlayers:()=>[me],getNpcs:()=>npcs,getProcessCycle:()=>0}},{get:(t,k)=>k in t?t[k]:any()});
const api=new Proxy({core,spawnNpc:(q)=>{let form=-1;const n=body({q,getLocation:()=>new L(q.x,q.y),getHitpoints:()=>100,getNpcTransformationId:()=>form,setNpcTransformationId:(v)=>{form=v},getRealId:()=>q.id});npcs.push(n);return n},onNpcFirstClick:(i,h)=>{talk=h},onServerStartup:(h)=>{open=h},getTaskManager:()=>({submit:(q)=>{task=q}})},{get:(t,k)=>k in t?t[k]:()=>{}});
require(path.join(d,'p.js')).register(api);open();const form=()=>npcs[0].getNpcTransformationId(),run=(n)=>{for(let i=0;i<n;i++)task.execute()};run(3);talk({player:me});run(2);const small=things.slice();book.reset();run(2);const back=things.slice();const left=form();talk({player:me});book.advance();run(3);const mid=form();book.advance();book.advance();run(2);console.log(JSON.stringify({small,back,left,mid,up:form()}))"""
        r = json.loads(subprocess.run(['node', '-e', js, str(KIT / 'extra/Encounter.plugin.js'), json.dumps(f)], capture_output=True, text=True, check=True).stdout); self.assertEqual((r['small'], r['back'], r['left'], r['mid'], r['up']), ([701], [701, 700], 302, 302, -1), r)

    def test_a_sleeper_who_is_touched_sleeps_until_then(self):
        """"act" with "on": standing beside the hill does nothing; a click on it, with the shears in the pack, wakes him so many ticks later. The sheep about him are gone when he stands, and what the map had there bars nobody's way."""
        import json, shutil, subprocess; from osrskit import encounter as N
        if not shutil.which('node'): self.skipTest('no node')
        f = dict(key='hill', name='Hill', boss=dict(size=3, level=50, hitpoints=100, forms=[{'from': 1, 'npc': 300}], clips={n: dict(seq=i, cycles=60) for i, n in enumerate(('hit', 'wake', 'death'), 1)}, death='death'), order=['hit'], rest=2, respawn=20, death=dict(ticks=4), graphics={},
                 place=dict(spawn=[20, 20], arrive=[29, 12], leave=[22, 10], stands=[[20, 20]], floor=dict(middle=[21, 21], radius=12)), when=dict(wake=[[0, 700, 701, 20, 20, 10, 0, False]]), attacks=dict(hit=dict(style='melee', max=9, pray='melee', answered=0, who='one', tell='', ticks=5, timeline=[dict(tick=0, do='anim', clip='hit')])),
                 asleep=dict(npc=302, ticks=3, timeline=[dict(tick=0, do='scene', scene='wake')], flock=[[2786, 18, 18]], act=dict(seq=893, ticks=4, on=700, verb='Shear', needs=dict(item=1735, say='no shears'), then='It is wool.')))
        self.assertEqual(N.lacks(f), [])
        js = """const fs=require('fs'),os=require('os'),path=require('path'),d=fs.mkdtempSync(path.join(os.tmpdir(),'touch-'));fs.mkdirSync(path.join(d,'data/encounters'),{recursive:true});fs.copyFileSync(process.argv[1],path.join(d,'p.js'));fs.writeFileSync(path.join(d,'data/encounters/x.json'),process.argv[2]);
const any=()=>new Proxy(function(){},{get:(t,k)=>k===Symbol.toPrimitive?()=>0:any(),apply:()=>any(),construct:()=>any()});let task,touch,open,shears=false;const said=[],npcs=[],gone=[],freed=[];class L{constructor(x,y){this.x=x;this.y=y}getX(){return this.x}getY(){return this.y}}
const body=(o)=>new Proxy(o,{get:(t,k)=>k in t?t[k]:any()}),me=body({getLocation:()=>new L(19,20),getHitpoints:()=>99,isRegistered:()=>true,sendMessage:(s)=>said.push(s.replace(/<[^>]*>/g,'')),getInventory:()=>({contains:()=>shears}),getEquipment:()=>({contains:()=>false})});
const core=new Proxy({Location:L,GameObject:class{constructor(id){this.id=id}},ObjectManager:{register(){}},MapObjects:{remove:(o)=>freed.push(o.id)},CombatMethod:class{},CombatType:{MELEE:0},Task:class{constructor(){}},NpcDefinition:{forId:()=>({})},Animation:class{},World:{getPlayers:()=>[me],getNpcs:()=>npcs,getProcessCycle:()=>0,getRemoveNPCQueue:()=>gone}},{get:(t,k)=>k in t?t[k]:any()});
const api=new Proxy({core,spawnNpc:(q)=>{let form=-1;const n=body({q,getLocation:()=>new L(q.x,q.y),getHitpoints:()=>100,getNpcTransformationId:()=>form,setNpcTransformationId:(v)=>{form=v},getRealId:()=>q.id});npcs.push(n);return n},onObjectFirstClick:(i,h)=>{touch=h},onServerStartup:(h)=>{open=h},getTaskManager:()=>({submit:(q)=>{task=q}})},{get:(t,k)=>k in t?t[k]:()=>{}});
require(path.join(d,'p.js')).register(api);open();const he=npcs[0],form=()=>he.getNpcTransformationId(),run=(n)=>{for(let i=0;i<n;i++)task.execute()};run(9);const near=form();touch({player:me});run(6);const bare=form();shears=true;touch({player:me});run(3);const soon=form();run(2);console.log(JSON.stringify({near,bare,soon,up:form(),flock:npcs.length-1,gone:gone.length,freed,said}))"""
        r = json.loads(subprocess.run(['node', '-e', js, str(KIT / 'extra/Encounter.plugin.js'), json.dumps(f)], capture_output=True, text=True, check=True).stdout)
        self.assertEqual((r['near'], r['bare'], r['soon'], r['up']), (302, 302, 302, -1), r); self.assertEqual((r['flock'], r['gone'], r['freed']), (1, 1, [700])); self.assertEqual(r['said'][0], 'no shears'); self.assertIn('It is wool.', r['said'])

    def test_a_ring_strikes_between_its_two_edges_only(self):
        """{"beyond": 2.5, "within": 4.6}: close to him and far from him nobody is struck; before, "within" alone was read and whoever stood close was hit."""
        import shutil; from osrskit import encounter as N, fightfilm as Q
        if not shutil.which('node'): self.skipTest('no node')
        tick = lambda n, do, **k: dict(tick=n, do=do, **k); ring = lambda at=(21, 13), **w: dict(name='Ring', idea='', boss=dict(size=3, level=50, hitpoints=100, forms=[{'from': 1, 'npc': 50300}], clips={n: dict(seq=i, cycles=60) for i, n in enumerate(('hit', 'death'), 1)}, death='death'), order=['hit'], rest=2, respawn=20, death=dict(ticks=4), graphics={},
                 place=dict(spawn=[20, 20], arrive=list(at), leave=[22, 10], stands=[[20, 20]], floor=dict(middle=[21, 21], radius=9)), attacks=dict(hit=dict(style='typeless', max=9, pray=None, who='each', afar=True, tell='', ticks=5, timeline=[tick(0, 'anim', clip='hit'), tick(4, 'damage', where=w)])))
        hurt = lambda how, **w: any(r['do'] == 'hit' and r['who'] == 'p' and r['damage'] for r in Q.record(ring(**w), how, False)['rows'])
        self.assertEqual(N.lacks(ring(beyond=2.5, within=4.6)), []); self.assertFalse(hurt('right', beyond=2.5, within=4.6)); self.assertTrue(hurt('wrong', beyond=2.5, within=4.6)); self.assertFalse(hurt('right', at=(21, 19), beyond=2.5, within=4.6)); self.assertTrue(hurt('wrong', at=(21, 19), within=4.6))          # beside him: safe in the ring, struck where there is no inner edge

    def test_no_path_in_code(self):
        bad = [f'{f.name}:{i}' for f in (KIT / 'osrskit').rglob('*.py') for i, l in enumerate(f.read_text(encoding='utf8').splitlines(), 1) if re.search(r'''["'][A-Za-z]:[\/]''', l)]
        self.assertEqual(bad, [], 'only the config names places on a machine')


@unittest.skipIf(os.environ.get('OSRSKIT_OFFLINE'), 'offline run')
class WithTheGame(unittest.TestCase):
    def test_a_part_moved_and_shrunk_is_where_it_was_put(self):
        s = Skin(); s.part('body', 'hip'); s.tube([s.ring((0, y, 0), 20, 20, 6) for y in (0, 100)], 100); s.part('gob', 'gob'); s.tube([s.ring((0, y, 200), 9, 9, 6) for y in (100, 130)], 200)
        r = Rig('t'); r.joint('hip', None, (0, 50, 0)); r.joint('gob', 'hip', (0, 115, 200)); p = r.put({}, 'gob', (0, 60, 0)); p['gob.scale'] = (.02, .02, .02); r.clip('idle', 6, {0: p}); r.pins(s); m = s.finish(r.numbers())
        with tempfile.TemporaryDirectory() as d:
            r.write(Path(d) / 'clips'); c = read_clip(Path(d) / 'clips/idle'); V = m.posed(*c['frames'][0])[np.unique(m.F[(m.L[m.F] == r.numbers()['gob']).all(1)])]
        self.assertLess(np.abs(V - [0, -60, 0]).max(), 3)

    def test_reads_every_creature(self):
        from osrskit.asset import game
        self.assertGreater(len(game().npcs()), 14000); self.assertEqual(game().npc(5816)['name'], 'Yak')

    def test_a_room_goes_on_a_map(self):
        """A room's ground and rows land in a square's file: the header the server checks, and the invisible floor where nothing was painted."""
        import json, struct
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from osrskit import mapout as M
        with TemporaryDirectory() as t:
            t = Path(t); (t / 'room.json').write_text(json.dumps(dict(room=[1, 1], tiles=[[0, 0, dict(over=M.CLEAR, high=16, block=True)]], rows=[[63500, 0, 0, 10, 1]], own={})))
            m = M.Map(); m.stamp(t / 'room.json', (72 * 64 + 5, 72 * 64 + 6)); self.assertEqual(m.write(t), [72 << 8 | 72])
            b = (t / f'{72 << 8 | 72}.pack').read_bytes(); one, a, c, x, y, n = struct.unpack('>6i', b[:24]); self.assertEqual((one, a, c, x, y), (1, -1, -1, 72, 72))
            k, = struct.unpack('>i', b[24 + n:28 + n]); ground = b[28 + n:]; self.assertEqual(len(ground), k)
            self.assertIn(struct.pack('>HHHHB', 2, M.CLEAR + 1, 50, 1, 2), ground)

    def test_a_long_forearm_folds_in_without_turning_over(self):
        r = Rig('arm'); r.joint('u', None, (0, 100, 0)); r.joint('f', 'u', (0, 80, 6)); r.joint('h', 'f', (0, 30, 0)); last = None
        for d in range(68, 34, -2):
            p = {}; r.reach(p, ('u', 'f', 'h'), (0, 100 - d, 0), (0, 0, 1)); M = r.frame(p, 'u')[0]
            if last is not None: self.assertGreater(np.trace(last.T @ M), 2.5, f'the upper arm jumps at {d}')
            last = M; self.assertLess(np.linalg.norm(r.world(p, 'h') - (0, 100 - d, 0)), 1)

    def test_evens_paint_inside_one_paint_only(self):
        from osrskit.colour import hsl; s = Skin(); s.part('b', 1); a = hsl(6, 3, 30); R = [s.ring((0, 60, z), 20, 20, 8, axis='back') for z in (-60, -30, 0, 30, 60)]; s.tube(R[:3], [a, a + 9]); s.tube(R[2:], [a, hsl(40, 5, 50)]); m = s.finish({1: 1}, quiet=True)
        before, other = m.step(), (m.C >> 10 == 40).sum(); q = m.copy().even(); self.assertLess(q.step(), before / 2); self.assertEqual((q.C >> 10 == 40).sum(), other); self.assertTrue((q.C[q.C >> 10 == 40] & 127 == 50).all()); self.assertTrue((q.V == m.V).all())
        q = m.copy().even(hold=[(6, 3, 39)]); self.assertEqual((q.C == hsl(6, 3, 39)).sum(), (m.C == hsl(6, 3, 39)).sum(), 'a held tone stays'); self.assertEqual((q.C == a).sum(), (m.C == a).sum(), 'and does not bleed')

    def test_says_from_where_a_blow_can_be_left(self):
        from osrskit.lair import fair
        mark = [(-1.5, -1.5), (1.5, -1.5), (1.5, 1.5), (-1.5, 1.5)]; wide = {(x, y) for x in range(15) for y in range(15)}; lane = {(7, y) for y in range(15)}
        self.assertLessEqual(fair([(6, 9)], wide, 3, mark, 3)[6, 9], 2); self.assertGreaterEqual(fair([(6, 9)], lane, 3, mark, 3)[6, 9], fair([(6, 9)], wide, 3, mark, 3)[6, 9])

    def test_a_clip_carries_a_sound(self):
        """sound= is said in cycles and lands on the key that is showing then, in the bytes the client reads."""
        import contextlib, io, tempfile
        from pathlib import Path
        from osrskit.codec import animlib
        with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
            r = Rig('bell'); r.joint('a', None, (0, 0, 0)); r.clip('toll', 60, {0: {'a': (0, 0, 0)}, 30: {'a': (0, 90, 0)}}, hold=[10, 20, 30], sound=[(36, 3879, 14, 5), (0, 7951, 15, 7)]); r.write(Path(t) / 'clips')
            self.assertEqual(animlib.decode_sequence((Path(t) / 'clips/toll/seq.dat').read_bytes())['sounds'], [(0, 7951, 100, 1, 15, 7), (2, 3879, 100, 1, 14, 5)])
            self.assertRaises(AssertionError, r.clip, 'late', 60, {0: {}}, sound=[(60, 3879, 14, 5)])

    def test_reads_what_a_room_does_in_a_fight(self):
        """One list for the film, the export and the server: names with a *, the way back, a piece laid on the mark; and what would go wrong without a word is refused."""
        import json, tempfile
        from pathlib import Path
        from osrskit import mapout as M
        from osrskit.lair import when
        with tempfile.TemporaryDirectory() as t:
            t = Path(t); obj = lambda n, size=(1, 1), **s: ((t / n).mkdir(), (t / n / 'asset.json').write_text(json.dumps(dict(kind='object', name=n, size=size, models=[], clips={}, states=s))))
            obj('lamp1', low={}, away={}); obj('lamp2', low={}, away={}); obj('eyes', open={}); obj('print', (3, 3))
            d = dict(name='t', room=[9, 9], pieces=[dict(use='lamp1', at=[1, 2]), dict(use='lamp2', at=[7, 2], rot=1), dict(use='eyes', at=[4, 8])], spawn=[dict(use='print', at=[0, 0])],
                     when=dict(special=[[210, 'lamp*', None], [0, 'lamp*', 'low'], [30, 'eyes', 'open'], [150, 'print', None, 'mark']])); f = t / 'ensemble.json'
            def read(**k): f.write_text(json.dumps({**d, **k})); return when(t)
            L = read()['special']; self.assertEqual([(r['cycle'], r['use'], r['state']) for r in L], [(0, 'lamp1', 'low'), (0, 'lamp2', 'low'), (30, 'eyes', 'open'), (150, 'print', None), (210, 'lamp1', None), (210, 'lamp2', None)])
            self.assertEqual((L[1]['at'], L[1]['rot'], L[3]['at'], L[3]['mark']), ([7, 2], 1, None, True))
            for bad in ([[0, 'lamp*', 'gone']], [[0, 'door', None]], [[0, 'eyes', 'open'], [0, 'eyes', None]], [[0, 'eyes', 'open', 'there']]): self.assertRaises(ValueError, read, when=dict(special=bad))
            self.assertRaises(ValueError, read, pieces=d['pieces'] + [dict(use=1276, at=[4, 8], shape=10)])
            r = t / 'room.json'; r.write_text(json.dumps(dict(room=[9, 9], tiles=[], rows=[[63500, -6, 0, 10, 0], [63501, 40, 3, 10, 0]], own={}, when=dict(special=[[0, 63500, 63502, -6, 0, 10, 0, False], [150, 63503, 63503, 0, 0, 10, 0, True]]))))
            x, y = M.one_square(r, (80, 72)); self.assertEqual({(x - 6) >> 6, (x + 40) >> 6}, {80}); self.assertEqual(M.swaps(r, (x, y))['special'], [[0, 63500, 63502, x - 6, y, 10, 0, False], [150, 63503, 63503, 0, 0, 10, 0, True]])
            r.write_text(json.dumps(dict(room=[9, 9], tiles=[], rows=[], own={}, when=dict(special=[[0, 1, 2, 0, 0, 10, 0, False], [0, 3, 4, 70, 0, 10, 0, False]])))); self.assertRaises(ValueError, M.one_square, r, (80, 72))

    def test_names_a_part_that_shows_its_inside(self):
        from osrskit.check import inside_out
        s = Skin(); s.part('b', 1); R = [s.ring((0, 60, z), 20, 20, 8, axis='back') for z in (-40, -10, 20, 50)]; s.tube(R, 100); s.cap(R[0], 100); m = s.finish({1: 1}, quiet=True); self.assertEqual(inside_out(m), {})
        s = Skin(); s.part('b', 1); R = [s.ring((0, 60, z), 20, 20, 8, axis=a) for z, a in ((-40, 'back'), (-10, 'back'), (20, (0, 0, -1)), (50, (0, 0, -1)))]; s.tube(R, 100); s.cap(R[0], 100); self.assertTrue(inside_out(s.finish({1: 1}, quiet=True)))

    def test_exports_what_a_server_takes(self):
        import contextlib, io, json, tempfile
        from osrskit import export as E
        ex = KIT.parent / 'examples'; o = io.StringIO()
        with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(o):
            self.assertEqual(E.main(str(ex / 'cairnback'), t + '/c'), 0); u = json.loads(next(Path(t, 'c/tsps/server/plugins/world/data/unified').glob('*.json')).read_text(encoding='utf8')); f = u['combat']['50200']
            self.assertGreater(f['deathAnim'], 0); self.assertGreater(f['attackAnim'], 0); self.assertEqual(f['deathTicks'], 5); self.assertEqual(u['definitions'][0]['fields']['actions'][1], 'Attack')
            self.assertEqual(E.main(str(ex / 'scenery-chandlery/pegs'), t + '/p'), 0); d = json.loads(next(Path(t, 'p/tsps/server/plugins/world/data/unified').glob('*.json')).read_text(encoding='utf8')); self.assertEqual(d['definitions'][0]['fields']['types'], [4])

    def test_a_new_skin_is_dressed_for_a_real_skeleton(self):
        """The starter blockout, stretched to a real goat: one call labels it, every ring goes with one joint, the turning points are the goat's, and it walks without opening wider than the goat does by half."""
        import contextlib, io
        from osrskit import check, skeleton
        from osrskit.asset import game
        g = game(); npc = 4117; d = g.npc(npc); m = g.body(npc); V = (m.V * [1, -1, 1])[np.unique(m.F[m.solid()])]; ns = {}
        with contextlib.redirect_stdout(io.StringIO()):
            exec((KIT.parent / 'examples/first-blockout/build.py').read_text(encoding='utf8').split('m = s.finish()')[0], ns); s = ns['s']; P = np.array(s.P, float); lo, hi, a, b = P.min(0), P.max(0), V.min(0), V.max(0)
            s.P = [tuple(int(round(x)) for x in (p - [0, lo[1], lo[2]]) / [hi[0], hi[1] - lo[1], hi[2] - lo[2]] * [b[0], b[1] - a[1], b[2] - a[2]] + [0, a[1], a[2]]) for p in P]
            s.part('hump'); r = s.ring((0, 110, 0), 6, 6, 5); s.fan(r, (0, 125, 0), 100); got = skeleton.wear(s, npc, {'head': 'rigid'}); f = s.finish(quiet=True)
        J = skeleton.tree(g.base(g.seq_base(d['animations'][0]))); mine = lambda l: frozenset(j['origin'] for j in J if l in j['moved']); self.assertTrue(all(isinstance(s.L[v], int) for x in s.F for v in x)); self.assertEqual(len({mine(got[v]) for v in r}), 1, 'a stub is stiff')
        for q in ns['T'][1:4]: self.assertEqual(len({mine(got[v]) for v in q}), 1, 'a ring goes with one joint')
        seen = np.array([v for v, p in enumerate(s.part_of) for v in s.F[v] if p == 'leg']); low = [v for v in seen if s.P[v][1] < 6]; self.assertTrue(all(np.sign(np.mean((m.V * [1, -1, 1])[m.L == got[v]][:, 0])) == np.sign(s.P[v][0]) for v in low), 'a left foot takes a label of the left')
        A, B = f.V * [1, -1, 1], m.V * [1, -1, 1]; U = skeleton.used([d['animations'][0], d['animations'][3]])
        for j in J:
            if any(k in U for k in j['groups']) and np.isin(m.L, j['pivot']).any(): self.assertLess(np.linalg.norm(A[np.isin(f.L, j['pivot'])].mean(0) - B[np.isin(m.L, j['pivot'])].mean(0)), 1.5)
        k = read_clip(d['animations'][3]); self.assertLess(check.motion(f, k, d['scale'])['widest'], 1.5 * check.motion(m, k, d['scale'])['widest'])

    def test_a_company_is_of_our_years_and_kind(self):
        import contextlib, io
        from osrskit import lineup as L
        from osrskit.asset import Asset
        self.assertGreater(L.unlike(dict(size=[100, 100, 250], feet=4), dict(size=[100, 300, 100], feet=2)), 1); self.assertGreater(L.unlike(dict(size=[100, 60, 100], feet=8), dict(size=[100, 60, 100], feet=4)), 1); self.assertLess(L.unlike(dict(size=[60, 220, 270], feet=2), dict(size=[60, 180, 180], feet=4)), 1)
        a = Asset(KIT.parent / 'examples/sedgeback'); a.d.pop('lineup', None); a.d.pop('lineup_from', None); o = io.StringIO()
        with contextlib.redirect_stdout(o): one, best, x = L.nearest(a, 1, 3); two, _, _ = L.nearest(a, 1, 3)
        for n in ('cairnback', 'ferryman'):          # of five tiles there are few: the next footprint is asked, a mouse or a shark never
            b = Asset(KIT.parent / 'examples' / n); b.d.pop('lineup', None)
            with contextlib.redirect_stdout(io.StringIO()): _, near, y = L.nearest(b, 1, 3)
            self.assertTrue(all(.5 <= r['size'][i] / y['size'][i] <= 2 for r in near for i in (1, 2)), n); self.assertTrue(all(.2 <= np.prod(r['size']) / np.prod(y['size']) <= 5 for r in near), n)
        self.assertEqual([r['id'] for r in one], [r['id'] for r in two], 'a seed is a sheet'); self.assertIn('of our years and kind', o.getvalue()); self.assertGreaterEqual(len(best), 6); self.assertTrue(all(r['id'] not in L.SHIELDS for r in best))
        good = [r for r in best if r['model'] >= 49000 and L.unlike(r, x) < 1]; self.assertGreaterEqual(len(good), 5, 'enough new four-legged ones of two tiles are there')

    def test_a_clip_of_ours_on_a_real_animals_skeleton(self):
        from osrskit.asset import game; from osrskit.skeleton import Real
        m = game().body(2838); r = Real(m, 2838, {77: 'pelvis', 75: 'chest'}); self.assertEqual(r.J['chest']['parent'], 'pelvis'); r.clip('stand', 4, {0: r.pose(4919), 2: r.pose(4919, 3)}, hold=2, ease='hold')
        with tempfile.TemporaryDirectory() as t: r.write(Path(t)); k = read_clip(Path(t) / 'stand')
        real = read_clip(4919); u = np.unique(m.F[m.solid()]); [self.assertLess(float(np.median(np.abs(m.posed(*k['frames'][i])[u] - m.posed(*real['frames'][q])[u]))), 2.5) for i, q in ((0, 0), (1, 3))]

    def test_a_person_moves_on_the_games_own_skeleton(self):
        """A real key read as a pose is where the client puts it; feet and fists stay where they are told; the compiled clip does the same on another body."""
        import contextlib, io, tempfile
        from osrskit import gear
        from osrskit.player import Player, _bent
        from osrskit.rig import between, more, rot
        R = Player(28338); self.assertLess(max(R.loss(10169).values()), 9); self.assertLess(max(R.loss(808).values()), 6)
        p = R.pose(10169); feet = R.soles(p); more(p, {'root.move': (4, -20, -6), 'torso': (-20, 15, 0)}); self.assertLess(R.stand(p, feet), 1)
        for s in 'RL': self.assertLess(np.linalg.norm(R.soles(p)[s][0] - feet[s][0]), 1)
        d = np.array((0, -.9, -.4)) / np.linalg.norm((0, -.9, -.4)); r, l = R.grip(p, (-6, 104, -52), d, (1, 0, 0), left=-17); self.assertLess(max(r, l), 1); off, along = R.off_shaft(p)
        self.assertLess(off, 1); self.assertLess(abs(along + 17), 1); self.assertLess(np.abs(R.frame(p, 'heldR')[0] @ R.shaft - d).max(), 1e-6); self.assertLess(np.degrees(np.arccos(rot(*p['handR'])[1, 1])), 55.1)
        M = rot(80, 20, 30); self.assertAlmostEqual(np.degrees(np.arccos(_bent(M, 40)[1, 1])), 40, 3); q = between(R.pose(808), p, 1.); self.assertLess(np.abs(R.fist(q) - R.fist(p)).max(), .1)
        with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
            R.clip('x', 6, {0: R.pose(808), 3: p}, hold=3, ease='hold'); R.write(t); c = read_clip(Path(t) / 'x'); self.assertEqual((Path(t) / 'x/base_0.dat').exists(), True)
            for wear, sex, lim in (({}, 'm', 6), ({0: 26382, 4: 26384, 7: 26386}, 'm', 10), ({0: 21018, 4: 21021, 7: 21024}, 'f', 14)):
                m = gear.figure({**wear, 3: 28338}, sex)[0]; P = m.posed(*c['frames'][1]) * [1, -1, 1]; a, b = (P[m.L == k].mean(0) for k in (27, 28)); self.assertLess(np.linalg.norm((b - a) - d * ((b - a) @ d)), lim)
            R.clip('bad', 3, {0: {'kneeL.move': (0, 9, 0)}}, hold=3)
            with self.assertRaises(SystemExit): R.write(t)

    def test_a_weapon_takes_its_own_stance_to_the_server(self):
        import contextlib, io, json, tempfile
        from osrskit import export as E
        with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(E.main(str(KIT.parent / 'examples/weapon-gaolkey'), t + '/k'), 0); T = Path(t, 'k/tsps'); row, = json.loads((T / 'merge/custom-items.json').read_text(encoding='utf8')); made = {a['id']: a for a in json.loads((T / 'merge/custom-definitions.json').read_text(encoding='utf8'))['assets'] if a['kind'] == 'animation'}
            for k in ('standAnim', 'walkAnim', 'runAnim', 'attackAnim'): self.assertEqual(made[row['itemDef'][k]]['framemaps'], [0])
            self.assertIn('registerCombatSpecial', (T / 'SpecialAttack.example.js').read_text(encoding='utf8'))

    def test_a_fight_goes_from_data_to_a_server(self):
        """fight.json: what is missing is named; ids move; a slowed clip, its sounds and the ends of clips arrive in the server's files."""
        import contextlib, copy, io, json
        from osrskit import encounter as N, export as E
        tick = lambda n, do, **k: dict(tick=n, do=do, **k)
        fight = dict(name='The Bell', boss=dict(size=3, hitpoints=100, forms=[{'from': 1, 'npc': 50200}], clips=dict(special=dict(seq=50203, cycles=1), death=dict(seq=50205, cycles=1)), death='death'),
                     place=dict(spawn=[10, 10], arrive=[10, 5], leave=[10, 2], stands=[[10, 10]], floor=dict(middle=[11, 11], radius=8)), graphics=dict(ring=dict(id=50200)), order=['toll'], rest=2, respawn=50, death=dict(ticks=5),
                     attacks=dict(toll=dict(style='magic', max=30, pray='magic', who='one', tell='Pray!', ticks=5, timeline=[tick(0, 'anim', clip='special'), tick(0, 'mark', **{'as': 'T'}), tick(0, 'graphic', graphic='ring', at='T'), tick(4, 'damage', where='target')])))
        self.assertEqual(N.lacks(fight), []); bad = copy.deepcopy(fight); del bad['boss']['hitpoints'], bad['attacks']['toll']['who']; bad['attacks']['toll']['timeline'][3]['where'] = 'everybody near'
        self.assertEqual({p for p, _ in N.lacks(bad)}, {'boss.hitpoints', 'attacks.toll.who', 'attacks.toll.timeline.3.where'})
        N.fill(bad, [dict(path='boss.hitpoints', value=100), dict(path='attacks.toll.who', value='one'), dict(path='attacks.toll.timeline.3.where', value='target')]); self.assertEqual(bad, fight)
        import shutil, subprocess
        if shutil.which('node'):                                             # he has to step back before his hands reach whom he fights
            short = dict(name='Hands', idea='', boss=dict(hitpoints=100), order=['lock'], rest=2, respawn=20, death=dict(ticks=4), attacks=dict(lock=dict(style='typeless', max=30, pray=None, who='one', tell='Out!', before=4, ticks=8, timeline=[tick(0, 'mark', **{'as': 'T'}, ahead=4), tick(1, 'anim', clip='warn'),
                     tick(1, 'graphic', graphic='mark', at='T'), tick(5, 'damage', where=dict(outline=[[-1.6, -.8], [1.6, -.8], [1.6, .8], [-1.6, .8]], of='T'))])))
            g = N.here(short, 50300, 5, dict(warn=[1, 120], death=[2, 90]), dict(mark=[7, 8, 9, 10]), dict(spawn=[20, 20], arrive=[22, 15], leave=[22, 10], stands=[[x, y] for x in range(18, 24) for y in range(18, 24)], floor=dict(middle=[22, 22], radius=12), walks=True)); self.assertEqual(g['graphics']['mark']['turned'], [7, 8, 9, 10])
            with tempfile.TemporaryDirectory() as t:
                (Path(t) / 'f.json').write_text(json.dumps(g)); o = subprocess.run(['node', str(KIT / 'tests/fight.cjs'), str(Path(t) / 'f.json')], capture_output=True, text=True).stdout.splitlines(); self.assertRegex(o[0], r'^lock .* A [1-9]\d* +B 0 +he stands 0,1$'); self.assertIn('health 100 of 100', o[-1])
            g['fields'] = dict(row=[[-1, 0], [0, 0], [1, 0]]); a = g['attacks']['lock']; a['timeline'][2].update(graphic=['mark'], at=dict(field='row', of='T')); a['timeline'][3]['where'] = dict(field='row', of='T'); self.assertEqual(N.lacks(g), [])
            with tempfile.TemporaryDirectory() as t:
                (Path(t) / 'f.json').write_text(json.dumps(g)); o = subprocess.run(['node', str(KIT / 'tests/fight.cjs'), str(Path(t) / 'f.json')], capture_output=True, text=True).stdout.splitlines(); self.assertRegex(o[0], r'^lock .* A [1-9]\d* +B 0 ')
            # the chat: a sign the first time only, never, or every time and what became of it; and by lot the same special never twice running
            a['timeline'][3]['where'] = dict(field='row', of='T'); g['attacks']['tap'] = dict(style='melee', max=5, pray='melee', who='one', tell='Tap!', ticks=3, timeline=[tick(0, 'anim', clip='tap'), tick(2, 'damage', where='target')]); g['boss']['clips']['tap'] = dict(seq=3, cycles=60); g.update(order=['lock', 'tap'], chance=True); self.assertEqual(N.lacks(g), [])
            with tempfile.TemporaryDirectory() as t:
                (Path(t) / 'f.json').write_text(json.dumps(g)); R = {m: subprocess.run(['node', str(KIT / 'tests/fight.cjs'), str(Path(t) / 'f.json'), m], capture_output=True, text=True).stdout.splitlines() for m in ('off', 'first', 'on')}
                C = {m: json.loads(next(q for q in o if q.startswith('chat '))[5:]) for m, o in R.items()}; self.assertEqual(C['off'], []); self.assertEqual(sorted(C['first']), ['<col=ff3045>Out!</col>', '<col=ff3045>Tap!</col>']); self.assertGreater(len(C['on']), 6)
                L = [q.split()[0] for q in R['on'] if q.startswith(('lock', 'tap'))]; self.assertNotIn(('lock', 'lock'), list(zip(L, L[1:]))); self.assertIn(('tap', 'tap'), list(zip(L, L[1:]))) if len(L) > 14 else None
            g['order'] = ['lock']; self.assertEqual([p for p, _ in N.lacks(g)], ['chance']); g['chance'] = False; a['timeline'][3]['where'] = dict(field='nowhere', of='T'); self.assertEqual([p for p, _ in N.lacks(g)], ['attacks.lock.timeline.3.where'])
        with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
            t = Path(t); E.main(str(KIT.parent / 'examples/knellkeeper'), str(t / 'x/boss')); E.main(str(KIT.parent / 'examples/effect-coronation'), str(t / 'x/ring'), dict(spot=50200, seq=50300, model=1005200))
            N.begin(t / 'x'); b = json.loads((t / 'x/fight.json').read_text(encoding='utf8')); self.assertEqual((b['boss']['forms'], b['graphics']['ring_' + next(iter(json.loads((KIT.parent / 'examples/effect-coronation/asset.json').read_text(encoding='utf8'))['parts']))]['id']), ([{'from': 1.0, 'npc': 50200}], 50200)); self.assertTrue({p for p, _ in N.lacks(b)}); self.assertTrue(all(p.startswith('place') for p, _ in N.lacks(b)), N.lacks(b))
            made = {a['name'].split('_')[-1]: a['id'] for a in json.loads((t / 'x/boss/tsps/merge/custom-definitions.json').read_text(encoding='utf8'))['assets'] if a['kind'] == 'animation'}
            for c in fight['boss']['clips']: fight['boss']['clips'][c]['seq'] = made[c]
            (t / 'x/fight.json').write_text(json.dumps({**fight, 'stretch': {'special': 150}, 'sounds': {'special': [[61, 3879, 14, 5]]}}), encoding='utf8'); f = N.adopt(t / 'x', t / 'y'); self.assertEqual({d['fields']['combatLevel'] for q in (t / 'y').rglob('unified/*.json') for d in json.loads(q.read_text(encoding='utf8'))['definitions'] if d['kind'] == 'npc'}, {f['boss'].get('level', 100)})
            rows = json.loads((t / 'y/merge/custom-definitions.json').read_text(encoding='utf8'))['assets']; clip = lambda n: next(A.decode_sequence((t / 'y/server/data/assets' / r['file'] / 'seq.dat').read_bytes()) for r in rows if r['kind'] == 'animation' and r['id'] == n)
            self.assertEqual(f['boss']['forms'][0]['npc'], N.FIRST['npc']); self.assertIn(3879, f['heard']); names = [d['fields']['name'] for p in (t / 'y/server/plugins/world/data/unified').glob('*.json') for d in json.loads(p.read_text(encoding='utf8'))['definitions'] if d['kind'] == 'npc']; self.assertEqual(names, ['The Bell']); self.assertTrue(all(r['id'] >= N.FIRST[r['kind']] for r in rows)); self.assertIn(f['graphics']['ring']['id'], {r['id'] for r in rows if r['kind'] == 'graphic'})
            q = clip(f['boss']['clips']['special']['seq']); n = [r for r in q['sounds'] if r[1] == 3879 and r[4:] == (14, 5)]; self.assertEqual(sum(q['lengths']), 150); self.assertIn(61, [sum(q['lengths'][:r[0]]) for r in n])
            self.assertGreaterEqual(clip(f['boss']['clips']['death']['seq'])['lengths'][-1], E.HOLD); ring = next(r['animation'] for r in rows if r['kind'] == 'graphic'); q = clip(ring); self.assertEqual((q['frames'][0], q['lengths'][0]), (q['frames'][-1], 1))
            # a second form whose clips came out a hand's breadth different under the same numbers, with an effect of the same name
            shutil.copytree(t / 'x/boss', t / 'x/boss-low'); shutil.copytree(t / 'x/ring', t / 'x/ring-low'); g = json.loads((t / 'x/fight.json').read_text(encoding='utf8')); g['boss']['forms'].append({'from': .5, 'npc': 50201}); (t / 'x/fight.json').write_text(json.dumps(g), encoding='utf8')
            for q in (t / 'x/boss-low/tsps/server/plugins/world/data/unified').glob('*.json'): q.write_text(q.read_text(encoding='utf8').replace('50200', '50201'), encoding='utf8')
            q = t / 'x/boss-low/tsps/merge/custom-definitions.json'; j = json.loads(q.read_text(encoding='utf8')); [r.update(hash='0' * 32) for r in j['assets'] if r['kind'] == 'animation']; q.write_text(json.dumps(j), encoding='utf8')
            q = t / 'x/ring-low/tsps/merge/custom-definitions.json'; j = json.loads(q.read_text(encoding='utf8')); [r.update({k: r[k] + 40 for k in ('id', 'model', 'animation') if k in r}) for r in j['assets']]; q.write_text(json.dumps(j), encoding='utf8')
            f = N.adopt(t / 'x', t / 'z'); rows = json.loads((t / 'z/merge/custom-definitions.json').read_text(encoding='utf8'))['assets']; self.assertEqual(len({(r['kind'], r['name']) for r in rows}), len(rows))

    def test_equal_pieces_of_a_room_share_a_number(self):
        """Half of the six hundred pieces of the Old Crossing were one empty mesh, and the server has no six hundred numbers for one lair."""
        import json
        from osrskit import mapout as M
        with tempfile.TemporaryDirectory() as t:
            t = Path(t); rows = {'a': ('Mud', b'1'), 'b': ('Mud', b'1'), 'c': ('Mud', b'2'), 'd': ('Bed', b'1'), 'e': ('Mud', b'1')}
            for k, (name, mesh) in rows.items():
                (t / k).mkdir(); (t / k / 'model.bin').write_bytes(mesh); (t / k / 'up.bin').write_bytes(b'up' + mesh * (k == 'c'))
                (t / k / 'asset.json').write_text(json.dumps(dict(kind='object', name=name, size=[1, 1], shape=22, models=['model.bin'], solid=k == 'e', states=dict(up=dict(models=['up.bin'])))))
            (t / 'ensemble.json').write_text(json.dumps(dict(name='t', room=[9, 9], pieces=[dict(use=k, at=[i, 0], rot=i % 4) for i, k in enumerate(rows)]))); R = M.ServerRoom(t, 63500); n = [r[0] for r in R.rows()]
            self.assertEqual(n, [63500, 63500, 63501, 63502, 63503], 'another mesh, name or solidity is another piece')
            self.assertEqual([r[4] for r in R.rows()], [0, 1, 2, 3, 0], 'each keeps its own turn'); self.assertEqual(R.id('a', 'up')[0], R.id('b', 'up')[0]); self.assertNotEqual(R.id('a', 'up')[0], R.id('c', 'up')[0]); self.assertEqual(R.next, 63506)

    def test_a_pet_is_exported_with_its_item(self):
        import json
        import contextlib, io
        from osrskit import export as X
        from pathlib import Path as P
        src = next(iter(sorted(P(__file__).parents[2].glob('trials/2026-12-23-drops/pet-*/asset.json'))), None)
        if src is None: self.skipTest('the pets are not in this copy')
        with tempfile.TemporaryDirectory() as t:
            with contextlib.redirect_stdout(io.StringIO()): X.main(src.parent, P(t) / 'o', dict(npc=50400, item=50900))
            row, = json.loads((P(t) / 'o/tsps/merge/custom-items.json').read_text(encoding='utf8')); self.assertEqual(row['objType']['inventoryActions'][4], 'Drop'); self.assertNotIn('itemDef', row); self.assertTrue(row['objType']['examine'])
            f, = (P(t) / 'o/tsps/server/plugins/world/data/unified').glob('*.json'); j = json.loads(f.read_text(encoding='utf8')); self.assertEqual([(q['petId'], q['itemId']) for q in j['pets']], [(50400, 50900)]); self.assertEqual(j['definitions'][0]['fields']['actions'], [None, None, 'Pick-up', None, None]); self.assertTrue((P(t) / 'o/tsps/server/plugins/imported/UnifiedPets.plugin.js').exists())

    def test_only_the_sign_of_a_clip_is_made_longer(self):
        """One clip that is sign and blow in one: what comes before the blow takes longer, the blow is as quick as it was."""
        from osrskit import encounter as E
        b = A.encode_sequence(dict(frames=list(range(8)), lengths=[6] * 8)); q = A.decode_sequence(E._slow(b, dict(before=24, to=120))); was = A.decode_sequence(b); n = 4
        self.assertEqual(sum(q['lengths'][:n]), 120); self.assertEqual(q['lengths'][n:], was['lengths'][n:]); self.assertEqual(q['frames'], was['frames']); self.assertEqual(E._long(dict(before=24, to=120), 48), 144); self.assertEqual(E._long(90, 48), 90)

    def test_our_own_interfaces_in_a_fight(self):
        """The bar counts his round and lets the game's own back in; the reward is one a visitor, and the keystone comes out only when it is his."""
        import json, subprocess
        K = Path(__file__).parents[1]
        with tempfile.TemporaryDirectory() as t:
            t = Path(t); (t / 'data/encounters').mkdir(parents=True); (t / 'data/unified-hud').mkdir(); (t / 'EncounterScreens.plugin.js').write_text((K / 'extra/EncounterScreens.plugin.js').read_text(encoding='utf8'), encoding='utf8')
            for g, names in ((1, ['fill', 'text', 'a', 'b', 'c', 'boom', 'cold']), (2, ['s0', 's1', 'p0', 'p1', 'l0', 'l1', 'wall', 'fallen', 'say', 'worth', 'take', 'bank', 'bin', 'close'])):
                (t / f'data/unified-hud/{g}-states.json').write_text(json.dumps(dict(parts={n: g * 100 + i for i, n in enumerate(names)}))); (t / f'data/unified-hud/{g}.json').write_text(json.dumps(dict(groupId=g, widgets=[])))
            (t / 'data/encounters/x.json').write_text(json.dumps(dict(key='x', boss=dict(hitpoints=100), bar=dict(group=1, fill=['fill', 50], text='text', count=['a', 'b', 'c'], burst=['boom', 2], dead='cold'),
                reward=dict(group=2, stones=['s0', 's1'], pulls=['p0', 'p1'], loot=['l0', 'l1'], key=1, wall='wall', fallen='fallen', say='say', worth='worth', take='take', bank='bank', leave='bin', table=[dict(item=995, count=[7, 7], each=3)], rare=dict(item=5, one_in=1, name='The Stone'), after=1))))
            (t / 'run.cjs').write_text('''
const H = {}, B = [], log = []; let task, open = 0; const inv = [], out = new Proxy({}, { get: (_, n) => (...a) => { if (n === "sendInterface") open = a[0]; log.push([n, ...a]); } });
const p = { getPacketSender: () => out, getUsername: () => "me", getInterfaceId: () => open, sendMessage() {}, getInventory: () => ({ getFreeSlots: () => 9, contains: () => false, adds: (i, n) => inv.push([i, n]) }) };
const api = { core: { World: { isPlayerSessionConnected: () => true }, Task: class { constructor() {} }, ItemDefinition: { forId: () => ({ isStackable: () => true }) } }, registerCustomInterface() {}, onCustomEvent: (n, f) => (H[n] = f), onInterfaceActionButton: (ids, f) => B.push([ids, f]), onObjectFirstClick() {}, onServerStartup: (f) => f(), getTaskManager: () => ({ submit: (q) => (task = q) }) };
require("./EncounterScreens.plugin.js").register(api); let hp = 100; const npc = { getHitpoints: () => hp }, beat = (n = 1, down = false) => { while (n--) { task.execute(); H["encounter:beat"]({ key: "x", npc, players: down ? [] : [p], down }); } }, shown = {}; const look = () => { for (const [n, id, h] of log) if (n === "sendInterfaceDisplayState") shown[id] = !h; return [102, 103, 104, 105, 106].filter((i) => shown[i]); };
const R = []; beat(); R.push(look()); H["encounter:lands"]({ key: "x", step: 1, of: 2 }); R.push(look()); H["encounter:begins"]({ key: "x", step: 2, of: 2 }); R.push(look()); H["encounter:lands"]({ key: "x", step: 2, of: 2 }); R.push(look()); beat(3); R.push(look());
hp = 40; beat(); R.push(log.filter((q) => q[0] === "sendInterfacePosition").at(-1)); H["encounter:over"]({ key: "x", players: [p] }); R.push(look()); beat(14, true); R.push(log.filter((q) => q[1] === 303 << 16).map((q) => q[2])); R.push(open);
const click = (id) => B[0][1]({ player: p, buttonId: id, action: 1 }), said = () => log.filter((q) => q[0] === "sendString" && q[2] === 208).at(-1)[1]; click(203); R.push(said()); click(202); R.push(said()); click(203); R.push(said()); click(210); R.push(said(), inv); console.log(JSON.stringify(R));''', encoding='utf8')
            r = subprocess.run(['node', 'run.cjs'], cwd=t, capture_output=True, text=True); self.assertEqual(r.stderr, ''); R = json.loads(r.stdout)
            self.assertEqual(R[:5], [[102], [103], [104], [105], [102]]); self.assertEqual(R[5][1:], [100, -30, -2]); self.assertEqual(R[6], [106]); self.assertEqual(R[7], [True, False]); self.assertEqual(R[8], 2)
            self.assertEqual(R[9:13], ['The others hang on it.', 'Only the keystone holds.', 'The keystone comes out!', 'Nothing holds it now.']); self.assertEqual(R[13], [[995, 7], [5, 1]])

    def test_a_blow_too_soon_and_a_lane_that_goes_by(self):
        """Live: a blow one tick after its sign hit 12 of 12, two steps in five ticks let no walker out, and a run three wide went by whoever stood at the corner of a boss of five, 6 of 6."""
        from osrskit import encounter as E
        a = lambda tick, where, **k: dict(tell='x', timeline=[dict(tick=0, do='anim', clip='a'), dict(tick=tick, do='damage', where=where)], **k); lane = dict(of='boss', outline=[[-1.5, -7], [1.5, -7], [1.5, 0], [-1.5, 0]])
        f = dict(boss=dict(size=5), attacks=dict(paw=a(1, 'target', pray='melee'), late=a(4, 'target', pray='melee'), ice=a(5, dict(square='T', tiles=1)), ring=a(5, dict(within=4)), run=a(6, lane), led=a(6, lane, before=3), plain=dict(a(1, 'target', pray='melee'), tell='')))
        self.assertEqual(E.soon(f), [('paw', 1, 4), ('ice', 5, 6)]); self.assertEqual(E.goes_by(f), ['run'])

    def test_a_floor_under_a_boulder_is_no_floor(self):
        """The yard of the frozen fortress: 25 tiles of the fight lay under its boxes, and the ways out of the ice were reckoned through them."""
        import json
        from osrskit import encounter as E
        with tempfile.TemporaryDirectory() as t:
            t = Path(t); (t / 'lair/tsps/server/plugins/world/data/unified').mkdir(parents=True); own = lambda i, **k: dict(kind='loc', id=i, fields=dict(sizeX=2, sizeY=1, **k))
            (t / 'lair/tsps/server/plugins/world/data/unified/x.json').write_text(json.dumps(dict(definitions=[own(63500, clipType=2), own(63501, clipType=0)])))
            (t / 'lair/room.json').write_text(json.dumps(dict(rows=[[5039, 1, 1, 10, 0], [63500, 3, 3, 10, 1], [63501, 0, 0, 10, 0], [5039, 2, 2, 22, 0], [5039, 9, 9, 10, 0], [5039, 0, 4, 10, 0, 1]])))
            f = dict(place=dict(floor=[[x, y] for x in range(5) for y in range(5)])); self.assertEqual(E.shut(t, f), {(1, 1), (3, 3), (3, 4)}, 'a boulder of the game, a solid piece of ours turned; not a flat one, not what lies on the ground, not a storey up')
            round_ = dict(place=dict(floor=dict(middle=[2, 2], radius=3))); self.assertEqual(E.shut(t, round_), {(1, 1), (3, 3), (3, 4)}, 'a round floor too')
            self.assertEqual(E.shut(t, {**round_, 'asleep': dict(npc=1), 'when': dict(wake=[[0, 63500, 63501, 3, 3, 10, 1, False]])}), {(1, 1)}, "what gives way when he gets up is in nobody's way")

    def test_what_changes_goes_back_by_place(self):
        """Pieces with one number stand in many places, and a place can change twice: afterwards everything is what it was first."""
        js = (Path(__file__).parents[1] / 'extra/Encounter.plugin.js').read_text(encoding='utf8'); cut = lambda a, b: js[js.index(a):js.index(b)]; code = cut('/** By place, not by number', 'function lay(') + cut('/** What changes, as the map has it', '// ---------------------------------------------------------------- what a row')
        run = 'const out = []; const loc = (x, y) => x + "," + y; const core = { GameObject: function (id, at, s, r) { this.t = at + ":" + id + ":" + r; }, ObjectManager: { register: (o) => out.push(o.t) }, MapObjects: { get: (id) => id === 5 ? { getFace: () => 2 } : null, remove() {} } };' + code + '''
          const f = { scene: 0, now: new Map(), d: { when: { wake: [[0, 5, 9, 1, 1, 22, 0, false], [30, 7, 8, 2, 1, 22, 1, false], [30, 7, 8, 3, 1, 22, 2, false], [60, 7, 6, 1, 1, 22, 3, false]] } } };
          for (const [, b, id, x, y, s, r] of f.d.when.wake) become(f, b, id, x, y, s, r); const went = out.splice(0); asItWas(f); const back = out.splice(0); asItWas(f); console.log(JSON.stringify([went, back, out]));'''
        import json, subprocess
        went, back, more = json.loads(subprocess.run(['node', '-e', run], capture_output=True, text=True, check=True).stdout)
        self.assertEqual(went, ['1,1:9:0', '2,1:8:1', '3,1:8:2', '1,1:6:3']); self.assertEqual(back, ['1,1:5:2', '2,1:7:1', '3,1:7:2'], 'and lies as the map had it'); self.assertEqual(more, [])

    def test_who_has_his_back_to_something_never_turns(self):
        """"looks": "south" in "place": whoever stands where, he faces one way, his outline lies that way, and he follows nobody with his eyes. Without it he turns as ever."""
        import json, subprocess
        js = (Path(__file__).parents[1] / 'extra/Encounter.plugin.js').read_text(encoding='utf8').splitlines(); line = lambda a: next(q for q in js if q.startswith(a))
        run = 'let tick = 0, storey = 0; const core = { Location: function (x, y) { this.at = [x, y]; } };' + '\n'.join(map(line, ('const loc =', 'const LOOKS', 'function turnTo', 'const WAYS', 'const toMate', 'const wayTo'))) + '''
          const seen = (place, at) => { const out = [], mate = { getLocation: () => ({ getX: () => at[0], getY: () => at[1] }) }, npc = { getLocation: () => ({ getX: () => 10, getY: () => 10 }), forcePositionToFace: (q) => out.push(q), setMobileInteraction: (p) => out.push(p === mate) }, f = { npc, mate, d: { place, boss: { size: 3 } } }; turnTo(f, at); mind(f, mate); const [x, y] = out[0].at; return [Math.sign(x - 10), Math.sign(y - 10), out[1], wayTo(f, {}), askew(f, 0)]; };
          console.log(JSON.stringify([seen({ looks: "south" }, [11, 30]), seen({ looks: "south" }, [30, 11]), seen({}, [11, 30]), seen({ looks: "west" }, [30, 11])]));'''
        a, b, free, west = json.loads(subprocess.run(['node', '-e', run], capture_output=True, text=True, check=True).stdout)
        self.assertEqual(a, b, 'the same whoever stands where'); self.assertEqual(a[:3], [0, -1, False]); self.assertFalse(a[4]); self.assertEqual(free[:3], [0, 1, True]); self.assertEqual(west[:3], [-1, 0, False])

    def test_a_bridge_has_a_floor_of_its_own(self):
        """The client draws no floor piece on an upper storey that has no floor there: a bridge tile gets the invisible one."""
        from osrskit import mapout
        with tempfile.TemporaryDirectory() as t:
            m = mapout.Map(); m.tile(6400, 6400, high=0, rgb='4a6a28'); m.tile(6400, 6400, plane=1, high=176, flags=2); m.tile(6401, 6400, plane=1, high=176, flags=2, over=5); n, = m.write(t); b = (Path(t) / f'{n}.pack').read_bytes(); g = lambda o: int.from_bytes(b[o:o + 4], 'big', signed=True); d = b[28 + g(20):]; o, T = 0, {}
            for k in ((p, x, y) for p in range(4) for x in range(64) for y in range(64)):
                q = T[k] = []
                while (v := int.from_bytes(d[o:o + 2], 'big')) > 1:
                    o += 2; q.append(v)
                    if v <= 49: q.append(int.from_bytes(d[o:o + 2], 'big')); o += 2
                o += 3 if v else 2
            self.assertEqual((T[1, 0, 0], T[1, 1, 0], T[1, 2, 0]), ([2, 43, 51], [2, 6, 51], []))

    def test_a_covered_face_is_pushed_under(self):
        from osrskit import export as E
        from osrskit.model import Model
        V = [(-10, -100, -5), (10, -100, -5), (0, -120, -5)] ; m = Model.new(V, [(0, 1, 2)], [100], [1, 1, 1]); n = np.cross(m.V[1] - m.V[0], m.V[2] - m.V[0]); q = E.sunk(m, {0: 6}); d = (q.V[q.F[0]] - m.V[m.F[0]]) @ (n / np.linalg.norm(n))
        self.assertTrue((np.abs(d + 7) < 1e-6).all()); self.assertEqual(len(q.L), len(q.V))

    def test_finds_a_trade_on_the_map(self):
        import contextlib, io
        from osrskit import scenery as S
        o = io.StringIO()
        with contextlib.redirect_stdout(o): h = S.where(['lathe', 'anvil'], 6)
        self.assertIn((2280, 3227, 3438, 0), {q[:4] for q in h}, 'the lathe of the Varrock workshop'); self.assertIn('Lathe', o.getvalue())
        self.assertIn(2280, {r[0] for r in S.standing_at(3227, 3438, 0)})

    def test_a_wall_piece_is_defined_as_the_client_looks_it_up(self):
        from osrskit.asset import defined
        self.assertEqual([defined(s) for s in (0, 2, 4, 5, 8, 10, 11, 22)], [0, 2, 4, 4, 4, 10, 10, 22])

    def test_tests_a_blockout_that_has_no_clips(self):
        import contextlib, io, json, shutil
        from osrskit import bare as B, lineup as L
        with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
            d = Path(t) / 'block'; d.mkdir(); shutil.copy(KIT.parent / 'examples/kype/model.bin', d)
            (d / 'asset.json').write_text(json.dumps(dict(name='Block', kind='creature', size=3, models=['model.bin'], clips={}, peers=[410], lineup=[15502, 9258, 4005, 12490])))
            key = lambda out: json.loads(Path(out + '.key.json').read_text()); k = key(L.make(str(d), t + '/a', bare=True))
            self.assertEqual(k['places'][k['ours'] - 1], 'OURS Block'); who = {x.split()[0] for x in k['places']}; self.assertTrue({'15502', '4005'} <= who and not who & {'9258', '12490'}, 'a shield in the list is left out, and its place filled'); self.assertEqual(len(who), 4)
            (d / 'asset.json').write_text(json.dumps(dict(name='Block', kind='creature', size=3, models=['model.bin'], clips={}, peers=[410])))
            B.memory([str(d)], t + '/m'); k = key(t + '/m'); self.assertEqual((len(k['places']), [k['places'][i - 1] for i in k['ours']]), (12, ['OURS block']))

    def test_draws_ours_and_more_actors_than_a_tile_holds(self):
        from osrskit import stage
        from osrskit.asset import game
        from osrskit.overlay import Overlay
        g = game(); m = beast()[0].finish(quiet=True); o = Overlay(); n = o.npc(dict(name='t', size=2, animations=[-1] * 15), {0: m.encode()}); s = stage.Scene(o.build())
        hs = [s.npc(n, 2)] + [s.npc(i, 2, g.npc(i)['animations'][0]) for i in (3423, 2100, 2907, 5816, 1060, 2909)]; s.shoot('b', 'side', [0], 2, only=[], near=5)
        for i, h in enumerate(hs): s.shoot(i, 'side', [2], 2, only=[h], near=5)
        r = s.run()
        for i in range(len(hs)): self.assertIsNotNone(stage.subject_box(r[i][2], r['b'][0]), f'actor {i} is missing')

    def test_a_real_place_is_a_donor_with_both_its_storeys(self):
        """Its ground and its pieces come over, the second storey of its cliffs too; and the same tiles go to the picture and to the map."""
        import json
        from osrskit import ground as G, mapout as M, scenery
        T, U, L = G.place((1256, 9502, 0), 12); self.assertTrue(U); self.assertEqual({q[5] for q in L}, {0, 1}); self.assertFalse(any('flags' in t for t in T.values()))
        top = next(q for q in L if q[5]); self.assertIn(top[:5], [(i, dx, dy, sh, r) for i, _, dx, dy, sh, r in scenery.standing_at(1256, 9502, 1, 12)])
        with tempfile.TemporaryDirectory() as t:
            t = Path(t); (t / 'land.py').write_text("tile = lambda x, y: dict(under=33, high=240) if 0 <= x < 5 and 0 <= y < 5 else None\nupper = lambda x, y: dict(over=36, shape=0, turn=0) if x == 4 and 0 <= y < 5 else None\n")
            (t / 'ensemble.json').write_text(json.dumps(dict(name='t', room=[5, 5], land='land.py', pieces=[dict(use=top[0], at=[4, 2], shape=top[3], rot=top[4], plane=1), dict(use=1276, at=[1, 1], shape=10)])))
            R = scenery.Room(str(t)); s = R.scene(); self.assertTrue(s)
            (t / 'room.json').write_text(json.dumps(dict(room=[5, 5], tiles=[[0, 0, dict(under=33)], [4, 0, dict(over=36), 1]], rows=[[1276, 1, 1, 10, 0], [top[0], 4, 2, top[3], top[4], 1]], own={}))); m = M.Map(); m.stamp(t / 'room.json', (72 * 64, 72 * 64))
            self.assertIn((72 * 64 + 4, 72 * 64, 1), m.T); self.assertIn((72 * 64, 72 * 64, 0), m.T)

    def test_a_bank_stands_above_level_water(self):
        from osrskit import ground as G
        T = {(x, y): dict(under=33, high=240, **(dict(over=155) if -1 <= x <= 1 else {})) for x in range(-9, 10) for y in range(-9, 10)}; G.bank(T, 155, 104, humps=0)
        self.assertEqual({T[x, y]['high'] for x in (-1, 0, 1, 2) for y in range(-9, 10)}, {240}, 'every corner of the water is level'); self.assertEqual(T[6, 0]['high'], 344); self.assertTrue(240 < T[3, 0]['high'] < 344)

    def test_a_coast_is_cut_along_the_tile(self):
        from osrskit.ground import coast
        west = lambda x, y: x < 0; self.assertEqual(coast(west, 0), (6, 0)); self.assertEqual(coast(lambda x, y: x < 0 or y < 0, 0), (1, 0)); self.assertIsNone(coast(lambda x, y: False, 0)); self.assertEqual(coast(lambda x, y: x < 0 or x > 0, 0), (0, 0))

    def test_a_pet_is_cut_from_its_boss(self):
        """Parts go, a head goes on joints of its own, a clip runs quicker; and its item is drawn."""
        import json, shutil
        from osrskit import pets, kinds; from osrskit.asset import read_clip
        d = KIT.parent / 'examples/ferryman'; m = Model.load(d / 'model.bin'); n = int(np.bincount(m.L).argmax()); w = pets.without(m, [n]); self.assertTrue(0 < len(w.F) < len(m.F)); self.assertFalse((w.L[w.F] == n).any())
        r = Rig('p'); r.joint('all', None, (0, 20, 0)); c = pets.carry(m, {n: 'all'}, r, (0, 5, 0)); self.assertEqual(set(c.L.tolist()), {1, 2}); self.assertEqual(len(c.F), int((m.L[m.F] == n).all(1).sum()) + 1)
        with tempfile.TemporaryDirectory() as t:
            t = Path(t); long = sum(read_clip(d / 'clips/walk')['lengths']); self.assertLess(pets.quicker(d / 'clips/walk', t / 'clips/walk', .5), long * .7); shutil.copytree(d / 'clips/idle', t / 'clips/idle'); m.save(t / 'model.bin'); pets.cut(m, [n], .3).save(t / 'item.bin')
            (t / 'asset.json').write_text(json.dumps(dict(name='P', kind='creature', size=1, scale=[24, 24], models=['model.bin'], clips=dict(idle='clips/idle', walk='clips/walk'), item=dict(model='item.bin', zoom=2500)))); self.assertEqual([i.size for i in kinds.icon(str(t))], [(300, 264), (300, 72)])

    def kind(self, kind, a, b, n, same=(), **k):
        """Two real ones of a kind: as many pictures as the sheet needs, of one size, something in each, and never twice the same."""
        from osrskit import kinds as K
        P = K.KINDS[kind]([a, b], **k); self.assertEqual([len(p) for p in P], [n, n])
        for i, (x, y) in enumerate(zip(*P)):
            self.assertEqual(x.size, y.size, f'{kind} {i}'); d = np.abs(np.asarray(x.convert('RGB')).astype(int) - np.asarray(y.convert('RGB'))).max(2) > 4; self.assertGreater(d.mean(), .002, f'{kind} {i}: nothing to see, or twice the same')
            if i in same: self.assertLess(d.mean(), .6, f'{kind} {i}: the ground should be the same under both')
        return P

    def test_kind_worn(self): self.kind('worn', [28933, 28936, 28939], [26225, 26221, 26223], 4, (0, 1), wear=dict(hands=7462, feet=11836))
    def test_kind_held(self): self.kind('held', 28988, 29796, 3, (0, 1, 2), wear=dict(hands=7462, feet=11836))
    def test_kind_icon(self): self.kind('icon', 28988, 29796, 2, (0, 1))
    def test_kind_person(self): self.kind('person', 14908, 14912, 2, (0, 1))
    def test_kind_pet(self): self.kind('pet', 12014, 3099, 3, (0, 1, 2))
    def test_kind_head(self): self.kind('head', 14908, 14912, 3, (0, 1, 2))
    def test_kind_room(self): self.kind('room', [2967, 3213, 1], [2845, 3369, 0], 1)
    def test_kind_lair(self): self.kind('lair', [1365, 4505, 0], [3039, 6455, 0], 2)
    def test_kind_fight(self): self.kind('fight', [3214, 9937, 0, 7416], [3091, 9799, 0, 8195], 2)
    def test_kind_panel(self): self.kind('panel', 754, dict(bar=['Moss giant', 34, 60]), 1, (0,), words=False)
    def test_kind_effect_hit(self): self.kind('effect', 3255, 2852, 6, range(6))
    def test_kind_effect_flight(self): self.kind('effect', 3254, 2936, 6, range(6), flight=True)

    def test_a_frozen_copy_carries_what_the_chapters_name(self):
        """Every trial a chapter sends a maker to exists here and comes along; the copy has the same hash."""
        import re; from osrskit import freeze as Z
        root = Z.ROOT; text = ' '.join(p.read_text(encoding='utf8') for p in [root / 'START.md', root / 'METHOD.md', *(root / 'craft').glob('*.md')])
        if not (root / 'trials').exists(): self.skipTest('no trials here')
        self.assertEqual([n for n in set(re.findall(r'trials/[\w/.*-]*[\w*]', text)) if not list(root.glob(n))], [])
        got = {p.relative_to(root).as_posix() for p in Z.carried(root)}; self.assertTrue(any('last-landing-3' in g for g in got)); self.assertFalse([g for g in got if g.endswith('.mp4')])

    def test_an_export_knows_its_source(self):
        """A piece whose clip was changed after its export is named, one that was not is not."""
        import json; from osrskit import export as X
        with tempfile.TemporaryDirectory() as t:
            t = Path(t); s = t / 'boss'; (s / 'clips/hit').mkdir(parents=True); (s / 'clips/hit/frame_1_0.dat').write_bytes(b'one'); (s / 'model.bin').write_bytes(b'm'); (s / 'asset.json').write_text('{"name": "b", "models": ["model.bin"], "clips": {"hit": "clips/hit", "idle": 808}}')
            e = t / 'export/boss'; e.mkdir(parents=True); (e / 'made_from.json').write_text(json.dumps(dict(folder=X._from(s, e), hash=X.source(s)))); self.assertEqual(X.stale(t / 'export'), [])
            (s / 'clips/hit/frame_1_0.dat').write_bytes(b'two'); self.assertEqual(X.stale(t / 'export'), ['boss']); (s / 'asset.json').unlink(); self.assertEqual(X.stale(t / 'export'), [])

    def test_an_effect_knows_its_clip(self):
        """An effect whose caster got a new clip says so."""
        import json; from osrskit import effects as E
        with tempfile.TemporaryDirectory() as t:
            t = Path(t); c = t / 'boss/clips/hit'; c.mkdir(parents=True); (c / 'frame_1_0.dat').write_bytes(b'one'); (t / 'boss/asset.json').write_text('{"name": "b", "models": [], "clips": {"hit": "clips/hit", "idle": 808}}'); (t / 'spit').mkdir()
            (t / 'spit/asset.json').write_text('{"name": "s", "kind": "effect", "parts": {}, "attack": {"caster": "../boss", "seq": [["hit", 0], ["idle", 60]]}}'); a = E.Asset(t / 'spit'); self.assertEqual(E.stale(a), []); self.assertEqual(list(E.stamp(a)), ['hit'])
            (t / 'spit/filmed.json').write_text(json.dumps(E.stamp(a))); self.assertEqual(E.stale(a), []); (c / 'frame_1_0.dat').write_bytes(b'two'); self.assertEqual(len(E.stale(a)), 1)

    def test_kind_thing(self):
        """And the player stands beside a small one and a large one, though they are drawn in one go."""
        from osrskit import kinds as K
        from osrskit.asset import game
        big = next(i for i in K.COMPANY['works'] if tuple(game().obj(i)['size']) != tuple(game().obj(47543)['size'])); P = self.kind('thing', 47543, big, 3); self.assertEqual([len({im.getpixel(q) for q in ((0, 0), (371, 0), (0, 299), (371, 299))} | {P[0][0].getpixel((0, 0))}) for p in P for im in p[:2]], [1] * 4, 'one plain ground behind all: no pillar')
        with tempfile.TemporaryDirectory() as t:
            from unittest import mock
            with mock.patch.object(K, 'home', lambda kind, who, k: Path(t) / f'{kind}{who}'), mock.patch.dict(K.KINDS, thing=lambda W, **k: seen.append(W) or [[] for _ in W]): seen = []; K.ahead('thing', [47543, big, 47543])
        self.assertEqual(sorted(map(len, seen)), [1, 2], 'one size, one scene')

    def test_the_command_lines_up_a_weapon_and_its_control(self):
        import json
        from osrskit import kinds as K
        with tempfile.TemporaryDirectory() as t:
            key = lambda n: json.loads(Path(f'{t}/{n}.key.json').read_text()); d = Path(t) / 'g'; d.mkdir(); (d / 'asset.json').write_text(json.dumps(dict(kind='gear', name='T', slot='weapon')))
            K.line(str(d), t + '/c', 2, swap=True, as_='icon'); K.line(str(d), t + '/r', 2, real=4, as_='icon'); c, r = key('c'), key('r')
            self.assertTrue(c['places'][c['ours'] - 1].startswith('CONTROL')); self.assertEqual(sum(p.startswith('CONTROL') for p in c['places']), 1); self.assertEqual(len(set(r['places'])), 4); self.assertFalse(any('OURS' in p for p in r['places']))


    def test_a_real_weapon_laid_up_its_shaft_goes_back_into_the_hand(self):
        from osrskit import gear
        for i in (24417, 23528, 11235, 28338):
            w = gear.Held(i); self.assertGreater(np.linalg.det(w.M), 0)
            for sex, lim in (('m', 1.8), ('f', 3.5)): self.assertLess(np.abs(w.put(w.model, sex).V - gear.worn(i, sex).V).max(), lim)
        P = gear.up(gear.Held(24417).model.V); self.assertGreater(P[:, 1].max(), -P[:, 1].min(), 'the head is up')

    def test_one_stroke_from_hand_to_tip(self):
        """A real mace is one skin above the fist; the same with a ball set on its tip is two, and in warm grey it is mud."""
        from osrskit import gear, stroke
        from osrskit.colour import hsl
        from osrskit.model import Model
        from osrskit.sculpt import Skin
        w = gear.Held(24417); a = stroke.stroke(gear.worn(24417)); self.assertEqual((a['above'], a['mud'], stroke.stroke(gear.worn(28792))['above']), (1, 0, 1)); self.assertGreater(stroke.stroke(gear.worn(28810))['gap'], 1)
        t = gear.up(w.model.V); t = t[t[:, 1].argmax()]; s = Skin(); s.part('b', 50); r = [s.ring((t[0], t[1] + u, t[2]), q, q, 6) for u, q in ((6, 4), (16, 13), (26, 4))]; s.cap(r[0], hsl(6, 1, 30)); s.tube(r, hsl(6, 1, 30)); b = w.put(Model.combine([w.model, s.finish(quiet=True)])); b = stroke.stroke(b)
        self.assertEqual(b['above'], 2); self.assertGreater(b['mud'], .1); self.assertTrue(any('LOOK' in x for x in stroke.report(gear.worn(27660))))

    def test_shape_and_paint_are_crossed(self):
        """Each corner has the shape of one and only colours of the other; the plain ones are untouched; a creature, a weapon and an object."""
        import contextlib, io
        from osrskit import gear, paint
        from osrskit.asset import Asset, game
        E = KIT.parent / 'examples'; col = lambda m: set(np.array(m.d['colors'])[m.solid()].tolist())
        with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
            paint.main([str(E / 'kype'), '15502', t + '/c', '--other', '14859', '--mine', str(E / 'cairnback')]); B = {k: Asset(f'{t}/c/{k}').body() for k in ('oo', 'or', 'ro', 'rr', 'rx', 'ox')}; o, r = Asset(E / 'kype').body(), game().body(15502)
            self.assertEqual(B['oo'].d['colors'], o.d['colors']); self.assertEqual(B['rr'].d['colors'], r.d['colors']); self.assertEqual(B['or'].d['faces'], o.d['faces']); self.assertEqual(B['ro'].d['faces'], r.d['faces'])
            for k, w in (('or', r), ('ro', o), ('rx', game().body(14859)), ('ox', Asset(E / 'cairnback').body())): self.assertTrue(col(B[k]) <= col(w), k)
            self.assertGreater(len(Asset(t + '/c/or').clip('idle')['frames']), 1)
            paint.cross(E / 'weapon-gaolkey', [24417], t + '/w'); a = gear.Gear(t + '/w/or').models('f')[3][0]; self.assertEqual(a.d['faces'], gear.Gear(E / 'weapon-gaolkey').models('f')[3][0].d['faces']); self.assertTrue(col(a) <= col(gear.worn(24417)))
            paint.cross(E / 'scenery-chandlery/wheel', [44620], t + '/o'); self.assertEqual(len(Asset(t + '/o/ro').body().d['faces']), len(game().model(44811).d['faces']))

    def test_one_big_body_and_its_parts(self):
        """Mass: a body is one part, a patch lies outside it, no face is without area; `parts` counts what holds a hundredth of the surface."""
        from osrskit import scenery
        from osrskit.colour import hsl
        from osrskit.mass import Mass
        p = Mass(3); R = p.body((0, 0, 0), [(0, 40), (30, 60), (90, 50), (120, 30)], 14, hsl(6, 2, 30)); m = p.finish(); self.assertEqual(scenery.parts(m)[0], 1); self.assertAlmostEqual(scenery.parts(m)[1], 1.0, places=3)
        self.assertGreater(np.linalg.norm(np.array(p.on(R, 3, 1.5, 6))[[0, 2]]), np.linalg.norm(np.array(p.on(R, 3, 1.5, 0))[[0, 2]]) + 3)
        p.patch(R, [(1, .8), (3, .8), (3.5, 2), (2, 2.4), (.8, 2)], hsl(0, 0, 10)); p.lump((90, 0, 0), (20, 30, 20), 8, hsl(6, 2, 40)); m = p.finish(); self.assertEqual(scenery.parts(m)[0], 3)
        a, b, c = (np.array(m.V, float)[np.array(m.F)[:, i]] for i in range(3)); self.assertGreaterEqual(np.linalg.norm(np.cross(b - a, c - a), axis=1).min(), 1)

    def test_the_stock_of_effects(self):
        """The game's own pieces, face for face; a cloud grows and dissolves; what is broken is closed; none has a face without area."""
        import contextlib, io
        from osrskit import fxstock as S
        from osrskit.effects import Fx
        from osrskit.rig import Rig
        def one(make, r=60):
            f, g = Fx(), Rig('x'); g.joint('floor', None, (0, 0, 0)); f.part('p', 'floor')
            with contextlib.redirect_stdout(io.StringIO()): make(f); m = f.done(g); d = m.drawn(); m.d.update(faces=[q for q, k in zip(m.d['faces'], d) if k], alpha=[q for q, k in zip(m.d['alpha'], d) if k])          # without the pins
            a, b, c = (np.array(m.V, float)[np.array(m.F)[:, i]] for i in range(3)); self.assertGreater(np.linalg.norm(np.cross(b - a, c - a), axis=1).min(), .5); return m
        self.assertEqual(len(one(lambda f: S.ball(f, (0, 0, 0), 40, 1)).F), 48); self.assertEqual(len(one(lambda f: S.star(f, (0, 0, 0), 60, 1)).F), 60); one(lambda f: S.drop(f, (0, 0, 0), (0, 0, 60), 14, 1)); one(lambda f: S.chip(f, (0, 0, 0), 24, 1))
        m = one(lambda f: S.soft(f, 'glow', 60, 1)); self.assertEqual(sorted(set(m.d['alpha'])), sorted(set(a + (a % 8 == 6) for a in S.SOFT))); self.assertLessEqual(set(m.V[:, 1].tolist()), {0, -3})
        m = one(lambda f: S.shell(f, [(0, 30), (20, 34), (40, 20)], .1, .4, 1)); e = np.sort(np.array(m.F)[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2), axis=1); self.assertTrue((np.unique(e, axis=0, return_counts=True)[1] == 2).all(), 'closed')
        f, g = Fx(), Rig('x'); g.joint('floor', None, (0, 0, 0)); pose = S.puff(f, g, 'dust', (0, 20, 0), 40, 1); self.assertGreater(pose(29)['dust0.scale'][0], 1.7 * pose(0)['dust0.scale'][0]); self.assertEqual((pose(5)['dust.fade'], pose(-1)['dust0.scale'][0]), (0, .02)); self.assertGreater(pose(29)['dust.fade'], .95)

    def test_a_fight_film_plays_marks_on_him_every_time_and_slow_ones_slowly(self):
        """In one slot the second mark takes the first away even before either has begun; "stretch" is laid on the clips as `adopt` lays it."""
        import inspect
        from osrskit import fightfilm as F
        T = F.Things.__new__(F.Things); T.clip, T.spot, T.slow = {5: 'a', 7: 'b'}, {9: ('m', 7, {})}, {}
        T.stretch(dict(boss=dict(clips=dict(slam=dict(seq=5))), graphics=dict(ring=dict(id=9)), stretch=dict(slam=150, ring=120))); self.assertEqual(T.slow, {5: 150, 7: 120})
        self.assertIn('k = len(L); L.append(', inspect.getsource(F))

if __name__ == '__main__':
    unittest.main(verbosity=1)
