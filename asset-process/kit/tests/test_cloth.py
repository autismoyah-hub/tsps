"""Cloth, hats and their company: gear.skirt, `like`, which way an open piece looks (osrskit/gear.py); who stands beside a mage's things (osrskit/kinds.py); what the page of calls says of them."""
import contextlib, io, json, re, sys, tempfile, unittest
from pathlib import Path
from unittest import mock
import numpy as np
from PIL import Image
KIT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(KIT))
from osrskit import calls, gear, kinds
from osrskit.gear import Donor, skirt
from osrskit.model import Model
from osrskit.sculpt import Skin

ROWS = [(114, 13, 8, 8), (108, 15, 11, 11), (97, 17, 12, 13), (60, 22, 14, 17), (47, 25, 15, 20), (15, 30, 17, 26)]


def away(d, tag='ours'):
    """Share of the area of what was added that looks away from the wearer's middle line."""
    k = d.tag == tag; T = d.P[d.F[k]]; a = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1); return a[(d.nrm[k] * (d.cen[k] - [0, 130, 0])).sum(1) > 0].sum() / a.sum()


def cape(turned, curl):
    """A sheet behind the back; curl > 0: its sides come forward round the body, < 0: they stand off it, and then its own bulge says the wrong side."""
    s = Skin(); s.part('cape', 8); R = [[s.v(x, u, 16 + (150 - u) * .1 - curl * x * x / 40) for x in (-18, -9, 0, 9, 18)] for u in (150, 110, 70)]
    for a, b in zip(R, R[1:]):
        for i in range(4): q = (a[i], a[i + 1], b[i + 1], b[i]); s.quad(*(q[::-1] if turned else q), 100)
    return s


class Facing(unittest.TestCase):
    def test_which_way_round_does_not_matter(self):
        for curl in (1, -1):
            for turned in (0, 1): d = Donor(1052).clear(); d.add(cape(turned, curl), 'own', priority=3); self.assertGreater(away(d), .95, (curl, turned))
        self.assertIn('turned round', ' '.join(d.log))          # and it says so when `finish` had it wrong

    def test_both_sides_and_closed_pieces_stay(self):
        d = Donor(6916).clear(); s = Skin(); s.part('flag', 8); s.sheet([(-10, 150, 20), (10, 150, 20), (10, 120, 20), (-10, 120, 20)], 100); d.add(s, 'own', priority=3); n = d.nrm[:, 2]; self.assertEqual((int((n > .9).sum()), int((n < -.9).sum())), (2, 2))
        d = Donor(6916).clear(); s = Skin(); s.part('ball', 8); s.tube([s.ring((0, u, -30), r, r, 6) for u, r in ((120, 3), (130, 8), (140, 3))], 100); s.cap(s.pts([s.P[i] for i in range(6)]), 100); d.add(s, 'own', priority=3); self.assertFalse(d.log)


class Cloth(unittest.TestCase):
    def test_a_skirt_is_shut_but_for_the_ankles(self):
        for hem in (15, -5):
            for n in (10, 14, 20):
                s = skirt(ROWS[:-1] + [(hem, 30, 17, 26)], 100, points=n); self.assertFalse([f for f in s.faults() if 'open edges' not in f and 'no area' not in f], (hem, n)); d = Donor(26245).clear(); d.add(s, priority='own', like='skirt'); self.assertEqual(len(d.open_edges()), 8)
                self.assertFalse((np.abs(d.P[np.unique(d.F)][:, 0]) < 1).any())          # nobody on the middle line
                k = np.unique(d.F); left, right = {31, 32, 34, 44, 77, 80, 83, 166}, {37, 38, 35, 43, 76, 81, 82, 167}; self.assertTrue(all(l not in (right if x < -1 else left) for x, l in zip(d.P[k][:, 0], d.L[k])))
        self.assertRaises(SystemExit, skirt, ROWS, 100, points=9)
        up = np.where(np.arange(16) % 2, 12., 19.); self.assertEqual(len(Donor(26245).clear().add(skirt(ROWS[:-1] + [(up, 30, 17, 26)], lambda r, i: 100 + i), priority='own', like='skirt').open_edges()), 8)

    def test_it_moves_like_a_real_one_and_nothing_pokes_through(self):
        from osrskit.export import showing
        for sx in 'mf':
            d = Donor(26245, sx).clear(); d.add(skirt(ROWS, 100), priority='own', like='skirt'); m = d.model(); grow = lambda m: gear.wearing(*gear.figure({7: (m, [])}, sx), (824,))['stretch']['legs'][0]
            self.assertLess(grow(m), 1.2 * grow(gear.worn(26245, sx))); self.assertLessEqual(showing([(7, m)], (819, 824))[0][7][0], 5)

    def test_labels_are_lent(self):
        P, L = gear.up(gear.worn(4093).V), gear.worn(4093).L; self.assertGreater((gear.borrowed(P, 4093) == L).mean(), .98); lent = set(gear.borrowed([(x, u, 0) for x in (-30, 0, 30) for u in (145, 155, 163)], 'capelet').tolist()); self.assertLessEqual(lent, {8, 21, 25, 59, 60})

    def test_a_wavy_mark_is_called_what_it_is(self):
        d = Donor(6924); d.mark([(0, 80), (8, 66), (0, 52), (-8, 66)], 100, d.near(), facing='back'); self.assertFalse(d.log)
        d.mark([(-34, 5)] + [(x, 26 if k % 2 else 18) for k, x in enumerate(range(-34, 35, 4))] + [(34, 5)], 100, d.near()); self.assertIn('splintered', d.log[0])

    def test_an_icon_does_not_swallow_a_capelet(self):
        with tempfile.TemporaryDirectory() as t:
            f = str(Path(t) / 'i.bin'); d = Donor(6916); d.save_inventory(f); self.assertTrue(Model.load(f).d['priorities']); d.add(cape(0, 1), 'own', priority=10); d.save_inventory(f); self.assertFalse(Model.load(f).d['priorities']); d.save_inventory(f, one=False); self.assertTrue(Model.load(f).d['priorities'])


class Heads(unittest.TestCase):
    def test_what_it_is_held_against(self):
        for k, W in gear.HEADS.items():
            for i in W: self.assertEqual(gear.head_kind(dict(donor=i), None), k, i)
        self.assertEqual(gear.head_kind(dict(donor=26382, fit='hood'), None), 'hood')

    def test_a_head_that_is_taken_away(self):
        for i, said in ((21018, True), (6918, False), (26382, False)):
            with contextlib.redirect_stdout(io.StringIO()) as o: Donor(i).clear()
            self.assertEqual('hides the head' in o.getvalue(), said, i)
        self.assertLess(gear.faceless(gear.worn(21018)), .2); self.assertGreater(gear.faceless(gear.worn(4089)), .8)


class Company(unittest.TestCase):
    SET = dict(name='s', kind='gear', style='magic', pieces={'head': dict(donor=6918), 'body': dict(donor=6916), 'legs': dict(donor=6924), 'weapon': dict(donor=22323)})

    def drawn(self, a, **k):
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / 'asset.json').write_text(json.dumps(a))
            with mock.patch.object(kinds, 'sheet') as s, mock.patch('osrskit.lineup.answer') as q: kinds.line(t, str(Path(t) / 'x'), **k); (kind, cast, _), _ = s.call_args; return kind, cast, q.call_args[1]['company']

    def test_a_mage_and_what_he_carries(self):
        flat = lambda n: [w for W in kinds.COMPANY[n].values() for w in W]; rest = lambda c: [w for w in c if not isinstance(w, (str, tuple))]
        kind, cast, name = self.drawn(self.SET, as_='worn'); self.assertEqual((kind, name), ('worn', 'magic')); self.assertTrue(all(w in flat('magic') for w in rest(cast)))
        kind, cast, name = self.drawn(self.SET, as_='held'); self.assertEqual((kind, name), ('held', 'staff')); self.assertTrue(all(w in flat('staff') for w in rest(cast)))
        for slot in ('head', 'body', 'legs'):
            kind, cast, name = self.drawn(self.SET, as_='icon', part=slot); self.assertEqual({gear.slot_of(w) for w in rest(cast)}, {gear.SLOTS[slot]}); self.assertEqual([w[1] for w in cast if isinstance(w, tuple)], [dict(slot=slot)])
        lone = dict(name='s', kind='gear', slot='weapon', donor=22323); self.assertEqual(self.drawn(lone)[::2], ('held', 'staff')); self.assertEqual(self.drawn(dict(lone, donor=28338))[::2], ('held', 'great'))

    def test_the_documented_form_of_a_lineup(self):
        named = dict(self.SET, lineup={n: w for n, w in zip('abcdef', gear.np.array([w[0] for w in kinds.COMPANY['magic'].values()]).tolist())}); kind, cast, name = self.drawn(named, as_='icon', part='body'); real = [w for w in cast if isinstance(w, int)]
        self.assertEqual(len(real), 3); self.assertTrue(all(any(w == q[1] for q in named['lineup'].values()) for w in real)); self.assertEqual(self.drawn(named, as_='worn')[2], 'plate')          # the name deals the cards: with a lineup of one's own the old sheets come again


class Icons(unittest.TestCase):
    def test_all_pieces_in_one_start_of_the_client(self):
        def cells(ids, cache=None, bg=(62, 53, 41)):
            out = {}
            for i in ids: im = Image.new('RGB', (36, 32), bg); w = max(1, min(17, 14 * 1000 // spec[i]['zoom'])); im.paste((200, 9, 9), (18 - w, 16 - min(w, 14), 18 + w, 16 + min(w, 14) - 1)); out[i] = im
            return out
        spec = {}

        class Fake:
            def item(self, s): spec[len(spec)] = s; return len(spec) - 1
            def build(self): return 'x'
        with tempfile.TemporaryDirectory() as t:
            t = Path(t); (t / 'asset.json').write_text(json.dumps(dict(name='x', kind='gear', pieces={s: dict(male='m') for s in ('head', 'body', 'legs')})))
            with mock.patch.object(gear, 'Overlay', Fake), mock.patch.object(gear, '_icon_cells', side_effect=cells) as c, mock.patch.object(gear.Gear, 'spec', lambda a, s, o: dict(zoom=1000, angles=[0, 0, 0], offset=[0, 0])), contextlib.redirect_stdout(io.StringIO()): gear.frame_icons(t)
            self.assertLessEqual(c.call_count, 6); self.assertEqual(set(json.loads((t / 'asset.json').read_text())['pieces']['legs']['icon']), {'zoom', 'angles', 'offset'})


class Page(unittest.TestCase):
    def test_it_says_what_is_needed(self):
        t = calls.page(); self.assertIn('  Model.load(path)', t); self.assertIn('  m.save(path)', t); self.assertIn('either way round', t); self.assertIn('  skirt(rows', t)
        for f in ('d.P points', 'd.F faces', 'd.C their colours', 'd.L their labels'): self.assertIn(f, re.sub(r'\s+', ' ', t))

    def test_its_size_is_told_rightly(self):
        n = len(calls.page()) / 1000
        for f in (KIT / 'osrskit/cli.py', KIT.parent / 'START.md'): k = int(re.search(r'\((\d+) KB', f.read_text(encoding='utf8'))[1]); self.assertLess(abs(k - n), 5, f'{f.name} says {k} KB, it is {n:.0f}')


if __name__ == '__main__': unittest.main()
