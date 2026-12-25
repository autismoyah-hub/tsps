"""Our assets inside a throw-away copy of the game's cache, so the real client draws them by its own path.

    with Overlay() as o:
        nid = o.npc(record, {0: model_bytes})      # record as codec/npcdef describes; models by position
        o.sequence(sid, folder); o.base(bid, bytes); lid = o.object(def, bytes); gid = o.spot(def, bytes)
        cache = o.build()

New ids are taken from free ranges; nothing real is replaced. Identical content reuses the last built copy."""
import copy, hashlib, json, shutil, time, os
from pathlib import Path
from .codec import animlib as A, fxpack, npcdef, fxlib, itemcodec
from . import config


class Overlay:
    FREE = dict(model=63000, npc=16500, object=62500, spot=4200, seq=28000, item=60000, frames=20000, curves=20000, base=9000, underlay=900)

    def __init__(self):
        self.src = config.path('cache239')
        self.models, self.npcs, self.objects, self.spots, self.seqs, self.bases, self.frames, self.items = {}, {}, {}, {}, {}, {}, {}, {}
        self.maps, self.underlays, self.curves = {}, {}, {}
        self._n = dict(self.FREE)

    def _id(self, k):
        self._n[k] += 1
        return self._n[k] - 1

    def model(self, data):
        for i, b in self.models.items():
            if b == data: return i
        i = self._id('model'); self.models[i] = bytes(data); return i

    def npc(self, rec, models=None):
        """rec['models'] may hold cache ids, or None at positions filled from `models` {position: bytes}."""
        rec = {k: v for k, v in rec.items() if k in npcdef.RENDER_FIELDS}
        ids = list(rec.get('models') or [])
        for p, b in (models or {}).items():
            while len(ids) <= p: ids.append(None)
            ids[p] = self.model(b)
        rec['models'] = ids
        i = self._id('npc'); self.npcs[i] = npcdef.encode(rec); return i

    def object(self, d, models=None):
        d = dict(d); d['models'] = [self.model(b) for b in models] if models else d['models']
        i = self._id('object'); self.objects[i] = fxpack.encode_object(d); return i

    def underlay(self, rgb):
        """A floor colour ('6a5a44') for map squares of our own."""
        b = fxpack.encode_underlay({'rgb': rgb})
        for i, x in self.underlays.items():
            if x == b: return i
        i = self._id('underlay'); self.underlays[i] = b; return i

    def square(self, region, tiles, rows=()):
        """A map square of our own at a free place. region = (x // 64) << 8 | y // 64. tiles: {(plane, x, y): {'underlay': id, 'overlay': id,
        'height': units of 8}} with x, y 0..63 (see fxpack.encode_terrain). rows: (object id, plane, x, y, shape, rotation)."""
        tiles = {k: {f: v + 1 if f in ('underlay', 'overlay') else v for f, v in t.items()} for k, t in tiles.items()}       # stored one up: 0 is none
        self.maps[region] = {0: fxpack.encode_terrain(tiles), 1: fxpack.encode_locations(list(rows))}; return region

    def item(self, spec):
        i = self._id('item'); self.items[i] = bytes(itemcodec.encode(spec)); return i

    def spot(self, d, model=None):
        d = dict(d)
        if model is not None: d['model'] = self.model(model)
        i = self._id('spot'); self.spots[i] = fxpack.encode_spot(d); return i

    def sequence(self, sid, folder):
        """A compiled clip folder: seq.dat, frame_G_F.dat and base_B.dat. Frame groups and new skeletons get fresh ids here, so
        clips of different assets never clash; a skeleton the game already has is used as it is."""
        folder = Path(folder); seq = A.decode_sequence((folder / 'seq.dat').read_bytes()); game = A.Cache(self.src)
        if seq.get('cached_animation') is not None:                      # a weighted clip: its curves and its bones
            data = next(folder.glob('base_*.dat')).read_bytes(); same = [k for k, v in self.bases.items() if v == data]; bid = same[0] if same else self._id('base'); self.bases[bid] = data
            a = (folder / 'anim.dat').read_bytes(); g = self._id('curves'); self.curves[g] = a[:1] + bid.to_bytes(2, 'big') + a[3:]; seq['cached_animation'] = g << 16; seq.pop('ops', None); self.seqs[sid] = A.encode_sequence(seq); return sid
        base_id, group = {}, self._id('frames'); files, ids = {}, {}
        for f in seq['frames']:
            if f not in ids:
                b = (folder / f'frame_{f >> 16}_{f & 65535}.dat').read_bytes(); old = int.from_bytes(b[:2], 'big')
                if old not in base_id:
                    p = folder / f'base_{old}.dat'; data = p.read_bytes() if p.exists() else None
                    if data is None or (old in game.reference(1)['groups'] and A.unpack(game.raw(1, old)) == data): base_id[old] = old
                    else:
                        same = [k for k, v in self.bases.items() if v == data]
                        base_id[old] = same[0] if same else self._id('base'); self.bases[base_id[old]] = data
                n = len(files) + 1; files[n] = base_id[old].to_bytes(2, 'big') + b[2:]; ids[f] = group << 16 | n
        seq['frames'] = [ids[f] for f in seq['frames']]; seq.pop('ops', None)
        self.frames[group] = files; self.seqs[sid] = A.encode_sequence(seq); return sid

    def key(self):
        h = hashlib.sha256()
        for k in ('models', 'npcs', 'objects', 'spots', 'seqs', 'bases', 'items', 'underlays', 'curves'):
            for i, b in sorted(getattr(self, k).items()): h.update(f'{k}{i}:'.encode() + hashlib.sha256(b).digest())
        for g, fs in sorted(self.frames.items()):
            for f, b in sorted(fs.items()): h.update(f'f{g}.{f}:'.encode() + hashlib.sha256(b).digest())
        for g, fs in sorted(self.maps.items()): h.update(f'map{g}:'.encode() + hashlib.sha256(fs[0]).digest() + hashlib.sha256(fs[1]).digest())
        return h.hexdigest()[:20]

    def build(self):
        src = A.Cache(self.src)
        refs = {}
        def ref(a):
            if a not in refs: refs[a] = copy.deepcopy(src.reference(a))
            return refs[a]
        root = config.path('scratch') / 'overlays'; out = root / self.key()
        if (out / 'done').exists():
            os.utime(out / 'done'); return out
        clash = [f'model {i}' for i in self.models if i in ref(7)['groups']] + [f'frame group {g}' for g in self.frames if g in ref(0)['groups']] + [f'curves {g}' for g in self.curves if g in ref(22)['groups']] + [f'map square {g}' for g in self.maps if g in ref(5)['groups']]
        conf = {9: self.npcs, 6: self.objects, 13: self.spots, 12: self.seqs, 10: self.items, 1: self.underlays}
        for g, add in conf.items():
            clash += [f'config {g}:{i}' for i in add if i in set(ref(2)['groups'][g]['files'])]
        if clash: raise SystemExit('ids already used by the game: ' + ', '.join(clash))
        for d in sorted(root.glob('*'), key=lambda p: p.stat().st_mtime)[:-4] if root.exists() else []:
            if (d / 'done').exists() and time.time() - (d / 'done').stat().st_mtime > 240: shutil.rmtree(d, ignore_errors=True)
        tmp = root / f'{self.key()}.{os.getpid()}'
        shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir(parents=True)
        for p in Path(self.src).iterdir():
            if p.name.startswith('main_file_cache.'): shutil.copyfile(p, tmp / p.name)
        touched = {a: src.raw(255, a) for a in ()}
        put = lambda a, g, files, **k: fxpack.store(tmp, a, g, files, ref(a), **k)
        for i, b in self.models.items(): put(7, i, {0: b}, version=1); touched[7] = 1
        for i, b in self.bases.items(): put(1, i, {0: b}, version=1); touched[1] = 1
        for g, fs in self.frames.items(): put(0, g, fs, version=1); touched[0] = 1
        for g, b in self.curves.items(): put(22, g, {0: b}, version=1); touched[22] = 1
        for g, fs in self.maps.items(): put(5, g, fs, version=1); touched[5] = 1
        for g, add in conf.items():
            if add: put(2, g, {**src.files(2, g), **add}); touched[2] = 1
        for a in touched:
            r = refs[a]; r['version'] += 1; raw = src.raw(255, a)
            fxpack.write_group(tmp, 255, a, A.pack_container(A.build_reference(r)) + raw[A.container_span(raw):])
        chk = A.Cache(tmp)                               # read back what was added
        for i, b in self.models.items(): assert chk.file(7, i, 0) == b
        for g, fs in self.frames.items(): assert chk.files(0, g) == fs
        for g, b in self.curves.items(): assert chk.file(22, g, 0) == b
        for g, add in conf.items():
            back = chk.files(2, g) if add else {}
            assert all(back[i] == b for i, b in add.items())
        (tmp / 'done').write_text('')
        try: tmp.rename(out)
        except OSError: shutil.rmtree(tmp, ignore_errors=True)      # another process built the same content first
        return out

    def __enter__(self): return self
    def __exit__(self, *a): pass
