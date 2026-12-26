"""osrskit/rehearse.py: a fight that is whole has nothing to say; each fault that a live client has shown once is put into it and must be seen, and by its own name."""
import copy, json, shutil, sys, tempfile, unittest
from pathlib import Path
KIT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(KIT))
from osrskit import encounter as N, rehearse as R
t = lambda n, do, **k: dict(tick=n, do=do, **k)
PLUGIN = (KIT / 'extra/Encounter.plugin.js').read_text(encoding='utf8')


def whole():
    """A boss of three by three on a field of grass, whose hill gives way when he gets up: a blow one prays against, a lane, and "come in close"."""
    clip = {n: dict(seq=i, cycles=c) for i, (n, c) in enumerate(dict(idle=60, walk=40, hit_warn=120, hit=40, run_warn=180, run=50, wide_warn=180, wide=40, half=60, death=90, wake=90).items(), 1)}
    return dict(key='bell', name='The Bell', boss=dict(size=3, level=100, hitpoints=300, forms=[{'from': 1, 'npc': 300}, {'from': .5, 'npc': 301}], clips=clip, death='death'), order=['hit', 'run', 'hit', 'wide'], rest=2, late={'from': .5, 'rest': 1}, respawn=30, half=dict(clip='half', ticks=2, timeline=[]),
                death=dict(ticks=5, timeline=[]), graphics=dict(lane=dict(id=70), edge=dict(id=71)), asleep=dict(npc=302, ticks=3, clear=2, face=[21, 5], timeline=[t(0, 'anim', clip='wake'), t(0, 'scene', scene='wake')]),
                place=dict(spawn=[20, 20], arrive=[21, 12], leave=[21, 10], stands=[[x, y] for x in range(17, 24) for y in range(17, 24)], floor=dict(middle=[21, 21], radius=9.5), walks=True, turns=True),
                when=dict(wake=[[0, 700, 701, 20, 20, 10, 0, False], [30, 4735, 60001, 17, 15, 22, 3, False], [30, 4735, 60001, 18, 15, 22, 3, False]]),
                attacks=dict(hit=dict(style='melee', max=20, pray='melee', answered=0, who='one', reach=2, tell='Pray!', ticks=6, timeline=[t(0, 'anim', clip='hit_warn'), t(4, 'anim', clip='hit'), t(4, 'damage', where=dict(beside=2))]),
                             run=dict(style='typeless', max=20, pray=None, who='one', afar=True, tell='Out of the lane!', ticks=8, timeline=[t(0, 'mark', **{'as': 'L'}, ahead=0), t(0, 'anim', clip='run_warn'), t(0, 'graphic', graphic='lane', at='L'), t(6, 'anim', clip='run'), t(6, 'damage', where=dict(outline=[[-1.5, -8], [1.5, -8], [1.5, -.5], [-1.5, -.5]], of='boss'))]),
                             wide=dict(style='typeless', max=20, pray=None, who='each', afar=True, tell='In close!', ticks=8, timeline=[t(0, 'anim', clip='wide_warn'), t(0, 'graphic', graphic='edge', at={'boss': [1, 1]}), t(6, 'anim', clip='wide'), t(6, 'damage', where=dict(beyond=3.6))])))


def world(f): return dict(d=f, closed=[[30, 30]], things=[[700, 20, 20, 10, 0], [4735, 17, 15, 22, 1], [4735, 18, 15, 22, 2]], solid={'700': [3, 3]}, spots={'70': 200, '71': 200}, high=0, hold=120)


@unittest.skipUnless(shutil.which('node'), 'no node')
class Rehearsal(unittest.TestCase):
    def rows(self, change=None, plugin=None, w=None):
        f = whole(); change and change(f); self.assertEqual(N.lacks(f), []); q = world(f); w and w(q)
        if plugin is None: return R.played(q)
        text = PLUGIN
        for a, b in plugin: self.assertEqual(text.count(a), 1, a); text = text.replace(a, b)
        with tempfile.TemporaryDirectory() as d: (Path(d) / 'p.js').write_text(text, encoding='utf8'); return R.played(q, Path(d) / 'p.js')

    def sees(self, kind, change=None, plugin=None, w=None, attack=None):
        L = self.rows(change, plugin, w); hit = [r for r in L if r['kind'] == kind and attack in (None, r['attack'])]; self.assertTrue(hit, f'{kind} not among {[(r["kind"], r["attack"], r["say"][:60]) for r in L]}'); return hit[0]

    def far(self, f, tick=9): [q.update(tick=tick) for q in f['attacks']['wide']['timeline'][2:]]; f['attacks']['wide']['ticks'] = tick + 2; f['boss']['clips']['wide_warn'].update(cycles=30 * tick)          # "in close!" said early enough for the farthest tile

    def test_who_was_led_under_him_strikes_on(self):
        """Found on Desktop-E, 25 December: the answer led under him, the plugin rightly broke off the visitor's own blows, and in the whole fights nobody ever struck again: the attacks of his second half "never came"."""
        def under(f): self.far(f); f['attacks']['wide']['timeline'][-1]['where'] = dict(beyond=1.6); f['attacks']['late'] = {**copy.deepcopy(f['attacks']['hit']), 'below': .5}; f['order'] = ['wide', 'late', 'run', 'hit']
        self.assertNotIn('never_came', {r['kind'] for r in self.rows(under)})

    def test_two_things_with_one_number_are_named(self):
        """Desktop-E: a drop's special and an effect both took --seq 50200, and only `adopt`, after the films, said so. A second form may repeat the numbers of the first."""
        with tempfile.TemporaryDirectory() as t:
            t = Path(t); f = whole(); (t / 'fight.json').write_text(json.dumps(f))
            def put(name, kind, i, h, npc=None):
                (t / name / 'tsps/merge').mkdir(parents=True); (t / name / 'tsps/merge/custom-definitions.json').write_text(json.dumps(dict(assets=[dict(kind=kind, id=i, hash=h, name=name)]))); d = t / name / 'tsps/server/plugins/world/data/unified'; d.mkdir(parents=True); (d / 'x.json').write_text(json.dumps(dict(definitions=[dict(kind='npc', id=npc)] if npc else [])))
            put('boss', 'animation', 50200, 'a', 300); put('low', 'animation', 50200, 'b', 301); self.assertEqual(N.clash(t, f), []); put('drop', 'animation', 50200, 'c'); L = N.clash(t, f); self.assertEqual(len(L), 1); self.assertIn('--seq', L[0]); self.assertIn('drop', L[0])

    def test_an_outline_that_strikes_nobody_is_named(self):
        """Desktop-E: corners written clockwise struck nobody, and `check` had nothing to say; nor of a bar that counts a round which "chance" does not have."""
        said = lambda f: ' '.join(f'{p}: {w}' for p, w in N.lacks(f)); f = whole(); O = f['attacks']['run']['timeline'][-1]['where']; self.assertEqual(said(f), ''); O['outline'] = O['outline'][::-1]; self.assertIn('clockwise', said(f)); O['outline'] = [[0, 0], [4, 0], [1, 1], [0, 4]]; self.assertIn('dent', said(f))
        f = whole(); f['bar'] = dict(group=1, count=['a', 'b']); self.assertEqual(said(f), ''); f['chance'] = True; self.assertIn('no round', said(f))

    def test_the_bar_of_a_round_with_an_attack_twice(self):
        """The film's bar went by the first place of a name in the order: 6, 5, 4, 3, 5, 3, 4 slates."""
        from osrskit import fightfilm as F, ui
        g = json.loads((KIT.parent / 'examples/ui-lampwatch/interface.json').read_text(encoding='utf8'))['group']; f = whole(); f['order'] = ['hit', 'run', 'hit', 'wide']; f['bar'] = dict(group=g, count=['a', 'b', 'c'])
        with tempfile.TemporaryDirectory() as t:
            shutil.copytree(KIT.parent / 'examples/ui-lampwatch', Path(t) / 'bar'); (Path(t) / 'x').mkdir(); B = F.OwnBar(Path(t) / 'x', f, dict(rows=[dict(do='attack', name=n, c=300 * i) for i, n in enumerate(['hit', 'run', 'hit', 'wide', 'hit'])]))
        self.assertEqual([n for _, n in B.at], ['a', 'b', 'c', 'c', 'c', 'a', 'b'])

    def test_a_whole_fight_has_nothing_to_say(self):
        L = self.rows(self.far, w=lambda q: q['spots'].update({'71': 290})); self.assertEqual([r for r in L if R.KIND[r['kind']][0] > 0], []); self.assertIn(('asks_nothing', 'wide'), {(r['kind'], r['attack']) for r in L}); self.assertIn('nothing found', R.table('x', []))

    def test_wrong_must_hurt(self):
        def behind(f): f['attacks']['run']['timeline'][-1]['where']['outline'] = [[-1.5, .5], [1.5, .5], [1.5, 8], [-1.5, 8]]
        def narrow(f): f['attacks']['run']['timeline'][-1]['where']['outline'] = [[-.5, -8], [.5, -8], [.5, -.5], [-.5, -.5]]
        self.sees('hits_nobody', behind, attack='run'); self.assertIn('corner', self.sees('goes_by', narrow, attack='run')['say'])

    def test_right_must_not(self):
        def soon(n): return lambda f: [r.update(tick=n) for r in f['attacks']['hit']['timeline'][1:]] + [f['boss']['clips']['hit_warn'].update(cycles=30 * n)]
        self.sees('no_answer', soon(1), attack='hit'); self.sees('too_quick', soon(3), attack='hit')
        def lane(n): return lambda f: [r.update(tick=n) for r in f['attacks']['run']['timeline'][3:]] + [f['boss']['clips']['run_warn'].update(cycles=30 * n)]
        self.sees('walkers', lane(4), attack='run'); self.sees('slip', lane(5), attack='run')
        def dumb(f): soon(1)(f); f['attacks']['hit']['tell'] = ''
        self.sees('plain', dumb, attack='hit')
        self.sees('led', plugin=[('if (tick <= (f.inside ?? -1)) p.getCombat().reset(); else comeOut(f, p);', 'comeOut(f, p);')], change=lambda f: f['attacks']['wide']['timeline'][-1].update(where=dict(beyond=1.2)), attack='wide')

    def test_who_woke_him_is_in_the_fight(self):
        """Live: the visitor walked over the tile of the old man whose story had woken the fish, had not struck yet, and the fish was gone."""
        self.sees('lost', plugin=[('f.mate = p; f.struck.set(p, tick);', 'f.mate = p;')])

    def test_pieces_that_a_client_never_shows(self):
        """Live: walls that fell in six changes a tick apart were never seen to fall."""
        with tempfile.TemporaryDirectory() as d:
            q = Path(d) / 'lair/tsps/server/plugins/world/data/unified'; q.mkdir(parents=True); (q / 'x.json').write_text(json.dumps(dict(definitions=[dict(kind='loc', id=i, fields=dict(seqId=9)) for i in range(5)])), encoding='utf8')
            f = lambda n: dict(when=dict(half=[[0, 99, i, i, 0, 10, 0, False] for i in range(5)] + [[n, 99, 7, 0, 1, 10, 0, False]])); self.assertEqual(N.hurried(d, f(30)), [('half', 0, 5)]); self.assertEqual(N.hurried(d, f(330)), [])

    def test_a_corner_is_a_way_too(self):
        """The lane of one who stands still, seen from a far corner: he falls beside them, unless he may lie along the corners ("eighths")."""
        def still(f, eighths): f['place'].update(stands=[[20, 20]], walks=False, turns=False); r = f['attacks']['run']; r.update(eighths=eighths); r['timeline'][2]['at'] = 'boss'; r['timeline'][-1]['where']['outline'] = [[-.8, -8], [.8, -8], [.8, -.5], [-.8, -.5]]
        self.assertIn('corner', self.sees('goes_by', lambda f: still(f, False), attack='run')['say']); self.assertEqual([r for r in self.rows(lambda f: still(f, True)) if r['kind'] in ('turned', 'broke', 'unfair', 'hits_nobody', 'goes_by')], [])

    def test_the_farthest_tile(self):
        """"Come in close": right from a far tile, and too late from the farthest one of a large floor (Old Leaven's Prove, 24 December)."""
        spots = lambda n: (lambda q: q['spots'].update({'71': n})); r = self.sees('far_side', attack='wide'); self.assertIn('running 1.3', r['say'])          # six ticks for nine steps: a far tile hid it
        def large(f): self.far(f); f['place']['floor']['radius'] = 14.5
        self.assertFalse([q for q in self.rows(self.far, w=spots(290)) if q['kind'] == 'far_side']); self.sees('far_side', large, w=spots(290), attack='wide'); self.sees('far_walk', self.far, w=spots(290), attack='wide')

    def test_his_own_steps(self):
        bound = [("npc.setFlag?.(\"movement:ignore-clipping\", true)", "0")]; rock = [[x, 19] for x in range(14, 30)]
        self.sees('shut_in', plugin=[*bound, ("core.MapObjects?.remove(new core.GameObject(was, loc(x, y), shape, turn, null));", "")])
        self.sees('refused_steps', plugin=bound, w=lambda q: q['closed'].extend(rock)); self.sees('cut_off', plugin=bound, w=lambda q: q['closed'].extend(rock)); self.sees('in_things', plugin=bound, w=lambda q: q['closed'].extend(rock)); self.sees('floor', w=lambda q: q['closed'].extend(rock))
        self.sees('stands_still', plugin=[*bound, ('(f.refused ?? 0) < 3', 'true')], w=lambda q: q['closed'].extend(rock)); self.sees('left_out', lambda f: (f['attacks']['run'].update(before=12)), attack='run')

    def test_the_line_and_the_clips(self):
        def twice(f): T = f['attacks']['run']['timeline']; T.insert(3, t(5, 'damage', where=dict(within=.1)))
        self.assertIn('misses you', self.sees('lie', twice, attack='run')['say'])
        self.sees('cut', lambda f: f['boss']['clips']['hit_warn'].update(cycles=150)); self.sees('gap', lambda f: f['boss']['clips']['run_warn'].update(cycles=120), attack='run'); self.sees('mark_gone', w=lambda q: q['spots'].update({'70': 120}), attack='run')
        self.sees('stands_up', lambda f: f['death'].update(ticks=9)); self.sees('no_death', plugin=[('after(1, () => { f.npc.performAnimation(new core.Animation(D));', 'after(1, () => {')])
        self.sees('flinch', lambda f: f['boss'].update(block='idle'), plugin=[('f.quiet = tick + n; flinch(f, false);', 'f.quiet = tick + n;')]); f = whole(); f['boss']['clips']['spare'] = dict(seq=99, cycles=9); self.assertEqual(N.idle_clips(f), ['spare'])
        self.sees('out_of_reach', lambda f: (f['attacks'].pop('run'), f['attacks'].pop('wide'), f.update(order=['hit']))); self.sees('never_came', lambda f: f['attacks']['run'].update(reach=0), attack='run')

    def test_where_he_looks(self):
        self.sees('turned', plugin=[('npc.setFlag?.("interaction:keep", true);', '')]); self.assertIn('change of form', self.sees('turned', plugin=[("wear(f); f.npc.setMobileInteraction(null); turnTo(f, tileOf(f.mate));", "wear(f); f.npc.setMobileInteraction(null);")], change=lambda f: f['order'].clear() or f['order'].extend(['hit']) or f['attacks'].pop('run') and f['attacks'].pop('wide') and None)['say'])

    def test_the_place_tile_by_tile(self):
        self.sees('place', plugin=[("const at = `${x},${y},${shape}`; const was", "const at = base; const was")]); self.sees('place_turned', plugin=[("?.getFace?.() ?? turn", "?.nothing ?? turn")])
        self.sees('other_thing', lambda f: f['when']['wake'][1].__setitem__(1, 4736)); self.sees('sleeps', lambda f: f['asleep'].update(clear=30))

    def test_the_edge_that_is_drawn(self):
        import numpy as np
        at = lambda inner: lambda *a: (np.full(72, inner), np.full(72, 9.)); f = whole(); f['attacks'].pop('run'); f['order'] = ['hit', 'wide']; self.assertEqual(R.drawn(f, None, at(3.32)), [])
        L = R.drawn(f, None, at(4.5)); self.assertEqual([r['kind'] for r in L], ['drawn']); self.assertIn('are struck and look safe', L[0]['say']); L = R.drawn(f, None, at(3.5)); self.assertIn('edge', {r['kind'] for r in L})

    def test_numbers_against_a_world(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d); put = lambda p, x: (p.parent.mkdir(parents=True, exist_ok=True), p.write_text(json.dumps(x), encoding='utf8')); asset = lambda k, i, n: dict(kind=k, id=i, name=n, file='x', hash='x')
            put(d / 'server/data/definitions/custom-definitions.json', dict(assets=[asset('animation', 60000, 'other_idle'), asset('animation', 60700, 'the_bell_idle')])); put(d / 'server/plugins/world/data/unified/shed.json', dict(definitions=[dict(kind='loc', id=i, fields={}) for i in range(64200, 65200)]))
            put(d / 'x/boss/tsps/merge/custom-definitions.json', dict(assets=[asset('animation', 1, 'the_bell_idle')])); put(d / 'x/lair/tsps/server/plugins/world/data/unified/hill.json', dict(definitions=[dict(kind='loc', id=63400 + i, fields={}) for i in range(1400)])); rows, room = R.numbers(whole(), d / 'x', d)
            say = ' | '.join(r['say'] for r in rows); self.assertIn('animation 60000 belongs to other_idle', say); self.assertIn('name the_bell_idle is there already', say); self.assertIn('loc 64200 to 65199 belong to shed.json', say); self.assertIn('from 65535 on', say); self.assertIn('none for 1400 locs', room); self.assertIn('--seq 60001', room)


if __name__ == '__main__': unittest.main()
