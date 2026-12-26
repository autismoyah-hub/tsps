"""The measures of movement (osrskit/pace.py): the table, the lines, and the clip that goes in jerks. No drawing, no game cache."""
import sys, unittest
from pathlib import Path
from types import SimpleNamespace
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from osrskit import pace


class Box:
    """A box of eight points in two parts, enough for `read`: every face solid."""
    V = np.array([(x, -y, z) for x in (-50, 50) for y in (0, 100) for z in (-50, 50)], float); F = np.array([(0, 1, 2), (1, 3, 2), (4, 6, 5), (5, 6, 7), (0, 4, 1), (1, 4, 5), (2, 3, 6), (3, 7, 6)]); C = np.array([1, 1, 1, 1, 2, 2, 3, 3]); L = np.zeros(8, int)
    def solid(s): return np.ones(len(s.F), bool)


def read(way, lengths):
    """`read` of the box moved up by each number of `way`."""
    from osrskit import check; m = Box(); old = check.poses, pace.soles; check.poses = lambda m_, c: [m.V - (0, y, 0) for y in way]; pace.soles = lambda *_: []
    try: return pace.read(m, dict(lengths=lengths))
    finally: check.poses, pace.soles = old


class Pace(unittest.TestCase):
    def test_table(self):
        T = pace.table(); n = {k: sum(x['kind'] == k for x in T) for k in ('attack', 'special', 'walk', 'death')}; self.assertGreater(n['attack'], 200); self.assertGreater(n['walk'], 150); self.assertGreater(n['death'], 130); self.assertTrue(all(x['seq'] >= 8230 for x in T))

    def test_a_real_one_is_like_itself(self):
        """Of the real ones about one in ten is outside on any one measure, by the way the lines are made."""
        A = [x for x in pace.table() if x['kind'] == 'attack']; out = [sum(pace.beside({k: v for k, v in x.items() if v is not None}, 'attack', x['size'])['rows'][k][4] for x in A) / len(A) for k in ('cycles', 'still', 'speed')]
        for o in out: self.assertLess(abs(o - .1), .06)

    def test_jerks(self):
        even = read(list(range(0, 21)) + list(range(20, -1, -1)), [2] * 42); jerky = read([0, 0, 0, 0, 0, 20, 20, 20, 20, 0, 0], [8] * 11)
        self.assertFalse(pace.beside(dict(even, step=.4, bend=.3), 'attack', 3)['jerks']); self.assertTrue(pace.beside(dict(jerky, step=.4, bend=.3), 'attack', 3)['jerks']); self.assertGreater(jerky['still'], .6); self.assertEqual(jerky['cycles'], 88)

    def test_few_real_ones_go_in_jerks(self): self.assertLess(pace.beside(dict(still=.9, burst=.9), 'attack', 3)['jerky'], .1)

    def test_kinds(self): self.assertEqual([pace.kind_of(x) for x in ('attack', 'attack2', 'walk', 'run', 'death', 'special1', 'idle', 'block', 'special_warn', 'lockup_full')], ['attack', 'attack', 'walk', 'walk', 'death', 'special', None, None, None, None])

    def test_tones(self):
        m = Box(); self.assertAlmostEqual(pace.tones(m), 2.83, delta=.2); self.assertIsNone(pace.tones_line(m)); m.V = np.random.default_rng(1).random((60, 3)); m.F = np.arange(60).reshape(20, 3); m.C = np.arange(20); m.V = np.tile(np.eye(3), (20, 1)) * 10; self.assertAlmostEqual(pace.tones(m), 20, delta=.01); self.assertIn('20 tones', pace.tones_line(m))


if __name__ == '__main__': unittest.main()
