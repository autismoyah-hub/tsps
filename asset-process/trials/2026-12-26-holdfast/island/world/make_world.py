"""Holdfast as files for a server: DEST/server, DEST/merge, the plugin beside them. osrs.py run make_world.py [DEST] [OBJECTFILE]
OBJECTFILE: json list of free object numbers (the gallery); without it 64000 and up."""
import sys; sys.path.insert(0, 'D:/work/_area/holdfast/world')
import numpy as np
from pieces import *; from island import *; import island as I
A = sys.argv[1:]; DEST = A[0] if A else 'D:/work/_area/holdfast/world/out'; FREE = json.loads(Path(A[1]).read_text()) if len(A) > 1 else None
SQUARE = (76, 78); PE = 'D:/work/_area/holdfast/people/'; CR = 'D:/work/_area/holdfast/creatures/'
O = World(DEST, free=FREE, object=FREE[0] if FREE else 64000, npc=51200, model=1240000, seq=62300); N, item = basics(O)
g = O.piece(TH / 'glow', 'glow', spot=62120); N['fx'].update(g['graphics']); N['stagger'] = 846
# ---- things of ours: a name on the map -> its number
OPS = dict(house=['Knock'])
NAMES = dict(house='House', shed='Boat', rack='Drying rack', table='Table', chair='Hooded chair', mill='Mill', net='Drift net', netscarf='Drift net', nethats='Drift net', jetty='null', thorn='Thorn', bank='null')
ids = dict(lamp=N['lamp'], dark=N['lampOut'], grass=N['grass'], sward=N['sward'])
STAND = [('chair', 'D:/work/_area/things/final/chair', 49, 28, 3), ('chair2', 'D:/work/_area/things/final/chair', 52, 44, 3), ('table', 'D:/work/_area/things/final/table', *I.TABLE[0], I.TABLE[1]), *[(f'net{i}', TH / n, x, y, 0) for i, (n, x, y) in enumerate((('net-scarf', 57, 46), ('net-hats', 56, 43), ('net', 57, 49), ('net-hats', 55, 40)))], ('jetty', TH / 'jetty', *I.JET, 0)]
P.rows = [r for r in P.rows if r[0] not in ('chair', 'table', 'net', 'netscarf', 'nethats', 'jetty')]; BIG = {}
for n, (f, sz) in OURS.items():
    if n not in ids and n not in ('chair', 'table', 'net', 'netscarf', 'nethats', 'jetty'): ids[n] = O.piece(f, n, ops=OPS.get(n), fields=dict(name=NAMES[n], **(dict(clipType=0) if n == 'jetty' else {})))['definitions'][0]['id']
N['hang'], N['rack'], N['stream'] = (next(v for k, v in O.made['rack']['seqs'].items() if k.endswith('hang')), ids['rack'], next(v for k, v in O.made['rack']['seqs'].items() if k.endswith('idle'))); N['halt'], N['mill'], N['turns'] = (next(v for k, v in O.made['mill']['seqs'].items() if k.endswith('stop')), ids['mill'], next(v for k, v in O.made['mill']['seqs'].items() if k.endswith('idle')))
P.rows = [(ids.get(u, u) if isinstance(u, str) else u, *r) for u, *r in P.rows]; N['boat'] = 57271; N['house'] = ids['house']
BIG |= {ids[n]: list(sz) for n, (f, sz) in OURS.items() if n in ids}; P._size = lambda u, f=P._size: BIG[u] if u in BIG else f(u); P._shapes = lambda u, f=P._shapes: [10] if u in BIG else f(u)
WIND = [(16409, 10, 38), (16409, 24, 40), (16409, 30, 24), (16412, 47, 33), (16412, 48, 18)]
for i, x, y in WIND: P.rows = [r for r in P.rows if not (r[1:3] == (x, y) and r[4] == 22)]; P.put(i, x, y, 0, 22)
at = O.place(P, SQUARE, span=range(-96, 160))
if FREE: O.map.put(65524, at[0] + I.ARRIVE[0] + 1, at[1] + I.ARRIVE[1] + 1, 10, 0)          # the gallery's signpost back
# ---- what stands on the ground and may not be walked on, where the ground itself is steep or sea: the map says so
SEA_ = P.tile(-12, -12); print('open sea', SEA_)
for x in range(-96, 160):          # `cut` paints no farther than 52 tiles from the middle: beyond it the bottom would lie bare
    for y in range(-96, 160):
        if not (-15 < x < 79 and -15 < y < 79): O.map.tile(at[0] + x, at[1] + y, **SEA_)
for x in range(-96, 160):          # four squares by four: sea all round, or one sees where the world ends from the mill
    for y in range(-96, 160):
        if not ((x, y) in LAND and coast(x + .5, y + .5) > (.35 if x < 40 else .1)): O.map.tile(at[0] + x, at[1] + y, block=True)
        elif I.TAKEN.get((x, y)) in ('chair', 'table', 'net', 'netscarf', 'nethats'): O.map.tile(at[0] + x, at[1] + y, block=True)          # they have no object of their own there
# ---- what one takes home
T_ = 'D:/work/_area/things/final/'
for n, words in (('hood', ('Storm hood', 'It has a slit. In this one can run into the wind.')), ('foothold', ('Foothold', 'Half an anchor on a staff. It was somebody\'s brother\'s.'))):
    k = len(O.items); O.piece(T_ + n, n, item=item); N[n] = item; item += 1
    for r in O.items[k:]: r['objType'].update(name=words[0], examine=words[1]); r.setdefault('itemDef', {}).update(requirements=[0] * 23, bonuses=[0] * 14 if n == 'hood' else [0, 0, 12, 0, 0, 0, 0, 0, 0, 0, 10, 0, 0, 0])          # anybody may wear it: it is good against the wind and for little else
# ---- people: each stands leaning; `upright` is the same body that stands straight
lean = O.piece(PE + 'lean', 'lean'); LEAN = next(v for k, v in lean['seqs'].items() if k.endswith('idle') or 'lean_idle' in k); N['fall'] = next(v for k, v in lean['seqs'].items() if k.endswith('fall')); O.defs = [d for d in O.defs if d not in lean['definitions']]
def person(folder, name, ops=('Talk-to',), idle=LEAN, also=()):
    d = O.piece(folder, Path(folder).name)['definitions'][0]; f = d['fields']; f.update(name=name, idleSeqId=idle, actions=(list(ops) + [None] * 5)[:5]); out = [d['id']]
    for nm, more in also: q = json.loads(json.dumps(d)); q['id'] = O.npc; O.npc += 1; q['fields'].update(more); O.defs.append(q); out.append(q['id'])
    return out
people = []
if not Path(PE + 'orm-bare').exists():
    shutil.copytree(PE + 'orm', PE + 'orm-bare'); a = json.loads(Path(PE + 'orm-bare/asset.json').read_text(encoding='utf8')); a['models'] = [m for m in a['models'] if m != 'stone.bin']; Path(PE + 'orm-bare/asset.json').write_text(json.dumps(a), encoding='utf8')
for n, xy_ in (('ragna', I.RAGNA), ('orm', I.ORM), ('tove', I.TOVE), ('ulla', I.ULLA)):
    if not (Path(PE + n) / 'asset.json').exists(): print('not here yet:', n); continue
    i, u = person(PE + n, n.capitalize(), also=(('upright', dict(idleSeqId=808)),)); people.append(dict(name=n.capitalize(), id=i, upright=u, at=xy_, angle=0, talk=n, wide=1))
N['ormBare'] = person(PE + 'orm-bare', 'Orm', idle=808)[0]
def beast(n, name, at_, angle=0, roams=0, size=2, **k):
    d = O.piece(CR + n, n)['definitions'][0]; d['fields'].update(name=name, actions=[k.pop('op', None)] + [None] * 4); people.append(dict(name=name, id=d['id'], at=at_, angle=angle, roams=roams, wide=size, lee=1, **k))
beast('cowherd', 'Cowherd', I.COW, 1536, op='Listen-to', says=["She's fine.", 'I only had the one cow.', "She's never once let go.", 'Shh. She knows when you look.'], quiet='Down. Good girl. Down.')
D_ = O.piece(CR + 'cowherd-down', 'cowherd-down')['definitions'][0]; D_['fields'].update(name='Cowherd', actions=['Listen-to', None, None, None, None]); people[-1]['still'] = D_['id']
beast('grapple-goose', 'Grapple goose', (30, 37), roams=3, size=1, op='Look-at', look='It holds on with its feet. It looks at you as if you should, too.'); beast('grapple-goose', 'Grapple goose ', (54, 38), roams=2, size=1) if False else None
beast('lee-alpaca', 'Lee alpaca', (38, 27), roams=2, op='Look-at', look='It has grown thick on one side only, and stands with that side to the wind.'); beast('prow-tortoise', 'Prow tortoise', (27, 44), roams=2, op='Look-at', look='It walks into the wind, very slowly. It was here before the wall.'); beast('swept-porcupine', 'Swept porcupine', (21, 36), roams=2, op='Look-at', look='Combed. It has not been able to raise a quill in its life.')
def standing(n, folder, turn=0, off=(0, 0)):          # a thing as a creature nobody can click: it needs no object number and comes and goes
    from osrskit.model import Model
    d = O.dest / 'stand' / n; d.mkdir(parents=True, exist_ok=True); q = json.loads((Path(folder) / 'asset.json').read_text(encoding='utf8')); m = Model.load(str(Path(folder) / 'model.bin')); V = np.array(m.V)
    for _ in range(turn): V = np.stack([V[:, 2], V[:, 1], -V[:, 0]], 1)
    V[:, 0] += off[0]; V[:, 2] += off[1]; m.V = V; m.save(str(d / 'model.bin')); (d / 'asset.json').write_text(json.dumps(dict(kind='creature', name=q['name'], size=1, ambient=q.get('ambient', 0), contrast=q.get('contrast', 0), models=['model.bin'])))
    f = O.piece(d, 's-' + n)['definitions'][0]; f['fields'].update(name='null', actions=[None] * 5, isInteractable=False, drawMapDot=False); return f['id']
OFF = lambda n: (0, 64) if n == 'table' else (0, 128) if n.startswith('net') else (0, 64) if n == 'jetty' else (0, 0)          # from the tile it stands on to the middle of its place
stand = [dict(id=standing(n, f, r, OFF(n)), at=[x + 2 * (n == 'jetty'), y]) for n, f, x, y, r in STAND]; stoneid, hatid = standing('stone', TH / 'stone-down'), standing('hat', TH / 'hat')
windy = [[i, x, y, 22, 0] for i, x, y in WIND]; quiet = []; moved = [[ids[o], x, y, 10, r, N['hang' if o == 'rack' else 'halt'], N['stream' if o == 'rack' else 'turns']] for o, x, y, r in THINGS if o in ('rack', 'mill')]
rise = O.made['tuft']['seqs']; N['rise'] = next((v for k, v in rise.items() if 'stand' in k), N['bend'])
MINUTE = [(8, 'Ulla', "It's stopped."), (13, 'Ulla', 'It has stopped.'), (20, 'Ulla', 'My spoon!'), (24, None, 'Far off, in the village, something heavy is set down.'), (27, 'Cowherd', 'Down. Down you come.'), (24, 'Orm', None, 'down'), (76, 'Orm', 'Listen.'), (84, 'Orm', "That's the sea."), (92, 'Orm', 'I thought it was bigger.'), (98, 'Tove', None, 'hat'), (101, 'Tove', 'It stayed!'), (110, 'Tove', 'It STAYED!'), (122, 'Ragna', 'Nine.'), (140, 'Orm', 'Listen.'), (160, 'Tove', "It's still there!"), (185, 'Ulla', 'QUIET, you great thing.'), (222, 'Ragna', 'Here it comes.'), (234, 'Ulla', 'Not yet. Not yet.')]
lamps = [dict(at=l['at'], turn=l.get('turn', 3), always=l.get('always', False), ninth=l.get('ninth', False), mill=i == len(LAMPS) - 1) for i, l in enumerate(LAMPS + [NINTH])]
plan = dict(at=at, size=[64, 64], arrive=I.ARRIVE, numbers=N, grass=GRASS, lamps=lamps, people=people, talks=json.loads(Path('D:/work/_area/holdfast/world/talks.json').read_text(encoding='utf8')), windy=windy, quiet=quiet, landing=min(((x, y) for x in range(50, 60) for y in range(26, 36) if I.ok(x, y) and (x, y) not in I.TAKEN), key=lambda q: max(abs(q[0] - 58), abs(q[1] - 30)) + .1 * abs(q[1] - 30)), moved=moved, stand=stand, stone=[stoneid, *I.STONE], hat=[hatid, *I.HAT], minute=[list(m) for m in MINUTE],
    sounds=dict(sign=2182, blow=2188), wind=dict(beat=16, sign=3, slide=2, burns=1500, still=240, rest=150, open=sorted(OPEN), lee=sorted(LEE)),
    lines=dict(lost='Your light is out.', out='The wind takes your light. Behind the stones the flames stand still.', take='You take a light from the lamp.', burns='It is burning.', dark='It is out. You have nothing to light it with.', lit='The lamp takes. It will burn a good while.', mill='Far behind you, somebody in the village has begun to clap.', ninth='It faces the wrong way. It has a moment, if that.', stops='The wind stops.', again='It blows again. All along the path the lamps go out.', knock='Nobody opens. In this wind you would not, either.', open='It was never locked. There is nobody in. They are all outside, looking up.', full='Your hands are full. You put it down by your feet.', leaves='You push off. The wind does the rowing.'))
O.finish(plan, 'holdfast'); shutil.copy('D:/work/_area/holdfast/world/Holdfast.plugin.js', Path(DEST) / 'server/plugins/world/Holdfast.plugin.js'); print('at', at, 'people', [(q['name'], q['at']) for q in people])
