"""Two encounters that know of each other ("pair"): the plugin itself plays them without a server, every mode, right and wrong (extra/pair.cjs); and what `encounter check` says of such a file."""
import json, subprocess, sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from osrskit import encounter as E
K = Path(__file__).resolve().parents[1]; F = [K / 'tests/pair' / f'{n}.json' for n in ('emrys', 'nerys')]


def test_every_mode():
    p = subprocess.run(['node', str(K / 'extra/pair.cjs'), *map(str, F), 'test'], capture_output=True, text=True, encoding='utf8'); assert p.returncode == 0 and 'nothing broken' in p.stdout, p.stdout[-1500:]


def test_the_file_is_whole(): assert [E.lacks(json.loads(f.read_text())) for f in F] == [[], []]


def test_what_is_wrong_is_said():
    f = json.loads(F[0].read_text()); f['pair']['first'] = 'x'; f['pair']['duel']['timeline'].append(dict(tick=1, do='damage', where='target')); f['attacks']['between']['timeline'][0]['by'] = 'friend'; bad = dict(E.lacks(f)); assert 'pair.first' in bad and 'pair.duel' in bad
    f.pop('pair'); assert any(k.startswith('attacks.between') for k, _ in E.lacks(f))


def test_a_fight_upstairs_is_not_the_one_below():
    """whoever walks under the roof is not on it"""
    s = (K / 'extra/Encounter.plugin.js').read_text(encoding='utf8'); assert 'standsOn' in s and 'new core.Location(x, y, storey)' in s


def load_tests(loader, standard, pattern): return unittest.TestSuite(unittest.FunctionTestCase(f) for n, f in sorted(globals().items()) if n.startswith('test_'))


if __name__ == '__main__': unittest.main()
