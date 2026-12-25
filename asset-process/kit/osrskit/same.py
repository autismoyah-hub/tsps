"""What two fights differ in, in words: the one that is filed and the one that is played, or yesterday's and today's.

    osrs.py encounter same A B [--add ADD.json for A] [--with ADD.json for B]

A and B: an export folder with fight.json, a folder that `adopt` made, or a file alone (a server's data/encounters/NAME.json, a fight written without numbers). Numbers of the pieces and where the room lies on the map
are no difference; a clip held longer in its own keys or by "stretch" is the same clip. Two folders with a work.json (a place where one works) are compared too. With a file alone nothing can be said of bodies, marks and how long a mark lasts. Nothing printed but the last line: one truth."""
import hashlib, json
from collections import Counter, defaultdict
from pathlib import Path


def mesh_(v, mesh): return [mesh_(q, mesh) for q in v] if isinstance(v, list) else mesh(v)


def _things(folder):
    """(kind, id) -> what it is, whatever number it has: clips by their frames (not by how long each is held, nor by their sounds), bodies by mesh and colours, marks by mesh, clip and width."""
    from .codec import animlib as A, fxlib
    from .export import ending
    rows, defs = {}, {}
    for p in [*sorted(folder.glob('*/tsps/merge/custom-definitions.json')), *folder.glob('merge/custom-definitions.json')]:
        store = p.parents[1] / 'server/data/assets'
        for a in json.loads(p.read_text(encoding='utf8'))['assets']: rows.setdefault((a['kind'], a['id']), (a, store / a['file']))          # a second form exported under the first one's numbers: the first form's clip is played
    for q in [*folder.glob('*/tsps/server/plugins/world/data/unified/*.json'), *folder.glob('server/plugins/world/data/unified/*.json')]:
        for d in json.loads(q.read_text(encoding='utf8'))['definitions']: defs[d['kind'], d['id']] = d['fields']
    mesh = lambda i: rows['model', i][0]['hash'] if ('model', i) in rows else i
    def clip(i, mark=False):
        if ('animation', i) not in rows: return {}
        a, d = rows['animation', i]; q = A.decode_sequence(ending((d / 'seq.dat').read_bytes(), mark)); F = q.get('frames') or []; return dict(cycles=int(sum(q['lengths'])), keys=(a['hash'], d, [f for k, f in enumerate(F) if not k or F[k - 1] != f]))
    def get(k, i):
        if k == 'npc': d = defs.get((k, i)); return {} if d is None else dict(body=next((rows['model', m][1] for m in d.get('models') or d.get('modelIds') or [] if ('model', m) in rows), None), mesh=[mesh(m) for m in d.get('models') or d.get('modelIds') or []], paint=sorted(zip(d.get('recolorFrom') or [], d.get('recolorTo') or [])))
        if k == 'animation': return clip(i)
        if k == 'loc':          # a piece of the room: its drawing and its clip
            d = defs.get((k, i)); return None if d is None else (json.dumps(mesh_(d.get('models'), mesh)), d.get('name'), clip(d['seqId']).get('cycles') if (d.get('seqId') or -1) >= 0 else None)
        if (k, i) not in rows: return {}
        a, d = rows[k, i]; s = fxlib.decode_spot((d / 'spotanim.dat').read_bytes()); return dict(body=rows['model', a['model']][1] if ('model', a.get('model')) in rows else None, mesh=mesh(a.get('model')), width=(s.get('scale') or [128])[0] / 128, **clip(a.get('animation'), True))
    return get


def _otherwise(p, q, body=None):
    """Do two clips move otherwise? Their names say it when they are the same to the byte; else the body is posed by both, key by key: another kit may have written the same movement down in another order."""
    if p[0] == q[0]: return False
    if len(p[2]) != len(q[2]) or not body or not p[2]: return True
    import numpy as np
    from .model import Model
    from .rehearse import stored
    m = Model.decode(body.read_bytes()); keys = lambda c: [at[f] for at in [stored(c[1])['at']] for f in c[2]]
    fades = lambda fr, base: {tuple(base['labels'][i]): tuple(v) for i, v in fr['groups'].items() if base['types'][i] == 5 and any(v)}
    return any(np.abs(m.posed(*a) - m.posed(*b)).max() > 1 or fades(*a) != fades(*b) for a, b in zip(keys(p), keys(q)))


def read(what, add=None):
    """-> (the fight, what its numbers stand for): "stretch" and "scale" are worked in, so that nothing of them is left to compare."""
    from . import encounter as E
    w = Path(what); file = w / 'encounter.json' if (w / 'encounter.json').exists() else w; laid = file.is_file()
    f = json.loads(file.read_text(encoding='utf8')) if laid else E.load(w)
    if add: E.fill(f, json.loads(Path(add).read_text(encoding='utf8')))
    T = _things(w) if w.is_dir() else lambda k, i: {}; long, wide = f.pop('stretch', {}), f.pop('scale', {}); done = 'ids' in f; short = lambda n: n.rsplit('/', 1)[-1]; C = {}
    for n, c in f.get('boss', {}).get('clips', {}).items(): C[n] = dict(T('animation', c.get('seq')), cycles=c['cycles'] if done or n not in long else E._long(long[n], c['cycles']))
    G = {}; twin = {v: k for q in f.get('boss', {}).get('forms', []) for k, v in q.get('graphics', {}).items()}
    for n, g in f.get('graphics', {}).items():
        q = T('graphic', g['id']); k = n if n in long else twin.get(n)
        if q and k in long and not done: q['cycles'] = E._long(long[k], q['cycles'])
        elif not q and isinstance(long.get(k), (int, float)): q = dict(cycles=long[k])
        if 'width' in q or n in wide: q['width'] = q.get('width', 1) * (1 if done else wide.get(n, 1))
        G[short(n)] = q
    if not C: C = {n: dict(cycles=v) for n, v in long.items() if '/' not in n and not isinstance(v, dict)}
    for a in [*f.get('attacks', {}).values(), *(f[k] for k in ('half', 'death', 'asleep') if isinstance(f.get(k), dict))]:
        for r in a.get('timeline', []):
            if 'graphic' in r: r['graphic'] = [short(q) for q in r['graphic']] if isinstance(r['graphic'], list) else short(r['graphic'])
    piece = (lambda i: T('loc', i) or i) if w.is_dir() else lambda i: None; when = {k: [(q[0], tuple(q[3:5]) if len(q) < 8 or not q[7] else 'laid', piece(q[2])) for q in L] for k, L in f.get('when', {}).items()}
    return f, dict(when=when, clips=C, graphics=G, forms=[T('npc', q.get('npc')) for q in f.get('boss', {}).get('forms', [])])


def _floor(v):
    if isinstance(v, list): return {tuple(q) for q in v}
    (x0, y0), r = v['middle'], v['radius']; return {(x, y) for x in range(int(x0 - r) - 1, int(x0 + r) + 2) for y in range(int(y0 - r) - 1, int(y0 + r) + 2) if (x - x0) ** 2 + (y - y0) ** 2 < r * r}


def _say(v):
    if v is None: return 'nothing'
    if v is True or v is False: return 'yes' if v else 'no'
    if isinstance(v, str): return f'"{v}"' if v else 'no line'
    t = json.dumps(v); return t if len(t) < 90 else t[:80] + f' .. ({len(v)} entries)'


def _where(w):
    if not isinstance(w, dict): return 'whoever he fights' if w == 'target' else _say(w)
    u = ', under him too' if w.get('under') else ''
    if 'field' in w: return f'the tiles of "{w["field"]}"' + u if isinstance(w['field'], str) else f'{len(w["field"])} tiles' + u
    if 'outline' in w: x, y = zip(*w['outline']); return f'an outline of {len(x)} corners, {max(x) - min(x):g} by {max(y) - min(y):g} tiles'
    if 'square' in w: return f'{2 * w.get("tiles", 0) + 1} by {2 * w.get("tiles", 0) + 1} tiles at the mark'
    if 'beside' in w: return f'whoever is within {w["beside"]} of his body'
    return ' and '.join(t for k, t in (('beyond', f'farther than {w.get("beyond")}'), ('within', f'nearer than {w.get("within")}')) if k in w) + ' tiles from his middle'


def _row(r):
    d = r.get('do'); n = r.get('clip') or r.get('graphic') or r.get('as') or r.get('scene') or r.get('who') or ''; n = '/'.join(n) if isinstance(n, list) else n
    return {'damage': 'the blow', 'pray': 'the look at the prayer', 'mark': f'the mark {n}', 'projectile': f'what flies ({n})', 'scene': f'the place ({n})'}.get(d, n or d)


def rows(A, B):
    """Two timelines, row for row: [what differs]."""
    def key(L):
        c, o = Counter(), {}
        for r in L: k = r.get('do'), _row(r); o[(*k, c[k])] = r; c[k] += 1
        return o
    a, b = key(A), key(B); out, moved = [], defaultdict(list)
    for k in a:
        if k not in b: out.append(f'only A: {_row(a[k])} at tick {a[k]["tick"]}'); continue
        p, q = a[k], b[k]; p['tick'] != q['tick'] and moved[p['tick'], q['tick']].append(_row(q))
        for n in sorted({*p, *q} - {'tick', 'do', 'note', 'graphic', 'clip'}):
            u, v = p.get(n), q.get(n)
            if u != v: out.append(f'{_row(q)} strikes {_where(u)} in A, {_where(v)} in B' + (' (other tiles, the same size)' if _where(u) == _where(v) else '') if n == 'where' else f'{_row(q)}, "{n}": {_say(u)} in A, {_say(v)} in B')
    out += [f'only B: {_row(b[k])} at tick {b[k]["tick"]}' for k in b if k not in a]
    return [f'{", ".join(dict.fromkeys(n))} at tick {v}, not {u}' for (u, v), n in moved.items()] + out


WORDS = dict(max='hits up to', pray='the prayer that answers it', answered='what still hurts when prayed against', ticks='lasts (ticks)', who='whom it is for', reach='from how far', tell='the line one reads', right='the line when one was right', style='kind of blow', before='brings them so many tiles before him first', afar='begun from where he stands', above='only above this share of his health', below='only below this share of his health')
NUMBER = {'npc', 'seq', 'id', 'on', 'group', 'again'}          # another server's numbers: no difference


def same(a, b):
    """[(where, what)] for two of read()."""
    (f, S), (g, T) = a, b; out = []; say = lambda p, w: out.append((p, w)); P, Q = f.get('place') or {}, g.get('place') or {}; go = (0, 0)
    if P and Q:
        go = Counter((Q[k][0] - P[k][0], Q[k][1] - P[k][1]) for k in ('spawn', 'arrive', 'leave') if P.get(k) and Q.get(k)).most_common(1); go = go[0][0] if go else (0, 0); to = lambda L: {(x + go[0], y + go[1]) for x, y in L}
        for k, w in (('spawn', 'he begins'), ('arrive', 'one arrives'), ('leave', 'the way out')):
            if P.get(k) and Q.get(k) and to([P[k]]) != {tuple(Q[k])}: say('place', f'{w} {Q[k][0] - P[k][0] - go[0]} east, {Q[k][1] - P[k][1] - go[1]} north of where it is in A')
        for k, w, of in (('stands', 'places he may stand on', lambda v: {tuple(q) for q in v}), ('floor', 'tiles of floor', _floor)):
            if P.get(k) and Q.get(k): u, v = to(of(P[k])), of(Q[k]); u != v and say('place', f'{len(u)} {w} in A, {len(v)} in B: {len(u - v)} gone, {len(v - u)} new')
        [say('place', f'"{k}": {_say(P.get(k))} in A, {_say(Q.get(k))} in B') for k in ('sky', 'lift', 'walks', 'turns') if (P.get(k) or None) != (Q.get(k) or None)]
    elif P or Q: say('place', f'only {"A" if P else "B"} says where it is fought')
    B, D = f.get('boss', {}), g.get('boss', {}); [say('boss', f'{k}: {_say(B.get(k))} in A, {_say(D.get(k))} in B') for k in ('size', 'hitpoints', 'level', 'block', 'death') if B.get(k) != D.get(k) and (B.get(k) is not None and D.get(k) is not None or k in ('hitpoints', 'level', 'block'))]
    F, H = B.get('forms', []), D.get('forms', [])
    if F and H and [q.get('from') for q in F] != [q.get('from') for q in H]: say('boss', f'his forms begin at {_say([q.get("from") for q in F])} of his health in A, {_say([q.get("from") for q in H])} in B')
    for i, (p, q) in enumerate(zip(F, H)): p.get('graphics', {}) != q.get('graphics', {}) and say('boss', f'form {i + 1} draws with {_say(p.get("graphics") or None)} in A, {_say(q.get("graphics") or None)} in B')
    for i, (p, q) in enumerate(zip(S['forms'], T['forms'])):
        if p and q: p['mesh'] != q['mesh'] and say('boss', f'form {i + 1} is another body'); p['paint'] != q['paint'] and say('boss', f'form {i + 1} is painted otherwise in its row ({len(p["paint"])} colours changed in A, {len(q["paint"])} in B)')
    for k, w in (('clips', 'clip'), ('graphics', 'mark')):
        U, V = S[k], T[k]; full = lambda d: any('keys' in q for q in d.values()) or k == 'clips' and len(d) > 1
        if full(U) and full(V): [say(w + 's', f'only {"A" if n in U else "B"} has {n}') for n in sorted({*U} ^ {*V})]
        both = [n for n in U if n in V]; [say(w + 's', f'{n}: {U[n]["cycles"]} cycles in A, {V[n]["cycles"]} in B') for n in both if 'cycles' in U[n] and 'cycles' in V[n] and U[n]['cycles'] != V[n]['cycles']]
        other = [n for n in both if 'keys' in U[n] and 'keys' in V[n] and _otherwise(U[n]['keys'], V[n]['keys'], U[n].get('body') if k == 'graphics' else (S['forms'] or [{}])[0].get('body'))]; other and say(w + 's', f'moves otherwise: {", ".join(other)}')
        for n in both:
            if 'mesh' in U[n] and 'mesh' in V[n] and U[n]['mesh'] != V[n]['mesh']: say(w + 's', f'{n} is another drawing')
            if 'width' in U[n] and 'width' in V[n] and abs(U[n]['width'] - V[n]['width']) > .02: say(w + 's', f'{n} is {U[n]["width"]:g} wide in A, {V[n]["width"]:g} in B')
    X, Y = f.get('attacks', {}), g.get('attacks', {}); [say(f'attack {n}', f'only in {"A" if n in X else "B"}') for n in sorted({*X} ^ {*Y})]
    for n in X:
        if n not in Y: continue
        for k in sorted({*X[n], *Y[n]} - {'timeline'}):
            u, v = X[n].get(k), Y[n].get(k)
            if (u or 0) != (v or 0): say(f'attack {n}', f'{WORDS.get(k, k)}: {_say(u)} in A, {_say(v)} in B')
        [say(f'attack {n}', w) for w in rows(X[n].get('timeline', []), Y[n].get('timeline', []))]
    def deep(p, u, v):
        k = p.rsplit('.', 1)[-1]
        if u == v or (k in NUMBER or p.endswith('rare.item')) and u is not None and v is not None: return
        if isinstance(u, list) and isinstance(v, list) and k in ('face', 'at') and len(u) == len(v) == 2 and [u[0] + go[0], u[1] + go[1]] == v: return
        if k == 'flock' and u and v and [[q[0], q[1] + go[0], q[2] + go[1]] for q in u] == v: return
        if k == 'timeline': [say(p.rsplit('.', 1)[0], w) for w in rows(u or [], v or [])]; return
        if isinstance(u, dict) and isinstance(v, dict): [deep(f'{p}.{q}', u.get(q), v.get(q)) for q in sorted({*u, *v})]; return
        say(p, f'{_say(u)} in A, {_say(v)} in B')
    for k in ('name', 'where', 'idea', 'order', 'rest', 'late', 'respawn', 'fields', 'half', 'asleep', 'others', 'death', 'sounds', 'reward', 'bar'): deep(k, f.get(k), g.get(k))
    for k in sorted({*S['when'], *T['when']}):
        U, V = S['when'].get(k, []), T['when'].get(k, []); at = lambda L, d=(0, 0): sorted((q if q == 'laid' else (q[0] + d[0], q[1] + d[1]), t, w) for t, q, w in L) if all(q != 'laid' for _, q, _ in L) else sorted(((str(q), t, w) for t, q, w in L), key=str)
        if len(U) != len(V): say('when', f'{k}: {len(U)} things change in A, {len(V)} in B'); continue
        a_, b_ = at(U, go), at(V); n = sum(p[0] != q[0] for p, q in zip(a_, b_)); t = sum(p[1] != q[1] for p, q in zip(a_, b_)); o = sum(p[2] != q[2] for p, q in zip(a_, b_) if p[2] is not None and q[2] is not None)
        n and say('when', f'{k}: {n} of {len(U)} things change at another place'); not n and t and say('when', f'{k}: {t} of {len(U)} things change at another cycle ({_say(sorted({q[1] for q in a_}))} in A, {_say(sorted({q[1] for q in b_}))} in B)'); not n and o and say('when', f'{k}: {o} of {len(U)} things turn into another drawing or clip')
    return out


def works(f, g):
    """The same for two places where one works (work.json); one of them may have been laid into a server."""
    out = []; at = lambda w: w.get('thing', {}).get('at'); here = lambda v, o: [q - z for q, z in zip(v, o)] if v and o else v
    def bare(w):          # places from the thing one works at, looks from the first of them: neither the map nor the numbers of a server
        w = {k: v for k, v in w.items() if k not in ('ids', 'key', 'squares', 'stills')}; o = at(w); L = w.get('thing', {}).get('looks'); low = min((v for v in (L or {}).values() if isinstance(v, int)), default=0)
        for k, names in (('place', ('arrive',)), ('person', ('at', 'face')), ('thing', ('at',))):
            if isinstance(w.get(k), dict): w[k] = {**w[k], **{n: here(w[k][n], o) for n in names if w[k].get(n)}}
        if L: w['thing']['looks'] = {k: v - low if isinstance(v, int) else v for k, v in L.items()}
        if (w.get('window') or {}).get('items'): w['window'] = {**w['window'], 'items': sorted(w['window']['items'])}
        return w
    f, g = bare(f), bare(g)
    def deep(p, u, v):
        if u == v or p.rsplit('.', 1)[-1] in {*NUMBER, 'group', 'item'} and None not in (u, v): return
        if isinstance(u, dict) and isinstance(v, dict): [deep(f'{p}.{q}' if p else q, u.get(q), v.get(q)) for q in dict.fromkeys([*u, *v])]
        elif isinstance(v if u is None else u, dict) and None in (u, v): out.append((p.split('.')[0], f'only {"B" if u is None else "A"}: {p}'))
        else: out.append((p.split('.')[0], f'{p}: {_say(u)} in A, {_say(v)} in B'))
    deep('', f, g); return out


def main(a, o):
    if len(a) < 3: raise SystemExit(__doc__)
    W = [next((p for p in (Path(q), Path(q) / 'work.json') if p.is_file() and 'stages' in json.loads(p.read_text(encoding='utf8'))), None) for q in a[1:3]]
    L = works(*(json.loads(p.read_text(encoding='utf8')) for p in W)) if all(W) else same(read(a[1], o.get('add')), read(a[2], o.get('with'))); print(f'A: {a[1]}\nB: {a[2]}'); last = None
    for p, w in L: print(('' if p == last else p + '\n') + '    ' + w); last = p
    print(f'{len(L)} things differ' if L else 'one truth: nothing differs'); return int(bool(L))
