"""python tests/test_believed.py      The desk work of "is the whole of it believed" (osrskit/believed.py); needs no game files."""
import io, json, sys, tempfile, unittest
from contextlib import redirect_stdout
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.dont_write_bytecode = True
from osrskit import believed as B, judge

SHEET = ['Bouncer', 'ours: lair', 'Yama', 'Chronozon', 'Penance Queen', 'Agrith-Naar']
SAID = """Here is what I see.
1: Bouncer | 84 | old plain hound
2: no | 62 | plain troll, worn cliffs
**3:** no | 30 | too many symbols
4: "no" | 50 | simple cave
5: Penance Queen | 90 | eye on a stalk
6: no | 40 | spikes evenly set"""


class Believed(unittest.TestCase):
    def room(self, d):
        k = Path(d) / 'r-key'; k.mkdir(); (k / 'believed.json').write_text(json.dumps({c: dict(model=m, places=SHEET, say='') for c, m in (('bcdfg', 'opus'), ('hjklm', 'fable'))})); return str(Path(d) / 'r')

    def test_answers_go_to_whoever_stands_there(self):
        with tempfile.TemporaryDirectory() as d:
            r = self.room(d); f = Path(d) / 'a.txt'; f.write_text(f'bcdfg\n{SAID}\n\nhjklm\n{SAID.replace("| 62 |", "| 40 |")}\n')
            with redirect_stdout(io.StringIO()) as o: self.assertEqual(judge.main(['believed', r, '--hear', str(f)]), 0); judge.main(['believed', r, '--count'])
            t = o.getvalue(); self.assertIn('2 of 2 have answered', t); row = next(l for l in t.splitlines() if l.startswith('ours: lair')).split(); self.assertEqual(row[2:], ['2', '0', '-', '51', '62', '40', '1', 'of', '2'])
            row = next(l for l in t.splitlines() if l.startswith('Bouncer')).split(); self.assertEqual(row[1:5], ['2', '2', '84', '-'])          # named: it says nothing about being believed

    def test_what_cannot_be_read_is_not_counted(self):
        with tempfile.TemporaryDirectory() as d:
            r = self.room(d); f = Path(d) / 'a.txt'; f.write_text('bcdfg\n' + SAID.replace('4: "no" | 50', '4: "no" | 150') + '\nhjklm\n1: no | 50 | alone\nzzzzz\n' + SAID)
            with redirect_stdout(io.StringIO()) as o: self.assertEqual(judge.main(['believed', r, '--hear', str(f)]), 1)
            self.assertIn('0 of 2 have answered', o.getvalue()); self.assertIn('was never dealt', o.getvalue())

    def test_the_room_after_a_moment(self):
        with tempfile.TemporaryDirectory() as d:
            L = Path(d) / 'lair'; L.mkdir(); (L / 'ensemble.json').write_text(json.dumps(dict(pieces=[dict(use='pieces/keys', at=[1, 1]), dict(use=362, at=[2, 2])], when=dict(wake=[[0, 'pieces/keys', 'taken']]), actors=[dict(use=239, at=[3, 3])], players=[dict(at=[3, 1])])))
            e = json.loads((Path(B.scene(f'{L}@wake')) / 'ensemble.json').read_text()); self.assertEqual(e['pieces'][0]['state'], 'taken'); self.assertEqual(e['actors'][0]['use'], 239); self.assertTrue(Path(e['pieces'][0]['use']).is_absolute())
            with self.assertRaises(SystemExit): B.scene(f'{L}@death')


if __name__ == '__main__':
    unittest.main(verbosity=1)
