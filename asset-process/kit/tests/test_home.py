"""Whose folder is this (osrskit/home.py), and the desk work of a blind test (osrskit/judge.py)."""
import contextlib, io, json, os, subprocess, sys, tempfile, unittest
from pathlib import Path
from PIL import Image, PngImagePlugin
KIT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(KIT))
from osrskit import home, judge


def a_tree(t, frozen=False):
    """A folder that looks like the process: START.md, kit/osrs.py, a filed piece."""
    for d in ('kit', 'craft', 'trials/x/boss'): (t / d).mkdir(parents=True)
    (t / 'START.md').write_text('x'); (t / 'kit/osrs.py').write_text('x'); frozen and (t / 'VERSION').write_text('x'); return t


class Home(unittest.TestCase):
    def test_what_is_shut(self):
        with tempfile.TemporaryDirectory() as d:
            t = a_tree(Path(d) / 'live'); z = a_tree(Path(d) / 'frozen', True); mine = Path(d) / 'mine'; mine.mkdir()
            for p in ('a.png', 'kit/x.py', 'craft/x.md', 'START.md'): self.assertTrue(home.shut(t / p, t), p)
            self.assertFalse(home.shut(t / 'trials/x/boss/board.png', t)); self.assertFalse(home.shut(t / 'trials/x/boss/board.png', t / 'trials/x')); self.assertTrue(home.shut(t / 'trials/x/boss/board.png', mine)); self.assertTrue(home.shut(z / 'trials/x/a', z / 'trials/x'))
            self.assertFalse(home.shut(mine / 'boss/board.png', mine)); self.assertFalse(home.shut(5))

    def test_arguments_hold_from_another_folder(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d).resolve(); (d / 'boss/low').mkdir(parents=True); b = (d / 'boss').as_posix()
            self.assertEqual(home.whole(['board', 'boss', '--versus', 'boss/low,2215', '--out=boss', 'boss*4,30', '1,2', 'nothing'], d), ['board', b, '--versus', b + '/low,2215', '--out=' + b, b + '*4,30', '1,2', 'nothing'])

    def test_nothing_is_written_into_the_kits_folder(self):
        """Through the front door: a script runs in ITS folder; a write into the kit's folder stops and leaves nothing."""
        with tempfile.TemporaryDirectory() as d:
            d = Path(d); (d / 'deep').mkdir(); (d / 'other').mkdir(); (d / 'other/in.txt').write_text('x'); go = lambda *a: subprocess.run([sys.executable, str(KIT / 'osrs.py'), *map(str, a)], cwd=d / 'other', capture_output=True, text=True)
            (d / 'deep/b.py').write_text("import sys, pathlib\npathlib.Path('pieces').mkdir(); open('pieces/a', 'w').write(open(sys.argv[1]).read())\n"); r = go('run', d / 'deep/b.py', 'in.txt'); self.assertEqual((r.returncode, (d / 'deep/pieces/a').exists(), (d / 'other/pieces').exists()), (0, True, False), r.stderr)
            bad = [KIT / 'stray.txt', KIT.parent / 'stray.txt', KIT.parent / 'craft/stray.txt', KIT.parent / 'examples/stray.txt']          # the last: one works there, but not from outside the tree
            for p in bad: (d / 'deep/c.py').write_text(f'open({str(p)!r}, "w").write("x")\n'); r = go('run', d / 'deep/c.py'); self.assertFalse(p.exists(), p); self.assertIn('NOT WRITTEN', r.stderr); self.assertNotEqual(r.returncode, 0)

    def test_a_build_is_watched_too(self):
        """The script of a build is a process of its own: in a frozen copy nothing is made; in one's own folder it builds, but not into the kit."""
        from osrskit.asset import Asset
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()):
            z = a_tree(Path(d) / 'frozen', True) / 'trials/x/boss'; mine = Path(d) / 'mine'; mine.mkdir(); bad = KIT / 'stray.txt'
            for p, more in ((z, ''), (mine, f'open({str(bad)!r}, "w")')): (p / 'asset.json').write_text(json.dumps(dict(kind='object', build='build.py'))); (p / 'build.py').write_text(f'import helper; open("made.txt", "w").write(__file__); {more or None}'); (p / 'helper.py').write_text('')
            with self.assertRaises(home.Shut): Asset(z).build()
            self.assertFalse((z / 'made.txt').exists())
            with self.assertRaises(SystemExit) as e: Asset(mine).build()
            self.assertIn('nothing is written into the folder the kit lies in', str(e.exception)); self.assertFalse(bad.exists()); self.assertTrue(Path((mine / 'made.txt').read_text()).is_absolute())
            (mine / 'build.py').write_text('open("made.txt", "w").write("again")'); Asset(mine).build(); self.assertEqual((mine / 'made.txt').read_text(), 'again')

    def test_a_picture_of_somebody_elses_piece(self):
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stderr(io.StringIO()) as e:
            t = a_tree(Path(d) / 'live'); was = home.STOOD, os.environ.get('OSRSKIT_SCRATCH')
            from osrskit import config
            try:
                home.STOOD = Path(d); os.environ['OSRSKIT_SCRATCH'] = str(Path(d) / 's'); (Path(d) / 's').mkdir(); config.path.cache_clear(); p = home.beside(t / 'trials/x/boss', 'board.png'); self.assertEqual(p.relative_to(Path(d) / 's').as_posix(), 'looked/x-boss/board.png'); self.assertIn('not yours', e.getvalue())
                home.STOOD = t; self.assertEqual(home.beside(t / 'trials/x/boss', 'board.png'), t / 'trials/x/boss/board.png')
            finally:
                home.STOOD = was[0]; os.environ.pop('OSRSKIT_SCRATCH') if was[1] is None else os.environ.__setitem__('OSRSKIT_SCRATCH', was[1]); config.path.cache_clear()


class Judge(unittest.TestCase):
    def sheets(self, d):
        info = PngImagePlugin.PngInfo(); info.add_text('who', 'ours')
        for n, k in (('a', dict(asset='Bell', ours=2, places=['1 Cow', 'OURS Bell', '2 Dog', '3 Cat'])), ('c', dict(asset='Bell', ours=3, places=['1 Cow', '2 Dog', 'CONTROL 9', '3 Cat'])), ('m', dict(asset=['v1', 'v2'], ours=[1, 5], places=[*(['OURS v1'] + ['1 Cow'] * 3 + ['OURS v2'] + ['2 Dog'] * 7)]))):
            Image.new('RGB', (8, 8), (9, 9, 9)).save(d / f'{n}.png', pnginfo=info); (d / f'{n}.key.json').write_text(json.dumps(dict(k, seed=1)))
        Image.new('RGB', (8, 8)).save(d / 'a-walk.png'); return [d / 'a.png', d / 'a-walk', d / 'c.png', d / 'm.png']

    def test_deal_answer_count(self):
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()) as out:
            d = Path(d); (d / 'x').mkdir(); T = judge.deal(d / 'room', self.sheets(d / 'x'), what='frozen'); room = sorted(p.name for p in (d / 'room').iterdir()); self.assertEqual(len(T), 8); self.assertEqual(room, sorted(t['code'] + '.png' for t in T)); self.assertFalse(Image.open(d / 'room' / room[0]).info)
            book = {b['code']: b for b in judge.table(d / 'room-key/book.csv')}; self.assertEqual({b['asked'] for b in book.values()}, {'standing', 'walk', 'memory'}); self.assertTrue(all('key' not in t['ask'] and 'Bell' not in t['ask'] for t in T))
            by = lambda q, w='': next(c for c, b in book.items() if b['asked'] == q and b['what'].endswith(w) and c not in done); done = set(); say = []
            for q, w, pick in (('standing', 'frozen', '2'), ('walk', '', '1'), ('standing', 'in its place', '3'), ('memory', '', '1,2,3,4')): c = by(q, w); done.add(c); say.append(f'{c} | {pick} | 60 | the knee')
            c = by('memory'); done.add(c); say.append(f'{c}\nPICK: 5, 6, 7, 8\nWHY: a b c'); self.assertEqual(judge.answer(d / 'room', ['\n'.join(say)]), [])
            self.assertEqual(len(judge.answer(d / 'room', ['zzzzz | 1 | 5 | x', f'{c} | 1,2,3,4 | | y', f'{by("walk")} | 7 | 50 | z'])), 3)          # nobody's code, a second answer, a place that is not there
            R = judge.count(d / 'room'); self.assertEqual(sum(bool(r['picked']) for r in R), 5); t = out.getvalue(); self.assertIn('| Bell frozen | standing | **1 of 1**', t); self.assertIn('| Bell frozen, a real one in its place | standing | **1 of 1**', t); self.assertEqual({l.count('|') for l in t.splitlines() if l.startswith('| ')}, {7}); self.assertIn('**2 of 2** kept in mind', t); self.assertIn('NOT ANSWERED (3)', t)
            again = judge.deal(d / 'room', [d / 'x/a.png'], models=('opus',)); self.assertNotIn(again[0]['code'], book); self.assertEqual(len(judge.table(d / 'room-key/book.csv')), 9)
            with self.assertRaises(SystemExit): judge.deal(d / 'room', [d / 'x/none.png'])


if __name__ == '__main__': unittest.main()
