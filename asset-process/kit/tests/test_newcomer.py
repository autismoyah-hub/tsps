"""What a newcomer ran into (trials/2026-12-26-tallwater/DIARY.md): each stays mended."""
import contextlib, io, json, tempfile, unittest
from pathlib import Path
import numpy as np
from osrskit import calls, gear, look, scenery
from osrskit.model import Model
T = Path(__file__).resolve().parents[2] / 'trials/2026-12-26-tallwater'
class Newcomer(unittest.TestCase):
    def test_crisp_keeps_the_form_and_parts_the_planes(s):
        P = [[x, y, z] for x in (0, 64) for y in (0, -64) for z in (0, 64)]; F = [[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1], [2, 3, 7], [2, 7, 6], [0, 2, 6], [0, 6, 4], [1, 5, 7], [1, 7, 3]]
        m = Model.new(P, F, [100] * 12, [1] * 8); c = m.crisp(); s.assertEqual(len(c.V), 24); s.assertTrue((m.V[m.F] == c.V[c.F]).all()); s.assertEqual(set(c.L.tolist()), {1}); c.encode(); s.assertEqual(len(m.crisp(100).V), 8)
    def test_the_builders_stand_on_the_page(s):
        t = calls.page('thing'); [s.assertIn(w, t) for w in ('osrskit.mass import Mass', 'b.lump(', 'p.beam(', 'm.crisp(')]
    def test_find_takes_commas_and_says_when_there_is_nothing(s):
        o = io.StringIO()
        with contextlib.redirect_stdout(o): gear.main(['find', 'elder maul,nosuchthing'])
        s.assertIn('21003 Elder maul', o.getvalue()); s.assertIn('nothing worn or held is called "nosuchthing"', o.getvalue())
    def test_a_peer_without_a_head_is_drawn_all_the_same(s):
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()): s.assertTrue(Path(look.close(T / 'wading-hog', views=('front34',), peers=[13132], out=str(Path(d) / 'c.png'))).exists())
    def test_our_player_holds_our_own_weapon_in_our_own_land(s):
        R = scenery.Room(T / 'tallwater-ford'); q = R.scene(); L = [l for l in q.lines if l.startswith('player')]; s.assertEqual(len(L), 1); own = json.loads((T / 'ferrymans-quant/asset.json').read_text(encoding='utf8'))
        i = [int(v) for v in L[0].split()[5].split(',')]; s.assertIn(1127, i); s.assertGreater(max(i), 30000); s.assertIn(f'walk={own["anims"]["walk"]}', L[0])
    def test_the_worked_creatures_find_what_they_import(s): s.assertTrue((T.parent / '2026-12-26-holdfast/scripts/facet.py').exists())
if __name__ == '__main__': unittest.main()
