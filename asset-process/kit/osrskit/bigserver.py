"""A place of `bigplace.py` as files a TSPS server takes: every piece of ours, the game's things in other paints, the people, the map squares.

    from bigserver import Out
    O = Out(DEST, object=64800, npc=51000, model=1190000, seq=61000)          first free numbers; what is the same in two places is one number
    at = O.place(P, (100, 72), hide=['gone'], names={'bell': 'The bell'}, ops={'down': ['Climb-down']})      P on 2 x 2 map squares from that one; its tile 0,0 is returned
    ids = O.rows(P, at, 'gone')                                               what is not on the map but a plugin swaps in: [[object, x, y, shape, turn, storey]]
    n = O.person(FOLDER or (FOLDER, clip), ops=['Talk-to'])                   -> npc number; O.clip(FOLDER, name) -> the clip's number there
    O.write(plan)                                                             DEST/server, DEST/merge, DEST/plan.json

A dyed or raised game object goes as `baseId` with other fields: no model is sent for it. Houses of the place get map flag 4 (under a roof) inside, so this client takes roof and upper storeys away when somebody is in them.
A piece with `through` does not block by itself; the tiles of its foot that do are blocked on the map."""
import contextlib, hashlib, io, json, shutil
from pathlib import Path
from osrskit import export as X
from osrskit.asset import Asset, defined, game
from osrskit.mapout import Map


def halves(b, at=240):
    """A tall piece cut level at a storey's height: (what stands below, what stands above, let down by a storey): so a client can take the upper half away from over somebody's head."""
    from osrskit.model import Model
    m = Model.decode(b); V = [tuple(map(float, v)) for v in m.d['vertices']]; nv, nf = len(V), len(m.F); fk = [k for k, v in m.d.items() if isinstance(v, (list, tuple)) and len(v) == nf and k not in ('vertices', 'faces')]; vk = [k for k, v in m.d.items() if isinstance(v, (list, tuple)) and len(v) == nv and k not in ('vertices', 'faces') and k not in fk]; out = []
    for up in (False, True):
        inside = lambda v: (-v[1] >= at) if up else (-v[1] <= at); P, S, F, src = [], {}, [], []
        def pt(v, i):
            q = tuple(int(round(c)) for c in ((v[0], v[1] + at, v[2]) if up else v))
            if q not in S: S[q] = len(P); P.append((q, i))
            return S[q]
        for k, f in enumerate(m.F.tolist()):
            poly = []
            for a, c in zip(f, f[1:] + f[:1]):
                A, C = V[a], V[c]
                if inside(A): poly.append(pt(A, a))
                if inside(A) != inside(C) and A[1] != C[1]: t = (-at - A[1]) / (C[1] - A[1]); poly.append(pt([p + (q - p) * t for p, q in zip(A, C)], a))
            poly = [p for i, p in enumerate(poly) if p != poly[i - 1]]
            for i in range(1, len(poly) - 1):
                if len({poly[0], poly[i], poly[i + 1]}) == 3: F.append((poly[0], poly[i], poly[i + 1])); src.append(k)
        o = m.copy()
        for k in fk: o.d[k] = [m.d[k][i] for i in src]
        for k in vk: o.d[k] = [m.d[k][i] for _, i in P]
        o.d['vertices'] = [list(q) for q, _ in P]; o.d['faces'] = [type(m.d['faces'][0])(f) for f in F]; out.append(o.encode())
    return out


class Out:
    def __init__(s, dest, object=64800, npc=51000, model=1190000, seq=61000):
        s.dest = Path(dest); shutil.rmtree(s.dest, ignore_errors=True); s.S = s.dest / 'server'; s.S.mkdir(parents=True); s.first = dict(object=object, npc=npc, model=model, seq=seq); s.obj, s.npc, s.mid, s.sid = object, npc, model, seq
        s.assets, s.defs, s.like, s.models, s.people, s.figs, s.map, s.sent, s.note = [], [], {}, {}, {}, {}, Map(), 0, []
    def model(s, data, name):
        h = hashlib.sha256(data).hexdigest()[:32]
        if h in s.models: return s.models[h]
        p = s.S / 'data/assets/model' / f'{h}.dat'; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(data); n = X.packet(s.mid, data); s.sent += n; n > X.PACKET and s.note.append(f'TOO LARGE: {name} {n} bytes')
        s.assets.append(dict(kind='model', id=s.mid, name=f'{X.slug(name)}_{s.mid}', file=f'model/{h}.dat', hash=h, size=len(data))); s.models[h] = s.mid; s.mid += 1; return s.models[h]
    def number(s, P, use, names={}, ops={}, examine={}):
        """The object number of a thing of P (made at the first asking)."""
        if not isinstance(use, str): return use
        kind, b, size, shapes, spec = P.things[use]; f = dict(name=names.get(use, 'null'))
        if kind == 'raw':
            i, pairs, offset, ambient = P.dyed[use]; base = i; f = {}
            if use in names: f['name'] = names[use]
            if pairs: f.update(recolorFrom=[p[0] for p in pairs], recolorTo=[p[1] for p in pairs])
            if offset is not None: f['offsetHeight'] = offset
            if ambient is not None: f['ambient'] = ambient
        elif kind == 'own':
            base = None; w, h = size; sh = shapes[0]; m = s.model(b, use); f.update(models=[[m], [m]] if sh == 0 else [[m]], types=[0, 2] if sh == 0 else [defined(sh)], sizeX=w, sizeY=h, ambient=spec.get('ambient', 0), contrast=spec.get('contrast', 0) * 25, clipType=2 if spec.get('solid', True) and not spec.get('through') else 0)
            bad = set(spec) - {'ambient', 'contrast', 'solid', 'clip', 'through'}; assert not bad and not spec.get('clip'), (use, spec)
        else: raise SystemExit(f'{use}: a finished piece goes through `osrs.py export`')
        if use in ops: f.update(actions=(list(ops[use]) + [None] * 5)[:5], isInteractive=1)
        k = json.dumps([base, f], sort_keys=True)
        if k not in s.like: s.like[k] = s.obj; s.defs.append(dict(kind='loc', id=s.obj, baseId=base, fields=f)); s.obj += 1
        return s.like[k]
    def rows(s, P, at, tag, **k): return [[s.number(P, u, **k), at[0] + x, at[1] + y, sh if sh is not None else P._shapes(u)[0], r, z] for u, x, y, r, sh, z, g in P.rows if g == tag]
    def place(s, P, square, hide=(), span=range(-32, 96), roofed=None, split=(), under=(), **k):
        """split: tall pieces of ours that go up as two storeys; under: more boxes that count as under a roof (a gate's passage)."""
        for n in split:
            kind, b, size, shapes, spec = P.things[n]; lo, hi = halves(b); P.things[n] = (kind, lo, size, shapes, spec); P.things[n + '^'] = (kind, hi, size, shapes, {**spec, 'solid': False, 'through': None}); P.rows += [(n + '^', x, y, r, sh, z + 1, g) for u, x, y, r, sh, z, g in P.rows if u == n]
        X0, Y0 = square[0] * 64 + 32, square[1] * 64 + 32; H = [h['box'] for n, h in P.houses.items() if roofed is None or n in roofed] + list(under); shut = set()
        for u, x, y, r, sh, z, g in P.rows:
            if g in hide: continue
            sh = sh if sh is not None else P._shapes(u)[0]; s.map.put(s.number(P, u, **k), X0 + x, Y0 + y, sh, r, z)
            if isinstance(u, str) and P.things[u][0] == 'own' and P.things[u][4].get('through') and not z: a, b = P._size(u); assert r == 0; shut |= {(x + i, y + j) for i in range(a) for j in range(b)} - {(x + i, y + j) for i, j in P.things[u][4]['through']}
        for x in span:
            for y in span:
                t = P.tile(x, y); inside = any(a <= x <= c and b <= y <= d for a, b, c, d in H)
                s.map.tile(X0 + x, Y0 + y, **t, **(dict(flags=4) if inside else {}), **(dict(block=True) if (x, y) in shut else {}))
        for n, F in P.up.items():
            for z, f, paint in F: [s.map.tile(X0 + x, Y0 + y, z, over=paint, shape=0, turn=0) for x in span for y in span if f(x, y) and z < 4]
        return X0, Y0
    def person(s, use, ops=None, name=None, examine=None, talks=True):
        """A person of ours; (folder, clip): one whose stand is that clip."""
        k = json.dumps([str(use), ops, name])
        if k in s.people: return s.people[k]
        if isinstance(use, int): s.people[k] = use; return use
        folder, stance = use if isinstance(use, tuple) else (use, None); folder = Path(folder)
        if str(folder) not in s.figs:
            d = s.dest / 'pieces' / folder.name; i = s.npc; s.npc += 1
            with contextlib.redirect_stdout(io.StringIO()) as say: bad = X.main(folder, d, dict(npc=i, model=s.mid, seq=s.sid), name=folder.name)
            if bad: print(say.getvalue())
            shutil.copytree(d / 'tsps/server/data', s.S / 'data', dirs_exist_ok=True) if (d / 'tsps/server/data').exists() else None; q = json.loads((d / 'tsps/merge/custom-definitions.json').read_text(encoding='utf8'))['assets']; s.assets += q; s.mid += sum(a['kind'] == 'model' for a in q); s.sid += sum(a['kind'] == 'animation' for a in q)
            u = json.loads((d / f'tsps/server/plugins/world/data/unified/{X.slug(folder.name)}.json').read_text(encoding='utf8')); assert not u['sampled']; s.figs[str(folder)] = [u['definitions'][0], json.loads((d / 'made_from.json').read_text(encoding='utf8'))['clips'], False]; shutil.copy(d / 'tsps/server/plugins/world/UnifiedAssets.plugin.js', s.dest / 'UnifiedAssets.plugin.js')
        row, clips, used = s.figs[str(folder)]; f = dict(row['fields']); i = row['id']
        if used: i = s.npc; s.npc += 1
        s.figs[str(folder)][2] = True; f.pop('actions', None)
        if stance is not None: f['idleSeqId'] = clips[stance]['seq'] if isinstance(stance, str) else stance
        if ops: f['actions'] = (list(ops) + [None] * 5)[:5]
        if name: f['name'] = name
        s.defs.append(dict(kind='npc', id=i, baseId=None, fields=f)); s.people[k] = i; return i
    def clip(s, folder, c): return s.figs[str(Path(folder))][1][c]['seq'] if isinstance(c, str) else c
    def write(s, plan, name):
        dump = X._dump; dump(s.S / 'plugins/world/data/unified' / f'{name}.json', dict(definitions=s.defs, sampled=[])); dump(s.dest / 'merge/custom-definitions.json', dict(assets=s.assets)); dump(s.S / 'plugins/world/data' / f'{name}.json', plan); dump(s.dest / 'plan.json', plan)
        shutil.copy(s.dest / 'UnifiedAssets.plugin.js', s.S / 'plugins/world/UnifiedAssets.plugin.js') if (s.dest / 'UnifiedAssets.plugin.js').exists() else None; sq = s.map.write(s.S / 'data/regions')
        s.note += [f'objects {s.first["object"]} to {s.obj - 1} ({s.obj - s.first["object"]})', f'npcs {s.first["npc"]} to {s.npc - 1}', f'models {s.first["model"]} to {s.mid - 1} ({s.sent / 1e6:.2f} MB sent at a login)', f'clips {s.first["seq"]} to {s.sid - 1}', f'{len(s.map.rows)} things on squares {sq}']; print('\n'.join(s.note)); (s.dest / 'numbers.txt').write_text('\n'.join(s.note), encoding='utf8')
