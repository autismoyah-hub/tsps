"""Writes export/fight.json (form: the top of kit/osrskit/encounter.py). Run after the exports: python export_src/make_fight.py"""
import json, math, pathlib, sys
top = pathlib.Path(__file__).resolve().parent.parent; sys.path.append(str(top.parents[1] / 'kit'))          # the unified tree's kit, unless PYTHONPATH names another
from osrskit import encounter as E
from osrskit.asset import game
E.begin(top / 'export') if not (top / 'export/fight.json').exists() else None
f = json.loads((top / 'export/fight.json').read_text(encoding='utf8')); room = json.loads((top / 'export/lair/room.json').read_text(encoding='utf8')); e = json.loads((top / 'lair/ensemble.json').read_text())
keys = room['own']['pieces/keys']; N = 3; ground = {(x, y) for x, y, _ in json.loads((top / 'lair/ground.json').read_text())}; shut = set()
for p in e['pieces']:          # what the game's own things take of the floor
    if p.get('shape', 10) not in (0, 1, 2, 3, 9, 10, 11) or not isinstance(p['use'], int) or 'troll' in (game().names('obj').get(p['use']) or '') and 'left' in game().names('obj')[p['use']]: continue
    s = game().obj(p['use'])['size']; s = s if p.get('rot', 0) % 2 == 0 else s[::-1]; s = s if p.get('shape', 10) > 9 else (1, 1); shut |= {(p['at'][0] + a, p['at'][1] + b) for a in range(s[0]) for b in range(s[1])}
free = {q for q in ground if q not in shut and 6 <= q[1] <= 20 and 5 <= q[0] <= 21}; F, edge = {(13, 7)}, [(13, 7)]          # only what one can walk to
while edge:
    x, y = edge.pop(); new = {(x + a, y + b) for a in (-1, 0, 1) for b in (-1, 0, 1) if (x + a, y + b) in free and (x + a, y) in free and (x, y + b) in free} - F; F |= new; edge += new
stands = [[x, y] for x in range(7, 18) for y in range(8, 18) if all((x + a, y + b) in F for a in range(N) for b in range(N))]
A = lambda clip, t=0: dict(tick=t, do='anim', clip=clip); G = lambda g, at, t=0, **k: dict(tick=t, do='graphic', graphic=g, at=at, **k)
f.update(name='Gravel', where='Troll Stronghold, the far end of the cells', idea='The night guard. He has slept through every escape there ever was. Do try to be quiet.',
         order=['swipe', 'snore', 'topple', 'snore', 'swipe', 'topple', 'swing', 'hurl', 'pound', 'hurl', 'swing', 'pound'], rest=3, late={'from': .5, 'rest': 2}, respawn=13)
f['boss'].update(hitpoints=320, level=168, walks=True); f['boss'].pop('beat', None)
f['place'] = dict(spawn=[12, 12], arrive=[13, 7], leave=[14, 5], stands=stands, floor=sorted(map(list, F)), sky='0b0d11', lift=2, walks=True, turns=True)
LANE = [[-1.5, -3.2], [-.6, -4.5], [.6, -4.5], [1.5, -3.2], [1.5, 0], [-1.5, 0]]          # three wide, two deep, and his head one tile further: as his shadow is drawn
f['attacks'] = {
    'swipe': dict(style='melee', max=22, pray='melee', answered=0, ticks=7, above=.5, who='one', reach=1, tell='Gravel swats at something in his sleep.', timeline=[A('swipe_warn'), A('swipe', 4), dict(tick=4, do='damage', where='target')]),
    'snore': dict(style='ranged', max=26, pray='missiles', answered=0, ticks=7, above=.5, afar=True, who='turn', tell='Gravel draws a long breath. The gravel goes with it.',
                  timeline=[A('snore_warn'), G('snore_warning', 'boss'), A('snore', 4), dict(tick=4, do='projectile', graphic='snore_projectile', up=300, to_up=100, ahead=190, delay=7, flight=26, slope=4), G('snore_impact', 'target', 5, delay=3), dict(tick=5, do='damage', where='target')]),
    'topple': dict(style='typeless', max=45, pray=None, ticks=12, above=.5, eighths=True, who='one', tell='Gravel nods. He sways. He is going to fall on you!',
                   timeline=[G('topple_warning', 'boss'), A('topple_warn'), A('topple', 6), G('topple_impact', 'boss', 6, delay=11), dict(tick=6, do='damage', where=dict(outline=LANE, of='boss'))]),
    'swing': dict(style='melee', max=26, pray='melee', answered=0, ticks=6, below=.5, who='one', reach=1, tell='Gravel lifts his club.', timeline=[A('swing_warn'), A('swung', 4), dict(tick=4, do='damage', where='target')]),
    'hurl': dict(style='ranged', max=28, pray='missiles', answered=0, ticks=6, below=.5, afar=True, who='turn', tell='Gravel picks a stone up off the floor.',
                 timeline=[A('hurl_warn'), A('hurl', 4), dict(tick=4, do='projectile', graphic='hurl_projectile', up=330, to_up=100, ahead=150, delay=8, flight=24, slope=8), G('hurl_impact', 'target', 5, delay=2), dict(tick=5, do='damage', where='target')]),
    'pound': dict(style='typeless', max=45, pray=None, ticks=10, below=.5, who='one', tell='Up goes the club in both hands, and the gravel dances. Get away from him!',
                  timeline=[A('pound_warn'), G('pound_warning', 'boss'), A('pound', 7), G('pound_impact', {'boss': [1, 1]}, 7, delay=8), dict(tick=7, do='damage', where=dict(within=3.55))])}
f['asleep'] = dict(npc=50202, wears=7, ticks=7,          # he gets up in the body he lay in
                   clear=2, face=[13, 6], act=dict(seq=827, ticks=2, on=keys, at=[12, 9], face=[12, 10], verb='Take', tell='You reach for the keys...', then='One of them rings on a stone. Gravel gets up. He is still asleep!', sound=[2577, 14]),
                   timeline=[dict(tick=0, do='scene', scene='wake'), A('rise')])
f['half'] = dict(clip='wake', turns=True, ticks=6, wears=5,          # he shakes himself first, then his eyes are open: the client draws his other body for a second as it was built, and there he stands anyhow
                  tell='Now you have done it. Gravel is awake!', timeline=[])
f['death'] = dict(ticks=11,          # as long as the clip (330 cycles since 26 December, 399 and 14 before): then he is found asleep at his old place again, his keys beside him (respawn below). With 16 and 60 (now 11 and 13) the floor lay empty for half a minute
                  timeline=[], tell='Gravel has had enough of tonight. He lies down again and sleeps.')
f['sounds'] = {}
f['when'] = room['when']
f['chance'] = True          # by lot, as the game's own choose: in neat turn it gave him away
f['boss']['forms'][1]['block'] = 'block_awake'          # else he breathed a Z at every blow he took, his eyes wide open
(top / 'export/fight.json').write_text(json.dumps(f, indent=1), encoding='utf8'); print(len(F), 'floor tiles,', len(stands), 'stands; keys', keys)
