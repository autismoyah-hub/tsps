"""From a sheet to a body (osrskit/sheet.py): a sheet of a body that is known is read back with its own measures; what was moved in the body or in one view is told, and where; two views that
touch, a side view that looks the other way and ground lines are handled or refused with a word. And what `check` says of a body whose every face is marked flat."""
import contextlib, io, sys, tempfile, unittest
from pathlib import Path
import numpy as np
from PIL import Image
KIT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(KIT))
from osrskit import check, sheet
from osrskit.colour import hsl
from osrskit.model import Model
from osrskit.pull import Skin, ring
BROWN, RED, PALE = hsl(5, 4, 40), hsl(0, 6, 34), hsl(9, 2, 90)


def beast(path, tail=60, arm=70):
    """A two-legged thing with its head in front, a tail behind and one horn on its left: no two sides of it are alike. 200 units high."""
    s = Skin([(0, 50, -18), (22, 50, -14), (26, 50, 10), (0, 50, 20)], [(0, 130, -14), (30, 130, -12), (30, 130, 12), (0, 130, 16)], paint=BROWN)
    s.split(s.at((12, 50, 0), (0, -1, 0)), (12, 50, -16), (12, 50, 15)); s.limb(s.at((20, 50, 0), (0, -1, 0)), [ring((20, 25, -6), 8, 8, 5), (ring((20, 0, -10), 9, 14, 5), dict(paint=RED))])
    s.limb(s.at((30, 90, 0), (1, 0, 0)), [ring((50, arm, -20), 7, 7, 5, (1, 0, -.4)), (ring((70, arm - 10, -40), 5, 5, 5, (1, 0, -.8)), dict(paint=PALE))])
    s.tip(s.at((8, 90, 18), (0, 0, 1)), (6, tail, 70), paint=RED); s.mirror(); h = s.pull(s.at((0, 130, 0), (0, 1, 0)), to=ring((0, 150, -20), 16, 20, 6)); h = s.pull(h, to=ring((0, 172, -28), 14, 18, 6)); s.tip(h, (12, 200, -20), paint=PALE); s.save(path, ['hips']); return str(path)


def said(f, *a, **k):
    o = io.StringIO()
    with contextlib.redirect_stdout(o): r = f(*a, **k)
    return r, o.getvalue()


class Offline(unittest.TestCase):
    @classmethod
    def setUpClass(c):
        c.dir = tempfile.TemporaryDirectory(); c.d = Path(c.dir.name); c.body = beast(c.d / 'model.bin'); c.pic = c.d / 'sheet.png'; said(sheet.make, c.body, c.pic); c.V = sheet.body_of(c.body)[0]

    @classmethod
    def tearDownClass(c): c.dir.cleanup()

    def test_read_gives_the_measures_back(self):
        L = sheet.read(self.pic, 4, 200); self.assertEqual([v.name for v in L], ['front', 'side', 'back', '34']); V = self.V; f, s, b, q = L
        for got, want in ((f.box(), (V[:, 0].min(), V[:, 0].max())), (b.box(), (-V[:, 0].max(), -V[:, 0].min()))): self.assertLess(abs(got[0] - want[0]) + abs(got[2] - want[1]), 4)
        self.assertLess(abs(s.box()[2] - s.box()[0] - np.ptp(V[:, 2])), 3); self.assertLess(abs(q.turn - 35), 11)          # how far a view is turned comes out to ten degrees, not better

    def test_a_body_lies_over_its_own_sheet(self):
        N, t = said(sheet.beside, self.body, self.pic, self.d / 'b.png', 4, 200); self.assertGreater(min(N), .975, t); self.assertTrue((self.d / 'b.png').exists())

    def test_tilted_means_from_above(self):
        P = sheet.turned(np.array([[0, 0, -50.], [0, 0, 50.], [0, 40, 0]]), 0, 30); self.assertGreater(P[1, 1], P[0, 1])                       # seen from above what lies further back stands higher in the picture
        p = self.d / 'tilt.png'; said(sheet.make, self.body, p, tilt=20); up, down = (said(sheet.beside, self.body, p, self.d / 'h.png', 4, 200, tilt=t)[0] for t in (20, -20)); self.assertGreater(min(up), .95); self.assertLess(max(down[0], down[2]), .9)

    def test_what_is_wrong_inside_the_outline(self):
        m = Model.load(self.body); m.d['colors'] = [RED] * len(m.F); m.save(self.d / 'red.bin'); inside = lambda b: [float(l.split('inside')[1].split()[0]) for l in said(sheet.beside, b, self.pic, self.d / 'i.png', 4, 200)[1].splitlines() if ' inside ' in l and 'deg' in l]; a, b = inside(self.body), inside(self.d / 'red.bin'); self.assertLess(max(a), 6); self.assertGreater(min(b), 3 * max(a))

    def test_eight_views_in_two_rows(self):
        p = self.d / 'eight.png'; said(sheet.make, self.body, p, 8); N, t = said(sheet.beside, self.body, p, self.d / 'b8.png', 8, 200); self.assertEqual(len(N), 8); self.assertGreater(min(N), .975, t)

    def test_a_part_in_another_place_is_told(self):
        o = beast(self.d / 'other.bin', tail=110); N, t = said(sheet.beside, o, self.pic, self.d / 'c.png', 4, 200); line = next(l for l in t.splitlines() if l.startswith('side')); self.assertLess(N[1], .95); self.assertIn('too much', line); self.assertIn('missing', line); self.assertGreater(N[0], N[1])

    def test_wrong_height_is_told(self): self.assertIn('ours is 200 units high', said(sheet.beside, self.body, self.pic, self.d / 'e.png', 4, 260)[1])

    def test_views_that_agree_and_a_view_that_does_not(self):
        good = '\n'.join(sheet.against(sheet.read(self.pic, 4, 200), 200)); self.assertNotIn('only in', good, good); self.assertNotIn('stand where', good, good); o = beast(self.d / 'arm.bin', arm=115); p = self.d / 'arm.png'; said(sheet.make, o, p); a, b = Image.open(self.pic), Image.open(p); w = a.width // 4; wb = b.width // 4
        n = Image.new('RGB', a.size, a.getpixel((0, 0))); n.paste(a); n.paste(a.getpixel((0, 0)), (2 * w, 0, 3 * w, a.height)); n.paste(b.crop((2 * wb, 0, 3 * wb, b.height)).crop((0, 0, w, a.height)), (2 * w, 0)); n.save(self.d / 'mix.png')
        bad = '\n'.join(sheet.against(sheet.read(self.d / 'mix.png', 4, 200), 200)); self.assertIn('only in the front', bad); self.assertIn('only in the back', bad)

    def test_the_other_side(self):
        p = self.d / 'right.png'; said(sheet.make, self.body, p, turns=[0, 270, 180, 35]); L = sheet.read(p, 4, 200, [0, 270, 180, None]); self.assertEqual(L[1].name, 'sideb'); self.assertGreater(min(said(sheet.beside, self.body, p, self.d / 'f.png', 4, 200, [0, 270, 180, None])[0]), .94); self.assertLess(abs(L[3].turn - 35), 11)

    def test_paints(self):
        T = sheet.tones(sheet.read(self.pic, 4, 200)); from osrskit.colour import split
        got = [tuple(map(int, split(c)))[:2] for _, c, *_ in T]; [self.assertIn((h, s), got) for h, s in ((5, 4), (0, 6))]; red = next(t for t in T if tuple(map(int, split(t[1])))[:2] == (0, 6)); self.assertLess(red[4]['front'][0], 10); self.assertLess(abs(sum(t[0] for t in T) - 1), .05)

    def test_frame_lines_and_a_light_ground(self):
        I = np.asarray(Image.open(self.pic)).copy(); g = I[0, 0].copy(); I[(I == g).all(2)] = (214, 214, 214); w = I.shape[1] // 4
        for i in range(1, 4): I[:, i * w - 1:i * w + 2] = 0
        rng = np.random.default_rng(1); I = np.clip(I + rng.integers(-3, 4, I.shape), 0, 255).astype(np.uint8); Image.fromarray(I).save(self.d / 'light.png'); self.assertGreater(min(said(sheet.beside, self.body, self.d / 'light.png', self.d / 'g.png', 4, 200)[0]), .92)

    def test_views_that_touch(self):
        I = np.asarray(Image.open(self.pic)); w = I.shape[1] // 4; at = lambda n: np.flatnonzero((np.abs(I[:, n * w:(n + 1) * w].astype(int) - I[0, 0]).max(2) > 9).any(0)); f, q = at(0), at(1); q0 = int(q[0]); n = I.copy(); n[:, :w] = I[0, 0]; s = w + q0 - int(f[-1]) + 3; n[:, s:w + q0 + 4] = I[:, :int(f[-1]) + 1]
        q = [q0]; Image.fromarray(n).save(self.d / 'touch.png')
        with self.assertRaises(SystemExit) as e: sheet.read(self.d / 'touch.png', 4, 200)
        self.assertIn('--cuts', str(e.exception)); L = sheet.read(self.d / 'touch.png', 4, 200, cuts=[w + int(q[0]), 2 * w, 3 * w]); self.assertEqual(len(L), 4)

    def test_what_read_leaves(self):
        o = self.d / 'out'; _, t = said(sheet.main, ['read', str(self.pic), str(o), '--high', '200']); self.assertTrue({'front.png', 'side-top.png', 'back-low.png', '34-mid.png', 'all.png'} <= {p.name for p in o.iterdir()}); self.assertIn('DO THE VIEWS AGREE?', t); said(sheet.main, ['read', str(self.pic), str(o / 'arm.png'), '--high', '200', '--part', 'side:-60,40,0,110']); self.assertGreater(min(Image.open(o / 'arm.png').size), 600)
        with self.assertRaises(SystemExit): sheet.main(['read', str(self.pic), str(o), '--part', 'top:0,0,1,1'])

    def test_an_empty_picture(self):
        Image.new('RGB', (300, 200), (9, 9, 9)).save(self.d / 'none.png')
        with self.assertRaises(SystemExit): sheet.read(self.d / 'none.png')

    def test_every_face_flat(self):
        m = Model.load(self.body); self.assertFalse(check.faceted(m)); n = len(m.F); m.d['render_types'] = [1] * n; self.assertTrue(check.faceted(m)); m.d['render_types'][0] = 0; self.assertFalse(check.faceted(m))


    def test_the_chapter_s_example_runs(self):
        import os, re
        code = re.search(r'```python\n(.*?)```', (KIT.parent / 'craft' / 'sheet.md').read_text(encoding='utf8'), re.S)[1]; here = os.getcwd(); os.chdir(self.d); (self.d / 'ex').mkdir()
        try: _, t = said(exec, code.replace("'model.bin'", "'ex/model.bin'"), {})
        finally: os.chdir(here)
        self.assertEqual(t.strip(), '{}'); m = Model.load(self.d / 'ex' / 'model.bin'); self.assertEqual(set(m.L.tolist()), {1, 2, 3, 4}); self.assertEqual(m.facts([128] * 3)['open_edges'], 0)

    def test_a_low_long_body_gets_a_low_sheet(self):
        m = Model.load(self.body); m.d['vertices'] = [[x, y // 4, z * 3] for x, y, z in m.d['vertices']] if 'vertices' in m.d else m.d; p = self.d / 'low.bin'; m.save(p); said(sheet.make, p, self.d / 'low.png'); a = Image.open(self.d / 'low.png'); self.assertLess(a.height, a.width / 4 + 1)


if __name__ == '__main__': unittest.main(verbosity=1)
