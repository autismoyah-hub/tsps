"""Writes export/fight.json: Snig's whole fight as data (the form is printed by `osrs.py encounter`). Run by export.sh."""
import json, pathlib
from osrskit import encounter as E
top = pathlib.Path(__file__).resolve().parent
(top / 'export/fight.json').unlink(missing_ok=True)
E.begin(top / 'export')
f = json.loads((top / 'export/fight.json').read_text(encoding='utf8')); room = json.loads((top / 'export/lair/room.json').read_text(encoding='utf8'))
catch = room['own']['pieces/catch']; N = 3; C = 13
ground = {(x, y) for x, y, _ in json.loads((top.parent / 'lair/ground.json').read_text())}
floor = {(x, y) for x in range(C - 7, C + 8) for y in range(C - 7, C + 4) if (x, y) in ground} - {(12, 10)}
stands = [[x, y] for x in range(C - 7, C + 6) for y in range(C - 6, C + 2) if all((x + a, y + b) in floor for a in range(N) for b in range(N))]

A = lambda clip, t=0: dict(tick=t, do='anim', clip=clip)
G = lambda g, at, t=0, **k: dict(tick=t, do='graphic', graphic=g, at=at, **k)
S = lambda text, t=0: dict(tick=t, do='say', who='boss', text=text)
MID = {'boss': [1, 1]}

f.update(name="Snig", where="Mort Myre, an eel weir", idea="He only meant to fish. You took one of his eels.",
         order=['hook', 'sinker', 'trap', 'hook', 'trap', 'sinker', 'hook2', 'net', 'sinker2', 'hook2', 'sinker2', 'net'], rest=3, late={'from': .5, 'rest': 2}, respawn=30)
f['boss'].update(hitpoints=240, level=124, walks=True)
f['place'] = dict(spawn=[12, 12], arrive=[13, 7], leave=[13, 6], stands=stands, floor=sorted(map(list, floor)), sky='0b1014', walks=True, turns=True)

def hook(warn, blow, half):
    return dict(style='melee', max=21, pray='melee', answered=0, ticks=7, who='one', reach=1, **half,
                timeline=[S("Come 'ere!"), A(warn), A(blow, 4), dict(tick=4, do='damage', where='target')])

def sinker(warn, blow, half):
    return dict(style='ranged', max=23, pray='missiles', answered=0, ticks=8, who='turn', afar=True, **half,
                timeline=[S('Have some lead!'), A(warn), A(blow, 5),
                          dict(tick=5, do='projectile', graphic='sinker_projectile', up=330, to_up=60, ahead=200, delay=10, flight=22, slope=12),
                          G('sinker_impact', 'target', 6, delay=2), dict(tick=6, do='damage', where='target')])

f['attacks'] = {
    'hook': hook('hook_warn', 'hook', {'above': .5}), 'hook2': hook('hook2_warn', 'hook2', {'below': .5}),
    'sinker': sinker('sling_warn', 'sling', {'above': .5}), 'sinker2': sinker('sling2_warn', 'sling2', {'below': .5}),
    'trap': dict(style='typeless', max=40, pray=None, ticks=10, who='one', above=.5,
                 timeline=[S('In you go!'), dict(tick=0, do='mark', **{'as': 'T'}), G('trapfall_warning', 'T'), A('trap_warn'), A('trap', 6),
                           G('trapfall_impact', 'T', 6, delay=8), dict(tick=6, do='damage', where={'square': 'T', 'tiles': 1})]),
    'net': dict(style='typeless', max=45, pray=None, ticks=12, who='one', below=.5, afar=True,
                timeline=[S('Nobody leaves my weir!'), G('netfall_warning', MID), A('net_warn'), A('net', 8),
                          G('netfall_impact', MID, 8, delay=6), dict(tick=8, do='damage', where={'beyond': 2.9, 'within': 11.5})])}
TELLS = dict(hook='Snig draws the gaff back over his shoulder.', sinker='Snig whirls the lead round his head.', trap='Snig heaves the trap up.', net='Snig sets his net spinning.')
for k, a in f['attacks'].items(): a['tell'] = TELLS[k.rstrip('2')]
f['asleep'] = dict(npc=50202, wears=5, ticks=5, clear=2, face=[13, 7],
                   act=dict(seq=827, ticks=2, on=catch, at=[12, 9], face=[12, 10], verb='Take', tell='You help yourself to an eel from the basket.', then='The fisherman has noticed.', sound=[2577, 14]),
                   timeline=[dict(tick=0, do='scene', scene='wake'), S("Oi! That's MINE!"), A('rise')])
f['half'] = dict(clip='change', ticks=6, wears=5, turns=True, timeline=[S("You've BUST my trap!", 1), S('Right. Both hands.', 4)])
f['death'] = dict(ticks=12, tell='Snig sits down hard and sulks.', timeline=[S("Have yer eel, then.", 3)])
f['boss']['forms'][1]['block'] = 'block2'
f['sounds'] = {}
f['when'] = room['when']
(top / 'export/fight.json').write_text(json.dumps(f, indent=1), encoding='utf8')
print(len(floor), 'floor tiles,', len(stands), 'stands; catch', catch)
