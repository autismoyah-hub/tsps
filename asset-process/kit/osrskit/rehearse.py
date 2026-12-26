"""A fight rehearsed before anybody meets it: what a live client has shown every time a boss came into one, found without a server.

    osrs.py encounter rehearse EXPORT [--add ADD.json] [--world SERVER] [--plugin FILE] [--json OUT.json]          half a minute to three

The plugin itself (extra/Encounter.plugin.js) plays fight.json against a stand-in that knows what bars the way (extra/rehearse.cjs):
  wrong      each attack, he on fourteen of his places, a visitor beside him, at his corner and farther off who does nothing: it must hurt
  right      from twenty-four of his places and up to 36 of theirs, running and walking, 0.8 and 1.3 seconds from the sign to the click: it must not; and for every place of his from the tile of the floor that is farthest from safety, which a maker's own count finds and "far off" did not (Old Leaven: 39 of 75)
  whole      six fights from beginning to end with somebody who moves round him: does he go on fighting, does he look at them, is a clip cut off
  place      tile by tile: after everybody left, after his death, woken again, and after they ran off while he got up
  steps      from every place of his to the next, as the server lets him; and the floor, whether one can get to it
  --world    his numbers and names against what is in that server already, and where there is room for them
EXPORT is a maker's folder with fight.json, or one that `adopt` made. A row says how often, and one place where it can be seen. It sees no picture: whether a sign READS and whether he is any good, it does not know (the edge of a mark it measures
on the mark's own mesh)."""
import json, re, subprocess, sys, tempfile
from collections import defaultdict
from pathlib import Path

# how bad: 3 the fight is broken there, 2 it is not fair or not as told, 1 look at it, 0 only to know
KIND = {
    'missing': (3, 'NOT SAID'), 'broke': (3, 'BROKE'), 'sleeps': (3, 'NEVER WAKES'), 'stands_still': (3, 'STOPS FIGHTING'), 'hits_nobody': (3, 'HITS NOBODY'), 'refused': (3, 'HIS STEP REFUSED'), 'shut_in': (3, 'SHUT IN'), 'number': (3, 'NUMBER TAKEN'), 'name': (3, 'NAME TAKEN'), 'led': (3, 'LED INTO IT'), 'lost': (2, 'GOES BACK TO SLEEP'),
    'no_death': (3, 'DEATH NOT SEEN'), 'stands_up': (1, 'DEAD STANDS UP'), 'edge': (1, 'STRUCK ON THE EDGE'), 'place': (3, 'PLACE NOT AS IT WAS'), 'other_thing': (3, 'OTHER THING THERE'), 'never_came': (3, 'NEVER COMES'), 'no_answer': (3, 'NO ANSWER HELPS'),
    'unfair': (2, 'HURT THOUGH RIGHT'), 'too_quick': (2, 'TOO QUICK FOR SOME'), 'goes_by': (2, 'GOES BY'), 'lie': (2, 'THE LINE LIES'), 'bars': (2, 'STILL BARRED'), 'refused_steps': (2, 'STEPS REFUSED'), 'cut_off': (2, 'CANNOT GET THERE'), 'in_things': (2, 'STANDS IN THINGS'), 'turned': (2, 'LOOKS AWAY'), 'flinch': (2, 'FLINCH CUTS IT'),
    'far_side': (2, 'THE FAR SIDE IS LATE'), 'far_walk': (0, 'FAR SIDE, WALKING'), 'walkers': (2, 'WALKERS ARE HIT'), 'plain': (1, 'AT ONCE'), 'slip': (1, 'NO ROOM FOR A SLIP'), 'few': (1, 'FROM A FEW PLACES'), 'out_of_reach': (1, 'SAFE FROM HIM'), 'left_out': (1, 'LEFT OUT'), 'behind': (1, 'CLICK FALLS ON HIM'), 'cut': (1, 'CLIP CUT OFF'), 'gap': (1, 'A PAUSE BEFORE IT'), 'mark_gone': (1, 'MARK GONE TOO SOON'), 'floor': (1, 'FLOOR UNDER THINGS'), 'place_turned': (1, 'COMES BACK TURNED'), 'floor_apart': (1, 'FLOOR OUT OF REACH'), 'unplayed': (1, 'NOBODY PLAYS IT'), 'slides': (1, 'SLIDES'),
    'drawn': (2, 'DRAWN AND STRUCK'), 'treads': (0, 'TREADS ON THINGS'), 'asks_nothing': (0, 'ASKS NOTHING'), 'harmless': (0, 'HARMLESS')}


def _read(p): return json.loads(Path(p).read_text(encoding='utf8'))


def filed(export, add=None):
    """(the fight as the plugin gets it, its folder of pieces): from a maker's folder, or from one that `adopt` made."""
    from . import encounter as E
    e = Path(export)
    if (e / 'encounter.json').exists(): f = _read(e / 'encounter.json'); return (E.fill(f, _read(add)) if add else f), e
    if e.is_file(): return _read(e), None
    f = E.load(e, add)
    for n, v in f.get('stretch', {}).items():
        if n in f.get('boss', {}).get('clips', {}): f['boss']['clips'][n]['cycles'] = E._long(v, f['boss']['clips'][n]['cycles'])
    return f, e


def world(f, folder):
    """What rehearse.cjs has to know of the place and the clips."""
    from .codec import animlib as A
    from . import encounter as E
    W = dict(d=f, closed=[], things=[], solid={}, spots={}, high=0, hold=120); room = next(iter(sorted(folder.glob('*/room.json')) + sorted(folder.glob('room.json'))), None) if folder else None
    if room:
        r = _read(room); own = {}; at = (0, 0)
        for q in [*room.parent.glob('tsps/server/plugins/world/data/unified/*.json'), *(folder / 'server/plugins/world/data/unified').glob('*.json')]: own.update({d['id']: d['fields'] for d in _read(q)['definitions'] if d['kind'] == 'loc'})
        if (folder / 'encounter.json').exists() and f.get('when'):          # an adopted place: how far it was moved, from the first thing both name
            a, b = next(((q, w) for k, L in r.get('when', {}).items() for q, w in zip(sorted(L), sorted(f['when'].get(k, []))) if q[1:3] == w[1:3]), (None, None)); at = (b[3] - a[3], b[4] - a[4]) if a else at
        def solid(i, shape):
            if i not in own:
                from .asset import game
                try: d = game().obj(i); return d['size'] if d.get('interact', 2) else None
                except Exception: return None
            q = own[i]; touched = (f.get('asleep') or {}).get('act', {}).get('on') == i; return (q.get('sizeX', 1), q.get('sizeY', 1)) if touched or q.get('clipType', 2) else None
        when = {**{k: [[*q[:3], q[3] + at[0], q[4] + at[1], *q[5:]] for q in L] for k, L in r.get('when', {}).items()}, **f.get('when', {})}; f['when'] = when; change = {(q[3], q[4], q[5]) for L in when.values() for q in L if not q[7]}
        closed = {(t[0] + at[0], t[1] + at[1]) for t in r.get('tiles', []) if t[2].get('block') and not any(t[3:])}
        for i, x, y, shape, turn, *plane in r['rows']:
            if plane and plane[0]: continue
            x, y = x + at[0], y + at[1]; z = solid(i, shape) if shape in (10, 11) else None
            if (x, y, shape) in change: W['things'].append([i, x, y, shape, turn]); z and W['solid'].__setitem__(i, list(z))
            elif z: w, h = z[::-1] if turn % 2 else z; closed |= {(x + a, y + b) for a in range(w) for b in range(h)}
        for L in when.values():
            for q in L:
                if q[5] in (10, 11):
                    for i in q[1:3]:
                        z = solid(i, q[5]) if i and i > 0 else None
                        if z: W['solid'][i] = list(z)
        W['closed'] = sorted(map(list, closed))
    if folder:
        G, seen = {}, {}
        for p in [*folder.glob('*/tsps/merge/custom-definitions.json'), *folder.glob('merge/custom-definitions.json')]:
            store = (p.parents[1] / 'server/data/assets')
            for a in _read(p)['assets']:
                if a['kind'] == 'graphic': G[a['id']] = a['animation']
                elif a['kind'] == 'animation' and (store / a['file'] / 'seq.dat').exists(): seen[a['id']] = sum(A.decode_sequence((store / a['file'] / 'seq.dat').read_bytes()).get('lengths') or [0])
        W['spots'] = {i: seen[s] for i, s in G.items() if s in seen}
        if not (folder / 'encounter.json').exists():
            for n, v in f.get('stretch', {}).items():
                for i in [q for k in {n, *(w['graphics'][n] for w in f['boss']['forms'] if n in w.get('graphics', {}))} for q in [f.get('graphics', {}).get(k, {}).get('id'), *f.get('graphics', {}).get(k, {}).get('turned', [])]]:
                    if i in W['spots']: W['spots'][i] = E._long(v, W['spots'][i])
        W['high'] = high(folder, f)
    return W


def pieces(folder):
    """{(kind, number): (row, its file)} of everything exported."""
    out = {}
    for p in [*folder.glob('*/tsps/merge/custom-definitions.json'), *folder.glob('merge/custom-definitions.json')]:
        for a in _read(p)['assets']: out[a['kind'], a['id']] = a, p.parents[1] / 'server/data/assets' / a['file']
    return out


def high(folder, f):
    """How many tiles of ground behind him his body hides from the south, at the camera one plays with (it looks down at about 40 degrees)."""
    from .model import Model
    P, me = pieces(folder), f['boss']['forms'][0]['npc']
    for p in [*folder.glob('*/tsps/server/plugins/world/data/unified/*.json'), *folder.glob('server/plugins/world/data/unified/*.json')]:
        for d in _read(p)['definitions']:
            if d['kind'] == 'npc' and d['id'] == me:
                V = [Model.decode(P['model', m][1].read_bytes()).V for m in d['fields'].get('modelIds', []) if ('model', m) in P]
                if V: return round((max(v[:, 1].max() for v in V) - min(v[:, 1].min() for v in V)) * d['fields'].get('heightScale', 128) / 128 / 128 * 1.2)
    return 0


def stored(d):
    """A clip as the server keeps it: its lengths, its frames in order and by number."""
    from .codec import animlib as A
    s = A.decode_sequence((d / 'seq.dat').read_bytes()); B = {int(q.stem.split('-')[1]): A.decode_base(q.read_bytes()) for q in d.glob('framemap-*.dat')}; fr = []
    for f_ in s['frames']: b = (d / f'frames/{f_ >> 16}-{f_ & 65535}.dat').read_bytes(); base = B[int.from_bytes(b[:2], 'big')]; fr.append((A.decode_frame(b, base), base))
    return dict(lengths=s['lengths'], frames=fr, at=dict(zip(s['frames'], fr)))


def drawn(f, folder, edges=None):
    """Rows for marks whose edge is not where the blow's edge is: the mark's own mesh, posed as it lies a moment before the blow, against the middle of every tile round it. A tile counts only when it lies between the two edges."""
    import numpy as np
    given = edges
    from .codec import animlib as A, fxlib
    from .model import Model
    P, rows, n = pieces(folder) if folder else {}, [], f['boss']['size']
    def measured(gid, cycle, stretch):
        a, spot = P['graphic', gid]; m = Model.decode(P['model', a['model']][1].read_bytes()); c = stored(P['animation', a['animation']][1]); t = cycle / stretch; k = 0
        while k < len(c['lengths']) - 1 and t >= c['lengths'][k]: t -= c['lengths'][k]; k += 1
        V = m.posed(*c['frames'][k]) * ((fxlib.decode_spot((spot / 'spotanim.dat').read_bytes()).get('scale') or [128, 128])[0] / 128 / 128); T = V[m.F]; T = T[(np.abs(T[:, :, 1]).max(1) < .6) & (np.abs((T[:, 1, 0] - T[:, 0, 0]) * (T[:, 2, 2] - T[:, 0, 2]) - (T[:, 1, 2] - T[:, 0, 2]) * (T[:, 2, 0] - T[:, 0, 0])) > .004)]          # what is shrunk to nothing, or stands up, is no edge
       
        if not len(T): return None
        w = np.linspace(0, 1, 9); Q = np.concatenate([(T[:, i] * (1 - q) + T[:, j] * q)[:, [0, 2]] for i, j in ((0, 1), (1, 2), (2, 0)) for q in w]); d = np.hypot(*Q.T); b = (np.arctan2(Q[:, 1], Q[:, 0]) / np.pi * 36 + 36).astype(int) % 72; lo, hi = np.full(72, np.inf), np.zeros(72); np.minimum.at(lo, b, d); np.maximum.at(hi, b, d); lo[lo < .8] = np.inf; return lo, hi          # an inner edge is one only round a hole
    edges = given or measured
    for name, a in f['attacks'].items():
        blow = [r for r in a['timeline'] if r['do'] == 'damage' and isinstance(r.get('where'), dict) and ({'within', 'beyond', 'square'} & set(r['where']) or 'outline' in r['where'])]
        if not blow: continue
        b = blow[0]; w = b['where']; own = w.get('square') or w.get('of') or 'boss'; best = None; rim, rim_of = [], None
        for r in a['timeline']:
            if r['do'] != 'graphic' or r['tick'] >= b['tick'] or isinstance(r['graphic'], list) or r['at'] in ('target', 'struck') or isinstance(r['at'], dict) and 'boss' not in r['at'] or (isinstance(r['at'], str) and r['at'] != 'boss') and own == 'boss' and 'outline' not in w: continue
            g = f['graphics'][next((w['graphics'][r['graphic']] for w in f['boss']['forms'] if f['attacks'][name].get('below', 1) < 1 and w['from'] < 1 and r['graphic'] in w.get('graphics', {})), r['graphic'])]['id']          # an attack of the second form only is drawn as that form draws it
            if not given and ('graphic', g) not in P: continue
            clip = given or P['animation', P['graphic', g][0]['animation']]; from .encounter import _long; old = 1 if given else sum(A.decode_sequence((clip[1] / 'seq.dat').read_bytes()).get('lengths') or [1]); new = _long(f['stretch'][r['graphic']], old) if r['graphic'] in f.get('stretch', {}) and not given and not (folder / 'encounter.json').exists() else old
            e = edges(g, (b['tick'] - r['tick']) * 30 - r.get('delay', 0) - 8, new / max(1, old))
            if e is None: continue
            half = n / 2; mid = (0, 0) if r['at'] == 'boss' or own != 'boss' or isinstance(r['at'], str) else (r['at']['boss'][0] + .5 - half, r['at']['boss'][1] + .5 - half); on_mark = own != 'boss' or 'outline' in w and w.get('of') != 'boss'
            def struck(x, y): return any(hit_(q['where'], x, y) for q in blow if q['tick'] == b['tick'] and (q['where'].get('square') or q['where'].get('of') or 'boss') == own)
            def hit_(w, x, y):          # x, y from the middle of him, or of the mark's tile
                if 'square' in w: return max(abs(x), abs(y)) <= w['tiles']
                if 'outline' in w: O = w['outline']; return all((c - p) * (y - q) - (d - q) * (x - p) >= 0 for (p, q), (c, d) in zip(O, O[1:] + O[:1]))
                d = float(np.hypot(x, y)); return ('within' not in w or d <= w['within']) and ('beyond' not in w or d > w['beyond'])
            off = .5 if not on_mark and n % 2 == 0 else 0; R = [(x + off, y + off) for x in range(-11, 12) for y in range(-11, 12) if on_mark or max(abs(x + off), abs(y + off)) > half]; lo, hi = e; votes = []
            for inside in (lambda d, k: d <= hi[k], lambda d, k: np.isfinite(lo[k]) and lo[k] - .05 <= d <= hi[k], lambda d, k: d > hi[k] > 0, lambda d, k: np.isfinite(lo[k]) and d >= lo[k]):
                bad = []
                for x, y in R:
                    d = float(np.hypot(x - mid[0], y - mid[1])); k = int(np.arctan2(y - mid[1], x - mid[0]) / np.pi * 36 + 36) % 72
                    if d > 8.3: continue
                    if bool(inside(d, k)) != struck(x, y) and min(abs(d - hi[k]), abs(d - lo[k]) if np.isfinite(lo[k]) else 9) > (.06 if struck(x, y) else .25): bad.append((x, y, struck(x, y)))          # a tile on the edge that is spared does nobody harm
                votes.append(bad)
            v = min(votes, key=len)
            if best is None or len(v) < len(best[0]): best = v, r['graphic'], len(R), on_mark; rim_of = r['graphic']; rim = [(x, y) for x, y in R for d, k in [(float(np.hypot(x - mid[0], y - mid[1])), int(np.arctan2(y - mid[1], x - mid[0]) / np.pi * 36 + 36) % 72)] if struck(x, y) and d < 8 and min(abs(d - hi[k]), abs(d - lo[k]) if np.isfinite(lo[k]) else 9) < .2]
        rim_ = [q for q in rim if best and rim_of == best[1]]
        if rim_ and not best[0]: rows.append(dict(kind='edge', attack=name, bad=len(rim_), of=best[2], say=f'tiles that are struck and lie on the very edge of what is drawn ({best[1]}): one stands half dry there. Spare them', at=f'{rim_[0][0]:g},{rim_[0][1]:g}'))
        if best and best[0] and len(best[0]) <= .01 * best[2] and not any(q[2] for q in best[0]): continue          # a handful that look struck and are safe do nobody harm
        if best and best[0] and len(best[0]) < .4 * best[2]:
            v, g, of, on_mark = best; hit = sum(q[2] for q in v); x, y, z = v[0]; rows.append(dict(kind='drawn', attack=name, bad=len(v), of=of, say=f'tiles between the edge that is drawn ({g}) and the edge that strikes: {hit} are struck and look safe, {len(v) - hit} look struck and are safe', at=f"{x:g},{y:g} from {'the mark' if on_mark else 'his middle'}"))
    return rows


# ------------------------------------------------------------------------------------------------ numbers and names
LAST = dict(npc=65535, loc=65535, animation=65535, graphic=65535, model=10 ** 7)


def taken(server):
    """{(kind, number): whose}, {(kind, name): number} of everything of ours in a server."""
    S = Path(server); S = S / 'server' if (S / 'server/plugins').is_dir() else S; N, names = {}, {}
    for f in (S / 'data/definitions/custom-definitions.json',):
        for a in _read(f).get('assets', []) if f.exists() else []: N[a['kind'], a['id']] = a.get('name', f.name); names[a['kind'], a.get('name')] = a['id']
    for f in sorted((S / 'plugins/world/data/unified').glob('*.json')):
        for d in _read(f)['definitions']: N[d['kind'], d['id']] = f.name
    return N, names


def _mine(f, folder):
    """[(kind, number, name)] of all this fight brings along."""
    out = []
    for p in [*folder.glob('*/tsps/merge/custom-definitions.json'), *folder.glob('merge/custom-definitions.json')]: out += [(a['kind'], a['id'], a['name']) for a in _read(p)['assets']]
    for p in [*folder.glob('*/tsps/server/plugins/world/data/unified/*.json'), *folder.glob('server/plugins/world/data/unified/*.json')]: out += [(d['kind'], d['id'], None) for d in _read(p)['definitions'] if d['kind'] in ('npc', 'loc')]
    return sorted(set(out), key=str)


def numbers(f, folder, server):
    """Rows for numbers and names that are taken; for a folder that is not adopted yet also a line that says where there is room."""
    from .encounter import FIRST
    N, names = taken(server); mine = _mine(f, folder); slug = re.sub(r'\W+', '_', f.get('name', '').lower()).strip('_'); rows, adopted = [], (folder / 'encounter.json').exists(); by = defaultdict(set)
    for k, i, _ in mine: by[k].add(i)
    theirs = lambda k, i: (k, i) in N and not (adopted and str(N[k, i]).startswith(slug))
    first = {k: 0 for k in by} if adopted else FIRST; plan = {k: {v: v if adopted else first[k] + n for n, v in enumerate(sorted(L))} for k, L in by.items() if k in LAST}
    for k, L in plan.items():
        hit = [i for i in L.values() if theirs(k, i)]; over = [i for i in L.values() if i >= LAST[k]]
        if hit: rows.append(dict(kind='number', attack='', bad=len(hit), of=len(L), say=f'{k} {min(hit)}{f" to {max(hit)}" if len(hit) > 1 else ""} belong{"s" if len(hit) == 1 else ""} to {N[k, hit[0]]}', at=None))
        if over: rows.append(dict(kind='number', attack='', bad=len(over), of=len(L), say=f'{k} from {LAST[k]} on: this client and server know none, and the server drops the file and every one after it', at=None))
    for k in ('animation', 'graphic', 'model'):
        L = [(n if n.startswith(slug) else f'{slug}_{n}', i) for q, i, n in mine if q == k and n]; twice = {n for n, _ in L if sum(m == n for m, _ in L) > 1}; hit = [n for n, i in L if (k, n) in names and not (adopted and names[k, n] == i)]
        if hit or twice: rows.append(dict(kind='name', attack='', bad=len(hit) or len(twice), of=len(L), say=f'{k} name {(hit or sorted(twice))[0]} is there already: with two of one name the server throws ALL its custom animations away', at=None))
    pets = lambda files: [(q['itemId'], q['petId'], f_.name) for f_ in files for q in _read(f_).get('pets') or []]; S = Path(server); S = S / 'server' if (S / 'server/plugins').is_dir() else S          # an adopted fight has no pet: a row left in it speaks of its maker's numbers
    if adopted:
        there = {i: w for i, _, w in pets(sorted((S / 'plugins/world/data/unified').glob('*.json')))}
        for i, n, w in pets(sorted((folder / 'server/plugins/world/data/unified').glob('*.json'))): rows.append(dict(kind='number', attack='', bad=1, of=1, say=f"{w} says that item {i} is the pet {n}" + (f'; it is one of {there[i]}' if i in there and not there[i].startswith(slug) else ': the fight brings no such item'), at=None))
    room = {}
    for k, L in plan.items():
        used = sorted(i for q, i in N if q == k); at = FIRST[k]; n = len(L)
        while any(at <= u < at + n for u in used): at = max(u for u in used if at <= u < at + n) + 1
        room[k] = at if at + n <= LAST[k] else None
        if room[k] is None:          # nothing behind: the first gap that is wide enough, from where the server takes ours
            low = dict(npc=50200, loc=63400, animation=50200, graphic=50200, model=1000000)[k]; edge = [low - 1, *[u for u in used if u >= low], LAST[k]]; room[k] = next((a + 1 for a, b in zip(edge, edge[1:]) if b - a - 1 >= n), None)
    flags = dict(npc='npc', animation='seq', graphic='spot', model='model', loc='object'); return rows, '' if adopted else 'room in that world: ' + ' '.join(f'--{flags[k]} {v}' if v is not None else f'(none for {len(plan[k])} {k}s)' for k, v in room.items()) + f"   ({', '.join(f'{len(L)} {k}' for k, L in plan.items())})"


# ------------------------------------------------------------------------------------------------ the table
def played(W, plugin=None):
    """What extra/rehearse.cjs found: rows."""
    with tempfile.TemporaryDirectory() as t:
        (Path(t) / 'w.json').write_text(json.dumps(W), encoding='utf8'); r = subprocess.run(['node', str(Path(__file__).resolve().parents[1] / 'extra/rehearse.cjs'), str(Path(t) / 'w.json'), *([str(plugin)] if plugin else [])], capture_output=True, text=True, encoding='utf8')
    if r.returncode or not r.stdout.strip(): raise SystemExit('rehearse.cjs: ' + r.stderr[-1500:])
    return json.loads(r.stdout)


def ordered(rows): return sorted(rows, key=lambda r: (-KIND[r['kind']][0], -r['bad'] / max(1, r['of']), r['kind'], str(r['attack'])))


def rehearse(export, add=None, server=None, plugin=None):
    """-> (rows, worst first; a line about numbers)"""
    from . import encounter as E
    f, folder = filed(export, add); bad = [] if folder is None or (Path(export) / 'encounter.json').exists() else E.lacks(f)
    if bad: rows = [dict(kind='missing', attack=p, bad=1, of=1, say=w, at=None) for p, w in bad]
    else: rows = played(world(f, folder), plugin) + [dict(kind='unplayed', attack=n, bad=1, of=1, say='nothing in the fight plays this clip', at=None) for n in E.idle_clips(f)] + (drawn(f, folder) if folder else [])
    more, room = numbers(f, folder, server) if server and folder else ([], ''); return ordered(rows + more), room


def table(name, rows, room=''):
    o = [f"{name}: " + (', '.join(f'{sum(KIND[r["kind"]][0] == k for r in rows)} {w}' for k, w in ((3, 'broken'), (2, 'not fair or not as told'), (1, 'to look at'), (0, 'to know'))) if rows else 'nothing found')]; was = None
    for r in rows:
        k, w = KIND[r['kind']]
        if k != was: o.append(('to know', 'LOOK AT IT', 'NOT FAIR, OR NOT AS TOLD', 'BROKEN')[k]); was = k
        often = '' if r['of'] == 1 and r['bad'] == 1 else f"{r['bad']} of {r['of']}"; o.append(f"  {w:<21}{r['attack'] or '':<16}{often:>13}  {r['say']}" + (f"   [{r['at']}]" if r.get('at') else ''))
    return '\n'.join([*o, *([room] if room else [])])


def main(a, o):
    rows, room = rehearse(a[1], o.get('add'), o.get('world'), o.get('plugin')); f, _ = filed(a[1], o.get('add')); print(table(f.get('name', a[1]), rows, room))
    if 'json' in o: Path(o['json']).write_text(json.dumps(rows, indent=1), encoding='utf8')
    return rows
