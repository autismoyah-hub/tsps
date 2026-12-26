"""Worn gear and weapons: read a real one, change it, wear it in the real client beside real ones, check it.

    python osrs.py gear find torva                                              worn items by name
    python osrs.py gear study 26382+26384+26386,22326+22327+22328 study.png     sets of real items, worn, every side, both sexes
    python osrs.py gear atlas 26384 atlas.png [--sex f]                         where each label and each paint of a donor lies
    python osrs.py gear new FOLDER 26382+26384+26386                            a new asset on these donors (or one item)
    python osrs.py gear board FOLDER [--versus F,F] [--zoom 3] [--only head] [--sexes m|f|mf] [--peers none]    ours over its peers
    python osrs.py gear motion FOLDER [SEQ,SEQ] [--sex f] [--view rear34]       strips and films beside the first peer
    python osrs.py gear motion FOLDER special|stand|walk.. [--views front34,side] [--at 0,20] [--still] [--zoom 3] [--peers none]      one clip of ours beside every peer's own
                                      [--on outfits --with GEARFOLDER,..]       the same clip on bare, plate, robe and cape, both sexes
    python osrs.py gear check FOLDER [--sexes m] [--quick]                      holes, cracks, piercing, helm fit, against real sets
    python osrs.py gear icon FOLDER [--fit]                                     36x32 icons by the client, beside the peers'; --fit frames ours
    python osrs.py gear turns FOLDER weapon [--xan 0,64,128] [--yan 0,256]      the inventory model from 40 angles, to choose the icon's

Everything here is in AUTHOR space, the same as sculpt.Skin: (x, up, back). The wearer's RIGHT hand is at NEGATIVE x, the FRONT is
NEGATIVE back, feet at up 0, collar 164, crown 196 (male). asset.json:

  {"name": "...", "kind": "gear", "build": "build.py",
   "pieces": {"head": {"donor": 26382, "male": "head-m.bin", "female": "head-f.bin", "inventory": "head-i.bin"}, "body": {...}, "legs": {...}},
   "wear": {"hands": 7462, "feet": 11836},        what the other slots hold, on ours and on the peers
   "peers": {"Torva": [26382, 26384, 26386], ...},  real sets (or single weapons) seen in the same camera
   "anims": {"stand": 808, "walk": 819, "run": 824, "attack": 390},      a number, or the folder of a clip of your own ("clips/stand"); "special" too: craft/player-motion.md
   "peer_anims": {"Elder maul": {"special": 11124}},                    clips of a peer that the server's table does not name
   "style": "ranged"}                              what `motion` plays: melee (default), ranged (bow, crossbow, blowpipe) or magic
  A single item may give slot, donor, male, female, inventory at the top level instead of pieces. A piece may also give "icon"
  {zoom, angles, offset}, "wear_offset" [male, female], "hides" [slot numbers], "ambient", "contrast"."""
import json, math, pickle, shutil, subprocess, tempfile
from collections import Counter, defaultdict
from functools import lru_cache
from itertools import permutations, product
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from . import colour, config, home, stage
from .asset import game, read_clip
from .codec import itemdef
from .model import Model
from .overlay import Overlay

SLOTS = dict(head=0, cape=1, neck=2, weapon=3, body=4, shield=5, legs=7, hands=9, feet=10)
NAME = {v: k for k, v in SLOTS.items()}
KIT = dict(m={8: 230, 11: 249, 4: 28515, 6: 26632, 9: 176, 7: 28285, 10: 181}, f={8: 403, 11: 456, 4: 18554, 6: 3476, 9: 353, 7: 14423, 10: 358})
PART = {8: 'hair', 11: 'jaw', 6: 'arms', **NAME}
HAND = np.array([-30.8, 96.3, .7])                       # centre of the weapon hand (label 27), male; the off hand mirrors it
SWAP = {21: 25, 20: 26, 19: 22, 17: 23, 18: 24, 27: 28, 44: 43, 42: 40, 33: 36, 34: 35, 31: 37, 32: 38, 48: 47, 45: 46, 59: 60, 80: 81, 166: 167, 83: 82, 77: 76}
SWAP.update({v: k for k, v in list(SWAP.items())})
LIMB = {**dict.fromkeys((17, 18, 19, 20, 21, 27), 1), **dict.fromkeys((22, 23, 24, 25, 26, 28), 2),
        **dict.fromkeys((42, 44, 34, 31, 32, 33, 80, 83, 77, 166, 48, 45), 3), **dict.fromkeys((40, 43, 35, 37, 38, 36, 81, 82, 76, 167, 47, 46), 4)}
# exact joints of a worn piece with its neighbours: male point -> female point (x >= 0; the waist is not symmetric in the real game)
SEAMS = {0: {(7, 164, -8): (4, 161, -3), (7, 165, 4): (5, 162, 5), (3, 169, -9): (1, 168, -5), (5, 173, 2): (3, 169, 3)},
         4: {(7, 164, -8): (4, 161, -3), (7, 165, 4): (5, 162, 5), (13, 114, 8): (12, 121, 5), (13, 114, -8): (9, 121, -8), (11, 114, -8): (9, 121, -8), (-13, 114, 8): (-13, 121, 5),
             (32, 114, -2): (26, 110, 0), (25, 114, -2): (21, 110, 0), (25, 114, 4): (21, 110, 4), (32, 114, 4): (26, 110, 4)},
         7: {(13, 114, 8): (12, 121, 5), (-13, 114, 8): (-13, 121, 5), (13, 114, -8): (9, 121, -8), (12, 18, -4): (12, 17, -3), (6, 18, -4): (7, 17, -3), (12, 19, 6): (12, 18, 3), (6, 19, 6): (7, 18, 3)}}
VIEWS = ('front', 'front34', 'side', 'rear34', 'rear'); OTHER = ('front', 'front34b', 'sideb', 'rear34b', 'rear')          # OTHER: from the wearer's right
MOVES = (808, 819, 824, 390, 7045)                       # stand, walk, run, one-hand slash, two-hand slash
STYLES = dict(ranged=[808, 819, 426, 4230, 5061], magic=[808, 819, 711, 1979])                      # bow, crossbow, blowpipe; a cast and a barrage
KINDS = ('stand', 'walk', 'run', 'attack', 'block', 'special')
MIRROR = np.array([-1, 1, 1])
# what a player's clip must also play on: {name: ({slot: item id}, sex)}. Bare; heavy plate; a robe to the floor; a cape
OUTFITS = {'bare': ({}, 'm'), 'bare f': ({}, 'f'), 'Torva': ({0: 26382, 4: 26384, 7: 26386, 9: 7462, 10: 11836}, 'm'), 'Justiciar f': ({0: 22326, 4: 22327, 7: 22328, 9: 22981, 10: 13239}, 'f'),
           'Ancestral': ({0: 21018, 4: 21021, 7: 21024}, 'm'), 'Ancestral f': ({0: 21018, 4: 21021, 7: 21024}, 'f'), 'Bandos, cape': ({0: 10828, 1: 6570, 4: 11832, 7: 11834, 9: 7462, 10: 11836}, 'm')}
JOIN = {tuple(sorted(p)) for p in (('head', 'body'), ('body', 'legs'), ('body', 'hands'), ('legs', 'feet'), ('arms', 'hands'), ('arms', 'body'), ('jaw', 'body'), ('head', 'hair'), ('head', 'jaw'))}


# ---------------------------------------------------------------- real items
@lru_cache(maxsize=None)
def item(i):
    """The definition as the client resolves it (notes and placeholders followed)."""
    return itemdef.resolve(game().configs(10), i)


def slot_of(i): return item(i)['wear_positions'][0]


def find(text, worn=True):
    """[(id, name)] of real items by name; worn: only things that can be put on."""
    out = []; t = text.lower().split()
    for i, b in game().configs(10).items():
        if t and t[0].encode() not in b.lower(): continue
        d = item(i)
        if all(w in d['name'].lower() for w in t) and (not worn or d['wear_models'][0][0] != -1) and d['note'][1] == d['placeholder'][1] == d['bought'][1] == -1: out.append((i, d['name']))
    return out


@lru_cache(maxsize=None)
def _worn(i, sex):
    d = item(i); g = int(sex == 'f'); ids = [m for m in d['wear_models'][g] if m != -1]
    if not ids: raise SystemExit(f'{i} {d["name"]} has no {"female" if g else "male"} worn model')
    m = Model.combine([game().model(k) for k in ids]).recolour(d['recolor']); y = d['wear_offset'][g]
    if y: m.d['vertices'] = [[a, b + y, c] for a, b, c in m.d['vertices']]
    return m


def worn(i, sex='m'): return _worn(i, sex).copy()


def inventory(i):
    d = item(i); return game().model(d['model']).recolour(d['recolor'])


@lru_cache(maxsize=1)
def _server():
    try: d = json.loads(config.path('server_items').read_text(encoding='utf8'))
    except SystemExit: return {}
    return {e['id']: e for e in (d if isinstance(d, list) else d.values()) if e}


def anims(i):
    """{stand, walk, run, block, attack} the server plays for a weapon. The cache does not hold them; without the server's table: defaults."""
    e = _server().get(i, {}); out = dict(stand=808, walk=819, run=824)
    for k in ('stand', 'walk', 'run', 'block', 'attack'):
        v = e.get(k + 'Anim'); v = next(iter(v.values()), None) if isinstance(v, dict) else v          # some weapons: one per attack style
        if isinstance(v, int) and v > 0: out[k] = v
    if 'attack' not in out and out['stand'] != 808:                          # the server leaves it to the weapon class: look for the stand's own sister
        n = game().names('seq'); stem = n.get(out['stand'], '').rsplit('_', 1)[0]; out.update({'attack': i for i, t in n.items() if stem and t == stem + '_attack'})
    return out


# ---------------------------------------------------------------- the dressed figure, in numbers
def up(V):
    """Game axes (y down) <-> author axes (up)."""
    return np.asarray(V, float).reshape(-1, 3) * [1, -1, 1]


def figure(wear, sex='m'):
    """wear: {slot number: item id, Model, (Model, hidden slots) or None}. -> (Model as the client merges it, owner name of every face)."""
    hid, parts = set(), {}
    for s, x in wear.items():
        if x is None: continue
        if isinstance(x, tuple): x, also = x
        elif isinstance(x, int): also = [p for p in item(x)['wear_positions'][1:] if p >= 0]
        else: also = {0: [8, 11], 4: [6]}.get(s, [])
        parts[s] = worn(x, sex) if isinstance(x, int) else x; hid.update([s, *also])
    for s, k in KIT[sex].items():
        if s not in hid: parts[s] = game().model(k)
    order = sorted(parts); m = Model.combine([parts[s] for s in order])
    return m, np.repeat(np.array([PART[s] for s in order], object), [len(parts[s].d['faces']) for s in order])


# ---------------------------------------------------------------- male -> female, learned from real items
@lru_cache(maxsize=None)
def _pairs(slot):
    """Male point -> female point: every real item of the slot whose two models are the same mesh reshaped, plus the two bare bodies."""
    f = config.path('scratch') / f'warp-{slot}.pkl'
    if f.exists(): return pickle.loads(f.read_bytes())
    from scipy.optimize import linear_sum_assignment
    A, B, K, seen, g = [], [], [], set(), game()
    for i in g.configs(10):
        d = item(i); k = tuple(map(tuple, d['wear_models']))
        if d['wear_positions'][0] != slot or -1 in (k[0][0], k[1][0]) or k in seen or k[0] == k[1]: continue
        seen.add(k)
        try: a, b = _worn(i, 'm'), _worn(i, 'f')
        except Exception: continue
        if a.d['faces'] != b.d['faces'] or len(a.d['vertices']) != len(b.d['vertices']): continue
        A.append(up(a.V)); B.append(up(b.V)); K.append(a.L)
    for s in {0: (11,), 4: (4, 6), 7: (7,), 9: (9,), 10: (10,)}.get(slot, ()):
        a, b = g.model(KIT['m'][s]), g.model(KIT['f'][s])
        for l in set(a.L.tolist()):
            p, q = up(a.V)[a.L == l], up(b.V)[b.L == l]
            if len(p) != len(q): continue
            r, c = linear_sum_assignment(np.linalg.norm((p - p.mean(0))[:, None] - (q - q.mean(0))[None], axis=2))
            for _ in range(3): A.append(p[r]); B.append(q[c]); K.append(np.full(len(r), l))
    out = np.vstack(A), np.vstack(B), np.concatenate(K); f.write_bytes(pickle.dumps(out)); return out


def to_female(P, slot, labels=None, k=24):
    """Carry male author-space points to the female figure by what real items of the slot do there. labels keep an arm from pulling the chest."""
    from scipy.spatial import cKDTree
    slot = SLOTS.get(slot, slot); P = np.asarray(P, float).reshape(-1, 3); out = P.copy()
    if slot in (3, 5): return P + ([4, -5, 1] if slot == 3 else [-5, -7, 1])      # what most real weapons and shields do
    A, B, K = _pairs(slot); lim = np.array([LIMB.get(int(l), 0) for l in K]); mine = np.array([LIMB.get(int(l), 0) for l in labels]) if labels is not None else np.zeros(len(P), int)
    for g in set(mine.tolist()):
        s = lim == g if (lim == g).sum() > k else np.ones(len(lim), bool); m = mine == g
        d, j = cKDTree(A[s]).query(P[m], k); w = 1 / (d + 1.5) ** 2; w /= w.sum(1, keepdims=True); out[m] = P[m] + ((B[s] - A[s])[j] * w[..., None]).sum(1)
    for n, p in enumerate(np.rint(P).astype(int).tolist()):              # a seam point goes exactly onto her seam
        q = SEAMS.get(slot, {}); t = q.get(tuple(p)); f = q.get((-p[0], p[1], p[2])) if t is None else None
        if t or f: out[n] = t or (-f[0], f[1], f[2])
    return out


# ---------------------------------------------------------------- an editable donor
def ladder(h, s, lights): return [colour.hsl(h, s, l) for l in lights]


class Donor:
    """A real worn model you may change. Its labels, priorities and seams are what makes it fit, so they stay with it.

        d = Donor(26384, 'm'); d.families()                             # what paints it has
        d.ramp(lambda h, s, l: s < 2, ladder(40, 2, (8, 14, 20, 27)))   # that family, dark to light, onto our ladder
        d.paint(d.near(label=8, front=True, up=(140, 160)), RED)        # a region; faces are picked by masks
        d.band((0, 150, 0), (0, 1, 0), 2, GOLD, d.near(label=8))        # cut a clean line of paint into the plate, no cracks
        d.shave(d.verts(label=(21, 25)), (30, 145, 0), (9, 12, 12))     # donor signature gone, no hole
        d.add(skin, anchor=8, seat='front')                             # our plate, lying on the donor
        d.save('body-m.bin')"""

    def __init__(self, src, sex='m', slot=None):
        self.id, self.sex = (src if isinstance(src, int) else None), sex
        m = worn(src, sex) if isinstance(src, int) else src.copy()
        self.slot = slot if slot is not None else slot_of(src) if isinstance(src, int) else None
        if isinstance(self.slot, str): self.slot = SLOTS[self.slot]
        self.P, self.F, self.C, self.L = up(m.V), m.F, m.C.copy(), m.L.copy(); n = len(self.F)
        self.pri = np.array(m.d['priorities'] or [m.d['priority']] * n, int); self.alpha = np.array(m.d['alpha'] or [0] * n, int)
        self.flat = np.array(m.d['render_types'] or [0] * n, int); self.fl = np.array(m.d['face_skins'] or [0] * n, int); self.bias = np.array(m.d.get('face_flags') or [0] * n, int)
        self.tag = np.array(['donor'] * n, dtype=object); self.log = []
        if m.d['face_textures'] and any(t != -1 for t in m.d['face_textures']): print(f'note: {src} has textured faces; their textures are dropped')
        self.remember()

    def remember(self):
        """The surface that seat= and anchor='nearest' look at. Call again after reshaping the donor, before adding plates."""
        self.base = (self.P.copy(), self.F.copy(), self.L.copy(), self.pri.copy())

    # ---- looking
    @property
    def cen(self): return self.P[self.F].mean(1)

    @property
    def nrm(self):
        a, b, c = (self.P[self.F[:, k]] for k in range(3)); n = np.cross(c - a, b - a)      # game winding seen in up-space
        return n / np.maximum(1e-9, np.linalg.norm(n, axis=1))[:, None]

    def lab(self): return np.array([Counter(self.L[f].tolist()).most_common(1)[0][0] for f in self.F])

    def near(self, label=None, x=None, up=None, back=None, front=None, colour_is=None, pri=None, tag=None, facing=None, where=None):
        """Mask of faces. x tests |x|, up and back test the face centre, each (low, high). front=True/False: facing forward / back.
        facing: (direction, least cosine). colour_is(h, s, l). where(centres) -> mask."""
        c = self.cen; ok = np.ones(len(self.F), bool); one = lambda v: list(v) if isinstance(v, (tuple, list, set)) else [v]
        if label is not None: ok &= np.isin(self.lab(), one(label))
        for v, r in ((np.abs(c[:, 0]), x), (c[:, 1], up), (c[:, 2], back)):
            if r is not None: ok &= (v >= r[0]) & (v <= r[1])
        if front is not None: ok &= (self.nrm[:, 2] < 0) == front
        if facing is not None: v = np.array(facing[0], float); ok &= self.nrm @ (v / np.linalg.norm(v)) >= facing[1]
        if colour_is is not None: ok &= np.array([bool(colour_is(*(int(q) for q in colour.split(k)))) for k in self.C])
        if pri is not None: ok &= np.isin(self.pri, one(pri))
        if tag is not None: ok &= self.tag == tag
        if where is not None: ok &= np.asarray(where(c), bool)
        return ok

    def verts(self, label=None, where=None, faces=None):
        ok = np.ones(len(self.P), bool)
        if label is not None: ok &= np.isin(self.L, list(label) if isinstance(label, (tuple, list, set)) else [label])
        if faces is not None: q = np.zeros(len(self.P), bool); q[self.F[faces].ravel()] = True; ok &= q
        if where is not None: ok &= np.asarray(where(self.P), bool)
        return np.flatnonzero(ok)

    def families(self, show=True):
        """{(hue, sat): {lightness: faces}}"""
        out = defaultdict(Counter)
        for c in self.C: h, s, l = (int(v) for v in colour.split(c)); out[h, s][l] += 1
        if show:
            for k, v in sorted(out.items(), key=lambda t: -sum(t[1].values())): print(f'  hue {k[0]} sat {k[1]}: ' + ' '.join(f'{l}x{n}' for l, n in sorted(v.items())))
        return dict(out)

    # ---- paint
    def paint(self, mask, c):
        """c: a colour, or f(centre, normal, colour) -> colour or None."""
        i = np.flatnonzero(mask)
        if callable(c):
            q, n = self.cen, self.nrm
            for k in i: v = c(q[k], n[k], int(self.C[k])); self.C[k] = self.C[k] if v is None else v
        else: self.C[i] = c
        return self

    def ramp(self, family, to, mask=None, lo=None, hi=None):
        """Every colour whose (hue, sat, light) passes `family` goes to the ladder `to` (dark to light), keeping the donor's own order of
        tones: its darkest on to[0], its lightest on to[-1]. lo, hi fix the donor lightness that means the ends."""
        ok = self.near(colour_is=family) & (True if mask is None else mask)
        if not ok.any(): return self
        l = self.C[ok] & 127; a, b = l.min() if lo is None else lo, l.max() if hi is None else hi
        t = np.clip((l - a) / max(1, b - a), 0, 1) * (len(to) - 1); self.C[ok] = np.array(to)[np.rint(t).astype(int)]; return self

    # ---- shape
    def move(self, ids, x=0, up=0, back=0):
        """x is outward (away from the middle) on both sides."""
        s = np.where(self.P[ids, 0] < 0, -1, 1); self.P[ids] += np.column_stack([s * x, np.full(len(ids), up), np.full(len(ids), back)]); return self

    def scale(self, ids, c, f):
        c = np.array(c, float); self.P[ids] = c + (self.P[ids] - c) * np.array(f, float); return self

    def shave(self, ids, c, r, soft=0.):
        """Pull vertices outside an ellipsoid onto it (centre with x > 0: also done mirrored). Never deletes: no hole can appear."""
        n = 0
        for sd in ((1, -1) if c[0] else (1,)):
            q = np.array([sd * c[0], c[1], c[2]], float); i = ids[np.sign(self.P[ids, 0]) == sd] if c[0] else ids
            v = (self.P[i] - q) / r; d = np.linalg.norm(v, axis=1); o = d > 1; n += int(o.sum())
            self.P[i[o]] = q + v[o] / d[o, None] * r * (1 + soft * (d[o, None] - 1))
        self.log.append(f'shaved {n} of {len(ids)} vertices'); return self

    def _keep(self, k):
        for a in ('F', 'C', 'pri', 'alpha', 'flat', 'fl', 'bias', 'tag'): setattr(self, a, getattr(self, a)[k])

    def _weld(self):
        """Position ids: two vertices on one whole-unit place are one vertex to the client."""
        d = {}; return np.array([d.setdefault(tuple(v), len(d)) for v in np.rint(self.P).astype(int).tolist()])

    def open_edges(self):
        w = self._weld()[self.F]; e = Counter(frozenset((f[a], f[b])) for f in w.tolist() for a, b in ((0, 1), (1, 2), (2, 0)) if f[a] != f[b]); return {k for k, n in e.items() if n == 1}

    def delete(self, mask, close=None):
        """Drop faces. close: a colour closes every hole this makes (fan to the loop's middle); None only reports them."""
        was = self.open_edges(); gone = np.flatnonzero(mask); lost = self.F[gone]; self._keep(~np.asarray(mask, bool)); new = self.open_edges() - was
        if close is not None and new:
            w = self._weld(); at = {int(k): i for i, k in enumerate(w)}; nxt = defaultdict(list)
            for f in lost.tolist():
                for a, b in ((0, 1), (1, 2), (2, 0)):
                    if frozenset((w[f[a]], w[f[b]])) in new: nxt[int(w[f[a]])].append(int(w[f[b]]))
            while any(nxt.values()):
                s = next(k for k, v in nxt.items() if v); loop = [s]
                while nxt[loop[-1]]:
                    q = nxt[loop[-1]].pop()
                    if q == s: break
                    loop.append(q)
                if len(loop) < 3: continue
                ids = [at[k] for k in loop]; pr = int(self.pri[np.isin(self.F, ids).any(1)].max())
                if len(ids) == 3: self._faces([tuple(ids)], close, pr, 'closed'); continue
                c = self._vert(self.P[ids].mean(0), Counter(self.L[ids].tolist()).most_common(1)[0][0])
                self._faces([(ids[i], ids[(i + 1) % len(ids)], c) for i in range(len(ids))], close, pr, 'closed')
        self.log.append(f'deleted {len(gone)} faces' + ('' if close is not None else f', {len(new)} new open edges')); return len(new)

    def clear(self, mask=None):
        """Take the donor's faces away (all, or a mask) but keep its surface for seating, anchors and priorities: how a whole new helm starts."""
        if mask is None and self.slot == 0 and self.id and self.sex == 'm' and 8 in item(self.id)['wear_positions'][1:] and 11 not in item(self.id)['wear_positions'][1:]: print(f'NOTE {self.id} {item(self.id)["name"]} hides the head of whoever wears it, and the face it brought is cleared: draw one, or say "hides": [] at the piece in asset.json, or take a donor that hides nothing (6918, 4089)')
        self._keep(np.zeros(len(self.F), bool) if mask is None else ~np.asarray(mask, bool)); return self

    def _vert(self, p, l):
        self.P = np.vstack([self.P, p]); self.L = np.append(self.L, l); return len(self.P) - 1

    def _faces(self, F, C, pri, tag, alpha=0, flat=0):
        n = len(F); one = lambda v: np.full(n, v) if np.ndim(v) == 0 else np.asarray(v)
        self.F = np.vstack([self.F, np.array(F, int)]); self.C = np.append(self.C, one(C)); self.pri = np.append(self.pri, one(pri)); self.alpha = np.append(self.alpha, one(alpha))
        self.flat = np.append(self.flat, one(flat)); self.fl = np.append(self.fl, np.zeros(n, int)); self.bias = np.append(self.bias, np.zeros(n, int)); self.tag = np.append(self.tag, np.array([tag] * n, dtype=object))

    def slice(self, point, normal, mask=None):
        """Cut every face of the mask that the plane crosses, so paint can change along a straight line. Neighbours are cut with it: no
        crack. A cut nearer than 1 unit to a corner uses the corner (whole units). -> the mask, carried to the new faces. EVERY OTHER mask you hold is
        stale after a slice, band, mark or hem: the faces have new numbers. Take masks again."""
        nv = np.array(normal, float); nv /= np.linalg.norm(nv); d = (self.P - np.array(point, float)) @ nv; w = self._weld(); mask = np.ones(len(self.F), bool) if mask is None else np.asarray(mask, bool); cut = {}
        for f in self.F[mask]:
            for a, b in ((0, 1), (1, 2), (2, 0)):
                i, j = f[a], f[b]
                if d[i] * d[j] < 0 and min(abs(d[i]), abs(d[j])) > .75: cut.setdefault(frozenset((w[i], w[j])), None)
        F2, src = [], []
        for n, f in enumerate(self.F.tolist()):
            e = [frozenset((w[f[k]], w[f[(k + 1) % 3]])) for k in range(3)]; hit = [k for k in range(3) if e[k] in cut and len(e[k]) == 2]
            if not hit: F2.append(f); src.append(n); continue
            mid = {}
            for k in hit:
                if cut[e[k]] is None:
                    i, j = f[k], f[(k + 1) % 3]; t = d[i] / (d[i] - d[j]); cut[e[k]] = self._vert(np.rint(self.P[i] + t * (self.P[j] - self.P[i])), self.L[i] if t < .5 else self.L[j])
                mid[k] = cut[e[k]]
            if len(hit) == 1: k = hit[0]; a, b, c = f[k], f[(k + 1) % 3], f[(k + 2) % 3]; new = [[a, mid[k], c], [mid[k], b, c]]
            elif len(hit) == 2:
                k = next(k for k in range(3) if k not in hit); a, b, c = f[k], f[(k + 1) % 3], f[(k + 2) % 3]; p, q = mid[(k + 1) % 3], mid[(k + 2) % 3]; new = [[a, b, p], [a, p, q], [q, p, c]]
            else: new = [[f[0], mid[0], mid[2]], [mid[0], f[1], mid[1]], [mid[2], mid[1], f[2]], [mid[0], mid[1], mid[2]]]
            F2 += new; src += [n] * len(new)
        self.F = np.array(F2, int)
        for a in ('C', 'pri', 'alpha', 'flat', 'fl', 'bias', 'tag'): setattr(self, a, getattr(self, a)[src])
        return mask[src]

    def band(self, point, normal, width, c, mask=None):
        """A painted strip `width` wide on the +normal side of the plane, over the faces of the mask. Returns the strip's mask."""
        nv = np.array(normal, float); nv /= np.linalg.norm(nv); p = np.array(point, float); m = self.slice(p, nv, mask); m = self.slice(p + nv * width, nv, m); t = (self.cen - p) @ nv; m = m & (t > 0) & (t < width); self.paint(m, c); return m

    def mark(self, outline, c, mask, facing='front'):
        """Paint a flat shape [(x, up)] INTO the donor's own cloth or plate: it is cut in, so it moves, bends and sorts as the cloth does. (A decal laid one unit proud of
        cloth sorts behind it and breaks up in motion.) mask: what it may be cut into. facing: 'front' or 'back', the side it goes on."""
        O = np.array(outline, float); side = -1 if facing == 'front' else 1; n0, had, thin = len(self.P), len(self.F), self._thin(); m = np.asarray(mask, bool) & (self.nrm()[:, 2] * side > 0 if callable(self.nrm) else self.nrm[:, 2] * side > 0)
        lo, hi = O.min(0) - 8, O.max(0) + 8; near = lambda m: m & (self.cen[:, 0] > lo[0]) & (self.cen[:, 0] < hi[0]) & (self.cen[:, 1] > lo[1]) & (self.cen[:, 1] < hi[1])
        keep = self.tag.copy(); self.tag = np.where(m, 'marked', self.tag).astype(object); old = {}
        for a, b in zip(O, np.roll(O, -1, 0)): e = b - a; self.slice((a[0], a[1], 0), (-e[1], e[0], 0), near(self.tag == 'marked'))
        q = self.cen; inside = np.zeros(len(self.F), bool); j = len(O) - 1
        for i in range(len(O)): (xi, ui), (xj, uj) = O[i], O[j]; inside ^= ((ui > q[:, 1]) != (uj > q[:, 1])) & (q[:, 0] < (xj - xi) * (q[:, 1] - ui) / (uj - ui + 1e-9) + xi); j = i
        self.paint((self.tag == 'marked') & inside, c); self.tag = np.where(self.tag == 'marked', 'donor', self.tag).astype(object); self.tidy(n0)
        if len(self.F) - had > 80: self.log.append(f'mark: an outline of {len(O)} corners cut {len(self.F) - had} faces more into the cloth, {self._thin() - thin} of them slivers: it will look splintered. Four to six corners, or make the edge a row of the cloth (`skirt`)')
        return int(inside.sum())

    def _thin(self): T = self.P[self.F]; return int((np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) < 4).sum())

    def hem(self, mask, width, c, below=70):
        """A strip along the real hem of a lined cloth: the edges its outside shares with its lining, cut in and painted. mask: the cloth, both sides."""
        mask = np.asarray(mask, bool); w = self._weld(); at = {int(k): i for i, k in enumerate(w)}; E = defaultdict(set); n0 = len(self.P)
        for f, p in zip(w[self.F[mask]].tolist(), self.pri[mask].tolist()):
            for a, b in ((0, 1), (1, 2), (2, 0)):
                if f[a] != f[b]: E[frozenset((f[a], f[b]))].add(min(int(p), 1))
        seg = [tuple(self.P[at[int(v)]].copy()[:2] for v in e) + (max(self.P[at[int(v)]][1] for v in e),) for e, p in E.items() if p == {0, 1}]; seg = [(a, b) for a, b, u in seg if u < below]
        self.tag = np.where(mask, 'marked', self.tag).astype(object)
        for p, q in seg:
            e = q - p; L = np.linalg.norm(e)
            if L < 4: continue
            n = np.array([-e[1], e[0]]) / L; n = n if n[1] > 0 else -n; o = p + n * width; self.slice((o[0], o[1], 0), (n[0], n[1], 0), (self.tag == 'marked') & (np.linalg.norm(self.cen[:, :2] - (p + q) / 2, axis=1) < L / 2 + 5))
        q_ = self.cen[:, :2]; best = np.full(len(self.F), 1e9)
        for p, q in seg: e = q - p; t = np.clip((q_ - p) @ e / max(1e-9, e @ e), 0, 1); best = np.minimum(best, np.linalg.norm(q_ - p - t[:, None] * e, axis=1))
        self.paint((self.tag == 'marked') & (best < width), c); self.tag = np.where(self.tag == 'marked', 'donor', self.tag).astype(object); self.tidy(n0); return len(seg)

    def tidy(self, first):
        """Take back cuts that paint does not need: a point made by slicing (index >= first) is folded into a neighbour when no colour border moves, no face
        turns over and the surface stays where it was. `mark` and `hem` call it; after your own `band`s: n = len(d.P) before, d.tidy(n) after."""
        kind = lambda n: (int(self.C[n]), int(self.pri[n]))
        for _ in range(12):
            at = defaultdict(set)
            for n, f in enumerate(self.F.tolist()):
                for v in f: at[v].add(n)
            place = defaultdict(int)
            for v in at: place[tuple(np.rint(self.P[v]).astype(int).tolist())] += 1
            done, drop, touched = 0, set(), set()
            for v in [q for q in at if q >= first]:
                faces = at[v]
                if place[tuple(np.rint(self.P[v]).astype(int).tolist())] > 1 or faces & touched: continue
                near = {u for n in faces for u in self.F[n].tolist() if u != v}
                rim = [w for w in near if len({kind(n) for n in faces if w in self.F[n]}) > 1]
                for u in sorted(near, key=lambda u: np.sum((self.P[u] - self.P[v]) ** 2)):
                    gone = [n for n in faces if u in self.F[n]]; keep = [n for n in faces if u not in self.F[n]]
                    if len(gone) != 2 or not keep or self.L[u] != self.L[v]: continue
                    if len({kind(n) for n in faces}) > 1:          # on a colour border: only along a straight stretch of it
                        if len({kind(n) for n in faces}) != 2 or len(rim) != 2 or u not in rim: continue
                        a, b = (self.P[w] - self.P[v] for w in rim)
                        if a @ b > -.98 * np.linalg.norm(a) * np.linalg.norm(b): continue
                    ok = True
                    for n in keep:
                        a = np.rint(self.P[self.F[n]]); b = a.copy(); b[self.F[n].tolist().index(v)] = np.rint(self.P[u])
                        p = np.cross(a[1] - a[0], a[2] - a[0]); q = np.cross(b[1] - b[0], b[2] - b[0]); lp, lq = np.linalg.norm(p), np.linalg.norm(q)
                        if lq < 1 or (lp > 0 and p @ q < .97 * lp * lq) or abs((np.rint(self.P[v]) - b[0]) @ q) / lq > .75: ok = False; break
                    if not ok: continue
                    for n in keep: self.F[n, self.F[n].tolist().index(v)] = u
                    drop |= set(gone); touched |= faces | at[u]; done += 1
                    break
            if not done: break
            k = np.ones(len(self.F), bool); k[list(drop)] = False; self._keep(k)

    # ---- our own parts
    def surface(self, P, direction, only=None):
        """How far along `direction` (pointing out of the body) the donor's surface stands on the line through each point. nan = no surface."""
        d = np.array(direction, float); d /= np.linalg.norm(d); V, F, L, _ = self.base; T = V[F if only is None else F[only]]; e1, e2 = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]; h = np.cross(d, e2); det = (e1 * h).sum(1); ok = np.abs(det) > 1e-6
        T, e1, e2, h, det = T[ok], e1[ok], e2[ok], h[ok], det[ok]; out = np.full(len(P), np.nan)
        for n, p in enumerate(np.asarray(P, float)):
            o = p - d * (p @ d); s = o - T[:, 0]; u = (s * h).sum(1) / det; q = np.cross(s, e1); v = (q @ d) / det; t = (e2 * q).sum(1) / det; k = (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6)
            if k.any(): out[n] = t[k].max()
        return out

    def add(self, skin, anchor='nearest', priority=None, seat=None, lift=1., mirror=False, tag='ours', only=None, warp=None, lining=None, like=None):
        """Put a Skin (or Model) on the donor.
        anchor   a label number for the whole part, 'nearest' (each closed piece rigid on the label of the donor under it) or 'own' (the Skin's labels).
        priority the donor's priority under each piece when None; 'own' = the Skin's. A strip that must show OVER a shell needs more than the shell.
        like     cloth that bends: every point takes the label of the nearest point of a REAL piece on its own side of the body. 'skirt', 'capelet' or 'hood' (the lenders that did best, CLOTH), an item, or a Donor
                 cut down to the part that is cloth. Goes before anchor.
        lining   (colour, priority): an open sheet (cape, wing-case, tail) also gets its inside, as real capes have: outside 3 to 5, lining 0. Not for a skirt: real ones are shut below (`skirt`).
        Which way round its faces were given does not matter: a closed piece is turned outward, an open one away from the body under it (it says so when it had to).
        seat     'front' | 'back' | 'right' | 'left' | 'top' | (direction): the coordinate along that direction is read as HEIGHT ABOVE THE DONOR,
                 so author the part flat (0 = lying on it) and it is laid on the surface vertex by vertex, `lift` proud of it.
        mirror   also the other side, with the other side's label.
        On a female donor the part is carried there first by what real items do (warp=False: it is female already)."""
        m = skin.finish(quiet=True) if hasattr(skin, 'finish') else skin; P0, F, C, L0 = up(m.V), m.F, np.array(m.C), m.L; n = len(F); own = skin.pri if hasattr(skin, 'pri') else m.d['priorities'] or [0] * n
        rt, al = m.d['render_types'] or [0] * n, m.d['alpha'] or [0] * n; dirs = dict(front=(0, 0, -1), back=(0, 0, 1), right=(-1, 0, 0), left=(1, 0, 0), top=(0, 1, 0))
        for side in ((1, -1) if mirror else (1,)):
            P = P0 * MIRROR if side < 0 else P0.copy(); f2 = F[:, ::-1] if side < 0 else F
            V, DF, DL, DP = self.base; shell = _shells(len(P), F); near = lambda p: np.linalg.norm(V[DF].mean(1) - p, axis=1)
            lab = L0.copy() if anchor == 'own' else np.zeros(len(P), int) if anchor == 'nearest' else np.full(len(P), anchor)
            if side < 0 and anchor != 'nearest': lab = np.array([SWAP.get(int(l), int(l)) for l in lab])
            if self.sex == 'f' and warp is not False: P = to_female(P, self.slot, lab if anchor != 'nearest' and like is None else None)
            if seat is not None:
                d = np.array(dirs[seat] if isinstance(seat, str) else seat, float); d /= np.linalg.norm(d)
                if side < 0: d = d * MIRROR
                h = (P0 * MIRROR if side < 0 else P0) @ d; s = self.surface(P, d, only); bad = np.isnan(s)
                if bad.all(): raise SystemExit(f'add {tag}: no donor surface under it in direction {d}')
                if bad.any():                                       # beyond the donor's edge: carry on level from the nearest point that has a surface
                    from scipy.spatial import cKDTree
                    s[bad] = s[~bad][cKDTree(P[~bad]).query(P[bad])[1]]; self.log.append(f'{tag}: {int(bad.sum())} of {len(P)} points hang past the donor edge')
                P = P - np.outer(P @ d, d) + np.outer(s + h + lift, d)
            if like is not None: lab = borrowed(P, like, self.sex)
            f2, back = outward(P, f2, shell, self.slot, self.sex, getattr(skin, '_up', ())); back and self.log.append(f'{tag}: {back} faces of an open piece looked at the body and were turned round')
            pri = np.zeros(n, int)
            for k in np.unique(shell):
                v = shell == k; fs = v[F[:, 0]]; q = np.argsort(near(P[v].mean(0)))[:6]
                if anchor == 'nearest' and like is None: lab[v] = Counter(DL[DF[q]].ravel().tolist()).most_common(1)[0][0]
                pri[fs] = priority if isinstance(priority, (int, np.integer)) else DP[q].max()
            if priority == 'own': pri = np.array(own, int)
            off = len(self.P); self.P = np.vstack([self.P, P]); self.L = np.append(self.L, lab); self._faces(f2 + off, C, pri, tag, al, rt)
            if lining: self._faces(f2[:, ::-1] + off, lining[0], lining[1], tag + ' lining', al, rt)
        return self

    # ---- out
    def faults(self):
        V = np.rint(self.P); F = self.F; a = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1); out = []
        if (a[self.tag != 'donor'] < 1).any(): out.append(f'{int((a[self.tag != "donor"] < 1).sum())} added faces have no area after rounding to whole units')
        return out

    def model(self):
        V = np.rint(self.P); w = self._weld()[self.F]; keep = (w[:, 0] != w[:, 1]) & (w[:, 1] != w[:, 2]) & (w[:, 0] != w[:, 2]); F = self.F[keep]       # a face flattened to a line stays: it holds the skin together
        use = np.unique(F); new = np.zeros(len(V), int); new[use] = np.arange(len(use)); pick = lambda a: a[keep].tolist()
        return Model.new(up(V[use]), new[F], pick(self.C), self.L[use], flat=pick(self.flat) if self.flat.any() else None, alpha=pick(self.alpha) if self.alpha.any() else None, face_labels=pick(self.fl) if self.fl.any() else None, depth=pick(self.bias) if self.bias.any() else None,
                         priority=int(self.pri[0]), priorities=pick(self.pri) if len(set(self.pri.tolist())) > 1 else None)

    def save(self, path, quiet=False):
        m = self.model(); m.save(path); n = Counter(self.tag.tolist())
        if not quiet: print(f'{path}: {len(m.d["faces"])} faces ({n["donor"]} donor), {len(set(m.d["colors"]))} colours', '; '.join(self.log)); [print('   FAULT', f) for f in self.faults()]
        return m

    def save_inventory(self, path, without=(), one=None, skin=False):
        """The inventory (and ground) model: this worn mesh laid the way the donor's own inventory model lies. without: tags of parts to leave
        out (a cape or tail hangs behind the piece as a dark lump in the icon). one: all faces at one priority, as in half the real ones; None: only when
        something of ours stands at 10 or 11 as the sleeves do, for the client sorts those by their distance among themselves, and a collar sinks into the chest. The wearer's face, arms and
        beard that a donor brings (4550, 6798: 129 of 135 real pieces leave them out of the bag) are left out; skin=True keeps them."""
        keep = ~np.isin([t.replace(' lining', '') for t in self.tag], list(without)); flesh = (self.tag == 'donor') & np.isin(self.C, (4550, 6798)) & (not skin)
        if flesh.any(): face = {tuple(p) for p in np.rint(self.P[np.unique(self.F[flesh])]).tolist()}; flesh |= (self.tag == 'donor') & (self.C == 0) & np.array([sum(tuple(p) in face for p in q) > 1 for q in np.rint(self.P[self.F]).tolist()])          # the eyes with it
        keep &= ~flesh; d = Donor(self.model(), self.sex, self.slot) if keep.all() else self._copy(keep)
        if one or one is None and ((self.tag != 'donor') & (self.pri > 9)).any(): d.pri = np.zeros_like(d.pri)
        lay(d.model(), self.id).save(path)

    def _copy(self, keep):
        import copy
        d = copy.copy(self); d._keep(np.asarray(keep, bool)); return d


CLOTH = dict(skirt=(26245, None, 0), capelet=(26243, (8, 21, 25, 59, 60), 138), hood=(4708, None, 0))          # who lends its labels: Virtus's robe and mantle (without the sleeves), Ahrim's hood


def borrowed(P, like, sex='m'):
    """The label for every point: that of the nearest point of a real piece on the same side of the body. Tried on thirteen robes: moved by a Virtus skirt's labels instead of their own they stand 1 to 4 units off on the average."""
    if like in CLOTH: i, labels, low = CLOTH[like]; d = Donor(i, sex); like = d if labels is None else d._copy(np.isin(d.L[d.F], labels).all(1) & (d.cen[:, 1] > low))
    d = like if isinstance(like, Donor) else Donor(like, sex); v = np.unique(d.F); Q, L = d.P[v], d.L[v]; P = np.asarray(P, float); D = (((P[:, None] - Q[None]) * (1, 1.3, 1)) ** 2).sum(2); D[P[:, None, 0] * Q[None, :, 0] < -.5] += 1e6; return L[D.argmin(1)]


@lru_cache(maxsize=None)
def _flesh(slot, sex):
    """Face centres of the bare body under a slot."""
    M = [game().model(KIT[sex][s]) for s in {0: (8, 11, 4), 1: (4, 6, 7), 2: (4,), 4: (4, 6), 7: (7,), 9: (9,), 10: (10,)}[slot]]; return np.vstack([up(m.V)[m.F].mean(1) for m in M])


def outward(P, F, shell, slot, sex, sheets=()):
    """Faces are seen from one side only. `finish` turns an open piece by its own bulge, which is wrong for one that curls the other way (a cape that flares, a collar): here the body under it decides.
    A piece with hardly a face that looks away from it is turned. sheets: faces made to be seen from both sides. -> (faces, how many were turned)"""
    if slot not in (0, 1, 2, 4, 7, 9, 10): return F, 0
    F = np.array(F); E = Counter(frozenset(e) for f in F.tolist() for e in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0]))); B = _flesh(slot, sex); done = 0; twin = Counter(frozenset(map(tuple, P[f].tolist())) for f in F)
    for k in np.unique(shell):
        q = np.flatnonzero(shell[F[:, 0]] == k)
        if len(q) < 2 or any(int(i) in sheets or twin[frozenset(map(tuple, P[F[i]].tolist()))] > 1 for i in q) or all(E[frozenset((f[a], f[a - 1]))] > 1 for f in F[q].tolist() for a in range(3)): continue
        T = P[F[q]]; n = np.cross(T[:, 2] - T[:, 0], T[:, 1] - T[:, 0]); a = np.linalg.norm(n, axis=1); c = T.mean(1); near = B[np.linalg.norm(c[:, None] - B[None], axis=2).argmin(1)]
        if a[((c - near) * n).sum(1) > 0].sum() < .2 * a.sum(): F[q] = F[q][:, ::-1]; done += len(q)
    return F, done


def _shells(n, F):
    par = list(range(n))
    def find(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for a, b, c in np.asarray(F).tolist(): par[find(a)] = find(b); par[find(b)] = find(c)
    return np.array([find(i) for i in range(n)])


# ---------------------------------------------------------------- shapes weapons and trim are made of
def _clip(P):
    """Triangles (index triples) of a simple polygon, any shape, by cutting off ears."""
    P = np.asarray(P, float); n = list(range(len(P))); area = sum(P[i - 1][0] * P[i][1] - P[i][0] * P[i - 1][1] for i in n); n = n if area > 0 else n[::-1]; out = []
    x = lambda a, b, c: (P[b][0] - P[a][0]) * (P[c][1] - P[a][1]) - (P[b][1] - P[a][1]) * (P[c][0] - P[a][0])
    while len(n) > 3:
        best = None
        for k in range(len(n)):
            a, b, c = n[k - 1], n[k], n[(k + 1) % len(n)]
            if x(a, b, c) <= 1e-9 or any(q not in (a, b, c) and x(a, b, q) >= 0 and x(b, c, q) >= 0 and x(c, a, q) >= 0 for q in n): continue
            e = [np.linalg.norm(P[i] - P[j]) for i, j in ((a, b), (b, c), (c, a))]; v = x(a, b, c) / max(e) ** 2
            if best is None or v > best[0]: best = (v, k, (a, b, c))
        if best is None: raise SystemExit('plate: the outline crosses itself')
        out.append(best[2]); n.pop(best[1])
    return out + [tuple(n)]


def plate(s, outline, half, face, rim, inset=3, edge=0., at=0., soft=None):
    """A flat piece of any outline on both sides of the plane x = at: blade, key bit, axe head, badge.
    outline: [(up, back), ...] in order. half: half thickness inside. edge: half thickness at the rim (0 = a cutting edge). inset: width of the bevel,
    the strip that catches the light, or one number per corner. face, rim: a colour or f(centre up, centre back) / f(k) for the k-th edge."""
    O = np.array(outline, float); n = len(O); area = sum(O[i - 1][0] * O[i][1] - O[i][0] * O[i - 1][1] for i in range(n)); sg = 1 if area > 0 else -1; w = np.broadcast_to(np.array(inset, float), n); I = []
    for i in range(n):
        a, b = O[i] - O[i - 1], O[(i + 1) % n] - O[i]; a, b = a / np.linalg.norm(a), b / np.linalg.norm(b); u, v = np.array([-a[1], a[0]]) * sg, np.array([-b[1], b[0]]) * sg; m = u + v; I.append(O[i] + m / max(.5, m @ u) * w[i])
    T = _clip(I); col = lambda c, k: c(k) if callable(c) else c
    for sd in (1, -1):
        o = [s.v(at + sd * edge, u, b) for u, b in O]; q = [s.v(at + sd * half, u, b, new=True) for u, b in I]
        for k in range(n): s.quad(o[k], o[(k + 1) % n], q[(k + 1) % n], q[k], col(rim, k))
        for t in T: c = np.mean([I[i] for i in t], axis=0); s.tri(*(q[i] for i in t), face(*c) if callable(face) else face)
        if edge and sd > 0: lo = [s.v(at - edge, u, b) for u, b in O]; [s.quad(o[k], o[(k + 1) % n], lo[(k + 1) % n], lo[k], col(rim, k)) for k in range(n)]


def decal(s, outline, at, c):
    """A flat painted shape lying on both faces of a plate, at x = +at and -at: a rune, a keyhole, an eye. One unit proud of what it lies on, a higher
    priority (11 on a weapon). No sides, so nothing of it shows edge on. c: a colour or f(up, back)."""
    O = np.array(outline, float); T = _clip(O); n = len(s.F)
    for sd in (1, -1):
        v = [s.v(sd * at, u, b, new=True) for u, b in O]
        for t in T:
            a, b, d = (np.array(s.P[v[i]], float) for i in t); i = t if np.cross(b - a, d - a)[0] * sd > 0 else (t[0], t[2], t[1]); m = O[list(t)].mean(0); s.tri(*(v[k] for k in i), c(*m) if callable(c) else c)
    s._up = getattr(s, '_up', set()) | set(range(n, len(s.F)))                  # these keep the way they face


ANKLES = [[(6, 19, 6), (12, 19, 6), (12, 18, -4), (6, 18, -4)], [(-12, 19, 6), (-6, 19, 6), (-6, 18, -4), (-12, 18, -4)]]          # where every robe ends inside and the boots begin; hers by `add`


def skirt(rows, col, points=16, dark=0, angles=None, part='skirt'):
    """A robe below the belt, built as the real ones are: one skin round both legs, shut below by a dark lid with two holes for the ankles, so that it needs no lining (a lining pokes through in TSPS). -> Skin
        s = skirt([(114, 13, 8, 8), (108, 15, 11, 11), (97, 17, 12, 13), (60, 22, 14, 17), (47, 25, 15, 20), (15, 30, 17, 26)], lambda row, i: BLUE[2])
        d = Donor(26245, sex).clear(); d.add(s, 'own', priority='own', like='skirt')
    rows    from the belt down: (up, half width, front, back), male numbers. Each is one number or one for every point: an uneven hem, a fold, the edge of a painted border is a row whose `up` or width changes from point to point.
            Six are enough, and two must stand at the thigh (60) and the knee (47), where it bends; the first at 114 goes under the top; the hem of real ones lies at 12 to 18, at -6 when it hides the feet
    col     a colour, or f(row, point) -> colour for the faces under that row, to the right of that point. Point 0 is just beside the front's middle, they run to the wearer's left (+x)
    points  round it, an even number; real ones have 8 to 14. None may stand on the middle line: it would have to go with one leg
    angles  instead: degrees from the front, one a point
    dark    the lid's colour"""
    from .sculpt import Skin
    from scipy.spatial import Delaunay
    t = np.radians(angles) if angles is not None else (np.arange(points) + .5) * math.tau / points; n = len(t); s = Skin()
    if (np.abs(np.sin(t)) < .02).any(): raise SystemExit('skirt: a point stands on the middle line, front or back, and would go with one leg: an even number of points, or other angles')
    full = lambda v: np.broadcast_to(np.array(v, float), (n,))
    def ring(up, w, front, back, less=0.):
        c, q = np.cos(t), np.sin(t); return [s.v(a, b, d) for a, b, d in zip((full(w) - less) * np.sign(q) * np.abs(q) ** .85, full(up), np.where(c > 0, -(full(front) - less), full(back) - less) * np.abs(c) ** .85)]
    rows = [tuple(r) for r in rows]; s.part(part, 41, priority=1); R = [ring(*r) for r in rows]; pick = col if callable(col) else lambda r, i: col; s.cap(R[0], pick(0, 0))
    for k, (a, b) in enumerate(zip(R, R[1:])):
        for i in range(n): j = (i + 1) % n; s.quad(a[i], a[j], b[j], b[i], pick(k, i), i % 2)
    s.part('lid', 41); low = R[-1]; hem = full(rows[-1][0])
    if hem.min() < 11:          # a hem over the feet: up again on the inside first
        U = [full([r[0] if np.ndim(r[0]) == 0 else np.mean(r[0]) for r in rows][::-1][k]) .mean() for k in range(len(rows))]; at = lambda c: np.array([np.interp(18, U, [float(full(r[c])[i]) for r in rows[::-1]]) for i in range(n)])
        inner = ring(18, at(1), at(2), at(3), 1.5); [s.quad(low[i], low[(i + 1) % n], inner[(i + 1) % n], inner[i], dark, i % 2) for i in range(n)]; low = inner
    A = [[s.v(*p) for p in q] for q in ANKLES]; V = list(dict.fromkeys(low + A[0] + A[1])); X = np.array([[s.P[v][0], s.P[v][2]] for v in V], float); hole = lambda c: 6 < abs(c[0]) < 12 and -4 < c[1] < 6; rim = X[[V.index(v) for v in low]]
    inside = lambda c: sum((a[1] > c[1]) != (b[1] > c[1]) and c[0] < (b[0] - a[0]) * (c[1] - a[1]) / (b[1] - a[1]) + a[0] for a, b in zip(rim, np.roll(rim, 1, 0))) % 2
    for f in Delaunay(X).simplices:
        if inside(X[f].mean(0)) and not hole(X[f].mean(0)) and abs(np.linalg.det(X[f][1:] - X[f][0])) > .5: s.tri(*(V[i] for i in f), dark)
    E = Counter(frozenset((f[k], f[k - 1])) for f in s.F for k in range(3)); torn = sum(E[frozenset((a, b))] != 2 for a, b in zip(low, low[1:] + low[:1]))
    if torn: raise SystemExit(f'skirt: the lid does not meet the hem at {torn} of its {n} edges: its folds are deeper there than its points lie apart. Shallower folds in the last row, or more points')
    return s


def horn(s, pts, r, col, n=5, flat=1.):
    """A tapering curved horn, claw or grip: pts from root to tip, r the radius at each point but the last (which is the tip), col one colour per
    stretch, or a list of n colours round it (one lighter strip makes it gleam)."""
    rings = [s.ring(p, q, q * flat, n, axis=np.array(pts[i + 1], float) - pts[max(i - 1, 0)]) for i, (p, q) in enumerate(zip(pts[:-1], r))]
    s.cap(rings[0], col[0][0] if isinstance(col[0], (list, tuple)) else col[0])
    for a, b, c in zip(rings, rings[1:], col): s.between(a, b, c, both=False)
    s.fan(rings[-1], pts[-1], col[-1])


# ---------------------------------------------------------------- poses copied from real items
def _axes(V):
    """Centre and principal axes: long (toward the heavy end), broad (toward its longer reach), thin."""
    c = V.mean(0); X = V - c; w, U = np.linalg.eigh(np.cov(X.T)); U = U[:, ::-1].copy(); Q = X @ U; r = np.linalg.norm(Q[:, 1:], axis=1); hi = Q[:, 0] > 0
    if hi.any() and (~hi).any() and r[hi].mean() < r[~hi].mean(): U[:, 0] *= -1
    if (Q[:, 1] ** 3).mean() < 0: U[:, 1] *= -1
    U[:, 2] = np.cross(U[:, 0], U[:, 1]); return c, U


def grip_of(ref, sex='m'):
    """Where the hand sits on a real weapon's long axis: (point, share of the length from the butt)."""
    V = up(worn(ref, sex).V); c, U = _axes(V); h = HAND if sex == 'm' else HAND + [4, -5, 1]; t = (V - c) @ U[:, 0]; g = float((h - c) @ U[:, 0]); return c + U[:, 0] * g, (g - t.min()) / np.ptp(t)


def bind_like(model, ref, grip, sex='m', turn_end=False, turn_over=False, axes=None):
    """Our weapon, authored any way round, put in the hand exactly as the real weapon `ref` is held. grip: the point of OURS (author space)
    that goes where the hand is. axes: our (long axis toward the head, broad axis toward the edge) when you know them, which is safer than
    letting the shape decide. LOOK at the result beside ref: turn_end swaps head and butt, turn_over swaps edge and back.
    -> a new Model."""
    m = model.copy(); V = up(m.V); r = worn(ref, sex); cr, B = _axes(up(r.V)); have = Counter(r.L.tolist())
    if not set(m.L.tolist()) <= set(have): m.d['vertex_skins'] = [have.most_common(1)[0][0]] * len(V)             # a weapon is one rigid thing on the hand's label
    pr = np.array(m.d['priorities'] or [m.d['priority']] * len(m.d['faces'])); rp = Counter(r.d['priorities'] or [r.d['priority']]).most_common(1)[0][0]
    if (pr < rp).any(): m.d['priorities'] = [int(x) if x > rp else rp for x in pr]                                  # below 10 the body is painted over the weapon
    if axes is None: c, A = _axes(V)
    else: a = np.array(axes[0], float); a /= np.linalg.norm(a); b = np.array(axes[1], float); b -= a * (a @ b); b /= np.linalg.norm(b); A = np.column_stack([a, b, np.cross(a, b)])
    if turn_end: A = A * [-1, 1, -1]
    if turn_over: A = A * [1, -1, -1]
    R = B @ A.T; m.d['vertices'] = [[int(k) for k in v] for v in np.rint(up((V - np.array(grip, float)) @ R.T + grip_of(ref, sex)[0]))]; return m


class Held:
    """A real weapon laid up its own shaft, to begin on its mesh, or to put a new one where it is held: the hand at (0, 0, 0), the head up, the broad side seen from x (across it: back).
        w = Held(23528); m = w.model            its mesh in that pose (a copy: bend, cut, paint; m.V is game space, use up(m.V))
        w.put(m, 'f').save(..)                  back into the hand, exactly where the real one was, man or woman
    turn: half a turn about the shaft."""
    def __init__(self, ref, turn=False):
        from . import stroke
        self.ref = ref; m = worn(ref); V = up(m.V); Q, F, C, A, hand, L = stroke.lie(m); P = np.column_stack([Q[:, 2], Q[:, 0] - hand * L, -Q[:, 1]]); v0, p0 = V.mean(0), P.mean(0); M = np.linalg.lstsq(V - v0, P - p0, rcond=None)[0]          # rows: p = (v - v0) @ M + p0
        if np.linalg.det(M) < 0: P[:, 0] *= -1; p0 = P.mean(0); M = np.linalg.lstsq(V - v0, P - p0, rcond=None)[0]
        if turn: P[:, [0, 2]] *= -1; p0 = P.mean(0); M = np.linalg.lstsq(V - v0, P - p0, rcond=None)[0]
        self.M, self.v0, self.p0, self.length, self.hand = M, v0, p0, L, hand; self.model = m.copy(); self.P = P; self.model.d['vertices'] = up(np.rint(P)).astype(int).tolist(); W = up(worn(ref, 'f').V)
        if len(W) == len(V): a, b = V - v0, W - W.mean(0); U, _, T = np.linalg.svd(a.T @ b); self.R, self.t = U @ np.diag([1, 1, np.sign(np.linalg.det(U @ T))]) @ T, W.mean(0)
        else: self.R, self.t = np.eye(3), v0 + [4, -5, 1]

    def put(self, model, sex='m'):
        m = model.copy(); V = (up(m.V) - self.p0) @ self.M.T; V = V + self.v0 if sex == 'm' else V @ self.R + self.t; r = worn(self.ref); m.d['vertices'] = up(np.rint(V)).astype(int).tolist(); m.d['vertex_skins'] = [Counter(r.L.tolist()).most_common(1)[0][0]] * len(V)
        p = Counter(r.d['priorities'] or [r.d['priority']]).most_common(1)[0][0]; m.d['priorities'] = [max(p, int(x)) for x in (m.d['priorities'] or [0] * len(m.F))]; return m


@lru_cache(maxsize=None)
def _lay(ref):
    """The turn, scale and shift that carry a real item's worn model onto its inventory model, and how well they do it (units)."""
    from scipy.spatial import cKDTree
    W, I = up(worn(ref).V), up(inventory(ref).V); cw, ci = W.mean(0), I.mean(0); Uw, Ui = (np.linalg.eigh(np.cov((V - V.mean(0)).T))[1] for V in (W, I)); tree = cKDTree(I); best = None
    k = float(np.linalg.norm(I - ci, axis=1).mean() / np.linalg.norm(W - cw, axis=1).mean()); sg = list(product((1, -1), repeat=3))
    rots = [np.eye(3)[list(p)] * np.array(s)[:, None] for p in permutations(range(3)) for s in sg] + [(Ui[:, list(p)] * np.array(s)) @ Uw.T for p in permutations(range(3)) for s in sg]
    for R in rots:
        if np.linalg.det(R) < 0: continue
        for s in (1., k):
            t = ci - cw @ R.T * s
            for _ in range(4): q = W @ R.T * s + t; d, j = tree.query(q); t = t + np.median(I[j] - q, axis=0)
            e = float(tree.query(W @ R.T * s + t)[0].mean())
            if best is None or e < best[0] - 1e-3: best = (e, R, s, t)
    return best


def lay_flat(model, long=(0, 1, 0), edge=None):
    """A weapon's inventory and ground model: lying flat, long axis along x, seen from above by the icon camera at xan 512. edge: the direction in which it is BROAD, (0, 0, -1) or (1, 0, 0); None: whichever is."""
    if edge is None: q = up(model.V)[np.unique(model.F)]; w = [np.ptp(q @ np.array(e, float)) if abs(np.dot(e, long)) < .5 else 0 for e in ((0, 0, -1), (1, 0, 0), (0, 1, 0))]; edge = ((0, 0, -1), (1, 0, 0), (0, 1, 0))[int(np.argmax([1.05 * w[0], *w[1:]]))]
    m = model.copy(); a, b = np.array(long, float), np.array(edge, float); V = up(m.V) @ np.column_stack([a, np.cross(b, a), b]); V = V - (V.max(0) + V.min(0)) / 2; V[:, 1] -= V[:, 1].min(); m.d['vertices'] = [[int(k) for k in v] for v in np.rint(up(V))]; m.d['vertex_skins'] = m.d['face_skins'] = m.d['priorities'] = None; return m


def lay(model, ref):
    """Our worn mesh laid like the real item's inventory model. Labels are dropped (ground models carry none)."""
    e, R, s, t = _lay(ref); m = model.copy(); m.d['vertices'] = [[int(k) for k in v] for v in np.rint(up(up(m.V) @ R.T * s + t))]; m.d['vertex_skins'] = None; m.d['face_skins'] = None; return m


# ---------------------------------------------------------------- the asset
class Gear:
    def __init__(self, folder):
        self.dir = Path(folder).resolve(); self.d = json.loads((self.dir / 'asset.json').read_text(encoding='utf8')); self.name = self.d.get('name', self.dir.name)
        if self.d.get('kind') != 'gear': raise SystemExit(f'{folder}: kind is {self.d.get("kind")}, not gear')
        self.pieces = self.d.get('pieces') or {self.d['slot']: {k: self.d[k] for k in self.d if k not in ('name', 'kind', 'slot', 'wear', 'peers', 'anims', 'build')}}
        self.wear = {SLOTS[k]: v for k, v in self.d.get('wear', {}).items() if v}; p = self.d.get('peers', {})
        self.peers = {k: [v] if isinstance(v, int) else v for k, v in p.items()} if isinstance(p, dict) else {item(i)['name']: [i] for i in p}
        w = self.pieces.get('weapon', {}).get('donor'); self.anims = dict(stand=808, walk=819, run=824); self.anims.update(anims(w) if w else {}); self.anims.update({k: v if isinstance(v, int) else self.dir / v for k, v in self.d.get('anims', {}).items()})          # a number, or the folder of a clip of our own (craft/player-motion.md)
        self.peer_anims = self.d.get('peer_anims', {}); self.seqs = {}

    def models(self, sex='m'):
        """{slot: (Model, slots it hides)}"""
        out = {}
        for s, p in self.pieces.items():
            m = Model.load(self.dir / (p.get('female' if sex == 'f' else 'male') or p['male'])); y = p.get('wear_offset', [0, 0])[sex == 'f']
            if y: m.d['vertices'] = [[a, b + y, c] for a, b, c in m.d['vertices']]
            out[SLOTS[s]] = (m, self.hides(s))
        return out

    def hides(self, s):
        p = self.pieces[s]
        return p['hides'] if 'hides' in p else [k for k in item(p['donor'])['wear_positions'][1:] if k >= 0] if p.get('donor') else {'head': [8, 11], 'body': [6]}.get(s, [])

    def spec(self, s, o):
        p = self.pieces[s]; ref = item(p['donor']) if p.get('donor') else {}; read = lambda k: o.model((self.dir / p[k]).read_bytes()); male = read('male'); ic = p.get('icon', {}); hide = (list(self.hides(s)) + [-1, -1])[:2]
        return dict(name=f'{self.name} {s}', model=read('inventory') if p.get('inventory') and (self.dir / p['inventory']).exists() else male, zoom=ic.get('zoom', ref.get('zoom', 1000)), angles=ic.get('angles', ref.get('angles', [0, 0, 0])), offset=ic.get('offset', ref.get('offset', [0, 0])),
                    wear_positions=[SLOTS[s], *hide], wear_models=[[male, -1, -1], [read('female') if p.get('female') else male, -1, -1]], wear_offset=p.get('wear_offset', [0, 0]), members=True,
                    ambient=p.get('ambient', ref.get('ambient', 0)), contrast=p.get('contrast', ref.get('contrast', 0)), inventory_operations=[None, 'Wear', None, None, 'Drop'])

    def place(self, o):
        """-> {slot: item id in the overlay}; self.seqs: the number of every clip there"""
        self.seqs = {k: v if isinstance(v, int) else o.sequence(o._id('seq'), v) for k, v in self.anims.items()}
        return {SLOTS[s]: o.item(self.spec(s, o)) for s in self.pieces}

    def outfit(self, own, only=None):
        w = dict(self.wear); w.update({k: v for k, v in own.items() if only is None or NAME[k] in only}); return w


def dressed(items, wear=()):
    """{slot: id} for a real set over the common filler."""
    w = dict(wear); w.update({slot_of(i): i for i in items}); return w


def _weapon(items): return next((i for i in items if slot_of(i) == 3), None)


def _cast(a, o, versus=(), peers=None, sexes='mf', only=None):
    """[(label, outfit {slot: id}, sex, anims)] ours first."""
    out = []; sx_name = dict(m='male', f='female')
    for k, g in enumerate([a, *versus]):
        ids = g.place(o)
        for sx in sexes: out.append((f'{"OURS" if k == 0 else "OTHER"}\n{g.name[:20]}\n{sx_name[sx]}', g.outfit(ids, only), sx, g.seqs))
    for k, (n, items) in enumerate((peers if peers is not None else a.peers).items()):
        w = _weapon(items); an = {**(anims(w) if w else dict(stand=808, walk=819, run=824)), **a.peer_anims.get(n, {})}
        for sx in (sexes if k == 0 else sexes[0]): out.append((f'{n[:20]}\n{sx_name[sx]}', dressed(items, a.wear), sx, an))
    return out


class Row(stage.Scene):
    """Players side by side, one tile each (the client draws only one player on a tile), each seen from the same place."""
    def man(self, w, sx, an, seq=None):
        n = self.n['p']; off = (n % 6 - 3, n // 6 - 1); return self.player(','.join(map(str, w.values())), off=off, angle=0, gender=int(sx == 'f'), stand=an['stand'], walk=an['walk'], seq=seq), off

    def run(self):
        try: return super().run()
        except RuntimeError as e: raise SystemExit(str(e)[:1200])                 # the whole scene is hundreds of lines

    def see(self, name, man, view, ticks, zoom, blank=False, **k):
        keep = self.at; self.at = (keep[0] + man[1][0], keep[1] + man[1][1], keep[2]); self.shoot(name, view, ticks, 1, zoom, only=[] if blank else [man[0]], **k); self.at = keep


def draw(cast, cache=None, views=VIEWS, zoom=3, heads=('front', 'front34', 'side'), tick=0, spot='arena', seq=None, wide=False):
    """Pictures of dressed players. -> (rows at zoom with head close-ups at zoom x 2, rows at play size), one row per cast member."""
    s = Row(cache, spot); who = [s.man(w, sx, an, seq) for _, w, sx, an in cast]; kw = dict(up=96, canvas=(150, 130) if wide else (74, 84))
    for i, h in enumerate(who):
        for v in views:
            for z in (1, zoom): s.see(('b', i, v, z), h, v, [tick], z, True, **kw); s.see((i, v, z), h, v, [tick], z, **kw)
        for v in heads: s.see((i, 'h', v), h, v, [tick], zoom * 2, up=178, canvas=(26, 26))
    r = {k: list(v.values())[0] for k, v in s.run().items()}; big, small = [[] for _ in cast], [[] for _ in cast]
    for z, dst in ((zoom, big), (1, small)):
        for v in views:
            box = stage.union([stage.subject_box(r[i, v, z], r['b', i, v, z]) for i in range(len(cast))], 3 * z, r[0, v, z].size)
            for i in range(len(cast)): dst[i].append(r[i, v, z].crop(box))
    for v in heads:
        for i in range(len(cast)): big[i].append(r[i, 'h', v])
    return big, small


def board(folder, versus=(), zoom=3, sexes='mf', only=None, out=None, views=VIEWS, spot='arena', peers=None, heads=('front', 'front34', 'side')):
    a = Gear(folder); o = Overlay(); cast = _cast(a, o, [Gear(v) for v in versus], peers, sexes, only); weapon = 'weapon' in a.pieces; heads = () if weapon else heads
    big, small = draw(cast, o.build(), views, zoom, heads, spot=spot, wide=weapon); out = Path(out or home.beside(a.dir, 'board.png')); lab = [c[0] for c in cast]
    stage.grid(big, out, lab, list(views) + ['helm ' + v for v in heads]); play = out.with_name(out.stem + '-play.png'); stage.grid(small, play, lab, views); print(table(a)); print('pictures:', out, play); return out


def table(a):
    """Our pieces beside the peers' of the same slot."""
    keys = ('tris', 'open_edges', 'shells_1pct', 'height', 'width', 'length', 'colours', 'colours_90', 'light_p10_50_90', 'fold_flat', 'fold_mid', 'fold_hard', 'flat_shaded', 'median_edge'); out = []; w = 22
    for s in a.pieces:
        rows = {'OURS': a.models()[SLOTS[s]][0]}; rows.update({f'{i} {item(i)["name"]}': worn(i) for v in a.peers.values() for i in v if slot_of(i) == SLOTS[s]}); f = {k: m.facts() for k, m in rows.items()}
        out.append(f'{s:18s}' + ''.join(k[:w - 2].ljust(w) for k in rows)); out += [f'  {k:16s}' + ''.join(str(v[k]).ljust(w) for v in f.values()) for k in keys]
    return '\n'.join(out)


def study(sets, out, wear=None, zoom=3, sexes='mf'):
    """Real sets worn: sets = [[item ids], ...]. Picture, paints and numbers."""
    from .study import paints
    wear = {SLOTS[k]: v for k, v in (wear or {}).items()}; cast = []; weapon = any(_weapon(s) for s in sets); heads = () if weapon else ('front', 'front34', 'side')
    for ids in sets:
        w = _weapon(ids)
        for sx in sexes: cast.append((f'{"+".join(map(str, ids))[:18]}\n{item(ids[0])["name"][:20]}\n{sx}', dressed(ids, wear), sx, anims(w) if w else dict(stand=808, walk=819)))
    big, small = draw(cast, None, VIEWS, zoom, heads, wide=weapon); out = Path(out); lab = [c[0] for c in cast]; stage.grid(big, out, lab, list(VIEWS) + ['helm ' + v for v in heads]); stage.grid(small, out.with_name(out.stem + '-play.png'), lab, VIEWS)
    for i in dict.fromkeys(i for ids in sets for i in ids):
        d = item(i); m = worn(i); f = m.facts(); pr = Counter(m.d['priorities'] or [m.d['priority']] * len(m.d['faces'])); V = up(m.V)
        print(f'\n{i} {d["name"]}: slot {NAME.get(slot_of(i), slot_of(i))} hides {[p for p in d["wear_positions"][1:] if p >= 0]} models {d["wear_models"]} offset {d["wear_offset"]} inventory {d["model"]} zoom {d["zoom"]} angles {d["angles"]} ambient {d["ambient"]} contrast {d["contrast"]}')
        print('  ', {k: f[k] for k in ('tris', 'verts', 'open_edges', 'colours', 'light_p10_50_90', 'flat_shaded')}, f'x {V[:, 0].min():.0f}..{V[:, 0].max():.0f} up {V[:, 1].min():.0f}..{V[:, 1].max():.0f} back {V[:, 2].min():.0f}..{V[:, 2].max():.0f}', 'priorities', dict(pr), 'labels', dict(Counter(m.L.tolist())))
        print('   paints:', ' '.join('%d,%d,%d' % tuple(int(v) for v in colour.split(c)) + f' {x:.0%}' for c, x in paints(m, 14)))
        if slot_of(i) == 3: g, t = grip_of(i); print('   hand at', g.round(1), f'{t:.2f} of the length from the butt; server plays', anims(i))
    icons([('real', [i for i in ids]) for ids in sets], out.with_name(out.stem + '-icons.png')); print('\npictures:', out, out.with_name(out.stem + '-play.png'), out.with_name(out.stem + '-icons.png'))


def atlas(i, out, sex='m', zoom=5):
    """A donor in false colours: by label, by priority and in its own paint, so regions can be named before they are edited."""
    m = worn(i, sex); d = Donor(i, sex); o = Overlay(); s = slot_of(i); cast, legend = [], []; an = anims(i) if s == 3 else dict(stand=808, walk=819)
    wheel = [colour.hsl(h, 7, l) for l in (55, 30) for h in (0, 5, 10, 20, 30, 36, 43, 50, 57)] + [colour.hsl(0, 0, l) for l in (20, 60, 100)]
    for what, val in (('label', d.lab()), ('priority', d.pri)):
        keys = [k for k, _ in Counter(val.tolist()).most_common()]; q = m.copy(); q.d['colors'] = [wheel[keys.index(v) % len(wheel)] for v in val.tolist()]; q.d['face_textures'] = q.d['texture_coords'] = None; q.d['texture_types'] = []; q.d['texture_triangles'] = []
        t = o.item(dict(name=what, wear_positions=item(i)['wear_positions'], wear_models=[[o.model(q.encode()), -1, -1]] * 2)); cast.append((what, {s: t}, sex, an)); legend.append([(k, wheel[n % len(wheel)], int((val == k).sum())) for n, k in enumerate(keys)])
    cast.append((f'{i}\n{item(i)["name"][:18]}', {s: i}, sex, an)); big, _ = draw(cast, o.build(), VIEWS, zoom, (), wide=s == 3); out = Path(out); lg = Image.new('RGB', (250, 20 + 15 * max(map(len, legend))), (24, 25, 29)); p = ImageDraw.Draw(lg)
    for c, L in enumerate(legend):
        for n, (k, col, cnt) in enumerate(L): p.rectangle((4 + c * 125, 4 + n * 15, 18 + c * 125, 15 + n * 15), fill=colour.rgb(col)); p.text((22 + c * 125, 4 + n * 15), f'{["label", "priority"][c]} {k}: {cnt}', fill=(230, 230, 230))
    stage.grid([r + ([lg] if n == 0 else []) for n, r in enumerate(big)], out, [c[0] for c in cast], VIEWS); d.families()
    for l in sorted(set(d.L.tolist())): v = d.P[d.L == l]; print(f'  label {l}: {len(v)} vertices, x {v[:, 0].min():.0f}..{v[:, 0].max():.0f}, up {v[:, 1].min():.0f}..{v[:, 1].max():.0f}, back {v[:, 2].min():.0f}..{v[:, 2].max():.0f}')
    print('picture:', out)


def motion(folder, seqs=None, sex='m', view='front34', n=9, zoom=2, out=None, peer=None, film=True):
    """Each sequence as a strip, ours over a peer in the peer's own version of it; and films of the walk and the attack."""
    a = Gear(folder); o = Overlay(); peer = peer or next(iter(a.peers)); weapon = 'weapon' in a.pieces; cast = _cast(a, o, (), {peer: a.peers[peer]}, sex)[:2]
    kinds = [k for k in KINDS if k in a.anims] if weapon and not seqs else []; his = cast[1][3] if weapon and _weapon(a.peers[peer]) else {}
    pairs = [(a.seqs[k], his.get(k, a.seqs[k])) for k in kinds] or [(q, q) for q in seqs or STYLES.get(a.d.get('style'), MOVES)]; films = [k for k in range(len(pairs)) if film and (len(pairs) <= 2 or k in ((1, 2, 3, 4) if not weapon else (1, 2, 3)))]
    sc = Row(o.build()); kw = dict(up=96, canvas=(170, 150) if weapon else (110, 100), near=8); mine = {v: k for k, v in a.seqs.items()}; length = lambda q: sum(read_clip(a.anims[mine[q]] if q in mine else q)['lengths']) or 60
    for k, qs in enumerate(pairs):
        for i, (_, w, sx, an) in enumerate(cast):
            h = sc.man(w, sx, an, qs[i]); T = length(qs[i]); sc.see((i, k), h, view, {round(j * (T - 1) / (n - 1)) for j in range(n)}, zoom, **kw); sc.see(('b', i, k), h, view, [0], zoom, True, **kw)
            if k in films: sc.see((i, k, 'film'), h, view, range(0, T, 2), zoom, **kw)
    r = sc.run(); rows, lab, nm = [], [], game().names('seq'); out = Path(out or home.beside(a.dir, f'motion-{sex}-{view}.png')); made = [out]
    for k, qs in enumerate(pairs):
        box = stage.union([stage.subject_box(x, r['b', i, k][0]) for i in (0, 1) for x in r[i, k].values()], 4, r['b', 0, k][0].size)
        for i in (0, 1): rows.append([x.crop(box) for x in r[i, k].values()]); lab.append(f'{["OURS", peer[:16]][i]}\n{qs[i]}\n{(nm.get(qs[i]) or mine.get(qs[i], ""))[-18:]}')
        if k in films:
            A, B = (list(r[i, k, 'film'].values()) for i in (0, 1)); fr = []
            for t in range(max(len(A), len(B)) * 2): f = Image.new('RGB', (A[0].width * 2 + 4, A[0].height)); f.paste(A[t % len(A)], (0, 0)); f.paste(B[t % len(B)], (A[0].width + 4, 0)); fr.append(f)
            made.append(stage.film(fr, out.with_name(f'{out.stem}-{qs[0]}.webp')))
    stage.grid(rows, out, lab); print('pictures:', *made); return out


def clip(folder, name, views=('front34', 'side', 'rear34'), sex='m', n=10, zoom=2, on=None, with_=(), out=None, film=True, peers=True, moments=None, canvas=(230, 200)):
    """One clip of a weapon of ours (special, stand ...) beside every peer in his own (`peer_anims` in asset.json, or the server's table). One strip and one film a view, at play size (film) and x`zoom` (strip).
    on='outfits': ours alone, on OUTFITS and the gear folders `with_`. moments: cycles to show instead of n even ones."""
    a = Gear(folder); o = Overlay(); ids = a.place(o); c = a.anims[name]
    if on:
        cast = [(f'{k}', {**w, **ids}, sx, a.seqs) for k, (w, sx) in OUTFITS.items()]
        for f in with_: g = Gear(f); gi = g.outfit(g.place(o)); cast += [(f'{g.name} {sx}', {**gi, **ids}, sx, a.seqs) for sx in 'mf']
    else: cast = [r for r in _cast(a, o, (), None if peers else {}, sex) if name in r[3]]; cast = cast[:1] + [r for r in cast[1:] if not isinstance(r[3][name], str)]
    clips = [read_clip(c) if on or i == 0 else read_clip(r[3][name]) for i, r in enumerate(cast)]; T = [sum(k['lengths']) for k in clips]; sc = Row(o.build()); kw = dict(up=96, canvas=canvas, near=8); made = []
    loop = name in ('stand', 'walk', 'run'); men = [sc.man(w, sx, an, an[name]) for _, w, sx, an in cast]; pick = [sorted({min(round(j * (t if loop else t - 1) / (n if loop else n - 1)), t - 1) for j in range(n)}) if not moments else sorted({min(m, t - 1) for m in moments}) for t in T]
    for v in views:
        for i, h in enumerate(men):
            sc.see((v, i), h, v, pick[i], zoom, **kw); sc.see((v, i, 'b'), h, v, [0], zoom, True, **kw)
            if film: sc.see((v, i, 'film'), h, v, range(0, T[i], 2), 1 if film != 'big' else zoom, **kw); sc.see((v, i, 'fb'), h, v, [0], 1 if film != 'big' else zoom, True, **kw)
    r = sc.run(); base = Path(out or home.beside(a.dir, f'{name}.png')); base = base.with_name(base.stem + ('-outfits' if on else '') + ('-f' if sex == 'f' else '') + '.png'); nm = game().names('seq')
    lab = [f'{x[0]}\n{"" if on or i == 0 else nm.get(x[3][name], "")[-20:]}\n{T[i]} cycles' for i, x in enumerate(cast)]
    for v in views:
        box = stage.union([stage.subject_box(p, r[v, i, 'b'][0]) for i in range(len(cast)) for p in r[v, i].values()], 4, r[v, 0, 'b'][0].size); f = base.with_name(f'{base.stem}-{v}.png'); stage.grid([[p.crop(box) for p in r[v, i].values()] for i in range(len(cast))], f, lab); made.append(f)
        if film:
            bx = stage.union([stage.subject_box(p, r[v, i, 'fb'][0]) for i in range(len(cast)) for p in r[v, i, 'film'].values()], 3, r[v, 0, 'fb'][0].size); W, H = bx[2] - bx[0] + 4, bx[3] - bx[1]; F = [list(r[v, i, 'film'].values()) for i in range(len(cast))]; rest = 0 if loop else 15; L = max(map(len, F)) + rest; fr = []
            for t in range(L * (1 if max(map(len, F)) > 60 else 2)):
                im = Image.new('RGB', (W * len(cast), H))
                for i, q in enumerate(F): im.paste(q[(t % len(q)) if loop else min(t % L, len(q) - 1)].crop(bx), (i * W, 0))
                fr.append(im)
            made.append(stage.film(fr, base.with_name(f'{base.stem}-{v}.webp')))
    print('pictures:', *made); return made


# ---------------------------------------------------------------- icons
def _icon_cells(ids, cache=None, bg=(62, 53, 41)):
    """{id: 36x32 picture} by the client's own icon code."""
    tmp = Path(tempfile.mkdtemp(prefix='icon_', dir=config.path('scratch')))
    try:
        p = subprocess.run([str(config.path('items')), str(cache or config.path('cache239')), 'icons', 'i.bmp', 'bg=%02x%02x%02x' % bg, *(f'item:{i}' for i in ids)], cwd=tmp, capture_output=True, text=True, timeout=300)
        if p.returncode: raise RuntimeError('icons: ' + (p.stdout + p.stderr)[-800:])
        im = Image.open(tmp / 'i.bmp').convert('RGB'); return {i: im.crop((k * 36, 0, k * 36 + 36, 32)) for k, i in enumerate(ids)}
    finally: shutil.rmtree(tmp, ignore_errors=True)


def _icon_facts(c, bg=(62, 53, 41)):
    q = np.asarray(c).astype(int); on = np.abs(q - bg).max(2) > 0; y, x = np.where(on)
    if not on.any(): return dict(box=(0, 0), at=(0, 0, 36, 32), fill=0, light=0, edge=False, pieces=0)
    from scipy.ndimage import label
    lit = on & (np.abs(q - (48, 32, 32)).max(2) > 0); W, n = label(lit, np.ones((3, 3))); pieces = sum((W == k + 1).sum() > 4 for k in range(n))          # without its shadow
    return dict(box=(int(np.ptp(x)) + 1, int(np.ptp(y)) + 1), at=(int(x.min()), int(y.min()), int(x.max()) + 1, int(y.max()) + 1), fill=round(float(on.mean()), 2), light=float(q[on].max(1).mean() / 2.55), edge=bool(on[0].any() or on[-1].any() or on[:, 0].any() or on[:, -1].any()), pieces=pieces)


def icons(groups, out, cache=None, bg=(62, 53, 41), scale=4):
    """groups: [(label, [item ids])]. Each group a row of inventory slots, at x1 and x4."""
    cells = _icon_cells([i for _, g in groups for i in g], cache, bg); n = max(len(g) for _, g in groups); sheet = Image.new('RGB', (n * 42 + 8, len(groups) * 36 + 8), bg)
    for r, (_, g) in enumerate(groups):
        for c, i in enumerate(g): sheet.paste(cells[i], (7 + c * 42, 6 + r * 36))
    stage.grid([[sheet, sheet.resize((sheet.width * scale, sheet.height * scale), 0)]], out, ['\n'.join(g for g, _ in groups)]); return {i: _icon_facts(c, bg) for i, c in cells.items()}


def frame_icons(folder, only=None, size=(32, 29)):
    """Choose zoom and offset so each icon fills its slot without touching the edge, and write them into asset.json. angles stay as they are. All pieces go into one start of the client a round, and a piece that gets no better rests."""
    a = Gear(folder); k = (.76, .82, .88, .94, 1., 1.07, 1.15, 1.3, 1.7); mid = lambda f: np.array([(f['at'][0] + f['at'][2]) / 2, (f['at'][1] + f['at'][3]) / 2]); base = {s: a.spec(s, Overlay()) for s in a.pieces if not only or s in only}
    ic = {s: dict(zoom=b['zoom'], angles=list(b['angles']), offset=list(b['offset'])) for s, b in base.items()}; best, last, go = {}, {}, list(base)
    for _ in range(6):
        if not go: break
        o = Overlay(); T, ids = {}, {}
        for s in go: b = a.spec(s, o); T[s] = [dict(zoom=int(ic[s]['zoom'] * z), offset=ic[s]['offset']) for z in k]; T[s].append(dict(zoom=T[s][-1]['zoom'], offset=[v + 6 for v in ic[s]['offset']])); ids[s] = [o.item({**b, 'angles': ic[s]['angles'], **t}) for t in T[s]]
        C = _icon_cells([i for q in ids.values() for i in q], o.build())
        for s in list(go):
            tries, st, was = T[s], [_icon_facts(C[i]) for i in ids[s]], best.get(s, (-9,))[0]; step = (mid(st[-1]) - mid(st[-2])) / 6 * 1.7; ok = [i for i in range(len(k)) if st[i]['box'][0] <= size[0] and st[i]['box'][1] <= size[1] and not st[i]['edge']]
            for i in ok:
                g = max(st[i]['box'][0] / size[0], st[i]['box'][1] / size[1]) - .03 * np.abs(mid(st[i]) - (18, 15.5)).max() - .15 * (st[i]['pieces'] - 1)          # a haft that falls apart is worse than a smaller one
                if s not in best or g > best[s][0] + 1e-6: best[s] = (g, tries[i], st[i])
            i = ok[0] if ok else len(k) - 2; off = np.array([18, 15.5]) - mid(st[i]); last[s] = st[i]; ic[s]['zoom'] = tries[i]['zoom']; ic[s]['offset'] = [int(round(v + (w * k[i] / t if abs(t) > .05 else 0))) for v, w, t in zip(ic[s]['offset'], off, step)]
            if s in best and best[s][0] > .9 and best[s][0] < was + .005: go.remove(s)
    for s, p in a.pieces.items():
        if s not in base: continue
        ic[s].update(best[s][1] if s in best else {}); f = best[s][2] if s in best else last[s]; (p if 'pieces' in a.d else a.d)['icon'] = ic[s]; print(f'{s}: zoom {ic[s]["zoom"]} angles {ic[s]["angles"]} offset {ic[s]["offset"]}: {f["box"][0]}x{f["box"][1]}' + ('' if s in best else ' STILL TOO BIG'))
    print('not written down: that asset.json is not yours') if home.shut(a.dir / 'asset.json') else (a.dir / 'asset.json').write_text(json.dumps(a.d, indent=1), newline='\n')


def turns(folder, slot, out=None, xan=(400, 456, 512, 568, 624), yan=(0, 256, 512, 768, 1024, 1280, 1536, 1792), zan=0):
    """The inventory model from many angles, to pick "icon": {"angles": [xan, yan, zan]} for asset.json. Then `gear icon --fit`."""
    a = Gear(folder); o = Overlay(); b = a.spec(slot, o); k = [(x, y) for x in xan for y in yan]; c = list(_icon_cells([o.item({**b, 'angles': [x, y, zan], 'offset': [0, 0], 'zoom': int(b['zoom'] * 1.3)}) for x, y in k], o.build()).values())
    out = Path(out or home.beside(a.dir, 'turns.png')); stage.grid([[c[i * len(yan) + j].resize((108, 96), 0) for j in range(len(yan))] for i in range(len(xan))], out, [f'xan {x}' for x in xan], [f'yan {y}' for y in yan]); print('picture:', out)


def icon(folder, out=None):
    a = Gear(folder); o = Overlay(); ours = a.place(o); g = [('OURS', list(ours.values()))]
    for n, ids in a.peers.items(): g.append((n[:16], [i for s in ours for i in ids if slot_of(i) == s]))
    out = Path(out or home.beside(a.dir, 'icons.png')); st = icons(g, out, o.build())
    for n, ids in g: print(f'{n:18s}', '  '.join(f'{st[i]["box"][0]}x{st[i]["box"][1]} fill {st[i]["fill"]} light {st[i]["light"]:.0f}' + (' TOUCHES THE EDGE' if st[i]['edge'] else '') + (f' IN {st[i]["pieces"]} PIECES' if st[i]['pieces'] > 1 else '') for i in ids))
    if any(st[i]['pieces'] > 1 for i in ours.values()): print('IN PIECES: something is narrower than a pixel there. The client rounds every corner to a whole pixel and leaves out a face whose corners then lie on one line, however long it is. Make that part thicker in the inventory model (a haft twice as thick: real ones are)')
    if 'head' in a.pieces:
        x, y = a.spec('head', Overlay())['angles'][:2]; y = min(y % 2048, 2048 - y % 2048)
        if y < 40: print(f'LOOK the helm lies straight to the front (yan {y} off it): 22 of 29 real ones are turned 66 to 200, in the middle xan 150, yan 150. Bodies do lie straight (craft/gear.md, Icon)')
    print('picture:', out); return out


# ---------------------------------------------------------------- does a helm sit on the head
CENTRE = np.array([0., 182., -8.])
REGIONS = dict(crown=((0, 180), (60, 90)), brow=((0, 30), (10, 40)), temple=((60, 120), (0, 40)), nape=((140, 180), (-50, -10)), cheek=((30, 70), (-40, -10)), jaw=((0, 20), (-60, -30)))
GOOD_HELMS = (26382, 22326, 12931, 24271, 30750)           # Torva, Justiciar, Serpentine, Neitiznot faceguard, Oathplate: named by the owner
HEADS = dict(helm=GOOD_HELMS, hood=(4708, 20595, 29868, 20708, 27428, 26439, 33272), hat=(6918, 4089, 24288, 21018, 27473, 24387, 7394, 25438))          # what a head piece is held against: a hat leaves face and nape bare, a hood stands 2 to 4 off the head
CORE = ('so_med', 'so_p10', 'so_brow', 'so_temple', 'so_cheek', 'so_crown', 'so_jaw', 'chin', 'neck')


def _ray(o, D, T):
    e1, e2 = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]; out = np.full(len(D), np.nan); s = o - T[:, 0]; q = np.cross(s, e1); w = (e2 * q).sum(1)
    for k, d in enumerate(D):
        h = np.cross(d, e2); det = (e1 * h).sum(1); ok = np.abs(det) > 1e-9; i = np.where(ok, 1 / np.where(ok, det, 1), 0); u = (s * h).sum(1) * i; v = (q @ d) * i; t = w * i; m = ok & (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6) & (t > .5)
        if m.any(): out[k] = t[m].max()
    return out


def fit(m, hides=(8, 11), body=None, sex='m'):
    """How a worn helm stands off the bare head, in units. so_ = stand-off (rays from the head's centre: helm shell minus bare head); chin = how
    far the face hangs in front of the neck; neck = depth at the neck as a share of the skull's. Male numbers: 25 real helms; the same rule about her own head for the female."""
    g = game(); tri = lambda s: up(g.model(KIT[sex][s]).V)[g.model(KIT[sex][s]).F]; head = np.vstack([tri(8), tri(11)]); V = up(m.V); h, s, l = colour.split(m.C); C = CENTRE if sex == 'm' else CENTRE + [0, -4, 1]
    skin = np.isin(m.C, (6798, 4550, 0)) | ((h == 4) & (s == 3)); T = V[m.F[~skin & m.drawn()]]; A = V[m.F[m.drawn()]]; dy = 0 if sex == 'm' else -4; rad = math.radians
    G = [(a, e) for e in range(-60, 91, 10) for a in range(0, 360, 10)]; D = np.array([(math.cos(rad(e)) * math.sin(rad(a)), math.sin(rad(e)), -math.cos(rad(e)) * math.cos(rad(a))) for a, e in G])
    hr, sr = _ray(C, D, head), _ray(C, D, T); so = sr - hr; az = np.array([a if a <= 180 else 360 - a for a, _ in G]); el = np.array([e for _, e in G]); both = ~np.isnan(so); u = el >= -30
    r = dict(cover=round(float((both & u).sum() / max(1, (~np.isnan(hr) & u).sum())), 2), so_med=round(float(np.median(so[both & u])), 1), so_p10=round(float(np.percentile(so[both & u], 10)), 1))
    for k, ((a0, a1), (e0, e1)) in REGIONS.items(): q = (az >= a0) & (az <= a1) & (el >= e0) & (el <= e1); x = both & q; r['so_' + k] = round(float(np.median(so[x])), 1) if x.sum() >= max(1, .5 * (q & ~np.isnan(hr)).sum()) else None
    W = np.vstack([A] + [tri(s) for s in (8, 11) if s not in hides])
    def prof(T):
        im = Image.new('L', (96 * 4, 108 * 4)); p = ImageDraw.Draw(im)
        for t in T: q = [((v[2] + 48) * 4, (228 - v[1]) * 4) for v in t]; p.polygon(q, fill=255); p.line(q + q[:1], fill=255)
        x = np.asarray(im) > 0; out = {}
        for hh in range(150, 200): c = np.flatnonzero(x[round((227.5 - hh) * 4):round((228.5 - hh) * 4)].any(0)); out[hh] = (c.min() / 4 - 48, (c.max() + 1) / 4 - 48) if len(c) else None
        return out
    P = prof(W); depth = np.median([P[hh][1] - P[hh][0] for hh in range(180 + dy, 195 + dy) if P.get(hh)])
    if body is not None:
        B = prof(np.vstack([W, up(body.V)[body.F]])); ns = min((hh for hh in range(158 + dy, 176 + dy) if B[hh]), key=lambda hh: B[hh][1] - B[hh][0]); r['chin'] = round(B[ns][0] - min(P[hh][0] for hh in range(172 + dy, 182 + dy) if P[hh]), 1); r['neck'] = round((B[ns][1] - B[ns][0]) / max(1, depth), 2)
    f = V[V[:, 2] <= -12]; r['low_front'] = float(f[:, 1].min()) if len(f) else None; r['width'] = float(np.ptp(V[:, 0])); r['above'] = float(V[:, 1].max() - (196 if sex == 'm' else 192)); return r


# ---------------------------------------------------------------- cracks and piercing, the same measure on ours and on real sets
def head_kind(p, m, sex='m'):
    """hat, hood or helm: "fit" of the piece in asset.json, else what its donor is."""
    if p.get('fit'): return p['fit']
    i = p.get('donor'); d = worn(i, sex) if i else m; n = item(i)['name'].lower() if i else ''; hides = [q for q in item(i)['wear_positions'][1:] if q >= 0] if i else [8, 11]
    return 'hat' if not hides or fit(d, hides, None, sex)['cover'] < .86 else 'hood' if any(w in n for w in ('hood', 'cowl', 'mask')) else 'helm'


def faceless(m, sex='m'):
    """Share of the face that stays empty when a head piece hides the wearer's own head (8). The heads of real ones bring a face."""
    V = up(m.V); T = V[m.F[m.drawn()]]; r = math.radians; D = np.array([(math.cos(r(e)) * math.sin(r(a)), math.sin(r(e)), -math.cos(r(e)) * math.cos(r(a))) for a in range(-40, 41, 10) for e in range(-30, 11, 10)]); return float(np.isnan(_ray(CENTRE if sex == 'm' else CENTRE + [0, -4, 1], D, T)).mean())


def _cross(T, S):
    """Length of the line along which each of n pairs of triangles cuts through the other (0 = they do not). A length, not a count, so cutting
    faces smaller for paint does not make a piece look worse."""
    d = np.cross(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), np.cross(S[:, 1] - S[:, 0], S[:, 2] - S[:, 0])); d = d / np.maximum(1e-9, np.linalg.norm(d, axis=1))[:, None]; lo, hi = np.full(len(T), np.inf), np.full(len(T), -np.inf)
    for X, Y in ((T, S), (S, T)):
        A, B, C = Y[:, 0], Y[:, 1], Y[:, 2]; n = np.cross(B - A, C - A)
        for i, j in ((0, 1), (1, 2), (2, 0)):
            P, Q = X[:, i], X[:, j]; a = ((P - A) * n).sum(1); b = ((Q - A) * n).sum(1); t = np.where(a * b < -1e-6, a / np.where(a == b, 1, a - b), 0)[:, None]; H = P + (Q - P) * t; s = [(np.cross(V - U, H - U) * n).sum(1) for U, V in ((A, B), (B, C), (C, A))]
            ok = (a * b < -1e-6) & ((np.minimum.reduce(s) > -1e-6) | (np.maximum.reduce(s) < 1e-6)); h = (H * d).sum(1); lo = np.where(ok, np.minimum(lo, h), lo); hi = np.where(ok, np.maximum(hi, h), hi)
    return np.where(hi > lo, hi - lo, 0.)


def _pt(p, T):
    """Distance of point i to triangle i."""
    a, b, c = T[:, 0], T[:, 1], T[:, 2]; n = np.cross(b - a, c - a); L = np.maximum(1e-9, np.linalg.norm(n, axis=1)); d = np.abs(((p - a) * n).sum(1)) / L; ins = np.ones(len(p), bool); e = np.full(len(p), 1e9)
    for u, v in ((a, b), (b, c), (c, a)): ins &= (np.cross(v - u, p - u) * n).sum(1) >= 0; w = v - u; t = np.clip(((p - u) * w).sum(1) / np.maximum(1e-9, (w * w).sum(1)), 0, 1)[:, None]; e = np.minimum(e, np.linalg.norm(p - u - w * t, axis=1))
    return np.where(ins, d, e)


def _overlaps(P, F, sh):
    """Index pairs of faces of different shells whose boxes meet."""
    T = P[F]; lo, hi = T.min(1), T.max(1); o = np.argsort(lo[:, 0]); L, H = lo[o], hi[o]; A, B = [], []
    for k in range(len(o)):
        e = np.searchsorted(L[:, 0], H[k, 0], 'right'); j = np.arange(k + 1, e); j = o[j[(L[j, 1:] < H[k, 1:]).all(1) & (H[j, 1:] > L[k, 1:]).all(1)]]; j = j[sh[j] != sh[o[k]]]; A.append(np.full(len(j), o[k])); B.append(j)
    return np.concatenate(A), np.concatenate(B)


def wearing(m, own, seqs=MOVES, keys=6):
    """One dressed figure through its sequences. pierce: {pair of pieces: [length cut at rest, worst, sequence]}; parts: how far a point that touched
    another shell at rest leaves it (a crack), by pair; stretch: worst edge growth by piece."""
    from scipy.spatial import cKDTree
    d = m.drawn(); F, V, own = m.F[d], m.V, own[d]; ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) > .5; F, own = F[ar], own[ar]; sh = _shells(len(V), F)[F[:, 0]]; pierce, parts, stretch = {}, {}, {}
    vs = np.unique(F); vsh = np.zeros(len(V), int); vsh[F.ravel()] = np.repeat(sh, 3); vo = np.empty(len(V), object); vo[F.ravel()] = np.repeat(own, 3); near = []
    for v, js in zip(vs, cKDTree(V[F].mean(1)).query_ball_point(V[vs], 22)):
        j = np.array([q for q in js if sh[q] != vsh[v]], int)
        if len(j):
            dd = _pt(np.repeat(V[v][None], len(j), 0), V[F[j]]); k = dd.argmin()
            if dd[k] <= 2: near.append((v, j[k], dd[k]))
    nv = np.array([n[0] for n in near], int); nf = np.array([n[1] for n in near], int); r0 = np.array([n[2] for n in near]); E = np.unique(np.sort(np.vstack((F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]])), axis=1), axis=0); l0 = np.linalg.norm(V[E[:, 0]] - V[E[:, 1]], axis=1)
    pose = [('rest', V)]; place = lambda v: tuple(int(x) for x in up(V[v])[0])
    for q in seqs:
        c = read_clip(q)
        if c['weighted'] or c.get('bones'): print(f'   sequence {q} is weighted: look at it in the film'); continue
        for k in sorted({round(x * (len(c['frames']) - 1) / (keys - 1)) for x in range(keys)}): pose.append((q, m.posed(*c['frames'][k]).astype(float)))
    for q, P in pose:
        a, b = _overlaps(P, F, sh); cut = _cross(P[F[a]], P[F[b]]) if len(a) else np.zeros(0); hit = cut > .5; n = Counter()
        for x, y, c in zip(own[a[hit]], own[b[hit]], cut[hit]): n[tuple(sorted((x, y)))] += float(c)
        n = Counter({k: round(v) for k, v in n.items()})
        for k in set(n) | set(pierce):
            w = pierce.setdefault(k, [0, 0, 'rest'])
            if q == 'rest': w[0] = n[k]
            if n[k] > w[1]: w[1], w[2] = n[k], q
        if len(nv):
            for g, v, f in zip(_pt(P[nv], P[F[nf]]) - r0, nv, nf):
                k = tuple(sorted((vo[v], own[f])))
                if k[0] != k[1] and k not in JOIN: continue                  # a glove that happens to brush a thigh is no seam
                if g > parts.get(k, (0,))[0]: parts[k] = (round(float(g), 1), q, place(v), (int(m.L[v]), int(m.L[F[f][0]])))
        l = np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1) - l0
        for o in set(own):
            s = vo[E[:, 0]] == o; k = np.where(s, l, -1e9).argmax()
            if l[k] > stretch.get(o, (-1,))[0]: stretch[o] = (round(float(l[k]), 1), q, place(E[k, 0]), (int(m.L[E[k, 0]]), int(m.L[E[k, 1]])))
    return dict(pierce=pierce, parts=parts, stretch=stretch)


def rim(m):
    """Length of all open edges: a hole or an open hem. A length, so cutting an edge in two changes nothing."""
    d = Donor(m, slot=0); w = d._weld(); at = {int(k): d.P[i] for i, k in enumerate(w)}; return round(sum(float(np.linalg.norm(at[a] - at[b])) for a, b in map(tuple, d.open_edges())))


def check(folder, sexes='mf', quick=False):
    a = Gear(folder); bad = []; mine = {SLOTS[s] for s in a.pieces}; weapon = 'weapon' in a.pieces; seqs = list(MOVES)[:3 if quick else None]; kinds = ('stand', 'walk', 'run', 'attack', 'special')
    if weapon: seqs = [a.anims[k] for k in kinds if k in a.anims]
    names = {NAME[s] for s in mine}
    for sx in sexes:
        ours = a.models(sx); print(f'\n== {"female" if sx == "f" else "male"}, through {seqs}'); runs = {'OURS': wearing(*figure({**a.wear, **ours}, sx), seqs)}
        donors = {p.get('donor') for p in a.pieces.values()}
        for n, ids in sorted(a.peers.items(), key=lambda t: -len(donors & set(t[1])))[:1 if quick else 3]:      # the donors' own set first: the fairest comparison
            q = {**anims(_weapon(ids)), **a.peer_anims.get(n, {})} if weapon else {}; runs[n] = wearing(*figure(dressed(ids, a.wear), sx), [q.get(k, s) for k, s in zip([k for k in kinds if k in a.anims], seqs)] if weapon else seqs)
        for s, p in a.pieces.items():
            m = ours[SLOTS[s]][0]; f = m.facts(); e = rim(m); r = f'{s:7s} {f["tris"]} faces, open rims {e} units long, {f["bad_edges"]} edges with more than two faces'; un = []
            if p.get('donor'):
                q = worn(p['donor'], sx); df = q.facts(); de = rim(q); r += f' (donor {de}, {df["bad_edges"]})'; un = sorted(set(m.L.tolist()) - set(q.L.tolist()))
                if e > de * 1.1 + 15 and s != 'weapon': bad.append(f'{sx} {s}: open rims {e} units long, the donor has {de}: a hole, unless you added open sheets')
            print(r + (f'; labels the donor lacks: {un}' if un else ''))
        if weapon and sx == sexes[0]:
            from .stroke import report
            print(*report(ours[3][0], [(n, worn(_weapon(ids), sx)) for n, ids in a.peers.items() if _weapon(ids)]), sep=chr(10))
        for title, key, ix in (('pass through', 'pierce', 1), ('open up', 'parts', 0)):
            print(f'-- {title}: ' + ('units of line along which two pieces cut each other, worst pose' if ix else 'units by which a touching point leaves what it touched'))
            for k in sorted({k for r in runs.values() for k in r[key]}, key=lambda k: -max(r[key].get(k, (0, 0))[ix] for r in runs.values())):
                v = {n: r[key].get(k, (0, 0))[ix] for n, r in runs.items()}; o = runs['OURS'][key].get(k)
                if not set(k) & names or max(v.values()) < (15 if ix else 3): continue
                say = '' if not o else f'at rest {o[0]}, worst in {o[2]}' if ix else f'in {o[1]} at {o[2]} labels {o[3]}'; lim = max(list(v.values())[1:] or [0])
                print(f'   {"/".join(k):14s}' + '   '.join(f'{n[:10]} {v[n]}' for n in v) + f'     ours {say}')
                if k != ('weapon', 'weapon') and v['OURS'] > lim * 1.35 + (40 if ix else 4): bad.append(f'{sx} {"/".join(k)}: {title} {v["OURS"]}, real sets at most {lim}; {say}')
        print('-- longest edge growth: ' + '   '.join(f'{n[:10]} ' + ' '.join(f'{k} {r["stretch"][k][0]}' for k in sorted(names) if k in r['stretch']) for n, r in runs.items()))
        for k in names & set(runs['OURS']['stretch']):
            v = runs['OURS']['stretch'][k]; lim = max([r['stretch'][k][0] for n, r in runs.items() if n != 'OURS' and k in r['stretch']] or [0])
            if v[0] > lim * 1.3 + 4: bad.append(f'{sx} {k}: an edge grows {v[0]} units in {v[1]} at {v[2]} labels {v[3]}, real ones at most {lim}')
        if 0 in mine:
            kind = head_kind(next(p for s, p in a.pieces.items() if SLOTS[s] == 0), ours[0][0], sx); f = fit(ours[0][0], ours[0][1], ours[4][0] if 4 in ours else worn(26384, sx), sx); ref = [fit(worn(i, sx), item(i)['wear_positions'][1:], worn(26384, sx), sx) for i in HEADS[kind]]
            print(f'-- {kind} on the bare head: ours, then the lowest and highest of {len(ref)} good real {kind}s (* = has failed ours before). Another kind? "fit": "hat", "hood" or "helm" of the head piece in asset.json')
            if 8 in ours[0][1] and faceless(ours[0][0], sx) > .5: bad.append(f'{sx} head: it hides the head of whoever wears it (8) and brings no face: take a donor that hides nothing (6918, 4089), or "hides": [] at the piece')
            for k in f:
                v = [r[k] for r in ref if r.get(k) is not None]; lo, hi = (min(v), max(v)) if v else (None, None); out = f[k] is not None and v and not lo - .35 <= f[k] <= hi + .35; print(f'   {"*" if k in CORE else " "} {k:10s} {f[k]}   {lo} .. {hi}' + ('   OUTSIDE' if out else ''))
                if out and k in CORE: bad.append(f'{sx} {kind} {k}: {f[k]}, good {kind}s {lo} to {hi}')
    print(); [print('BAD', b) for b in bad] or print('no fault found; this is not a judgement of how it looks'); return int(bool(bad))


# ---------------------------------------------------------------- a new one
BUILD = '''"""{name}: the whole piece from numbers. Run by `osrs.py build`."""
from osrskit.gear import Donor, ladder
from osrskit.sculpt import Skin
from osrskit.colour import hsl

MAIN = ladder(40, 1, (8, 13, 18, 24, 30, 37)); TRIM = ladder(8, 3, (44, 54, 64, 74)); GEM = hsl(0, 7, 50)      # ONE ladder for the whole set

for sex in 'mf':
{body}'''
PIECE = '''    d = Donor({i}, sex)                                       # {n}
    d.ramp(lambda h, s, l: s <= 2, MAIN)                         # its main family onto ours; see d.families()
    d.save(f'{s}-{{sex}}.bin')
    if sex == 'm': d.save_inventory('{s}-i.bin')
'''


def new(folder, ids):
    p = Path(folder); p.mkdir(parents=True, exist_ok=True)
    if (p / 'asset.json').exists(): raise SystemExit(f'{p} already holds an asset')
    pc = {NAME[slot_of(i)]: dict(donor=i, male=f'{NAME[slot_of(i)]}-m.bin', female=f'{NAME[slot_of(i)]}-f.bin', inventory=f'{NAME[slot_of(i)]}-i.bin') for i in ids}
    d = dict(name=p.name, kind='gear', build='build.py', pieces=pc, wear=dict(hands=7462, feet=11836), peers={item(ids[0])['name']: list(ids)})
    if 'weapon' in pc: d['anims'] = anims(ids[0]); d['wear'].update(head=26382, body=26384, legs=26386)
    (p / 'asset.json').write_text(json.dumps(d, indent=1)); (p / 'build.py').write_text(BUILD.format(name=p.name, body='\n'.join(PIECE.format(i=i, n=item(i)['name'], s=NAME[slot_of(i)]) for i in ids)))
    (p / 'notes.md').write_text(f'# {p.name}\n\nIdea in one sentence:\n\n| round | changed | picture showed | worst now |\n|---|---|---|---|\n'); print('made', p, '- name the peers in asset.json, then: osrs.py build, osrs.py gear board')


def main(argv):
    a = list(argv); opt = {}
    from .options import split
    a, opt = split(a, ('only', 'versus', 'wear', 'out', 'peers', 'sex', 'sexes', 'spot', 'view', 'views', 'xan', 'yan', 'zan', 'zoom', 'on', 'with', 'at'), ('fit', 'quick', 'still', 'bigfilm'))
    if not a or a[0] == 'help': print(__doc__); return 0
    if '.' in opt.get('zoom', ''): raise SystemExit('gear takes a whole --zoom: 1, 2, 3 ..')
    c, a = a[0], a[1:]; sets = lambda s: [[int(i) for i in t.split('+')] for t in s.split(',')]; z = int(opt.get('zoom', 3)); pick = lambda k: opt[k].split(',') if k in opt else None
    if c == 'find':
        for w in [q.strip() for q in ' '.join(a).split(',') if q.strip()]:
            r = find(w); [print(*q) for q in r[:80]]; r or print(f'nothing worn or held is called "{w}"')
    elif c == 'study': study(sets(a[0]), a[1] if len(a) > 1 else 'study.png', wear={k: int(v) for k, v in (t.split('=') for t in pick('wear') or ('hands=7462', 'feet=11836'))}, zoom=z, sexes=opt.get('sexes', 'mf'))
    elif c == 'atlas': atlas(int(a[0]), a[1] if len(a) > 1 else 'atlas.png', opt.get('sex', 'm'))
    elif c == 'new': new(a[0], sets(a[1])[0])
    elif c == 'board': board(a[0], pick('versus') or (), z, opt.get('sexes', 'mf'), pick('only'), opt.get('out') or (str(home.beside(a[0], 'board-other.png')) if opt.get('views') == 'other' else None), views={'other': OTHER, 'main': VIEWS}.get(opt.get('views', 'main')) or tuple(pick('views')), spot=opt.get('spot', 'arena'), peers={} if opt.get('peers') == 'none' else None)
    elif c == 'motion' and len(a) > 1 and not a[1][:1].isdigit():
        clip(a[0], a[1], pick('views') or ('front34', 'side', 'rear34'), opt.get('sex', 'm'), zoom=int(opt.get('zoom', 2)), on=opt.get('on'), with_=pick('with') or (), out=opt.get('out'), peers=opt.get('peers') != 'none', moments=[int(x) for x in pick('at')] if 'at' in opt else None, film=False if 'still' in opt else 'big' if 'bigfilm' in opt else True)
    elif c == 'motion': motion(a[0], [int(q) for q in a[1].split(',')] if len(a) > 1 else None, opt.get('sex', 'm'), opt.get('view', 'front34'), zoom=int(opt.get('zoom', 2)), out=opt.get('out'))
    elif c == 'check': return check(a[0], opt.get('sexes', 'mf'), 'quick' in opt)
    elif c == 'turns': turns(a[0], a[1] if len(a) > 1 else 'weapon', opt.get('out'), zan=int(opt.get('zan', 0)), **{k: tuple(int(v) for v in pick(k)) for k in ('xan', 'yan') if k in opt})
    elif c == 'icon':
        if 'fit' in opt: frame_icons(a[0])
        icon(a[0], opt.get('out'))
    else: raise SystemExit(f'no gear command {c}\n{__doc__}')
    return 0


if __name__ == '__main__':
    import sys
    raise SystemExit(main(sys.argv[1:]))
