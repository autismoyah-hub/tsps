"""An old attack given a body (osrskit/struck.py): the hit stays, the feet that stand stay, it ends as it began, and the old files are not touched. No drawing, no game cache."""
import shutil, sys, tempfile, unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from osrskit import share, struck
from osrskit.asset import Asset

EX = Path(__file__).resolve().parents[2] / 'examples'
from osrskit.check import poses


def quiet(f, *a, **k):
    with redirect_stdout(StringIO()): return f(*a, **k)


class Struck(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.R = {}; cls.did = {}; cls.old = {}
        for n, clip, how in (('knellkeeper', 'attack', dict(after=33)), ('wickstalker', 'attack', dict(after=34)), ('grasping-sun', 'attack', dict(after=44, on=5))):
            R = quiet(struck.opened, EX / n); cls.old[n] = R.clips[clip]; cls.did[n] = struck.struck(R, clip, **how); cls.R[n] = R

    def test_the_hit_stays_and_the_end_comes_when_told(self):
        for n, a in (('knellkeeper', 33), ('wickstalker', 34), ('grasping-sun', 44)):
            d = self.did[n]; self.assertEqual(d['hit'], d['old']['hit'], n); self.assertEqual(d['length'], d['hit'] + a, n); c = self.R[n].clips['attack']; self.assertEqual(sum(c['holds']), c['length'], n); self.assertIn(d['hit'], c['keys'], n)

    def test_gives_only_what_is_missing(self):
        for n, d in self.did.items():
            for k, v in d['given'].items(): self.assertGreaterEqual(v, 0); self.assertLessEqual(d['was'][k] + v, max(d['was'][k], struck.GOAL[d['build']][k]) + .02, f'{n} {k}')

    def test_standing_feet_do_not_slip(self):
        """Every foot but the one that steps is, at each key, where the old clip has it at the same moment, but for its toes at full stretch."""
        for n in ('knellkeeper', 'wickstalker'):
            R = self.R[n]; r = struck.roles(R); c = R.clips['attack']; o = self.old[n]; H = share.of(R.asset, 'attack')['H']
            for l in r.legs:
                if l[-1] == self.did[n]['step']: continue
                W = np.array([R.world(p, l[-1]) for p in c['keys'].values()]); O = np.array([R.world(p, l[-1]) for p in o['keys'].values()]); far = max(np.linalg.norm(O - w, axis=1).min() for w in W); self.assertLess(far, .2 * H, f'{n} {l[-1]}')

    def test_begins_as_the_old_one(self):
        for n, R in self.R.items():
            a, b = R.clips['attack']['keys'][0], self.old[n]['keys'][0]
            for j in R.J: self.assertLess(np.linalg.norm(np.array(R.world(a, j)) - R.world(b, j)), 3, f'{n} {j}')

    def test_nothing_asked_nothing_given(self):
        R = quiet(struck.opened, EX / 'wickstalker'); d = struck.struck(R, 'attack', body=0); self.assertEqual(set(d['given'].values()), {0.}); self.assertEqual(d['turned'], (1, 1)); self.assertEqual(d['length'], d['old']['length'])

    def test_a_piece_is_copied_whole_and_the_old_one_left(self):
        t = Path(tempfile.mkdtemp())
        try:
            before = {p.name: p.read_bytes() for p in (EX / 'knellkeeper/clips/attack').iterdir()}; quiet(struck.main, [str(EX / 'knellkeeper'), 'attack', '--out', str(t / 'new'), '--after', '33'])
            self.assertEqual(before, {p.name: p.read_bytes() for p in (EX / 'knellkeeper/clips/attack').iterdir()}); a, b = Asset(EX / 'knellkeeper'), Asset(t / 'new'); self.assertEqual(set(a.d['clips']), set(b.d['clips'])); self.assertEqual(sum(b.clip('attack')['lengths']), 62); self.assertEqual(sum(a.clip('death')['lengths']), sum(b.clip('death')['lengths']))
            sa, sb = (share.share(x.body(), x.clip('attack'), share.of(x, 'attack')) for x in (a, b)); self.assertGreater(sb['fwd'], sa['fwd']); self.assertGreater(sb['stride'], sa['stride']); self.assertEqual(share.lines(b, 'attack'), [])
            low = lambda x: min(float(-np.asarray(q)[:, 1].max()) for q in poses(x.body(), x.clip('attack'))); self.assertGreater(low(b), low(a) - 6)          # no deeper into the ground than before
        finally: shutil.rmtree(t)

    def test_says_how_when_asked_nothing(self): self.assertRaises(SystemExit, struck.main, [str(EX / 'knellkeeper')])


if __name__ == '__main__': unittest.main()
