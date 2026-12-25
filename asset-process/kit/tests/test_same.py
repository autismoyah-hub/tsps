"""One truth: what two fights differ in (osrskit/same.py), a warning held longer in the source as the server holds it, a mark that points four ways."""
import contextlib, copy, io, json, sys, tempfile, unittest
from pathlib import Path
KIT = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(KIT), str(KIT / 'tests')]
from osrskit import encounter as N, same as S
from osrskit.rig import Rig, longer
from test_rehearse import whole


class OneTruth(unittest.TestCase):
    def differ(self, f, g):
        with tempfile.TemporaryDirectory() as d:
            for n, q in (('a', f), ('b', g)): (Path(d) / f'{n}.json').write_text(json.dumps(q), encoding='utf8')
            return S.same(S.read(Path(d) / 'a.json'), S.read(Path(d) / 'b.json'))

    def test_another_server_is_no_difference(self):
        """`adopt` gives other numbers and lays the room elsewhere: the same fight. A "stretch" and the clip made as long are the same warning."""
        f = whole(); g = copy.deepcopy(f); g['ids'] = {}; P = g['place']; go = lambda q: [q[0] + 640, q[1] - 64]
        for k in ('spawn', 'arrive', 'leave'): P[k] = go(P[k])
        P['stands'] = [go(q) for q in P['stands']]; P['floor']['middle'] = go(P['floor']['middle']); g['asleep'].update(npc=9000, face=go(g['asleep']['face']))
        g['when'] = {k: [[*r[:3], *(r[3:5] if r[7] else go(r[3:5])), *r[5:]] for r in L] for k, L in g['when'].items()}
        for c in g['boss']['clips'].values(): c['seq'] += 7000
        for q in [*g['boss']['forms'], *g['graphics'].values()]: q.update({k: v + 900 for k, v in q.items() if k in ('npc', 'id')})
        self.assertEqual(self.differ(f, g), []); g['boss']['clips']['run_warn']['cycles'] = 210; self.assertEqual(self.differ(f, g), [('clips', 'run_warn: 180 cycles in A, 210 in B')]); f['stretch'] = dict(run_warn=210); self.assertEqual(self.differ(f, g), [])

    def test_what_differs_is_said_in_words(self):
        f = whole(); g = copy.deepcopy(f); a = g['attacks']['run']; a.update(ticks=9, before=3)
        for r in a['timeline'][3:]: r['tick'] = 7
        g['place']['stands'].pop(); g['attacks']['wide']['timeline'][-1]['where'] = dict(beyond=3.9); g['half']['tell'] = 'He bristles.'; del g['attacks']['hit']['tell']
        L = self.differ(f, g); self.assertIn(('attack run', 'run, the blow at tick 7, not 6'), L); self.assertIn(('attack run', 'brings them so many tiles before him first: nothing in A, 3 in B'), L); self.assertIn(('place', '49 places he may stand on in A, 48 in B: 1 gone, 0 new'), L)
        self.assertIn(('attack wide', 'the blow strikes farther than 3.6 tiles from his middle in A, farther than 3.9 tiles from his middle in B'), L); self.assertIn(('half.tell', 'nothing in A, "He bristles." in B'), L); self.assertIn(('attack hit', 'the line one reads: "Pray!" in A, nothing in B'), L); self.assertEqual(len(L), 7)
        w = dict(name='x', begins='a', reward=dict(after=20), stages=dict(a=dict(lasts=2))); v = copy.deepcopy(w); v['reward']['after'] = 3; v['stages']['b'] = dict(lasts=4); self.assertEqual([q for _, q in S.works(w, v)], ['reward.after: 20 in A, 3 in B', 'only B: stages.b'])

    def test_when_the_room_changes(self):
        """Walls that fell in six changes and walls that fall in one are not the same fight."""
        f = whole(); g = copy.deepcopy(f); g['when']['wake'][1][0] = 90; self.assertEqual(self.differ(f, g), [('when', 'wake: 1 of 3 things change at another cycle ([0, 30] in A, [0, 30, 90] in B)')]); g['when']['wake'][2][3] += 1; self.assertEqual(self.differ(f, g), [('when', 'wake: 1 of 3 things change at another place')])

    def test_a_yard_in_a_server(self):
        w = dict(name='x', thing=dict(at=[4, 3], looks=dict(whole=63400, bare=63402)), place=dict(arrive=[4, -3]), person=dict(at=[3, 3], face=[3, 0]), reward=dict(after=20)); v = copy.deepcopy(w); v.update(ids={}, key='x', squares=[1]); v['thing'].update(at=[104, 53], looks=dict(whole=64850, bare=64852)); v['place']['arrive'] = [104, 47]; v['person'].update(at=[103, 53], face=[103, 50])
        self.assertEqual(S.works(w, v), []); v['person']['at'] = [102, 53]; v['reward']['after'] = 3; self.assertEqual(sorted(p for p, _ in S.works(w, v)), ['person', 'reward'])

    def test_a_warning_is_held_longer(self):
        """The keys stay, in their order; what comes after the cut is as quick as it was; the poses go with their keys."""
        self.assertEqual((sum(longer([3] * 20, 90)), set(longer([3] * 20, 90))), (90, {4, 5})); self.assertEqual(sum(longer([4, 4, 5], 31)), 31); L = longer([3] * 28, dict(before=36, to=120)); self.assertEqual((L[:12], L[12:]), ([10] * 12, [3] * 16))
        r = Rig('x'); r.joint('a', None, (0, 0, 0)); r.sampled('swipe', lambda t: {'a': (t, 0, 0)}, 84, 3, loop=False); r.longer('swipe', 120, before=36); c = r.clips['swipe']; self.assertEqual((c['length'], sum(c['holds'])), (168, 168))
        begins = [sum(c['holds'][:i]) for i in range(len(c['holds']))]; self.assertEqual(sorted(c['keys']), begins); self.assertEqual([c['keys'][t]['a'][0] for t in begins], list(range(0, 84, 3)))

    def test_a_child_of_what_swells(self):
        """A parent's scale takes the child along; `spare` keeps it as it is drawn, where the swollen body carries it."""
        import numpy as np
        from osrskit.codec import skelc
        from osrskit.sculpt import Skin
        s = Skin(); r = Rig('b'); r.joint('belly', None, (0, 0, 0)); r.joint('arm', 'belly', (100, 0, 0)); s.part('body', 'belly'); s.tri(s.v(-50, 0, 0), s.v(50, 0, 0), s.v(0, 50, 0), 9); s.part('arm', 'arm'); s.tri(s.v(100, 0, 0), s.v(140, 0, 0), s.v(100, 40, 0), 9); r.pins(s); m = s.finish(r.numbers())
        big = {'belly.scale': (2, 2, 2)}; r.clip('a', 10, {0: dict(big)}, ease='hold'); r.clip('b', 10, {0: r.spare(dict(big), 'belly', 'arm')}, ease='hold')
        with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
            from osrskit.asset import read_clip
            r.write(t); wide = lambda n: (lambda V: float(np.ptp(V[m.L == r.numbers()['arm']][:, 0])))(m.posed(*read_clip(Path(t) / n)['frames'][0])); self.assertEqual((round(wide('a')), round(wide('b'))), (80, 40))

    def test_the_lairs_own_moments(self):
        """fight.json without "when" takes the lair's; one moment it names itself goes before."""
        with tempfile.TemporaryDirectory() as t:
            t = Path(t); (t / 'lair').mkdir(); (t / 'lair/room.json').write_text(json.dumps(dict(when=dict(wake=[[0, 1, 2, 3, 4, 10, 0, 0]], death=[[0, 1, 2, 3, 4, 10, 0, 1]])))); f = whole(); f['when'] = dict(death=[]); (t / 'fight.json').write_text(json.dumps(f)); self.assertEqual(N.load(t)['when'], dict(wake=[[0, 1, 2, 3, 4, 10, 0, False]], death=[]))

    def test_a_paved_yard(self):
        """One plain paint; the edge cut along the tile; worn earth on the stone, tufts on every other tile of grass; the same seed the same yard."""
        from osrskit import ground as G
        P = lambda x, y: (x - 13) ** 2 + (y - 13) ** 2 < 70; tile, rows = G.yard(P); T = {(x, y): tile(x, y) for x in range(-14, 41) for y in range(-14, 41)}; stone = [q for q in T if P(*q)]
        self.assertEqual({T[q]['over'] for q in stone}, {9}); self.assertEqual({t['over'] for t in T.values() if 'over' in t}, {9}); self.assertTrue(any(t.get('shape') for t in T.values())); grass = [q for q in T if 'over' not in T[q]]; tufts = {tuple(r['at']) for r in rows if r['use'] in G.GRASS['green'][1]}
        self.assertAlmostEqual(len(tufts & set(grass)) / len(grass), .5, delta=.06); self.assertFalse(tufts & set(stone)); self.assertEqual(rows, G.yard(P)[1]); self.assertEqual(G.yard(P, keep=lambda x, y: False)[1], [])

    def test_a_mark_that_points_his_way(self):
        from osrskit import export as E
        from osrskit.codec.fxlib import decode_spot
        src = KIT.parent / 'examples/effect-coronation'; n = next(iter(json.loads((src / 'asset.json').read_text(encoding='utf8'))['parts']))
        with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
            E.main(str(src), str(Path(t) / 'x/ring'), dict(spot=70, seq=50300, model=1005200), turned=[n]); m = json.loads((Path(t) / 'x/ring/made_from.json').read_text(encoding='utf8')); ids = m['turned'][n]; self.assertEqual((len(set(ids)), ids[0]), (4, m['graphics'][n]))
            A = {a['id']: a for a in json.loads((Path(t) / 'x/ring/tsps/merge/custom-definitions.json').read_text(encoding='utf8'))['assets'] if a['kind'] == 'graphic'}; self.assertEqual([decode_spot((Path(t) / 'x/ring/tsps/server/data/assets' / A[i]['file'] / 'spotanim.dat').read_bytes())['rotation'] for i in ids], [0, 90, 180, 270])


if __name__ == '__main__': unittest.main()
