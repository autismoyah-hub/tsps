"""The blind test. Ours among three real ones of the same kind, size, build and years, in one place, light, view and pose, without names.

    osrs.py lineup FOLDER OUT [--n 4] [--seed 1] [--real 4]      writes OUT.png (still), OUT-walk.png (the walk, creatures only) and OUT.key.json (the answer)
    --bare, --memory: the tests of an idea before it is finished (bare.py)

The real ones are drawn by the seed from the dozen nearest in outline and size, never from those everybody knows (FAMOUS), so another seed is another line-up.
--swap ID (a room: --swap X,Y,PLANE; a set: --swap HELM,BODY,LEGS): the control. A real one stands where ours stood, among the same others, in the same place. Only the difference between the two counts.
--real N: no piece of ours at all, N real ones. A judge who is sure in one of these is not judging. Read craft/blind.md before believing any answer."""
import functools, json, math, random, re
from collections import Counter
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from . import config, stage
from .asset import Asset, game, read_clip
from .overlay import Overlay

_any = lambda s: re.compile("|".join(y.strip() for x in s.splitlines() for y in x.split("|") if y.strip()), re.I)
FAMOUS = _any(r"""zulrah|vorkath|\bjad\b|jal|tzhaar|tz-|tok-|ket-|yt-|callisto|artio|vet'?ion|calvar|venenatis|spindel|scorpia|chaos ele|cerberus|kraken|hydra|sire|
 |grotesque|dusk|dawn|corporeal|graardor|kree|zilyana|k'ril|\bnex\b|nylocas|verzik|maiden|bloat|sotetseg|xarpus|tekton|vasa|olm|muttadile|vespula|vanguard|vasilia|ice demon|akkha|ba-ba|
 |kephri|zebak|warden|obelisk|nightmare|phosani|sarachnis|skotizo|mole|kalphite|dagannoth (rex|prime|supreme)|barrelchest|hespori|mimic|obor|bryophyta|duke|leviathan|whisperer|vardorvis|
 |araxxor|sol heredit|manticore|colosseum|doom of|yama|hueycoatl|amoxliatl|moon|scurrius|tormented|gorilla|goblin|\bcow\b|chicken|\bimp\b|abyssal|dragon|demon|giant|kurask|gargoyle|
 |nechryael|dust devil|basilisk|cockatrice|aberrant|bloodveld|banshee|hellhound|wyvern|rock crab|sand crab|troll|ogre|ork|aviansie|bandos|zamorak|saradomin|armadyl|tempoross|wintertodt|
 |zalcano|gauntlet|hunllef|\bpet\b|cat|clue|yak|bear|unicorn|guard dog|terror|lizardman|cyclops|ent\b|penguin|gnome child|hans\b|bob\b|zombie|skeleton|ghost|null""")
KNOWN_GEAR = _any(r"""bronze|iron|steel|black|mithril|adamant|rune|gilded|dragon|dharok|verac|torag|guthan|karil|ahrim|bandos|armadyl|torva|masori|ancestral|justiciar|inquisitor|obsidian|graceful|void|
 |oathplate|virtus|crystal|3rd age|barrows|god|zamorak|saradomin|guthix|whip|godsword|scythe|elder maul|bulwark|bow|soulreaper|tentacle|blowpipe|santa|partyhat|proselyte|initiate|decorative|trimmed|\(|white|
 |fighter|rock-shell|spined|skeletal|hueycoatl|sunfire fanatic""")
TRIED = [12465, 14860, 6610, 14779, 14922, 13668,          # company for a boss of four tiles and more, where new ones of its build are too few. These: big beasts, picked no oftener than chance beside a five-tile ram (64 looks, trials/2026-12-23-fresh-boss-2); Callisto was picked 15 times of about 24 and is a shield
         2215, 5862, 14176, 3129, 12166, 8195, 8713, 7416]          # four and five tiles, upright and other: Graardor picked 3 times on 28 sheets, Cerberus 2 of 24, Araxxor 2 of 23, Yama 3 of 17, K'ril 3 of 16, Duke Sucellus 2 of 10, Bryophyta 1 of 4, Sarachnis 5 of 22, Obor 6 of 24 (trials/2026-12-24-old-leaven, 2026-12-22-whole-toothwalker)
ROOMS = [(3205, 3417, 0), (3101, 3511, 0), (3316, 3164, 0), (2568, 3083, 0), (3233, 3292, 0), (2716, 3472, 0)]          # inside real furnished rooms whose walls close; they are moved into our field, see field()
GRID = 40
SHIELDS = {6503, 12490, 4708, 406, 6604, 1072, 1734, 9258, 15625, 15742, 7409, 11246, 9289, 12817, 15504, 13815, 13004, 13031, 12596, 14147, 12077, 13968, 15430, 14703, 14126, 14707, 11747, 13812, 12812, 15759}          # real creatures that judges pick 40 to 80% of the time (217 sheets): beside one, ours is hardly looked at and any count flatters. One may shield before one model only (Opus took the Minotaur 12812 on 20 of 22 sheets, Fable the Impaler deer 15759 on 17 of 22): look, by model, who is picked INSTEAD after the first twenty answers
SHIELD_ROOMS = [(2594, 3106, 0), (3228, 3291, 0), (2613, 3476, 0)]          # picked 10 times of 13


# ---------------------------------------------------------------- choosing the real ones
def shadow(m, V, half, top):
    """Outline from the side and from the front as filled squares of one fixed scale, so that two outlines agree only if the size does too."""
    out = []; F = m.F[m.solid()]; V = V * [1, -1, 1]
    for ax in (2, 0):
        im = Image.new('1', (GRID, GRID)); d = ImageDraw.Draw(im); P = np.stack([(V[:, ax] / half + 1) * GRID / 2, GRID - 1 - V[:, 1] / top * (GRID - 1)], 1)
        for f in F: d.polygon([tuple(P[i]) for i in f], fill=1)
        out.append(np.asarray(im).copy())
    return np.array(out)


def standing(m, seq, scale):
    c = read_clip(seq) if seq is not None and seq not in (-1, 65535) else None
    V = m.V if not c or not c['frames'] else m.posed(*c['frames'][0]).astype(float)
    return V * np.array([scale[0], scale[1], scale[0]]) / 128


def feet(P, size):
    """How many separate places touch the ground: two for a man, three or four for a bull, seven and more for a spider, none for a thing that floats or swims (a shark lies a tile under the ground), one for a slug."""
    h = np.ptp(P[:, 1]); G = P[P[:, 1] > P[:, 1].max() - .07 * h][:, (0, 2)]; far = max(12, .14 * max(np.ptp(P[:, 0]), np.ptp(P[:, 2]))); n = 0; left = list(range(len(G)))
    while left:
        n += 1; todo = [left.pop()]
        while todo:
            t = todo.pop(); near = [i for i in left if np.hypot(*(G[i] - G[t])) < far]; left = [i for i in left if i not in near]; todo += near
    return n if abs(P[:, 1].max()) < .12 * size * 128 else 0


def facts(m, V, size=1):
    P = V[np.unique(m.F[m.solid()])]; return dict(feet=feet(P, size), size=[round(float(x), 1) for x in np.ptp(P, 0)], tris=int(m.solid().sum()), colours=len(set(m.C[m.solid()].tolist())))


def pool(size, human=False):
    """Every different animal of this footprint that stands and walks: outline, size, detail, years. Counted once, kept in the scratch folder."""
    f = config.path('scratch') / f'lineup4_{size}{"h" if human else ""}.npz'
    if f.exists():
        z = np.load(f, allow_pickle=True); return z['rows'].tolist(), z['masks']
    g = game(); rows, masks, seen = [], [], set(); half, top = size * 128 * .95, size * 128 * 1.7 if size > 1 else 260
    for i, d in g.npcs().items():
        if d['size'] != size or not d['models'] or d['animations'][0] == -1 or d['animations'][3] == -1 or FAMOUS.search(d['name']) or (human and d['animations'][0] != 808): continue
        k = tuple(d['models']) if not human else (tuple(d['models']), str(d['recolor']))
        if k in seen or d['name'] in seen: continue
        seen |= {k, d['name']}
        try: m = g.body(i); V = standing(m, d['animations'][0], d['scale']); x = facts(m, V, size)
        except Exception: continue
        if x['tris'] < 60: continue
        rows.append(dict(id=i, name=d['name'], model=max(d['models']), level=d.get('level', 0), **x)); rows[-1].update(idle=d['animations'][0], man=not human and g.seq_base(d['animations'][0]) == 0); masks.append(shadow(m, V, half, top))
        if human and len(rows) > 900: break
    np.savez_compressed(f, rows=np.array(rows, object), masks=np.array(masks)); return rows, np.array(masks)


def unlike(p, q):
    """How different two bodies are built, 0 for alike, 1 for twice as high (or nearly three times as wide) for its length. What floats is unlike what stands, a spider unlike a dog, a snake unlike both."""
    a, b = p['size'], q['size']; r = lambda s, i: math.log2(max(1, s[i]) / max(1, s[2])); kind = lambda k: 0 if k == 0 else 1 if k == 1 else 2 if k < 7 else 3; return max(abs(r(a, 1) - r(b, 1)), .7 * abs(r(a, 0) - r(b, 0))) + (1 if {kind(p['feet']), kind(q['feet'])} == {1, 2} else 2) * (kind(p['feet']) != kind(q['feet']))


@functools.lru_cache(maxsize=None)
def disc(i):
    """Does this real one stand on the game's dark see-through patch?"""
    from .tells import tells
    return bool(tells(game().body(i))['shadow'])


def fits(p, q):
    """May these two stand on one sheet? Not a mouse, nor one twice as long, nor one of a fifth of the bulk (a wolf beside a giant badger)."""
    r = [math.log2(max(1, a) / max(1, b)) for a, b in zip(p, q)]; return max(abs(r[1]), abs(r[2])) <= 1 and abs(sum(r)) <= math.log2(5)


def nearest(a, seed, n, real=False, wide=12, shields=True):
    """n real animals by the seed, out of a company of at most `wide` that is OF OUR YEARS (models from "lineup_from", 49000) AND OF OUR KIND (`unlike` under 1: as high and as wide for its length, on feet or not, few legs or many),
    the nearest in outline first. Too few of those: the same of a footprint one tile larger or smaller, then others of our years, then older ones of our kind, and it says so. NEVER one less than half as high or as long or of a fifth of the bulk, nor so much larger:
    a mouse beside a giant tells who is ours. "lineup": [ids] in asset.json chooses by eye instead."""
    g = game(); size = a.d.get('size', 1); human = a.d['clips'].get('idle') == 808; body = a.body(); c = a.clip('idle') if 'idle' in a.d['clips'] else dict(frames=[])
    V = body.V if not c['frames'] else body.posed(*c['frames'][0]).astype(float); V = V * np.array([a.d['scale'][0], a.d['scale'][1], a.d['scale'][0]]) / 128; x = facts(body, V, size)
    new = a.d.get('lineup_from', 49000); need = wide if wide > 12 else max(n + 3, 6); rows, sc = [], []          # models of the last two years: among older ones even a real new creature is picked every time
    for z in (size, *([] if human else [q for q in (size + 1, size - 1) if q > 0])):
      if z != size and sum(t[0] == 0 for t in sc) >= need: break          # enough of our own footprint
      S = shadow(body, V, z * 128 * .95, z * 128 * 1.7 if z > 1 else 260); rz, M = pool(z, human); rows += rz
      for r, m in zip(rz, M):
        if r['id'] in SHIELDS or r['name'].startswith('<col') or not human and r.get('man') and r['level'] == 0: continue          # townspeople are no company for a beast
        iou = [(m[k] & S[k]).sum() / max(1, (m[k] | S[k]).sum()) for k in (0, 1)]; ratio = [math.log2(max(1, p) / max(1, q)) for p, q in zip(r['size'], x['size'])]; young = human or r['model'] >= new or r['id'] >= 13500; d = 0 if human else unlike(r, x)
        if not human and not fits(r['size'], x['size']): continue
        sc.append((0 if young and d < 1 else 1 if young and d < 2 else 2 if d < 1 else 3, -(np.mean(iou) - .15 * abs(math.log2(r['tris'] / x['tris'])) - .1 * max(map(abs, ratio)) - .5 * d - (0 if young else .35 * (new - r['model']) / new)), r['id'], r))
    sc.sort(key=lambda t: t[:3]); one = set(); sc = [t for t in sc if human or not ((t[3]['idle'], t[3]['tris']) in one or one.add((t[3]['idle'], t[3]['tris'])))]          # one body in several paints counts once
    if not human and size > 3 and x['feet'] > 1 and sum(t[0] == 0 for t in sc) < need:
        have = {t[2] for t in sc if t[0] == 0}
        for i in TRIED:
            d = g.npc(i); m = g.body(i); r = dict(id=i, name=d['name'], model=max(d['models']), level=d.get('level', 0), idle=d['animations'][0], **facts(m, standing(m, d['animations'][0], d['scale']), d['size']))
            if i not in have and fits(r['size'], x['size']): sc = [t for t in sc if t[2] != i] + [(.5, unlike(r, x), i, r)]
        sc.sort(key=lambda t: t[:3])
    kept = [t for t in sc if t[0] == 0][:wide]; kept += sc[len(kept):][:max(0, need - len(kept))] if len(kept) < need else []; best = [t[3] for t in kept]; R = random.Random(f'{a.name}{seed}')          # an odd one more is worse than a small company: seven are enough for eight sheets
    if a.d.get('lineup'): by = {r['id']: r for r in rows}; no = [i for i in a.d['lineup'] if i not in g.npcs() or not g.npc(i)['models'] or g.npc(i)['animations'][0] == -1]; no and print(f'left out of your "lineup": {no}, no such creature or it has no stand'); bad = [i for i in a.d['lineup'] if i in SHIELDS]; best = [by.get(i) or dict(id=i, name=g.npc(i)['name'], idle=i) for i in a.d['lineup'] if i not in SHIELDS and i not in no] + [r for r in best if r['id'] not in a.d['lineup']][:max(0, n - sum(i not in SHIELDS and i not in no for i in a.d['lineup']))]; bad and print(f'SHIELDS in your "lineup": {bad}. Judges pick these whatever stands beside them: ' + 'left out of this sheet')          # chosen by eye: better than the measure
    old = [r['id'] for r in best if max(g.npc(r['id'])['models']) < new and r['id'] < 13500]          # a new creature may be built of old numbers (Yama)
    if not human:
        rank = {t[3]['id']: t[0] for t in kept}; few = any(v >= 1 for v in rank.values()); say = lambda k: ', '.join(f"{r['id']} {r['name']}" for r in best if rank.get(r['id'], 0) == k)
        print(f'company ({"your lineup" if a.d.get("lineup") else "of our years and kind"}): {say(0) or "nobody"}' + (f'; tried beside bosses of ours and picked no oftener than chance: {say(.5)}' if say(.5) else '') + (f'; of our years, built otherwise: {say(1)}' if say(1) else '') + (f'; of our kind, OLDER than model {new}: {say(2)}' if say(2) else '') + (f'; neither: {say(3)}' if say(3) else '') + ('. On a dark see-through disc: ' + (', '.join(str(r['id']) for r in best if disc(r['id'])) or 'none of them')) + ('' if a.d.get('lineup') or not few else '. Too few are left: craft/blind.md, "When too few real ones are left"'))
    if old and not human and a.d.get('lineup'): print(f'{len(old)} of {len(best)} in this company are older than model {new}: {old}. The newest look is picked for being new: take them out, or say "lineup_from"')
    if best and not human and all('size' in r for r in best):
        big = [x['size'][i] / max(1, float(np.median([r['size'][i] for r in best]))) for i in (2, 1)]; max(big) > 1.3 and print(f'ours is {big[0]:.1f} times as long and {big[1]:.1f} times as high as the middle one of them: size alone may give it away')
    if len(best) < n: raise SystemExit(f'only {len(best)} real ones fit: name some in asset.json, "lineup": [npc ids]')
    R.shuffle(best); return apart(best, n, human), best, x


def apart(best, n, human=False):
    """The first n: no two of one family (the same idle), as long as there is a choice: a pair makes the others stand out."""
    pick = []
    for r in best + best:
        if len(pick) < n and r not in pick and (human or len({b['idle'] for b in best}) < n or r['idle'] not in [q['idle'] for q in pick]): pick.append(r)
    return pick


# ---------------------------------------------------------------- pictures
def number(d, x, y, n, big=26):
    try: f = ImageFont.truetype('arial.ttf', big)
    except OSError: f = ImageFont.load_default(big)
    d.text((x, y), str(n), fill=(255, 255, 255), font=f)


def sheet(cols, out, across=True, gap=6):
    """cols: one list of pictures a candidate. across: candidates are columns; else rows."""
    n = len(cols); k = len(cols[0]); w = [max(c[j].width for c in cols) for j in range(k)]; h = [max(c[j].height for c in cols) for j in range(k)]
    if across:
        W, H = max(w), sum(h) + gap * k; o = Image.new('RGB', (n * (W + gap) + gap, 34 + H), (24, 25, 29)); d = ImageDraw.Draw(o)
        for i, c in enumerate(cols):
            x, y = gap + i * (W + gap), 34; number(d, x + W // 2 - 8, 2, i + 1)
            for j, im in enumerate(c): o.paste(im, (x + (W - im.width) // 2, y)); y += h[j] + gap
    else:
        o = Image.new('RGB', (34 + sum(w) + gap * k, n * (max(h) + gap) + gap), (24, 25, 29)); d = ImageDraw.Draw(o)
        for i, c in enumerate(cols):
            x, y = 34, gap + i * (max(h) + gap); number(d, 8, y + max(h) // 2 - 14, i + 1)
            for im in c: o.paste(im, (x, y)); x += w[0] + gap
    o.save(out); return out


def shuffle(cast, seed, name):
    """The place of ours: a different hash than the choice of the real ones, so that it says nothing."""
    R = random.Random(f'place {name} {seed}'); c = list(cast); R.shuffle(c); return c


def turned(what): raise SystemExit(f'--swap turn: the {what} has nobody left whose turn it could be: name a real one, --swap ID')


def troupe(a, n, seed, real, swap, ours, shields=True):
    """Who stands where: [(who, npc id, its idle and walk, footprint)] and what the answer file says of the choice. ours(): the same four for our piece."""
    peers, best, mine = nearest(a, seed, real or n - 1, shields=shields); g = game(); cast = [] if real or swap else [ours()]
    if swap == 'turn': own = {r['idle'] for r in peers}; rest = [r for r in best if r not in peers]; swap = (next((r['id'] for r in rest if r['idle'] not in own), rest[0]['id'] if rest else None),); swap[0] or turned('company of this piece')
    if swap:
        if swap[0] in [r['id'] for r in peers]: raise SystemExit(f'{swap[0]} stands in this company already: another --swap, or another seed')
        d = g.npc(swap[0]); cast = [('SWAP', swap[0], dict(idle=d['animations'][0], walk=d['animations'][3]), d['size'])]
    for r in peers: d = g.npc(r['id']); cast.append((r, r['id'], dict(idle=d['animations'][0], walk=d['animations'][3]), d['size']))
    return shuffle(cast, seed, a.name), dict(nearest=[f"{b['id']} {b['name']}" for b in best], facts=mine, swap=swap)


def window(im, b, W, T):
    """A picture of one size round the animal whose box (at 512 wide) is b, kept inside the picture."""
    k = im.width / 512; x, y = k * (b[0] + b[2]) / 2 - W / 2, k * (b[1] + b[3]) / 2 - T / 2; x, y = round(max(0, min(im.width - W, x))), round(max(0, min(im.height - T, y))); return im.crop((x, y, x + W, y + T))


BIG = (820, 620)          # everybody is measured in a picture larger than a player's, so that a giant is measured whole


def frame(s, name, view, ticks, size, z, b, W, T, **kw):
    """Shoot a creature z times as large with room for a window of W x T round it. b: its box in a BIG picture at 1x. cut() takes the window out."""
    c = [abs((b[i] + b[i + 2]) / 2 - BIG[i] / 2) for i in (0, 1)]; s.shoot(name, view, ticks, size, z, canvas=(max(512, 2 * c[0] + W / z + 4), max(334, 2 * c[1] + T / z + 4)), **kw)


def cut(im, z, b, W, T):
    x, y = (round(im.size[i] / 2 + z * ((b[i] + b[i + 2]) / 2 - BIG[i] / 2) - (W, T)[i] / 2) for i in (0, 1)); return im.crop((x, y, x + W, y + T))


def creatures(a, out, n, seed, real, spot='arena', width=1480, swap=None):
    o = Overlay(); size = a.d.get('size', 1); cast, more = troupe(a, n, seed, real, swap, lambda: ('OURS', *a.place(o), size)); s = stage.Scene(o.build(), spot)
    clip = lambda c, k: (a.clip(k) if k in a.d['clips'] else dict(lengths=[])) if c[0] == 'OURS' else dict(lengths=[]) if c[2][k] == -1 else read_clip(c[2][k]); moves = (real or 'walk' in a.d['clips']) and all(c[0] == 'OURS' or c[2]['walk'] != -1 for c in cast)          # no walk (a blockout of ours, a real boss that never leaves his place): stills only
    go = lambda q: None if q == -1 else q
    H = [(s.npc(c[1], c[3], go(c[2].get('idle'))), s.npc(c[1], c[3], go(c[2].get('walk')))) for c in cast]; T = [sum(clip(c, 'walk')['lengths']) or 60 for c in cast]; steps = [[round(t * k / 6) for k in range(6)] for t in T]; V = ('front34', 'rear34b', 'play')
    for v in V:
        s.shoot(('b', v), v, [0], size, 1, only=[], canvas=BIG)
        for i, h in enumerate(H): s.shoot((i, v), v, [0], size, 1, only=[h[0]], canvas=BIG)
    kw = dict(near=size + 3); s.shoot('bw', 'side', [0], size, 1, only=[], canvas=BIG, **kw)
    for i, h in enumerate(H): s.shoot((i, 'w'), 'side', steps[i], size, 1, only=[h[1]], canvas=BIG, **kw)
    r = s.run(); one = lambda x: list(x.values())[0]; n = len(cast); cell = (width - 6 * (n + 1)) // n
    # once more, each now as large as its place in the sheet: enlarged by the client, not by us, and all of one size on the sheet, whatever their size in the world.
    # The last row is the play view at one scale for all, twice what a player sees.
    H1, tall = 340, 190; own = {(i, v): stage.subject_box(one(r[i, v]), one(r['b', v])) for i in range(n) for v in V}; walk_ = {i: stage.union([stage.subject_box(x, one(r['bw'])) for x in r[i, 'w'].values()], 0, BIG) for i in range(n)}
    fill = lambda b, W, T: max(.3, min(6, .92 * W / (b[2] - b[0]), .92 * T / (b[3] - b[1]))); wide = (width - 70) // 6
    s.shots = []; pb = stage.union([own[i, 'play'] for i in range(n)], 5, BIG); zp = min(2, cell / (pb[2] - pb[0]))
    for i, h in enumerate(H):
        for v in V[:2]: frame(s, (i, v), v, [0], size, fill(own[i, v], cell, H1), own[i, v], cell, H1, only=[h[0]])
        frame(s, (i, 'w'), 'side', steps[i], size, fill(walk_[i], wide, tall), walk_[i], wide, tall, only=[h[1]], **kw)
    q = s.run()
    play = lambda i: (lambda im: im.resize((round(im.width * zp), round(im.height * zp)), 0))(one(r[i, 'play']).crop(pb))
    sheet([[cut(one(q[i, v]), fill(own[i, v], cell, H1), own[i, v], cell, H1) for v in V[:2]] + [play(i)] for i in range(n)], f'{out}.png'); moves and sheet([[cut(q[i, 'w'][t], fill(walk_[i], wide, tall), walk_[i], wide, tall) for t in steps[i]] for i in range(n)], f'{out}-walk.png', across=False)
    return cast, more


def objects(a, out, n, seed, real, spot='arena', width=1480, swap=None):
    """The real ones: things of the names of the asset's peers and of its footprint, a dozen nearest in size."""
    from .model import Model
    g = game(); names = {g.obj(p)['name'] for p in a.d['peers']}; body = a.body(); x = facts(body, body.V); size = tuple(a.d.get('size', [1, 1])); C, seen = [], set()
    for i, d in g.objs().items():
        if d['name'] not in names or tuple(d['size']) != size or not d['models'] or tuple(d['models']) in seen or (d.get('shapes') and 10 not in d['shapes']): continue
        seen.add(tuple(d['models']))
        try: m = Model.combine([g.model(k) for k in d['models']]); y = facts(m, m.scaled(d['scale']))
        except Exception: continue
        C.append((sum(abs(math.log2(max(1, p) / max(1, q))) for p, q in zip(y['size'], x['size'])) + .3 * abs(math.log2(max(1, y['tris']) / x['tris'])), dict(id=i, name=d['name'], **y)))
    best = [r for _, r in sorted(C, key=lambda t: t[0])[:12]]; R = random.Random(f'{a.name}{seed}')
    if len(best) < (real or n - 1): raise SystemExit(f'only {len(best)} real things called {", ".join(sorted(names))} of size {size}: name more peers in asset.json')
    o = Overlay(); pick = R.sample(best, real or n - 1)
    if swap and swap != 'turn' and swap[0] in [r['id'] for r in pick]: raise SystemExit(f'{swap[0]} stands in this company already: another --swap, or another seed')
    if swap == 'turn': swap = (next((r['id'] for r in best if r not in pick), None),); swap[0] or turned('company of this thing')
    cast = ([('SWAP', swap[0])] if swap else [] if real else [('OURS', a.place(o)[0])]) + [(r, r['id']) for r in pick]; cast = shuffle(cast, seed, a.name); cache = o.build(); V = ('front34', 'side', 'play'); pics = []
    for z in (1, 0):
        scenes = []
        for c in cast:
            s = stage.Scene(cache, spot); s.thing(c[1], size, 0, 10, 1); scenes.append(s)
            for v in V: k = 1 if z else Z[v]; s.shoot(('b', v), v, [0], size, k, up=80); s.shoot(v, v, [1], size, k, up=80)
        r = [{k: list(v.values())[0] for k, v in p.items()} for p in stage.many(scenes)]
        if z: box = {v: stage.union([stage.subject_box(p[v], p['b', v]) for p in r], 5, (512, 334)) for v in V}; Z = {v: min(4 if v != 'play' else 2, (width // len(cast) - 8) / (box[v][2] - box[v][0]), 380 / (box[v][3] - box[v][1])) for v in V}
    sheet([[p[v].crop(tuple(round(q * Z[v]) for q in box[v])) for v in V] for p in r], f'{out}.png'); return cast, dict(nearest=[f"{b['id']} {b['name']}" for b in best], shown='thing', swap=swap)


def real_gear(G, wide=14):
    """Real outfits (helm, body, legs of one name) or, for a weapon, real weapons held as ours is: the nearest in detail, none of the ones everybody wears."""
    from . import gear
    g = game(); f = config.path('scratch') / 'lineup_items.json'
    if not f.exists():
        t = {}
        for i in g.configs(10):
            try: d = gear.item(i)
            except Exception: continue
            w = d.get('wear_positions') or [-1]
            if w[0] in (0, 3, 4, 7) and d['name'] and not KNOWN_GEAR.search(d['name']): t[i] = [d['name'], list(w)]
        f.write_text(json.dumps(t))
    t = {int(k): v for k, v in json.loads(f.read_text()).items()}; tri = lambda i: int(gear.worn(i).solid().sum()); out = {}
    if 'weapon' in G.pieces:
        two = 5 in gear.item(G.pieces['weapon'].get('donor'))['wear_positions']; mine = gear.Model.load(G.dir / G.pieces['weapon']['male']) if hasattr(gear, 'Model') else None; L = max(np.ptp(mine.V, 0)); nt = int(mine.solid().sum()); C = []
        for i, (n, w) in t.items():
            if w[0] != 3 or (5 in w) != two or n in out: continue
            try: m = gear.worn(i)
            except Exception: continue
            l = max(np.ptp(m.V, 0)); s = abs(math.log2(l / L)) * 2 + abs(math.log2(max(1, m.solid().sum()) / nt)) * .5
            if gear.anims(i)['stand'] == 808 and two: s += .5
            out[n] = [i]; C.append((s, n))
        return {n: out[n] for _, n in sorted(C)[:wide]}
    stem = lambda n: re.sub(r"\b(platebody|platelegs|plateskirt|chainbody|full helm|helm|helmet|med helm|body|legs|chestplate|chestguard|tassets|greaves|cuirass|leggings|coif|chaps|hood|mask|hat|top|bottoms?|robe|skirt|hauberk|faceguard|tunic|trousers|legguards|guard|jacket|garb|coat|platemail|headgear|face mask)\b", '', n, flags=re.I).strip().lower()
    by = {}
    for i, (n, w) in t.items(): by.setdefault(stem(n), {}).setdefault(w[0], []).append(i)
    mine = sum(int(gear.Model.load(G.dir / p['male']).solid().sum()) for p in G.pieces.values()); C = []
    for k, s in by.items():
        if not k or not {0, 4, 7} <= set(s): continue
        b = s[4][0]; near = [min(s[j], key=lambda i: abs(i - b)) for j in (0, 4, 7)]
        if max(abs(i - b) for i in near) > 12: continue
        try: C.append((abs(math.log2(sum(map(tri, near)) / mine)), k, near))
        except Exception: continue
    return {k: n for _, k, n in sorted(C)[:wide]}


def gears(folder, out, n, seed, real, spot='arena', width=1480, swap=None):
    from . import gear
    G = gear.Gear(folder); best = G.d.get('lineup') or real_gear(G); R = random.Random(f'{G.name}{seed}'); pick = R.sample(sorted(best), real or n - 1); o = Overlay()
    if swap == 'turn': k = next((k for k in sorted(best) if k not in pick), None) or turned('company of this gear'); swap = tuple(best[k])
    cast = gear._cast(G, o, (), {**({'the control': list(swap)} if swap else {}), **{k: best[k] for k in pick}}, 'm')
    if real or swap: cast = cast[1:]
    names = (['SWAP'] if swap else ['OURS'] if not real else []) + [dict(id=best[k], name=k) for k in pick]; cast = shuffle(list(zip(names, cast)), seed, G.name); weapon = 'weapon' in G.pieces
    big, small = gear.draw([c for _, c in cast], o.build(), ('front34', 'rear34'), 3 if weapon else 4, () if weapon else ('front34',), spot=spot, wide=weapon); cols = []
    for b, s in zip(big, small): cols.append([b[0], b[1]] + b[2:] + [s[0].resize((s[0].width * 2, s[0].height * 2), 0)])
    sheet(cols, f'{out}.png'); return [(c[0],) for c in cast], dict(nearest=[f'{k} {v}' for k, v in best.items()], shown='held' if weapon else 'worn', swap=swap)


def field(d):
    """Any room, ours or real, alone in one field on one floor. A REAL hut stood in our bare field was picked 4 times of 4, 77 to 88 sure: the setting gives a room away."""
    w, h = d['room']; T = [dict(use=1276, at=a) for a in ([w // 2 - 11, h // 2 + 4], [w // 2 + 8, h // 2 + 5], [w // 2, h // 2 + 9])]          # as far from the middle for a small room as for a big one
    d['pieces'] = [p for p in d['pieces'] if p['use'] not in (1276, 1124) and (p.get('shape', 10) < 10 and -1 <= p['at'][0] <= w and -1 <= p['at'][1] <= h or 0 <= p['at'][0] < w and 0 <= p['at'][1] < h)] + T; f = d.get('floor') or {}
    d['floor'] = dict(rgb='4a3a28', overlay=4, outside='3f5a1c', without=f.get('without', [])); d.pop('land', None); d.pop('at', None); d.update(players=[], actors=[], effects=[], look_at=[w / 2, h / 2]); return d


def moved(X, Y, Z):
    """A real room as an ensemble: everything inside the walls that close round this tile, and the walls."""
    from . import scenery
    L = scenery.standing_at(X, Y, Z, reach=11); wall = {}; solid = set(); side = ((-1, 0), (0, 1), (1, 0), (0, -1))
    for _, _, x, y, sh, r in L:
        if sh in (0, 2): wall.setdefault((x, y), set()).update({r} if sh == 0 else {r, (r + 1) % 4})
        elif sh in (1, 3, 9): solid.add((x, y))
    def fill(t):
        seen, todo = set(), [t]
        while todo:
            t = todo.pop()
            if t in seen or t in solid: continue
            if max(map(abs, t)) > 10: return set()
            seen.add(t)
            for k, (a, b) in enumerate(side):
                u = t[0] + a, t[1] + b
                if k not in wall.get(t, ()) and (k + 2) % 4 not in wall.get(u, ()): todo.append(u)
        return seen if 20 <= len(seen) <= 110 else set()
    I = max((fill((a, b)) for a in range(-3, 4) for b in range(-3, 4)), key=len)
    if not I: raise SystemExit(f'no closed room round {X},{Y},{Z}')
    def trim(l, x, y, sh, r):
        """The wall of the house next door is a stub in our field, and judges take the room without stubs for the false one: (shape, turn) of what is ours of it, or None."""
        if (x, y) in I or sh not in (0, 2): return sh, r
        k = [q for q in ([r, (r + 1) % 4] if sh == 2 else [r]) if (x + side[q][0], y + side[q][1]) in I]; has = game().obj(l)['shapes'] or []
        return None if not k else (0, k[0]) if sh == 2 and len(k) == 1 and 0 in has else (sh, r)
    ring = {(x + a, y + b) for x, y in I for a in (-1, 0, 1) for b in (-1, 0, 1)} - I; x0, y0 = min(x for x, _ in I) - 1, min(y for _, y in I) - 1; w, h = max(x for x, _ in I) + 2 - x0, max(y for _, y in I) + 2 - y0
    return dict(name=f'{X},{Y}', kind='workshop', room=[w, h], walls=None, floor=dict(without=[[a, b] for a in range(w) for b in range(h) if (a + x0, b + y0) not in I]),
                pieces=[dict(use=l, at=[x - x0, y - y0], shape=q[0], rot=q[1]) for l, _, x, y, sh, r in L if ((x, y) in I or ((x, y) in ring and (sh < 4 or sh == 9))) and (q := trim(l, x, y, sh, r))])


@functools.lru_cache(None)
def _painted(lid):
    """(sum of face colour x area, area) of a thing's faces; a texture counts as the game's own mean colour of it."""
    from . import colour
    g = game()
    try:
        d = g.obj(lid) if not isinstance(lid, str) else None; m = Asset(lid).body() if d is None else g.model(next((x for x, s in zip(d['models'], d['shapes'] or [10]) if s in (0, 2, 3, 9)), d['models'][0]))
    except Exception: return np.zeros(3), 0.
    if not len(m.F): return np.zeros(3), 0.
    T = m.V[m.F].astype(float); A = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) * m.solid(); x = m.d.get('face_textures') or [-1] * len(m.F); tex = g.c.files(9, 0) if max(x) >= 0 else {}
    C = np.array([colour.rgb(int.from_bytes(tex[q][2:4], 'big') if q in tex else c) for q, c in zip(x, m.C)], float); return (C * A[:, None]).sum(0), float(A.sum())


@functools.lru_cache(None)
def _ghost(lid):
    d = game().obj(lid)
    try: m = game().model(d['models'][-1])
    except Exception: return True
    return m.solid().sum() < .5 * len(m.F)


@functools.lru_cache(None)
def _cave(lid):
    """A wall that is rock or carries a roof, not masonry: it has a wide top."""
    d = game().obj(lid)
    try: m = game().model(next((x for x, s in zip(d['models'], d['shapes'] or [10]) if s == 0), d['models'][0]))
    except Exception: return True
    if not len(m.F): return True
    T = m.V[m.F].astype(float); return .25 * abs(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])[:, 1]).sum() > 5000


def wall_rgb(ids):
    """What colour a wall looks: the area-weighted mean over its pieces."""
    S = [_painted(i) for i in ids]; return (sum(s for s, _ in S) / max(1e-9, sum(w for _, w in S))).tolist()


def houses():
    """Every furnished room of the real map whose walls close: its middle, size, number of standing things, wall colour. Counted once (a minute), kept in the scratch folder."""
    from . import scenery
    f = config.path('scratch') / 'lineup_rooms.json'
    if f.exists(): return json.loads(f.read_text())
    c = game().c; out = []; twin = set(); side = ((-1, 0), (0, 1), (1, 0), (0, -1))
    for gid in c.reference(5)['groups']:
        try: L = list(scenery.locations(gid >> 8, gid & 255, c.files(5, gid)[1]))
        except (KeyError, IndexError): continue
        for z in range(3):
            wall, solid, at, stand, on = {}, set(), {}, {}, set()
            for lid, x, y, p, sh, r in L:
                if p != z: continue
                x, y = x & 63, y & 63
                if sh in (0, 2): wall.setdefault((x, y), set()).update({r} if sh == 0 else {r, (r + 1) % 4}); at.setdefault((x, y), []).append(lid)
                elif sh in (1, 3, 9): solid.add((x, y))
                elif sh in (10, 11): stand[x, y] = lid
            done = set()
            for t0 in stand:
                if t0 in done: continue
                seen, todo, ok = set(), [t0], True
                while todo:
                    t = todo.pop()
                    if t in seen or t in solid: continue
                    seen.add(t)
                    if len(seen) > 110 or t in done or not (0 < t[0] < 63 and 0 < t[1] < 63): ok = False; break          # in the open, or joined to what is
                    for k, (a, b) in enumerate(side):
                        u = t[0] + a, t[1] + b
                        if k not in wall.get(t, ()) and (k + 2) % 4 not in wall.get(u, ()): todo.append(u)
                done |= seen; things = [stand[t] for t in seen if t in stand]
                if not ok or len(seen) < 20 or len(things) < 5: continue
                w, h = (max(t[k] for t in seen) - min(t[k] for t in seen) + 1 for k in (0, 1)); ids = [i for t in seen for i in at.get(t, [])]
                if max(w, h) > 14 or min(w, h) < 5 or not ids or sum(map(_ghost, things)) > .2 * len(things) or _cave(Counter(ids).most_common(1)[0][0]) or (key := (min(w, h), max(w, h), *sorted(things))) in twin: continue          # corridors, and places seen in a dream
                twin.add(key); m = min(seen, key=lambda t: abs(t[0] - np.mean([q[0] for q in seen])) + abs(t[1] - np.mean([q[1] for q in seen]))); X, Y = (gid >> 8) * 64, (gid & 255) * 64
                out.append(dict(at=[X + m[0], Y + m[1], z], size=[w, h], things=len(things), kinds=len(set(things)), box=len(seen) == w * h, wall=Counter(ids).most_common(1)[0][0], rgb=[round(v) for v in wall_rgb(ids)]))
    f.write_text(json.dumps(out)); return out


def company(d, dir, wide=12):
    """The real rooms most like this one: walls of a like colour, like size, as much furniture. With other walls beside it a judge picks the palest room, whoever made it."""
    W = d.get('walls'); w, h = d['room']; ids = [W['use'] if isinstance(W['use'], int) else str(dir / W['use'])] if W else [p['use'] if isinstance(p['use'], int) else str(dir / p['use']) for p in d['pieces'] if p.get('shape', 10) in (0, 2)]
    c = np.array(wall_rgb(ids)); n = sum(p.get('shape', 10) in (10, 11) for p in d['pieces'] if 0 <= p['at'][0] < w and 0 <= p['at'][1] < h); sc = []
    for r in houses():
        if any(math.dist(r['at'][:2], q[:2]) < 9 for q in SHIELD_ROOMS): continue
        sc.append((np.linalg.norm(c - r['rgb']) / 40 + abs(math.log2(r['size'][0] * r['size'][1] / (w * h))) + .5 * abs(math.log2(r['things'] / max(1, n))) + (not r['box']), r))          # ours are plain boxes: beside crooked houses that is what gets named
    best = []
    for s, r in sorted(sc, key=lambda t: t[0]):          # one of a house or a street: neighbours are twins, and a pair makes the others stand out
        if all(abs(r['at'][k] - q['at'][k]) > 40 for q in best for k in (0, 1)) or all(math.dist(r['at'][:2], q['at'][:2]) > 60 for q in best): best.append(r)
        if len(best) >= wide: break
    return best


def rooms(path, out, n, seed, real, spots=None, swap=None):
    """Ours without players, creatures and effects among real rooms. A furnished room: ours and the real ones all moved into one field onto one floor.
    A lair ("lineup": [[x, y, plane], ...] and "lineup_whole": true in ensemble.json): among those real places as they are, same camera ("lineup_view", "lineup_dist")."""
    from . import scenery
    R = scenery.Room(path); R.d.update(players=[], actors=[], effects=[]); rnd = random.Random(f'{R.d["name"]}{seed}'); view, wide = R.d.get('lineup_view', 'diagonal'), R.d.get('lineup_dist'); whole = R.d.get('lineup_whole'); z = 1.32 if whole else 2; V = {**scenery.PLAY, **scenery.WIDE}[view][:2]; cast = []; name = R.d['name']
    def shot(Q): s = Q.scene(); Q.aim(s, 'v', V, [1], z, dist=wide); return scenery.run(s)['v'][1]
    more = {}; C = [tuple(x) for x in R.d.get('lineup') or ()]
    if not C and not whole: B = company(R.d, R.dir); C = [tuple(r['at']) for r in B]; more = dict(nearest=[f"{r['at']} {r['size']} {r['things']} things, wall {r['wall']}" for r in B])
    rnd.shuffle(C); C = [x for x in C if x != swap]
    def real_room(x):
        f = config.path('scratch') / f'room_{x[0]}_{x[1]}_{x[2]}.json'; t = json.dumps(field(moved(*x))); q = f.with_name(f'{f.stem}_{view}.png')
        if not (q.exists() and f.read_text() == t): f.write_text(t); shot(scenery.Room(f)).save(q)
        return Image.open(q).convert('RGB')
    def real_place(x):
        if not whole: return real_room(x)
        s = stage.Scene(None, x); s.home = s.at; s.shoot('v', V, [1], 1, z, up=60, dist=wide); return scenery.run(s)['v'][1]
    if swap == 'turn':          # the next of the company that can be drawn
        for x in C[n - 1:]:
            try: real_room(x) if not whole else None; swap = x; break
            except SystemExit as e: print(e, '(left out)')
        else: turned('company of this room')
        C = [x for x in C if x != swap]
    if swap: cast.append(('SWAP', real_place(swap)))
    elif not real: R.d = R.d if whole else field(R.d); cast.append(('OURS', shot(R)))
    for x in C:
        if len(cast) >= (real or n): break
        try: im = real_place(x)
        except SystemExit as e: print(e, '(left out)'); continue
        cast.append((dict(id=x, name='room'), im))
    cut = lambda im: im.crop((round(im.width * .17), round(im.height * .14), round(im.width * .83), round(im.height * .86)))          # the room and little of the world round it: ours stands in an empty field
    cut = (lambda im: im) if whole else cut
    cast = [(a, cut(b)) for a, b in shuffle(cast, seed, name)]; w, h = cast[0][1].size; o = Image.new('RGB', (2 * w + 18, 2 * h + 76), (24, 25, 29)); d = ImageDraw.Draw(o)
    for i, (_, im) in enumerate(cast): x, y = 6 + i % 2 * (w + 6), 34 + i // 2 * (h + 38); number(d, x + w // 2, y - 32, i + 1); o.paste(im, (x, y))
    o.save(f'{out}.png'); return cast, dict(more, shown='lair' if whole else 'room', swap=swap)


def target(out):
    out = str(Path(out).resolve()).removesuffix('.png'); Path(out).parent.mkdir(parents=True, exist_ok=True); Path(out + '-walk.png').unlink(missing_ok=True); return out


def answer(out, asset, seed, ours, places, pictures=('.png',), **more):
    Path(out + '.key.json').write_text(json.dumps(dict(asset=asset, seed=seed, ours=ours, places=places, **more), indent=1)); print('pictures:', *[out + q for q in pictures], '| answer:', out + '.key.json'); return out


def make(folder, out, n=4, seed=1, real=0, spot='arena', swap=None, bare=False):
    p = Path(folder); out = target(out)
    if bare and (p.name == 'ensemble.json' or (p / 'ensemble.json').exists() or json.loads((p / 'asset.json').read_text(encoding='utf8')).get('kind', 'creature') != 'creature'): raise SystemExit('--bare is for creatures')
    if p.name == 'ensemble.json' or (p / 'ensemble.json').exists(): cast, more = rooms(p, out, n, seed, real, swap=swap); name = p.resolve().name
    else:
        k = json.loads((p / 'asset.json').read_text(encoding='utf8')); name = k.get('name', p.name); k = k.get('kind', 'creature')
        if k == 'gear': cast, more = gears(p, out, n, seed, real, spot, swap=swap)
        elif k == 'object': cast, more = objects(Asset(p), out, n, seed, real, spot, swap=swap)
        elif k == 'creature' and bare: from . import bare as b; cast, more = b.sheet(Asset(p), out, n, seed, real, spot, swap)
        elif k == 'creature':
            cast, more = creatures(Asset(p), out, n, seed, real, spot, swap=swap)
            if Asset(p).d['clips'].get('idle') == 808: more['shown'] = 'person'
        else: raise SystemExit(f'no line-up for {k} yet')
    swap = more.pop('swap', swap)
    who = ['OURS ' + name if c[0] == 'OURS' else f'CONTROL {swap}' if c[0] == 'SWAP' else f"{c[0]['id']} {c[0]['name']}" for c in cast]
    return answer(out, name, seed, next((i + 1 for i, c in enumerate(cast) if c[0] in ('OURS', 'SWAP')), None), who, ('.png', *(['-walk.png'] if not bare and Path(out + '-walk.png').exists() else [])), **more)
