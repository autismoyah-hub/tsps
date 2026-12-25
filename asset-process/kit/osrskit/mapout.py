"""Rooms and lairs for a TSPS server's map: what `export FOLDER DEST` does when FOLDER holds an ensemble.json.

    python osrs.py export examples/scenery-chandlery DEST --object 63500 --model 1012000 --seq 50600

DEST/tsps/server, merge   every piece of ours that stands in the room (each state is an object of its own), as for a single object
                          pieces that are the same (same name, same bytes, same clips) share one number: a server has only a few thousand for all lairs together
DEST/room.json            the ground and what stands on it, in room tiles: `stamp` puts it anywhere on a map

                          "when" of ensemble.json becomes `when` there: {moment: [[cycle, object that stands there, object it becomes, x, y, shape, rotation, laid on the mark?]]}

A map is whole squares of 64 x 64 tiles. The server reads data/regions/NUMBER.pack, also for squares the game does not have, and sends them to the client.

    from osrskit.mapout import Map
    m = Map(); m.stamp('DEST/room.json', (4640, 4620)); m.tile(4700, 4630, rgb='3f5a1c', over=173, high=32); m.put(1276, 4705, 4640); m.write('.../server/data/regions')

What the server cannot take from us: a floor colour of our own. `rgb` becomes the nearest of the game's own underlays.
Ground left without paint under a floor of our own gets the game's invisible floor, or no click would find it.
A piece blocks its tiles when it is `solid`; ground blocks only where a tile says `block` (land.py: 'block': True, or a function walk(x, y))."""
import contextlib, hashlib, io, json, runpy, shutil, sys
from functools import lru_cache
from pathlib import Path
import numpy as np
from . import export as X
from .asset import Asset, game, read_clip
from .codec import fxpack
from .lair import when
from .scenery import Room, overlay_like


CLEAR = 42                                             # the game's invisible floor: not drawn, and a click still finds it. Ground with no paint at all cannot be clicked, so nobody could walk there


@lru_cache(maxsize=1)
def _underlays():
    out = {}
    for i, b in game().c.files(2, 1).items():
        if b[:1] == b'\1': out[i] = tuple(b[1:4])
    return out


@lru_cache(maxsize=None)
def underlay_like(rgb):
    """The game's own blended floor colour nearest to 'rrggbb'. -> (id, how far off, 0 to 255)"""
    c = np.array(list(bytes.fromhex(rgb)), float); D = _underlays(); far = lambda i: float((((np.array(D[i]) - c) * (.6, 1, .5)) ** 2).sum()) ** .5; i = min(D, key=far); return i, far(i)


class ServerRoom(Room):
    """The room, with numbers for a server in place of the kit's own."""
    def __init__(self, path, first, ops=None):
        super().__init__(path); self.next, self.mine, self.ops, self.same = first, {}, ops or {}, {}

    def id(self, use, state=None):
        k = str(use), state
        if isinstance(use, int) or k in self._ids: return super().id(use, state)
        a = Asset(self.dir / use); a.d.update(a.d['states'][state] if state else {}); like = self.look(use, a.d); lid = self.same.setdefault(like, self.next); self.next += lid == self.next
        self.mine[k] = lid; self._ids[k] = lid, a.d.get('size', [1, 1]), a.d.get('shape', 10), a.name; return self._ids[k]

    def look(self, use, d):
        """What a piece is, whatever its folder is called: its row with the bytes in place of the names of its files. Two that say the same are one object, wherever they stand."""
        def of(v):
            if isinstance(v, dict): return {k: of(q) for k, q in v.items()}
            if isinstance(v, list): return [of(q) for q in v]
            f = self.dir / use / v if isinstance(v, str) and v else None
            if f is None or not f.exists(): return v
            return hashlib.sha256(b''.join(q.relative_to(f).as_posix().encode() + bytes(1) + q.read_bytes() for q in sorted(f.rglob('*')) if q.is_file()) if f.is_dir() else f.read_bytes()).hexdigest()
        return json.dumps([of({k: v for k, v in d.items() if k not in ('states', 'peers', 'build', 'idea', 'lineup')}), self.d.get('ops', {}).get(use)], sort_keys=True)


def main(folder, dest, ids=None, walk=None, states=False, quiet=False):
    """walk(x, y): where a player may go, in room tiles, when land.py has none. A lair cut into hundreds of pieces that are all `solid` ("floor_tiles" in ensemble.json)
    blocks by this alone. states: also every other state of the pieces that stand there, and what "spawn" names, for a plugin to swap in."""
    ids = dict(dict(object=63500, model=1012000, seq=50600, npc=50290), **(ids or {})); dest = Path(dest); R = ServerRoom(folder, ids['object']); rows = R.rows(); d = R.d; whole = 'floor_tiles' in d
    W = when(R); swaps = {k: [[r['cycle'], R.id(r['use'])[0], R.id(r['use'], r['state'])[0], *(r['at'] or (0, 0)), r['shape'], r['rot'], r['mark']] for r in L] for k, L in W.items()}; turning = {i for L in swaps.values() for r in L for i in r[1:3]}
    if states: [R.id(u, s) for u in dict.fromkeys([p['use'] for p in d['pieces'] + d.get('spawn', []) if not isinstance(p['use'], int)]) for s in [None] * (u in [p['use'] for p in d.get('spawn', [])]) + list(Asset(R.dir / u).d.get('states', {}))]
    w, h = d['room']; me = X.slug(d['name']); bad = 0; mid, sid = ids['model'], ids['seq']; assets, defs, samples, note, actors = [], [], [], [], {}
    S = dest / 'tsps/server'; first = {}; [first.setdefault(lid, k) for k, lid in R.mine.items()]
    for lid, (use, state) in first.items():
        n = f'{me}_{X.slug(use)}' + (f'_{state}' if state else ''); n += f'_{lid}' * (dest / 'pieces' / n).exists(); p = dest / 'pieces' / n; weighted = any(not isinstance(c, int) and read_clip(R.dir / use / c).get('bones') for c in Asset(R.dir / use).d['clips'].values()) and not state
        if weighted: actors[lid] = ids['npc'] + len(actors); note.append(f'{use}: its clip is weighted, so it is creature {actors[lid]} that stands still, on blocked ground')
        with contextlib.redirect_stdout(io.StringIO() if quiet else sys.stdout): bad |= X.main(R.dir / use, p, dict(object=lid, model=mid, seq=sid, npc=actors.get(lid)), state=state, name=n, ops=R.d.get('ops', {}).get(use), npc=weighted); shutil.copytree(p / 'tsps/server', S, dirs_exist_ok=True)
        q = json.loads((p / 'tsps/merge/custom-definitions.json').read_text(encoding='utf8'))['assets']; assets += q; mid += sum(a['kind'] == 'model' for a in q); sid += sum(a['kind'] == 'animation' for a in q)
        f = S / 'plugins/world/data/unified' / f'{n}.json'; f_ = json.loads(f.read_text(encoding='utf8')); defs += f_['definitions']; samples += f_['sampled']; sid += len(f_['sampled']); f.unlink()
    L = runpy.run_path(str(R.dir / d['land'])) if 'land' in d else {}; walk = walk or L.get('walk')             # before the pieces are told whether they block
    if whole and walk: [q['fields'].update(clipType=0) for q in defs if q['kind'] == 'loc']
    [q['fields'].update(seqRandomStart=False) for q in defs if q['kind'] == 'loc' and q['id'] in turning]                                   # or the client begins its clip anywhere
    X._dump(S / 'plugins/world/data/unified' / f'{me}.json', dict(definitions=defs, sampled=samples)); X._dump(dest / 'tsps/merge/custom-definitions.json', dict(assets=assets)); (dest / 'tsps/install.cjs').write_text(X.INSTALL, encoding='utf8', newline='\n')
    T, up = {}, {}
    if 'land' in d:
        if whole and not walk: note.append('NOBODY KNOWS WHERE A PLAYER MAY GO: every piece is solid; give land.py a function walk(x, y)')
        for x in range(max(-44, w // 2 - 52), min(w + 44, w // 2 + 52)):
            for y in range(max(-44, h // 2 - 52), min(h + 44, h // 2 + 52)):
                t = L['tile'](x, y)
                if t and t.get('over') is None and not t.get('rgb') and 'under' not in t: t = dict(t, over=CLEAR)
                if t: T[x, y] = dict(t, **({'block': True} if walk and not walk(x, y) else {}))
                if 'upper' in L and (t := L['upper'](x, y)): up[x, y] = t          # one storey up: the head of a cliff
    elif 'floor' in d:
        f = d['floor']; out = 10
        for x in range(-out, w + out):
            for y in range(-out, h + out):
                T[x, y] = dict(rgb=f['rgb'], **({'over': f['overlay']} if f.get('overlay') is not None else {})) if 0 <= x < w and 0 <= y < h else dict(rgb=f.get('outside', '3f4a2c'))
    for lid, x, y, _, _, (a, b), _ in rows:
        if lid in actors: [T.setdefault((x + i, y + j), {}).update(block=True) for i in range(a) for j in range(b)]
    off = {c: underlay_like(c) for c in {t['rgb'] for t in T.values() if t.get('rgb')}}
    for c, (i, far) in off.items():
        if far > 12: note.append(f'floor colour {c}: the nearest the server has is underlay {i} ({bytes(_underlays()[i]).hex()}), {far:.0f} off')
    X._dump(dest / 'room.json', dict(name=d['name'], room=[w, h], tiles=[[x, y, t] for (x, y), t in T.items()] + [[x, y, t, 1] for (x, y), t in up.items()], rows=[[int(lid), x, y, sh, r] + [1] * getattr(lid, 'plane', 0) for lid, x, y, sh, r, _, _ in rows if lid not in actors], actors=[[actors[lid], x, y, r, max(z)] for lid, x, y, _, r, z, _ in rows if lid in actors], own={f'{u}{":" + s if s else ""}': i for (u, s), i in R.mine.items()}, **({'when': swaps} if swaps else {})))
    note += [f'{len(R.mine)} pieces of our own, {len(first)} of them different, objects {ids["object"]} to {R.next - 1}, models to {mid - 1}, clips to {sid - 1}', f'{len(rows)} placed', 'room.json: put it on a map with osrskit.mapout.Map']
    (dest / 'README.md').write_text(f'# {d["name"]}: export of a room\n\n' + '\n'.join('- ' + n for n in note) + '\n', encoding='utf8'); print('\n'.join(note)); return bad


def one_square(room, square):
    """Where to `stamp` a room so that all its pieces, or at least all that change in a fight, stand on that one map square, (x, y): a client builds a square's objects anew with every change of one of them."""
    d = json.loads(Path(room).read_text(encoding='utf8')); moving = [(r[3], r[4]) for L in d.get('when', {}).values() for r in L if not r[7]]
    for P in ([(r[1], r[2]) for r in d['rows']], moving):
        if not P: continue
        (a, b), (c, e) = [(min(v), max(v)) for v in zip(*P)]
        if b - a < 64 and e - c < 64 or not moving: return square[0] * 64 + 32 - (a + b + 1) // 2, square[1] * 64 + 32 - (c + e + 1) // 2
    raise ValueError('the pieces that change in a fight reach over more than 64 tiles: a change cannot stay on one square')


def swaps(room, at):
    """room.json's `when` in world tiles, for a room stamped at `at`: what a plugin needs. A row laid on the mark keeps 0, 0: put its middle where the blow fell."""
    d = json.loads(Path(room).read_text(encoding='utf8')); return {k: [[c, a, b, *((x, y) if m else (at[0] + x, at[1] + y)), sh, r, m] for c, a, b, x, y, sh, r, m in L] for k, L in d.get('when', {}).items()}


class Map:
    """Ground and objects over any number of map squares, in world tiles."""
    def __init__(self): self.T, self.rows = {}, []

    def tile(self, x, y, plane=0, **t):
        """rgb, over (id or 'rrggbb'), shape, turn, high (units, steps of 8), block. Keeps what it does not name; None takes a thing away."""
        k = self.T.setdefault((x, y, plane), {})
        for a, b in t.items():
            if b is None: k.pop(a, None)
            else: k[a] = b

    def put(self, lid, x, y, shape=10, rot=0, plane=0): self.rows.append((lid, x, y, plane, shape, rot))

    def stamp(self, room, at, ground=lambda x, y: True, rows=lambda r: True):
        """room.json with its tile 0,0 on `at`. ground(x, y), rows([id, x, y, shape, rotation]): which of it to take, in room tiles. -> its own objects {piece: id}. `actors` of room.json (pieces that had to become creatures) are for a plugin to stand there: [npc, x, y, rotation, size]"""
        d = json.loads(Path(room).read_text(encoding='utf8')); X0, Y0 = at
        for x, y, t, *z in d['tiles']:
            if ground(x, y): self.T[X0 + x, Y0 + y, z[0] if z else 0] = dict(t)
        for r in d['rows']:
            if rows(r): self.put(r[0], X0 + r[1], Y0 + r[2], r[3], r[4], *r[5:])
        return d['own']

    def write(self, dest):
        dest = Path(dest); dest.mkdir(parents=True, exist_ok=True); squares = {(x >> 6, y >> 6) for x, y, _ in self.T} | {(r[1] >> 6, r[2] >> 6) for r in self.rows}
        for rx, ry in sorted(squares):
            b = bytearray(); put = lambda v: b.extend(int(v).to_bytes(2, 'big'))
            for plane in range(4):
                for x in range(rx * 64, rx * 64 + 64):
                    for y in range(ry * 64, ry * 64 + 64):
                        t = self.T.get((x, y, plane), {})
                        if plane and t.get('flags', 0) & 2 and t.get('over') is None and 'under' not in t and not t.get('rgb'): t = {**t, 'over': 42}          # a bridge needs a floor of its own, be it the invisible one: this client takes a floor piece over nothing for debris and does not draw it
                        if t.get('over') is not None: put(2 + 4 * t.get('shape', 0) + t.get('turn', 0)); put(1 + (t['over'] if isinstance(t['over'], int) else overlay_like(t['over'])))
                        if t.get('block') or t.get('flags'): put(49 + (t.get('flags', 0) | bool(t.get('block'))))
                        if t.get('rgb') or 'under' in t: put(82 + (t['under'] if 'under' in t else underlay_like(t['rgb'])[0]))
                        k = round(t.get('high', 0) / 8)
                        if plane and 'high' not in t: put(0)
                        else: put(1); b.append(0 if k < 1 else min(255, max(2, k)))          # whole4: a storey may say its own height (a bridge)
            ob = fxpack.encode_locations([(lid, p, x & 63, y & 63, sh, r) for lid, x, y, p, sh, r in self.rows if (x >> 6, y >> 6) == (rx, ry)]); n = lambda v: int(v).to_bytes(4, 'big', signed=True)
            (dest / f'{rx << 8 | ry}.pack').write_bytes(n(1) + n(-1) + n(-1) + n(rx) + n(ry) + n(len(ob)) + ob + n(len(b)) + bytes(b))
        return sorted(rx << 8 | ry for rx, ry in squares)
