"""python tests/test_sees.py      the way that sees: pairs dealt, answered and counted with a spoilt check before every judge (no game needed), the disc taken off, and, where the game is, one pair really drawn"""
import contextlib, io, json, sys, tempfile, unittest
from collections import Counter
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
from PIL import Image
from osrskit import judge, pair, spoil
from osrskit.model import Model


def quiet(f, *a, **k):
    with contextlib.redirect_stdout(io.StringIO()) as o: r = f(*a, **k)
    return r, o.getvalue()


def sheets(d, name, asked='pair one attack', marks=(), places=('A old', 'B new')):
    return pair.write([Image.new('RGB', (30, 20), c) for c in ((200, 0, 0), (0, 0, 200))], d / name, ' | '.join(places), asked, list(places), list(marks))


class Dealt(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.d = d = Path(self.t.name); (d / 'in').mkdir(); self.checks = [sheets(d / 'in', f'c{i}', marks=[f'beast{i}'], places=('REAL', 'SPOILT back')) for i in range(3)]
        for c in self.checks:
            for f in c: k = Path(f).with_suffix('.key.json'); q = json.loads(k.read_text()); k.write_text(json.dumps(dict(q, asset='CHECK 1 back')))
    def tearDown(self): self.t.cleanup()

    def deal(self, *S, **k): return quiet(judge.deal, self.d / 'room', S, spoilt=self.checks, **k)[0]
    def book(self): return {b['code']: b for b in judge.table(self.d / 'room-key/book.csv')}

    def test_every_judge_a_check_and_both_ways_round(self):
        d = self.d; P = [sheets(d / 'in', f'p{i}', marks=[f'mine{i}'], places=(f'A{i}', f'B{i}')) for i in range(3)]; T = self.deal(d / 'in/p0', d / 'in/p1', *P[2]); B = self.book(); self.assertEqual(len(T), 8); self.assertEqual({t['model'] for t in T}, {'opus'})
        for t in T:
            L = [B[Path(p).stem] for p in t['pictures']]; self.assertEqual(sum(b['what'].startswith('CHECK') for b in L), 1); self.assertEqual(len(L), 4); self.assertEqual(len({b['sheet'][:-6] for b in L}), 4)          # one check, and no pair twice
            self.assertEqual({b['judge'] for b in L}, {t['code']})
            for w in ('CHECK', 'REAL', 'SPOILT', 'back"', '-key', 'A0', 'in/p'): self.assertNotIn(w, t['ask'])
            self.assertTrue(all(p in t['ask'] for p in t['pictures']))
        n = Counter((b['places'], b['ours']) for b in B.values() if not b['what']); self.assertEqual(set(n.values()), {4}); self.assertEqual(len(n), 6); self.assertEqual(Counter(b['ours'] for b in B.values() if b['what']), {'1': 4, '2': 4})
        self.assertEqual(sorted(p.name for p in (d / 'room').iterdir()), sorted(c + '.png' for c in B)); self.assertFalse(any(Image.open(p).info for p in (d / 'room').iterdir()))

    def test_same_creature_never_twice_before_one_judge(self):
        d = self.d; sheets(d / 'in', 'p', marks=['ram', 'beast1']); sheets(d / 'in', 'q', marks=['ram']); T = self.deal(d / 'in/p', d / 'in/q', judges=4); B = self.book(); self.assertEqual(len(T), 8)
        for t in T:
            L = [B[Path(p).stem]['sheet'] for p in t['pictures']]; self.assertEqual(len(L), 2); self.assertFalse(any('/p-' in s for s in L) and any('/c1-' in s for s in L))          # nor a check of a creature that is in the pair

    def test_refused(self):
        d = self.d; P = sheets(d / 'in', 'p')
        for S, k in (([P[0]], {}), ([d / 'in/p'], dict(judges=3)), ([d / 'in/none'], {})):
            with self.assertRaises(SystemExit): self.deal(*S, **k)
        sheets(d / 'in', 'all', marks=['beast0', 'beast1', 'beast2'])
        with self.assertRaises(SystemExit): self.deal(d / 'in/all')
        self.assertFalse((d / 'room').exists())

    def said(self, pick, T):
        """pick(row of the book) -> 1 or 2, for every picture; the lines as judges write them."""
        B = self.book(); return ['\n'.join(f'{Path(p).stem} | {pick(B[Path(p).stem])} | 70 | the hind knee' for p in t['pictures']) for t in T]

    def counted(self, pick):
        d = self.d; sheets(d / 'in', 'p'); T = self.deal(d / 'in/p'); no, _ = quiet(judge.answer, d / 'room', self.said(pick, T)); self.assertEqual(no, []); return quiet(judge.count, d / 'room')[1]

    def test_count(self):
        t = self.counted(lambda b: int(b['ours'])); self.assertIn('found 8 of 8 times: these judges see', t); self.assertIn('| A old | B new | one attack | opus | **8 of 8** | 4 of 4 | 4 of 4 | 1 in 128 | A old looks more like the game |', t)

    def test_habit(self):
        t = self.counted(lambda b: 2); self.assertIn('FOUND ONLY 4 OF 8 TIMES: THESE JUDGES DID NOT SEE', t); self.assertIn('**4 of 8** | 0 of 4 | 4 of 4 | mostly | void, the checks |', t)          # "always the second": not an answer

    def test_blind(self):
        t = self.counted(lambda b: int(b['ours']) if not b['what'] else 3 - int(b['ours'])); self.assertIn('void, the checks', t); self.assertNotIn('looks more like', t)

    def test_not_answered(self):
        d = self.d; sheets(d / 'in', 'p'); T = self.deal(d / 'in/p', judges=2); self.assertEqual(judge.seen(0, 0)[0], False); quiet(judge.answer, d / 'room', self.said(lambda b: 1, T[:1])); t = quiet(judge.count, d / 'room')[1]; self.assertIn('NOT ANSWERED: ' + T[1]['code'], t)
        self.assertEqual(len(quiet(judge.answer, d / 'room', self.said(lambda b: 3, T[1:]))[0]), 2)          # there is no third place

    def test_with_a_lineup_in_the_same_room(self):
        d = self.d; Image.new('RGB', (8, 8)).save(d / 'in/line.png'); (d / 'in/line.key.json').write_text(json.dumps(dict(asset='Bell', ours=2, places=['1 Cow', 'OURS Bell', '2 Dog', '3 Cat'], seed=1))); sheets(d / 'in', 'p'); T = self.deal(d / 'in/p', d / 'in/line.png', judges=2); self.assertEqual(sorted(t['model'] for t in T), ['fable', 'opus', 'opus', 'opus']); t = quiet(judge.count, d / 'room')[1]; self.assertIn('| A | B |', t); self.assertIn('| What | Asked |', t)

    def test_two_different_ones_need_the_control(self):
        d = self.d; sheets(d / 'in', 'p', 'pair two still')
        for k in (d / 'in').glob('c*.key.json'): k.write_text(k.read_text().replace('one attack', 'two still'))
        T = self.deal(d / 'in/p'); quiet(judge.answer, d / 'room', self.said(lambda b: int(b['ours']), T)); self.assertIn('or is only liked better: a real one in its place?', quiet(judge.count, d / 'room')[1])

    def test_luck(self):
        self.assertAlmostEqual(judge.coin(8, 8), 2 / 256); self.assertEqual(judge.coin(4, 8), 1); self.assertEqual([judge.seen(*q)[0] for q in ((5, 5), (4, 4), (7, 8), (6, 8))], [True, None, True, False])


class Asked(unittest.TestCase):
    def test_words(self):
        for q in ('pair one attack', 'pair one walk 24', 'pair one still', 'pair two still', 'pair one special'):
            t = pair.question(q, ['x/abcde.png', 'x/fghij.png']); self.assertNotIn('{', t); self.assertIn('x/fghij.png', t); self.assertIn('two pictures', t)
        self.assertIn('twenty-four moments of one walk', pair.question('pair one walk 24', ['a.png'])); self.assertEqual([pair.guess(n) for n in ('attack', 'walk', 'death2', 'slam', 'idle')], ['attack', 'walk', 'death', 'special', 'movement'])


class Made(unittest.TestCase):
    def test_disc_off(self):
        V = [(-50, 0, -50), (50, 0, -50), (50, 0, 50), (-50, 0, 50), (-20, 0, 0), (20, 0, 0), (0, -100, 0), (0, -90, 10)]; F = [(0, 1, 2), (0, 2, 3), (4, 5, 6), (5, 6, 7), (4, 6, 7)]; m = Model.new(V, F, [1, 2, 3, 4, 5], [1] * 8, alpha=[200, 200, 0, 0, 120], flat=[0, 0, 1, 0, 1]); q, n = pair.without_disc(m)
        self.assertEqual(n, 2); self.assertEqual(q.C.tolist(), [3, 4, 5]); self.assertEqual(q.d['alpha'], [0, 0, 120]); self.assertEqual(q.d['render_types'], [1, 0, 1]); self.assertEqual(len(m.F), 5); self.assertEqual(pair.without_disc(q), (q, 0))          # a glow higher up stays, and so does the model it was made from

    def test_spoiling(self):
        K = [dict(root=(0, 0, 0)), dict(root=(0, 0, 90)), dict(root=(0, 0, 90))]; X = [np.array([[0., i, 0]]) for i in (0, 10, 10)]; E, L = spoil.even(X, K, [2, 3, 25]); self.assertEqual(sum(L), 30); self.assertEqual(L, [10, 10, 10]); self.assertAlmostEqual(E[1]['root'][2], 45)
        S, H = spoil.slide(K, [4, 7, 20], 'root', 50); self.assertEqual(sum(H), 31); self.assertLessEqual(max(H), 3); self.assertEqual(S[0]['root.move'][2], 0); self.assertGreater(max(abs(p['root.move'][2]) for p in S), 45); self.assertNotIn('root.move', K[0])
        self.assertAlmostEqual(spoil.between(dict(a=(170, 0, 0)), dict(a=(-170, 0, 0)), .5)['a'][0], 180)          # the short way round
        A = np.random.default_rng(1).normal(size=(9, 3)); Q, t = spoil.rigid(A, A[:, (1, 2, 0)] + 5); self.assertTrue(np.allclose(A @ Q.T + t, A[:, (1, 2, 0)] + 5))

    def test_stock(self):
        self.assertTrue(all('even' not in h and i in spoil.CLIPS for k in spoil.MOVES.values() for i, h in k.items())); self.assertGreater(sum(b is not None for _, b in spoil.STILL.values()), 1)          # two at least, for a pair that shows one of them itself


def playable():
    from osrskit import config
    return config.maybe('cache239') and config.maybe('client')


@unittest.skipUnless(playable(), 'the game is not on this machine')
class Drawn(unittest.TestCase):
    def test_two_that_stand(self):
        from osrskit import config
        with tempfile.TemporaryDirectory(dir=config.path('scratch')) as d:
            F, said = quiet(pair.make, '13006', '13133', Path(d) / 'x/p'); a, b = (Image.open(f) for f in F); self.assertEqual(a.size, b.size); k = [json.loads(Path(f).with_suffix('.key.json').read_text()) for f in F]; self.assertEqual([q['places'] for q in k], [['13006', '13133'], ['13133', '13006']]); self.assertEqual([q['ours'] for q in k], [1, 2]); self.assertIn('TWO different creatures', said)
            h = pair.FOUR[1]; top = lambda im: np.asarray(im)[:h, 46:]; low = lambda im: np.asarray(im)[h + 14:2 * h + 14, 46:]; self.assertTrue((top(a) == low(b)).all() and (low(a) == top(b)).all()); self.assertFalse((top(a) == low(a)).all())          # the very same two pictures, places changed
            for q in ((('13006', '13006'), {}), (('13006', '13133'), dict(clip='walk'))):          # the same twice; two different ones moving, where judges are blind
                with self.assertRaises(SystemExit): pair.make(*q[0], Path(d) / 'x/q', **q[1])


if __name__ == '__main__': unittest.main()
