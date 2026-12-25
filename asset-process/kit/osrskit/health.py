"""The health of one piece or of a whole collection: what a PLAYER would see wrong, one line each, the worst first (osrskit/seen.py looks at every key from the play camera, from eight sides).

    osrs.py check FOLDER                 these lines first; everything else the check knows: --all
    osrs.py health FOLDER,FOLDER ...     the same over many (commas or blanks), one table, worst first; gear, effects, things and places too: what their own check says of them, below it   [--out table.md] [--json x.json] [--fight EXPORT]     a FILE with one folder a line does too

How bad: how many times over what nine in ten of the game's own creatures show of the same thing (REAL), twice that for what one sees all the time (standing, walking); over 1 is worth a look, over 3 is seen by anybody.
What is meant to be so says it itself, in asset.json: "meant": {"lie": "lost", "asleep": "lost apart"} (a clip, or "*" for all; the names of the faults, or "all")."""
import json, sys
from pathlib import Path
import numpy as np

# share of the picture: nine in ten of 63 real creatures, standing, walking, in a blow; 31 deaths (22 to 80 keys, eight sides, 23 December)
REAL = dict(lost=dict(idle=.01, walk=.013, blow=.03, death=.065), inside=dict(idle=.015, walk=.015, blow=.02, death=.02), drawn=dict(idle=.01, walk=.013, blow=.05, death=.05), through=dict(idle=.06, walk=.06, blow=.10, death=.17), snaps=dict(start=.11, back=.30), slides=6.6)          # inside: real ones .006 to .016, but under a hundredth and a half nobody sees it
STAND = ('idle', 'idle2', 'stand', 'walk', 'walk2', 'run')
WORDS = dict(lost='in the ground: {p}: {s:.0%} of him is not there', inside='one looks INTO him at {p}: a hole, {s:.1%} of him', drawn='skin pulled out like a web at {p}: {s:.0%} of him', through='{p} come through each other: {s:.0%} of him')


def _kind(clip): return 'idle' if clip in ('idle', 'idle2', 'stand', 'asleep') else 'walk' if clip in ('walk', 'walk2', 'run') else 'death' if clip.startswith('death') else 'blow'


def meant(a, clip, what):
    m = a.d.get('meant', {}); w = ' '.join(m.get(k, '') for k in (clip, '*')).split(); return what in w or 'all' in w


def look(folder, clips=None):
    """[dict(bad, clip, what, line, ...)] of one creature, person or pet, the worst first"""
    from .asset import Asset, game, read_clip
    from .check import joint_names
    from .seen import Skin
    a = Asset(folder); m = a.body(); s = Skin(m, a.d['scale']); N = joint_names(a); say = lambda l: N.get(int(l), f'label {l}'); out = []; asked = a.d['clips']
    g = game(); flies = False; own = {}                                                     # against his peers too: a skirt is pulled out in every real woman's walk, a real dragonfly never lands
    for p in a.d['peers'][:4]:
        for slot, kd in ((0, 'idle'), (3, 'walk')):
            try: k_ = read_clip(g.npc(p)['animations'][slot]); q = Skin(g.body(p), g.npc(p)['scale']); r = q.look(k_, 8); flies |= q.floats(k_)[0] > 6
            except Exception: continue
            for w in ('lost', 'inside', 'drawn'): own[w, kd] = max(own.get((w, kd), 0), r[w]['share'])
            own['through', kd] = max(own.get(('through', kd), 0), q.through(k_, 3)[0])
    limit = lambda w, kd: max(REAL[w][kd], own.get((w, kd), 0), .8 * own.get((w, 'walk'), 0))
    def put(clip, what, bad, line, **more):
        if bad > 1 and not meant(a, clip, what): out.append(dict(bad=round(float(bad), 1), clip=clip, what=what, line=f'{clip}: {line}', **more))
    for n in clips or asked:
        k = a.clip(n); kind = _kind(n); twice = 2 if n in STAND else 1; r = s.look(k); total = sum(k['lengths'])
        for w in ('lost', 'inside', 'drawn'):
            v = r[w]
            if v['share'] <= 0: continue
            gone = [say(l) for l, q in v.get('gone', [])]; p = ', '.join(say(l) for l, q in v['parts'][:3] if q > .12) or 'all over'; long = min(1.5, max(.5, v['cycles'] / 24)); put(n, w, v['share'] / limit(w, kind) * twice * long * (1.8 if gone and kind != 'death' else 1), WORDS[w].format(p=p, s=v['share']) + (f', {-r["deep"]} units deep' + (f' ({", ".join(gone)} gone altogether)' if gone else '') if w == 'lost' else '') + f', at cycle {v["at"]}, for {v["cycles"]} of {total}', share=v['share'], at=v['at'], cycles=v['cycles'], side=v['side'], deep=r['deep'])
        t = s.through(k); put(n, 'through', t[0] / limit('through', kind) * twice, WORDS['through'].format(p='; '.join(' and '.join(map(say, q)) for q in t[2][:2]), s=t[0]) + f', at cycle {t[1]}', share=t[0], at=t[1], cycles=0, side=0)
        for l, d, at, c, f in s.apart(k)[:2]: put(n, 'apart', min(6, d / max(12, .08 * s.H)) * twice * min(1.5, max(.5, c / 24)), f'a piece ({say(l)}, {f} faces) hangs in the air {d} units off him, at cycle {at}, for {c} of {total}', share=0, at=at, cycles=c, side=0)
        if n not in STAND and 'idle' in asked and not n.startswith(('asleep', 'wake')):          # the client cuts from pose to pose: how far nine tenths of him jump, in shares of his height
            before = next((n + e for e in ('_warn', '_warning') if n + e in asked), None)
            if before: q = s.joins(k, a.clip(before), True)[0]; put(n, 'snaps', q / .8, f'he JUMPS by {q:.0%} of his height from {before} into it', share=0, at=0, cycles=0, side=0)          # a blow under way may cover most of a height in one key (real ones to 1.06)
            else:
                # a blow, a hit and a death come at any moment, out of the idle: a death that only follows on from the block jumps all the same
                q, of = min([(s.joins(k, a.clip('idle'))[0], 'the idle')] + [(s.joins(k, a.clip(o), True)[0], 'the end of ' + o) for o in asked if o not in (n, 'death', *STAND) and not n.startswith(('death', 'attack', 'block', 'defend', 'hit'))]); put(n, 'snaps', q / (.8 if of != 'the idle' else REAL['snaps']['start']), f'he JUMPS by {q:.0%} of his height as it begins, even from the nearest pose ({of})', share=0, at=0, cycles=0, side=0)
            if n in ('attack', 'block', 'defend', 'hit'): put(n, 'snaps', s.joins(a.clip('idle'), k, True)[0] / REAL['snaps']['back'], f'he JUMPS by {s.joins(a.clip("idle"), k, True)[0]:.0%} of his height as it ends and he stands again', share=0, at=total, cycles=0, side=0)
        air = s.on_air(k, a.d.get('feet')) if kind != 'death' and not k['weighted'] else []
        if air: put(n, 'on air', air[0][0] / 12 * twice * min(1.5, air[0][2] / 30), f'the {air[0][3]} foot stands on AIR, {air[0][0]} units over the ground, from cycle {air[0][1]}, for {air[0][2]} of {total}: the leg is too short for where he stands', share=0, at=air[0][1], cycles=air[0][2], side=0)
        up = s.floats(k)
        if n in STAND and up[0] > 6 and not flies: put(n, 'floats', up[0] / 6, f'he hangs {up[0]} units over the ground and never touches it', share=0, at=up[1], cycles=total, side=0)
        if n == 'walk' and not k['weighted']:
            from .check import motion
            v = [abs(x) for x in motion(m, k, a.d['scale'], 4, a.d.get('feet')).get('slip', {}).get('planted_speed_by_foot', []) if x is not None]
            if v: put(n, 'slides', max(v) / REAL['slides'], f'a foot that stands slides over the ground, {max(v):.1f} units a cycle', share=0, at=0, cycles=total, side=0)
        if n == 'attack' and not k['weighted']:                                         # a special may well go over one's head: its mark is on the floor
            y = s.strikes(k)
            if y and y[0] > 190: put(n, 'misses', 1.1 + (y[0] - 190) / 150, f'nothing that strikes comes lower than {y[0]} units: it goes over the head of a man (190)', share=0, at=y[1], cycles=0, side=0)
    return sorted(out, key=lambda x: -x['bad'])


def unplayed(export):
    """clips the fight has and nothing plays, in words: from `encounter check`"""
    import contextlib, io
    from . import encounter; b = io.StringIO()
    with contextlib.redirect_stdout(b):
        try: encounter.main(['check', str(export)])
        except SystemExit: pass
    return [l.strip() for l in b.getvalue().splitlines() if 'nothing in the fight plays' in l]


def seen_first(folder, most=12):
    """what `check` says first; -> how many are worse than 3"""
    L = look(folder); print('WHAT A PLAYER WOULD SEE (times over what nine in ten of the game\'s own show; over 3 anybody sees it):' if L else 'A player would see nothing wrong in how he stands, walks, strikes and falls (whether he is GOOD this does not know).')
    for x in L[:most]: print(f'  {x["bad"]:4.1f}  {x["line"]}')
    if len(L) > most: print(f'        and {len(L) - most} smaller ones: osrs.py health {folder}')
    return sum(x['bad'] >= 3 for x in L)


BODY = ('creature', 'figure')


def kind_of(f):
    p = Path(f); return 'place' if (p / 'ensemble.json').exists() else json.loads((p / 'asset.json').read_text(encoding='utf8')).get('kind', 'creature') if (p / 'asset.json').exists() else 'creature'


def other(f):
    """What has no body one could look at: the faults its own check finds, a line each."""
    import contextlib, io, re
    k, b = kind_of(f), io.StringIO()
    with contextlib.redirect_stdout(b):
        if k == 'gear': from .gear import check
        elif k == 'effect': from .effects import check
        elif k == 'interface': from .codec.ifcheck import check
        elif k == 'object': from .scenery import check
        else:
            from .scenery import Room
            def check(f): Room(f).scene()
        check(f)
    return [re.sub(r'^BAD:? *', '', l.strip()) for l in b.getvalue().splitlines() if re.match(r'\s*(BAD|CLASH|NOT DRAWN)', l)]


def main(a, o):
    folders = []
    for f in (q for x in a for q in x.split(',') if q): folders += [l.strip() for l in Path(f).read_text(encoding='utf8').splitlines() if l.strip() and not l.startswith('#')] if Path(f).is_file() else [f]
    rows, whole, lost, said = [], [], [], {}
    for f in folders:
        if kind_of(f) not in BODY:
            try: said[f] = other(f)
            except (Exception, SystemExit) as e: lost.append((f, repr(e)[:160]))
            continue
        try: L = look(f)
        except Exception as e: lost.append((f, repr(e)[:160])); print('NOT LOOKED AT', f, repr(e)[:160], file=sys.stderr); continue
        rows += [dict(x, folder=str(f)) for x in L]; whole += [str(f)] * (not L); print(f'{f}: {len(L)}' + (f', the worst {L[0]["bad"]}: {L[0]["line"]}' if L else ', nothing'), file=sys.stderr, flush=True)
    rows.sort(key=lambda x: -x['bad']); short = _short(folders)
    t = ['| How bad | Piece | What a player would see |', '| --- | --- | --- |'] + [f'| {x["bad"]} | {short[x["folder"]]} | {x["line"]} |' for x in rows] + ['', f'{len(folders) - len(said)} looked at, {len({x["folder"] for x in rows})} with something, {sum(x["bad"] >= 3 for x in rows)} lines over 3. Nothing at: ' + (', '.join(short[f] for f in whole) or 'none') + '.'] + [f'NOT LOOKED AT: {f} ({e})' for f, e in lost]
    for e in o.get('fight', '').split(',') if o.get('fight') else []: t += [f'{e}: {l}' for l in unplayed(e)]
    if said: t += ['', '| Gear, effect, thing, place | What its own check says |', '| --- | --- |'] + [f'| {short[f]} ({kind_of(f)}) | {"; ".join(L[:8]) + (f"; and {len(L) - 8} more" if len(L) > 8 else "") or "nothing"} |' for f, L in said.items()]
    text = '\n'.join(t); Path(o['out']).write_text(text + '\n', encoding='utf8') if 'out' in o else None; Path(o['json']).write_text(json.dumps(rows, indent=1), encoding='utf8') if 'json' in o else None; print(text); return int(any(x['bad'] >= 3 for x in rows) or bool(lost) or any(said.values()))


def _short(F):
    """the shortest names that tell the folders apart"""
    P = {str(f): Path(f).as_posix().rstrip('/').split('/') for f in F}; n = 1
    while n < 6 and len({'/'.join(p[-n:]) for p in P.values()}) < len(P): n += 1
    return {f: '/'.join(p[-n:]) for f, p in P.items()}
