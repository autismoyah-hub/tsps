"""python tests/test_work.py      A place where one works: the form, the one plugin against a stand-in, the calls of a window, adoption, and what the game's clips hold."""
import contextlib, copy, io, json, shutil, sys, tempfile, unittest
from pathlib import Path
KIT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(KIT)); sys.dont_write_bytecode = True
from osrskit import config, work as W


def stump():
    """The gallery's smoke stump: no window, nobody beside it, a fish each time. Numbers of the game's own objects."""
    return dict(name='The stump', place=dict(arrive=[4, 0]), thing=dict(name='Smoke stump', at=[4, 4], size=[1, 1], looks=dict(empty=1342, smoking=1343, done=1344)), clips=dict(stoke=dict(seq=832, cycles=46)), begins='empty', graphics={},
                stages=dict(empty=dict(look='empty', verb='Stoke', acts=dict(thing=dict(clip='stoke', goes='smoking', says='You hang a fish in the stump and stoke it.'))), smoking=dict(look='smoking', verb='Look-in', lasts=18, then='done', wait='It wants a while yet.'),
                            done=dict(look='done', verb='Take-fish', acts=dict(thing=dict(clip='stoke', goes='empty', gives=dict(item=5003), says='The fish is done. You take it out.')))))


def bell():
    """A window, chances, somebody who speaks, and something after three."""
    P = dict(strike=0x79040001, listen=0x79040002, fill=0x79040003, n=0x79040004, say=0x79040005, close=0x79040006); looks = dict(shut=[['hide', P['strike'], True], ['text', P['say'], 'wait']], loose=[['hide', P['strike'], False], ['text', P['say'], 'now']])
    w = dict(name='Bell', place=dict(arrive=[4, 0]), thing=dict(name='Mould', at=[4, 4], size=[2, 2], looks=dict(whole=1, bare=2, flat=3)), clips=dict(blow=dict(seq=898, cycles=118)), graphics=dict(burst=dict(id=7)), window=dict(group=0x7904, say='say'), begins='shut',
             person=dict(npc=3, name='Osric', at=[2, 4], face=[2, 0], says=dict(start=[['neutral', 'Mind the shards.'], dict(ask='Well?', options=[['Why?', 'why'], ['No.', 'bye']])], why=[['sad', 'They cut.']], bye=[['neutral', 'Then go.']], true=[['happy', '{n} of {after}.']], flat=[['sad', 'Flat.']], earned=[['happy', 'Yours.']])),
             stages=dict(shut=dict(look='whole', window='shut', lasts=[2, 4], then='loose', acts=dict(strike='wrong', listen=dict(says='Sound.'))), loose=dict(look='whole', window='loose', acts=dict(strike=dict(clip='blow', ticks=3, at=1, graphic='burst', goes='true'), listen='wrong')),
                         true=dict(look='bare', window='shut', counts=True, speaks='true', lasts=5, then='shut'), flat=dict(look='flat', window='shut', speaks='flat', lasts=5, then='shut')),
             acts=dict(wrong=dict(clip='blow', ticks=2, at=1, wrong=True, says='Sound clay.')), chances=dict(n=2, goes='flat', part='fill', places=[[0, 0], [-10, 0], [-20, 0]]), reward=dict(after=3, item=9, name='Handbell', speaks='earned', part='n', text='{n} / {after}'))
    return w, dict(opens_as='shut', parts=P, looks=looks)


class Works(unittest.TestCase):
    def export(self, w, u=None):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); t = Path(t.name); (t / 'work.json').write_text(json.dumps(w), encoding='utf8')
        if u: (t / 'window').mkdir(); g = w['window']['group']; (t / 'window' / f'{g}-states.json').write_text(json.dumps(u), encoding='utf8'); (t / 'window' / f'{g}.json').write_text('{}')
        return t

    def play(self, w, u, how):
        if not shutil.which('node'): self.skipTest('no node')
        d = W.record(self.export(w, u), w, how); self.assertIsNone(d['broke']); self.assertEqual((d['unknown'], d['stuck']), ([], [])); return d['rows']

    def test_what_is_missing_is_named(self):
        w, u = bell(); t = self.export(w, u); self.assertEqual(W.lacks(stump()), []); self.assertEqual([p for p, _ in W.lacks(w)], []); b = copy.deepcopy(w); b['stages']['loose']['acts']['strike']['goes'] = 'nowhere'; b['stages']['true']['look'] = 'gold'; b['chances']['places'].pop(); b['person']['says']['start'][1]['options'][0][1] = 'because'; b['stages']['shut']['acts']['knock'] = 'wrong'; b['acts']['wrong']['clipp'] = 1; del b['stages']['flat']['lasts']
        class T: defs = {('npc', 3): {}}; spot = {}
        (t / 'work.json').write_text(json.dumps(b)); self.assertEqual({p for p, _ in W.lacks(b, t)}, {'stages.loose.acts.strike.goes', 'stages.true.look', 'chances.places', 'person.says.start.1', 'stages.shut.acts.knock', 'acts.wrong.clipp', 'stages.flat'})

    def test_a_thing_without_a_window(self):
        R = self.play(stump(), None, 'right'); self.assertEqual([r['id'] for r in R if r['do'] == 'thing'][:3], [1343, 1344, 1342]); self.assertEqual([r['item'] for r in R if r['do'] == 'gets'], [5003]); a, b = [r['c'] for r in R if r['do'] == 'thing'][:2]; self.assertEqual(b - a, 540)
        R = self.play(stump(), None, 'two'); self.assertTrue([r for r in R if r['do'] == 'say' and r['who'] == 'q' and 'a while yet' in r['text']], 'whoever comes by may look')
        w, u = bell(); R = self.play(w, u, 'two'); self.assertTrue([r for r in R if r['do'] == 'say' and r['who'] == 'q' and 'busy' in r['text']])

    def test_right_wrong_and_what_is_earned(self):
        w, u = bell(); R = self.play(w, u, 'right'); do = [r['do'] for r in R]; self.assertLess(do.index('talk'), do.index('open')); self.assertIn('They cut.', [r.get('text') for r in R]); i = next(r for r in R if r['do'] == 'spot'); self.assertEqual((i['spot'], i['at']), (7, [4, 4])); self.assertEqual([r['id'] for r in R if r['do'] == 'thing'], [2, 1]); self.assertIn('1 of 3.', [r.get('text') for r in R])
        shut_, talk = max(k for k, r in enumerate(R) if r['do'] == 'shut'), max(k for k, r in enumerate(R) if r['do'] == 'talk'); self.assertLess(shut_, talk, 'the window is shut before he speaks'); self.assertFalse([r for r in R if r['do'] == 'gets'])
        R = self.play(w, u, 'wrong'); self.assertEqual([r['id'] for r in R if r['do'] == 'thing'][0], 3); P = [r['row'][2] for r in R if r['do'] == 'ui' and r['row'][:2] == ['place', u['parts']['fill']]]; self.assertIn(-10, P); self.assertIn('Flat.', [r.get('text') for r in R])
        R = self.play(w, u, 'full'); self.assertEqual([r['item'] for r in R if r['do'] == 'gets'], [9], 'once, and not lost with a full pack'); full = next(k for k, r in enumerate(R) if r['do'] == 'say' and 'full' in r['text']); self.assertLess(full, next(k for k, r in enumerate(R) if r['do'] == 'gets')); self.assertIn('Yours.', [r.get('text') for r in R])

    def test_a_crack_that_runs_on(self):
        """Live, 23 December: a stage that is "held" does not pass in an empty yard; a blow that takes off more counts for more; who has the reward hears something else than "4 of 3"; the window stands aside; and he speaks when the new look has had time to come."""
        w, u = bell(); u['parts']['window'] = 0x79040000; w['window']['at'] = [-121, 0]; w['stages']['shut']['held'] = True; w['stages']['true']['counts'] = 2; w['person']['says']['true_had'] = [['happy', 'Again!']]; self.assertEqual(W.lacks(w), [])
        R = self.play(w, u, 'right'); self.assertIn('2 of 3.', [r.get('text') for r in R]); self.assertIn(['place', 0x79040000, -121, 0], [r.get('row') for r in R]); bare = next(r['c'] for r in R if r['do'] == 'thing' and r['id'] == 2); self.assertGreaterEqual(next(r['c'] for r in R if r['do'] == 'talk' and r.get('text') == '2 of 3.') - bare, 60)
        looks = [r for r in R if r['do'] == 'ui' and r['row'][:2] == ['hide', u['parts']['strike']] and r['row'][2] is False]; self.assertGreater(looks[0]['c'], next(r['c'] for r in R if r['do'] == 'open'), 'nothing runs before somebody looks'); R = self.play(w, u, 'full'); self.assertEqual([r['item'] for r in R if r['do'] == 'gets'], [9])

    def test_who_leaves_leaves_it_as_it_was(self):
        w, u = bell(); w['stages']['shut'].pop('lasts'), w['stages']['shut'].pop('then'); w['stages']['shut']['acts']['strike'] = dict(clip='blow', goes='half'); w['stages']['half'] = dict(look='bare', window='loose', acts=dict(strike=dict(goes='true', clip='blow'))); self.assertEqual(W.lacks(w), [])
        R = self.play(w, u, 'idle'); L = [r['id'] for r in R if r['do'] == 'thing']; self.assertTrue(not L or L[-1] == 1)

    def test_a_call_nobody_has_seen_work_is_named(self):
        """The stand-in answers only what the gallery's world and the server's own plugins have answered."""
        if not shutil.which('node'): self.skipTest('no node')
        with tempfile.TemporaryDirectory() as t:
            t = Path(t); shutil.copytree(KIT / 'extra', t / 'extra'); f = t / 'extra/Work.plugin.js'; s = f.read_text(encoding='utf8'); a = 'p.getMovementQueue().reset();'; self.assertEqual(s.count(a), 1); f.write_text(s.replace(a, a + ' p.danceWildly?.();'), encoding='utf8'); was, W.KIT = W.KIT, t
            try: self.assertEqual(W.record(self.export(stump()), stump(), 'right')['unknown'], ['player.danceWildly'])
            finally: W.KIT = was

    def test_a_state_of_a_window_whole(self):
        """`ui export` says how each state is reached from ANY other: played one after another in any order the calls give the picture that was built."""
        from osrskit import ui
        f = KIT.parent / 'examples/ui-tidetown'; a = ui.Interface(f) if (f / 'interface.json').exists() else self.skipTest('not built'); L = ui.looks(a); n = list(a.states); full = lambda s: [(c.get('text'), tuple(c.get('raw_position', ())), c.get('hidden')) for c in ({**ui.ifcodec.DEFAULTS, **c} for c in a.states[s])]
        now = {c['id']: {**ui.ifcodec.DEFAULTS, **c} for c in a.states[n[0]]}
        for s in [n[-1], n[0], n[len(n) // 2], n[1 % len(n)], n[-1]]:
            for k, i, *v in L[s]:
                if k == 'text': now[i]['text'] = v[0]
                elif k == 'place': now[i]['raw_position'] = v
                elif k == 'hide': now[i]['hidden'] = v[0]
            self.assertEqual([(c['text'], tuple(c['raw_position']), c['hidden']) for c in now.values()], full(s))


class TheFilm(unittest.TestCase):
    def test_a_window_moved_aside_is_whole(self):
        """Desktop-E: "at" moved the window and the cut stayed in the middle: half a window in the film, and `check` content."""
        from osrskit import ui
        f = KIT.parent / 'examples/ui-tidetown'; a = ui.Interface(f) if (f / 'interface.json').exists() else self.skipTest('not built'); g = a.ui['group']; top = a.ui['names'].get('window')
        if top is None: self.skipTest('no part called window')
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / 'w').mkdir(); (Path(t) / f'w/{g}-states.json').write_text(json.dumps(dict(parts=dict(window=next(c['id'] for c in next(iter(a.states.values())) if c['file'] == top))))); (Path(t) / f'w/{g}.json').write_text('{}'); (Path(t) / 'w/made_from.json').write_text(json.dumps(dict(folder=str(f))))
            one, two = (W.Window(Path(t), dict(window=dict(group=g, **k))) for k in ({}, dict(at=[-3, 2])))
        self.assertEqual([y - x for x, y in zip(one.crop, two.crop)], [-3, 2, -3, 2]); self.assertEqual(one.picture().tobytes(), two.picture().tobytes())


class WithTheGame(unittest.TestCase):
    def test_hands(self):
        self.assertIn('Hammer (2347)', W.hold(898)[3]); self.assertIn('it needs the tool worn', W.hold(401)[3]); self.assertEqual(W.hold(899)[3], 'weapon hand EMPTY, other hand EMPTY')

    def test_an_export_goes_over_its_own(self):
        from osrskit import export as E
        with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
            f, d = str(KIT.parent / 'examples/effect-coronation'), Path(t) / 'x'; E.main(f, str(d)); (d / 'game/old.txt').write_text('x'); E.main(f, str(d)); self.assertFalse((d / 'game/old.txt').exists()); (d / 'mine.txt').write_text('x'); self.assertRaises(SystemExit, E.main, f, str(d)); (d / 'mine.txt').unlink(); self.assertRaises(SystemExit, E.main, str(KIT.parent / 'examples/sedgeback'), str(d)); self.assertTrue((d / 'game').exists())

    def test_walls_have_names(self):
        from osrskit import scenery
        o = io.StringIO()
        with contextlib.redirect_stdout(o): scenery.walls('brickwall')
        self.assertIn('1902', o.getvalue()); self.assertRaises(SystemExit, scenery.walls, 'no such wall')

    def test_a_ground_nobody_knows(self):
        from osrskit import stage
        with self.assertRaisesRegex(SystemExit, 'arena, grass'): stage.Scene(None, 'dirt')

    def test_a_window_stands_among_windows(self):
        """Not among boss displays; and a yard that is a workshop is no lair."""
        from unittest import mock; from osrskit import cli, kinds, lineup
        with tempfile.TemporaryDirectory() as t, mock.patch.object(kinds, 'sheet') as s, contextlib.redirect_stdout(io.StringIO()):
            t = Path(t); (t / 'asset.json').write_text(json.dumps(dict(kind='interface', name='w'))); (t / 'interface.json').write_text(json.dumps(dict(kind='window'))); kinds.line(str(t), str(t / 'o')); self.assertEqual(json.loads((t / 'o.key.json').read_text())['company'], 'window'); (t / 'interface.json').write_text(json.dumps(dict(kind='hud'))); kinds.line(str(t), str(t / 'o')); self.assertEqual(json.loads((t / 'o.key.json').read_text())['company'], 'hud')
        with tempfile.TemporaryDirectory() as t, mock.patch.object(kinds, 'line') as lair, mock.patch.object(lineup, 'make') as room: (Path(t) / 'ensemble.json').write_text(json.dumps(dict(land='land.py', kind='workshop', pieces=[]))); cli.main(['lineup', t, 'x']); room.assert_called_once(); lair.assert_not_called()


if __name__ == '__main__': unittest.main()
