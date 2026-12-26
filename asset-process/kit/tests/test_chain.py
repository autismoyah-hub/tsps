"""A warning and its blow as ONE movement (`warn+hit`): asset.clip puts them end to end, motion and check measure them so, struck makes them again without touching a length or the hit. No drawing, no game cache."""
import json, shutil, sys, tempfile, unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from types import SimpleNamespace
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from osrskit import asset, pace, pair, share, struck
from osrskit.asset import Asset

EX = Path(__file__).resolve().parents[2] / 'examples'; SUN = EX / 'grasping-sun'; KN = EX / 'knellkeeper'


def quiet(f, *a, **k):
    with redirect_stdout(StringIO()): return f(*a, **k)


def halves(R, name='attack', at=20, wait=60):
    """The attack of a rig cut in two as a fight has it: `swipe_warn` winds up and stands `wait` cycles longer, `swipe` is the rest."""
    c = R.clips[name]; ks = sorted(c['keys']); cut = min(ks, key=lambda t: abs(t - at)); a = [t for t in ks if t <= cut]; b = [t for t in ks if t >= cut]
    R.clip('swipe_warn', cut + wait, {t: c['keys'][t] for t in a}, hold=[y - x for x, y in zip(a, a[1:] + [cut + wait])], ease='hold'); R.clip('swipe', c['length'] - cut, {t - cut: c['keys'][t] for t in b}, hold=[y - x for x, y in zip(b, b[1:] + [c['length']])], ease='hold'); return cut + wait


class Together(unittest.TestCase):
    def test_end_to_end(self):
        a = Asset(SUN); w, s, c = a.clip('warn'), a.clip('slam'), a.clip('warn+slam'); T = sum(w['lengths'])
        self.assertEqual(c['lengths'], [*w['lengths'], *s['lengths']]); self.assertEqual((c['joints'], c['parts'], c['loop']), ([T], ['warn', 'slam'], 0)); self.assertEqual(len(c['frames']), len(c['lengths']))

    def test_broken_off_or_waited_out(self):
        a = Asset(SUN); T = sum(a.clip('warn')['lengths']); s = sum(a.clip('slam')['lengths'])
        for t in (T - 7, T + 30): c = a.clip(f'warn:{t}+slam'); self.assertEqual(c['joints'], [t]); self.assertEqual(sum(c['lengths']), t + s); self.assertGreater(min(c['lengths']), 0)

    def test_what_there_is_not_is_said(self):
        self.assertRaises(SystemExit, Asset(SUN).clip, 'warn+nothing'); self.assertEqual(pace.lines(Asset(SUN), 'warn+nothing'), []); self.assertEqual(share.lines(Asset(SUN), 'warn+nothing'), [])

    def test_plays_one_after_the_other(self):
        a = Asset(SUN); T = a.clip('warn+slam')['joints'][0]; c = dict(warn=5, slam=6); self.assertEqual(asset.plays(c, 'slam'), 6); self.assertEqual(asset.plays(c, 'warn+slam', a), [(5, 0), (6, T)])

    def test_finds_the_pairs_of_a_piece(self):
        f = lambda *n, **k: asset.chains(SimpleNamespace(d=dict(clips=dict.fromkeys(n), **k)))
        self.assertEqual(f('idle', 'swipe_warn', 'swipe', 'song_warning', 'song', 'lone_warn'), ['swipe_warn+swipe', 'song_warning+song']); self.assertEqual(f('warn', 'slam', chains=['warn+slam']), ['warn+slam']); self.assertEqual(f('idle', 'attack'), [])


class Measured(unittest.TestCase):
    def test_the_length_of_a_warning_is_no_fault(self):
        a = Asset(SUN); self.assertEqual(pace.kind_of('warn+slam'), 'special'); self.assertEqual([l for l in pace.lines(a, 'warn+slam') if 'outside' in l], []); self.assertTrue(any('outside' in l or 'warn ends' in l for l in pace.lines(a, 'warn+slam', True)))

    def test_a_joint_that_shows(self):
        """The attack into itself is a joint he does not see; into the middle of a death he does."""
        a = Asset(KN); self.assertEqual(pace.seams(a, 'attack+attack'), []); self.assertIn('THE JOINT SHOWS', pace.seams(a, 'death+attack')[0]); self.assertNotIn('THE JOINT', pace.seams(a, 'attack+attack', True)[0])


class Made(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        R = cls.R = quiet(struck.opened, KN); cls.joint = halves(R); cls.old = {n: R.clips[n] for n in ('swipe_warn', 'swipe')}; cls.was = struck.joined(R, 'swipe_warn+swipe')[0]; cls.did = struck.struck(R, 'swipe_warn+swipe')

    def test_every_length_and_the_hit_stay(self):
        for n, o in self.old.items(): c = self.R.clips[n]; self.assertEqual((c['length'], sum(c['holds'])), (o['length'], o['length']), n); self.assertEqual(min(c['keys']), 0)
        self.assertEqual(self.did['hit'], self.did['old']['hit']); self.assertGreater(self.did['hit'], self.joint - 7); self.assertEqual(self.did['parts'], [0, self.joint, self.was['length']])

    def test_he_stands_still_while_he_warns(self):
        """While the player reads the warning nothing is added: hips and feet stay where the old clip has them."""
        R = self.R; r = struck.roles(R); H = share.of(R.asset, 'attack')['H']; o = struck._Old(R, self.was); d = self.did['old']
        for t, p in R.clips['swipe_warn']['keys'].items():
            if d['set'] < t < d['top'] - 5:
                for j in [l[-1] for l in r.legs]: self.assertLess(np.linalg.norm(np.array(R.world(p, j)) - R.world(o(t), j)), .06 * H, f'{t} {j}')
                self.assertLess(np.linalg.norm(np.array(R.world(p, r.hips)) - R.world(o(t), r.hips)), .25 * H, t)

    def test_the_blow_goes_further(self):
        R = self.R; r = struck.roles(R); way = lambda c: np.ptp([R.world(p, r.hips)[2] for p in c['keys'].values()]); self.assertGreater(way(struck.joined(R, 'swipe_warn+swipe')[0]), way(self.was))

    def test_the_joint_is_one_step(self):
        R = self.R; r = struck.roles(R); K = lambda n: R.clips[n]['keys']; a, b = K('swipe_warn'), K('swipe'); H = share.of(R.asset, 'attack')['H']; far = np.linalg.norm(np.array(R.world(a[max(a)], r.hips)) - R.world(b[0], r.hips)); self.assertLess(far, .15 * H)

    def test_no_foot_goes_into_the_floor(self):
        """Hips that go far tip a foot that stays behind: its toes stay out of the ground. Without the mend the Wickstalker's hind foot stood .055 deep here."""
        R = quiet(struck.opened, EX / 'wickstalker'); halves(R); low = lambda l: min(0, min(x[l[-1]] for x in struck._Old(R, struck.joined(R, 'swipe_warn+swipe')[0]).low)); L = struck.roles(R).legs; was = [low(l) for l in L]; struck.struck(R, 'swipe_warn+swipe', goal=dict(up=.6, fwd=.8)); H = share.of(R.asset, 'attack')['H']
        for l, w in zip(L, was): self.assertGreater(low(l), w - .045 * H, l[-1])

    def test_no_cut_and_never_the_whole_blow(self):
        for how in (dict(cut=5), dict(after=-60)):
            R = quiet(struck.opened, KN); halves(R); self.assertRaises(SystemExit, struck.struck, R, 'swipe_warn+swipe', **how)


class Joint(unittest.TestCase):
    def test_only_the_joint(self):
        """--join: a warning that ended somewhere else now ends one step before the blow begins; before its last cycles, and in the blow, nothing changes."""
        R = quiet(struck.opened, KN); T = halves(R); w = R.clips['swipe_warn']; s = R.clips['swipe']; ks = sorted(w['keys']); R.clip('swipe_warn', T, {0: w['keys'][0], 10: w['keys'][0]}, hold=[10, T - 10], ease='hold'); r = struck.roles(R); h = r.arms[0][-1]; to = np.array(R.world(s['keys'][0], h)); gap = lambda: np.linalg.norm(np.array(R.world(R.clips['swipe_warn']['keys'][max(R.clips['swipe_warn']['keys'])], h)) - to)
        before = gap(); did = struck.meet(R, 'swipe_warn+swipe', 20); c = R.clips['swipe_warn']; self.assertEqual((c['length'], sum(c['holds'])), (T, T)); self.assertLess(gap(), .3 * before); self.assertIs(R.clips['swipe'], s); self.assertEqual(did['joined'], [dict(clip='swipe_warn', over=20)])
        self.assertTrue(all(np.allclose(R.world(p, h), R.world(w['keys'][0], h), atol=.01) for t, p in c['keys'].items() if t <= T - 20))

    def test_written_apart_under_the_old_names(self):
        t = Path(tempfile.mkdtemp())
        try:
            before = {p: p.read_bytes() for p in (SUN / 'clips').rglob('*') if p.is_file()}; quiet(struck.main, [str(SUN), 'warn+slam', '--out', str(t / 'new')]); self.assertEqual(before, {p: p.read_bytes() for p in (SUN / 'clips').rglob('*') if p.is_file()}); a, b = Asset(SUN), Asset(t / 'new')
            self.assertEqual(list(a.d['clips']), list(b.d['clips'])); [self.assertEqual(sum(a.clip(n)['lengths']), sum(b.clip(n)['lengths']), n) for n in ('warn', 'slam', 'attack')]; self.assertNotEqual(len(a.clip('slam')['lengths']), len(b.clip('slam')['lengths']))
        finally: shutil.rmtree(t)


class Asked(unittest.TestCase):
    def test_the_moments_begin_where_told(self):
        x = SimpleNamespace(a=Asset(SUN), it='warn+slam', label='x'); T = sum(Asset(SUN).clip('warn+slam')['lengths']); m = pair.Side.moments(x, 24, 40); self.assertEqual((m[0], m[-1], len(m)), (40, T - 1, 24)); self.assertEqual(m, sorted(set(m))); self.assertRaises(SystemExit, pair.Side.moments, x, 24, T - 10)

    def test_the_judge_is_told(self):
        a, b = pair.question('pair one attack 24', ['x.png']), pair.question('pair one attack 24 from', ['x.png']); self.assertIn('evenly spread from its first to its last', a); self.assertIn('from the first cycle written over it', b); self.assertEqual(pair.parted('pair one attack 24 from'), pair.parted('pair one attack 24')); self.assertTrue(pair.checks('pair one attack 24 from'))

    def test_two_clips_are_one_movement(self):
        t = Path(tempfile.mkdtemp())
        try: s = pair.Side(str(SUN), 'warn+slam', t / 'a'); self.assertEqual(s.it, 'it0+it1'); self.assertEqual(s.a.clip(s.it)['lengths'], Asset(SUN).clip('warn+slam')['lengths'])
        finally: shutil.rmtree(t, ignore_errors=True)


if __name__ == '__main__': unittest.main()
