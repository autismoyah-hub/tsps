"""Read the real game (revision 239 cache): NPCs, objects, items, graphics, sequences, models, names. Read only."""
from functools import lru_cache
import numpy as np
from .codec import animlib as A, modelio, npcdef, fxlib
from . import config
from .model import Model


class Game:
    def __init__(self, cache=None):
        self.root = cache or config.path('cache239')
        self.c = A.Cache(self.root)

    @lru_cache(maxsize=None)
    def configs(self, group):
        return self.c.files(2, group)

    # ---- definitions
    def npc(self, i):
        return npcdef.decode(self.configs(9)[i])

    @lru_cache(maxsize=1)
    def npcs(self):
        out = {}
        for i, b in self.configs(9).items():
            try:
                out[i] = npcdef.decode(b)
            except ValueError:
                pass
        return out

    def obj(self, i):
        from .codec import locdef
        return locdef.decode(self.configs(6)[i])

    @lru_cache(maxsize=1)
    def objs(self):
        from .codec import locdef
        out = {}
        for i, b in self.configs(6).items():
            try:
                out[i] = locdef.decode(b)
            except Exception:
                pass
        return out

    def spot(self, i):
        return fxlib.decode_spot(self.configs(13)[i])

    @lru_cache(maxsize=None)
    def names(self, kind):
        """Jagex's own internal names: kind = npc | obj | item | seq | spot  -> {id: name}"""
        g = {'item': 0, 'npc': 1, 'obj': 6, 'seq': 7, 'spot': 8}[kind]
        try:
            return {i: b.decode('cp1252', 'replace') for i, b in self.c.files(24, g).items()}
        except KeyError:
            return {}

    # ---- sequences
    def seq(self, i):
        return A.decode_sequence(self.configs(12)[i])

    @lru_cache(maxsize=64)
    def frames(self, gid):
        return self.c.files(0, gid)

    @lru_cache(maxsize=None)
    def base(self, bid):
        return A.decode_base(self.c.file(1, bid, 0))

    def seq_base(self, i):
        """The skeleton (frame base) a classic sequence plays on; None for a weighted (archive 22) sequence."""
        s = self.seq(i)
        if s.get('cached_animation') is not None or not s['frames']:
            return None
        f = s['frames'][0]
        return int.from_bytes(self.frames(f >> 16)[f & 65535][:2], 'big')

    def skeleton_id(self, i):
        """The frame base any sequence plays on, classic or weighted."""
        s = self.seq(i); q = s.get('cached_animation')
        return int.from_bytes(self.c.file(22, q >> 16, q & 65535)[1:3], 'big') if q is not None else self.seq_base(i)

    @lru_cache(maxsize=1)
    def base_of_all(self):
        """{sequence id: base id} for every sequence (about 20 s the first time; cached on disk)."""
        import json
        p = config.path('scratch') / 'skeleton_of_all.json'
        if p.exists():
            return {int(k): v for k, v in json.loads(p.read_text()).items()}
        d = {}
        for i in self.configs(12):
            try:
                b = self.skeleton_id(i)
            except Exception:
                b = None
            if b is not None:
                d[i] = b
        p.write_text(json.dumps(d))
        return d

    def same_skeleton(self, base):
        """Everything Jagex plays on one skeleton: {sequence id: internal name}."""
        n = self.names('seq')
        return {i: n.get(i, '') for i, b in self.base_of_all().items() if b == base}

    # ---- models
    def model(self, mid):
        return Model.decode(self.c.file(7, mid, 0))

    def body(self, npc_id):
        """The creature as the client assembles it: parts combined, recoloured. Definition scale is NOT applied
        (the client scales after animating); see Model.scaled."""
        d = self.npc(npc_id)
        m = Model.combine([self.model(x) for x in d['models']])
        return m.recolour(d['recolor'])

    def find(self, text, kind='npc'):
        """Search display names and Jagex's internal names."""
        t = text.lower().split()
        disp = {i: d['name'] for i, d in (self.npcs() if kind == 'npc' else self.objs() if kind == 'obj' else {}).items()}
        nm = self.names(kind)
        out = []
        for i in sorted(set(disp) | set(nm)):
            s = f'{disp.get(i, "")} {nm.get(i, "")}'.lower()
            if all(w in s for w in t):
                out.append((i, disp.get(i, ''), nm.get(i, '')))
        return out
