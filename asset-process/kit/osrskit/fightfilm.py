"""The whole fight as a film, made from an export and nothing else: python osrs.py encounter film EXPORT right|wrong [--below half] [--out x.mp4] [--stills 100,250,..] [--zoom 1.5] [--from 300 --to 1300] [--close .7] [--turn 100]

No script to write. The server's own plugin (kit/extra/Encounter.plugin.js) plays fight.json against a stand-in for a server (kit/extra/record_fight.cjs, needs node), with one visitor who answers every attack right or wrong,
and what it does is drawn: the boss in all his forms, his clips and steps, warnings, projectiles, the room's "when", the visitor's steps. Over it lie, as the game has them, hit splats, health bars, the prayer over the
visitor's head and the line he reads. What is wrong in the film is wrong in fight.json: a mark that lies beside what is struck, a prayer that comes too late, a change of form nobody sees."""
import json, math, re, subprocess
from collections import defaultdict
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from . import config, home, scenery, stage
from .asset import game, read_clip
from .codec import fxlib
from .model import Model
from .effects import real
from .overlay import Overlay

KIT = Path(__file__).resolve().parents[1]; SWING, WEARS = 390, '1127,1079,1333,11920'          # the visitor's blow, and what he wears
SLOTS = dict(idleSeqId=0, turnLeftSeqId=1, turnRightSeqId=2, walkSeqId=3, walkBackSeqId=4, walkLeftSeqId=5, walkRightSeqId=6, runSeqId=7)


def record(fight, how, half=False):
    """-> {'start': .., 'rows': [{'c': cycle, 'do': ..}]} of kit/extra/record_fight.cjs"""
    import shutil, tempfile
    if not shutil.which('node'): raise SystemExit('encounter film needs node (nodejs.org): it lets the server\'s own plugin play the fight')
    with tempfile.TemporaryDirectory() as t:
        f = Path(t) / 'fight.json'; f.write_text(json.dumps(fight), encoding='utf8'); p = subprocess.run(['node', str(KIT / 'extra/record_fight.cjs'), str(f), how, *(['half'] if half else [])], capture_output=True, text=True, encoding='utf8')
    if p.returncode or not p.stdout.startswith('{'): raise SystemExit('the fight cannot be played: ' + (p.stderr or p.stdout)[-1500:])
    return json.loads(p.stdout)


class Things:
    """Everything an export holds, by the numbers fight.json uses, put into an overlay when it is asked for."""
    def __init__(self, export):
        self.o = Overlay(); self.defs, self.home, self.clip, self.spot = {}, {}, {}, {}; self._seq, self._npc, self._loc, self._spot = {}, {}, {}, {}; self.lair = None
        for f in sorted(Path(export).rglob('merge/custom-definitions.json')):
            p = f.parents[2]
            if (p / 'room.json').exists(): self.lair = p; continue          # its pieces have exports of their own below it
            rows = json.loads(f.read_text(encoding='utf8'))['assets']; clips = sorted((q.name for q in (p / 'game/clips').glob('*') if q.is_dir()), key=len, reverse=True) if (p / 'game/clips').exists() else []; parts = sorted((q.stem for q in (p / 'game').glob('*.bin')), key=len, reverse=True)
            for a in rows:
                own = re.sub(r'_(90|180|270)$', '', a['name']) if a['kind'] == 'graphic' else a['name']; mine = lambda L: next((n for n in L if own.endswith('_' + n) or own == n), None)          # `export --turned` writes the same part four times
                if a['kind'] == 'animation' and mine(clips): self.clip[a['id']] = p / 'game/clips' / mine(clips)
                if a['kind'] == 'graphic' and mine(parts): self.spot[a['id']] = p / 'game' / f'{mine(parts)}.bin', a['animation'], fxlib.decode_spot((p / 'tsps/server/data/assets' / a['file'] / 'spotanim.dat').read_bytes())
            for q in (p / 'tsps/server/plugins/world/data/unified').glob('*.json'):
                j = json.loads(q.read_text(encoding='utf8'))
                for r in j.get('sampled', []):
                    for r in r if isinstance(r, list) else [r]:          # a weighted clip goes to that server as poses; here it is drawn as it was made
                        n = next((n for n in clips if str(r.get('name', '')).endswith('_' + n)), None); n and self.clip.setdefault(int(r['id']), p / 'game/clips' / n)
                for d in j['definitions']: self.defs[d['kind'], d['id']] = d['fields']; self.home[d['kind'], d['id']] = p
        self.slow = {}
        if self.lair is None: self.lair = next((p.parent for p in Path(export).rglob('room.json')), None)

    def stretch(self, f):
        """The clips and graphics that fight.json plays slower ("stretch"), slowed as `adopt` slows them."""
        for n, long in f.get('stretch', {}).items():
            i = f['boss']['clips'][n]['seq'] if n in f['boss']['clips'] else self.spot.get(f['graphics'].get(n, {}).get('id'), (0, None))[1]
            if i in self.clip: self.slow[i] = long

    def _slowed(self, i):
        import shutil, tempfile
        from .encounter import _slow
        if i in self.slow:
            self._tmp = getattr(self, '_tmp', None) or tempfile.TemporaryDirectory(prefix='slow_', dir=config.path('scratch')); t = Path(self._tmp.name) / str(i); shutil.copytree(self.clip[i], t); (t / 'seq.dat').write_bytes(_slow((t / 'seq.dat').read_bytes(), self.slow.pop(i))); self.clip[i] = t
        return self.clip[i]

    def seq(self, i):
        if i in (None, -1): return -1
        if i not in self.clip: return i          # the game's own
        if i not in self._seq: self.o._n['seq'] += 1; self._seq[i] = self.o.sequence(self.o._n['seq'] - 1, self._slowed(i))
        return self._seq[i]

    def long(self, i): return sum(read_clip(self._slowed(i) if i in self.clip else i)['lengths']) or 60

    def npc(self, i):
        if i not in self._npc:
            if ('npc', i) not in self.defs: self._npc[i] = i
            else:
                f = self.defs['npc', i]; an = [-1] * 15
                for k, n in SLOTS.items(): an[n] = self.seq(f.get(k, -1))
                self._npc[i] = self.o.npc(dict(name=f['name'] or '', size=f['size'], scale=[f.get('widthScale', 128), f.get('heightScale', 128)], ambient=f.get('ambient', 0), contrast=f.get('contrast', 0), recolor=[], animations=an, models=[None]), {0: (self.home['npc', i] / 'game/model.bin').read_bytes()})
        return self._npc[i]

    def high(self, i):
        """How high he stands, in units."""
        if ('npc', i) not in self.defs: return 200
        m = Model.load(self.home['npc', i] / 'game/model.bin'); return 200. if not m.solid().any() else float(np.ptp(m.V[np.unique(m.F[m.solid()]), 1])) * self.defs['npc', i].get('heightScale', 128) / 128

    def loc(self, i):
        if i not in self._loc:
            if ('loc', i) not in self.defs: self._loc[i] = i
            else:
                f, b = self.defs['loc', i], (self.home['loc', i] / 'game/model.bin').read_bytes(); n = len(f['types'])
                d = dict(name=f['name'] or '', models=[self.o.model(b)] * n, shapes=None if f['types'] == [10] else f['types'], size=[f['sizeX'], f['sizeY']], ambient=f.get('ambient', 0), contrast=round(f.get('contrast', 0) / 25), solid=True, merge_normals=f.get('mergeNormals', False), interactive=0, random_start=False)
                if f.get('seqId', -1) != -1: d['anim'] = self.seq(f['seqId'])
                for k, q in dict(decorDisplacement='decor', contouredGround='contour').items():
                    if k in f: d[q] = f[k]
                if 'offsetX' in f: d['offset'] = [f['offsetX'], f['offsetHeight'], f['offsetY']]
                self._loc[i] = self.o.object(d)
        return self._loc[i]

    def twin(self, i, shape):
        """The film's client swaps only pieces of an overlay: the game's own grass, a flower, a bush that gives way in a fight stands there as a copy of itself. i None: nothing stands there yet (a piece without a face)."""
        if ('twin', i, shape) not in self._loc:
            if i is None: m, d = Model.new([(0, 0, 0), (2, 0, 0), (0, 0, 2)], [[0, 1, 2]], [0], [0, 0, 0], alpha=[255]), dict(name='', size=[1, 1])
            else:
                o = game().obj(i); s = o.get('shapes'); m = Model.combine([game().model(k) for k in (o['models'] if not s else [o['models'][s.index(shape) if shape in s else 0]])]).recolour(o.get('recolor') or []); z = o.get('scale') or [128] * 3
                if list(z) != [128] * 3: m.d['vertices'] = [[int(a * b / 128) for a, b in zip(v, z)] for v in m.d['vertices']]
                d = dict(name=o['name'] or '', size=o['size'], ambient=o.get('ambient') or 0, contrast=o.get('contrast') or 0)
            self._loc['twin', i, shape] = self.o.object({**dict(ambient=0, contrast=0), **d, 'shapes': None if shape == 10 else [shape], 'solid': False, 'merge_normals': False, 'interactive': 0, 'random_start': False}, [m.encode()])
        return self._loc['twin', i, shape]

    def fx(self, i):
        """-> (spot id, how long it plays)"""
        if i not in self._spot:
            if i not in self.spot: self._spot[i] = i, real(i)[1]          # the game's own
            else: m, q, d = self.spot[i]; self._spot[i] = self.o.spot(dict(sequence=self.seq(q), ambient=d['ambient'], contrast=d['contrast'], scale=d['scale'], rotation=d['rotation']), m.read_bytes()), self.long(q)
        return self._spot[i]


def load(export, add=None):
    """fight.json with the room's own "when" in it, as `adopt` would put it there. -> (fight, room.json or None, the maker's own origin)"""
    from . import encounter, mapout
    f = encounter.load(export, add); bad = encounter.lacks(f)
    if bad: raise SystemExit('fight.json cannot be played yet (encounter check):\n' + '\n'.join(f'  {p}: {w}' for p, w in bad))
    room = next(iter(sorted(Path(export).glob('*/room.json'))), None); at = json.loads((Path(export) / 'map.json').read_text(encoding='utf8'))['origin'] if (Path(export) / 'map.json').exists() else [0, 0]
    if room: f['when'] = {**mapout.swaps(room, at), **f.get('when', {})}          # as `adopt` does: what the fight says of a moment goes before what the lair says of it
    for n, long in f.get('stretch', {}).items():
        if n in f['boss']['clips']: f['boss']['clips'][n]['cycles'] = long
    return f, json.loads(room.read_text(encoding='utf8')) if room else None, at


def looking(R, every=6):
    """[(who, cycle, angle)]: whoever is told to look at somebody goes on looking. The client forgets it while he walks (which takes longer than the server's ticks when he has to turn round) and while a clip plays, so a film
    says it again and again; without it a boss stood with his back to the visitor for whole attacks."""
    out = []
    for q in 'np':
        mine = [r for r in R if r.get('who') == q and r['do'] in ('step', 'face')]
        for r, z in zip(mine, [*mine[1:], dict(c=R[-1]['c'])]): out += [(q, c, r['angle']) for c in range(r['c'] + every, z['c'], every)] if r['do'] == 'face' else []
    return out


def swappable(T, rows, was, R, at, X0, Y0):
    """Every place where a thing will change during the fight holds something the film can change: a piece of the maker's own as it is, a piece of the game as its twin, and where nothing stands a blank."""
    todo = {(r['at'][0] - at[0], r['at'][1] - at[1], r['shape']) for r in R if r['do'] in ('thing', 'gone')}; out = []
    for q, r in zip(rows, was):
        k = (r[1], r[2], r[3])
        if k in todo and not (len(r) > 5 and r[5]): todo.discard(k); out.append(q if ('loc', r[0]) in T.defs else (T.twin(r[0], r[3]), *q[1:]))
        else: out.append(q)
    return out + [(T.twin(None, s), X0 + x, Y0 + y, s, 0) for x, y, s in sorted(todo)]


def scene(T, f, room, at, rec, form, wears=WEARS):
    """The whole fight in one scene, played by one form of him (a creature's model cannot be changed in it). -> (scene, x, y of the map's 0,0)"""
    R = rec['rows']; lines = []; free = defaultdict(list); add = lines.append; npc = None if form is None else T.npc(form); X0 = Y0 = None
    P = lambda q: (X0 + q[0] - at[0], Y0 + q[1] - at[1]); who = dict(n='n1', p='p1')
    fx = {r['spot']: T.fx(r['spot']) for r in R if 'spot' in r}; things = {r['id']: T.loc(r['id']) for r in R if 'id' in r and r['do'] in ('thing', 'gone')}; seqs = {r['seq']: T.seq(r['seq']) for r in R if r['do'] == 'anim' and r['seq'] != 'strike'}; folk = {n: T.npc(q['npc']) for n, q in f.get('others', {}).items()}
    if room:
        w, h = room['room']; low, up = ({(t[0], t[1]): t[2] for t in room['tiles'] if (len(t) > 3 and t[3] == 1) == k} for k in (False, True)); G = scenery.Land(T.o, lambda x, y: low.get((x, y)), (w, h), upper=lambda x, y: up.get((x, y))); X0, Y0 = G.x, G.y
        G.rows = [(scenery.Upper(T.loc(r[0])) if len(r) > 5 and r[5] else T.loc(r[0]), X0 + r[1], Y0 + r[2], r[3], r[4]) for r in room['rows']]; G.rows = swappable(T, G.rows, room['rows'], R, at, X0, Y0); still = [(T.npc(a[0]), a[1], a[2], a[3]) for a in room.get('actors', [])]; s = G.scene((w, h))
    else: still = []; s = stage.Scene(T.o.build(), 'arena'); s.home = s.at; b = f['place']['spawn']; X0, Y0 = s.at[0] - b[0] + at[0], s.at[1] - b[1] + at[1]
    start = {q: next((r['angle'] for r in R if r['do'] == 'face' and r['who'] == q), 0) for q in 'np'}; plays = {q: ''.join(f" seq={SWING if r['seq'] == 'strike' else seqs[r['seq']]}@{r['c']}" for r in R if r['do'] == 'anim' and r['who'] == q and r['seq'] != -1) for q in 'np'}
    cast = {'o:' + n: dict(q, k=i + 2) for i, (n, q) in enumerate(f.get('others', {}).items())}; who.update({n: f"n{q['k']}" for n, q in cast.items()})
    act = lambda q: ''.join(f" seq={seqs[r['seq']]}@{r['c']}" for r in R if r['do'] == 'anim' and r['who'] == q and r['seq'] != -1)
    if npc is not None: add('npc {} {} {} {}'.format(npc, *P(rec['start']['boss']), start['n']) + plays['n'])
    [add('npc {} {} {} {}'.format(folk[n[2:]], *P(q['at']), next((r['angle'] for r in R if r['do'] == 'face' and r['who'] == n), 0)) + act(n)) for n, q in cast.items()]; add('player {} {} 0 {} {} stand=808 walk=819 run=824'.format(*P(rec['start']['player']), start['p'], wears) + plays['p'])
    for i, x, y, turn in still: add(f'npc {i} {X0 + x} {Y0 + y} {512 * turn}')
    gone = [(r['c'], tuple(r['at']), r['shape'], r['id']) for r in R if r['do'] == 'gone']
    [add(f'face {who[q]} {angle} {c}') for q, c, angle in looking(R) if npc is not None or q == 'p']
    for r in R:
        c = r['c']
        if r['do'] == 'step': add('walk {} {} {} {} {}'.format(who[r['who']], *P(r['at']), c, r['speed']))
        elif r['do'] == 'face' and c and r['who'] in who: add(f"face {who[r['who']]} {r['angle']} {c}")
        elif r['do'] == 'spot': add('spot {} {} {} {} {}'.format(fx[r['spot']][0], *P(r['at']), r['height'], c))
        elif r['do'] == 'on':          # each in a slot of its own, and no slot twice: the second takes the first away even before either has begun, so a mark on him was seen once a fight, the last time
            i, long = fx[r['spot']]; L = free[r['who']]; k = len(L); L.append(c + long); add(f"aspot {who[r['who']]} {i} {r['height']} {c} {k}")
        elif r['do'] == 'throw': add('proj {} {},{} p1 {} {} {} {} {} 0'.format(fx[r['spot']][0], *P(r['at']), r['up'], r['to_up'], c, c + r['flight'], r['slope']))
        elif r['do'] == 'thing': end = min((g[0] for g in gone if g[1:] == (tuple(r['at']), r['shape'], r['id']) and g[0] > c), default='-'); add('loc {} {} {} {} {} {} {} sync'.format(things[r['id']], *P(r['at']), r['shape'], r['turn'], c, end))
    s.lines += lines; return s, X0 - at[0], Y0 - at[1]


class Eye:
    """The camera, and where a point of the world lies in its picture."""
    def __init__(self, x, y, yaw, pitch, dist, zoom, up=60, canvas=(512, 334)):
        self.x, self.y, self.up, self.zoom, self.canvas = x, y, up, zoom, canvas; a = pitch * math.tau / 2048; self.yaw, self.flat, self.high = yaw, dist * math.cos(a), dist * math.sin(a)

    def line(self): return [f'cam={self.x:.3f},{self.y:.3f},{8 * self.yaw},{self.flat:.4f},{self.high:.4f},{self.up}', f'focal={256 * self.zoom:g}', f'size={round(self.canvas[0] * self.zoom)},{round(self.canvas[1] * self.zoom)}']

    def at(self, x, y, up):
        """Tiles and units -> pixels."""
        t = self.yaw * math.tau / 2048; f = np.array((-math.sin(t), math.cos(t), 0)); eye = np.array((self.x * 128, self.y * 128, self.up)) - f * self.flat + (0, 0, self.high); look = np.array((self.x * 128, self.y * 128, self.up)) - eye; look /= np.linalg.norm(look); side = np.array((math.cos(t), math.sin(t), 0)); top = np.cross(side, look)
        q = np.array((x * 128, y * 128, up)) - eye; z = q @ look; k = 256 * self.zoom / max(z, 1); return self.canvas[0] * self.zoom / 2 + k * (q @ side), self.canvas[1] * self.zoom / 2 - k * (q @ top)


def track(rec, who, size):
    """Where the middle of somebody is at a cycle, in tiles; a step takes the 30 cycles after it is sent (15 at a run)."""
    q = [(0, rec['start']['boss' if who == 'n' else 'player'])] + [(r['c'], r['at']) for r in rec['rows'] if r['do'] == 'step' and r['who'] == who]; K = [(0, *q[0][1])]
    for (_, a), (c, b) in zip(q, q[1:]): t = max(c, K[-1][0]); K += [(t, *a), (t + 30, *b)]
    T, X, Y = (np.array(v, float) for v in zip(*K)); return lambda c: (np.interp(c, T, X) + size / 2, np.interp(c, T, Y) + size / 2)


def _icons():
    """The game's own splats and prayers; without its pictures plain ones."""
    try:
        from .ui import cache
        def cut(i, k=0): s = cache().sprite(i); a = s.rgb(k); f = s.frames[k]; im = Image.new('RGBA', (s.width, s.height)); im.paste(Image.fromarray(np.dstack([a >> 16 & 255, a >> 8 & 255, a & 255, np.where(a != 0, 255, 0)]).astype(np.uint8), 'RGBA'), (f['x'], f['y'])); return im
        return dict(none=cut(1358), hurt=cut(1359), melee=cut(440, 0), missiles=cut(440, 1), magic=cut(440, 2))
    except (Exception, SystemExit):
        def dot(c): im = Image.new('RGBA', (25, 25)); ImageDraw.Draw(im).ellipse((1, 1, 23, 23), fill=c); return im
        return dict(none=dot((40, 70, 190, 255)), hurt=dot((170, 10, 10, 255)), melee=dot((200, 190, 170, 255)), missiles=dot((90, 160, 70, 255)), magic=dot((220, 160, 40, 255)))


def _font(n, bold=True):
    for p in (('arialbd.ttf', 'DejaVuSans-Bold.ttf') if bold else ('arial.ttf', 'DejaVuSans.ttf')):
        try: return ImageFont.truetype(p, n)
        except OSError: pass
    return ImageFont.load_default(n)


class OwnBar:
    """The bar of our own that fight.json names ("bar", kit/extra/EncounterScreens.plugin.js), drawn over the film as the server drives it: his health, and the look that belongs to the blows that have landed. It is looked for beside the export: a folder with an interface.json of that group."""
    def __init__(self, export, f, rec):
        from . import ui; self.ui, b = ui, f['bar']; folder = next((p.parent for q in (Path(export), Path(export).resolve().parent) for p in sorted(q.glob('*/interface.json')) if json.loads(p.read_text(encoding='utf8'))['group'] == b['group']), None); self.at = None
        if folder is None: print(f"no interface of group {b['group']} beside the export: the film has the plain bar"); return
        a = ui.Interface(folder); self.parts = a.states[next(iter(a.states))]; self.names = a.ui['names']; self.b, self.most = b, f['boss']['hitpoints']; self.pic = {}; C, O, i = b.get('count') or [], f['order'], -1; self.at = [(0, C[0] if C else None)]
        for r in rec['rows']:
            if r['do'] == 'attack' and C: i = next((i + k) % len(O) for k in range(1, len(O) + 1) if O[(i + k) % len(O)] == r['name']); n = i + 1; hit = min((q['tick'] for q in f['attacks'][r['name']]['timeline'] if q['do'] == 'damage'), default=0); n == len(O) and self.at.append((r['c'], C[-1])); self.at.append((r['c'] + 30 * hit + 8, C[min(n % len(O), len(C) - 1)]))
        dead = next((r['c'] for r in rec['rows'] if r['do'] == 'anim' and r['seq'] == f['boss']['clips'][f['boss']['death']]['seq']), None)
        if dead is not None and b.get('dead'): self.at.append((dead + 150, b['dead']))
    def draw(self, im, c, hp):
        look = next(n for t, n in reversed(self.at) if t <= c); key = look, hp
        if key not in self.pic:
            fill, wide = self.b['fill']; looks = {self.names[n] for n in [*(self.b.get('count') or []), (self.b.get('burst') or [None])[0], self.b.get('dead')] if n}; P = []
            for w in self.parts:
                w = {**self.ui.ifcodec.DEFAULTS, **w}; n = w['file']
                if n in looks: w['hidden'] = n != self.names[look]
                if n == self.names[fill]: w['raw_position'] = [round(wide * max(0, hp) / self.most) - wide, *w['raw_position'][1:]]
                if self.b.get('text') and n == self.names[self.b['text']]: w['text'] = f'{max(0, hp)} / {self.most}'
                P.append(w)
            s = self.ui.Scene(P); px = s.draw(np.zeros((334, 512, 3), np.uint8)); ink = s.ink(); self.pic[key] = Image.fromarray(np.dstack([px, ink * 255]).astype(np.uint8), 'RGBA').resize((im.width, round(334 * im.width / 512)), 0)
        im.paste(self.pic[key], (0, 0), self.pic[key]); return im


class Talk:
    """The chat box while somebody is told something: head, name, line and "Click here to continue", as the game draws them (osrskit/talk.py)."""
    YOU = 1577          # whose head stands for the visitor's: the server draws their own
    def __init__(self, T, f, rec, zoom):
        from . import talk; self.talk, self.k = talk, max(1, round(zoom)); self.zoom = zoom; self.rows = [r for r in rec['rows'] if r['do'] == 'box']; self.pic, self.head = {}, {}; self.T = T
    def model(self, r):
        n = r.get('npc') if r['by'] == 'npc' else self.YOU; home = self.T.home.get(('npc', n))
        if home is None: return self.talk.head(n)[0]
        d = json.loads((home / 'made_from.json').read_text(encoding='utf8')); return self.talk.head(str((home / d['folder']).resolve()))[0]
    def at(self, c):
        r = next((r for r in reversed(self.rows) if r['c'] <= c), None)
        if r is None or 'by' not in r: return None
        mood = r.get('mood') or 589; key = r.get('npc'), mood; S = self.talk.steps(mood)
        if key not in self.head: L = {k: l for _, k, l in S}; self.head[key] = dict(zip(L, self.talk.draw([(self.model(r), list(L.values()))], self.k)[0]))
        t = (c - r['c']) % sum(n for n, _, _ in S)
        for n, k, _ in S:
            if t < n: break
            t -= n
        q = r['c'], k
        if q not in self.pic: self.pic[q] = self.talk.box(self.head[key][k], r.get('name') or 'You', r['text'], self.k).resize((round(506 * self.zoom), round(129 * self.zoom)), 1)
        return self.pic[q]


class Paint:
    def __init__(self, f, rec, zoom, high, T=None):
        self.own = None; self.talk = Talk(T, f, rec, zoom) if T and any(r['do'] == 'box' for r in rec['rows']) else None; self.over = [r for r in rec['rows'] if r['do'] == 'over']; self.tall = {n: T.high(q['npc']) for n, q in f.get('others', {}).items()} if T else {}
        R = rec['rows']; self.f, self.rec, self.zoom, self.high = f, rec, zoom, high; self.pic = {k: im.resize((round(im.width * max(1, zoom)),) * 2, 0) for k, im in _icons().items()}; k = max(1, zoom); self.big, self.small = _font(round(13 * k)), _font(round(11 * k)); self.k = k
        self.hits = [r for r in R if r['do'] == 'hit']; self.pray = [r for r in R if r['do'] == 'pray']; self.says = [r for r in R if r['do'] == 'say']; self.boss, self.man = track(rec, 'n', f['boss']['size']), track(rec, 'p', 1); self.left = [(r['c'], r['left']) for r in R if r['do'] in ('hit', 'health') and r['who'] == 'n']

    def draw(self, im, eye, c, ox, oy, form):
        d = ImageDraw.Draw(im); k = self.k; bar = lambda x, y, w, h, s: (d.rectangle((x - w / 2 - 1, y - 1, x + w / 2 + 1, y + h + 1), fill=(0, 0, 0)), d.rectangle((x - w / 2, y, x + w / 2, y + h), fill=(190, 0, 0)), s > 0 and d.rectangle((x - w / 2, y, x - w / 2 + w * min(1, s), y + h), fill=(0, 190, 20)))
        text = lambda x, y, t, font, fill, anchor: d.text((x, y), t, font=font, fill=fill, anchor=anchor, stroke_width=max(1, round(k)), stroke_fill=(0, 0, 0)); whole = self.f['boss']['hitpoints']; now = next((v for t, v in reversed(self.left) if t <= c), whole)
        for who, at, high, w, full in (('n', self.boss, self.high[form], 60, whole), ('p', self.man, 200, 30, 99)):
            x, y = at(c); struck = [r for r in self.hits if r['who'] == who and 0 <= c - r['c'] < 180]
            if struck: px, py = eye.at(ox + x, oy + y, high + 30); bar(px, max(py, 30 * k), w * k, 5 * k, struck[-1]['left'] / full)
            for i, r in enumerate([r for r in struck if c - r['c'] < 50][-3:]):          # beside one another, as the client lays them
                px, py = eye.at(ox + x, oy + y, high / 2); pic = self.pic['hurt' if r['damage'] else 'none']; px += (0, -26, 26)[i] * k; im.paste(pic, (round(px - pic.width / 2), round(py - pic.height / 2)), pic); d.text((px - k, py - k), str(r['damage']), font=self.small, fill=(255, 255, 255), anchor='mm', stroke_width=1, stroke_fill=(0, 0, 0))
        on = next((r['name'] for r in reversed(self.pray) if r['c'] <= c), None)
        if on: px, py = eye.at(ox + self.man(c)[0], oy + self.man(c)[1], 250); pic = self.pic[on]; im.paste(pic, (round(px - pic.width / 2), round(py - pic.height)), pic)
        for w in {r['who'] for r in self.over}:          # a line over somebody's head, for the 150 cycles the client keeps it
            r = next((r for r in reversed(self.over) if r['who'] == w and 0 <= c - r['c'] < 150), None)
            if r: q = self.f.get('others', {}).get(w[2:]); (x, y), up = ((q['at'][0] + .5, q['at'][1] + .5), self.tall[w[2:]]) if q else (self.boss(c), self.high[form]); px, py = eye.at(ox + x, oy + y, up + 20); half = d.textlength(r['text'], font=self.big) / 2; text(min(max(px, half + 4), im.width - half - 4), max(py, 34 * k), r['text'], self.big, (255, 255, 0), 'mm')
        chat = self.talk and self.talk.at(c)
        if chat: im.paste(chat, (3, im.height - chat.height - 3)); return im
        if self.own and self.own.at: self.own.draw(im, c, now); d = ImageDraw.Draw(im)
        else: bar(im.width / 2, 8 * k, 180 * k, 13 * k, now / whole); text(im.width / 2, 14.5 * k, f"{self.f['name']}  {max(0, now)} / {whole}", self.small, (255, 255, 255), 'mm')
        for i, r in enumerate([r for r in self.says if 0 <= c - r['c'] < 150][-3:][::-1]): text(8 * k, im.height - (10 + 15 * i) * k, r['text'], self.big, (255, 90, 60) if r['tell'] else (255, 240, 150), 'lm')
        text(im.width - 6 * k, 14.5 * k, f"answered {self.rec['how']}", self.small, (255, 255, 255), 'rm'); return im


def moments(rec, forms, end):
    """The pictures that tell the fight: of every attack its first sign and its first blow (or the moment it goes past him), in each form; the change; the end."""
    R = rec['rows']; seen, k, now = set(), [], None; form = lambda c: sum(t <= c for t, _ in forms)
    for i, r in enumerate(R):
        if r['do'] == 'box' and 'by' in r: k.append(r['c'] + 50)
        if r['do'] == 'attack':
            now = r['name'], form(r['c'])
            if now not in seen: seen.add(now); k += [r['c'] + 60]
        if r['do'] == 'hit' and r['who'] == 'p' and now and (now, 'hit') not in seen: seen.add((now, 'hit')); k.append(r['c'] + 8)
    return k + [t + 45 for t, _ in forms[1:]] + [end - 60]


def film(export, how='right', half=False, out=None, stills=None, zoom=1.5, step=3, add=None, view=(100, 270), span=None, close=1.):
    f, room, at = load(export, add); rec = record(f, how, half); R = rec['rows']; end = R[-1]['c']; T = Things(export); T.stretch(f); size = f['boss']['size']; first = f['boss']['forms'][0]['npc']; forms = [(0, first)] + [(r['c'], r['npc']) for r in R if r['do'] == 'form']
    wear = lambda c: next(n for t, n in reversed(forms) if t <= c); ts = stills or list(range(*(span or (0, end)), step)); boss, man = track(rec, 'n', size), track(rec, 'p', 1); high = {n: T.high(n) for n in {n for _, n in forms}}
    far = max(1300, 780 + 150 * size, 1.7 * max(high.values()) + 800) * close; L = np.arange(0, end + 60, 6); raw = np.array([[.55 * b + .45 * m for b, m in zip(boss(c), man(c))] for c in L]); pad = np.pad(raw, ((12, 12), (0, 0)), 'edge'); soft = np.stack([np.convolve(pad[:, i], np.ones(25) / 25, 'valid') for i in (0, 1)], 1)          # it follows both, and never jerks
    eye = lambda c, ox, oy: Eye(ox + np.interp(c, L, soft[:, 0]), oy + np.interp(c, L, soft[:, 1]), view[0], view[1], far, zoom); draw = Paint(f, rec, zoom, high, T); draw.own = OwnBar(export, f, rec) if f.get('bar') else None; pictures = {}
    for n in dict.fromkeys(wear(c) for c in ts):
        s, ox, oy = scene(T, f, room, at, rec, n); mine = [c for c in ts if wear(c) == n]; E = {c: eye(c, ox, oy) for c in mine}
        for i in range(0, len(mine), 400):          # some hundred pictures at a time: memory
            s.shots = [(c, [c], E[c].line()) for c in mine[i:i + 400]]; r = scenery.run(s)
            for c in mine[i:i + 400]: pictures[c] = draw.draw(r[c][c], E[c], c, ox, oy, n)
    F = [pictures[c] for c in ts]; out = Path(out or home.beside(export, f'fight-{how}{"-below-half" if half else ""}.mp4')); out.parent.mkdir(parents=True, exist_ok=True)
    if stills: out = out.with_suffix('.png'); stage.grid([F[i:i + 3] for i in range(0, len(F), 3)], out, gap=3)
    else:
        stage.film(F, out, step); k = moments(rec, forms, end); k = sorted({min(ts, key=lambda c: abs(c - q)) for q in k}); k = [c for i, c in enumerate(k) if i + 1 == len(k) or k[i + 1] - c > 25]          # sign and blow at once: one picture
        stage.grid([[pictures[c] for c in k[i:i + 3]] for i in range(0, len(k), 3)], out.with_suffix('.png'), gap=3)
    if how == 'right':          # what the right answer did not save him from
        name = lambda c: next((r['name'] for r in reversed(R) if r['do'] == 'attack' and r['c'] <= c), '?')
        late = sorted({name(r['c']) for r in R if r['do'] == 'hit' and r['who'] == 'p' and r['damage'] > f['attacks'].get(name(r['c']), {}).get('answered', 0)}); late and print('answered right (two ticks after the sign) and struck all the same: ' + ', '.join(late) + '. Too quick to answer, or the mark does not lie where it strikes')
    print('film:' if not stills else 'picture:', out, f'({len(F)} pictures, {end} cycles)' + ('' if stills else f'; {out.with_suffix(".png").name}: its moments')); return out
