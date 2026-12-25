"""A movement as a judge sees it: eight moments, evenly spread over the whole clip.

    osrs.py lineup FOLDER OUT --attack [--seed 1] [--clip gather_warn,gather] [--swap ID]      also --walk, --death
        OUT.png: four creatures one under another, each from the side (filled) and as a player sees it (one scale for the sheet), ours among three real ones; the answer in OUT.key.json; the
        question to ask is printed. --clip: which clip of ours (two with a comma: played one after the other, as a telegraph and its blow are). --swap ID: the control, that real one in the place of ours.
    --special --clip slam_warn,slam: a warning and its blow as one movement, the wait cut out, no seconds; beside whole specials of real bosses
    A PLAYER's movement (a gear folder with a clip of its own): `lineup FOLDER OUT --special`, also --attack: ours among three real ones of the same kind of weapon (one hand, two hands, a pole), all in the same clothes;
        --swap ITEM: that weapon with its own movement in the place of ours. The kind comes from the donor; "hold" in asset.json says another ("one", "two", "pole")
    shown(model, clip): what the eight moments show, in numbers (osrs.py check prints them for every attack)

The company is made of real clips that were looked at whole: not cut off half way, not gone after a third, no charge that ends where it does not begin."""
import json, math, random
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from . import config, stage
from .asset import Asset, game, read_clip
from .overlay import Overlay

N, CW, SH, PH, CAN = 8, 194, 150, 150, (640, 600)
# npc: (attack, death or None); by tiles. Not in it: shields, which judges pick whatever stands beside them (11697 10 of 10, 15500 10 of 14 and gone for one moment, 7700 39 times of 42, 7698 15 of 20, 15920 13 of 24, 626) so that ours goes unseen, and half a charge or half a body (13133, 15759, 15230)
REAL = {1: {14852: (12532, 12533), 14151: (11950, 11951), 14126: (11781, 11783), 12977: (12498, 12499), 12289: (9097, 9098), 11716: (9742, None),
            15437: (13495, None), 15438: (13477, None), 15425: (12636, None), 15430: (12855, None), 15433: (13063, None), 13028: (11049, None), 15429: (12980, None), 1338: (3467, None)},          # plain animals
        2: {15765: (14046, 14045), 16233: (14180, 14182), 15757: (14012, 14013), 14857: (12551, 12556), 14545: (12496, 12497), 12979: (12498, 12499), 13029: (11045, 11046), 14125: (10776, 10779), 12290: (9092, 9093),
            8471: (8158, None), 7144: (7226, None), 12223: (10340, None), 15413: (13011, None), 14520: (12390, None), 2075: (4666, None),
            12986: (6376, None), 14550: (7420, None), 13004: (5782, None), 2064: (1010, None), 7223: (4933, None), 2838: (4925, None), 2835: (49, None), 13001: (6254, None), 106: (6559, None)},          # plain animals
        3: {15770: (14047, 14048), 15502: (13644, 13642), 15504: (13654, 13652), 14859: (12551, 12556), 13680: (8004, 8005), 12817: (10892, 10894), 12819: (10903, 10895), 12812: (10843, 10846), 12424: (10340, 10346), 13528: (11354, 11360),
            11278: (9180, None), 6611: (9971, None), 13599: (11392, None), 240: (4679, None), 12336: (8942, None), 15389: (10843, None)},
        5: {14860: (12552, 12557), 10521: (8840, 8841), 10520: (8844, 8845), 8612: (8275, 8277), 12585: (8270, 8272), 3473: (6318, 6322), 12465: (10438, 10436), 13528: (11354, 11360), 14176: (12146, None), 3129: (6948, None), 12821: (10885, None)}}
PEOPLE = {15025: (13130, None), 13244: (8288, None), 15457: (8290, None), 11918: (8289, None), 13535: (7516, None), 11668: (10079, None), 12816: (11144, None), 13447: (10172, None), 11597: (10989, None), 13282: (12325, None), 14457: (10990, None)}          # fighters of human form with an attack of our years that fits what they hold: the company of a "figure"
# what bosses do now and then: a cast, a slam, a roar, whole from stand to stand (looked at 22 December). 3: three tiles; 5: four and up
# out, picked too often whatever stood beside them: 7561 (16 of 18), 6609, 15503, 6611 (3 of 4 and more), 7540 (Fable 8 of 11), 8094 (3 of 4)
SPECIAL = {3: {11278: 9189, 16254: 14059, 7221: 10700, 15615: 8223, 12288: 8835, 14859: 12553, 15770: 14050},
           5: {15621: 7787, 14146: 81, 11719: 9577, 12073: 9918, 11747: 9661, 8612: 8762, 12821: 10885, 11181: 8125, 3129: 6950, 13668: 11487, 14176: 12148, 7699: 7612}}
# what players do with a weapon now and then: {how it is held: {item: its special}}. Looked at whole on 25 December; out: the granite maul's (18 cycles, over before the second moment), the whip's (its plain blow), claws, thrown and shot things
PLAYER = dict(one={1215: 1062, 1305: 1058, 1434: 1060, 4587: 1872, 13576: 1378, 13265: 3300, 26219: 11222, 27690: 11275, 11061: 6147, 21009: 7515, 27660: 9963, 29589: 11138, 1377: 1056},
              two={11802: 7644, 11804: 7642, 11806: 7640, 11808: 7638, 21003: 11124, 28338: 10173, 10887: 5870, 13263: 3299, 7158: 3157, 11838: 1132, 26233: 9171},
              pole={3204: 1203, 1249: 1064, 11791: 7083, 24422: 8532, 22610: 8184})
# their plain blow, by the clips' own names: the game does not say which weapon plays which, only a server does
PLAIN = dict(one={1215: 376, 4587: 390, 1434: 401, 13265: 3297, 26219: 9471, 21009: 386, 27660: 245, 1377: 395, 24417: 4503, 22324: 8145},
             two={11802: 7045, 11804: 7054, 21003: 7516, 28338: 10171, 10887: 5865, 13263: 3298, 7158: 407, 4153: 1665, 22325: 8056, 4718: 2067},
             pole={3204: 440, 1249: 381, 4726: 2081, 4710: 2078, 22978: 8288, 11791: 414, 29796: 11513})
HEAD, TAIL = 40, 8                                                                          # of a warning longer than 60 cycles only its first 40 and its last 8 are shown (head=: more, for one that leaps or climbs in its warning): how long it stands and waits is the server's business, and gives ours away
NOT = {'walk': {14860}, 'attack': {15502, 14550, 2835, 12986, 13001, 7223}}                                                                        # shields: this walk was picked 11 times of 12, the aquanite's attack 5 of 6, pygmy hippo 8 of 8, camel 11 of 14, alpaca 4 of 4, scorpion 6 of 8, giant rat 6 of 10, whatever stood beside them (22 December). As specials 7561, 6609, 6611, 7540, 8094, 15503, 14709 were too, and are not in SPECIAL
KIN = ({12979, 12290, 14545, 12977, 12289}, {14857, 14859, 14860}, {15765, 15770}, {15500, 15504}, {12223, 12424})          # one clip under several bodies: never two of them on a sheet
DOES = dict(attack='they attack once, with whatever they fight with', walk='they walk, one stride', death='they die',
            special='they do the big thing they do now and then: a slam, a cast, a roar, a breath, with its wind-up and its way back (pure waiting has been cut out)')
DOES['player special'] = 'the special attack of the weapon in their hands, once, from the stand and back to it'; DOES['player attack'] = 'one plain blow with the weapon in their hands, from the stand and back to it'
QUESTION = """The picture you were given shows four game creatures, numbered 1 to 4 from top to bottom. Each has two strips of the same eight moments, from left to right in time (the seconds are written over them): above from the side, below as a player sees it. All four do the same kind of thing: {does}. Three of these four were animated by Jagex for Old School RuneScape, one was not. All are drawn by the same game client in the same light.

Whose MOVEMENT is not by Jagex, how sure are you, and what gives it away?

Judge how it moves: what leads and what follows, where the weight goes, what the feet, back, head and tail do, how the time is spread over the eight moments, whether it has force and character. How the model is cut or painted is not the question, and what kind of creature it is says nothing. Never answer from recognising a creature or its name. Look at the picture once or as often as you like; apart from this text and the one picture open no file, use no other tool, search nothing.

Answer in exactly this form and nothing else:
PICK: <1, 2, 3 or 4>
SURE: <0 to 100; 25 is a pure guess>
WHY: <one or two sentences: what in the movement gives it away, naming the moments and the part>
SECOND: <the number you would pick next>"""


def question(kind):
    """What a judge is asked about a movement."""
    q = QUESTION.format(does=DOES[kind]); q = q.replace('(the seconds are written over them)', '(numbered 1 to 8)') if kind == 'special' else q
    return q.replace('four game creatures', 'four people with a weapon each, all in the same clothes').replace('what the feet, back, head and tail do', 'what the feet, hips, back, head and the free hand do').replace('How the model is cut or painted is not the question, and what kind of creature it is says nothing. Never answer from recognising a creature or its name.', 'How the weapon looks is not the question. Never answer from recognising a weapon or its name.') if kind.startswith('player') else q


def without_wait(lengths, head=HEAD):
    """The cycles of clips played one after another (a warning, a blow, a way back) that are shown."""
    w = lengths[0] if len(lengths) > 1 and lengths[0] > 60 else 0; return [t for t in range(sum(lengths)) if not (w and head <= t < w - TAIL)]


def joined(asset, names, head=HEAD):
    """Those clips as one, without the wait: for `shown` and for a look."""
    S = set(without_wait([int(sum(asset.clip(n)['lengths'])) for n in names], head)); fr, ln, t = [], [], 0
    for n in names:
        k = asset.clip(n)
        for f, l in zip(k['frames'], k['lengths']):
            s = sum(1 for u in range(t, t + int(l)) if u in S); t += int(l)
            if s: fr.append(f); ln.append(s)
    return dict(k, frames=fr, lengths=ln)


def moments(T): return [round(i * (T - 1) / (N - 1)) for i in range(N)]


def shown(m, clip):
    """What the eight moments show. far, step: how far the body's points are from the first pose at most, and from one moment to the next (the middle one of the seven), as shares of the body's own spread;
    bend: how much of a pose one turn and shift of the whole body does NOT explain (mean of the eight); alike: how many of the seven steps show hardly any change."""
    from .check import poses
    f = m.F[m.solid()]; ar = np.linalg.norm(np.cross(m.V[f[:, 1]] - m.V[f[:, 0]], m.V[f[:, 2]] - m.V[f[:, 0]]), axis=1); w = np.zeros(len(m.V)); [np.add.at(w, f[:, i], ar / 3) for i in range(3)]; u = w > 0; w = w[u] / w.sum()
    P = [np.asarray(p, float)[u] for p in poses(m, clip)]; st = np.cumsum([0, *clip['lengths'][:-1]]); Q = [P[int(np.searchsorted(st, t, 'right')) - 1] for t in moments(int(sum(clip['lengths'])))]
    G = math.sqrt((w * ((P[0] - w @ P[0]) ** 2).sum(1)).sum()); d = lambda a, b: float(w @ np.linalg.norm(a - b, axis=1)) / G
    def bent(A, B):
        a, b = A - w @ A, B - w @ B; U, _, Vt = np.linalg.svd((a * w[:, None]).T @ b); return math.sqrt(float(w @ ((b - a @ (U @ np.diag([1, 1, np.sign(np.linalg.det(U @ Vt))]) @ Vt)) ** 2).sum(1))) / G
    C = [d(a, b) for a, b in zip(Q, Q[1:])]
    return dict(far=round(max(d(Q[0], q) for q in Q), 2), step=round(float(np.median(C)), 2), bend=round(float(np.mean([bent(Q[0], q) for q in Q])), 2), alike=int(sum(c < .1 for c in C)))


def _strips(C, size, spot='arena', overlay=None):
    """{name: (side strip, play strip, facts)} for C = [(name, npc or placed id, tiles, seq or [(seq, start)], cycles, and which eight cycles if not evenly spread)]."""
    at = lambda c: c[5] if len(c) > 5 else moments(c[4])
    s = stage.Scene(overlay.build() if overlay else None, spot); mid = s.at; H = []; T = []; one = dict(canvas=CAN, near=size + 3)
    for k, (_, p, z, q, *_) in enumerate(C):          # p: an npc, or {slot: item} of a person, each on a tile of their own (the client draws one player a tile). For a sheet one at a time: another tile is another ground behind him
        off = (3 * k, 0) if isinstance(p, dict) else (0, 0); T.append((mid[0] + off[0], mid[1] + off[1], mid[2])); H.append(s.player(','.join(str(i) for w, i in p.items() if w != 'stand'), off, 0, seq=q, stand=p.get('stand', 808)) if isinstance(p, dict) else s.npc(p, z, q))
    def shoot(i, name, v, t, z, only): s.at = T[i]; s.shoot(name, v, t, size, z, only=only, **one); s.at = mid
    for v in ('side', 'play'): [(shoot(i, ('b', i, v), v, [0], 1, []), shoot(i, (i, v), v, at(c), 1, [h])) for i, (c, h) in enumerate(zip(C, H))]
    r = s.run(); un = {(i, v): stage.union([stage.subject_box(x, r['b', i, v][0]) for x in r[i, v].values()], 0, CAN) for i in range(len(C)) for v in ('side', 'play')}; s.shots = []
    z = [max(.3, min(5, .94 * CW / (b[2] - b[0]), .94 * SH / (b[3] - b[1]))) for b in (un[i, 'side'] for i in range(len(C)))]
    for i, (c, h) in enumerate(zip(C, H)): shoot(i, i, 'side', at(c), z[i], [h])
    q = s.run(); out = {}
    def cut(im, b, k): x, y = round(max(0, min(im.width - CW, k * (b[0] + b[2]) / 2 - CW / 2))), round(max(0, min(im.height - SH, k * (b[1] + b[3]) / 2 - SH / 2))); return im.crop((x, y, x + CW, y + SH))
    for i, c in enumerate(C):
        a = Image.new('RGB', (CW * N, SH)); [a.paste(cut(x, un[i, 'side'], z[i]), (CW * n, 0)) for n, x in enumerate(q[i].values())]; p = Image.new('RGB', (CAN[0] * N, CAN[1])); [p.paste(x, (CAN[0] * n, 0)) for n, x in enumerate(r[i, 'play'].values())]; out[c[0]] = (a, p, dict(T=c[4], play=list(map(float, un[i, 'play']))))
    return out


def _real(ids, size, kind, spot):
    """Strips of real ones, drawn once and kept on this machine."""
    D = config.path('scratch') / 'moments'; D.mkdir(parents=True, exist_ok=True); g = game(); f = lambda i, e: D / f'{size}-{i}-{kind}-{spot}{e}'; C = []
    for i in ids:
        if f(i, '.json').exists(): continue
        d = g.npc(i); q = SPECIAL[size].get(i) if kind == 'special' else d['animations'][3] if kind == 'walk' else {**PEOPLE, **REAL[size]}.get(i, (None, None))[kind == 'death']
        if q is None: raise SystemExit(f'no {kind} known for {i} at {size} tiles. Known at {size}: ' + ', '.join(f'{k} {g.npc(k)["name"]}' for k, v in (SPECIAL[size] if kind == 'special' else {**(PEOPLE if size == 1 else {}), **REAL[size]}).items() if kind == 'special' or v[kind == 'death'] is not None) + '. Another one: add it to REAL in osrskit/moments.py when you have looked at it whole')
        C.append((i, i, d['size'], q, sum(read_clip(q)['lengths'])))
    for j in range(0, len(C), 4):
        for i, (a, p, k) in _strips(C[j:j + 4], size, spot).items(): a.save(f(i, '-side.png')); p.save(f(i, '-play.png')); f(i, '.json').write_text(json.dumps(k))
    return {i: (Image.open(f(i, '-side.png')), Image.open(f(i, '-play.png')), json.loads(f(i, '.json').read_text())) for i in ids}


def held(a):
    """one, two or pole: how the weapon of a gear asset is held."""
    from . import gear
    i = a.pieces['weapon'].get('donor'); n = gear.item(i)['name'].lower() if i else ''
    if a.d.get('hold'): return a.d['hold']
    return next((k for k, d in PLAYER.items() if i in d), None) or ('pole' if any(w in n for w in ('spear', 'halberd', 'staff', 'hasta', 'trident', 'pike', 'scythe', 'crook')) else 'two' if i and 5 in gear.item(i)['wear_positions'] else 'one')


REALS = dict(special=PLAYER, attack=PLAIN)


def _people(items, wear, kind, spot):
    """Strips of real weapons with their own special or blow, on a man in these clothes, kept like `_real`."""
    from . import gear
    D = config.path('scratch') / 'moments'; D.mkdir(parents=True, exist_ok=True); w = '.'.join(map(str, wear.values())); f = lambda i, e: D / f'p{i}-{kind}-{w}-{spot}{e}'; C = []
    for i in items:
        if f(i, '.json').exists(): continue
        an = gear.anims(i); q = next((d[i] for d in REALS[kind].values() if i in d), an.get('attack') if kind == 'attack' else None)
        if q is None: raise SystemExit(f'no {kind} known for {i} {gear.item(i)["name"]}. Known: ' + '; '.join(f'{k}: ' + ', '.join(f'{j} {gear.item(j)["name"]}' for j in d) for k, d in REALS[kind].items()))
        C.append((i, {**gear.dressed([i], wear), 'stand': an['stand']}, 1, q, sum(read_clip(q)['lengths'])))
    for c in C:
        for i, (a, p, k) in _strips([c], 1, spot).items(): a.save(f(i, '-side.png')); p.save(f(i, '-play.png')); f(i, '.json').write_text(json.dumps(k))
    return {i: (Image.open(f(i, '-side.png')), Image.open(f(i, '-play.png')), json.loads(f(i, '.json').read_text())) for i in items}


def player(folder, out, kind='special', seed=1, clip=None, swap=None, spot='arena'):
    """The same for a movement of a PLAYER's: ours among three real ones of the same kind of weapon."""
    from . import gear
    from .lineup import target, answer
    a = gear.Gear(folder); out = target(out); name = clip or kind
    if 'weapon' not in a.pieces: raise SystemExit(f'{a.name}: a movement is judged with the weapon it is made for, and this folder has none ("slot": "weapon")')
    if name not in a.d.get('anims', {}): raise SystemExit(f'{a.name} has no clip {name} in "anims"; it has {", ".join(a.d.get("anims", {}))}. Say which with --clip')
    if kind not in ('special', 'attack'): raise SystemExit('of a player: --special or --attack. A stand or a walk is looked at with `gear motion`')
    how = held(a); mine = {a.pieces['weapon'].get('donor'), *(i for ids in a.peers.values() for i in ids)}; pool = [i for i in REALS[kind][how] if i != swap]; R = random.Random(f'{a.name} {kind} {seed}'); C = R.sample(pool, 3); at = R.randrange(4); swap = random.Random(f'control {a.name} {kind} {seed}').choice([i for i in pool if i not in C]) if swap == 'turn' else swap; wear = {k: v for k, v in a.wear.items() if k != 3}
    real = _people([*C, *([swap] if swap else [])], wear, kind, spot)
    if swap: ours = real[swap]
    else: o = Overlay(); own = a.place(o); q = a.seqs[name]; T = sum(read_clip(a.anims[name])['lengths']); ours = _strips([('OURS', {**a.outfit(own), 'stand': a.seqs['stand']}, 1, q, T)], 1, spot, o)['OURS']
    rows = [real[i] for i in C]; rows.insert(at, ours); who = [f'{i} {gear.item(i)["name"]}' for i in C]; who.insert(at, f'CONTROL {swap}' if swap else 'OURS ' + a.name); sheet(rows, out + '.png'); print(question('player ' + kind), '\n')
    return answer(out, a.name, seed, at + 1, who, ('.png',), kind='player ' + kind)


def sheet(rows, out, seconds=True):
    """rows: [(side, play, facts)] from top to bottom. seconds: False when the length alone would tell."""
    try: big, small = ImageFont.truetype('arialbd.ttf', 30), ImageFont.truetype('arial.ttf', 13)
    except OSError: big, small = ImageFont.load_default(30), ImageFont.load_default(13)
    B = [r[2]['play'] for r in rows]; z = min(2, CW / (max(b[2] - b[0] for b in B) + 8), PH / (max(b[3] - b[1] for b in B) + 8)); W, H = CW / z, PH / z; o = Image.new('RGB', (46 + CW * N, 4 * (16 + SH + 4 + PH + 12)), (24, 25, 29)); d = ImageDraw.Draw(o); y = 0
    for i, (a, p, k) in enumerate(rows):
        d.text((12, y + 130), str(i + 1), font=big, fill=(255, 255, 255)); [d.text((50 + CW * n, y), f'{t * .02:.1f} s' if seconds else str(n + 1), font=small, fill=(200, 205, 215)) for n, t in enumerate(moments(k['T']))]; o.paste(a, (46, y + 16)); b = k['play']; cw = p.width // N
        x0, y0 = max(0, min(cw - W, (b[0] + b[2]) / 2 - W / 2)), max(0, min(p.height - H, (b[1] + b[3]) / 2 - H / 2))
        for n in range(N): o.paste(p.crop((round(cw * n + x0), round(y0), round(cw * n + x0 + W), round(y0 + H))).resize((CW, PH), Image.NEAREST if z >= 1 else Image.LANCZOS), (46 + CW * n, y + 16 + SH + 4))
        y += 16 + SH + 4 + PH + 12
    o.save(out)


def lineup(folder, out, kind='attack', seed=1, clip=None, swap=None, spot='arena', without=()):
    from .lineup import target, answer
    x = Asset(folder); out = target(out); POOL = {s: {i: (q, None) for i, q in d.items()} for s, d in SPECIAL.items()} if kind == 'special' else {1: PEOPLE} if x.d.get('kind') == 'figure' and kind == 'attack' else REAL; size = min(POOL, key=lambda s: (abs(s - x.d['size']), -s)); names = (clip or kind).split(','); R = random.Random(f'{x.name} {kind} {seed}'); g = game(); lost = [n for n in names if n not in x.d['clips']]
    if lost: raise SystemExit(f'{x.name} has no clip {", ".join(lost)}; it has {", ".join(x.d["clips"])}. Say which with --clip')
    pool = [i for i, q in POOL[size].items() if i != swap and i not in without and i not in NOT.get(kind, ()) and i not in x.d.get('peers', []) and (kind == 'walk' or q[kind == 'death'])]; kin = lambda i: next((n for n, k in enumerate(KIN) if i in k), -i)
    while True:
        C = R.sample(pool, 3)
        if len({kin(i) for i in C} | ({kin(swap)} if swap else set())) == 3 + bool(swap): break
    a = R.randrange(4)
    if swap == 'turn': own = {kin(i) for i in C}; rest = [i for i in pool if i not in C and kin(i) not in own]; swap = random.Random(f'control {x.name} {kind} {seed}').choice(rest or [i for i in pool if i not in C])
    real = _real([*C, *([swap] if swap else [])], size, kind, spot)
    if swap: mine = real[swap]
    else:
        o = Overlay(); p, cl = x.place(o); L = [int(sum(x.clip(n)['lengths'])) for n in names]; q = cl[names[0]] if len(names) == 1 else [(cl[n], sum(L[:i])) for i, n in enumerate(names)]; S = without_wait(L); mine = _strips([('OURS', p, x.d['size'], q, sum(L), *([[S[round(i * (len(S) - 1) / (N - 1))] for i in range(N)]] if kind == 'special' else []))], size, spot, o)['OURS']
    rows = [real[i] for i in C]; rows.insert(a, mine); who = [f'{i} {g.npc(i)["name"]}' for i in C]; who.insert(a, f'CONTROL {swap}' if swap else 'OURS ' + x.name); sheet(rows, out + '.png', kind != 'special'); q = question(kind); print(q, '\n')
    return answer(out, x.name, seed, a + 1, who, ('.png',), kind=kind)
