"""One closed skin pulled out of a block (osrskit/pull.py): it checks itself after every operation; here: that each operation really runs and does what it says, that the check does catch a torn skin,
that what would tear is refused and leaves the skin as it was, and that a skin passing through itself is seen."""
import copy, random, sys, tempfile, unittest
from pathlib import Path
import numpy as np
KIT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(KIT))
from osrskit.model import Model
from osrskit.pull import Skin, Torn, ring


def vol(s): return sum(np.dot(s.centre(f), np.cross(s.P[a], s.P[b])) for f, p in s.F.items() for a, b in zip(p, p[1:] + p[:1])) / 6
def half(): return Skin([(0, 0, -10), (10, 0, -10), (10, 0, 10), (0, 0, 10)], (0, 20, 0))
def whole(): return Skin([(-10, 0, -10), (10, 0, -10), (10, 0, 10), (-10, 0, 10)], (0, 20, 0), seam=False)


class Offline(unittest.TestCase):
    def test_each_operation(self):
        for b in (half, whole): s = b(); assert len(s.F) == 6 and vol(s) > 0 and (b is whole or len(s.named('seam')) == 1), vol(s)
        s = half(); t = s.at((5, 20, 0), (0, 1, 0)); t = s.pull(t, by=(0, 10, 0), scale=.5); assert abs(vol(s) - (4000 + 10 * (200 + 50 + 100) / 3)) < 1, vol(s)                 # a pull at the seam: no wall there
        assert len(s.walls) == 3 and all(abs(s.P[i][0]) < 1e-9 for f in s.named('seam') for i in s.F[f])
        t = s.pull(t, to=[(0, 40, -8), (4, 40, -9), (9, 40, -5), (9, 40, 5), (4, 40, 9), (0, 40, 8)]); assert len(s.F[t]) == 6                                                   # another number of corners
        side = s.at((10, 10, 0), (1, 0, 0)); arm = s.limb(side, [ring((20 + 10 * i, 10, 0), 5, 5, 6, (1, 0, 0), side=(0, 1, 0)) for i in range(3)]); s.tip(arm, (55, 10, 0)); v = vol(s)
        s.mirror(); assert abs(vol(s) - 2 * v) < 1e-6
        s = whole(); e = s.edge((10, 10, 10)); assert len(s.loop(e)) == 4 and len(s.F) == 10 and abs(vol(s) - 8000) < 1e-6                                                       # round a closed body
        s = half(); s.loop(s.edge((10, 10, 10)), .3); assert len(s.F) == 9 and abs(vol(s) - 4000) < 1e-6                                                                          # ends at the seam
        top = s.at((5, 20, 0), (0, 1, 0)); a, b = s.split(top, (5, 20, -10), (5, 20, 10)); m = s.merge([a, b]); s.sink(m, 5, .4, paint=7); assert vol(s) < 4000 and any(s.col[f] == 7 for f in s.F) and s.hollows()
        s = whole(); u = s.inset(s.at((0, 20, 0), (0, 1, 0)), .5); d = s.inset(s.at((0, 0, 0), (0, -1, 0)), .5); s.bridge(u, d); assert s.holes == 1 and abs(vol(s) - 6000) < 1, vol(s)          # a tunnel
        s = whole(); f = s.at((0, 10, -10), (0, 0, -1)); n = len(s.F); w = s.tuft(f, s.edge((0, 20, -10), f), (0, 18, -20)); assert len(w) == 3 and len(s.F) == n + 3 and vol(s) > 8000
        s = whole(); s.weld(*s.edge((10, 10, 10))); s.move((10, 0, -10), by=(3, 0, 0))

    def test_a_tear_is_seen(self):
        for tear in (lambda s: s.drop(next(iter(s.F))), lambda s: s.F.update({next(iter(s.F)): s.F[next(iter(s.F))][::-1]}), lambda s: s.face([s.point((0, 0, q)) for q in range(3)])):
            s = whole(); tear(s)
            try: s.check()
            except Torn: continue
            raise AssertionError('a tear was not seen')

    def test_a_leg_needs_a_face_beside_the_middle(self):
        s = half()
        with self.assertRaises(Torn) as e: s.pull(s.at((5, 0, 0), (0, -1, 0)), to=ring((5, -20, 0), 3, 3, 5))
        self.assertIn('split', str(e.exception)); s = half(); s.split(s.at((5, 0, 0), (0, -1, 0)), (4, 0, -10), (4, 0, 10)); s.pull(s.at((8, 0, 0), (0, -1, 0)), to=ring((7, -20, 0), 3, 3, 5)); s.mirror(); self.assertEqual(s.holes, 0)

    def test_a_ring_at_the_middle_keeps_its_order(self):
        """At the seam the ring's first and last place are the two on the middle line, whichever way round it was given."""
        R = [(0, 40, -8), (4, 40, -9), (9, 40, -5), (9, 40, 5), (4, 40, 9), (0, 40, 8)]
        for to in (R, R[::-1]):
            s = half(); t = s.pull(s.at((5, 20, 0), (0, 1, 0)), to=to); s.mirror(); self.assertEqual(s.holes, 0); self.assertFalse(s.through()); self.assertAlmostEqual(max(p[1] for p in s.P), 40); V = s.tris()[0]; self.assertEqual(sorted({(abs(x), z) for x, y, z in np.asarray(V).tolist() if y == 40}), sorted({(x, z) for x, _, z in R}))

    def test_thrown_together(self):
        count = {}                                                                                                                                                                  # thrown together: 60 bodies, 40 operations each
        for seed in range(60):
            R = random.Random(seed); s = half() if seed % 2 else whole()
            for _ in range(40):
                fs = [f for f in s.F if 'seam' not in s.names[f]]; f = R.choice(fs); k = R.choice('pull pull group inset sink tip tuft add split loop merge move'.split()); keep = copy.deepcopy(s.__dict__); j = lambda: R.uniform(-4, 4)
                nb = [s.edges()[b, a] for a, b in zip(s.F[f], s.F[f][1:] + s.F[f][:1])]; nb = [g for g in nb if 'seam' not in s.names[g]]
                try:
                    if k == 'pull': s.pull(f, by=s.normal(f) * 5 + [j(), 0, 0], scale=.8, turn=((0, 1, 0), 20))
                    if k == 'group' and nb: s.pull([f, nb[0]], by=s.normal(f) * 5, scale=.9)
                    if k == 'inset': s.inset(f)
                    if k == 'sink': s.sink(f, 2)
                    if k == 'tip' and len(s.F) > 20: s.tip(f, s.centre(f) + s.normal(f) * 6)
                    if k == 'tuft': s.tuft(f, R.choice([(a, b) for a, b in zip(s.F[f], s.F[f][1:] + s.F[f][:1])]), s.centre(f) + s.normal(f) * 6)
                    if k == 'add': s.add((s.F[f][0], s.F[f][1]), .4)
                    if k == 'split' and len(s.F[f]) > 3: s.split(f, s.F[f][0], s.F[f][2])
                    if k == 'loop': s.loop((s.F[f][0], s.F[f][1]), .4)
                    if k == 'merge' and nb: s.merge([f, nb[0]])
                    if k == 'move': s.move(s.F[f][0], by=(0, j(), j()))
                    count[k] = count.get(k, 0) + 1
                except Torn as e: s.__dict__.update(keep); count['refused ' + k] = count.get('refused ' + k, 0) + 1                                                                 # what would tear is refused, the skin before it is whole
                s.check()
            s.mirror() if seed % 2 else None; V, T, C, L = s.tris(); e = {}
            for t in T:
                for q in zip(t, np.roll(t, -1)): assert tuple(q) not in e; e[tuple(q)] = 1
            assert all((b, a) in e for a, b in e), 'open after triangles'
        self.assertTrue(all(count.get(k, 0) > 20 for k in 'pull group inset sink tip tuft add split loop merge move'.split()), count)

    def test_names_and_passing_through(self):
        s = whole(); f = s.pull(s.at((0, 20, 0), (0, 1, 0)), by=(0, 10, 0), name='up'); assert s['up.end'] == f and len({s[f'up.{i}'] for i in range(4)}) == 4 and not s.through()
        with self.assertRaises(Torn): s['down.1']
        s = whole(); f = s.limb(s.at((10, 10, 0), (1, 0, 0)), [ring(c, 3, 3, 6, d, side=(0, 0, 1)) for c, d in (((25, 12, 0), (1, .3, 0)), ((35, 30, 0), (0, 1, 0)), ((25, 45, 0), (-1, .3, 0)), ((5, 45, 0), (-1, -.3, 0)))]); assert not s.through(), s.through()
        s.pull(f, to=ring((0, 12, 0), 3, 3, 6, (0, -1, 0), side=(0, 0, 1))); s.check(); assert s.through(), 'an arm put into its own trunk was not seen'

    def test_saved(self):
        """What is saved is what was made: feet on 0, as tall as asked, faces outward, every joint with its label."""
        s = half(); t = s.pull(s.at((5, 20, 0), (0, 1, 0)), by=(0, 10, 0), scale=.5, joint='head'); s.tip(t, (0, 50, 0), joint='head'); s.mirror()
        with tempfile.TemporaryDirectory() as d: s.save(Path(d) / 'model.bin', ['hips', 'head'], height=100); m = Model.load(Path(d) / 'model.bin')
        V = m.V * [1, -1, 1]; T = V[m.F]; self.assertEqual((V[:, 1].min(), V[:, 1].max()), (0, 100)); self.assertEqual(set(m.L.tolist()), {1, 2}); out = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); self.assertGreater(abs((T[:, 0] * out).sum()), 0); self.assertGreater(-(T[:, 0] * out).sum(), 0)


if __name__ == '__main__': unittest.main(verbosity=1)
