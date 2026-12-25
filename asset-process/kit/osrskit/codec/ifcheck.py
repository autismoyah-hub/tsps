"""Faults of an interface that show in the game, found on the drawn pixels. Calibrated: 28 real windows and the live boss bar give no BAD.

check(scene, kind) -> [(level, what)] with level BAD (never seen in a real one), LOOK (rare in real ones, or a risk) or note."""
from . import ifparts as P
from .ifdraw import lines_of, text_of, tokens
import re


def boxes(s):
    """Framed boxes: [dict(family, box (x, y, w, h), parts, missing, well)]. A box is known by its four corners in one parent."""
    out, used = [], set(); kids = {}
    for i in s.lay:
        w = s.by[i]
        if w['kind'] == 5 and not s.lay[i]['hidden'] and w.get('item', -1) == -1: kids.setdefault(s.lay[i]['parent'], []).append(i)
    for up, L in kids.items():
        sid = {i: s.by[i]['sprites'][0] for i in L}
        for f, (tl, tr, bl, br) in P.CORNERS.items():
            for a in [i for i in L if sid[i] == tl]:
                x, y = s.lay[a]['at']; best = None
                for d in [i for i in L if sid[i] == br and i not in used]:
                    X, Y = s.lay[d]['at']
                    if X > x and Y > y and any(sid[i] == tr and s.lay[i]['at'] == [X, y] for i in L) and any(sid[i] == bl and s.lay[i]['at'] == [x, Y] for i in L):
                        W, H = X + s.lay[d]['size'][0] - x, Y + s.lay[d]['size'][1] - y
                        if best is None or W * H < best[0] * best[1]: best = (W, H)
                if not best: continue
                W, H = best; parts, missing = [], []; rel = {i: (sid[i], s.lay[i]['at'][0] - x, s.lay[i]['at'][1] - y, *s.lay[i]['size'], bool(s.by[i]['sprite_tiling'])) for i in L}
                for q in P.frame(f, W, H): m = [i for i in L if rel[i] == q and i not in used]; parts += m[:1]; missing += [q] * (not m)
                more = [i for i in L if sid[i] in P.EXTRA and 0 <= rel[i][1] + 1 <= W and -20 <= rel[i][2] <= H]; well = next((i for i in L if sid[i] in P.WELLS.values() and rel[i][1:5] in ((1, 1, W - 2, H - 2), (0, 0, W, H))), None)
                used |= set(parts); out.append(dict(family=f, box=(x, y, W, H), parts=parts + more + [well] * (well is not None), frame=parts, extra=more, missing=missing, well=well, parent=up))
    return sorted(out, key=lambda b: -b['box'][2] * b['box'][3])


def inside(a, b, t=0): return a[0] >= b[0] - t and a[1] >= b[1] - t and a[0] + a[2] <= b[0] + b[2] + t and a[1] + a[3] <= b[1] + b[3] + t


def piece(w): return w['sprites'][0] in P.EXTRA or any(w['sprites'][0] in v for v in P.PIECES.values())


def runs(w):
    """Colours the letters are really drawn in."""
    c = base = w['colors'][0] & 0xffffff; out = set()
    for k, v in tokens(text_of(w)):
        if k == 'g': out |= {c} if v != 32 else set()
        elif v.startswith('col='): c = int(v[4:], 16)
        elif v in ('/col', 'br'): c = base
    return out


def check(s, kind, cache, grids=()):
    out = []; say = lambda lv, t: out.append((lv, t)); by, lay = s.by, s.lay; order = {i: n for n, i in enumerate(lay)}; fr = boxes(s); show = s.shown(); whole = s.box()
    if whole is None: return [('BAD', 'nothing is drawn')]
    name = lambda i: repr(' '.join(re.sub('<[^>]*>', ' ', text_of(by[i])).split())[:28]); ids = set(by)
    if s.source == 'ours':
        roots = [w for w in s.comps if w['parent'] is None]
        if len(roots) != 1: say('BAD', f'{len(roots)} roots; an interface has one')
        if any(w['parent'] is not None and w['parent'] not in ids for w in s.comps): say('BAD', 'a part hangs on a parent that is not there')
        if whole[0] <= 0 or whole[1] <= 0 or whole[0] + whole[2] >= s.size[0] or whole[1] + whole[3] >= s.size[1]: say('BAD', f'reaches the edge of the {s.size[0]}x{s.size[1]} view: {whole}')
    for i, why in s.missing if s.source == 'ours' else ():
        say('BAD', f'part {i & 65535}: {why}')
    # letters
    texts = [i for i in show if by[i]['kind'] == 4]
    for i in texts:
        w = by[i]; c = runs(w)
        if w['font'] not in P.FONTS.values(): say('LOOK', f'{name(i)}: font {w["font"]}; p11, p12, b12 and q8 carry 98.7% of real text')
        if c - P.KNOWN: say('BAD', f'{name(i)}: colour {", ".join(f"{x:06x}" for x in c - P.KNOWN)} is in no two real interfaces')
        if c - P.DARK_TEXT and not w['text_shadow']: say('BAD' if c & {0xff981f, 0xffffff, 0xff0000, 0xffff00, 0x9f9f9f, 0xeaeaea, 0xffb83f} else 'LOOK', f'{name(i)}: light letters without their black shadow')
        if c and not c - P.DARK_TEXT and w['text_shadow']: say('LOOK', f'{name(i)}: dark letters with a shadow')
        n = len(lines_of(cache.font(w['font']), w, lay[i]['size'], cache.text_icons()))
        if n > w['text'].count('<br>') + 1: say('note', f'{name(i)} breaks into {n} lines in its {lay[i]["size"]} box')
    # cut off
    for i in show:
        w = by[i]
        if w['kind'] not in (4, 5) or w['kind'] == 5 and (piece(w) or w['sprites'][0] in range(1059, 1067) or any(i in f['parts'] for f in fr)): continue
        old = lay[i], lay.get(lay[i]['parent']); free = [-4096, -4096, 4096, 4096]; k = lay[i]['parent']; lay[i] = dict(lay[i], clip=free)
        if old[1]: lay[k] = dict(old[1], clip=free)
        m = s._ink.pop(i); lost = int((s.ink(i) & ~m).sum()); lay[i] = old[0]; s._ink[i] = m
        if old[1]: lay[k] = old[1]
        if lost: say('BAD' if w['kind'] == 4 else 'LOOK', f'{name(i) if w["kind"] == 4 else "sprite " + str(w["sprites"][0])}: {lost} pixels are cut off by its parent')
    # over each other
    for a, i in enumerate(texts):
        for j in texts[a + 1:]:
            n = int((s.ink(i) & s.ink(j)).sum())
            if n: say('BAD', f'{name(i)} and {name(j)} lie over each other ({n} pixels)')
    btn = [f for f in fr if f['family'] in P.TILES or f['family'] in P.BEVELS and f['box'][3] <= 40 and any(inside(s.box(t), f['box']) for t in texts)]
    for a, f in enumerate(btn):
        x, y, w, h = f['box']
        for g in btn[a + 1:]:
            X, Y, W, H = g['box']
            if x < X + W and X < x + w and y < Y + H and Y < y + h and not inside(f['box'], g['box']) and not inside(g['box'], f['box']): say('BAD', f'buttons at {f["box"]} and {g["box"]} overlap')
            if 0 < abs(y - Y) <= 3 and abs(h - H) <= 3: say('LOOK', f'buttons at rows {y} and {Y} are nearly in line')
        for t in texts:
            q = s.box(t)
            if q[0] < x + w and x < q[0] + q[2] and q[1] < y + h and y < q[1] + q[3] and not inside(q, f['box']): say('BAD', f'{name(t)} runs over the edge of the button at {f["box"]}')
        if s.source == 'ours' and kind != 'hud' and any(inside(s.box(t), f['box']) for t in texts) and not any(by[i]['actions'] for i in lay if inside((*lay[i]['at'], *lay[i]['size']), f['box']) and lay[i]['size'][0] >= w - 2): say('LOOK', f'the button at {f["box"]} has no action: nothing happens on a click')
    # frames
    for f in fr:
        if f['missing']: say('LOOK' if f['family'] == 'stone' else 'BAD', f'{f["family"]} box {f["box"]}: {len(f["missing"])} pieces missing or misplaced, first (sprite, x, y, w, h, tiled) {f["missing"][0]}')
        if f['well'] is not None and f['frame'] and order[f['well']] > min(order[i] for i in f['frame']): say('BAD', f'{f["family"]} box {f["box"]}: its well is drawn over its frame')
        if f['family'] in P.BEVELS and f['well'] is not None and by[f['well']]['sprites'][0] != P.BEVELS[f['family']][2]: say('BAD', f'{f["family"]} box {f["box"]}: well {by[f["well"]]["sprites"][0]}, the real ones have {P.BEVELS[f["family"]][2]}')
        if f['family'] in ('steel', 'thin') and f['frame']:
            m = 0
            for i in f['frame']: m = s.ink(i) | m
            nest = [g['box'] for g in fr if g is not f and inside(g['box'], f['box'], 1)]; own = {i for g in fr for i in g['parts']}; last = max(order[i] for i in f['frame'])
            over = [i for i in show if order[i] > last and by[i]['kind'] in (3, 5) and i not in own and not piece(by[i]) and inside(s.box(i), f['box'], 1) and not any(inside((*lay[i]['at'], *lay[i]['size']), g, 1) for g in nest) and (s.ink(i) & m).any()]
            if over: say('BAD', f'{f["family"]} box {f["box"]}: {len(over)} parts are drawn over its frame; put the contents before the frame')
    lone = {by[i]['sprites'][0] for i in show if by[i]['kind'] == 5 and any(by[i]['sprites'][0] in v for v in P.PIECES.values()) and not any(i in f['parts'] for f in fr)}
    if lone: say('LOOK', f'frame pieces that belong to no whole box: {sorted(lone)}')
    # surfaces
    for i in show:
        w = by[i]; b = s.box(i)
        if w['kind'] == 3 and w['filled'] and w['transparency'] < 200 and b[3] > 21 and (b[2] * b[3] >= 2500 or b[2] * b[3] >= .15 * whole[2] * whole[3]): say('BAD', f'a flat {b[2]}x{b[3]} rectangle ({w["colors"][0]:06x}): real panels are lined with a tiled well')
        if w['kind'] in (3, 9) and w['colors'][0] & 0xffffff not in P.KNOWN: say('BAD', f'rectangle or line in {w["colors"][0] & 0xffffff:06x}, a colour of no two real interfaces')
        if w['kind'] == 5 and w['sprites'][0] in P.WELLS.values() and w['transparency'] not in (0, 100, 120, 125, 150): say('LOOK', f'well {w["sprites"][0]} at see-through {w["transparency"]}; real ones: 0, 100, 120, 125, 150')
    for g in grids:
        W, H = lay[g['id']]['size']; c, r = g['cols'], g['rows']; px, py = (W - 36) / max(c - 1, 1) if c > 1 else 42, (H - 32) / max(r - 1, 1) if r > 1 else 36
        if px < 36 or py < 32: say('BAD', f'item grid {c}x{r}: slots overlap')
        elif px % 1 or py % 1: say('LOOK', f'item grid {c}x{r}: slots {px:.1f}x{py:.1f} apart, not whole pixels')
    if kind == 'hud':
        if not any(by[i]['kind'] == 3 and not by[i]['filled'] and by[i]['colors'][0] == 0x191511 and abs(lay[j]['at'][0] - lay[i]['at'][0] - 1) < 2 and abs(lay[j]['at'][1] - lay[i]['at'][1] - 1) < 2 for i in show for j in show if by[j]['kind'] == 5 and by[j]['sprites'][0] == 897): say('LOOK', 'no black line round a dark well: the box every live boss bar has')
        h = sorted({s.box(i)[3] for i in show if by[i]['kind'] == 3 and by[i]['filled'] and s.box(i)[2] > 30} - set(range(1, 22)))
        if h: say('LOOK', f'bars {h} high; real ones are 9 to 21')
        if whole[2] > 300 or whole[2] * whole[3] > 512 * 334 * .16: say('LOOK', f'{whole[2]}x{whole[3]} hides {100 * whole[2] * whole[3] / 512 / 334:.0f}% of the fight; the boss bar hides 3.5%, the largest real one 13%')
        for i in texts:
            if by[i]['font'] not in (494, 495): say('LOOK', f'{name(i)}: HUD text is p11 or p12')
    else:
        top = next((f for f in fr if f['family'] in ('steel', 'stone') and inside(whole, f['box'], 1)), None)
        if top is None: say('LOOK', 'no steel or stone frame round the whole: 27 of 28 real windows have one')
        else:
            x, y, W, H = top['box']; t = next((i for i in texts if inside(s.box(i), (x, y, W, 34))), None); own = {i for i in top['parts']} | {t}
            if t is not None and (by[t]['font'] != 496 or by[t]['colors'][0] not in (0xff981f, 0xff9933, 0xff9820)): say('LOOK', 'the title is not b12 orange')
            rest = [s.box(i) for i in show if i not in own]
            if rest:
                m = (min(b[0] for b in rest) - x, min(b[1] for b in rest) - y, x + W - max(b[0] + b[2] for b in rest), y + H - max(b[1] + b[3] for b in rest)); say('LOOK' if m[1] < 36 or min(m[0], m[2], m[3]) < 5 else 'note', f'room round the contents, left top right bottom: {m}; real windows 10 40 10 10')
    return out


def fields(w): return {k: v for k, v in w.items() if k not in ('text', 'raw_position', 'hidden', 'colors')}


def drivable(states):
    """The states of one interface must be the same parts: a server can change text, place, hidden and colour, nothing else."""
    out = []; (n0, a), *rest = states.items()
    for n, b in rest:
        if len(a) != len(b): out.append(('BAD', f'state {n} has {len(b)} parts, {n0} has {len(a)}: a server cannot add or remove parts. Keep them all and hide some')); continue
        for u, v in zip(a, b):
            d = [k for k in set(fields(u)) | set(fields(v)) if fields(u).get(k) != fields(v).get(k)]
            if d: out.append(('BAD', f'part {u["file"]} changes its {", ".join(d)} in state {n}: a server cannot send that. Slide it under a cut, or show and hide two parts')); break
            c = v.get('colors', [0])[0]
            if u.get('colors') != v.get('colors') and c & 0x070707: out.append(('LOOK', f'part {u["file"]} turns {c:06x} in state {n}; colours are sent in 5 bits a channel, it arrives as {c & 0xf8f8f8:06x}')); break
    return out
