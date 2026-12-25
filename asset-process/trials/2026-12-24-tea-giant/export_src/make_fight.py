"""Writes export/fight.json (form: the top of kit/osrskit/encounter.py). After the exports: python export_src/make_fight.py"""
import collections, json, math, os, pathlib, sys
top = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, os.environ.get('KIT') or str(top.parents[1] / 'kit'))
from osrskit import encounter as E
E.begin(top / 'export'); f = json.loads((top / 'export/fight.json').read_text(encoding='utf8')); room = json.loads((top / 'export/lair/room.json').read_text(encoding='utf8')); N = 3
number = lambda what: room['own']['pieces/' + what]; pot, jug = number('pot'), number('jug')
floor = [[x, y] for x in range(4, 23) for y in range(4, 19)]; taken = E.shut(top / 'export', dict(place=dict(floor=floor), when=room['when'], asleep={})); F = {tuple(t) for t in floor} - {tuple(t) for t in taken} - {(x, y) for x in (4, 5, 6) for y in (12, 13, 14)} - {(x, y) for x in (20, 21) for y in (17, 18)}
seen, edge = {(12, 6)}, [(12, 6)]
while edge:
    x, y = edge.pop(); new = {(x + a, y + b) for a in (-1, 0, 1) for b in (-1, 0, 1) if (x + a, y + b) in F and (x + a, y) in F and (x, y + b) in F} - seen; seen |= new; edge += new
F = seen; floor = sorted(map(list, F))
# THE DRINK: what lies before him is drenched. From every place he may stand, turned any of four ways: how far has anybody to go?
SPREAD = [[-11, -9.5], [11, -9.5], [3, -1.5], [-3, -1.5]]; wet = lambda x, y: -9.5 < y < -1.5 and abs(x) < -y + 1.5
TURN = {'S': lambda x, y: (x, y), 'W': lambda x, y: (-y, x), 'N': lambda x, y: (-x, -y), 'E': lambda x, y: (y, -x)}
def worst(s):
    body = {(s[0] + a, s[1] + b) for a in range(N) for b in range(N)}; free = F - body; out = 0
    for d, w in TURN.items():
        bad = {q for q in free if wet(*w(q[0] - s[0] - 1, q[1] - s[1] - 1))}; dist = {q: 0 for q in free - bad}; Q = collections.deque(dist)
        while Q:
            q = Q.popleft()
            for a in (-1, 0, 1):
                for b in (-1, 0, 1):
                    r = (q[0] + a, q[1] + b)
                    if r in free and r not in dist and (q[0] + a, q[1]) in free and (q[0], q[1] + b) in free: dist[r] = dist[q] + 1; Q.append(r)
        out = max(out, max((dist.get(q, 99) for q in bad), default=0))
    return out
for y in range(19, 3, -1): print(y, ''.join('.' if (x, y) in F else '#' for x in range(3, 24)))
stands = [[x, y] for x in range(5, 20) for y in range(5, 17) if all((x + a, y + b) in F for a in range(-1, N + 1) for b in range(-1, N + 1))]; far = {tuple(s): worst(s) for s in stands}; print(len(floor), 'tiles of floor,', len(stands), 'places; out of the drink in at most', sorted(collections.Counter(far.values()).items()))
MOST = 9; stands = [s for s in stands if far[tuple(s)] <= MOST]; SPAWN = [11, 11]
seen, edge = {tuple(SPAWN)}, [tuple(SPAWN)]; S = {tuple(s) for s in stands}; assert tuple(SPAWN) in S, far.get(tuple(SPAWN))
while edge: x, y = edge.pop(); new = {(x + a, y + b) for a in (-1, 0, 1) for b in (-1, 0, 1)} & S - seen; seen |= new; edge += new
stands = sorted(map(list, seen)); print(len(stands), 'places kept')
A = lambda clip, t=0: dict(tick=t, do='anim', clip=clip); G = lambda g, at, t=0, **k: dict(tick=t, do='graphic', graphic=g, at=at, **k); SAY = lambda t, text: dict(tick=t, do='say', who='boss', text=text)
f.update(name='Tannin', where='The Long Steep', idea='Somebody on the Long Steep asked for a cup of tea a hundred years ago. He asked very nicely.', order=['fling', 'slap', 'drink', 'dregs'], rest=3, late={'from': .5, 'rest': 2}, respawn=60)
g = f['graphics']
b = f['boss']; b['forms'][1]['graphics'] = {k.replace('-milk', ''): k for k in g if '-milk' in k}          # what he throws after the milk has milk in it
b.update(hitpoints=520, level=268, walks=True); b.pop('beat', None)
f['place'] = dict(spawn=SPAWN, arrive=[13, 4], leave=[13, 3], stands=stands, floor=floor, sky='b9c4bd', lift=8, walks=True, turns=True)
# leaves in the bottom of a cup: a crooked cross, open between its arms. Any of its tiles is one step from a dry one
CROSS = [[0, 0], [1, 1], [-1, 1], [1, -1], [-1, -1], [2, 2], [-2, 2], [2, -2], [-2, -2], [0, 3], [3, 0], [0, -3], [-3, 0]]
f['fields'] = {'leaves': CROSS}
f['attacks'] = {
    'slap': dict(style='melee', max=20, pray='melee', answered=0, ticks=6, who='one', reach=2, tell='Tannin draws back a very long arm.', timeline=[A('slap_warn'), A('slap', 4), dict(tick=4, do='damage', where='target')]),
    'fling': dict(style='ranged', max=26, pray='missiles', answered=0, ticks=8, afar=True, who='turn', tell='He fills his mug from himself and swings it back over his shoulder.',
                  timeline=[A('fling_warn'), A('fling', 4), dict(tick=4, do='projectile', graphic='fling_projectile', up=430, to_up=100, ahead=200, delay=9, flight=21, slope=8), G('fling_impact', 'target', 5), dict(tick=5, do='damage', where='target')]),
    'dregs': dict(style='typeless', max=36, pray=None, ticks=10, afar=True, who='one', tell='He swills the dregs round. The leaves are settling! Stand where there are none.',
                  timeline=[dict(tick=0, do='mark', **{'as': 'T'}), A('dregs_warn'), G(['dregs_leaves', 'dregs_leaves2'], dict(field='leaves', of='T')), A('dregs', 6), G('dregs_scald', dict(field='leaves', of='T'), 6), dict(tick=6, do='damage', where=dict(field='leaves', of='T'))]),
    'drink': dict(style='typeless', max=60, pray=None, ticks=12, afar=True, who='one', tell='Tannin is having a drink of tea. Get round behind him before he has finished!',
                  timeline=[dict(tick=0, do='mark', **{'as': 'D', 'ahead': 0}), A('drink_warn'), G('drink_warning', 'D'), A('drink', 8), G('drink_impact', 'D', 8), dict(tick=8, do='damage', where=dict(outline=SPREAD, of='boss'))])}
f['asleep'] = dict(npc=50202, ticks=14, clear=2, face=[9, 12], peace=dict(ticks=12, say='Let him finish his tea.'),
                   act=dict(seq=896, ticks=3, on=pot, at=[8, 11], face=[6, 13], verb='Pour', opens='wake', wait=1, tell='"Tea, please," says the card. It has gone yellow with waiting.', then='You put your shoulder to the great pot. It is still hot!', sound=[2401, 20]),
                   timeline=[A('rise'), SAY(5, 'For me?'), SAY(12, 'Aaah. Nothing like it.')])
f['half'] = dict(clip='half', ticks=6, wears=1, tell='He goes the colour of milky tea.', timeline=[G('milk', 'boss', 0), SAY(3, 'Perfect.')],
                 hand=dict(on=jug, verb='Tip', at=[19, 17], face=[20, 18], seq=896, ticks=2, tell='"I say, is there any milk?" <col=0000ff>Tip the milk jug for him!</col>', again='He looks at the milk jug, and then at you. <col=0000ff>Tip the milk jug!</col>', scene='ask', opens='milk', arrow=165, early='Milk? He has not asked for any.', then='You put your shoulder to the jug. Rather a lot comes out.', sound=[2401, 10]))
f['death'] = dict(ticks=10, timeline=[SAY(1, 'No more for me, thank you.')], tell='Tannin turns his mug over. He has had enough.')
f['sounds'] = {}; f['when'] = room['when']
(top / 'export/fight.json').write_text(json.dumps(f, indent=1), encoding='utf8'); print('forms', b['forms'], '| graphics', {k: v if 'turned' not in v else v['turned'] for k, v in g.items()}); print('written; pot', pot, 'jug', jug)
