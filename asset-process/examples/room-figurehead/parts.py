"""What the pieces share: the painted lady made of the game's own parts, curved timbers, and joining models."""
import math
import numpy as np
from osrskit.asset import game
from osrskit.model import Model
from osrskit.colour import hsl as h
from palette import *

# the parts of a real woman (NPC 1952 Lensa): hair and face, brows, body, sleeves, hands
LADY = dict(head=382, brows=437, body=15939, arms=487, hands=353)


def lady(label, at=(0, 104, -90), lean=28., scale=1.2, sweep=0., paint=None, nod=0.):
    """The figurehead: the real parts, painted, leaning out. at: her waist (x, up, back). Front is minus back.
    lean: degrees the head goes forward of the waist. sweep: degrees the arms stream back from the shoulders.
    paint: {part name: {game colour: new colour}} over the ship paints. -> Models in game axes, every vertex on `label`."""
    g = game(); out = []
    base = {4550: FLESH, 6798: GOLD, 8741: BONE, 8078: GOLD2, 43072: GOLD2}
    for name, mid in LADY.items():
        m = g.model(mid).copy(); pt = {**base, **(paint or {}).get(name, {})}
        m.d['colors'] = [pt.get(c, c) for c in m.d['colors']]
        V = np.array(m.d['vertices'], float)
        x, up, back = V[:, 0], -V[:, 1], V[:, 2].copy()
        if sweep and name in ('arms', 'hands'):
            du = up - 150; w = np.clip(-du / 22, 0, 1); a = math.radians(sweep) * w
            up, back = 150 + du * np.cos(a) + back * np.sin(a), back * np.cos(a) - du * np.sin(a)
        if nod and name in ('head', 'brows'):                     # chin up, about the neck: the camera looks down on her
            du = up - 160; a = math.radians(nod)
            up, back = 160 + du * math.cos(a) - back * math.sin(a), back * math.cos(a) + du * math.sin(a)
        up = (up - 121) * scale; x = x * scale; back = back * scale
        a = math.radians(lean)
        up, back = up * math.cos(a) + back * math.sin(a), back * math.cos(a) - up * math.sin(a)
        x, up, back = x + at[0], up + at[1], back + at[2]
        m.d['vertices'] = [[int(round(a_)), int(round(-b_)), int(round(c_))] for a_, b_, c_ in zip(x, up, back)]
        m.d['vertex_skins'] = [label] * len(x)
        m.d['priorities'] = None; m.d['priority'] = 0
        if m.d.get('face_skins') is not None: m.d['face_skins'] = [0] * len(m.d['faces'])
        out.append(m)
    return out


def join(*models):
    """One model of several, each keeping its own points (no welding across them)."""
    base = models[0].copy().d
    n = len(base['faces'])
    for m in models[1:]:
        d = m.d; off = len(base['vertices']); k = len(d['faces'])
        base['vertices'] = base['vertices'] + d['vertices']
        base['faces'] = base['faces'] + [[i + off for i in f] for f in d['faces']]
        base['colors'] = base['colors'] + d['colors']
        base['vertex_skins'] = (base['vertex_skins'] or [0] * off) + (d['vertex_skins'] or [0] * len(d['vertices']))
        for key, dflt in (('render_types', 0), ('alpha', 0), ('face_skins', 0), ('face_flags', 0), ('face_textures', -1), ('texture_coords', -1)):
            a, b = base.get(key), d.get(key)
            if a is None and b is None: continue
            base[key] = (a if a is not None else [dflt] * n) + (b if b is not None else [dflt] * k)
        base['priorities'] = None
        n += k
    if base.get('bone_weights') is not None: base['bone_weights'] = None
    if base.get('texture_coords') is not None and all(c == -1 for c in base['texture_coords']): base['texture_coords'] = None
    if base.get('face_textures') is not None and all(c == -1 for c in base['face_textures']): base['face_textures'] = None
    return Model(base)


def loft(p, loops, col, bottom=True, top=True):
    """Piece.solid with a readable name."""
    return p.solid(loops, col, bottom=bottom, top=top)


def swept(p, path, sizes, col, n=4, side=(1, 0, 0), turn=45, ends=True):
    """A timber along a curve. path: points (x, up, back). sizes: (half width across `side`, half depth) per point.
    col: one, or a list per segment."""
    P = [np.array(q, float) for q in path]; L = []; s = np.array(side, float)
    for i, q in enumerate(P):
        t = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]; t /= np.linalg.norm(t)
        u = s - t * (s @ t); u /= np.linalg.norm(u); v = np.cross(t, u)
        w, d = sizes[i] if isinstance(sizes, list) else sizes
        k = 1 / math.cos(math.pi / n)
        L.append([tuple(q + u * w * k * math.cos(math.tau * j / n + math.radians(turn)) + v * d * k * math.sin(math.tau * j / n + math.radians(turn))) for j in range(n)])
    return p.solid(L, col, bottom=ends, top=ends)


def arc(centre, r, a0, a1, n, plane='bu'):
    """Points on a circle. plane 'bu': in (back, up) about centre (x, up, back); 'xu': in (x, up). Angle 0 is straight down."""
    x, u, b = centre; out = []
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        if plane == 'bu': out.append((x, u - r * math.cos(a), b + r * math.sin(a)))
        elif plane == 'xu': out.append((x + r * math.sin(a), u - r * math.cos(a), b))
        else: out.append((x + r * math.sin(a), u, b - r * math.cos(a)))
    return out


def grow(p, k, about):
    """every point of a Piece k times as far from `about` (x, up, back): the wall beasts are read from across the room"""
    o = np.array(about, float); p.P = [tuple(int(round(v)) for v in o + (np.array(q, float) - o) * k) for q in p.P]
    p._at = {}; [p._at.setdefault(q, i) for i, q in enumerate(p.P)]
    return p


def clean(m):
    """drop faces that rounding left without area"""
    V = m.V; F = m.F; n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); keep = [i for i in range(len(F)) if np.linalg.norm(n[i]) >= 1]
    d = m.d
    for k in ('faces', 'colors', 'render_types', 'alpha', 'face_skins', 'face_flags', 'face_textures', 'texture_coords', 'priorities'):
        if d.get(k) is not None: d[k] = [d[k][i] for i in keep]
    return m


def seat(p, back=-63):
    """a wall piece: its hindmost point just proud of the wall plane"""
    dx = back - min(q[0] for q in p.P); p.P = [(int(q[0] + dx), q[1], q[2]) for q in p.P]
    p._at = {}; [p._at.setdefault(q, i) for i, q in enumerate(p.P)]
    return p
