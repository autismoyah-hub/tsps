"""python osrs.py <command>

look at the real game
  find TEXT [npc|obj|item|seq|spot] [--size 5]     ids by display name or Jagex's internal name; with size, scale, stored light, idle and walk.
                                      several searches in one go: find "dragon,demon,hydra"; every five-tile creature, newest models first: find "" --size 5
  study ID,ID,.. [OUT.png] [--walk] [--obj] [--spot grass]     real things in the game from every side, numbers, paint, motions
  moves NPC [SEQ,SEQ,..] [OUT.png]    a real creature's animations as strips
  skeleton NPC [OUT.png]              what a real skeleton needs from a new skin: labels, joints, pivots, a drawing of where each label lies
  group A*4,B [OUT.png] [--at quay|cellar|beach|snow|X,Y,Z] [--zoom 2]   some of them round a player on real ground, enlarged and at play size; npc ids too
  head FOLDER | NPC,NPC [--mood neutral,sad,happy]      talking heads in the game's own chat box, ours beside its peers', still and moving
  mesh NPC,NPC [OUT.png] [--part arm]   how real ones are CUT: triangles and edges, large (arm leg head body; a FOLDER of ours may stand among them)
  legs FOLDER | NPC,NPC [--want 3]    how the legs are cut: corners, flat sides, rings, against 48 plain real animals; --want: legs on one side (3 for an insect, 1 for a bird)
  parts NPC,NPC,.. [OUT.png]          what real people are made of: part by part, region, who else wears it
make
  build FOLDER                        run the asset's build script(s); of a lair or a room (no asset.json) its build.py
  run SCRIPT.py [ARGS]                run a script of yours that imports osrskit (blockouts, questions), with the right Python and path
  check FOLDER [--all]                what a PLAYER would see wrong, one line each, the worst first, then the faults of the build; --all: every number, clip by clip (feet, folds, tears, strike, joins, against the peers)
  health FOLDER,.. | LIST.txt         the same first lines over many pieces of any kind: one table, the worst first [--out table.md] [--json x.json] [--fight EXPORT,..]
look at ours beside the real
  board FOLDER [--clip walk --key 4] [--versus F,F,2215] [--spot grass]       ours over its peers, earlier versions (folders) and more real ones (numbers), every side, enlarged and at play size
        [--views other] [--peers none] [--zoom 3] [--out x.png]            other = the -x side, rear and play camera; or names, comma between
  close FOLDER [--at x,up,back] [--zoom 6] [--clip attack --key 3]         one part near by: the heads, ours over the peers', or any point
  motion FOLDER CLIP [PEER SEQ] [--view front34] [--big]                   a clip beside a real one: strip and small film. --big: only the film, large enough to judge by eye (about 640 pixels each), on --spot
  struck FOLDER [CLIP] --out DIR [--hit 34] [--after 32]                    an old attack given a body: his poses, his hit; hips, step and turn as far as real ones go (osrskit/struck.py). Then: pair FOLDER DIR OUT --clip CLIP
  struck FOLDER swipe_warn+swipe --out DIR [--join 24]                    what a fight plays: a warning and its blow made again as ONE movement, both lengths and the hit untouched; --join: only the joint between them. `motion`, `check` and `pair` take warn+hit too (pair with --from: a little before the blow)
  motion strip NPC SEQ | FOLDER CLIP [OUT.png] [--n 8] [--under SHEET.png]     a clip as its eight telling moments from two sides, with cycles and pace: to work a NEW movement from; --under: those cycles under your painted sheet (craft/motion.md)
  reel FOLDER [CLIP,CLIP] [--views front34,side] [--n 12]                  ours alone: each clip as a strip from each view (reel-CLIP.png), and one small film. reel FOLDER [CLIP,CLIP] --big: one large film from one view (--view), film.webp
  all FOLDER                          everything for a showing: check, both boards, head, reel, walk (some minutes)
  walk FOLDER [PEER] [--view sideb]   it really walks and turns in the client
  pair A B OUT [--clip attack[,12496]] [--same]   THE WAY THAT SEES, for a movement or a body: two of them (folders or npc ids; A may be B: two clips on one body), one above the other, both ways round, sixteen moments with their cycles or four sides; then judge deal,
                                      which puts a spoilt check before every judge by itself. pair --check DIR: those checks, to look at (osrskit/pair.py)
  lineup FOLDER OUT [--n 4] [--seed 1] [--swap ID|X,Y,Z] [--real 4]   the blind test: ours among three real ones nobody knows by heart, no names; the answer in OUT.key.json (craft/blind.md); prints whom it took for company and why
  lineup FOLDER OUT --as icon|head|person|thing|held|worn|lair|fight [--part impact | of a set's icons: body] [--among COMPANY] [--swap turn]   the same for everything that is no creature: gear on a man and a woman, icons, talking heads, hits, displays (kinds.py; effects, interfaces and lairs come here by themselves); --swap turn: the control
  lineup FOLDER OUT --bare            the same for a blockout: everybody brought to the same bareness; needs no clips
  lineup FOLDER OUT --attack | --walk | --death | --special [--clip gather_warn,gather] [--swap ID]   the blind test of a MOVEMENT: eight moments each, ours among three real clips; prints the question to ask
  lineup --memory A,B,C OUT [--seed 1] [--bare]   a dozen at play size, all as large, ours among real ones: which stay in the mind
  joints FOLDER                       every joint turned alone: wrong labels and pivots show at once
  table FOLDER                        our numbers beside the peers'
kinds with commands of their own (python osrs.py gear | player | scenery | effect | ui  prints them)
  ui ...        panels, boss health displays, encounter screens
  player ...    new movements for a person: a weapon's stand, walk, special, an emote, a townsperson's idle
  gear ...      worn armour, helms, weapons, icons          scenery ...   objects, walls, rooms and sets          effect ...   projectiles, hits, floor marks
doctor                                 what this machine has and lacks
game DEST [--from ZIP]                 the game's own files for a machine that has none: fetched from the public archive, made fit, and named in config.local.json
tidy                                   frees the scratch folder: only what the kit draws again by itself. Never empty that folder by hand: the game's cache may lie in it (doctor says so)
calls [PART | NAME]                    ONE PAGE (55 KB; in parts of 1 to 14: thing, skin, rig, motion, effect, lair, gear, window, film): how to call everything a boss is made with: legs, clips, blows, skin, effects, ground, room, and the lines of a film. Made from the code, so it is never old
export FOLDER DEST [--npc 50200] [--name gaffer-low] [--turned MARK]   the finished asset as files a server can take, checked against its limits
                                       a folder with an ensemble.json (room, lair): all its pieces, and room.json to put it on a map (osrskit/mapout.py); --states: also the forms a plugin swaps in (eyes open, lamps out)
                                       --name: a second form of the same creature (half health), or its rows overwrite the first one's
sheet read PICTURE | beside ASSET PICTURE | make ASSET|ID OUT     from a drawing of all sides to a body: the sheet cut and gridded in units, where its views contradict each other, ours laid over it (craft/sheet.md; osrskit/sheet.py)
work begin | check | film | adopt EXPORT       a place where one works (work.json: a thing with its stages, a window, a person, what one earns) from data to a film and a server: osrskit/work.py says the form
work hands [WORD]                      what the game's own clips put into a player's hands: hands smith
encounter check | rehearse | film | adopt EXPORT, same A B      a whole fight (fight.json, boss, effects, lair) made ready for a server, tried, and compared with the one that is played: osrskit/encounter.py says the form
judge believed ROOM LAIR ..                him in his place among real bosses in theirs, six to a sheet, each judged alone: is the whole of it believed to be from the game (osrskit/believed.py)
judge deal ROOM SHEETS.. | answer ROOM .. | count ROOM     the desk work of a blind test: copies under names that say nothing, what to ask each judge, the key apart, answers in one table (osrskit/judge.py)
cross FOLDER REAL OUT [--other REAL2] [--mine FOLDER2]   is it the shape or the paint? yours and a real one with their paints exchanged, and the two controls (craft/blind.md; osrskit/paint.py)
pet FOLDER                             a boss's pet: frames its inventory picture and draws it beside real pets (craft/creature.md, Pets; osrskit/pets.py)
freeze DEST [--here]                      a fixed copy of this whole process (method, chapters, examples, kit) for a maker or another machine. --here: for this machine, with its config.local.json; --light: 300 MB, to put into a repository that others pull; --game: with the game's own files
views: front34 side rear34 front top   front34b sideb rear34b rear play (b = from the other side). --spot, open ground: arena grass dark dungeon snow sand; look at it on the ground it is made for. --at (group): those, and quay cellar beach, with things standing about; or X,Y,PLANE of the map. --zoom: 1 to 8 everywhere. reel --n 40: nearly every key, for who cannot play a film
how long (measured with nobody else drawing; else each waits its turn): find, table, build, legs, mesh, group, export up to 6 s; study, moves, close, joints, motion, check 20 to 40 s; skeleton, board, walk, reel --big, a line-up sheet about a minute; reel 100 s; lineup --memory, all three to six minutes. The first line-up of each footprint counts all real creatures: some minutes more, once"""
import sys
from pathlib import Path


def main(argv=None):
    a = list(sys.argv[1:] if argv is None else argv); opt = {}
    from . import home
    if a and a[0] == 'run':
        home.run(a[1:]); return
    if a and a[0] == 'cross': from . import paint; raise SystemExit(paint.main(a[1:]))
    if a and a[0] == 'judge': from . import judge; raise SystemExit(judge.main(a[1:]))
    if a and a[0] == 'pair': from . import pair; raise SystemExit(pair.main(a[1:]))
    if a and a[0] == 'struck': from . import struck; struck.main(a[1:]); return
    if a and a[0] == 'sheet': from . import sheet; raise SystemExit(sheet.main(a[1:]))
    if a and a[0] == 'pet': from . import pets; raise SystemExit(pets.main(a[1:]))
    if a and a[0] == 'health':
        from .options import split
        from . import health; b, o = split(a[1:], ('out', 'json', 'fight'), ()); raise SystemExit(health.main(b, o) if b else print(health.__doc__))
    if a and a[0] == 'game':
        from .options import split
        from . import gamefiles; b, o = split(a[1:], ('from',), ()); raise SystemExit(gamefiles.main(b[0], o.get('from')) if b else print(gamefiles.__doc__))
    if a and a[0] == 'work': from . import work; raise SystemExit(work.main(a[1:]))
    if a and a[0] == 'encounter': from . import encounter; raise SystemExit(encounter.main(a[1:]))
    if a and a[0] in ('gear', 'player', 'scenery', 'effect', 'ui'):
        from importlib import import_module; return import_module('.' + {'effect': 'effects'}.get(a[0], a[0]), __package__).main(a[1:])
    from .options import split
    a, opt = split(a, ('at', 'under', 'clip', 'key', 'n', 'out', 'peers', 'size', 'spot', 'versus', 'view', 'views', 'zoom', 'want', 'npc', 'object', 'item', 'model', 'seq', 'part', 'span', 'seed', 'real', 'swap', 'memory', 'mood', 'text', 'name', 'as', 'among', 'turned'), ('walk', 'attack', 'death', 'special', 'obj', 'help', 'bare', 'states', 'big', 'here', 'light', 'game', 'all'))
    if not a or a[0] in ('help', '-h') or 'help' in opt: print(__doc__); return
    c, a = a[0], a[1:]; ints = lambda s: [int(x) for x in s.split(',')]; zoom = float(opt['zoom']) if 'zoom' in opt else None; zoom = int(zoom) if zoom and zoom == int(zoom) else zoom
    if c == 'motion' and a and a[0] == 'strip': from . import strip; strip.strip(a[1], a[2], a[3] if len(a) > 3 else opt.get('out', 'strip.png'), int(opt.get('n', 8)), opt.get('under')); return
    if c in ('board', 'close', 'motion', 'walk', 'reel', 'joints', 'table', 'check') and a and (Path(a[0]) / 'asset.json').exists():
        import json; k = json.loads((Path(a[0]) / 'asset.json').read_text(encoding='utf8')).get('kind'); of = {'gear': 'gear', 'interface': 'ui', 'effect': 'effect'}.get(k)
        if k == 'object' and c == 'check': from . import scenery; raise SystemExit(scenery.check(a[0]))
        if of: raise SystemExit(f'this is {k}: use its own commands, python osrs.py {of} (prints them)' + ('. The head near by: gear board FOLDER --only head --zoom 6' if of == 'gear' else ''))
    if c == 'lineup':
        if 'memory' in opt: from . import bare; bare.memory(opt['memory'].split(','), a[0] if a else opt.get('out', 'memory'), int(opt.get('seed', 1)), 'bare' in opt, opt.get('spot', 'arena')); return
        import json; f = Path(a[0]) / 'asset.json'; k = json.loads(f.read_text(encoding='utf8')).get('kind', 'creature') if f.exists() else ''; e = Path(a[0]) / 'ensemble.json'; e = json.loads(e.read_text(encoding='utf8')) if e.exists() else {}
        if e.get('land') and not (e.get('kind') == 'workshop' or e.get('walls') or e.get('lineup_whole') or 'as' in opt): opt['as'] = 'lair'; print('a place with land of its own, no walls and not a "workshop": lined up as a lair, whole and where it stands (--as room: moved onto the bare field of furnished rooms)')
        if {'as', 'among', 'part'} & set(opt) or k in ('effect', 'interface'):
            from . import kinds; s = opt.get('swap'); kinds.line(a[0], a[1] if len(a) > 1 else opt.get('out', 'lineup'), int(opt.get('seed', 1)), int(opt.get('real', 0)), None if s is None else True if s == 'turn' else json.loads(s if s[:1] in '[{' or ',' not in s else f'[{s}]'), opt.get('as'), opt.get('part'), opt.get('among')); return
        kind = next((k for k in ('attack', 'walk', 'death', 'special') if k in opt), None)
        if kind and k == 'gear': from . import moments; moments.player(a[0], a[1] if len(a) > 1 else opt.get('out', 'lineup-' + kind), kind, int(opt.get('seed', 1)), opt.get('clip'), (opt['swap'] if opt['swap'] == 'turn' else int(opt['swap'])) if 'swap' in opt else None, opt.get('spot', 'arena')); return
        if kind: from . import moments; moments.lineup(a[0], a[1] if len(a) > 1 else opt.get('out', 'lineup-' + kind), kind, int(opt.get('seed', 1)), opt.get('clip'), (opt['swap'] if opt['swap'] == 'turn' else int(opt['swap'])) if 'swap' in opt else None, opt.get('spot', 'arena')); return
        from . import lineup; lineup.make(a[0], a[1] if len(a) > 1 else opt.get('out', 'lineup'), int(opt.get('n', 4)), int(opt.get('seed', 1)), int(opt.get('real', 0)), opt.get('spot', 'arena'), (opt['swap'] if opt['swap'] == 'turn' else tuple(ints(opt['swap']))) if 'swap' in opt else None, 'bare' in opt); return
    if c == 'doctor':
        from . import config; raise SystemExit(0 if config.doctor() else 1)
    if c == 'tidy': from . import config; config.tidy(); return
    if c == 'calls': from . import calls; calls.main(a[0] if a else None); return
    if c == 'find':
        from .asset import game
        kind = a[1] if len(a) > 1 else 'npc'; g = game(); seen = {}; z = int(opt.get('size', 0))
        for t in a[0].split(','): seen.update({i: (d, n) for i, d, n in g.find(t, kind)})
        if kind == 'npc':
            D = g.npcs(); rows = [(i, D[i]) for i in sorted(seen, key=lambda i: -max(D[i]['models'] or [0]) if i in D and z else 0) if i in D and D[i]['models'] and (not z or D[i]['size'] == z)]; done = set(); print('id\tsize\tscale\tambient\tcontrast\tidle\twalk\tname\tinternal name')
            for i, d in rows:
                k = (tuple(d['models']), str(d['recolor']), tuple(d['scale']))                      # the same body under many ids: once
                if k in done: continue
                done.add(k); print(i, d['size'], *(['/'.join(map(str, d['scale']))]), d['ambient'], d['contrast'], d['animations'][0], d['animations'][3], *seen[i], sep='\t')
                if len(done) >= int(opt.get('n', 80)): print(f'... more; --n {2 * len(done)} shows them'); break
        else:
            for i, (d, n) in list(seen.items())[:int(opt.get('n', 60))]: print(i, d, n, sep='\t')
    elif c == 'study':
        from . import study
        out = a[1] if len(a) > 1 else 'study.png'
        if 'obj' in opt: study.objects(ints(a[0]), out, spot=opt.get('spot', 'arena'))
        else: study.creatures(ints(a[0]), out, clip='walk' if 'walk' in opt else 'idle', key=int(opt.get('key', 0)), spot=opt.get('spot', 'arena'))
    elif c == 'moves':
        from . import study
        seqs = ints(a[1]) if len(a) > 1 and a[1][:1].isdigit() else None; study.moves(int(a[0]), next((x for x in a[1:] if x.endswith('.png')), 'moves.png'), seqs, view=opt.get('view', 'side'))
    elif c == 'skeleton':
        from . import skeleton; skeleton.describe(int(a[0]), a[1] if len(a) > 1 else 'skeleton.png')
    elif c == 'mesh':
        from . import mesh; mesh.main(a[0].split(','), a[1] if len(a) > 1 else opt.get('out', 'mesh.png'), opt.get('part'), [float(x) for x in opt['at'].split(',')] if 'at' in opt else None, float(opt.get('span', 120)))
    elif c == 'legs':
        from . import legread; legread.main(a[0], int(opt.get('want', 2)))
    elif c == 'parts':
        from . import figure; figure.parts(ints(a[0]), a[1] if len(a) > 1 else 'parts.png')
    elif c == 'group':
        from . import look; look.group([f for x in a[0].split(',') for f in [x.split('*')[0]] * int((x.split('*') + ['1'])[1])], opt.get('at', 'quay'), opt.get('out') or (a[1] if len(a) > 1 else None), zoom=zoom or 2)
    elif c == 'head':
        from . import talk; talk.main(a[0], ints(opt['peers']) if opt.get('peers', 'none') != 'none' else [] if 'peers' in opt else None, opt['mood'].split(',') if 'mood' in opt else (), opt.get('text', talk.TEXT))
    elif c == 'build':
        d = Path(a[0])
        if not (d / 'asset.json').exists() and (d / 'build.py').is_file(): home.run([str(d / 'build.py')]); return          # a lair or a room has no asset.json: its script is run in its own folder
        from .asset import Asset; Asset(a[0]).build()
    elif c == 'check':
        from . import check; raise SystemExit(check.main(a[0], 'all' in opt))
    elif c == 'board':
        from . import look; v = opt.get('views', 'main'); v = {'main': look.MAIN, 'other': look.OTHER}.get(v) or tuple(v.split(','))
        look.board(a[0], opt.get('clip', 'idle'), int(opt.get('key', 0)), v, versus=opt['versus'].split(',') if 'versus' in opt else (), spot=opt.get('spot'), out=opt.get('out') or (str(home.beside(a[0], 'board-other.png')) if opt.get('views') == 'other' else None), zoom=zoom,
                   peers=None if 'peers' not in opt else [] if opt['peers'] == 'none' else ints(opt['peers']))
    elif c == 'close':
        from . import look
        look.close(a[0], [float(x) for x in opt['at'].split(',')] if 'at' in opt else 'head', **({'views': tuple(opt['views'].split(','))} if 'views' in opt else {}), zoom=zoom or 6, clip=opt.get('clip', 'idle'), key=int(opt.get('key', 0)), out=opt.get('out'), spot=opt.get('spot'), span=float(opt['span']) if 'span' in opt else None, versus=opt['versus'].split(',') if 'versus' in opt else (), peers=[] if opt.get('peers') == 'none' else None)
    elif c == 'export':
        from . import export; raise SystemExit(export.main(a[0], a[1], {k: int(opt[k]) for k in ('npc', 'object', 'item', 'model', 'seq', 'spot') if k in opt}, name=opt.get('name'), states='states' in opt, turned=opt.get('turned', '').split(',')))
    elif c == 'freeze':
        from . import freeze; freeze.main(a[0], 'here' in opt, 'light' in opt, 'game' in opt)
    elif c == 'motion':
        from . import look
        if 'big' in opt: from .asset import game; p = int(a[2]) if len(a) > 2 else None; look.big(a[0], [a[1]], p and (p, int(a[3]) if len(a) > 3 else game().npc(p)['animations'][3 if a[1] == 'walk' else 0]), opt.get('view', 'front34'), opt.get('spot'), opt.get('out'), zoom=zoom); return
        look.motion(a[0], a[1], int(a[2]) if len(a) > 2 else None, int(a[3]) if len(a) > 3 else None, view=opt.get('view', 'side'))
    elif c == 'reel':
        from . import look
        if 'big' in opt: look.big(a[0], a[1].split(',') if len(a) > 1 else None, None, opt.get('view', opt.get('views', 'front34')).split(',')[0], opt.get('spot'), opt.get('out'), zoom=zoom); return
        look.reel(a[0], a[1].split(',') if len(a) > 1 else None, tuple(opt.get('views', 'front34,side').split(',')), int(opt.get('n', 12)), opt.get('out'), zoom=zoom)
    elif c == 'all':
        from . import look, check
        check.main(a[0], True); look.board(a[0]); look.board(a[0], views=look.OTHER, out=str(home.beside(a[0], 'board-other.png'))); look.close(a[0]); look.reel(a[0]); look.walk(a[0])
    elif c == 'walk':
        from . import look; look.walk(a[0], int(a[1]) if len(a) > 1 else None, view=opt.get('view', 'front34'))
    elif c == 'joints':
        from . import look; look.joints(a[0])
    elif c == 'table':
        from . import look; from .asset import Asset; print(look.table(Asset(a[0]))[0])
    else: raise SystemExit(f'no command {c}\n{__doc__}')
