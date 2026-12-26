"""A place where one works, from data: a thing worked stage by stage, a window if it needs one, somebody who speaks of it, what one earns. One file says it all, and one plugin plays it (kit/extra/Work.plugin.js).

    osrs.py work begin EXPORT              writes the work.json to start from: every number read from the exported folders
    osrs.py work check EXPORT              what is missing, by its place in the file; then five visitors work at it against a stand-in for the server: right, wrong, one who walks away, two at once, a full pack
    osrs.py work film EXPORT [right|wrong] [--out F.mp4] [--stills 100,250] [--zoom 1.5]      the whole of it as a film: he comes in, asks, works; the window lies beside the place, the talking box over it. Two minutes; stills one
    osrs.py work adopt EXPORT DEST [--npc 50280 --seq 60000 --spot 60000 --model 1195000 --object 64200 --item 50500 --window 31010 --square 90,72]      every number made free in this server, the place put on free squares:
                                           DEST/server (to be copied over the server's own folder), DEST/merge (rows for its two lists), DEST/install.cjs (does both)
    osrs.py work hands [WORD | ID,ID]      what the game's own clips for a person put into the hands, take out of them or leave as they are: hands smith, hands 898,401

EXPORT holds work.json and one folder a piece as `export` wrote them: the person, the effects, what one earns, the window (`ui export`), the place (with room.json, exported with --states so that the thing's other looks are in it).

THE FORM (work.json; a tick is 30 client cycles; places are tiles of the place's own map, its south-west corner 0,0)

 {"name": "..", "where": "..", "idea": "one line",
  "place":  {"arrive": [4, -3], "view": [0, 280, 620]},                                          where a visitor comes from; view: the film's camera: turn, slope (2048 a circle), distance; wears: what the visitor has on in it, item numbers with commas; both may be left out
  "thing":  {"name": "Bell mould", "verb": "Work-at", "at": [4, 3], "size": [2, 2], "rot": 0, "looks": {"whole": 63400, "bare": 63405}},          verb: what the mouse says; a stage may say another ("verb")
  "clips":  {"strike": {"seq": 898, "cycles": 118}},      "graphics": {"crown": {"id": 50200}},
  "window": {"group": 30980, "say": "say", "items": {"reward": 50200}},                           left out when what can be seen on the thing is enough. say: the part that shows what an act says; items: what lies in an item place; at: [-121, 0], so far from the middle of the screen (121 to either side is all there is), or it lies over the visitor and the blow
  "person": {"npc": 50200, "name": "Bellfounder Osric", "at": [3, 3], "face": [4, 0],
             "says": {"start": [["neutral", "a line"], ["happy", ".."], {"ask": "What do you say?", "options": [["his answer", "another part"], ..]}], "true": [["happy", ".. {n} of {after} .."]]}},          neutral, sad, happy; "true_had": what is said instead of "true" to who has the reward ("4 of 3" is no line)
  "begins": "whole",
  "stages": {"whole": {"look": "whole", "window": "waiting", "lasts": [2, 6], "then": "loose", "acts": {"strike_crown": "wrong", "strike_waist": "wrong"}},
             "loose": {"look": "whole", "window": "whole", "acts": {"strike_crown": {"clip": "strike", "at": 1, "graphic": "crown", "goes": "next"}, "strike_waist": "wrong"}}, ..
             "true":  {"look": "bare", "window": "true", "counts": true, "speaks": "true", "lasts": 10, "then": "whole"}},
                      a stage: how the thing looks and which state the window is in; lasts (ticks, or [least, most]) and then: it passes by itself ("held": true, only from when somebody looks at it); counts: true, this is one done, or a number: it counts for so many; says: a line in the chat; speaks: a part of what the person says
                      acts: by the window's named parts ("listen:2": its second option), or "thing": a click on the thing itself. wait: what is said to who clicks the thing when there is nothing to do
  "acts":   {"wrong": {"clip": "strike", "wrong": true, "says": "You strike sound clay."}},       those that several stages share, by name
                      an act: clip, ticks (how long the hand is busy; default the clip), at (the tick at which it takes effect), graphic (on the thing's south-west tile; "on": "visitor"), delay, height, sound [id, cycle], goes, says,
                      word (for the window alone), speaks, wrong; needs {"item", "say"}; takes {"item", "count", "say"}; gives {"item", "count"}
  "chances": {"n": 3, "goes": "cracked", "part": "sound.fill", "places": [[0, 0], [-21, 0], [-42, 0], [-62, 0]]},          so many wrong ones and it goes there; part and places: the window's part that slides
  "reward": {"after": 20, "item": 50200, "name": "Founder's handbell", "speaks": "earned", "part": "bells", "text": "{n} / {after}", "verb": "Ring", "clip": "ring", "xp": {"skill": "SMITHING", "n": 40}},
                      item: once, when so many are done (kept from one login to the next; a full pack loses nothing: it waits with the person); part and text: the count in the window; verb and clip: an option of its own in the pack; xp: each time
  "leash": 6, "taken": "Somebody else is busy at it."}                                             one works at a time; who goes farther off gives it up, and it begins again
"""
import hashlib, json, re, shutil, subprocess, tempfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from . import home
KIT = Path(__file__).resolve().parents[1]
FIRST = dict(npc=50280, animation=60000, graphic=60000, model=1195000, loc=64200, item=50500, window=31010); SQUARE = (90, 72)
STAGE = {'held', 'look', 'window', 'lasts', 'then', 'acts', 'counts', 'says', 'speaks', 'wait', 'verb'}
ACT = {'clip', 'ticks', 'at', 'graphic', 'on', 'delay', 'height', 'sound', 'goes', 'says', 'word', 'speaks', 'wrong', 'needs', 'takes', 'gives'}


def load(export): return json.loads((Path(export) / 'work.json').read_text(encoding='utf8'))


def _one(export, pattern): return next(iter(sorted(Path(export).glob(pattern))), None)


def _window(export, g):
    """GROUP-states.json as `ui export` wrote it: beside GROUP.json."""
    return next((f for f in sorted(Path(export).glob(f'**/{g}-states.json')) if (f.parent / f'{g}.json').exists()), None)


def looks_of(export, w):
    """GROUP-states.json of the window as exported, or {}."""
    if not w.get('window'): return {}
    f = _window(export, w['window'].get('group')); return json.loads(f.read_text(encoding='utf8')) if f else {}


def begin(export):
    """What a maker would read out of the exported folders by hand. An existing work.json is left alone and the numbers are printed."""
    export = Path(export); P = {f.parent.name: json.loads(f.read_text(encoding='utf8')) for f in sorted(export.glob('*/made_from.json'))}; room = _one(export, '*/room.json'); r = json.loads(room.read_text(encoding='utf8')) if room else dict(room=[10, 10], rows=[], own={})
    G = {(f'{n}_{k}' if len(q['graphics']) > 1 else n): dict(id=i) for n, q in P.items() for k, i in q.get('graphics', {}).items()}; who = next(((n, q) for n, q in P.items() if 'npc' in q), None); own = r.get('own', {}); st = {}
    for k, i in own.items(): a, _, b = k.partition('#') if '#' in k else k.partition(':'); st.setdefault(a, {})[b or 'whole'] = i
    thing = max(st, key=lambda k: len(st[k]), default=None); at = next((q[1:3] for q in r['rows'] if thing and q[0] in st[thing].values()), None); gear = _one(export, '*/tsps/merge/custom-items.json'); item = json.loads(gear.read_text(encoding='utf8'))[0] if gear else None; ui = next((f for f in sorted(export.glob('**/*-states.json')) if (f.parent / f.name.replace('-states', '')).exists()), None); U = json.loads(ui.read_text(encoding='utf8')) if ui else {}
    size = next((dict(size=[d['fields'].get('sizeX', 1), d['fields'].get('sizeY', 1)]) for q in (room.parent.rglob('data/unified/*.json') if room else []) for d in json.loads(q.read_text(encoding='utf8'))['definitions'] if d['kind'] == 'loc' and thing and d['id'] in st[thing].values()), {})
    w = dict(name=r.get('name', ''), where='', idea='', place=dict(arrive=[r['room'][0] // 2, -3]), thing=dict(name=Path(thing or 'thing').name, verb='Work-at', at=at, **size, looks=st.get(thing, {})), clips={}, graphics=G)
    if U: w['window'] = dict(group=int(ui.name.split('-')[0]), say='say' if 'say' in U['parts'] else None)
    if who: w['person'] = dict(npc=who[1]['npc'], name='', at=None, face=None, says=dict(start=[['neutral', '']]))
    names = list(st.get(thing, {})) or ['whole']; w['begins'] = names[0]; w['stages'] = {n: dict(look=n, **(dict(window=U['opens_as']) if U else {}), acts=dict(thing=dict(goes=names[(i + 1) % len(names)]))) for i, n in enumerate(names)}
    if item: w['reward'] = dict(after=1, item=item['id'], name=item['objType']['name'])
    to = export / 'work.json'
    if to.exists(): print(json.dumps(dict(looks=w['thing']['looks'], graphics=G, npc=who and who[1]['npc'], window=w.get('window'), parts=list(U.get('parts', {})), states=list(U.get('looks', {})), item=item and item['id']), indent=1)); print(f'{to} is there already and was left alone')
    else: to.write_text(json.dumps(w, indent=1), encoding='utf8'); print(f'{to}: looks {", ".join(names)}; graphics {", ".join(G) or "none"}; window {w.get("window", {}).get("group", "none")}' + (f' (states {", ".join(U.get("looks", {}))}; parts {", ".join(U["parts"])})' if U else '') + '. Yours: clips, stages, what is said. Then work check')


# ---------------------------------------------------------------- is it whole
def acts(w): return [(f'stages.{n}.acts.{k}', w.get('acts', {}).get(a) if isinstance(a, str) else a, a) for n, s in w.get('stages', {}).items() for k, a in (s.get('acts') or {}).items()] + [(f'acts.{n}', a, a) for n, a in w.get('acts', {}).items()]


def lacks(w, export=None):
    """What keeps this work.json from being played: [(path, what is wrong)]."""
    bad = []; say = lambda p, q: bad.append((p, q)); num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool); tile = lambda v: isinstance(v, list) and len(v) == 2 and all(map(num, v)); S, T, P, C = w.get('stages') or {}, w.get('thing') or {}, w.get('person'), w.get('clips') or {}
    U = looks_of(export, w) if export else None; W = w.get('window'); says = (P or {}).get('says') or {}; spoken = lambda p, k: k in says or say(p, f'the person says nothing called {k!r}')
    for p, v in (('name', w.get('name')), ('thing.name', T.get('name')), ('thing.looks', T.get('looks')), ('stages', S)): v or say(p, 'is needed')
    tile(w.get('place', {}).get('arrive')) or say('place.arrive', 'a tile [x, y] a visitor comes from'); tile(T.get('at')) or say('thing.at', 'its south-west tile [x, y]'); w.get('begins') in S or say('begins', 'the stage it begins with')
    if W:
        num(W.get('group')) or say('window.group', 'its number')
        if U == {}: say('window.group', f'no {W.get("group")}-states.json in the export: osrs.py ui export WINDOW EXPORT/window')
        elif U and 'looks' not in U: say('window.group', 'exported by an older kit, which said only the way from one state to the next: ui export again')
    part = lambda p, n: not U or n.split(':')[0] in U.get('parts', {}) or say(p, f'the window has no part {n!r}: {", ".join(U["parts"])}'); goes = lambda p, n: n in S or say(p, f'no stage {n!r}')
    for n, s in S.items():
        p = f'stages.{n}'; [say(f'{p}.{k}', 'is no field of a stage: ' + ', '.join(sorted(STAGE))) for k in set(s) - STAGE]; s.get('look') in (T.get('looks') or {}) or say(f'{p}.look', f'one of thing.looks: {", ".join(T.get("looks") or {})}')
        if W and U and 'looks' in U: s.get('window') in U['looks'] or say(f'{p}.window', f'a state of the window: {", ".join(U["looks"])}')
        if 'lasts' in s: goes(f'{p}.then', s.get('then')); (num(s['lasts']) or tile(s['lasts'])) or say(f'{p}.lasts', 'ticks, or [least, most]')
        elif not any(((w.get('acts', {}).get(a) if isinstance(a, str) else a) or {}).get('goes') for a in (s.get('acts') or {}).values() if a): say(p, 'nobody gets out of it: an act that "goes", or "lasts" and "then"')
        if 'speaks' in s: spoken(f'{p}.speaks', s['speaks'])
        for k, a in (s.get('acts') or {}).items():
            if isinstance(a, str) and a not in w.get('acts', {}): say(f'{p}.acts.{k}', f'no act {a!r} in "acts"')
            if k != 'thing': part(f'{p}.acts.{k}', k) if W else say(f'{p}.acts.{k}', 'there is no window: an act on the thing itself is called "thing"')
    for p, a, how in acts(w):
        if not isinstance(a, dict) or isinstance(how, str): continue
        [say(f'{p}.{k}', 'is no field of an act: ' + ', '.join(sorted(ACT))) for k in set(a) - ACT]
        if 'goes' in a: goes(f'{p}.goes', a['goes'])
        if 'clip' in a and a['clip'] not in C: say(f'{p}.clip', f'no clip {a["clip"]!r} in "clips"')
        if 'graphic' in a and a['graphic'] not in w.get('graphics', {}): say(f'{p}.graphic', f'no graphic {a["graphic"]!r}')
        if 'speaks' in a: spoken(f'{p}.speaks', a['speaks'])
        for k in ('needs', 'takes'): k in a and (not num(a[k].get('item')) or not a[k].get('say')) and say(f'{p}.{k}', '{"item": number, "say": what is said when it is not there}')
        if a.get('wrong') and not w.get('chances') and 'goes' not in a and not a.get('says'): say(p, 'a wrong act without "chances", "goes" or "says": nobody would notice it')
        if not any(a.get(k) for k in ('goes', 'says', 'word', 'speaks', 'wrong', 'gives')): say(p, 'nothing comes of it')
    for n, c in C.items(): num(c.get('seq')) and num(c.get('cycles')) or say(f'clips.{n}', '{"seq": number, "cycles": how long}')
    for n, g in w.get('graphics', {}).items(): num(g.get('id')) or say(f'graphics.{n}', '{"id": number}')
    if w.get('chances'): c = w['chances']; num(c.get('n')) or say('chances.n', 'how many'); goes('chances.goes', c.get('goes')); 'part' in c and (part('chances.part', c['part']), len(c.get('places') or []) == c.get('n', 0) + 1 or say('chances.places', 'one [x, y] for none lost, one lost .. all lost'))
    if P is not None:
        num(P.get('npc')) or say('person.npc', 'which npc'); P.get('name') or say('person.name', 'is needed'); [tile(P.get(k)) or say(f'person.{k}', 'a tile [x, y]') for k in ('at', 'face')]; 'start' in says or say('person.says.start', 'what is said when one talks to them')
        for k, L in says.items():
            isinstance(L, list) and L or say(f'person.says.{k}', 'rows: ["neutral", "a line"], the last may be {"ask", "options"}')
            for i, q in enumerate(L if isinstance(L, list) else []):
                if isinstance(q, dict): [spoken(f'person.says.{k}.{i}', o[1]) for o in q.get('options', [])]; len(q.get('options', [])) in range(1, 6) and q.get('ask') or say(f'person.says.{k}.{i}', '"ask" and one to five "options"'); i + 1 == len(L) or say(f'person.says.{k}.{i}', 'a question comes last')
                elif not (isinstance(q, list) and len(q) == 2 and q[0] in ('neutral', 'sad', 'happy') and q[1]): say(f'person.says.{k}.{i}', '[neutral | sad | happy, "a line"]')
                elif len(q[1]) > 160: say(f'person.says.{k}.{i}', f'{len(q[1])} letters: the box holds about 160, three lines')
    r = w.get('reward')
    if r:
        any(s.get('counts') for s in S.values()) or say('reward', 'no stage "counts"'); 'item' in r and (num(r.get('after')) or say('reward.after', 'how many done')); 'part' in r and part('reward.part', r['part']); 'speaks' in r and spoken('reward.speaks', r['speaks'])
        if 'verb' in r: r.get('clip') in C or say('reward.clip', 'which of "clips" it plays'); r.get('name') or say('reward.name', 'the name as a player reads it')
    if export and not bad:
        from .fightfilm import Things
        T_ = Things(export); D = T_.defs
        for n, i in T['looks'].items(): i >= 63400 and ('loc', i) not in D and say(f'thing.looks.{n}', f'{i} is not in the export: export the place with --states')
        P and P['npc'] >= 50200 and ('npc', P['npc']) not in D and say('person.npc', f'{P["npc"]} is not in the export'); [g['id'] >= 50200 and g['id'] not in T_.spot and say(f'graphics.{n}', f'{g["id"]} is not in the export') for n, g in w.get('graphics', {}).items()]
    return bad


def shut(export, w):
    """What bars the way in the place: (tiles nobody can stand on, sides of tiles nobody can step over [x, y, 0 west 1 north 2 east 3 south], its size): the game's own definition says so, or `solid`."""
    from .asset import game
    f = _one(export, '*/room.json')
    if f is None: return set(), [], None
    walls = []
    r = json.loads(f.read_text(encoding='utf8')); own = {}; out = {(t[0], t[1]) for t in r.get('tiles', []) if t[2].get('block') and not any(t[3:])}
    for q in f.parent.rglob('data/unified/*.json'): own.update({d['id']: d['fields'] for d in json.loads(q.read_text(encoding='utf8'))['definitions'] if d['kind'] == 'loc'})
    for i, x, y, shape, turn, *plane in r['rows']:
        if shape not in (0, 2, 10, 11) or plane and plane[0]: continue
        if i in own: a, b, stops = own[i].get('sizeX', 1), own[i].get('sizeY', 1), own[i].get('clipType', 2)
        else: d = game().obj(i); (a, b), stops = d['size'], d.get('interact', 2)
        if stops and shape in (0, 2): walls += [[x, y, (turn + k) % 4] for k in range(1 if shape == 0 else 2)]
        elif stops: out |= {(x + u, y + v) for u in range(b if turn % 2 else a) for v in range(a if turn % 2 else b)}
    return out, walls, r['room']


def record(export, w, how):
    """-> what kit/extra/record_work.cjs wrote down."""
    if not shutil.which('node'): raise SystemExit('this needs node (nodejs.org): it lets the server\'s own plugin play the work')
    S, walls, room = shut(export, w); W = {**w, '_shut': sorted(S), '_walls': walls}; a = w['place']['arrive']
    if room: W['_box'] = [min(0, a[0]) - 9, min(0, a[1]) - 9, max(room[0], a[0]) + 9, max(room[1], a[1]) + 9]
    with tempfile.TemporaryDirectory() as t:
        t = Path(t); (t / 'w.json').write_text(json.dumps(W), encoding='utf8'); (t / 'u.json').write_text(json.dumps(looks_of(export, w)), encoding='utf8'); p = subprocess.run(['node', str(KIT / 'extra/record_work.cjs'), str(t / 'w.json'), str(t / 'u.json'), how], capture_output=True, text=True, encoding='utf8')
    if p.returncode or not p.stdout.startswith('{'): raise SystemExit('the work cannot be played: ' + (p.stderr or p.stdout)[-1500:])
    return json.loads(p.stdout)


def visitors(export, w):
    """[(who, what came of it, [what is wrong])] of five visitors against the stand-in."""
    out = []; S = w['stages']; ends = {T for T in (S[w['begins']]['look'],)}; name = {i: n for n, i in w['thing']['looks'].items()}
    for how in ['right', *(['wrong'] if any(isinstance(a, dict) and a.get('wrong') for _, a, _ in acts(w)) else []), 'idle', 'two', *(['full'] if w.get('reward', {}).get('item') else [])]:
        d = record(export, w, how); R = d['rows']; bad = [f'broke: {d["broke"].splitlines()[0]}'] if d['broke'] else []; bad += d['stuck'] + [f'a call nobody has seen work: {u}' for u in d['unknown']]; seen = [name.get(r['id'], r['id']) for r in R if r['do'] == 'thing']; got = [r for r in R if r['do'] == 'gets']; said = [r['text'] for r in R if r['do'] == 'say']
        if how == 'right' and not bad and any(s.get('counts') for s in S.values()) and not any(r['do'] == 'keeps' and r['what'].endswith('_done') for r in R): bad.append('worked rightly it is never done once')
        if how == 'wrong' and w.get('chances') and S[w['chances']['goes']]['look'] not in seen: bad.append('done wrongly again and again it is never spoilt')
        if how == 'idle' and seen and seen[-1] not in ends: bad.append(f'left alone it stays {seen[-1]}')
        if how == 'two' and not any(r['do'] == 'say' and r['who'] == 'q' for r in R): bad.append('the second visitor was never told that it is taken')
        if how == 'full' and [r['item'] for r in got].count(w['reward']['item']) != 1: bad.append(f"the reward was given {[r['item'] for r in got].count(w['reward']['item'])} times")
        out.append((how, f'{R[-1]["c"] / 50:.0f} s; looks: {" > ".join(map(str, seen[:9])) or "as it stood"}{" .." if len(seen) > 9 else ""}; ' + (f'gets {got[0]["item"]}; ' if got else '') + f'{len(said)} lines read', bad))
    return out


def check(export):
    w = load(export); bad = lacks(w, export); [print(f'{p}: {q}') for p, q in bad]
    from .encounter import failed
    from .export import stale
    old = [n for n, _ in failed(export)] + stale(export); [print(f'{n}: its last build failed, or it was changed after this export: export it again') for n in old]
    if bad: print(f'{len(bad)} things missing'); return 1
    for i in sorted({c['seq'] for c in w.get('clips', {}).values()}): print('clip', *hold(i)) if i < 14410 else None
    n = 0
    for who, what, wrong in visitors(export, w): print(f'{who:6s} {what}'); [print('       WRONG:', q) for q in wrong]; n += len(wrong)
    print(f'{n} things wrong' if n else 'it can be played'); return int(bool(n or old))


# ---------------------------------------------------------------- hands
def hold(i):
    """(id, name, cycles, what the clip does with the hands) of one of the game's own clips: read out of the clip itself."""
    from .asset import game
    from .codec import animlib as A
    g = game(); s = A.decode_sequence(g.configs(12)[i]); it = lambda v: 'as it is' if v in (-1, None) else 'EMPTY' if v == 0 else f'{g.configs and _item(v - 512)} ({v - 512})' if v >= 512 else f'body part {v}'
    a, b = s.get('weapon', -1), s.get('shield', -1); a, b = (a if 7 in s['ops'] else -1), (b if 6 in s['ops'] else -1); return i, g.names('seq').get(i, '?'), f'{sum(s["lengths"])} cycles', 'both hands as they are: it needs the tool worn' if (a, b) == (-1, -1) else f'weapon hand {it(a)}, other hand {it(b)}'


def _item(i):
    from . import gear
    try: return gear.item(i)['name']
    except Exception: return '?'


def hands(word=''):
    """The clips of people whose name holds the word, and what each puts into the hands."""
    from .asset import game
    N = game().names('seq'); ids = [int(q) for q in word.split(',')] if word.replace(',', '').isdigit() else [i for i, n in sorted(N.items()) if n.startswith(('human_', 'farming_')) and word.lower() in n]
    for i in ids[:120]: print(*hold(i), sep='\t')
    if len(ids) > 120: print(f'{len(ids) - 120} more: a longer word')
    if not ids: raise SystemExit(f'no clip of a person is called {word}: osrs.py find {word} seq')


# ---------------------------------------------------------------- the film
class Window:
    """The window as the calls of the plugin leave it, drawn as `ui draw` draws it. It is read from the folder it was exported from."""
    def __init__(self, export, w):
        from . import ui
        self.ok = False; f = _window(export, w['window']['group']) if w.get('window') else None
        if not f: return
        m = f.parent / 'made_from.json'; src = (f.parent / json.loads(m.read_text(encoding='utf8'))['folder']).resolve() if m.exists() else None
        if not src or not (src / 'interface.json').exists(): print('the window is not in the film: the folder it was exported from is not here (ui export it again with this kit)'); return
        self.a = ui.Interface(src); self.ok, self.pics = True, {}; self.reset(); s = self.a.scene(next(iter(self.a.states))); b = [v['at'] + v['size'] for v in s.lay.values() if v['size'][0] < 512 and v['size'][1] < 334] if all('size' in v for v in s.lay.values()) else []
        at, P = w['window'].get('at'), json.loads(f.read_text(encoding='utf8')).get('parts', {}); at and P.get('window') in self.now and self.take(['place', P['window'], *at])          # the plugin moves it as it opens: the cut goes with it
        im = self.drawn((1, 2, 3)); y, x = np.where((im != (1, 2, 3)).any(2)); self.crop = (int(x.min()), int(y.min()), int(x.max()) + 1, int(y.max()) + 1)

    def reset(self):
        import copy
        from .codec import ifcodec
        self.now = {c['id']: copy.deepcopy({**ifcodec.DEFAULTS, **c}) for c in next(iter(self.a.states.values()))}

    def take(self, row):
        k, i, *v = row
        if i not in self.now: return
        if k == 'text': self.now[i]['text'] = v[0]
        elif k == 'hide': self.now[i]['hidden'] = v[0]
        elif k == 'place': self.now[i]['raw_position'] = list(v)
        elif k == 'colour': r, g, b = (v[0] >> q & 31 for q in (10, 5, 0)); self.now[i]['colors'] = [r << 19 | g << 11 | b << 3, 0, 0, 0]

    def drawn(self, ground):
        from . import ui
        n = next(iter(self.a.states)); self.a.own(); s = ui.Scene(list(self.now.values())); keep = self.a._s.get(n); self.a._s[n] = s; px = self.a.draw(n, np.full((334, 512, 3), ground, np.uint8)); self.a._s[n] = keep; return np.asarray(px)

    def picture(self):
        k = json.dumps(list(self.now.values()), sort_keys=True, default=str); h = hashlib.sha1(k.encode()).hexdigest()
        if h not in self.pics:
            self.pics[h] = Image.fromarray(self.drawn((30, 28, 24)).astype(np.uint8)).crop(self.crop)
        return self.pics[h]


def heads(T, w, R):
    """{(npc, mood): [(cycles, picture)]}: the person's head as it talks, for every mood it is heard in; {'p': ..} is not drawn: the visitor's own head is the visitor's."""
    from . import talk
    from .model import Model
    out = {}; P = w.get('person')
    if not P or not any(r['do'] == 'talk' for r in R): return out
    f = T.defs.get(('npc', P['npc'])); m = Model.load(T.home['npc', P['npc']] / 'game/head.bin') if f and (T.home['npc', P['npc']] / 'game/head.bin').exists() else talk.head(P['npc'])[0] if not f else None
    if m is None: return out
    moods = sorted({r['mood'] for r in R if r['do'] == 'talk' and r['who'] == 'n'}); S = {q: talk.steps(q) for q in moods}; keys = {q: list({k: 0 for _, k, _ in S[q]})[:12] for q in moods}; lay = {(q, k): l for q in moods for _, k, l in S[q]}
    D = talk.draw([(m, [lay[q, k] for q in moods for k in keys[q]])], 2)[0]; pic = dict(zip([(q, k) for q in moods for k in keys[q]], D))
    for q in moods: out[q] = [(n, pic[q, k]) for n, k, _ in S[q] if (q, k) in pic]
    return out


def moments(R, end):
    k = [r['c'] + 12 for r in R if r['do'] in ('thing', 'open')] + [r['c'] + 40 for r in R if r['do'] in ('talk', 'asks')] + [r['c'] + 24 for r in R if r['do'] == 'anim' and r['who'] == 'p'] + [20, end - 10]; out = []
    for c in sorted(q for q in k if q <= end):
        if not out or c - out[-1] > 25: out.append(c)
    return out


def film(export, how='right', out=None, stills=None, zoom=1.5, step=3):
    from . import fightfilm as F, scenery, stage, talk
    w = load(export); bad = lacks(w, export)
    if bad: raise SystemExit('work.json cannot be played yet (work check):\n' + '\n'.join(f'  {p}: {q}' for p, q in bad))
    rec = record(export, w, how); R = [r for r in rec['rows'] if r.get('who') != 'q']; rec['rows'] = R; end = R[-1]['c'] + 45; T = F.Things(export); T.stretch(dict(stretch={}, boss=dict(clips={}), graphics={})) ; f = _one(export, '*/room.json'); room = json.loads(f.read_text(encoding='utf8')) if f else None; P, t = w.get('person'), w['thing']
    if not room: R.insert(0, dict(c=0, do='thing', id=t['looks'][w['stages'][w['begins']]['look']], at=t['at'], shape=t.get('shape', 10), turn=t.get('rot', 0)))          # no map has it standing there
    s, ox, oy = F.scene(T, dict(place=dict(spawn=w['thing']['at'])), room, [0, 0], rec, P['npc'] if P else None, w['place'].get('wears', '1757,1061,1059')); a, b = t.get('size', [1, 1]); turn, slope, far = w['place'].get('view', [0, 285, 800]); mid = t['at'][0] + a / 2, t['at'][1] + b / 2 - .6
    if P: mid = (mid[0] * 2 + P['at'][0] + .5) / 3, mid[1]
    eye = F.Eye(ox + mid[0], oy + mid[1], turn, slope, far, zoom); ts = stills or list(range(0, end, step)); s.lines = [q for q in s.lines]; pictures = {}
    for i in range(0, len(ts), 400): s.shots = [(c, [c], eye.line()) for c in ts[i:i + 400]]; r = scenery.run(s); pictures.update({c: r[c][c] for c in ts[i:i + 400]})
    W = Window(export, w); H = heads(T, w, R); K = zoom; small, big = F._font(round(11 * K)), F._font(round(13 * K)); wide = round((W.crop[2] - W.crop[0]) * K) + 12 if W.ok else 0; rows = iter(R); nxt = next(rows, None); shown = False; talks = None; said = []; boxes = {}; F_ = []; prayed = None
    for c in ts:
        while nxt and nxt['c'] <= c:
            q = nxt; nxt = next(rows, None)
            if q['do'] == 'open': shown = True; W.ok and W.reset()
            elif q['do'] == 'shut': shown = False
            elif q['do'] == 'ui' and W.ok: W.take(q['row'])
            elif q['do'] in ('talk', 'asks'): talks = q
            elif q['do'] == 'quiet': talks = None
            elif q['do'] == 'say': said.append(q)
            elif q['do'] == 'gets': said.append(dict(c=q['c'], text=f'+ {q["n"]} x {w["reward"]["name"] if w.get("reward", {}).get("item") == q["item"] else _item(q["item"])}'))
        im = pictures[c].copy(); d = ImageDraw.Draw(im); line = lambda x, y, z, font, fill, anchor='lm': d.text((x, y), z, font=font, fill=fill, anchor=anchor, stroke_width=max(1, round(K)), stroke_fill=(0, 0, 0)); low = im.height - 8 * K
        if talks:
            if talks['do'] == 'asks' or talks['who'] == 'p' or not H:
                L = [talks['title'], *talks['options']] if talks['do'] == 'asks' else [talks.get('name', 'You'), talks['text']]; e = Image.new('RGB', (round(506 * K), round(129 * K)), (190, 176, 142)); q = ImageDraw.Draw(e); [q.text((e.width / 2, (22 + 20 * i) * K), z, font=big if not i else small, fill=(120, 0, 0) if not i else (0, 0, 0), anchor='mm') for i, z in enumerate(L)]
            else:
                S = H[talks['mood']]; n = (c - talks['c']) % max(1, sum(z for z, _ in S)); j = next(i for i in range(len(S)) if n < sum(z for z, _ in S[:i + 1])); key = talks['text'], talks['mood'], id(S[j][1])
                if key not in boxes: b_ = talk.box(S[j][1], talks['name'], talks['text'], 2); boxes[key] = b_.resize((round(506 * K), round(129 * K)), 1)
                e = boxes[key]
            im.paste(e, ((im.width - e.width) // 2, im.height - e.height - round(3 * K))); low -= 132 * K
        for i, q in enumerate([q for q in said if c - q['c'] < 200][-3:][::-1]): line(8 * K, low - 15 * i * K, q['text'], big, (255, 240, 150))
        if wide:
            o = Image.new('RGB', (im.width + wide, im.height), (24, 25, 29)); o.paste(im, (0, 0))
            if shown: e = W.picture(); e = e.resize((round(e.width * K), round(e.height * K)), 0 if K == int(K) else 1); o.paste(e, (im.width + 6, max(0, (im.height - e.height) // 2)))
            im = o
        ImageDraw.Draw(im).text((pictures[c].width - 6 * K, 12 * K), f'worked {how}', font=small, fill=(255, 255, 255), anchor='rm', stroke_width=1, stroke_fill=(0, 0, 0)); F_.append(im)
    out = Path(out or home.beside(export, f'work-{how}.mp4')); out.parent.mkdir(parents=True, exist_ok=True)
    if stills: out = out.with_suffix('.png'); stage.grid([F_[i:i + 2] for i in range(0, len(F_), 2)], out, gap=3)
    else: stage.film(F_, out, step); k = [min(range(len(ts)), key=lambda i: abs(ts[i] - q)) for q in moments(R, end)]; stage.grid([[F_[j] for j in k[i:i + 3]] for i in range(0, len(k), 3)], out.with_suffix('.png'), gap=3)
    print('film:' if not stills else 'picture:', out, f'({len(F_)} pictures, {end} cycles)' + ('' if stills else f'; {out.with_suffix(".png").name}: its moments')); return out


# ---------------------------------------------------------------- into a server
def adopt(export, dest, first=None, square=SQUARE):
    """-> work.json with numbers and places that are free in this server; everything written beside it."""
    from . import mapout
    from .export import INSTALL, ending
    from .codec import animlib as A
    export, dest, first = Path(export), Path(dest), {**FIRST, **(first or {})}; w = load(export); bad = lacks(w, export)
    if bad: raise SystemExit('work.json cannot be played yet:\n' + '\n'.join(f'  {p}: {q}' for p, q in bad))
    if dest.exists() and any(dest.iterdir()) and not (dest / 'work.json').exists(): raise SystemExit(f'{dest} is not empty and holds no work of ours: choose a new folder')
    shutil.rmtree(dest, ignore_errors=True); S = dest / 'server'; D = S / 'plugins/world/data'; [(D / n).mkdir(parents=True) for n in ('unified', 'works', 'unified-hud')]; (dest / 'merge').mkdir(); slug = re.sub(r'\W+', '_', w['name'].lower()).strip('_'); assets, defs, items, seen = [], {}, [], {}
    for f in sorted(export.rglob('merge/custom-definitions.json')):
        t = f.parents[1]
        if (t.parent / 'room.json').exists(): continue          # the whole room says once more what its pieces say
        assets += [(t / 'server/data/assets', a) for a in json.loads(f.read_text(encoding='utf8'))['assets']]; i = t / 'merge/custom-items.json'; items += [(t, r) for r in (json.loads(i.read_text(encoding='utf8')) if i.exists() else [])]
        for q in sorted((t / 'server/plugins/world/data/unified').glob('*.json')): defs[f'{slug}__{q.stem}'.replace('-', '_')] = json.loads(q.read_text(encoding='utf8'))
    room = _one(export, '*/room.json')
    if room and not any(d['kind'] == 'loc' for j in defs.values() for d in j['definitions']): raise SystemExit(f'{room.parent}: its pieces are not there: export the place again, with --states')
    M = {int(k) for _, r in items for k in r.get('models', {})}; old = {k: sorted({a['id'] for _, a in assets if a['kind'] == k}) for k in ('model', 'animation', 'graphic')}; old['model'] = sorted({*old['model'], *M}); old['item'] = sorted(r['id'] for _, r in items)
    for k in ('npc', 'loc'): old[k] = sorted({d['id'] for j in defs.values() for d in j['definitions'] if d['kind'] == k})
    N = {k: {v: first[k] + i for i, v in enumerate(L)} for k, L in old.items()}; to = lambda k, v: N[k].get(v, v) if isinstance(v, int) and not isinstance(v, bool) else v          # a number that is not ours is the game's and stays
    for src, a in assets:
        k = a['kind'], a['id']
        if k in seen and seen[k]['hash'] != a['hash']: raise SystemExit(f'{a["kind"]} {a["id"]} is two different things: {seen[k]["name"]} and {a["name"]}: export one of them again with a number of its own')
        if k in seen: continue
        seen[k] = a; p, q = src / a['file'], S / 'data/assets' / a['file']; q.parent.mkdir(parents=True, exist_ok=True); shutil.copytree(p, q, dirs_exist_ok=True) if p.is_dir() else shutil.copy(p, q)
    late = {a['animation'] for a in seen.values() if a['kind'] == 'graphic'}; from .encounter import _change
    for a in seen.values():
        if a['kind'] == 'animation' and a['id'] in late: _change(S / 'data/assets', a, lambda b: ending(b, True, False))
    r = w.get('reward') or {}          # its own clip puts it in the hand, as the game's smithing puts a hammer there: rung from the pack, one had shaken the sword one held
    if r.get('clip') and r.get('item') is not None:
        def held(b): q = A.decode_sequence(b); q.pop('ops', None); q['weapon'] = to('item', r['item']) + 512; return A.encode_sequence(q)
        for a in seen.values():
            if a['kind'] == 'animation' and a['id'] == w['clips'][r['clip']]['seq']: _change(S / 'data/assets', a, held)
    rows = [{**a, 'id': to(a['kind'], a['id']), 'name': a['name'] if a['name'].startswith(slug) else f'{slug}_{a["name"]}', **{q: to(q, a[q]) for q in ('model', 'animation') if q in a}} for a in seen.values()]; (dest / 'merge/custom-definitions.json').write_text(json.dumps(dict(assets=rows)), encoding='utf8'); deep = lambda v, k: [deep(q, k) for q in v] if isinstance(v, list) else to(k, v)
    T = w['thing']; verbs = {T['looks'][n]: next((s.get('verb') for s in w['stages'].values() if s['look'] == n and s.get('verb')), T.get('verb', 'Work-at')) for n in T['looks']}
    for n, j in defs.items():
        for d in j['definitions']:
            f = d['fields']
            if d['kind'] == 'loc' and d['id'] in verbs: f.update(name=T['name'], actions=[verbs[d['id']], None, None, None, None], isInteractive=1)
            if d['kind'] == 'npc' and w.get('person', {}).get('npc') == d['id']: f.update(name=w['person']['name'], actions=['Talk-to', None, None, None, None])
            d['id'] = to(d['kind'], d['id'])
            for q, v in f.items():
                if q in ('models', 'modelIds', 'chatheadModelIds'): f[q] = deep(v, 'model')
                elif q == 'seqId' or q.endswith('SeqId'): f[q] = to('animation', v)
        j.pop('pets', None); j['combat'] = {str(to('npc', int(i))): {q: to('animation', v) if q.endswith('Anim') else v for q, v in c.items()} for i, c in (j.get('combat') or {}).items()}; (D / 'unified' / f'{n}.json').write_text(json.dumps(j), encoding='utf8')
    out = []
    for t, r in items:
        r = json.loads(json.dumps(r)); mine = r['id'] == w.get('reward', {}).get('item'); r['id'] = to('item', r['id']); r['objType'] = {q: to('model', v) if 'odel' in q and v != -1 else v for q, v in r['objType'].items()}; r['models'] = {str(to('model', int(k))): v for k, v in r.get('models', {}).items()}; r['itemDef'] = {q: to('animation', v) if q.endswith('Anim') else v for q, v in r.get('itemDef', {}).items()}; h = t / 'server/data/models'
        if mine: r['objType']['name'] = w['reward'].get('name', r['objType']['name'])
        if mine and w['reward'].get('verb'): L = (r['objType'].get('inventoryActions') or []) + [None] * 5; L = L[:5]; k = next((i for i in (2, 3, 0) if not L[i]), 2); L[k] = w['reward']['verb']; r['objType']['inventoryActions'] = L
        h.exists() and shutil.copytree(h, S / 'data/models', dirs_exist_ok=True); out.append(r)
    if out: (dest / 'merge/custom-items.json').write_text(json.dumps(out), encoding='utf8')
    if w.get('window'):
        g, n = w['window']['group'], first['window']; f = _window(export, g); part = lambda v: {k: part(q) for k, q in v.items()} if isinstance(v, dict) else [part(q) for q in v] if isinstance(v, list) else n << 16 | v & 0xffff if isinstance(v, int) and not isinstance(v, bool) and v >> 16 == g else v
        j = json.loads((f.parent / f'{g}.json').read_text(encoding='utf8')); [c.update(modelId=to('model', c['modelId'])) for c in j['widgets'] if 'modelId' in c]; [c.update(groupId=n) for c in j['widgets']]; j['groupId'] = n
        (D / 'unified-hud' / f'{n}.json').write_text(json.dumps(part(j)), encoding='utf8'); (D / 'unified-hud' / f'{n}-states.json').write_text(json.dumps(part(json.loads(f.read_text(encoding='utf8')))), encoding='utf8'); w['window']['group'] = n; w['window']['items'] = {k: to('item', v) for k, v in w['window'].get('items', {}).items()}
    move = [0, 0]
    if room:
        j = json.loads(room.read_text(encoding='utf8')); [r.__setitem__(0, to('loc', r[0])) for r in j['rows']]; j['own'] = {k: to('loc', v) for k, v in j['own'].items()}; j['actors'] = [[to('npc', r[0]), *r[1:]] for r in j.get('actors', [])]; j['when'] = {}; (dest / 'room.json').write_text(json.dumps(j), encoding='utf8')
        X, Y = mapout.one_square(dest / 'room.json', square); m = mapout.Map(); m.stamp(dest / 'room.json', (X, Y)); w['squares'] = m.write(S / 'data/regions'); move = [X, Y]; me = to('npc', (w.get('person') or {}).get('npc')); w['stills'] = [[a, X + x, Y + y] for a, x, y, *_ in j['actors'] if a != me]
    go = lambda t: [t[0] + move[0], t[1] + move[1]]; T['at'] = go(T['at']); w['place']['arrive'] = go(w['place']['arrive']); T['looks'] = {n: to('loc', i) for n, i in T['looks'].items()}; w['clips'] = {n: {**c, 'seq': to('animation', c['seq'])} for n, c in w.get('clips', {}).items()}; w['graphics'] = {n: {**g, 'id': to('graphic', g['id'])} for n, g in w.get('graphics', {}).items()}
    if w.get('person'): P = w['person']; P.update(npc=to('npc', P['npc']), at=go(P['at']), face=go(P['face']))
    for _, a, how in acts(w):
        for k in ('needs', 'takes', 'gives'):
            if isinstance(a, dict) and not isinstance(how, str) and k in a: a[k]['item'] = to('item', a[k]['item'])
    if w.get('reward', {}).get('item') is not None: w['reward']['item'] = to('item', w['reward']['item'])
    w['key'] = slug; w['ids'] = {k: [min(q.values()), max(q.values())] for k, q in N.items() if q}; t = json.dumps(w, indent=1); (dest / 'work.json').write_text(t, encoding='utf8'); (D / 'works' / f'{slug}.json').write_text(t, encoding='utf8')
    [shutil.copy(KIT / 'extra' / n, S / 'plugins/world' / n) for n in ('Work.plugin.js',)]; a = _one(export, '**/UnifiedAssets.plugin.js'); a and shutil.copy(a, S / 'plugins/world' / a.name); (dest / 'install.cjs').write_text(INSTALL, encoding='utf8', newline='\n'); d = record(dest, w, 'right')
    if d['broke'] or d['unknown'] or d['stuck']: raise SystemExit(f'adopted, but against the stand-in: {d["broke"] or d["stuck"] or d["unknown"]}')
    return w


def main(a):
    from .options import split
    a, o = split(a, ('npc', 'seq', 'spot', 'model', 'object', 'item', 'window', 'square', 'out', 'stills', 'zoom'))
    if a and a[0] == 'hands': hands(a[1] if len(a) > 1 else 'smith'); return
    if len(a) < 2 or a[0] not in ('begin', 'check', 'film', 'adopt'): print(__doc__); return
    if a[0] == 'begin': begin(a[1]); return
    if a[0] == 'check': return check(a[1])
    if a[0] == 'film':
        if a[2:] and a[2] not in ('right', 'wrong'): raise SystemExit('work film EXPORT right|wrong')
        film(a[1], a[2] if a[2:] else 'right', o.get('out'), [int(q) for q in o['stills'].split(',')] if 'stills' in o else None, float(o.get('zoom', 1.5))); return
    w = adopt(a[1], a[2], {k: int(o[q]) for q, k in (('npc', 'npc'), ('seq', 'animation'), ('spot', 'graphic'), ('model', 'model'), ('object', 'loc'), ('item', 'item'), ('window', 'window')) if q in o}, tuple(int(q) for q in o['square'].split(',')) if 'square' in o else SQUARE)
    print(f"{w['name']}: ids {w['ids']}, squares {w.get('squares')}; the {w['thing']['name']} stands at {w['thing']['at']}, a visitor comes from {w['place']['arrive']}. `node {Path(a[2]) / 'install.cjs'} SERVER` puts it in")
