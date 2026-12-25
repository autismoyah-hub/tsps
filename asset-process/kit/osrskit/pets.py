"""A boss's pet, as the game makes them (counted on 51: craft/creature.md, "Pets").

A pet is an ordinary creature asset ("kind": "creature", "size": 1) with a small "scale" and one thing more, the item that lies in the inventory:

    "item": {"model": "item.bin", "name": "..", "examine": "..", "zoom": .., "angles": [xan, yan, zan], "offset": [x, y]}

    cut(model, keep, SCALE)               the item's own model from the boss's: only the parts with these labels (the head, the bust), without labels
    fit(FOLDER)                           zoom and offset so that it fills its slot; writes them into asset.json
    turns(FOLDER, OUT)                    the item from many angles, to choose from
    python osrs.py pet FOLDER             fit, and a sheet beside real pets: pet.png"""
import json
from pathlib import Path
import numpy as np
from PIL import Image
from . import home, stage
from .model import Model
from .overlay import Overlay
PEERS = [12014, 8737, 12858, 13683]          # Muphin, Youngllef, Quetzin, Nid


def cut(m, keep, scale=1.0, tilt=0):
    """Faces all of whose corners carry one of these labels; the vertices nobody uses are dropped, labels too (an item's model carries none)."""
    L = m.L; ok = np.isin(L[m.F], list(keep)).all(1); use = np.unique(m.F[ok]); at = np.full(len(L), -1); at[use] = range(len(use)); q = m.copy(); d = q.d; f = np.flatnonzero(ok); V = m.V[use] * scale
    if tilt: t = np.radians(tilt); V = V @ np.array([[1, 0, 0], [0, np.cos(t), np.sin(t)], [0, -np.sin(t), np.cos(t)]])
    d['vertices'] = [[int(k) for k in v] for v in np.rint(V)]; F = at[m.F[f]].tolist()
    n = len(m.F)
    for k, v in list(d.items()):
        if isinstance(v, (list, tuple)) and len(v) == n and k not in ('vertices',): d[k] = [v[i] for i in f]
    d['faces'] = F if 'faces' in d else d.get('faces'); d['vertex_skins'] = None; d['face_skins'] = None; d['bone_weights'] = None
    return q


def carry(m, keep, R, shift=(0, 0, 0)):
    """A few parts of a boss on a small skeleton of their own (a head that goes alone). keep: {label of the boss's model: joint of R}; shift: (x, up, back) that brings them over the middle and onto the
    floor, one for all or {label: (x, up, back)}. The joints of R are given where they lie AFTER the shift. The parts keep faces, paint, priorities and transparency; pivots are put in."""
    q = cut(m, keep); L = m.L; use = np.unique(m.F[np.isin(L[m.F], list(keep)).all(1)]); N = R.numbers(); V = q.V + [(lambda t: (t[0], -t[1], t[2]))(shift.get(int(L[i]), (0, 0, 0)) if isinstance(shift, dict) else shift) for i in use]; lab = [N[keep[L[i]]] for i in use]; F, d = q.F.tolist(), q.d; n = len(F); col, al, pr = list(d['colors']), list(d['alpha'] or [0] * n), list(d['priorities'] or [d.get('priority') or 0] * n); V = V.tolist()
    for j, J in R.J.items():
        x, u, b = J['pivot']; k = len(V); V += [[x - 2, -u, b - 1], [x + 2, -u, b - 1], [x, -u, b + 2]]; lab += [N['@' + j]] * 3; F.append([k, k + 1, k + 2]); col.append(0); al.append(255); pr.append(0)
    fl = d['render_types']; return Model.new(np.rint(V).astype(int), F, col, lab, alpha=al, flat=[int(t) & 1 for t in fl] + [0] * len(R.J) if fl else None, priorities=pr if len(set(pr)) > 1 else None, priority=pr[0])


def without(m, drop):
    """The boss's model with some parts gone (a weapon, a load): every face that touches one of these labels. All other labels and pivots stay, so the boss's own clips play on it."""
    ok = ~np.isin(m.L[m.F], list(drop)).any(1); q = m.copy(); n = len(m.F)
    for k, v in list(q.d.items()):
        if isinstance(v, (list, tuple)) and len(v) == n and k != 'vertices': q.d[k] = [v[i] for i in np.flatnonzero(ok)]
    return q


def quicker(src, dst, k):
    """A clip of the boss at another speed: a small thing takes shorter steps. k: share of the time each key keeps (never under one cycle)."""
    import shutil
    from .codec import animlib as A
    shutil.rmtree(dst, ignore_errors=True); shutil.copytree(src, dst); f = Path(dst) / 'seq.dat'; s = A.decode_sequence(f.read_bytes()); s['lengths'] = [max(1, round(v * k)) for v in s['lengths']]; f.write_bytes(A.encode_sequence(s)); return sum(s['lengths'])


def spec(folder, o):
    d = Path(folder); a = json.loads((d / 'asset.json').read_text(encoding='utf8')); i = a['item']
    return dict(name=i.get('name', a['name']), model=o.model((d / i['model']).read_bytes()), zoom=i.get('zoom', 2000), angles=i.get('angles', [0, 0, 0]), offset=i.get('offset', [0, 0]), members=True, ambient=i.get('ambient', 0), contrast=i.get('contrast', 0), inventory_operations=[None, None, None, None, 'Drop'])


def _tries(folder, T):
    from .gear import _icon_cells
    o = Overlay(); b = spec(folder, o); ids = [o.item({**b, **t}) for t in T]; c = _icon_cells(ids, o.build()); return [c[i] for i in ids]


def fit(folder, size=(32, 29)):
    from .gear import _icon_facts
    p = Path(folder) / 'asset.json'; a = json.loads(p.read_text(encoding='utf8')); i = a['item']; z, off = i.get('zoom', 2000), list(i.get('offset', [0, 0])); mid = lambda f: np.array([(f['at'][0] + f['at'][2]) / 2, (f['at'][1] + f['at'][3]) / 2]); best = None
    for _ in range(7):
        K = (.5, .7, .82, .9, .96, 1., 1.05, 1.12, 1.3, 1.7, 2.5); T = [dict(zoom=int(z * k), offset=[int(v) for v in off]) for k in K] + [dict(zoom=int(z), offset=[int(v) + 6 for v in off])]; S = [_icon_facts(c) for c in _tries(folder, T)]; step = np.where(np.abs(mid(S[-1]) - mid(S[5])) > .3, (mid(S[-1]) - mid(S[5])) / 6, .5 * np.sign([1, 1]))
        ok = [n for n in range(len(K)) if S[n]['fill'] and S[n]['box'][0] <= size[0] and S[n]['box'][1] <= size[1] and not S[n]['edge']]
        for n in ok:
            g = max(S[n]['box'][0] / size[0], S[n]['box'][1] / size[1])
            if best is None or g > best[0] + 1e-6: best = (g, T[n], S[n])
        n = ok[0] if ok else len(K) - 1; d = np.array([18, 15.5]) - mid(S[n]); z = T[n]['zoom']; off = [round(v + w / (s * K[5] / K[n]) if s else v) for v, w, s in zip(off, d, step)]
    i.update(best[1]); print('not written down: that asset.json is not yours') if home.shut(p) else p.write_text(json.dumps(a, indent=1)); print('icon', best[1], best[2]['box'], 'fill', best[2]['fill'], 'light', round(best[2]['light']))


def turns(folder, out, xan=(1948, 0, 100, 200, 330), yan=(1700, 1800, 1900, 0, 130, 250, 400), zoom=None):
    a = json.loads((Path(folder) / 'asset.json').read_text(encoding='utf8'))['item']; T = [dict(angles=[x, y, 0], zoom=zoom or a.get('zoom', 2000), offset=a.get('offset', [0, 0])) for x in xan for y in yan]; c = _tries(folder, T)
    stage.grid([[c[i * len(yan) + j].resize((144, 128), 0) for j in range(len(yan))] for i in range(len(xan))], out, [f'xan {x}' for x in xan], [f'yan {y}' for y in yan]); print('picture:', out)


def board(folder, out=None, peers=PEERS):
    from . import kinds as K
    W = [str(folder), *peers]; K.ahead('pet', W); P = [K.look('pet', w) for w in W]; out = out or str(home.beside(folder, 'pet.png')); stage.grid(P, out, ['OURS'] + [str(p) for p in peers], ['front and back', 'walking', 'beside a player', '']); print('picture:', out)


def main(a):
    fit(a[0]); board(a[0])
