"""What a stranger on another machine stumbled over (trials/2026-12-25-msi-corner/stumbles.md), each mended thing once."""
import contextlib, io, json, re, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest import mock
import numpy as np
from PIL import Image
KIT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(KIT))
from osrskit import gear, judge, kinds, lineup, moments, scenery, talk
from osrskit.asset import Asset
from osrskit.gear import Donor
from osrskit.model import Model
from osrskit.sculpt import Skin
quiet = lambda: contextlib.redirect_stdout(io.StringIO())


class Movement(unittest.TestCase):
    def test_a_players_special_among_three_of_its_hold(self):
        strip = lambda C, size, spot='arena', overlay=None: {c[0]: (Image.new('RGB', (moments.CW * 8, moments.SH)), Image.new('RGB', (moments.CAN[0] * 8, moments.CAN[1])), dict(T=c[4], play=[300, 250, 340, 330])) for c in C}
        key = KIT.parent / 'examples/weapon-gaolkey'; two = {str(i) for i in moments.PLAYER['two']}
        with tempfile.TemporaryDirectory() as t, mock.patch.object(moments, '_strips', side_effect=strip), mock.patch.object(moments.config, 'path', lambda k, real=moments.config.path: Path(t) if k == 'scratch' else real(k)), quiet() as o:
            for seed in (1, 2): moments.player(key, f'{t}/a{seed}', seed=seed); moments.player(key, f'{t}/c{seed}', seed=seed, swap='turn')
            for seed in (1, 2):
                a, c = (json.loads(Path(f'{t}/{n}{seed}.key.json').read_text()) for n in 'ac'); at = a['ours'] - 1; rest = lambda k: [p for i, p in enumerate(k['places']) if i != at]
                self.assertEqual(a['places'][at], 'OURS Gaolkey'); self.assertEqual((rest(a), a['ours']), (rest(c), c['ours'])); self.assertTrue(all(p.split()[0] in two for p in rest(a))); x = c['places'][at].split(); self.assertEqual(x[0], 'CONTROL'); self.assertIn(x[1], two); self.assertNotIn(x[1], ' '.join(rest(a)))
            self.assertIn('four people with a weapon each', o.getvalue()); self.assertEqual(judge.key_of(f'{t}/a1.png')[2], 'player special')
            with self.assertRaises(SystemExit): moments.player(KIT.parent / 'examples/gear-robe', f'{t}/x')

    def test_every_blow_is_there_and_nobody_shares_one(self):
        from osrskit.asset import game, read_clip
        for D in moments.REALS.values():
            for d in D.values(): self.assertGreaterEqual(len(d), 5); self.assertEqual(len(set(d.values())), len(d)); self.assertTrue(all(sum(read_clip(q)['lengths']) > 20 for q in d.values())); self.assertTrue(all(gear.slot_of(i) == 3 for i in d))

    def test_how_it_is_held(self):
        for i, k in ((28338, 'two'), (26219, 'one'), (1249, 'pole'), (23987, 'pole'), (24417, 'one'), (22325, 'pole')): self.assertEqual(moments.held(mock.Mock(pieces=dict(weapon=dict(donor=i)), d={})), k, i)
        self.assertEqual(moments.held(mock.Mock(pieces=dict(weapon=dict(donor=28338)), d=dict(hold='pole'))), 'pole')

    def test_what_a_judge_is_asked(self):
        for k in kinds.KINDS: self.assertNotIn('game creatures', judge.question(k, 4), k)
        self.assertIn('game creatures', judge.question('standing', 4)); self.assertIn('four game creatures', judge.question('attack', 4)); self.assertIn('numbered 1 to 8', judge.question('special', 4)); self.assertNotIn('creature', judge.question('player special', 4))


class Turn(unittest.TestCase):
    def test_the_control_of_an_object_and_of_gear(self):
        """The same three others in the same places, and in ours' place somebody who is not among them."""
        with tempfile.TemporaryDirectory() as t, quiet():
            cast = []
            with mock.patch.object(lineup, 'sheet', lambda *a, **k: None), mock.patch.object(gear, 'draw', side_effect=lambda c, *a, **k: (cast.append(c), ([[Image.new('RGB', (9, 9))] * 3] * 4, [[Image.new('RGB', (9, 9))]] * 4))[1]):
                for n, s in (('a', None), ('c', 'turn')): lineup.make(KIT.parent / 'examples/gear-stagshell', f'{t}/{n}', swap=s)
            a, c = (json.loads(Path(f'{t}/{n}.key.json').read_text()) for n in 'ac'); self.assertEqual(a['ours'], c['ours']); i = a['ours'] - 1; self.assertEqual(a['places'][:i] + a['places'][i + 1:], c['places'][:i] + c['places'][i + 1:]); self.assertTrue(c['places'][i].startswith('CONTROL (')); self.assertEqual(a['shown'], 'worn')

    def test_an_effect_among_its_like(self):
        """Without --part the first part is shown, and beside others of ITS kind: a thing in flight stood among hits."""
        with tempfile.TemporaryDirectory() as t, quiet() as o:
            (Path(t) / 'asset.json').write_text(json.dumps(dict(name='x', kind='effect', parts=dict(projectile=dict(flight=True), impact={}, warning={}))))
            for part, name in ((None, 'flight'), ('impact', 'impact'), ('warning', 'warning')):
                with mock.patch.object(kinds, 'sheet') as s, mock.patch('osrskit.lineup.answer') as q: kinds.line(t, f'{t}/o', part=part)
                self.assertEqual(q.call_args[1]['company'], name); self.assertEqual(s.call_args[1]['flight'], name == 'flight')
            self.assertIn('--part impact | warning', o.getvalue())


class Walls(unittest.TestCase):
    def room(self, shape):
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / 'ensemble.json').write_text(json.dumps(dict(name='r', kind='workshop', room=[7, 6], floor=dict(rgb='46382a'), walls=dict(use=9473, sides='wnes'), pieces=[dict(use=969, at=[0, 4], shape=shape, rot=0), dict(use=1821, at=[3, 5], shape=shape, rot=1), dict(use=196, at=[6, 2], shape=shape, rot=2), dict(use=1821, at=[1, -1], shape=4, rot=1)])))
            R = scenery.Room(t); R.placed = R.rows(); low = R.sunk(R.placed); return low, float(re.search(r'per 10 edges\s+([\d.]+)', R.measures())[1])

    def test_what_hangs_inside_a_wall_is_named_and_not_counted(self):
        low, n = self.room(4); self.assertEqual(sorted(q[0] for q in low), [969, 1821]); good, m = self.room(5); self.assertEqual(good, []); self.assertGreater(m, 2 * n)          # the torch reaches out of the wall; what hangs outside on the next tile is right with 4

    def test_the_grounds(self):
        from osrskit import ground
        self.assertEqual(len(set(scenery.GROUNDS)), 91); self.assertEqual(ground.paint('under', 62)[0], '3d2b0b'); self.assertTrue(all(ground.paint('under', i)[0] for i in scenery.GROUNDS))


class Bag(unittest.TestCase):
    def test_no_face_and_no_arms_in_the_bag(self):
        with tempfile.TemporaryDirectory() as t:
            f = f'{t}/i.bin'
            for i in (1169, 6322, 21018):
                d = Donor(i); d.save_inventory(f); m = Model.load(f); self.assertFalse({4550, 6798} & set(m.C.tolist()), i); self.assertGreater(len(m.F), 40); d.save_inventory(f, skin=True); self.assertIn(4550, Model.load(f).C.tolist())
            d = Donor(26384); d.save_inventory(f); self.assertEqual(len(Model.load(f).F), len(d.model().F))

    def test_an_icon_in_pieces(self):
        im = Image.new('RGB', (36, 32), (62, 53, 41)); im.paste((200, 9, 9), (2, 2, 12, 12)); self.assertEqual(gear._icon_facts(im)['pieces'], 1); im.paste((9, 200, 9), (20, 20, 30, 30)); self.assertEqual(gear._icon_facts(im)['pieces'], 2); im.paste((48, 32, 32), (12, 12, 20, 20)); self.assertEqual(gear._icon_facts(im)['pieces'], 2)          # its shadow joins nothing

    def test_the_broad_side_lies_up(self):
        for wide in ((40, 4), (4, 40)):
            s = Skin(); s.part('b', 50); s.tube([s.ring((0, u, 0), wide[0], wide[1], 4, turn=45) for u in (-90, 90)], 100); s.cap(s.pts([s.P[i] for i in range(4)]), 100); m = gear.lay_flat(s.finish(quiet=True)); V = np.ptp(m.V, 0); self.assertLess(V[1], 10); self.assertGreater(V[2], 40); self.assertGreater(V[0], 170)


class Words(unittest.TestCase):
    def test_messages_that_help(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t); (t / 'clips/idle').mkdir(parents=True); (t / 'clips/idle/seq.dat').write_bytes(b''); (t / 'asset.json').write_text(json.dumps(dict(name='x', models=[217, 246, 28515])))
            with self.assertRaises(SystemExit) as e: Asset(t).clip('idle')
            self.assertIn('"clips": {"idle": "clips/idle"', str(e.exception))
            with self.assertRaises(SystemExit) as e: talk.head(str(t))
            self.assertIn('"head_models": [55]', str(e.exception))
            (t / 'lair').mkdir(); (t / 'lair/build.py').write_text('open("made", "w").write("x")'); p = subprocess.run([sys.executable, str(KIT / 'osrs.py'), 'build', str(t / 'lair')], capture_output=True, text=True); self.assertTrue((t / 'lair/made').exists(), p.stderr)
        from osrskit.rig import Rig, _known
        R = Rig('x'); R.joint('hips', None, (0, 50, 0))
        with self.assertRaises(AssertionError) as e: _known(R, {'pelvis': 0})
        self.assertIn("pelvis='hips'", str(e.exception))

    def test_a_kit_person_has_a_chat_head(self):
        self.assertEqual([h for _, h, _ in talk.chat_heads([215, 247, 28515, 26632])], [53, 79]); d = json.loads((KIT.parent / 'examples/salt-raker/asset.json').read_text(encoding='utf8')); self.assertEqual(d['head_models'], [h for _, h, _ in talk.chat_heads(d['models'])])


@unittest.skipUnless(shutil.which('node'), 'no node')
class Fight(unittest.TestCase):
    def play(self, **asleep):
        """A boss on a floor that is a list of tiles, who sleeps until he is woken."""
        tick = lambda t, do, **k: dict(tick=t, do=do, **k); floor = [[x, y] for x in range(6, 18) for y in range(4, 18)]
        d = dict(name='S', idea='', boss=dict(size=3, hitpoints=100, level=9, forms=[{'from': 1, 'npc': 50200}], clips=dict(hit=dict(seq=5, cycles=60), rise=dict(seq=6, cycles=60), death=dict(seq=7, cycles=60)), death='death'), graphics={}, order=['hit'], rest=2, respawn=20, death=dict(ticks=4, timeline=[]),
                 place=dict(spawn=[10, 10], arrive=[11, 5], leave=[11, 2], stands=[[10, 10]], floor=floor), asleep=dict(npc=50202, ticks=3, clear=2, timeline=[tick(0, 'anim', clip='rise'), tick(0, 'say', who='boss', text='Oi!')], **asleep),
                 attacks=dict(hit=dict(style='melee', max=9, pray='melee', who='one', tell='', ticks=4, timeline=[tick(0, 'anim', clip='hit'), tick(2, 'damage', where='target')])))
        with tempfile.TemporaryDirectory() as t: f = Path(t) / 'f.json'; f.write_text(json.dumps(d)); p = subprocess.run(['node', str(KIT / 'tests/fight.cjs'), str(f)], capture_output=True, text=True); self.assertEqual(p.returncode, 0, p.stderr); return p.stdout

    def test_he_is_woken(self):
        for how in (dict(), dict(act=dict(on=63400, at=[9, 9], face=[9, 10], seq=827, ticks=2, tell='You take one.'))): o = self.play(**how); self.assertRegex(o, r'woke at tick \d'); self.assertIn('he says ["Oi!"]', o); self.assertRegex(o, r'(?m)^hit .*A [1-9]'); self.assertIn('health 100 of 100', o)
        self.assertFalse((KIT / 'tests/fight_steps.cjs').exists())          # one player for all fights


if __name__ == '__main__': unittest.main()
