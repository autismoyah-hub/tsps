"""Writes export/fight.json (form: the top of kit/osrskit/encounter.py). Run after the exports: python export_src/make_fight.py"""
import json, math, pathlib, sys
top = pathlib.Path(__file__).resolve().parent.parent; sys.path.append(str(top.parents[1] / 'kit'))          # the unified tree's kit, unless PYTHONPATH names another
from osrskit import encounter as E, lair as LA
E.begin(top / 'export') if not (top / 'export/fight.json').exists() else None
f = json.loads((top / 'export/fight.json').read_text(encoding='utf8')); room = json.loads((top / 'export/lair/room.json').read_text(encoding='utf8'))
MID, R, N = (13, 12), 9.3, 4
number = lambda what: room['own']['pieces/' + what]
trough, wheel = number('trough'), number('wheel')
inside_wall = lambda x, y: 4 <= x <= 22 and 4 <= y <= 19
floor = [[x, y] for x in range(3, 24) for y in range(3, 20) if inside_wall(x, y) and math.hypot(x + .5 - MID[0] - .5, y + .5 - MID[1] - .5) <= R]
taken = E.shut(top / 'export', dict(place=dict(floor=floor), when=room['when'], asleep={})); floor = [t for t in floor if tuple(t) not in taken]
F = {tuple(t) for t in floor}; seen, edge = {(13, 6)}, [(13, 6)]          # only what one can walk to
while edge:
    x, y = edge.pop(); new = [(x + a, y + b) for a in (-1, 0, 1) for b in (-1, 0, 1) if (x + a, y + b) in F and (x + a, y + b) not in seen and ((x + a, y) in F and (x, y + b) in F)]; seen.update(new); edge += new
floor = sorted(map(list, seen)); F = seen
stands = [[x, y] for x in range(5, 19) for y in range(5, 13) if all((x + a, y + b) in F for a in range(N) for b in range(N))]
# PROVE is answered by coming in: he may stand only where the farthest tile of the floor is not too far off
SAFE = 4.05; far = LA.inside([tuple(s) for s in stands], F, N, SAFE); print('steps in to him, at most:', sorted(far.values())); MOST = 8
stands = [s for s in stands if far[tuple(s)] <= MOST]
A = lambda clip, t=0: dict(tick=t, do='anim', clip=clip); G = lambda g, at, t=0, **k: dict(tick=t, do='graphic', graphic=g, at=at, **k)
f.update(name='Old Leaven', where='The Old Bakehouse', idea='A sourdough nobody ever baked. Feed it, if you must. Then somebody will have to bake it.',
         order=['lob', 'knead', 'attack', 'prove', 'lob', 'steam', 'knead', 'attack'], rest=3, late={'from': .5, 'rest': 2}, respawn=60)
f['boss'].update(hitpoints=500, level=230, walks=True); f['boss'].pop('beat', None)
f['place'] = dict(spawn=[11, 11], arrive=[13, 5], leave=[13, 3], stands=stands, floor=floor, sky='8a93a0', lift=8, walks=True, turns=True)
f['attacks'] = {
    'attack': dict(style='melee', max=18, pray='melee', answered=0, ticks=6, who='one', reach=1, tell='Old Leaven draws back a floury fist.', timeline=[A('swat_warn'), A('swat', 3), dict(tick=4, do='damage', where='target')]),
    'lob': dict(style='ranged', max=24, pray='missiles', answered=0, ticks=8, afar=True, who='turn', tell='He pinches off a lump of himself.',
                timeline=[A('lob_warn'), A('lob', 4), dict(tick=4, do='projectile', graphic='lob_projectile', up=470, to_up=100, ahead=160, delay=9, flight=21, slope=8), G('lob_impact', 'target', 5), dict(tick=5, do='damage', where='target')]),
    'knead': dict(style='typeless', max=34, pray=None, ticks=10, afar=True, who='one', tell='He kneads the air. Flour settles round your feet!',
                  timeline=[dict(tick=0, do='mark', **{'as': 'T'}), A('knead_warn'), G('knead_warning', 'T'), A('knead', 6), G('knead_impact', 'T', 6, delay=6), dict(tick=6, do='damage', where=dict(square='T', tiles=1))]),
    'prove': dict(style='typeless', max=50, pray=None, ticks=12, afar=True, who='one', tell='Old Leaven is rising, and the yard with him. Get in under him!',
                  timeline=[A('prove_warn'), G('prove_warning', 'boss'), A('prove', 8), G('prove_impact', {'boss': [2, 2]}, 8, delay=4), dict(tick=8, do='damage', where=dict(beyond=SAFE))]),
    'steam': dict(style='typeless', max=50, pray=None, ticks=11, afar=True, who='one', below=.5, tell='He is piping hot, and the crust is rattling. Get away from him!',
                  timeline=[A('steam_warn'), G('steam_warning', 'boss'), A('steam', 7), G('steam_impact', {'boss': [2, 2]}, 7, delay=4), dict(tick=7, do='damage', where=dict(within=4.4))])}
f['asleep'] = dict(npc=50202, ticks=7, clear=2, face=[13, 5], flock=[[1173, 7, 14], [1174, 8, 13], [1173, 9, 15]],          # hens at the spilt flour, gone when he gets up
                   act=dict(seq=896, ticks=4, on=trough, at=[13, 16], face=[13, 18], verb='Feed', needs=dict(item=1933, say='The dough looks hungry. You have no flour.'), tell='You tip your flour in under the towel...', then='The dough heaves. Old Leaven climbs out!', sound=[2577, 10]),
                   timeline=[dict(tick=0, do='scene', scene='wake'), A('rise')])
f['half'] = dict(clip='half', ticks=6, wears=2, tell='The oven takes him. Old Leaven is baking!', timeline=[G('gush', 'boss', 1)],
                 hand=dict(on=wheel, verb='Open', at=[17, 19], face=[17, 20], seq=4506, ticks=2, scene='closed', opens='bake', arrow=115, tell='The dough closes behind your blow. <col=0000ff>Turn the wheel, open the oven!</col>', again='He cannot be killed as dough, only baked. <col=0000ff>Turn the wheel beside the oven!</col>',
                           early='The oven is hot. There is nothing to put in it yet.', then='You throw the wheel over. The doors fly open...', sound=[1053, 10]))
f['death'] = dict(ticks=9, timeline=[dict(tick=0, do='scene', scene='rest'), G('slices', {'boss': [2, 2]}, 0)], tell='Old Leaven goes to slices.')
f['sounds'] = {'lob_warn': [[24, 2577, 12, 5]], 'knead_warning': [[30, 1045, 10, 3]], 'prove_warn': [[30, 1045, 14, 6]], 'gush': [[1, 1053, 14, 6]]}
f['when'] = room['when']
(top / 'export/fight.json').write_text(json.dumps(f, indent=1), encoding='utf8'); print(len(floor), 'floor tiles,', len(stands), 'stands of', len(far), '; written; trough', trough, 'wheel', wheel)
