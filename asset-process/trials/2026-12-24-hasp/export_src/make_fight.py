"""Writes export/fight.json (form: the top of kit/osrskit/encounter.py). Run after the exports: python export_src/make_fight.py"""
import json, math, pathlib, sys
top = pathlib.Path(__file__).resolve().parent.parent; sys.path.append(str(top.parents[1] / 'kit'))          # the unified tree's kit, unless PYTHONPATH names another
from osrskit import encounter as E
E.begin(top / 'export') if not (top / 'export/fight.json').exists() else None
f = json.loads((top / 'export/fight.json').read_text(encoding='utf8')); room = json.loads((top / 'export/lair/room.json').read_text(encoding='utf8'))
bar = room['own']['pieces/bar']; SPAWN = [11, 18]; BAR = (15, 13)
free = {tuple(q) for q in json.loads((top / 'lair/floor.json').read_text())}; free = {q for q in free if (q[1] <= 17 or q[1] <= 20 and 10 <= q[0] <= 15) and q != BAR and q[1] >= 8 and q[0] <= 24}; F, edge = {(12, 14)}, [(12, 14)]          # and beside him at the doors: the server steps a visitor there, and with nobody on the floor of the fight he began anew at half his health
while edge:
    x, y = edge.pop(); new = {(x + a, y + b) for a in (-1, 0, 1) for b in (-1, 0, 1) if (x + a, y + b) in free and (x + a, y) in free and (x, y + b) in free} - F; F |= new; edge += new
A = lambda clip, t=0: dict(tick=t, do='anim', clip=clip); G = lambda g, at, t=0, **k: dict(tick=t, do='graphic', graphic=g, at=at, **k); SCENE = lambda s, t=0: dict(tick=t, do='scene', scene=s)
f.update(name='Hasp', where='The great doors below the platform', idea='You opened these doors in The Slug Menace. Not all that was behind them was out when Hasp got his feet against them, and there they have stayed.',
         order=['swat', 'scoop', 'beat', 'scoop', 'gap', 'swat', 'fling', 'drum', 'pound', 'fling', 'pound', 'drum'], rest=3, late={'from': .5, 'rest': 2}, respawn=15)
f['boss'].update(hitpoints=360, level=184); f['boss'].pop('beat', None); f['boss']['block'] = 'block'; f['boss']['forms'][1]['block'] = 'block_low';          # one flinch for each of his bodies: they rest in two shapes
f['boss'].pop('walks', None)
f['place'] = dict(spawn=SPAWN, arrive=[14, 11], leave=[19, 9], stands=[SPAWN], floor=sorted(map(list, F)), sky='0b0d11', lift=2, looks='south')
LINE = [[-1.5, -14.5], [2.5, -14.5], [2.5, -.6], [-1.5, -.6]]          # the passage, four tiles wide, and straight on
throw = lambda: [dict(tick=4, do='projectile', graphic='scoop_projectile', up=260, to_up=100, ahead=170, delay=8, flight=26, slope=6), G('scoop_impact', 'target', 5, delay=4), dict(tick=5, do='damage', where='target')]
stones = lambda warn, go: [dict(tick=0, do='mark', **{'as': 'T'}), A(warn), SCENE('beat'), G('beat_warning', 'T'), A(go, 6), G('beat_impact', 'T', 6), dict(tick=6, do='damage', where=dict(square='T', tiles=1))]
f['attacks'] = {
    'swat': dict(style='melee', max=24, pray='melee', answered=0, ticks=6, above=.5, who='one', reach=1, tell='Hasp draws back the hand he can spare.', timeline=[A('swat_warn'), A('swat', 4), dict(tick=4, do='damage', where='target')]),
    'scoop': dict(style='ranged', max=26, pray='missiles', answered=0, ticks=6, above=.5, afar=True, who='turn', tell='Hasp scoops up a handful of the floor.', timeline=[A('scoop_warn'), A('scoop', 4), *throw()]),
    'beat': dict(style='typeless', max=36, pray=None, ticks=9, above=.5, afar=True, who='one', tell='Something beats on the doors! The roof comes down where you stand!', timeline=stones('beat_warn', 'beat')),
    'gap': dict(style='typeless', max=48, pray=None, ticks=11, above=.5, afar=True, who='one', tell='The doors are coming open behind him. Get out of the line of them!',
                timeline=[A('gap_warn'), SCENE('gap'), G('gap_warning', 'boss'), A('gap', 6), G('gap_impact', 'boss', 6, delay=2), dict(tick=6, do='damage', where=dict(outline=LINE, of='boss'))]),
    'fling': dict(style='ranged', max=28, pray='missiles', answered=0, ticks=6, below=.5, afar=True, who='turn', tell='Hasp takes one hand off the doors and digs it into the floor.', timeline=[A('fling_warn'), A('fling', 4), *throw()]),
    'drum': dict(style='typeless', max=40, pray=None, ticks=9, below=.5, afar=True, who='one', tell='It beats on the doors, and on his back! Stones, where you stand!', timeline=stones('drum_warn', 'drum')),
    'pound': dict(style='typeless', max=48, pray=None, ticks=11, below=.5, afar=True, who='one', tell='Up go both his fists, and the stones on the floor dance. Get away from him!',
                  timeline=[A('pound_warn'), G('pound_warning', 'boss'), A('pound', 7), G('pound_impact', {'boss': [1, 1]}, 7, delay=8), dict(tick=7, do='damage', where=dict(within=3.55))])}
f['asleep'] = dict(npc=50202, ticks=5, clear=2, face=[12, 8], act=dict(seq=827, ticks=2, on=bar, at=[15, 12], face=[15, 13], verb='Take', tell='It is the bar of these doors, and it is broken. You take the longer half...', then='Hasp shakes his fist at you. Nobody touches the doors!', sound=[2577, 14]), timeline=[SCENE('wake'), A('rise')])
f['half'] = dict(clip='give', ticks=6, tell='The doors throw him off! Hasp sets his whole back against them!', timeline=[SCENE('give')])
f['death'] = dict(ticks=13,          # with a respawn of 60 the server took him away under one's eyes, and the doors stood bare for half a minute
                  timeline=[], tell='Hasp slides down with his back to the doors, and there he sits. They stay shut.')
f['sounds'] = {'beat_warn': [[12, 3905, 15, 6], [72, 3905, 15, 7], [132, 3905, 15, 8]], 'drum_warn': [[12, 3905, 15, 6], [72, 3905, 15, 7], [132, 3905, 15, 8]], 'beat_impact': [[6, 2577, 12, 5]], 'gap': [[2, 9196, 14, 6], [84, 3905, 15, 7]], 'pound': [[6, 3905, 15, 7]], 'give': [[12, 3905, 15, 8], [84, 3905, 15, 7]], 'scoop_impact': [[1, 2577, 10, 4]]}
f['when'] = room['when']
(top / 'export/fight.json').write_text(json.dumps(f, indent=1), encoding='utf8'); print(len(F), 'floor tiles; bar', bar)
