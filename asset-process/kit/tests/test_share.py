"""How far the body goes (osrskit/share.py): the table, the measures on a clip whose way is known, and what `check` says of it. No drawing, no game cache."""
import sys, unittest
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from osrskit import share
from osrskit.asset import Asset
from osrskit.rig import rot

EX = Path(__file__).resolve().parents[2] / 'examples'


class Share(unittest.TestCase):
    def test_table(self):
        T = share.table(); self.assertGreater(len(T), 250); hits = [x for x in T if x['hit'] and x['kind'] == 'attack']; self.assertGreater(sum(x['build'] == 'two' for x in hits), 60)
        for x in T: self.assertIn(x['build'], ('two', 'four', 'none')); self.assertGreaterEqual(x['fwd'], 0)

    def test_a_real_one_is_like_itself(self):
        """A quarter of the real ones lies under the lowest quarter on any one measure; three measures at once are rarer than one."""
        X = [x for x in share.table() if x['hit'] and x['kind'] == 'attack' and x['build'] == 'two']; n = [len(share.beside(x)['short']) for x in X]
        self.assertLess(np.mean([k >= 3 for k in n]), .4); self.assertGreater(np.mean([k >= 1 for k in n]), np.mean([k >= 3 for k in n]))

    def test_more_body_is_never_shorter(self):
        s = {k: 0. for k in share.WORDS} | dict(build='two'); self.assertEqual(share.beside(s)['short'], list(share.SIX)); self.assertEqual(share.beside({**s, **{k: 900. for k in share.SIX}})['short'], [])

    def test_a_turn_is_measured_as_it_was_put_in(self):
        A = np.random.default_rng(1).random((12, 3)) * 40; self.assertAlmostEqual(share.angle(share.rigid(A, A @ rot(0, 20, 0).T + 5)), 20, delta=.1); self.assertAlmostEqual(share.angle(share.rigid(A, A + 9)), 0, delta=.1)

    def test_builds(self):
        for n, clip, build in (('knellkeeper', 'attack', 'two'), ('wickstalker', 'attack', 'four'), ('pelagios', 'attack2', 'four'), ('grasping-sun', 'attack', 'none')):
            a = Asset(EX / n); c = a.clip(clip); s = share.share(a.body(), c, share.of(a, c)); self.assertEqual(s['build'], build, n)
            for k in share.WORDS:
                if k in s: self.assertTrue(0 <= s[k] < (181 if k in share.DEG else 5), f'{n} {k} {s[k]}')

    def test_says_it_of_attacks_only(self):
        a = Asset(EX / 'pelagios'); self.assertEqual(share.lines(a, 'walk'), []); self.assertEqual(share.lines(a, 'no such clip'), []); self.assertEqual(share.lines(Asset(EX / 'cairnback'), 'attack'), [])          # far enough, nothing to say
        w = share.lines(Asset(EX / 'cairnback'), 'attack', True); self.assertEqual(len(w), 1 + len(share.WORDS)); self.assertIn('on four legs', w[0])


if __name__ == '__main__': unittest.main()
