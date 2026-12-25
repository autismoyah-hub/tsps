"""python tests/test_ui.py      Interfaces. The first group needs no game files; the second reads the real cache and draws (about 10 s, no client)."""
import json, os, re, sys, tempfile, unittest
from pathlib import Path
KIT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(KIT)); sys.dont_write_bytecode = True
import numpy as np
from osrskit import config, ui
from osrskit.codec import ifcheck, ifcodec, ifdraw, ifparts as P


def one(tree, group=30999):
    """A tree of parts as a scene."""
    k = P.Parts(group); k.grids, k.items = [], []; tree.lay(k); return ui.Scene([{**ifcodec.DEFAULTS, **c} for c in k.comps])


def bad(s, kind='hud'): s.draw(); return [t for lv, t in ifcheck.check(s, kind, ui.cache()) if lv == 'BAD']


class Offline(unittest.TestCase):
    def test_frames_close_without_gap_or_overlap(self):
        for f in (*P.BEVELS, *P.TILES):
            m = np.zeros((41, 67), int)
            for _, x, y, w, h, _ in P.frame(f, 67, 41): m[y:y + h, x:x + w] += 1
            self.assertEqual(m.max(), 1, f); self.assertTrue((m[0] == 1).all() and (m[-1] == 1).all() and (m[:, 0] == 1).all() and (m[:, -1] == 1).all(), f)

    def test_places_from_every_side(self):
        c = lambda i, up, **k: {**ifcodec.DEFAULTS, 'id': i, 'parent': up, 'kind': 0, **k}
        L = ifdraw.layout([c(1, None, size_mode=[1, 1]), c(2, 1, raw_size=[100, 50], position_mode=[1, 1]), c(3, 2, raw_size=[10, 10], raw_position=[5, 5], position_mode=[2, 2]), c(4, 2, raw_size=[8192, 20], size_mode=[2, 1])])
        self.assertEqual((L[1]['size'], L[2]['at'], L[3]['at'], L[4]['size']), ([512, 334], [206, 142], [291, 177], [50, 30]))

    def test_colours_come_from_the_game(self):
        self.assertEqual(P.colour('orange'), 0xff981f)
        for c in ('gild', 0xc8aa64): self.assertRaises(P.UIError, P.colour, c)

    def test_a_server_can_drive_the_states(self):
        a = dict(file=0, kind=4, text='1', raw_position=[0, 0]); self.assertEqual(ifcheck.drivable(dict(a=[a], b=[dict(a, text='2', raw_position=[3, 0], hidden=True)])), [])
        self.assertEqual(ifcheck.drivable(dict(a=[a], b=[dict(a, raw_size=[9, 9])]))[0][0], 'BAD'); self.assertEqual(ifcheck.drivable(dict(a=[a], b=[a, a]))[0][0], 'BAD')

    def test_the_kit_runs_without_the_extras(self):
        old = {k: os.environ.get('OSRSKIT_' + k) for k in ('CACHE242', 'UI_STATES')}
        try:
            for k in old: os.environ['OSRSKIT_' + k] = str(KIT / 'nowhere')
            config.path.cache_clear(); self.assertIsNone(config.maybe('cache242')); self.assertIsNone(config.maybe('ui_states'))
        finally:
            for k, v in old.items(): os.environ.pop('OSRSKIT_' + k) if v is None else os.environ.update({'OSRSKIT_' + k: v})
            config.path.cache_clear()


@unittest.skipIf(os.environ.get('OSRSKIT_OFFLINE'), 'offline run')
class WithTheGame(unittest.TestCase):
    def test_finds_real_ones_by_name(self): self.assertIn(303, [r[0] for r in ui.find('hpbar')])

    def test_our_boss_bar_is_the_live_one(self):
        r = ui.real(303); a, b = r.draw(), ui.live_bar('Moss giant', 34, 60).draw(); x, y, w, h = r.box(); self.assertEqual(int((a[y:y + h, x:x + w] != b[y:y + h, x:x + w]).sum()), 0)
        s = one(ui.Hud(150, ui.Col([ui.Title('Cerberus'), ui.Bar(412, 600)], 1))); self.assertEqual(s.box(), (3, 26, 148, 42)); self.assertEqual(bad(s), [])

    def test_real_windows_have_no_fault(self):
        for g in (4, 23, 539, 648, 868):
            s = ui.real(g); s.draw(); self.assertEqual([t for lv, t in ifcheck.check(s, 'window', ui.cache()) if lv == 'BAD'], [], g)

    def test_a_window_of_ours(self):
        s = one(ui.Window('Test', 260, 220, ui.Col([ui.Items(5, 2), ui.Spacer(grow=1), ui.Row([ui.IconButton('bin'), ui.Spacer(grow=1), ui.Button('Take all')])]))); self.assertEqual(bad(s, 'window'), [])
        self.assertEqual({f['family'] for f in ifcheck.boxes(s)}, {'steel', 'dark bevel'})

    def test_a_drawing_of_ours_and_of_the_game(self):
        """A model in an interface: a real one stands where the client puts it, one of ours is drawn, hidden, checked and exported with its model."""
        s = ui.real(963); a = s.draw(); self.assertFalse([i for i, q in s.missing if q == 'model']); self.assertTrue((a.reshape(-1, 3)[:, 0].astype(int) > 150).sum() > 5000)          # the red clock of Drakan's castle
        from osrskit.drawn import Plate
        from osrskit.colour import hsl
        with tempfile.TemporaryDirectory() as d:
            q = Path(d); Plate().block([(-20, -10), (20, -10), (20, 10), (-20, 10)], hsl(0, 0, 90), edge=3).save(q / 'slab.bin'); (q / 'asset.json').write_text('{"kind": "interface", "name": "Slab"}')
            old = os.getcwd(); os.chdir(d)
            try: ui.save(30998, on=ui.Window('Slab', 120, 120, ui.Drawing('slab.bin', 40, 20, name='slab')), off=ui.Window('Slab', 120, 120, ui.Drawing('slab.bin', 40, 20, name='slab', hidden=True)))
            finally: os.chdir(old)
            i = ui.Interface(d); on, off = i.draw('on'), i.draw('off'); y, x = np.nonzero((on != off).any(2)); self.assertEqual((int(np.ptp(x)) // 2, int(np.ptp(y)) // 2), (19, 9)); self.assertEqual(ui.check(d), 0); ui.export(d)
            w = json.loads((q / 'tsps/30998.json').read_text()); m = [v for v in w['widgets'] if v['type'] == 6]; r = json.loads((q / 'tsps/merge/custom-definitions.json').read_text())['assets']; self.assertEqual([v['modelId'] for v in m], [v['id'] for v in r]); self.assertTrue((q / 'tsps/server/data/assets' / r[0]['file']).exists())

    def test_refuses_what_does_not_fit(self):
        for t in (ui.Hud(60, ui.Title('Commander Zilyana')), ui.Window('T', 600, 200, ui.Spacer()), ui.Hud(None, ui.Place(20, 20, [(0, 0, 10, 10, ui.Label('too long'))]))): self.assertRaises(ui.UIError, one, t)

    def test_finds_faults(self):
        t = ui.Label('Phase two', 'p11', 'white'); s = one(ui.Hud(None, ui.Place(90, 30, [(0, 0, t), (4, 4, ui.Label('0:42', 'p11'))]))); self.assertTrue(any('over each other' in x for x in bad(s)))
        s = one(ui.Hud(None, ui.Place(90, 60, [(0, 0, ui.Rect(90, 60, 'olive'))]))); self.assertTrue(any('flat' in x for x in bad(s)))
        s = one(ui.Hud(None, t)); next(w for w in s.comps if w['kind'] == 4)['text_shadow'] = False; self.assertTrue(any('shadow' in x for x in bad(s)))

    def test_a_stock_panel_with_a_new_title_is_called_a_copy(self):
        s = ui.real(868); c = [dict(w, text='Reliquary Chest') if w['text'] == 'Lunar Chest' else w for w in s.comps]; self.assertNotEqual(c, s.comps); self.assertGreater(ui.likeness(ui.Scene(c, s.lay), s), 90)

    def test_the_example_builds_checks_and_exports(self):
        from contextlib import redirect_stdout; from io import StringIO; from shutil import copytree
        with tempfile.TemporaryDirectory() as t, redirect_stdout(StringIO()):
            d = Path(t) / 'x'; copytree(KIT.parent / 'examples/ui-lampwatch', d); ui.main(['build', str(d)]); self.assertEqual(ui.main(['check', str(d)]), 0); ui.main(['export', str(d)]); a = ui.Interface(d)
            f = json.loads((d / 'tsps/30960.json').read_text()); q = json.loads((d / 'tsps/30960-states.json').read_text()); self.assertEqual(len(f['widgets']), len(a.states['idle'])); self.assertTrue(f['overlay'])
            now = {w['id']: dict(w) for w in f['widgets']}                      # play the calls from state to state: the last picture must come out
            for c in (c for step in q['steps'].values() for c in step):
                w = now[c[1]]
                if c[0] == 'text': w['text'] = c[2]
                elif c[0] == 'place': w['rawX'], w['rawY'] = c[2:]
                elif c[0] == 'hide': w['hidden'] = w['isHidden'] = w['cachedHidden'] = c[2]
            self.assertEqual(list(now.values()), ui.widgets(list(a.states.values())[-1], a.group))


if __name__ == '__main__':
    unittest.main(verbosity=1)
