"""The way that SEES, for movements and for bodies: two of them on one picture, one above the other, both ways round; the judge says which is by the game's artists. The line-up of four (lineup.py) cannot see: faults that any player would laugh at were
found in it no oftener than by chance, moving (5 of 16) and standing (16 of 48); in this way 14 of 16 and 79 of 96.

    osrs.py pair A A OUT --clip attack,12496      two clips on ONE body: yours beside a real one (its number; only on a skeleton of the game's that both share), or yours beside another of yours
    osrs.py pair OLD NEW OUT --clip attack        the same from two folders: two versions of one creature, each with its clip "attack"
    osrs.py pair A B OUT                          standing, from four sides: two versions of one creature, or (see below) two different ones
        A, B: a FOLDER with an asset.json, or the number of a real creature (its clips: idle, walk, attack, death where the kit knows them, or any number)
        --clip a[,b]    the clip of A and of B; warn+hit: two clips as one movement, warn:90+hit when the fight breaks the first off after 90 cycles       --as attack|walk|death|special    what the judge is told it is; the kit guesses from the clip's name
        --same          A and B are two versions of one creature with something changed (another question). By itself when both have the same faces or the same name; --two: they are not
        --n 16          moments of a clip, in lines of eight. --spot grass. --from 96: from this cycle on; for a long warning and its blow, or of 24 moments one or two are left for the fall and a step looks like a slide (24 at 3 to 4 cycles from one another is what was proved)
    osrs.py pair --check [DIR]                    the spoilt checks alone, all of them, to look at yourself

    writes OUT-1.png (A above) and OUT-2.png (B above), each with its key. Then, for one or many pairs at once:
    osrs.py judge deal ROOM OUT OUT2 .. --judges 8          every judge (Opus; Fable says "the second" from habit) sees each pair ONE way round, and among them one spoilt CHECK that the kit makes and puts there itself
    osrs.py judge answer ROOM FILE ..
    osrs.py judge count ROOM                                how often A was taken, above and below; whether the checks were found. NOT FOUND: these judges saw nothing, throw the round away

For both alike: the same ground, light, camera and moment; the dark see-through disc under a body taken off (it names ours); one body has one scale, two bodies each their own. No name is written on the picture.
What it does NOT see, tried and failed (26 December):
    two DIFFERENT creatures moving: a real minotaur beside a spider whose attack ran backwards, 1 of 6, the checks 3 of 6. REFUSED here. A movement on a skeleton of your own: old against new, and by measure (length, rest, speed) beside real ones
    two different creatures standing: paint and surface yes (25 of 32), shape and proportion hardly. And a judge may simply not like one of them (a real winged woman was turned down for her own wings, 5 of 6, nobody saw her lowered knees): ask a REAL
      one in the place of yours against the same B, and read only the difference. Better: your creature against ITSELF with one thing changed; proportions by measure (`legs`, `table`)
"No difference seen" is not "as good as the game's". Proved, by the kit's own pictures, for attacks (16 of 18), walks (8 of 8), deaths (14 of 16), and before that for standing bodies (79 of 96); gear, icons, rooms, effects not tried."""
import json, tempfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from . import config, stage
from .asset import Asset, game, plays
from .model import Model
from .overlay import Overlay

STAND, MOVE = ('front34', 'side', 'rear34b', 'front'), ('side', 'play')
WORD = dict(attack='attack', special='attack', walk='walk', death='death', movement='movement')
CELL, FOUR, ACROSS, DARK = (192, 150), (380, 330), 8, (24, 25, 29)
LIGHT = [round(255 * (i / 255) ** .8) for i in range(256)] * 3


# ---------------------------------------------------------------- the two sides
def without_disc(m):
    """The body without the dark see-through patch some stand on: faces that are no part of the solid body and lie flat on the ground. -> (model, how many)"""
    n = len(m.d['faces']); V, F = m.V, m.F; out = ~m.solid() & (np.abs(V[F][:, :, 1]).max(1) < 12) if n else np.zeros(0, bool)
    if not out.any(): return m, 0
    m = m.copy(); keep = np.flatnonzero(~out)
    for k in ('faces', 'colors', 'priorities', 'render_types', 'alpha', 'face_skins', 'face_flags', 'face_textures', 'texture_coords'):
        if m.d.get(k) is not None: m.d[k] = [m.d[k][i] for i in keep]
    return m, int(out.sum())


def guess(name, npc=None):
    """What a clip is, by its name or its number."""
    from .moments import REAL
    if name.isdigit() and npc is not None:
        q = int(name); real = {i: c for t in REAL.values() for i, c in t.items()}.get(npc, ()); return 'walk' if q == game().npc(npc)['animations'][3] else 'attack' if real and q == real[0] else 'death' if real and q == real[1] else 'movement'
    n = name.lower(); return next((k for k, w in (('walk', ('walk', 'run')), ('death', ('death', 'die')), ('attack', ('attack', 'bite', 'claw', 'swing', 'punch', 'kick')), ('special', ('special', 'slam', 'cast', 'gather', 'roar'))) if any(x in n for x in w)), 'movement')


class Side:
    """One of the two: a copy of its asset.json in `tmp`, the disc off, with one clip called "it"."""
    def __init__(self, who, clip, tmp):
        self.who = str(who); f = Path(self.who) / 'asset.json'; npc = None; tmp.mkdir(parents=True)
        if f.exists():
            a = Asset(self.who); d = dict(a.d); home = a.dir; name = a.name
            if d['kind'] != 'creature': raise SystemExit(f'{who} is {d["kind"]}: `pair` shows creatures. For gear, icons, rooms and effects there is only `lineup --as`, and nobody has tried whether it sees')
            named = clip or 'idle'; whole = named.split('+'); Q = []
            for w in whole:
                w = w.split(':')[0]; q = int(w) if w.isdigit() else d['clips'].get(w)
                if q is None: a.clip(w)          # says which there are, and stops
                if not isinstance(q, int): a.clip(w); q = str((home / q).resolve())
                Q.append(q)
            q = Q[0] if len(Q) == 1 else tuple(Q)
            real = d.get('skeleton_of')
        elif self.who.isdigit():
            from .moments import REAL
            npc = real = int(self.who); c = game().npc(npc); name = str(npc); known = {i: v for t in REAL.values() for i, v in t.items()}.get(npc, (None, None)); has = dict(idle=c['animations'][0], walk=c['animations'][3], attack=known[0], death=known[1]); named = clip or 'idle'; q = int(named) if named.isdigit() else has.get(named)
            if q is None or q == -1: raise SystemExit(f'{npc} {c["name"]}: the kit does not know its clip "{named}"; give the number (`osrs.py moves {npc}`)')
            d = dict(name=name, kind='creature', models=list(c['models']), recolor=c['recolor'], size=c['size'], scale=c['scale'], ambient=c['ambient'], contrast=c['contrast']); home = tmp
        else: raise SystemExit(f'{who}: neither a folder with an asset.json nor the number of a creature')
        models = []; self.disc = 0
        for i, m in enumerate(d['models']):
            b, n = without_disc(game().model(m) if isinstance(m, int) else Model.load(home / m)); self.disc += n
            if n: b.save(tmp / f'm{i}.bin')
            models.append(f'm{i}.bin' if n else m if isinstance(m, int) else str((home / m).resolve()))
        d = {k: v for k, v in d.items() if k not in ('build', 'parts', 'skeleton_of', 'animated_by')} | dict(models=models, clips={f'it{i}': x for i, x in enumerate(q)} if isinstance(q, tuple) else dict(it=q), peers=[]); self.it = '+'.join(f'it{i}' + ''.join(w.partition(':')[1:]) for i, w in enumerate(named.split('+'))) if isinstance(q, tuple) else 'it'          # a warning and its blow: one after the other, as one movement
        d = dict(d); (tmp / 'asset.json').write_text(json.dumps(d)); self.a = Asset(tmp); self.size = d.get('size', 1); self.name = name; self.seq = q
        self.label = f'{Path(self.who).resolve().name if npc is None else npc}' + (f' {clip}' if clip else ''); self.kind = guess(clip, real) if clip else 'still'; self.marks = [x for x in (npc, real, q if isinstance(q, int) else None, str(Path(self.who).resolve()) if npc is None else None) if x is not None]          # what must not lie before the same judge twice

    def moments(self, n, a=0):
        T = sum(int(x) for x in self.a.clip(self.it)['lengths'])
        if not T: raise SystemExit(f'{self.label}: this clip has no length')
        if T - a < n: raise SystemExit(f'--from {a}: {self.label} has {T} cycles, fewer than {n} are left')
        return [round(a + i * (T - 1 - a) / (n - 1)) for i in range(n)]


def alike(A, B):
    """Are these one creature? The same faces, or the same name."""
    a, b = A.a.body(), B.a.body(); return A.name == B.name or len(a.F) == len(b.F) and np.array_equal(a.F, b.F)


# ---------------------------------------------------------------- the picture
def draw(S, same, still, n=16, spot='arena', start=0):
    """Every side of S once -> a picture each. same: one scale and one cut for all of them."""
    from . import lineup as U
    o = Overlay(); at = [s.a.place(o) for s in S]; s = stage.Scene(o.build(), spot); H = [s.npc(p, x.size, plays(c, x.it, x.a)) for (p, c), x in zip(at, S)]; V = STAND if still else MOVE; T = [[0] if still else x.moments(n, start) for x in S]; W, h = FOUR if still else (2 * CELL[0], 2 * CELL[1]); near = lambda x: {} if still else dict(near=x.size + 3)
    for v in V:
        for i, x in enumerate(S): s.shoot(('b', i, v), v, [0], x.size, 1, only=[], canvas=U.BIG, **near(x)); s.shoot((i, v), v, T[i], x.size, 1, only=[H[i]], canvas=U.BIG, **near(x))
    r = s.run(); box = {(i, v): stage.union([stage.subject_box(im, r['b', i, v][0]) for im in r[i, v].values()], 0, U.BIG) for i in range(len(S)) for v in V}
    if same: box = {(i, v): stage.union([box[j, v] for j in range(len(S))], 0, U.BIG) for i, v in box}
    z = {k: max(.3, min(6, .88 * W / (b[2] - b[0]), .88 * h / (b[3] - b[1]))) for k, b in box.items()}; s.shots = []          # .88: the tip of a horn is finer than a pixel in the small picture that is measured
    for i, x in enumerate(S):
        for v in V: U.frame(s, (i, v), v, T[i], x.size, z[i, v], box[i, v], W, h, only=[H[i]], **near(x))
    r = s.run(); pic = lambda i, v, t: U.cut(r[i, v][t], z[i, v], box[i, v], W, h).point(LIGHT); return [_still([pic(i, v, 0) for v in V]) if still else _moving([[pic(i, v, t).resize(CELL, Image.LANCZOS) for t in T[i]] for v in V], T[i]) for i in range(len(S))]


def _font(k, bold=False):
    try: return ImageFont.truetype('arialbd.ttf' if bold else 'arial.ttf', k)
    except OSError: return ImageFont.load_default(k)


def _still(P):
    w, h = FOUR; o = Image.new('RGB', (len(P) * (w + 4) - 4, h), DARK); [o.paste(im, (i * (w + 4), 0)) for i, im in enumerate(P)]; return o


def _moving(rows, T):
    """Lines of eight moments, over each its cycle, under one another the views."""
    w, h = CELL; k = len(rows); lines = range(0, len(T), ACROSS); H = 16 + k * (h + 4); o = Image.new('RGB', ((w + 2) * ACROSS, H * len(lines) + 6), DARK); d = ImageDraw.Draw(o); f = _font(13)
    for y, a in enumerate(lines):
        for x, t in enumerate(T[a:a + ACROSS]):
            d.text((x * (w + 2) + 4, y * H), f'cycle {t}', font=f, fill=(205, 210, 220)); [o.paste(rows[j][a + x], (x * (w + 2), y * H + 16 + j * (h + 4))) for j in range(k)]
    return o


def over(a, b):
    """a above, called 1; b below, called 2."""
    o = Image.new('RGB', (46 + max(a.width, b.width), a.height + b.height + 14), DARK); d = ImageDraw.Draw(o); o.paste(a, (46, 0)); o.paste(b, (46, a.height + 14)); d.rectangle([0, a.height + 4, o.width, a.height + 9], fill=(110, 112, 120)); [d.text((12, y), n, font=_font(30, True), fill=(255, 255, 255)) for n, y in (('1', a.height // 2 - 20), ('2', a.height + 14 + b.height // 2 - 20))]; return o


def write(pics, out, asset, asked, places, marks):
    """Both ways round, each with its key. "ours": the place of A."""
    out = str(out).removesuffix('.png'); Path(out).parent.mkdir(parents=True, exist_ok=True)
    for k, q in ((1, (0, 1)), (2, (1, 0))): over(*[pics[i] for i in q]).save(f'{out}-{k}.png'); Path(f'{out}-{k}.key.json').write_text(json.dumps(dict(asset=asset, kind=asked, ours=k, places=[places[i] for i in q], marks=marks, seed=0), indent=1), encoding='utf8')
    return [f'{out}-1.png', f'{out}-2.png']


def make(A, B, out, clip=None, what=None, same=None, n=16, spot='arena', start=0):
    if n % ACROSS or not 8 <= n <= 32: raise SystemExit('--n: 8, 16, 24 or 32 moments, whole lines of eight')
    c = (clip or '').split(','); c = c * 2 if len(c) == 1 else c
    if len(c) != 2 or bool(c[0]) != bool(c[1]): raise SystemExit('--clip: one clip for both, or two with a comma')
    if what and what not in WORD: raise SystemExit(f'--as: {", ".join(WORD)}')
    if what and not clip: raise SystemExit('--as says what a clip is: name it with --clip')
    with tempfile.TemporaryDirectory(dir=config.path('scratch'), ignore_cleanup_errors=True) as t:
        S = [Side(w, q or None, Path(t) / k) for w, q, k in zip((A, B), c, 'ab')]; still = not clip; same = alike(*S) if same is None else same; kind = 'still' if still else what or (S[0].kind if S[0].kind != 'movement' else S[1].kind); one = np.array_equal(S[0].a.body().V, S[1].a.body().V) and np.array_equal(S[0].a.body().C, S[1].a.body().C)
        if one and S[0].seq == S[1].seq: raise SystemExit('A and B are the same body with the same clip: nothing to ask')
        if not same and not still: raise SystemExit(f'{S[0].label} and {S[1].label} are two different creatures, and of those judges do not see how they MOVE (1 of 6, the checks 3 of 6). Ask two clips on one body: `pair A A OUT --clip old,new`; or by measure beside a real one, `motion A CLIP PEER SEQ`. Two versions of one creature: --same')
        P = draw(S, same, still, n, spot, start)
        if P[0].size == P[1].size and P[0].tobytes() == P[1].tobytes(): raise SystemExit('A and B look exactly alike from here: nothing to ask')
        L = [x.label for x in S]; L = [f'{k} {l}' for k, l in zip('AB', L)] if L[0] == L[1] else L; F = write(P, out, ' | '.join(L), f'pair {"one" if same else "two"} {kind}' + ('' if still or n == 16 and not start else f' {n}') + (' from' if start else ''), L, sorted({str(m) for x in S for m in x.marks}))
    print(f'{L[0]} beside {L[1]}, asked as {"ONE creature" if same else "TWO different creatures"}, {"standing" if still else kind}' + (f'; faces of a disc on the ground taken off: {S[0].disc} and {S[1].disc}' if S[0].disc or S[1].disc else ''))
    if not same: print('Of two different bodies judges see paint and surface, hardly shape and proportion, and one may be turned down for what it is: ask a real one in the place of yours too, and read the difference')
    if kind in ('special', 'movement'): print(f'(proved for attacks, walks and deaths; for a {kind} nobody has tried)')
    print(*[Path(f).resolve() for f in F], sep='\n'); print(f'next: osrs.py judge deal ROOM {out} --judges 8'); return F


# ---------------------------------------------------------------- what is asked, and the spoilt checks
SHOW = "each has the same {n} moments of one {w}, evenly spread from its first to its last, in lines of eight, each line from the side and under it as a player sees it. The cycle (a fiftieth of a second) is written over each: where the creature holds still, neighbouring moments look alike; where it is fast, they differ much."
STOOD = 'standing still, from four sides, drawn by the same game client in the same light and from the same place'
LATE = 'evenly spread from the first cycle written over it to its last (it may begin in the middle of a wind-up), in lines of eight'
ASK = {('one', False): """Each shows one creature twice, numbered 1 (above) and 2 (below); {show}

The body is the same in both. One of the two {W}S was animated by the artists of the game Old School RuneScape, the other was not, or not wholly. Both are drawn by the same game client, from the same place, at the same size.

For each picture: which {w} was animated by the game's artists, how sure are you, and what is wrong with the other one?

Judge how it moves: what leads and what follows, where the weight goes, what the feet, back, head, tail or arms do, how the time is spread, whether it has force.""",
       ('one', True): f"""Each shows one creature twice, numbered 1 (above) and 2 (below), {STOOD}. One of the two is as the artists of the game Old School RuneScape made it. In the other, somebody else has changed something in its form or its surface.

For each picture: which of the two is as the game's artists made it, how sure are you, and what is wrong with the other one?""",
       ('two', True): f"""Each shows two different creatures, numbered 1 (above) and 2 (below), {STOOD}. One of the two is from the game Old School RuneScape, as its artists made it. The other is not by them, or not wholly.

For each picture: which of the two is the game's own, how sure are you, and what gives the other one away? Judge how it is built, shaped and painted. What kind of creature it is, plain or strange, says nothing."""}
COUNTED = {1: 'one picture', 2: 'two pictures', 3: 'three pictures', 4: 'four pictures', 5: 'five pictures', 6: 'six pictures'}


def parted(asked):
    """"pair one attack 24" -> (one, attack, 24)"""
    q = asked.split(); return q[1], q[2], int(q[3]) if len(q) > 3 else 16


def question(asked, files):
    """The whole text for one judge: `files` are his pictures, each named by its code."""
    form, kind, n = parted(asked); n = {8: 'eight', 16: 'sixteen', 24: 'twenty-four', 32: 'thirty-two'}[n]; w = WORD.get(kind, ''); k = len(files); many = COUNTED.get(k, f'{k} pictures'); return f'You are shown {many}{", one after another" if k > 1 else ""}. Read each of them:\n' + '\n'.join(files) + '\n\n' + ASK[form, kind == 'still'].format(show=(SHOW.replace('evenly spread from its first to its last, in lines of eight', LATE) if asked.endswith(' from') else SHOW).format(w=w, n=n), w=w, W=w.upper()) + f"""

{'The pictures have nothing to do with each other. ' if k > 1 else ''}Never answer from recognising a creature or its name. Look at each as often as you like; apart from this text and {'these pictures' if k > 1 else 'this picture'} open no file, use no other tool, search nothing.

Answer in exactly this form, one line for each picture, and nothing else:
<the five letters of the picture's file name> | <1 or 2: {"the one by the game's artists" if form == 'one' else "the game's own"}> | <0 to 100; 50 is a pure guess> | <what {'is wrong with the other' if form == 'one' else 'gives the other away'}, under 25 words>"""


def checks(asked):
    """The spoilt checks for this question, drawn once and kept in the scratch folder: the files, two for each (the real one above, below)."""
    from . import spoil
    form, kind, n = parted(asked); still = kind == 'still'; kind = {'special': 'attack', 'movement': 'attack'}.get(kind, kind); keep = config.path('scratch') / 'pair-checks'; keep.mkdir(exist_ok=True); out = []; stem = lambda i, h: keep / f'{form}-{kind}-{i}-{h}{"" if still or n == 16 else f"-{n}"}'; there = lambda i, h: all(Path(f'{stem(i, h)}-{k}{e}').exists() for k in (1, 2) for e in ('.png', '.key.json'))
    todo = {i: (h,) for i, (h, beside) in spoil.STILL.items() if form == 'one' or beside} if still else spoil.MOVES[kind]
    for i, hows in todo.items():
        new = [h for h in hows if not there(i, h)]
        if new:
            print(f'drawing the spoilt check{"s" * (len(new) > 1)} {i} {", ".join(new)} (once)', flush=True)
            with tempfile.TemporaryDirectory(dir=config.path('scratch'), ignore_cleanup_errors=True) as t:
                t = Path(t); other = spoil.STILL[i][1] if still and form == 'two' else i
                if still: d = spoil.standing(i, new[0], t / 'spoilt'); S = [Side(other, None, t / 'r'), Side(d, None, t / 's')]
                else: d = spoil.movement(i, spoil.CLIPS[i][kind], new, t / 'spoilt'); S = [Side(d, 'real', t / 'r')] + [Side(d, h, t / f's{h}') for h in new]
                P = draw(S, form == 'one', still, n)
                marks = sorted({str(x) for x in (i, other, *([] if still else spoil.CLIPS[i].values()))})
                for h, p in zip(new, P[1:]): write([P[0], p], stem(i, h), f'CHECK {i} {h}', asked, ['REAL', f'SPOILT {h}'], marks)
        out += [[f'{stem(i, h)}-{k}.png' for k in (1, 2)] for h in hows]
    return out


def main(a):
    from .options import split
    a, o = split(a, ('clip', 'as', 'n', 'spot', 'from'), ('same', 'two', 'check'))
    if 'check' in o:
        import shutil
        F = [f for q in ('pair one attack', 'pair one walk', 'pair one death', 'pair one still', 'pair two still') for f in (c[0] for c in checks(q))]; to = Path(a[0] if a else 'checks'); to.mkdir(parents=True, exist_ok=True); [shutil.copy(f, to / Path(f).name) for f in F]; print(f'{to.resolve()}: {len(F)} pictures, the real one above in each. See the fault yourself before you ask anybody'); return
    if len(a) != 3: print(__doc__); return
    if 'same' in o and 'two' in o: raise SystemExit('--same or --two, not both')
    make(a[0], a[1], a[2], o.get('clip'), o.get('as'), True if 'same' in o else False if 'two' in o else None, int(o.get('n', 16)), o.get('spot', 'arena'), int(o.get('from', 0)))
