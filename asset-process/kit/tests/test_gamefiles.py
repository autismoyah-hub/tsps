"""osrskit/gamefiles.py: an archive's copy of the game, whose groups end in two bytes of version, becomes one the client takes. And the light copy that others pull."""
import bz2, gzip, json, sys, tempfile, unittest
from pathlib import Path
KIT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(KIT))
from osrskit import freeze, gamefiles as G


def store(d, groups):
    """A small main_file_cache: {(archive, group): bytes}."""
    out, n, idx = bytearray(520), 1, {}
    for (a, g), b in groups.items():
        h = 10 if g > 0xffff else 8; e = idx.setdefault(a, {}); e[g] = len(b).to_bytes(3, 'big') + n.to_bytes(3, 'big'); k = [b[i:i + 520 - h] for i in range(0, len(b), 520 - h)]
        for part, s in enumerate(k): out += (g.to_bytes(h - 6, 'big') + part.to_bytes(2, 'big') + (n + 1 if part + 1 < len(k) else 0).to_bytes(3, 'big') + bytes([a]) + s).ljust(520, b'\0'); n += 1
    d.mkdir(parents=True, exist_ok=True); (d / 'main_file_cache.dat2').write_bytes(out)
    for a, e in idx.items(): (d / f'main_file_cache.idx{a}').write_bytes(b''.join(e.get(g, bytes(6)) for g in range(max(e) + 1)))


def box(kind, b):
    c = {0: b, 1: bz2.compress(b)[4:], 2: gzip.compress(b, mtime=0)}[kind]; return bytes([kind]) + len(c).to_bytes(4, 'big') + (len(b).to_bytes(4, 'big') if kind else b'') + c


class Files(unittest.TestCase):
    def test_the_whole_version_stands_behind_every_group(self):
        ids, ver = [0, 3, 70000], [5, 90000, 0x12345678]; big = bytes(range(256)) * 9; kinds = [0, 1, 2]
        index = b'\7' + (1).to_bytes(4, 'big') + b'\1' + b''.join(n.to_bytes(2, 'big') for n in (3, 0, 3)) + (69997 | 1 << 31).to_bytes(4, 'big') + bytes(12) + bytes(12) + b''.join(v.to_bytes(4, 'big') for v in ver) + bytes(6)
        with tempfile.TemporaryDirectory() as t:
            t = Path(t); store(t / 'a', {(255, 2): box(2, index), **{(2, g): box(k, big) + (v & 0xffff).to_bytes(2, 'big') for g, v, k in zip(ids, ver, kinds)}}); self.assertEqual(G.versions(G.Store(t / 'a').group(255, 2)), dict(zip(ids, ver)))
            self.assertEqual(G.convert(t / 'a', t / 'b'), 3); S = G.Store(t / 'b')
            for g, v, k in zip(ids, ver, kinds): b = S.group(2, g); self.assertEqual(b, box(k, big) + v.to_bytes(4, 'big')); self.assertEqual(G.unpack(b), big)
            self.assertEqual(S.group(255, 2), G.Store(t / 'a').group(255, 2)); self.assertEqual(S.group(2, 1), b''); self.assertEqual(G.convert(t / 'b', t / 'c'), 0)

    def test_the_game_never_goes_into_the_repository(self):
        with self.assertRaises(SystemExit) as e: G.main(KIT / 'cache', 'x.zip')
        self.assertIn('never go in it', str(e.exception))

    def test_getting_the_game_clears_nobodys_scratch(self):
        """The default scratch folder is one for every copy on a machine: a stranger's first command once took 1.1 GB of somebody else's drawings out of it."""
        from unittest import mock
        with tempfile.TemporaryDirectory() as t:
            t = Path(t); (t / 'a').mkdir(); (t / 'a/main_file_cache.dat2').write_bytes(b'x'); (t / 's/cells').mkdir(parents=True); (t / 's/cells/one').write_text('x'); from osrskit import config
            def convert(src, dest): dest.mkdir(); (dest / 'main_file_cache.dat2').write_bytes(b'x'); return 1
            with mock.patch.object(config, 'HERE', t / 'kit/osrskit'), mock.patch.dict('os.environ', OSRSKIT_SCRATCH=str(t / 's')), mock.patch.object(G, 'convert', convert): (t / 'kit/osrskit').mkdir(parents=True); G.main(t / 'game', str(t / 'a')); d = json.loads((t / 'kit/osrskit/config.local.json').read_text())
            self.assertEqual((t / 's/cells/one').read_text(), 'x'); self.assertEqual(Path(d['cache239'][0]), (t / 'game').resolve())

    def test_a_copy_that_carries_the_game(self):
        """freeze --game: the files go along in pieces and come out as they were; nothing is fetched."""
        from unittest import mock
        from osrskit import config
        with tempfile.TemporaryDirectory() as t:
            t = Path(t); index = bytes([6]) + (1).to_bytes(4, 'big') + bytes(1) + b''.join(n.to_bytes(2, 'big') for n in (1, 0)) + bytes(4) + (9).to_bytes(4, 'big') + bytes(4); store(t / 'a', {(255, 2): box(2, index), (2, 0): box(0, bytes(range(256)) * 9) + bytes(2)})
            with mock.patch.object(config, 'HERE', t / 'copy/kit/osrskit'), mock.patch.object(G, 'PART', 500), mock.patch.object(G, 'fetch', side_effect=AssertionError):
                (t / 'copy/kit/osrskit').mkdir(parents=True); G.carry(t / 'a', t / 'copy/game'); self.assertGreater(len(G.carried(t / 'copy')), 1); G.main(t / 'out')
            G.convert(t / 'a', t / 'b')
            for p in (t / 'b').iterdir(): self.assertEqual(p.read_bytes(), (t / 'out' / p.name).read_bytes())

    def test_the_light_copy(self):
        root = freeze.ROOT
        if not (root / 'trials').exists(): self.skipTest('no trials here')
        L, F = set(freeze.light()), set(freeze.files()); self.assertTrue(L <= F); n = lambda S: sum(p.stat().st_size for p in S)
        self.assertEqual([q for q in freeze.named(root) if q.is_file() and q not in L], []); self.assertLess(n(L), 450e6); self.assertTrue(all(p in L for p in F if p.relative_to(root).parts[0] != 'trials')); self.assertTrue(any('2026-12-24-gravel/boss/clips' in p.as_posix() for p in L))


if __name__ == '__main__': unittest.main()
