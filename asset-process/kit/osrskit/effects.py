"""Attack effects: warning, projectile, impact, hazard, authored as one set and played by the client's own code. Craft: craft/effect.md.

  study ID,ID,.. [OUT.png] [--as flight]          real effects on one clock at play size, with their numbers (find ids: osrs.py find TEXT spot)
  look FOLDER [PART] [--versus FOLDER]            each part of ours over its real peers, on one clock, on a light and a dark floor
  film FOLDER [--view diagonal] [--dark]          the whole attack: caster, flight, target, what stays; film and strip
  shot FOLDER [--view side|diagonal|behind] [--dark]      a WEAPON's shot: the player who holds it, the cast, the flight, the hit on a creature; ours over a real one (asset.json "shot")
  mouth WEAPONFOLDER [SEQ]                        where the business end of a weapon is in every key of its attack: the height and distance its shot leaves from
  check FOLDER                                    size on screen, life, alpha 254, contrast on both floors, colours, against the peers

asset.json: {"kind": "effect", "name", "build": "build.py",
  "parts": {"warning": {"model": "warning.bin", "clip": "clips/warning", "ambient": 0, "contrast": 0, "peers": [ids]}, "projectile": {.., "flight": true}, "impact": .., "hazard": ..},
  "attack": {"caster": NPC or "../boss folder", "seq": SEQ, "its clip" or [["warn", 0], ["hit", 120], ["recover", 150]], "from": 90, "release": 24, "land": 60, "slope": 16,           cycles; "from" = height it leaves the caster
             "dodge": 2,  (tiles the player steps aside; or the steps: [[0, -1], [0, -1]] back toward the camera)  "play": [["warning", 0], ["impact", 60], ["hazard", 66]],                                 what starts when on the target's tile
             "homing": true}}                                                                         follows the player: projectile to the player, impact ON the player

One effect = one mesh + one skeleton + one clip. On a tile or an actor it plays ONCE and is gone at the wrap: it cannot loop. A projectile loops."""
import json, math
from pathlib import Path
import numpy as np
from PIL import Image
from . import home, stage, colour
from .asset import Asset, game, read_clip
from .overlay import Overlay
from .rig import Rig
from .scenery import Ground, Piece, PLAY, run

EFFECT_ONLY = ['p9']                                  # an actor that is not there: the client then draws the effects and nobody else
LUMA = np.array([.299, .587, .114])


def three(col):
    """One paint, or up to three from the root to the tip."""
    c = list(col) if isinstance(col, (list, tuple, np.ndarray)) else [col]; return (c + c[-1:] * 2)[:3]


class Fx(Piece):
    """A mesh for effects: Piece plus a FACE label (what fades together) and an alpha for everything made from now on.

        f = Fx(); f.part('crown', 'rim'); f.glow('hot', 60)      # vertex label 'rim' moves, face label 'hot' fades, alpha 60
        ...; m, faces = f.done(rig)                              # rig.fade is set up for every face label used"""
    def __init__(self):
        super().__init__(); self.face, self._face, self._alpha = [], 'solid', 0

    def glow(self, name='solid', alpha=0):
        """Faces from now on are called `name` and stand at this alpha (0 solid, 250 not seen): a clip fades them with 'name.fade'. Returns the Fx."""
        self._face, self._alpha = name or 'solid', alpha + (alpha % 8 == 6); return self      # fades step by 8: 6, 14, 22.. would pass 254, which the client smears

    def tri(self, a, b, c, col, alpha=None):
        n = len(self.F); super().tri(a, b, c, col, self._alpha if alpha is None else alpha)
        if len(self.F) > n: self.face.append(self._face)

    def disc(self, r0, r1, col, n=16, y=2, at=(0, 0), wobble=None, turn=0.):
        """A flat ring on the floor (r0 = 0: a disc), facing up. wobble(k) scales the radius: ragged edges read as spilt, a compass circle as a sign."""
        w = wobble or (lambda k: 1); P = lambda r, k: (at[0] + r * w(k % n) * math.sin(math.tau * (k + turn) / n), y, at[1] + r * w(k % n) * math.cos(math.tau * (k + turn) / n)); self.apart = True
        o = [self.v(*P(r1, k)) for k in range(n)]; i = [self.v(*P(r0, k)) for k in range(n)] if r0 else [self.v(at[0], y, at[1])]; self.apart = False
        for k in range(n):
            j = (k + 1) % n; c = col(k) if callable(col) else col                      # wound to face UP: a sheet wound the other way is not drawn at all
            if r0: self.quad(i[k], o[k], o[j], i[j], c)
            else: self.tri(i[0], o[k], o[j], c)
        return o

    def mark(self, pts, col, y=3):
        """A flat shape on the floor from its corners (x, back), in any order round; always faces up."""
        area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1])); pts = pts if area < 0 else pts[::-1]
        self.apart = True; q = [self.v(x, y, b) for x, b in pts]; self.apart = False
        for i in range(1, len(q) - 1): self.tri(q[0], q[i], q[i + 1], col)

    def tongue(self, a, b, r, col, n=4, bend=(0, 0, 0), belly=.35, tip=None):
        """A tapering body from a to a point at b, thickest at `belly` of its length, bent sideways: flame, spike, splash, tail. 4n faces or less. col: one paint, or [root, middle, tip]."""
        a, b, d = (np.array(q, float) for q in (a, b, bend)); z = b - a; L = np.linalg.norm(z); z /= L; x = np.cross(z, (0, 1, 0) if abs(z[1]) < .9 else (1, 0, 0)); x /= np.linalg.norm(x); y = np.cross(z, x); self.apart = True; R = []
        for t, f in ((0, .62), (belly, 1), ((1 + belly) / 2, .62)):
            o = a + (b - a) * t + d * math.sin(math.pi * t); R.append([self.v(*(o + r * f * (x * math.cos(math.tau * k / n) + y * math.sin(math.tau * k / n)))) for k in range(n)])
        c = three(col); q = self.v(*b); self.apart = False
        self.between(R[0], R[1], c[0], both=False); self.between(R[1], R[2], c[1], both=False); self.fan(R[2], q, c[2]); self.cap(R[0], c[0]); return q

    def blob(self, at, r, col, n=5, squash=1., top=None):
        """A small faceted lump: soft masses are many of these, 20 faces each, with stepped alpha."""
        x, u, b = at; col = three(col)
        self.apart = True; A, B = ([self.v(x + r * .9 * math.sin(math.tau * (k + s) / n), u + e * r * .45 * squash, b + r * .9 * math.cos(math.tau * (k + s) / n)) for k in range(n)] for e, s in ((-1, 0), (1, .5)))
        lo, hi = self.v(x, u - r * squash, b), self.v(x, u + (top or r * squash), b); self.apart = False; self.fan(A, lo, col[0]); self.bridge(A, B, col[1]); self.fan(B, hi, col[2])

    def done(self, rig, **k):
        """Finish it on its rig: fades for every name given by `glow`, pins, numbers. -> Model."""
        self.numbers = None; names = list(dict.fromkeys(f for f, a in zip(self.face, self.alpha) if a != 255)); num = {f: i + 1 for i, f in enumerate(names)}
        for f, i in num.items(): rig.fade(f, [i])
        rig.pins(self); m = self.finish(rig.numbers(), quiet=True); m.d['face_skins'] = [num.get(f, 0) if a != 255 else 0 for f, a in zip(self.face, self.alpha)]; m.d['alpha'] = [int(a) for a in self.alpha]
        n = np.array(self.alpha) != 255; print(f'{rig.name}: {int(n.sum())} faces {self.counts()}, {np.mean(np.array(self.alpha)[n] > 0):.0%} translucent, face labels {num}'); return m


def curve(*pts, ease='sine'):
    """curve((0, 0), (12, 1), (40, 0)) -> f(t): the value at a cycle, eased between the points."""
    E = {'sine': lambda u: u * u * (3 - 2 * u), 'linear': lambda u: u, 'out': lambda u: 1 - (1 - u) ** 2, 'in': lambda u: u * u}[ease]
    def f(t):
        if t <= pts[0][0]: return pts[0][1]
        for (a, x), (b, y) in zip(pts, pts[1:]):
            if t <= b: return x + (y - x) * E((t - a) / (b - a))
        return pts[-1][1]
    return f


# ================================================================ into the game
def place(o, a, name):
    """One part of an effect asset -> (spot id, life in cycles)."""
    p = a.d['parts'][name]; sid = o._id('seq'); o.sequence(sid, a.dir / p['clip'])
    gid = o.spot(dict(sequence=sid, ambient=p.get('ambient', 0), contrast=p.get('contrast', 0), scale=p.get('scale', [128, 128])), (a.dir / p['model']).read_bytes()); return gid, sum(read_clip(a.dir / p['clip'])['lengths'])


def real(gid):
    """-> (model, life, definition) of a real effect."""
    g = game(); d = g.spot(gid); m = g.model(d['model']).recolour(d['recolor'])
    life = 60 if d['sequence'] == -1 else (sum(read_clip(d['sequence'])['lengths']) or 60); return m, life, d


def strips(cast, out, n=10, zoom=1, view='behind', T=None, scale=2, floors=(False, True), height=0, flight=False, cycles=None):
    """cast: [(label, spot id, life, overlay or None)]. One row each, all on ONE clock, with a player on the tile. -> {label: numbers}"""
    o = next((c[3] for c in cast if c[3]), None) or Overlay(); T = T or round(1.3 * sorted(c[2] for c in cast)[len(cast) // 2]); T = min(max(T, 24), 300); G = Ground(o); s = G.scene(); ts = cycles or [round(k * (T - 1) / (n - 1)) for k in range(n)]
    every = list(range(0, T + 1, 2 if T <= 120 else 4)); who = {}
    for dark in floors:
        G.aim(s, (15, 31) if not dark else (47, 31)); x, y = s.at[:2]; who = s.player(off=(0, 0) if not flight else (3, 0), angle=1024 if not flight else 512)
        kw = dict(near=7, canvas=(330, 300) if not flight else (400, 180), up=60); s.shoot((dark, 'bg'), PLAY[view], [0], 1, 1, only=[], **kw)
        for i, (label, gid, life, _) in enumerate(cast):                                 # one after the other on the same tile: they never show in each other's pictures
            t0 = i * (T + 6)
            if flight: s.add(f'proj {gid} {x - 4},{y} {x + 3},{y} 90 60 {t0} {t0 + T} 10 0')
            else: s.add(f'spot {gid} {x} {y} {height} {t0}')
            s.shoot((i, dark, 'pic'), PLAY[view], [t0 + t for t in ts], 1, zoom, only=[who], **kw); s.shoot((i, dark, 'fx'), PLAY[view], [t0 + t for t in every], 1, 1, only=EFFECT_ONLY, **kw)
    r = run(s); facts = {}; box = {}; r = {k: {t - (k[0] * (T + 6) if len(k) == 3 else 0): im for t, im in v.items()} for k, v in r.items()}
    for i, (label, gid, life, _) in enumerate(cast):
        px, con = [], {}
        for dark in floors:
            F, B = r[i, dark, 'fx'], dict.fromkeys(every, r[dark, 'bg'][0]); c = []; bx = []
            for t in every:
                m = stage.mask(F[t], B[t])
                if dark == floors[0]: px.append(int(m.sum())); bx.append(stage.subject_box(F[t], B[t]))
                if m.any(): c.append((float(((np.asarray(F[t], float) - np.asarray(B[t], float)) @ LUMA)[m].mean()), float(np.abs(np.asarray(F[t], float) - np.asarray(B[t], float)).max(2)[m].mean()), m.sum()))
            w = sum(x[2] for x in c) or 1; con[dark] = [round(sum(x[k] * x[2] for x in c) / w) for k in (0, 1)]
            if bx: box[i] = [b for b in bx if b]
        k = int(np.argmax(px)); live = [t for t, p in zip(every, px) if p > .04 * max(px)] or [0]; facts[label] = dict(life=life, peak_px=max(px), peak_at=round(every[k] / max(1, life), 2), seen=f'{live[0]}-{live[-1]}', brighter_light=con[floors[0]][0], brighter_dark=con[floors[-1]][0], differs_light=con[floors[0]][1], differs_dark=con[floors[-1]][1])
    [print(f'{cast[k[0] if isinstance(k, tuple) else k][0]}: nothing of it is in the picture (it may be thrown or stand to one side)') for k, v in box.items() if not v]
    mid = r[0, floors[0], 'fx'][0].size; B = [(min(b[0] for b in v), min(b[1] for b in v), max(b[2] for b in v), max(b[3] for b in v)) for v in box.values() if v] + [(mid[0] // 2 - 18, mid[1] // 2 - 40, mid[0] // 2 + 18, mid[1] // 2 + 16)]
    w, h = mid; B = [(max(b[0], w // 2 - 90), max(b[1], h // 2 - 105), min(b[2], w // 2 + 90), min(b[3], h // 2 + 60)) if not flight else b for b in B]                     # nothing is judged by a spark far away
    U = [zoom * v for v in (max(0, min(b[0] for b in B) - 4), max(0, min(b[1] for b in B) - 4), min(mid[0], max(b[2] for b in B) + 4), min(mid[1], max(b[3] for b in B) + 4))]
    G_ = [[r[i, dark, 'pic'][t].crop(U) for t in ts] for i in range(len(cast)) for dark in floors]
    stage.grid(G_, out, [c[0] if dark == floors[0] else 'dark floor' for c in cast for dark in floors], [f'{t}' for t in ts], gap=3, scale=scale); return facts


def body_facts(m, d=None):
    q = m.copy(); q.d['alpha'] = [255 if x == 255 else 0 for x in m.d['alpha'] or [0] * len(m.d['faces'])]          # faint faces count here
    f = q.facts(); a = np.array(m.d['alpha'] or [0] * len(m.d['faces']))[m.drawn()]; h, s, l = colour.split(m.C[m.drawn()])
    return dict(tris=f['tris'], across=max(f.get('width', 0), f.get('length', 0)), height=f.get('height', 0), translucent=round(float((a > 0).mean()), 2), colours=f.get('colours', 0), colours_90=f.get('colours_90', 0), light=f.get('light_p10_50_90', []), sat=round(float(s.mean()), 1) if len(s) else 0,
                flat=f.get('flat_shaded', 0), lit=(d or {}).get('ambient', 0) and (d['ambient'], d['contrast']) or 0)


def show(rows):
    keys = list(next(iter(rows.values()))); w = max(len(str(k)) for k in rows) + 2; w = min(w, 30); print(' ' * w + ''.join(k[:13].rjust(14) for k in keys))
    for n, r in rows.items(): print(str(n).replace('\n', ' ')[:w - 1].ljust(w) + ''.join(str(r[k]).replace(' ', '').rjust(14) for k in keys))


def label(gid): return f'{gid}\n{game().names("spot").get(gid, "?")[:22]}'


def study(ids, out='effects.png', flight=False, n=10, view='behind'):
    cast = [(label(i), i, real(i)[1], None) for i in ids]; f = strips(cast, out, n, floors=(False, True), flight=flight, view=view); rows = {}
    for i, c in zip(ids, cast): m, _, d = real(i); rows[c[0]] = {**body_facts(m, d), **f[c[0]]}
    show(rows); print('pictures:', out); return rows


# ================================================================ ours
def look(folder, part=None, versus=None, view='behind', out=None, n=10, dark=True, zoom=1):
    a = Asset(folder); all_ = {}
    for name in [part] if part else a.d['parts']:
        o = Overlay(); p = a.d['parts'][name]; gid, life = place(o, a, name); cast = [('OURS\n' + name, gid, life, o)]; rows = {}
        from .model import Model
        rows[cast[0][0]] = body_facts(Model.load(a.dir / p['model']), p)
        if versus: b = Asset(versus); g2, l2 = place(o, b, name); cast.append(('BEFORE\n' + name, g2, l2, o)); rows[cast[-1][0]] = body_facts(Model.load(b.dir / b.d['parts'][name]['model']), b.d['parts'][name])
        for i in p.get('peers', []): m, l, d = real(i); cast.append((label(i), i, l, None)); rows[cast[-1][0]] = body_facts(m, d)
        T = max(life, min(300, max(c[2] for c in cast))) if name != 'projectile' else 60
        pic = Path(out) if out else home.beside(a.dir, f'look-{name}.png'); f = strips(cast, pic, n, view=view, flight=p.get('flight', False), T=T, height=p.get('height', 0), floors=(False, True) if dark else (False,), zoom=zoom, scale=2 if zoom == 1 else 1)
        rows = {k: {**v, **f[k]} for k, v in rows.items()}; print(f'\n{name}'); show(rows); all_[name] = rows; print('pictures:', pic)
    return all_


def stamp(a):
    """What the clips of the caster looked like when this attack was filmed: {clip: hash}. from, ahead, release, land and the side of a mark belong to ONE clip; `film` writes it down (filmed.json), `check` says when the clip has changed since."""
    import hashlib; t = a.d.get('attack') or {}; q = t.get('seq')
    if not isinstance(t.get('caster'), str): return {}
    b = Asset(a.dir / t['caster']); r = {}
    for n in ([n for n, _ in q] if isinstance(q, list) else [q]):
        c = b.d['clips'].get(n)
        if isinstance(c, str): r[n] = hashlib.sha1(b''.join(f.name.encode() + f.read_bytes() for f in sorted((b.dir / c).glob('*.dat')))).hexdigest()[:12]
    return r


def stale(a):
    """The clips of the caster that are not the ones this attack was last filmed with."""
    f = a.dir / 'filmed.json'; was = json.loads(f.read_text()) if f.exists() else {}; now = stamp(a)
    return [f"the caster's clip {n} has changed since this was filmed: measure from, ahead, release, land and the side of the mark again, then film" for n in now if was.get(n, now[n]) != now[n]]


def film(folder, view='diagonal', dark=False, zoom=2, step=2, out=None, strip=10, at=None):
    """The attack as a player meets it. The caster stands `distance` (5) tiles north; the player walks off the marked tile when the warning is up. A row of `play` is
    [part, cycle], on the player's tile, or [part, cycle, "caster"], under the middle of the caster: a boss who strikes the ground round himself."""
    a = Asset(folder); t = a.d['attack']; o = Overlay(); ids = {k: place(o, a, k) for k in a.d['parts']}
    if isinstance(t['caster'], str): b = Asset(a.dir / t['caster']); caster, clips = b.place(o); size = b.d.get('size', 1); q = t['seq']; seq = [(clips[n], c) for n, c in q] if isinstance(q, list) else clips[q] if isinstance(q, str) else q          # one of ours: its folder, and its clip or [[clip, from cycle], ...]
    else: caster, seq, size = t['caster'], t['seq'], game().npc(t['caster'])['size']
    G = Ground(o); s = G.scene(); G.aim(s, at or (15 if not dark else 48, 26)); x, y = s.at[:2]
    far = t.get('distance', 5); n1 = s.npc(caster, size, seq if isinstance(seq, list) else [(seq, t.get('seq_at', 0))], off=(0, far + size // 2)); p1 = s.player(off=(0, 0), angle=1024)
    T = max(c + ids[k][1] for k, c, *_ in t['play']) + 4; homing = t.get('homing', False)
    go = t.get('dodge', 0 if homing else 2); go = 2 if go is True else go; go = [tuple(q) for q in go] if isinstance(go, list) else [(1, 0)] * int(go)
    if go: s.walk(p1, go, start=t.get('dodge_at', 22), every=30)
    if 'projectile' in ids: s.add(f"proj {ids['projectile'][0]} {n1} {p1 if homing else f'{x},{y}'} {t.get('from', 90)} {t.get('to', 0)} {t['release']} {t['land']} {t.get('slope', 16)} {t.get('ahead', 64 * size - 20)}")
    for k, c, *who in t['play']:
        up = a.d['parts'][k].get('height', 0); s.add(f'spot {ids[k][0]} {x} {y + far + size // 2} {up} {c}') if who == ['caster'] else s.add(f'aspot {p1} {ids[k][0]} {up} {c}' if homing and k == 'impact' else f'spot {ids[k][0]} {x} {y} {up} {c}')
    ts = list(range(0, T, step)); s.at = (x, y + t.get('aim', 3), 0); s.shoot('f', PLAY[view], ts, 1, zoom, up=t.get('aim_up', 120), dist=t.get('dist')); r = run(s)['f']; F = [r[c] for c in ts]
    out = Path(out or home.beside(a.dir, f'attack-{view}{"-dark" if dark else ""}.webp')); stage.film(F, out, step); land = t.get('land', max(c for _, c, *_ in t['play'])); rel = t.get('release', land // 2)
    k = sorted({0, rel + 4, (rel + land) // 2, land - 4, land + 4, land + 10, land + 18, land + 28, land + 44, T - 30}); k = [min(ts, key=lambda c: abs(c - q)) for q in k]
    im = [r[c].resize((r[c].width * 2 // 3, r[c].height * 2 // 3), 1) if zoom > 1 else r[c] for c in k]; stage.grid([im[i:i + 4] for i in range(0, len(im), 4)], out.with_suffix('.png'), None); print('cycles shown:', k, '\npictures:', out, out.with_suffix('.png')); home.shut(a.dir / 'filmed.json') or (a.dir / 'filmed.json').write_text(json.dumps(stamp(a))); return out



def mouth(folder, seq=None, sex='m'):
    """Where the business end of a weapon is in every key of its attack, for the height and distance a shot leaves from: the fifth of the weapon furthest from the hand."""
    from . import gear as Q
    from .model import Model
    g = Q.Gear(folder); p = g.pieces['weapon']; seq = seq or g.d['anims']['attack']; seq = g.dir / seq if isinstance(seq, str) else seq; wear = {Q.slot_of(i): i for i in g.d['wear'].values() if i}; wear[3] = (Model.load(g.dir / p['male' if sex == 'm' else 'female']), [5]); m, own = Q.figure(wear, sex); v = np.unique(m.F[own == Q.PART[3]]); V = Q.up(m.V)[v]
    c = V.mean(0); axis = np.linalg.svd(V - c)[2][0]; along = (V - c) @ axis; h = (np.array(Q.HAND) - c) @ axis; end = v[along > along.max() - .2 * np.ptp(along)] if along.max() - h > h - along.min() else v[along < along.min() + .2 * np.ptp(along)]; t = 0; out = []
    k = read_clip(seq)
    for l, f in zip(k['lengths'], k['frames']): P = Q.up(m.posed(*f).astype(float))[end]; q = (P.max(0) + P.min(0)) / 2; out.append((t, round(float(q[1])), round(float(-q[2])))); print(f'  from cycle {t:3d}: up {out[-1][1]:4d}, ahead {out[-1][2]:4d}'); t += l
    return out


def shot(folder, view='diagonal', dark=False, out=None):
    """A weapon's shot as a player sees it: the hold, the cast, the flight, where it lands; ours over a real one, on one clock. asset.json of the effect:
    "shot": {"weapon": "..", "seq": 9493, "release": 36, "flight": 30, "up": 370, "ahead": 89, "to": 100, "target": 2005, "hit_up": 0,
             "real": {"weapon": 27275, "cast": [2125, 0], "projectile": 2126, "impact": [2127, 124], "up": 330, "ahead": 32}}
    A special of the weapon's own: "seq": "special" (a clip name of the weapon), "flight": 0, "distance": 1, and the real one's own "seq" and "stand" (examples/weapon-gaolkey/cell).
    parts named cast (on the player), projectile, impact (on the target). up, ahead: `gear mouth` prints them. target: an NPC id (415 is a man's size)."""
    from . import gear as Q
    a = Asset(folder); t = a.d['shot']; o = Overlay(); g = Q.Gear(a.dir / t['weapon']); me = g.place(o); me = me[3] if isinstance(me, dict) else me; ids = {k: place(o, a, k)[0] for k in a.d['parts']}; wear = [i for i in g.d['wear'].values() if i]; A = g.seqs; r = t.get('real'); C = 10; rel = C + t['release']; land = rel + t.get('flight', 30); T = land + 76; far = t.get('distance', 6); who = t.get('target', 2005); size = game().npc(who)['size']
    both = {'ours': (me, (ids.get('cast'), t['up'] if t.get('cast_up') is None else t['cast_up']), ids.get('projectile'), (ids.get('impact'), t.get('hit_up', 0)), t['up'], t['ahead'])}
    if r: both['real'] = (r['weapon'], r.get('cast', (None, 0)), r.get('projectile'), r.get('impact', (None, 0)), r['up'], r.get('ahead', 32))
    F = {}
    for n, (w, cast, proj, hit, up, ahead) in both.items():
        G = Ground(o); s = G.scene(); G.aim(s, (48 if dark else 15, 24)); x, y = s.at[:2]; p = s.player(','.join(map(str, wear + [w])), off=(0, 0), angle=1024, seq=[(A.get(t.get('seq', 'attack'), t.get('seq')) if n == 'ours' or 'seq' not in r else r['seq'], C)], stand=A['stand'] if n == 'ours' else r.get('stand', A['stand'] if g.d['anims'].get('stand') == A['stand'] else 808), walk=819 if n != 'ours' else A['walk']); e = s.npc(who, size, off=(0, far + size // 2), angle=0)
        if cast[0]: s.add(f'aspot {p} {cast[0]} {cast[1]} {C}')
        if proj: s.add(f'proj {proj} {p} {e} {up} {t.get("to", 100)} {rel} {land} {t.get("slope", 12)} {ahead}')
        if hit[0]: s.add(f'aspot {e} {hit[0]} {hit[1]} {land}')
        s.at = (x, y + (1 if far < 3 else 2 if view == 'behind' else 3), 0); s.shoot('f', PLAY[view], list(range(0, T, 2)), 1, 2 if far > 2 else 4, **(dict(up=80, canvas=(124, 112)) if far < 3 else dict(up=190))); F[n] = list(run(s)['f'].values())
    out = Path(out or home.beside(a.dir, f'shot-{view}{"-dark" if dark else ""}.webp')); W, H = F['ours'][0].size; stage.film([_stack([F[n][i] for n in F]) for i in range(len(F['ours']))], out, 2)
    pick = [k // 2 for k in (4, C + 14, rel - 4, rel + 2, rel + 14, land - 6, land + 4, land + 12, land + 20, land + 34, land + 48, land + 62)] if land > rel else [max(0, land + k) // 2 for k in (-32, -14, -6, 0, 8, 16, 22, 26, 30, 40, 52, 60)]; box = (int(W * .15), int(H * .06), int(W * .8), int(H * .8)) if view != 'behind' else (int(W * .2), 0, int(W * .8), H); box = box if far > 2 else (0, 0, W, H); rows = [[F[n][i].crop(box).resize(((box[2] - box[0]) * 2 // 3, (box[3] - box[1]) * 2 // 3), 1) for i in pick[j:j + 6]] for n in F for j in (0, 6)]
    stage.grid(rows, out.with_suffix('.png'), [x for n in F for x in (n.upper(), '')]); print('cycles shown:', [2 * i for i in pick], 'pictures:', out, out.with_suffix('.png')); return out


def _stack(I):
    im = Image.new('RGB', (I[0].width, sum(i.height for i in I) + 4 * (len(I) - 1)), (20, 20, 24)); y = 0
    for i in I: im.paste(i, (0, y)); y += i.height + 4
    return im


ROOM = {'projectile': ((130, 620), (110, 810)), 'impact': ((170, 810), (280, 1980)), 'warning': ((210, 1000), (190, 1470)), 'hazard': ((190, 600), (216, 1285)), 'cast': ((0, 0), (0, 0))}      # pixels and faces of real ones of each kind (craft/effect.md): the three peers alone are too few


def check(folder):
    from .model import Model
    a = Asset(folder); R = look(folder, out=None); bad = []
    for name, rows in R.items():
        p = a.d['parts'][name]; m = Model.load(a.dir / p['model']); me = next(iter(rows.values())); peers = [v for k, v in rows.items() if not k.startswith(('OURS', 'BEFORE'))]; c = read_clip(a.dir / p['clip']); al = np.array(m.d['alpha']); fl = np.array(m.d['face_skins'])
        say = lambda t: bad.append(f'{name}: {t}'); seen254 = 0
        for f, b in c['frames']:
            x = al.astype(int).copy()
            for g, v in f['groups'].items():
                if b['types'][g] == 5: x[np.isin(fl, b['labels'][g])] = np.clip(x[np.isin(fl, b['labels'][g])] + v[0] * 8, 0, 255)
            seen254 = max(seen254, int(((x == 254) & (al != 255)).sum()))
        if seen254: say(f'{seen254} faces reach alpha 254 in the clip: the client smears them; start from another alpha')
        if p.get('flight'):
            if c['loop'] != len(c['frames']): say('a projectile must loop: loop=True')
            V = m.V[np.unique(m.F[m.drawn()])]; mid = (V.max(0) + V.min(0)) / 2
            if abs(mid[1]) > 30: say(f'its middle is {-mid[1]:.0f} off the flight line: centre it on up 0, nose toward -back')
        elif c['loop'] != -1: say('it is told to loop, but on a tile or actor the client removes it at the wrap')
        if peers:
            room = ROOM.get(name, ((0, 0), (0, 0))); lo, hi = min(q['peak_px'] for q in peers), max(q['peak_px'] for q in peers)
            if not lo * .7 <= me['peak_px'] <= hi * 1.3 and not room[0][0] <= me['peak_px'] <= room[0][1] and not p.get('area'): say(f'{me["peak_px"]} pixels at its largest, peers {lo} to {hi}')
            if me['tris'] > max(1.5 * max(q['tris'] for q in peers), room[1][1]): say(f'{me["tris"]} faces, peers at most {max(q["tris"] for q in peers)}')
            if me['colours_90'] > max(q['colours_90'] for q in peers) + 3: say(f'{me["colours_90"]} colours for nine tenths of it, peers at most {max(q["colours_90"] for q in peers)}')
        for f in ('light', 'dark'):
            if me['differs_' + f] < 20: say(f'it differs by {me["differs_" + f]} from the {f} floor: 20 is the least that reads')
        h = {int(x) for x in colour.split(m.C[m.drawn()])[0]}
        if len(h) > 1 and max(h) - min(h) > 8 and len({x // 6 for x in h}) > 2: say(f'hues {sorted(h)}: keep one family and one accent')
        if len((a.dir / p['model']).read_bytes()) > 60000: say('over 60,000 bytes: too large for one packet on the server')
    bad += stale(a)
    print(); [print('BAD', b) for b in bad] or print('no fault found; this is not a judgement of how it looks'); return int(bool(bad))


def _n(v): v = float(v); return int(v) if v == int(v) else v


def main(argv):
    a = list(argv); opt = {}
    from .options import split
    a, opt = split(a, ('view', 'as', 'out', 'versus', 'zoom'), ('dark',))
    if not a or a[0] in ('help', '-h'): print(__doc__); return
    c, a = a[0], a[1:]; v = {'view': opt['view']} if 'view' in opt else {}
    if c == 'study': study([int(x) for x in a[0].split(',')], a[1] if len(a) > 1 else 'effects.png', opt.get('as') == 'flight', **v)
    elif c == 'look': look(a[0], a[1] if len(a) > 1 else None, opt.get('versus'), out=opt.get('out'), zoom=_n(opt.get('zoom', 1)), **v)
    elif c == 'film': film(a[0], dark=opt.get('dark', False), out=opt.get('out'), zoom=_n(opt.get('zoom', 2)), **v)
    elif c == 'shot': shot(a[0], dark=opt.get('dark', False), out=opt.get('out'), **v)
    elif c == 'mouth': mouth(a[0], int(a[1]) if len(a) > 1 else None)
    elif c == 'check': raise SystemExit(check(a[0]))
    else: raise SystemExit(f'no command {c}\n{__doc__}')


if __name__ == '__main__':
    import sys
    main(sys.argv[1:])
