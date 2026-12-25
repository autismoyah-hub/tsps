"""The blind test for what is not a creature: worn sets, weapons, icons, people, talking heads, objects, rooms, lairs, effects, interfaces.

Every candidate, ours or real, is drawn ALONE in a picture of one fixed size and kept (scratch/cells), so a sheet is only pictures side by side, everybody stands in the
very same place, light, view and size, and a real one put where ours stood (--swap) differs from it in nothing but itself.

    look('worn', [26382, 26384, 26386])        the pictures of one candidate, as a list; who is a folder of ours or what KINDS says below
    sheet('worn', cast, OUT)                   four of them side by side with numbers
    deal(POOL, seeds, name)                    who stands beside ours and where, one line-up a seed: every real one as often as every other

kind     who (a real one)             what is shown
worn     [helm, body, legs]           a man and a woman, front and back; both walking; both heads. A set of ours that has a weapon too is shown without it
held     [weapon] or weapon           a man from the front, a woman from the back, in the weapon's own stand; the man walking. All in the same clothes ("wear" of ours)
icon     item                         the 36 x 32 inventory picture, x8 and x2 (of a set: --part head|body|legs|weapon)
person   npc                          standing, front and back; walking
pet      npc                          the same near by, and at play size beside a player
head     npc                          the talking head in the chat box: calm, sad, happy
thing    object                       from the front, from behind, and at play size beside a player
room     [x, y, plane]                moved into our field on our floor (lineup.field)
lair     [x, y, plane]                as it is, empty: the play camera and far out
fight    [x, y, plane, npc]           the same with its boss and a player
effect   spot id                      six moments of its own visible life, on one floor, with a player ("projectile": six moments of the flight)
panel    interface or {"bar": [..]}   over one and the same picture of the game, at 1.5 times play size"""
import hashlib, json, math, random
from pathlib import Path
import numpy as np
from PIL import Image
from . import config, stage
from .asset import Asset, game, read_clip
from .overlay import Overlay

SPOT = 'arena'
VERSION = 7          # of the pictures: another number, and all are drawn again


# ---------------------------------------------------------------- who stands beside whom
def deal(pool, seeds, name, n=4, swap=True):
    """[(seed, [three real ones], the place of ours, the real one that takes it in the control)]. Dealt like cards: the pool is used up before anyone comes twice, so no real one
    weighs more than another. pool: [who] or {family: [who, ..]}: two of one family never share a sheet."""
    fam = {json.dumps(w): f for f, W in pool.items() for w in W} if isinstance(pool, dict) else {}; P = [w for W in pool.values() for w in W] if fam else list(pool); f = lambda w: fam.get(json.dumps(w), json.dumps(w))
    if len({f(w) for w in P}) < n + bool(swap) - 1: raise SystemExit(f'{len(P)} real ones are too few for {n} on a sheet')
    R, C = random.Random(f'who {name}'), random.Random(f'control {name}'); deck, spare, out = [], [], []
    for s in seeds:
        pick = []
        while len(pick) < n - 1:
            i = next((i for i, w in enumerate(deck) if f(w) not in [f(q) for q in pick]), None)
            if i is None: deck += R.sample(P, len(P)); continue
            pick.append(deck.pop(i))
        c = None
        while swap and c is None:
            i = next((i for i, w in enumerate(spare) if f(w) not in [f(q) for q in pick]), None)
            if i is None: spare += C.sample(P, len(P)); continue
            c = spare.pop(i)
        out.append((s, pick, random.Random(f'place {name} {s}').randrange(n), c))
    return out


# ---------------------------------------------------------------- the pictures of one candidate, kept
def stamp(who):
    if not isinstance(who, (str, Path)): return json.dumps(who)
    h = hashlib.sha256(); d = Path(who).resolve()
    for p in sorted(d.rglob('*')):
        if p.suffix in ('.json', '.bin', '.dat', '.py') and 'tsps' not in p.parts: h.update(p.name.encode() + p.read_bytes())
    return h.hexdigest()


def home(kind, who, k): return config.path('scratch') / 'cells' / hashlib.sha256(json.dumps([VERSION, kind, stamp(who), k], sort_keys=True).encode()).hexdigest()[:24]


def keep(kind, who, k, L, d=None):
    d = d or home(kind, who, k); d.mkdir(parents=True, exist_ok=True)
    for i, im in enumerate(L): im.convert('RGB').save(d / f'{i}.png')
    (d / 'done').write_text(f'{kind} {who} {k}')


def look(kind, who, **k):
    d = home(kind, who, k)
    if not (d / 'done').exists(): keep(kind, who, k, KINDS[kind]([who if not isinstance(who, Path) else str(who)], **k)[0], d)          # d from before the drawing: who edits a piece meanwhile must not find the old picture under its new form
    return [Image.open(p).convert('RGB') for p in sorted(d.glob('*.png'), key=lambda p: int(p.stem))]


def ahead(kind, whos, n=12, **k):
    """Draw many real ones in few scenes (loading the game is most of the time and memory): afterwards `look` finds them. Outfits go one by one, a tile holds one player."""
    W = [w for w in whos if not (home(kind, w, k) / 'done').exists()]; n = 1 if kind in ('worn', 'held', 'room', 'lair', 'fight', 'icon', 'panel') else n
    size = (lambda w: tuple(Asset(w).d.get('size', [1, 1])) if ours(w) else tuple(game().obj(w)['size'])) if kind == 'thing' else lambda w: 0          # a player stands beside each: one size, one scene, one place to stand
    for z in dict.fromkeys(map(size, W)):
        V = [w for w in W if size(w) == z]
        for q in range(0, len(V), n):
            for w, L in zip(V[q:q + n], KINDS[kind](V[q:q + n], **k)): L and keep(kind, w, k, L)


def ours(who): return isinstance(who, (str, Path))


def pair(a, b, gap=4):
    o = Image.new('RGB', (a.width + b.width + gap, max(a.height, b.height)), (24, 25, 29)); o.paste(a, (0, 0)); o.paste(b, (a.width + gap, 0)); return o


def window(im, c, w, h):
    """w x h round the point c, kept inside the picture."""
    x, y = (round(max(0, min(im.size[i] - (w, h)[i], c[i] - (w, h)[i] / 2))) for i in (0, 1)); return im.crop((x, y, x + w, y + h))


def alone(im, empty, whole=None):
    """The thing on one plain ground colour: behind tall ones stood a pillar of the arena, and of those real ones Opus picked 15 of 59, of the others 6 of 110 (22 December 2026). whole: the picture whose ground gives the colour, when `empty` is only a part of it: else every thing gets a ground of its own."""
    a, b = np.asarray(im.convert('RGB')).astype(int), np.asarray(empty.convert('RGB')).astype(int); w = b if whole is None else np.asarray(whole.convert('RGB')).astype(int); g = np.median(w[w.shape[0] // 2:].reshape(-1, 3), 0); return Image.fromarray(np.where((np.abs(a - b).max(2) > 0)[..., None], a, g).astype(np.uint8))


def _dressed(who, wear):
    """-> (overlay or None, {slot: id}, clips) of one outfit."""
    from . import gear
    wear = {gear.SLOTS[k]: v for k, v in (wear or {}).items() if v}
    if ours(who): a = gear.Gear(who); o = Overlay(); own = a.place(o); return o, {**wear, **own}, a.seqs
    ids = [who] if isinstance(who, int) else list(who); w = next((i for i in ids if gear.slot_of(i) == 3), None); return None, {**wear, **{gear.slot_of(i): i for i in ids}}, gear.anims(w) if w else dict(stand=808, walk=819)


def _keys(o, seq):
    """The cycles of a clip, by its number in the game or in our overlay (which knows only the bytes)."""
    from .codec import animlib as A
    L = A.decode_sequence(o.seqs[seq])['lengths'] if o and seq in o.seqs and not A.decode_sequence(o.seqs[seq]).get('cached_animation') else None if o and seq in o.seqs else read_clip(seq)['lengths']; return sum(L) if L else 60


def worn(who, wear=None, spot=SPOT, canvas=(52, 68)):          # room for what stands high: a plume or a bough was cut off at 48 x 62
    from . import gear
    o, w, an = _dressed(who, wear)
    if ours(who) and 3 in w and {4, 7} & set(w): w.pop(3); an = dict(stand=808, walk=819)          # a set and its staff: nobody else holds one
    s = gear.Row(o.build() if o else None, spot); H = {sx: s.man(w, sx, an) for sx in 'mf'}; W = {sx: s.man(w, sx, an, 819) for sx in 'mf'}; z = 187 / canvas[0]; kw = dict(up=104, canvas=canvas)
    for sx in 'mf':
        for v in ('front34', 'rear34'): s.see((sx, v), H[sx], v, [0], z, **kw)
        s.see((sx, 'h'), H[sx], 'front34' if sx == 'm' else 'front', [0], 7, up=178, canvas=(186 / 7, 26))
    s.see('w', W['m'], 'side', [8], z, **kw); s.see('w2', W['f'], 'front34', [24], z, **kw); r = {k: next(iter(v.values())) for k, v in s.run().items()}
    return [pair(r['m', 'front34'], r['m', 'rear34']), pair(r['f', 'front34'], r['f', 'rear34']), pair(r['w'], r['w2']), pair(r['m', 'h'], r['f', 'h'])]


def held(who, wear=None, spot=SPOT, zoom=3.2):
    from . import gear
    o, w, an = _dressed(who, wear); s = gear.Row(o.build() if o else None, spot); m, f = s.man(w, 'm', an), s.man(w, 'f', an); g = s.man(w, 'm', an, an['walk']); kw = dict(up=104, canvas=(116, 116)); T = _keys(o, an['walk'])
    s.see('a', m, 'front34', [0], zoom, **kw); s.see('b', f, 'rear34', [0], zoom, **kw); s.see('c', g, 'side', [T // 4], zoom, **kw); r = s.run(); return [next(iter(r[k].values())) for k in 'abc']


def icon(who, slot=None):
    from . import gear
    if ours(who) and json.loads((Path(who) / 'asset.json').read_text(encoding='utf8')).get('item'): from . import pets; o = Overlay(); i = o.item(pets.spec(who, o)); c = o.build()          # what a pet is in the inventory
    elif ours(who): a = gear.Gear(who); o = Overlay(); own = a.place(o); i = own[gear.SLOTS[slot] if slot else next(iter(own))]; c = o.build()
    else: i, c = who, None
    im = gear._icon_cells([i], c)[i]; big = Image.new('RGB', (300, 264), (62, 53, 41)); big.paste(im.resize((288, 256), 0), (6, 4)); small = Image.new('RGB', (300, 72), (62, 53, 41)); small.paste(im.resize((72, 64), 0), (114, 4)); return [big, small]


def person(whos, spot=SPOT, zoom=2.5):
    g = game(); o = Overlay() if any(map(ours, whos)) else None; C = []
    for who in whos:
        if ours(who): i, c = Asset(who).place(o); C.append((i, c['idle'], c['walk']))
        else: d = g.npc(who); C.append((who, d['animations'][0], d['animations'][3]))
    s = stage.Scene(o.build() if o else None, spot); kw = dict(up=100, canvas=(74, 100))
    for k, (i, idle, walk) in enumerate(C):
        h, w = s.npc(i, 1, idle), s.npc(i, 1, walk); T = _keys(o, walk)
        for n, who_, v, t in (('a', h, 'front34', 0), ('b', h, 'rear34b', 0), ('c', w, 'side', round(T * .15)), ('d', w, 'front34', round(T * .65))): s.shoot((k, n), v, [t], 1, zoom, only=[who_], **kw)
    r = {k: next(iter(v.values())) for k, v in s.run().items()}; return [[pair(r[k, 'a'], r[k, 'b']), pair(r[k, 'c'], r[k, 'd'])] for k in range(len(C))]


def pet(whos, spot=SPOT, zoom=3.6):
    """A boss's pet: near by from the front and from behind, walking, and at play size on the tile beside a player."""
    g = game(); o = Overlay() if any(map(ours, whos)) else None; C = []
    for who in whos:
        if ours(who): i, c = Asset(who).place(o); C.append((i, c['idle'], c['walk']))
        else: d = g.npc(who); C.append((who, d['animations'][0], d['animations'][3]))
    s = stage.Scene(o.build() if o else None, spot); kw = dict(up=62, canvas=(70, 58)); M = s.player(off=(1, 0), angle=1024)
    for k, (i, idle, walk) in enumerate(C):
        h, w = s.npc(i, 1, idle), s.npc(i, 1, walk); T = _keys(o, walk)
        for n, who_, v, t in (('a', h, 'front34', 0), ('b', h, 'rear34b', 0), ('c', w, 'side', round(T * .15)), ('d', w, 'front34', round(T * .65))): s.shoot((k, n), v, [t], 1, zoom, only=[who_], **kw)
        s.shoot((k, 'p'), 'play', [round(T * .4)], 1, 2, only=[h, M], up=60, canvas=(150, 118))
    r = {k: next(iter(v.values())) for k, v in s.run().items()}; return [[pair(r[k, 'a'], r[k, 'b']), pair(r[k, 'c'], r[k, 'd']), r[k, 'p']] for k in range(len(C))]


def head(whos, name='Stranger', text='...'):
    from . import talk
    M = [talk.head(str(w) if ours(w) else w)[0] for w in whos]; L = [[]] + [talk.steps(talk.MOODS[k])[6][2] for k in ('sad', 'happy')]; return [[talk.box(im, name, text).crop((0, 0, 372, 387)) for im in row] for row in talk.draw([(m, L) for m in M])]


def thing(whos, spot=SPOT, W=372, H=300):
    o = Overlay() if any(map(ours, whos)) else None; C = []; V = ('front34', 'rear34b')
    for who in whos:
        if ours(who): a = Asset(who); C.append((a.place(o)[0], tuple(a.d.get('size', [1, 1])), a.d.get('rotation', 0)))
        else: d = game().obj(who); C.append((who, tuple(d['size']), 0))
    c = o.build() if o else None
    def shot(z, play):          # one after the other on the same place, eight cycles each
        s = stage.Scene(c, spot); P = {q: s.player(off=(q[0] - q[0] // 2, -(q[1] // 2) - 1), angle=512) for q in dict.fromkeys(q[1] for q in C)} if play else {}
        for k, (i, size, rot) in enumerate(C):
            s.thing(i, size, rot, 10, 10 * k + 1, end=10 * k + 9, sync=True)
            for v in V: kw = dict(up=80, only=[], **({} if play else dict(canvas=cut[k, v]))); s.shoot(('b', k, v), v, [0], size, z[k, v], **kw); s.shoot((k, v), v, [10 * k + 3], size, z[k, v], **kw)
            if play: s.shoot((k, 'p'), 'play', [10 * k + 3], size, 2, only=[P[size]], up=60)
        return {k: next(iter(v.values())) for k, v in s.run().items()}
    I = [(k, v) for k in range(len(C)) for v in V]; r = shot(dict.fromkeys(I, 1), True); box = {k: stage.subject_box(r[k], r[('b', *k)]) for k in I}; z = {k: min(6, .9 * W / (b[2] - b[0]), .9 * H / (b[3] - b[1])) if b else 1 for k, b in box.items()}; cut = {k: tuple(int(max(2 * max(abs(b[i] - c), abs(b[i + 2] - c)) + 8, side / z[k] + 6)) // 2 * 2 for i, c, side in ((0, 256, W), (1, 167, H))) if b else (64, 64) for k, b in box.items()}; q = shot(z, False); out = []          # only the part of the picture that is kept is drawn: ten times quicker
    for k, w in enumerate(whos):
        if None in [box[k, v] for v in V]: print(f'{w}: nothing is drawn'); out.append(None); continue
        out.append([window(alone(q[k, v], q[('b', k, v)], r[('b', k, v)]), [z[k, v] * ((box[k, v][i] + box[k, v][i + 2]) / 2 - m + cut[k, v][i] / 2) for i, m in ((0, 256), (1, 167))], W, H) for v in V] + [window(r[k, 'p'], (r[k, 'p'].width / 2, r[k, 'p'].height / 2), W, H)])
    return out


def room(who, view='diagonal'):
    from . import lineup as L, scenery
    if ours(who): R = scenery.Room(who); R.d.update(players=[], actors=[], effects=[]); R.d = L.field(R.d)
    else: f = config.path('scratch') / f'room_{who[0]}_{who[1]}_{who[2]}.json'; f.write_text(json.dumps(L.field(L.moved(*who)))); R = scenery.Room(f)
    s = R.scene(); R.aim(s, 'v', scenery.PLAY[view], [1], 2); im = scenery.run(s)['v'][1]; return [im.crop((round(im.width * .17), round(im.height * .14), round(im.width * .83), round(im.height * .86)))]


def lair(who, views=(('behind', None), ('diagonal', 2300))):
    from . import scenery
    P = {**scenery.PLAY, **scenery.WIDE}
    if ours(who): R = scenery.Room(who); R.d.update(players=[], actors=[], effects=[]); s = R.scene(); [R.aim(s, n, P[v][:2], [1], 1.5, dist=d) for n, (v, d) in enumerate(views)]
    else: s = stage.Scene(None, tuple(who)); s.home = s.at; [s.shoot(n, P[v][:2], [1], 1, 1.5, up=60, dist=d) for n, (v, d) in enumerate(views)]
    r = scenery.run(s); return [r[n][1] for n in range(len(views))]


def fight(who, views=('behind', 'diagonal')):
    """A lair with its boss in it and a player before him. who: ours, or [x, y, plane, npc or folder]: the middle of the real floor and who fights there. With OUR boss in all four rooms only the room is judged, and nobody can go by which boss they know."""
    from . import scenery
    if ours(who): R = scenery.Room(who); R.d.update(effects=[]); R.d['players'] = R.d['players'][:1]
    else:
        x, y, z, n = who; mine = isinstance(n, str); k = Asset(n).d['size'] if mine else game().npc(n)['size']; w = 27; h = w // 2; f = config.path('scratch') / f'fight_{x}_{y}_{z}_{Path(str(n)).name}.json'
        f.write_text(json.dumps(dict(name='real', room=[w, w], at=[x - h, y - h, z], pieces=[], look_at=[h + .5] * 2, actors=[dict(use=str(Path(n).resolve()) if mine else n, at=[h - k // 2] * 2, angle=0, **({} if mine else dict(clip=game().npc(n)['animations'][0])))], players=[dict(at=[h, h - k // 2 - 3], angle=1024)]))); R = scenery.Room(f)
    s = R.scene(); [R.aim(s, v, v, [1], 1.5) for v in views]; r = scenery.run(s); return [r[v][1] for v in views]


def effect(whos, part=None, flight=False, view='behind', at=(.05, .16, .3, .46, .64, .84), z=1.7, W=150, H=130):
    """Six moments of the time in which anything of it is seen: real ones often keep an empty tail."""
    from . import effects as E
    from .scenery import Ground, PLAY, run
    o = Overlay(); C = []; kw = dict(near=7, up=60, canvas=(420, 300)); v = PLAY[view]
    for who in whos:
        if ours(who): a = Asset(who); p = a.d['parts'][part]; i, life = E.place(o, a, part); flight = p.get('flight', flight); C.append((i, min(life, 300), p.get('height', 0)))
        else: C.append((who, min(E.real(who)[1], 300), 0))
    G = Ground(o); s = G.scene(); G.aim(s, (15, 31)); x, y = s.at[:2]; me = s.player(off=(0, 0) if not flight else (3, 0), angle=1024 if not flight else 512); t0 = 4; every, start = [], []
    for k, (i, life, up) in enumerate(C):          # one after the other on the same tile
        T = life if not flight else 60; start.append(t0); every.append(list(range(0, T + 1, 2 if T <= 150 else 4))); s.add(f'proj {i} {x - 4},{y} {x + 3},{y} 90 60 {t0} {t0 + T} 10 0' if flight else f'spot {i} {x} {y} {up} {t0}'); s.shoot((k, 'fx'), v, [t0 + t for t in every[-1]], 1, 1, only=E.EFFECT_ONLY, **kw); t0 += T + 8
    s.shoot('bg', v, [0], 1, 1, only=E.EFFECT_ONLY, **kw); r = run(s); bg = r['bg'][0]; s.shots = []; s.at = (x, y, 0); plan = []
    for k in range(len(C)):
        fx = {t: r[k, 'fx'][start[k] + t] for t in every[k]}; px = {t: int(stage.mask(im, bg).sum()) for t, im in fx.items()}; live = [t for t in every[k] if px[t] > .03 * max(px.values())]
        if not max(px.values()): print(f'{whos[k]}: nothing of it is seen'); plan.append(None); continue
        a, b = live[0], live[-1]; ts = [min(every[k], key=lambda t: abs(t - (a + f * (b - a)))) for f in at]; mid = lambda q: ((q[0] + q[2]) / 2, (q[1] + q[3]) / 2) if q else (210, 150)
        plan.append([(start[k] + t, mid(stage.subject_box(fx[t], bg)) if flight else (210, 138)) for t in ts]); s.shoot(k, v, [t for t, _ in plan[-1]], 1, z, only=[me], **kw)
    r2 = run(s); return [p and [window(r2[k][t], (z * c[0], z * c[1]), round(z * W), round(z * H)) for t, c in p] for k, p in enumerate(plan)]


WORDS = {3: 'oak elm fig ivy jay owl rye dew fen elk', 4: 'moss fern reed lark wren sage flax burr heath tarn', 5: 'alder birch heron brook thorn cairn otter maple finch ridge', 6: 'willow thrush bramble meadow linnet cobble hollow sorrel plover hazel',
         7: 'bracken juniper lantern harvest hemlock cobbler orchard thicket sparrow marshal', 8: 'hawthorn sycamore bluebell woodlark foxglove hedgehog millrace wayfarer', 9: 'buttercup crossbill honeycomb nightfall whitebeam goldcrest', 10: 'gooseberry woodpecker cloudberry weathering candlewick', 11: 'huckleberry candlestick yellowthorn nightingale', 12: 'whortleberry nightingales weatherboard'}          # by length


def reworded(comps):
    """Every word of an interface changed for another of about its length, the same word always the same: judges know the game's displays by their words, and then nothing else is judged."""
    import re
    def w(m):
        s = m[0]
        if len(s) < 3: return s
        L = WORDS[min(12, len(s))].split(); r = L[int(hashlib.sha256(s.lower().encode()).hexdigest(), 16) % len(L)]; return r.upper() if s.isupper() else r.capitalize() if s[0].isupper() else r
    text = lambda t: ''.join(p if p.startswith('<') else re.sub(r"[A-Za-z']+", w, p) for p in re.split(r'(<[^>]*>)', t)); return [{**c, 'text': text(c['text'])} if c.get('text') else c for c in comps]


BEHIND = dict(npc=13668, spot='dungeon')          # the fight under every panel


def panel(who, state=None, behind=None, zoom=1.5, items=False, words=True):
    from . import ui
    class A: d = dict(over=behind or BEHIND); dir = Path('.')
    bg = ui.game_view(A)[0]
    new = (lambda c: c) if words else reworded
    if ours(who): a = ui.Interface(who); q = a.scene(state or a.show); px = a.draw(state or a.show, bg) if items else ui.Scene(new(q.comps), q.lay).draw(bg)          # a server fills the item places of real ones too: here they are empty in both
    else:
        n, s = ui.peer(who); b = s.box(); dx, dy = ((ui.VIEW[0] - b[2]) // 2 - b[0], (ui.VIEW[1] - b[3]) // 2 - b[1]) if b[3] > 130 else (0, 0) if b[0] + b[2] < ui.VIEW[0] and b[1] + b[3] < ui.VIEW[1] else (4 - b[0], 4 - b[1])
        px = ui.Scene(new(s.comps), {i: dict(q, at=[q['at'][0] + dx, q['at'][1] + dy], clip=[q['clip'][0] + dx, q['clip'][1] + dy, q['clip'][2] + dx, q['clip'][3] + dy]) for i, q in s.lay.items()}).draw(bg)
    im = Image.fromarray(np.asarray(px).astype(np.uint8)).convert('RGB'); return [im.resize((round(im.width * zoom), round(im.height * zoom)), 1)]


def one(f): return lambda whos, **k: [f(w, **k) for w in whos]


KINDS = dict(person=person, pet=pet, head=head, thing=thing, effect=effect, **{f.__name__: one(f) for f in (worn, held, icon, room, lair, fight, panel)})


# ---------------------------------------------------------------- the sheet
def sheet(kind, cast, out, **k):
    """cast: [who, ..] in their places. k: what `look` needs; a dict in cast's place may bring its own: (who, {..})."""
    from . import lineup as L
    P = [look(kind, *((w[0],) if isinstance(w, tuple) else (w,)), **{**k, **(w[1] if isinstance(w, tuple) else {})}) for w in cast]
    if kind == 'effect': return L.sheet(P, out, across=False, gap=4)
    if kind not in ('room', 'panel', 'lair', 'fight'): return L.sheet(P, out)
    from PIL import ImageDraw
    P = [(lambda q: q[0] if len(q) == 1 else stack(q))(q) for q in P]; w, h = P[0].size; n = len(P); c = 2 if kind not in ('lair', 'fight') else n; o = Image.new('RGB', (c * (w + 6) + 6, -(-n // c) * (h + 38) + 6), (24, 25, 29)); d = ImageDraw.Draw(o)
    for i, im in enumerate(P): x, y = 6 + i % c * (w + 6), 34 + i // c * (h + 38); L.number(d, x + w // 2, y - 32, i + 1); o.paste(im, (x, y))
    if o.width > 1600: o = o.resize((1600, round(o.height * 1600 / o.width)), 1)
    o.save(out); return out


def stack(L):
    o = Image.new('RGB', (L[0].width, sum(i.height + 4 for i in L) - 4), (24, 25, 29)); y = 0
    for i in L: o.paste(i, (0, y)); y += i.height + 4
    return o


# ---------------------------------------------------------------- the command: osrs.py lineup FOLDER OUT [--as KIND] [--part PART] [--among COMPANY]
COMPANY = json.loads((Path(__file__).with_name('company.json')).read_text(encoding='utf8'))          # real ones of one kind, use, size and years, chosen by eye; those that judges always pick are out (22 December 2026)
AS = dict(gear='worn', creature='person', object='thing', effect='effect', interface='panel')
OF = dict(pet='pets', worn='plate', held='great', icon='icon', person='people', head='head', thing='works', effect='impact', panel='hud', lair='lair', fight='cavefight', room='room')


def chosen(kind, a, slot=None):
    """The company for a piece of gear: by what it is, not by its kind alone (a mage's staff stood among axes, his hat's icon among swords)."""
    from . import gear
    i = ((a.get('pieces') or {}).get('weapon') or a).get('donor') if slot == 'weapon' else None; style = a.get('style') or ('magic' if i and any(w in gear.item(i)['name'].lower() for w in ('staff', 'sceptre', 'trident', 'wand')) else None)
    if kind == 'held' or slot == 'weapon': return 'staff' if style == 'magic' else OF['held' if kind == 'held' else 'icon']
    return {'magic': 'magic', 'ranged': 'light'}.get(style, 'plate') if kind == 'worn' or slot in ('head', 'body', 'legs') else OF[kind]


def of_slot(pool, slot):
    """Out of a company of whole sets [helm, body, legs, ..] the items of one slot; single items stay as they are."""
    from . import gear
    pick = lambda W: [i for w in W for i in (w if isinstance(w, list) else [w]) if gear.slot_of(i) == gear.SLOTS[slot]]; return {f: pick(W) for f, W in pool.items() if pick(W)} if isinstance(pool, dict) else pick(pool)


def line(folder, out, seed=1, real=0, swap=None, as_=None, part=None, among=None):
    """One line-up of anything but a creature. as_: worn held icon person head thing effect panel lair room (furnished), else by the asset's kind. among: a company of company.json, or "lineup" in asset.json.
    With the same seed every piece of one company, and the control (swap=True: the real one whose turn it is, or name one), gets the same three others and the same place."""
    from . import lineup as L
    d = Path(folder); f = d / 'asset.json'; a = json.loads(f.read_text(encoding='utf8')) if f.exists() else {}; kind = as_ or ('lair' if not a else AS[a.get('kind', 'creature')]); k = {}
    has = set(a.get('pieces') or ([a['slot']] if a.get('slot') else ()))
    if kind == 'worn' and 'weapon' in has and not (as_ and has & {'head', 'body', 'legs'}): kind = 'held'
    slot = 'weapon' if kind == 'held' else (part if part in has else next((s for s in a.get('pieces') or [a.get('slot')]), None)) if kind == 'icon' and has and not a.get('item') else None
    if kind == 'icon' and slot and part and part != slot: raise SystemExit(f'--part {part}: this piece has {", ".join(sorted(has))}')
    if kind == 'worn' and not (among or a.get('lineup')) and not {'head', 'body', 'legs'} <= set(a.get('pieces') or ()): raise SystemExit('a single piece among whole sets is found by that alone: name real ones of its slot in asset.json, "lineup": [[id], ..], or use lineup without --as')
    if kind == 'panel' and not part and (d / 'interface.json').exists() and json.loads((d / 'interface.json').read_text(encoding='utf8')).get('kind') == 'window': part = 'window'          # a window among boss displays was found by that alone
    if kind == 'effect' and not part and a.get('parts'): part, *more = a['parts']; more and print(f'this sheet shows its {part}, among real ones of that kind; for the others say --part {" | ".join(more)}')
    name = among or a.get('lineup_among') or {'warning': 'warning', 'projectile': 'flight', 'window': 'window'}.get(part or '') or (chosen(kind, a, slot) if a.get('kind') == 'gear' and kind in ('worn', 'held', 'icon') and not a.get('lineup') else OF[kind]); pool = a['lineup'] if isinstance(a.get('lineup'), list) else list(a['lineup'].values()) if a.get('lineup') else COMPANY.get(name)
    if slot and pool: pool = of_slot(pool, slot) or of_slot(COMPANY[chosen(kind, a, slot)], slot) or pool          # sets were named: their piece of this slot; none of it among them: the kit's own choice
    if not pool: raise SystemExit(f'no company "{name}": {", ".join(COMPANY)}; or name real ones in asset.json, "lineup": [..]')
    if kind in ('worn', 'held'): k['wear'] = a.get('wear')
    if kind == 'effect':
        k['flight'] = name == 'flight'
    if kind == 'panel': k['words'] = False
    (_, pick, at, c), = [t for t in deal(pool, range(1, seed + 1), name, real or 4, not real)][-1:]; me = None if real else (swap if swap not in (None, True) else c) if swap is not None else (str(d), dict(part=part)) if kind == 'effect' else (str(d), dict(slot=slot)) if kind == 'icon' and slot and a.get('pieces') else str(d)
    if real: from random import Random; pick = pick + [next(w for w in Random(seed).sample(list(pool if isinstance(pool, list) else sum(pool.values(), [])), len(pick) + 1) if w not in pick)]; cast = pick
    else: cast = pick[:at] + [me] + pick[at:]
    out = L.target(out); sheet(kind, cast, out + '.png', **k); who = [f'OURS {a.get("name", d.name)}' if w is me and swap is None and not real else f'CONTROL {w}' if w is me else str(w) for w in cast]
    return L.answer(out, a.get('name', d.name), seed, None if real else at + 1, who, company=name, shown=kind)
